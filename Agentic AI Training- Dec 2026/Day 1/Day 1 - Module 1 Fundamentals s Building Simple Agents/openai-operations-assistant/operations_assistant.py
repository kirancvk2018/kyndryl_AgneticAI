"""
operations_assistant.py
-----------------------
Getting Started with the OpenAI Responses API:
Building a Conversational Operations Assistant with Tool Integration

HOW TO RUN
    1. pip install -r requirements.txt
    2. Copy .env.example to .env and paste your API key after OPENAI_API_KEY=
    3. python operations_assistant.py

The whole application lives in this one file. Read it from top to bottom:
each numbered SECTION does one job.
"""

# =============================================================================
# SECTION 1: IMPORT REQUIRED LIBRARIES
# =============================================================================
import os                        # Read settings (API key, model name) from environment variables
import sys                       # Lets us stop the program with sys.exit() if setup is wrong
from pathlib import Path         # Finds the .env file that sits next to this script

import openai                    # The official OpenAI Python SDK (we also use its error classes)
from openai import OpenAI        # The client object that sends requests to OpenAI
from dotenv import load_dotenv   # Reads key=value pairs from the .env file


# =============================================================================
# SECTION 2: LOAD ENVIRONMENT VARIABLES
# =============================================================================
# load_dotenv() copies the values from the .env file into environment variables.
# The API key lives in .env, NOT in this Python file, so it is not shared by accident.
load_dotenv(Path(__file__).resolve().parent / ".env")

# Printing safety: when output is redirected or shown in an IDE run console (not a real terminal),
# Windows may use the cp1252 code page, which cannot print characters such as the minus sign (U+2212)
# that a model can return. Force UTF-8 with replacement so the program never stops on a print.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Read the settings. The model is configurable: change OPENAI_MODEL in .env to try another model.
API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
MODEL_NAME = os.getenv("OPENAI_MODEL", "").strip() or "gpt-5.4"
PLACEHOLDER_KEY = "your_api_key_here"   # The value shipped in .env.example

DEFAULT_COMPARISON_QUESTION = "What are the five important KPIs for warehouse operations?"


# =============================================================================
# SECTION 3: INITIALIZE THE OPENAI CLIENT
# =============================================================================
def create_openai_client():
    """Check that an API key is configured, then create the client used for every request."""
    if not API_KEY or API_KEY == PLACEHOLDER_KEY:
        print("SETUP ERROR: OPENAI_API_KEY is missing or still set to the placeholder.")
        print("Fix: copy .env.example to .env and paste your real key after OPENAI_API_KEY=")
        sys.exit(1)

    # Print that a key was found, but never print the key itself.
    print(f"API key found (hidden for security). Model: {MODEL_NAME}")

    # OpenAI(...) builds the client. We create it once and reuse it for every call.
    return OpenAI(api_key=API_KEY)


# =============================================================================
# SECTION 4: DEFINE ASSISTANT INSTRUCTIONS
# =============================================================================
# "Instructions" tell the model how to behave: its role, tone and style.
ASSISTANT_INSTRUCTIONS = """
You are an Operations Management Assistant for business users.
- Give clear, concise, business-oriented answers.
- Use short bullet points or numbered steps when they help.
- If the user refers to earlier content ("the second KPI", "it", "how can we improve it"),
  use the conversation so far to work out what they mean.
- If you used web search results, mention that briefly.
- If a question is clearly unrelated to operations or business, politely say it is
  outside the scope of this assistant.
"""


