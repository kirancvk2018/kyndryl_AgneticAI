"""
Memory-Augmented Operations Management Agent
--------------------------------------------
A beginner-friendly command-line assistant that:
  1. Chats with you using the OpenAI Responses API.
  2. Can call two simple read-only tools (work order lookup and KPIs).
  3. Remembers useful facts and preferences in a FAISS memory store
     that is saved to disk, so memories survive restarts.

All application logic is in this one file.
"""

import json
import os
import sys
import warnings
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError
from langchain_openai import OpenAIEmbeddings

# langchain-community prints a "being sunset" notice on import. It is harmless for this
# lab, so we hide it to keep the classroom output clean.
warnings.filterwarnings("ignore", message=".*langchain-community.*")
from langchain_community.vectorstores import FAISS


# ---------------------------------------------------------------
# SECTION 1: SETTINGS AND FILE LOCATIONS
# ---------------------------------------------------------------

# All file paths are built from the folder that contains main.py.
BASE_FOLDER = Path(__file__).resolve().parent
DATA_FILE = BASE_FOLDER / "data" / "operations_data.json"
MEMORY_FOLDER = BASE_FOLDER / "memory_store"
MEMORY_INDEX_NAME = "operations_memory"

# Memory search settings (change these to experiment in class).
# Similarity is a score from -1 to 1 (1 = same meaning, near 0 = unrelated).
MEMORY_RESULTS_TO_RETRIEVE = 5       # how many candidate memories to check
MEMORY_SIMILARITY_THRESHOLD = 0.20   # memories less similar than this are ignored
DUPLICATE_MEMORY_THRESHOLD = 0.95    # memories this similar to a stored one are not saved again

MAX_HISTORY_MESSAGES = 10            # how much recent chat is sent back to the model
MAX_TOOL_ROUNDS = 5                  # safety limit for tool-calling loops

BASE_INSTRUCTIONS = """You are an Operations Management Assistant for an operations manager.
Be concise, practical and professional.
Rules for facts:
- Before you state ANY detail about a work order (status, priority, team, due date), call lookup_work_order for it in this turn. Never describe a work order from memory or guess.
- For overall status, KPI or "what should I prioritise" questions, call get_operations_kpis and look up the work orders that matter.
- Remembered information is about the user's preferences and priorities. Use it to decide what to focus on and how to present answers. It is NOT a source of work order facts.
- Do not mention remembered information that has nothing to do with the question."""


def load_settings():
    """Read the .env file and return the API key and the model names."""
    load_dotenv(BASE_FOLDER / ".env")

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key or api_key == "your_openai_api_key_here":
        print("\nERROR: No OpenAI API key was found.")
        print("  1. Copy the file .env.example and name the copy .env (same folder as main.py).")
        print("  2. Open .env and replace your_openai_api_key_here with your real API key.")
        print("  3. Run the program again.\n")
        sys.exit(1)

    return {
        "api_key": api_key,
        "chat_model": os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        "embedding_model": os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
    }


# ---------------------------------------------------------------
# SECTION 2: OPERATIONS DATA (read-only)
# ---------------------------------------------------------------

def load_operations_data():
    """Load the simulated operations dataset. Returns None if the file is missing or broken."""
    if not DATA_FILE.exists():
        print(f"WARNING: The data file was not found: {DATA_FILE}")
        return None
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as data_file:
            return json.load(data_file)
    except json.JSONDecodeError as error:
        print(f"WARNING: The data file is not valid JSON: {error}")
        return None


def lookup_work_order(work_order_id):
    """TOOL 1 (read-only): find one work order by its ID, for example WO1001."""
    data = load_operations_data()
    if data is None:
        return {"error": "Operations data is not available."}

    clean_id = str(work_order_id or "").strip().upper()
    all_work_orders = data.get("work_orders", [])

    for work_order in all_work_orders:
        if work_order.get("work_order_id", "").upper() == clean_id:
            return dict(work_order)  # return a copy; the data is never changed

    valid_ids = ", ".join(item.get("work_order_id", "?") for item in all_work_orders)
    return {"error": f"No work order found with ID '{clean_id}'. Valid IDs are: {valid_ids}."}


def get_operations_kpis():
    """TOOL 2 (read-only): return the operational KPI figures."""
    data = load_operations_data()
    if data is None:
        return {"error": "Operations data is not available."}

    kpis = data.get("kpis")
    if not kpis:
        return {"error": "KPI information is missing from the dataset."}
    return dict(kpis)


# Tool descriptions sent to the Responses API so the model knows when to use them.
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "name": "lookup_work_order",
        "description": "Look up one work order (description, status, priority, assigned team, due date). "
                       "Use this when the user mentions a work order ID such as WO1001.",
        "parameters": {
            "type": "object",
            "properties": {
                "work_order_id": {"type": "string", "description": "The work order ID, for example WO1001"}
            },
            "required": ["work_order_id"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function",
        "name": "get_operations_kpis",
        "description": "Get current operations KPIs: total, completed, pending and delayed work orders, "
                       "average resolution time and SLA compliance. Use this for overall status questions.",
        "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
        "strict": True,
    },
]