# =============================================================================
# SECTION 5: RESPONSES API INTERACTION (the modern API used by this app)
# =============================================================================
def ask_responses_api(client, question, previous_response_id=None, use_web_search=False):
    """
    Send ONE question to the Responses API and return the response object.

    question              : the new question only. We do NOT resend earlier messages.
    previous_response_id  : the ID of the last answer in this conversation. Sending it tells
                            OpenAI "continue from there", so the model can see earlier turns.
                            It is None for the first question of a conversation.
    use_web_search        : when True we attach OpenAI's BUILT-IN web_search tool. The model
                            decides for itself whether a search is needed. No search code is
                            written in this file.
    instructions          : sent on every request. When you use previous_response_id, the
                            instructions from the earlier response are not carried over, so we
                            send them again each time.
    store                 : left at its default (True) so OpenAI keeps the response and its ID
                            can be used as previous_response_id on the next question.
    """
    # Build the request as a dictionary so optional parts can be added only when needed.
    request = {
        "model": MODEL_NAME,
        "instructions": ASSISTANT_INSTRUCTIONS,
        "input": question,
    }
    if previous_response_id:
        request["previous_response_id"] = previous_response_id   # Continue the conversation
    if use_web_search:
        request["tools"] = [{"type": "web_search"}]               # Enable the built-in tool

    # client.responses.create(...) is the call that makes this the Responses API.
    return client.responses.create(**request)


def print_answer(response):
    """Show the model's written answer. response.output_text joins all the text parts for us."""
    print("\n--- Assistant ---")
    print(response.output_text or "(The API returned no text for this request.)")
    print("-----------------")


def handle_api_error(error):
    """
    Turn an SDK exception into a short, friendly message.
    The API key is never printed here.
    """
    print()
    if isinstance(error, openai.AuthenticationError):
        # HTTP 401: the key is wrong, revoked or missing.
        print("ERROR (invalid API key): OpenAI rejected the key in your .env file.")
        print("Fix: check OPENAI_API_KEY in .env and make sure it was copied completely.")
    elif isinstance(error, openai.RateLimitError):
        # HTTP 429: too many requests, or no usage credit left.
        print("ERROR (rate limit or quota): Too many requests, or no usage credit is left.")
        print("Fix: wait a minute and try again, or check usage and billing on the OpenAI dashboard.")
    elif isinstance(error, openai.APIConnectionError):
        # Network problem. Timeouts (APITimeoutError) are a kind of APIConnectionError.
        print("ERROR (network): Could not connect to OpenAI.")
        print("Fix: check your internet connection and try again.")
    elif isinstance(error, openai.NotFoundError):
        # HTTP 404: the model name does not exist, or your account cannot use it.
        print(f"ERROR (model not available): '{MODEL_NAME}' was not found or this account cannot use it.")
        print("Fix: set OPENAI_MODEL in .env to a model your account supports.")
    elif isinstance(error, openai.BadRequestError):
        # HTTP 400: OpenAI understood the request but rejected it (for example an unsupported
        # tool for this model, or an expired previous_response_id).
        print("ERROR (request rejected): OpenAI did not accept this request.")
        print(f"Details from OpenAI: {error.message}")
        print("Possible causes: the model does not support the web_search tool, or the saved")
        print("conversation has expired. Choose option 4 to start a new conversation.")
    elif isinstance(error, openai.APIStatusError):
        # Any other HTTP error from the API.
        print(f"ERROR (HTTP {error.status_code}): OpenAI returned an error.")
        print(f"Details from OpenAI: {error.message}")
    else:
        print(f"ERROR: {error}")
    print()


# =============================================================================
# SECTION 6: MULTI-TURN CONVERSATION HANDLING
# =============================================================================
# The app keeps a small "state" dictionary. It holds only the ID of the last response,
# because the Responses API remembers the earlier turns on OpenAI's side.
def new_conversation_state():
    """Create an empty conversation state (no earlier context yet)."""
    return {"previous_response_id": None, "turn_count": 0}


def reset_conversation(state):
    """Forget the saved response ID so the next question starts a fresh conversation."""
    state["previous_response_id"] = None
    state["turn_count"] = 0
    print("[Context] Conversation reset. The next question starts a brand-new conversation.")


def chat_turn(client, state, question, use_web_search):
    """
    Run ONE turn of the conversation and save the new response ID for the next turn.
    Returns the response object so the caller can print it.
    """
    # Show whether earlier context will be used for this question.
    if state["previous_response_id"]:
        print("[Context] Conversation context is being retained.")
        print(f"          Continuing from previous response ID: {state['previous_response_id']}")
    else:
        print("[Context] No earlier context yet. Starting a new conversation.")

    response = ask_responses_api(client, question, state["previous_response_id"], use_web_search)

    # Save this answer's ID. The NEXT question sends this ID back as previous_response_id.
    state["previous_response_id"] = response.id
    state["turn_count"] += 1
    print(f"[Context] Saved response ID {response.id} for the next question "
          f"(turn {state['turn_count']} of this conversation).")
    return response


def run_chat_loop(client, state, use_web_search):
    """
    A simple question-and-answer loop. The user keeps asking questions in the same
    conversation until they type 'back' (menu) or 'new' (reset the context).
    """
    if use_web_search:
        print("\n[WEB SEARCH MODE] Built-in Web Search is available for these questions.")
    else:
        print("\n[NORMAL MODE] Answers come from the model's own knowledge (Web Search is OFF).")
    print("Conversation context is shared between both modes. Type 'new' to reset it.")
    print("Commands: 'back' = return to menu   |   'new' = start a new conversation")

    while True:
        question = input("\nYou: ").strip()

        # Invalid input: an empty line.
        if question == "":
            print("Please type a question, or 'back' to return to the menu.")
            continue

        command = question.lower()
        if command == "back":
            print("Returning to the main menu...")
            return
        if command == "new":
            reset_conversation(state)
            continue

        # Each API call is wrapped in try/except so a problem never crashes the program.
        try:
            if use_web_search:
                print("[Web Search] ENABLED for this question. The built-in tool is attached to the request.")
            else:
                print("[Normal mode] Web Search is OFF for this question.")
            response = chat_turn(client, state, question, use_web_search)
        except openai.OpenAIError as error:
            handle_api_error(error)
            continue

        # Web Search only: report what the API actually did, then show the answer and sources.
        if use_web_search:
            show_search_activity(response)
        print_answer(response)
        if use_web_search:
            print_citations(extract_citations(response))


# =============================================================================
# SECTION 7: WEB SEARCH INTERACTION (OpenAI's built-in tool)
# =============================================================================
def print_workflow_diagram():
    """
    A conceptual picture of how a built-in tool call flows through the system.
    This is an explanation, not a live log.
    """
    print("""
  How a built-in tool call flows through this app (conceptual):

    User Question
        |
        v
    OpenAI Responses API
        |
        v
    Model Determines Whether Web Search Is Required
        |
        v
    Built-in Web Search Tool      <- run by OpenAI, not by this Python file
        |
        v
    Search Results Returned
        |
        v
    Model Processes the Results
        |
        v
    Final Response to User
""")


def show_search_activity(response):
    """
    Report what the API ACTUALLY did. A search event is printed only when the response
    contains a 'web_search_call' item. Nothing here is invented.
    """
    # response.output is the list of everything the API produced for this request.
    search_calls = [item for item in response.output if item.type == "web_search_call"]

    if not search_calls:
        print("[Tool check] The model did NOT run a web search for this question.")
        print("             It answered from its own knowledge.")
        return

    for call in search_calls:
        print(f"[Tool check] Built-in Web Search ran. Status: {call.status}")
        # The search text is stored in the call's 'action' part, when the API provides it.
        action = getattr(call, "action", None)
        query = getattr(action, "query", None)
        if query:
            print(f'             Query sent to the search tool: "{query}"')
    print("[Tool check] The search ran inside OpenAI's API call. The model read the results")
    print("             and wrote the answer below.")


def extract_citations(response):
    """
    Collect the source links the model attached to its answer.
    They appear as 'url_citation' annotations on the answer text.
    """
    sources = []
    for item in response.output:
        if item.type != "message":
            continue  # Skip search-call and reasoning items; we only want the written answer
        for part in item.content:
            if part.type != "output_text":
                continue
            for annotation in part.annotations or []:
                if annotation.type == "url_citation":
                    pair = (annotation.title, annotation.url)
                    if pair not in sources:   # Avoid listing the same source twice
                        sources.append(pair)
    return sources


def print_citations(sources):
    """Print the source list returned by the API (if there is one)."""
    if not sources:
        print("[Sources] No citations were returned for this answer.")
        return
    print("\n[Sources] Citations returned by the API:")
    for number, (title, url) in enumerate(sources, start=1):
        print(f"  {number}. {title or 'Untitled source'}")
        print(f"     {url}")