# Maps each tool name to the Python function that runs it.
AVAILABLE_TOOLS = {
    "lookup_work_order": lookup_work_order,
    "get_operations_kpis": get_operations_kpis,
}


def run_tool(tool_name, arguments_text):
    """Run a tool the model asked for. Returns the result as JSON text."""
    if tool_name not in AVAILABLE_TOOLS:
        return json.dumps({"error": f"Unknown tool '{tool_name}'."})

    try:
        arguments = json.loads(arguments_text or "{}")
    except json.JSONDecodeError:
        return json.dumps({"error": "The tool arguments were not valid JSON."})

    try:
        result = AVAILABLE_TOOLS[tool_name](**arguments)
    except TypeError:
        return json.dumps({"error": "The tool arguments did not match what the tool expects."})

    print(f"  [tool used: {tool_name}]")
    return json.dumps(result)


# ---------------------------------------------------------------
# SECTION 3: FAISS MEMORY (load, search, save)
# ---------------------------------------------------------------

def load_memory_store(embeddings):
    """Load saved memories from disk. Returns None if no memory has been saved yet."""
    index_file = MEMORY_FOLDER / f"{MEMORY_INDEX_NAME}.faiss"
    if not index_file.exists():
        print("  No saved memories yet. A new memory store will be created.")
        return None

    try:
        # allow_dangerous_deserialization=True is needed because LangChain stores
        # the text part of the memory with Python's pickle format. This app creates
        # those files itself, so loading them is safe for this lab.
        store = FAISS.load_local(
            str(MEMORY_FOLDER),
            embeddings,
            index_name=MEMORY_INDEX_NAME,
            allow_dangerous_deserialization=True,
        )
        print(f"  Loaded {store.index.ntotal} saved memories from the memory_store folder.")
        return store
    except Exception as error:
        print(f"WARNING: Could not load saved memories ({error}). Starting with an empty memory.")
        return None


def find_similar_memories(store, text, how_many):
    """Semantic search. Returns (memory_text, similarity) pairs, most similar first.

    FAISS reports a DISTANCE (smaller = closer). OpenAI embeddings have length 1, so
    similarity = 1 - distance / 2. The similarity is about 1 for the same meaning
    and about 0 for unrelated text.
    """
    results = store.similarity_search_with_score(text, k=how_many)
    return [(document.page_content, 1 - float(distance) / 2) for document, distance in results]


def retrieve_relevant_memories(store, question):
    """Return the stored memories that are similar enough in meaning to the question."""
    if store is None:
        return []

    matches = find_similar_memories(store, question, MEMORY_RESULTS_TO_RETRIEVE)
    # The threshold stops unrelated memories from being sent to the model.
    return [text for text, similarity in matches if similarity >= MEMORY_SIMILARITY_THRESHOLD]


def is_duplicate_memory(store, statement):
    """Return True if an almost identical memory is already stored."""
    matches = find_similar_memories(store, statement, 1)
    return bool(matches) and matches[0][1] >= DUPLICATE_MEMORY_THRESHOLD


def save_new_memories(store, embeddings, memory_statements):
    """Add new memory statements to FAISS, save the index to disk, and return the store."""
    new_statements = []
    for statement in memory_statements:
        if store is not None and is_duplicate_memory(store, statement):
            continue  # skip memories that are already known
        new_statements.append(statement)

    if not new_statements:
        return store

    saved_time = datetime.now().isoformat(timespec="seconds")
    metadata = [{"saved_at": saved_time} for _ in new_statements]

    if store is None:
        store = FAISS.from_texts(new_statements, embeddings, metadatas=metadata)  # create the index
    else:
        store.add_texts(new_statements, metadatas=metadata)                       # add to the index

    MEMORY_FOLDER.mkdir(parents=True, exist_ok=True)
    store.save_local(str(MEMORY_FOLDER), index_name=MEMORY_INDEX_NAME)            # save to disk

    for statement in new_statements:
        print(f"  [memory saved: {statement}]")
    return store


# ---------------------------------------------------------------
# SECTION 4: MEMORY EXTRACTION (decide what is worth remembering)
# ---------------------------------------------------------------

MEMORY_EXTRACTION_INSTRUCTIONS = """You decide what is worth remembering about an operations manager, based on what THE USER said in one exchange.
Save ONLY:
- preferences the user stated (how they like information shown or prioritised)
- work order IDs the user said are important to them, and why
- business priorities or context the user stated
Rules:
- Use ONLY information the user stated. NEVER save facts from the assistant's reply (work order details, KPI numbers, dates or recommendations). Those can change, and the tools are the source of truth.
- Do NOT save questions, greetings, small talk, or one-off requests such as "tell me about WO1001".
- Write each memory as one short sentence about the user, for example:
  "The user prefers critical work orders to be shown first."
- Most messages contain nothing to save. If in doubt, return an empty list."""