# =============================================================================
# SECTION 8: CHAT COMPLETIONS COMPARISON (the legacy API, for education only)
# =============================================================================
def ask_chat_completions(client, question):
    """
    LEGACY API, used only for the comparison in menu option 3.

    Chat Completions has no previous_response_id. Every request must contain the full
    list of messages, so the APPLICATION has to store and resend the conversation history.
    This comparison sends just the instructions and one question (no history).
    """
    messages = [
        {"role": "system", "content": ASSISTANT_INSTRUCTIONS},  # Instructions travel as a message
        {"role": "user", "content": question},                  # The user's question
    ]
    return client.chat.completions.create(model=MODEL_NAME, messages=messages)


def run_comparison(client):
    """Send the SAME question to both APIs (same model) and explain the differences."""
    print("\n" + "=" * 60)
    print("   COMPARE: Chat Completions API (A) vs Responses API (B)")
    print("=" * 60)
    print("This comparison does not change your conversation context.")

    question = input(f"\nEnter a question for both APIs (Enter = '{DEFAULT_COMPARISON_QUESTION}'): ").strip()
    if question == "":
        question = DEFAULT_COMPARISON_QUESTION
    print(f"\nQuestion sent to both APIs: {question}")

    try:
        # --- A: legacy Chat Completions ---
        print("\n--- A. Legacy Chat Completions API ---")
        print("Call: client.chat.completions.create(model=..., messages=[system, user])")
        chat_response = ask_chat_completions(client, question)
        # Chat Completions puts the text inside choices[0].message.content
        print(chat_response.choices[0].message.content or "(no text returned)")

        # --- B: modern Responses API ---
        print("\n--- B. Modern Responses API ---")
        print("Call: client.responses.create(model=..., instructions=..., input=...)")
        response = ask_responses_api(client, question)   # Same question, no history, no tools
        # The Responses API gives the text directly through response.output_text
        print_answer(response)
    except openai.OpenAIError as error:
        handle_api_error(error)
        return

    # Plain-text explanation of the differences (this lab only).
    print("\n" + "-" * 60)
    print("WHAT IS DIFFERENT? (as used in this lab)")
    print("-" * 60)
    print("1. Method:            A: chat.completions.create      B: responses.create")
    print("2. Input:             A: a list of messages           B: instructions + input text")
    print("3. Context memory:    A: the app resends the history  B: previous_response_id links turns")
    print("4. Built-in tools:    A: no web search in this call   B: tools=[{\"type\": \"web_search\"}]")
    print("5. Reading the reply: A: choices[0].message.content   B: response.output_text")
    print("Note: this describes this lab only. Chat Completions has its own tool options,")
    print("which are not used in this demo.")


# =============================================================================
# SECTION 9: MAIN MENU
# =============================================================================
def print_menu():
    """Show the main menu."""
    print("\n" + "=" * 50)
    print("       OPERATIONS AI ASSISTANT")
    print("       Powered by OpenAI Responses API")
    print("=" * 50)
    print("1. Normal Operations Assistant")
    print("2. Operations Assistant with Web Search")
    print("3. Compare Chat Completions and Responses API")
    print("4. Start New Conversation")
    print("5. Exit")


def main():
    """Create the client, then keep showing the menu until the user exits."""
    client = create_openai_client()     # Section 3: builds the client (and checks the key first)
    state = new_conversation_state()    # Section 6: empty conversation memory

    while True:
        print_menu()
        choice = input("\nSelect an option (1-5): ").strip()

        if choice == "1":
            run_chat_loop(client, state, use_web_search=False)
        elif choice == "2":
            print_workflow_diagram()
            run_chat_loop(client, state, use_web_search=True)
        elif choice == "3":
            run_comparison(client)
        elif choice == "4":
            reset_conversation(state)
        elif choice == "5":
            print("\nGoodbye! Your conversation has ended.")
            break
        else:
            # Invalid menu selection: explain and show the menu again.
            print(f"'{choice}' is not a valid option. Please enter a number from 1 to 5.")


# =============================================================================
# SECTION 10: EXECUTE THE APPLICATION
# =============================================================================
if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C or closing the input stream ends the program cleanly.
        print("\n\nGoodbye! (Program stopped.)")