# Structured output: the model must answer in this exact JSON shape.
MEMORY_EXTRACTION_FORMAT = {
    "type": "json_schema",
    "name": "memory_list",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "memories": {"type": "array", "items": {"type": "string"}}
        },
        "required": ["memories"],
        "additionalProperties": False,
    },
}


def extract_memory_statements(client, chat_model, user_text, assistant_text):
    """Ask the model which facts from this exchange are worth saving. Returns a list of strings."""
    exchange_text = f"User said: {user_text}\nAssistant replied: {assistant_text}"
    try:
        response = client.responses.create(
            model=chat_model,
            instructions=MEMORY_EXTRACTION_INSTRUCTIONS,
            input=exchange_text,
            text={"format": MEMORY_EXTRACTION_FORMAT},
        )
        result = json.loads(response.output_text)
        return result.get("memories", [])
    except (OpenAIError, ValueError) as error:
        print(f"  (Could not extract memories this turn: {error})")
        return []


# ---------------------------------------------------------------
# SECTION 5: ASKING THE MODEL (Responses API + tool-calling cycle)
# ---------------------------------------------------------------

def ask_model(client, chat_model, input_items, memory_lines):
    """Send the conversation to the Responses API and return the final answer text.

    The tool-calling cycle:
      1. Send the question and the tool definitions.
      2. If the model asks for a tool, run the Python function.
      3. Send the tool result back to the model.
      4. Repeat until the model writes a normal text answer.
    """
    instructions = BASE_INSTRUCTIONS
    if memory_lines:
        bullet_list = "\n".join(f"- {line}" for line in memory_lines)
        instructions += "\n\nRelevant things you remember about this user:\n" + bullet_list

    conversation = list(input_items)  # work on a copy so the chat history is not changed

    for _ in range(MAX_TOOL_ROUNDS):
        response = client.responses.create(
            model=chat_model,
            instructions=instructions,
            input=conversation,
            tools=TOOL_DEFINITIONS,
        )

        # Find any tool requests in the model's response.
        tool_requests = [item for item in response.output if item.type == "function_call"]
        if not tool_requests:
            return response.output_text  # no tools needed: this is the final answer

        # Keep the model's tool requests in the conversation, then add each tool result.
        conversation += response.output
        for request in tool_requests:
            result_text = run_tool(request.name, request.arguments)
            conversation.append({
                "type": "function_call_output",
                "call_id": request.call_id,
                "output": result_text,
            })

    return "Sorry, I could not finish that request because it needed too many tool steps."


# ---------------------------------------------------------------
# SECTION 6: ONE FULL CHAT TURN (the whole workflow)
# ---------------------------------------------------------------

def chat_one_turn(client, settings, embeddings, store, chat_history, user_text):
    """Run one question through the full memory-augmented workflow. Returns (answer, store)."""
    # Steps 1-2: search FAISS for memories related to this question.
    relevant_memories = retrieve_relevant_memories(store, user_text)
    if relevant_memories:
        print("  [memories used for this answer:]")
        for memory in relevant_memories:
            print(f"    - {memory}")

    # Steps 3-6: send context + question to the model, handling any tool calls.
    input_items = chat_history + [{"role": "user", "content": user_text}]
    answer = ask_model(client, settings["chat_model"], input_items, relevant_memories)

    # Keep a short chat history so the next question has conversational context.
    chat_history.append({"role": "user", "content": user_text})
    chat_history.append({"role": "assistant", "content": answer})
    del chat_history[:-MAX_HISTORY_MESSAGES]

    # Steps 7-9: extract useful new memories and save them to FAISS.
    new_statements = extract_memory_statements(client, settings["chat_model"], user_text, answer)
    store = save_new_memories(store, embeddings, new_statements)

    return answer, store


# ---------------------------------------------------------------
# SECTION 7: MAIN PROGRAM (the chat loop)
# ---------------------------------------------------------------

def main():
    """Start the command-line chat."""
    print("=" * 60)
    print(" Operations Management Assistant (with memory)")
    print("=" * 60)

    # Setup: API key, clients, data and saved memories.
    settings = load_settings()
    client = OpenAI(api_key=settings["api_key"])
    embeddings = OpenAIEmbeddings(model=settings["embedding_model"], api_key=settings["api_key"])

    print("\nLoading memory...")
    store = load_memory_store(embeddings)
    if load_operations_data() is None:
        print("NOTE: Work order and KPI tools will not work until the data file is fixed.")

    print("\nType your question and press Enter. Type 'exit' to quit.\n")
    chat_history = []

    # Chat loop: keep asking for questions until the user types 'exit'.
    while True:
        try:
            user_text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if user_text.lower() == "exit":
            print("Goodbye! Your memories have been saved for next time.")
            break
        if not user_text:
            continue

        try:
            answer, store = chat_one_turn(client, settings, embeddings, store, chat_history, user_text)
            print(f"\nAssistant: {answer}\n")
        except OpenAIError as error:
            print(f"\nERROR from the OpenAI service: {error}")
            print("Check your API key, your internet connection and your OpenAI account credit.\n")
        except Exception as error:
            print(f"\nSorry, something went wrong: {error}\n")


if __name__ == "__main__":
    main()
