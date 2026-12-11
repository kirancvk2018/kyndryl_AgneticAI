"""
coordinator_agent.py
====================
The OPERATIONS COORDINATOR AGENT - the main entry point for learners.

What it does, in order:
  1. Discovers the specialist agents by reading their Agent Cards (A2A discovery).
  2. Asks the OpenAI Responses API to plan which specialist agents to use.
  3. Sends each task to the right specialist as an A2A message and waits for the reply.
  4. Asks the OpenAI Responses API to write the final business answer.

HOW TO RUN (after the specialist agents are running in their own windows):

    python coordinator_agent.py
"""

import asyncio
import json
import os
import re
import sys
import uuid

import httpx
from dotenv import load_dotenv
from openai import OpenAI

# --- A2A SDK imports (official a2a-sdk package, version 1.x) ---
from a2a.client import A2ACardResolver, ClientConfig, ClientFactory
from a2a.types import Message, Part, Role, SendMessageRequest, TaskState


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
load_dotenv()  # Reads the .env file in this folder, if it exists.

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

# The coordinator only needs the web addresses of the two specialist agents.
# Everything else (name, description, skills) comes from their Agent Cards.
AGENT_URLS = {
    "data": os.getenv("DATA_AGENT_URL", "http://localhost:8001"),
    "analysis": os.getenv("ANALYSIS_AGENT_URL", "http://localhost:8002"),
}


def log(tag, message):
    """Print a simple, readable activity line, e.g. [A2A REQUEST] ..."""
    print(f"[{tag}] {message}", flush=True)


def get_openai_client_or_exit():
    """Create the OpenAI client. Stop with a clear message if the API key is missing."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        print("ERROR: OPENAI_API_KEY is missing.")
        print("Copy .env.example to .env and paste your real OpenAI API key into it.")
        sys.exit(1)
    return OpenAI(api_key=api_key)


# ---------------------------------------------------------------------------
# OpenAI Responses API helpers
# ---------------------------------------------------------------------------

PLANNER_INSTRUCTIONS = """You are the Operations Coordinator of a multi-agent system.
You receive a user question and the list of AVAILABLE AGENTS (discovered from their Agent Cards).
Decide which agents must be called, and in which order, to answer the question.

Rules:
- Use the agent "data" to retrieve operational information (KPIs, work orders, inventory).
- Use the agent "analysis" to analyse, assess risks or recommend actions. It needs data first,
  so put a "data" step before it.
- A pure lookup question (for example "show the KPIs") needs only the "data" agent.
- In each "task", name the data areas needed: KPIs, work orders and/or inventory.
- If the question is not about operations, return an empty list of steps.

Return ONLY JSON in this exact format, with no other text:
{"steps": [{"agent": "data", "task": "..."}, {"agent": "analysis", "task": "..."}]}"""


def build_agent_catalogue(discovered_cards):
    """Turn the discovered Agent Cards into text the planner can read."""
    lines = []
    for agent_key, card in discovered_cards.items():
        lines.append(f'- agent "{agent_key}": {card.name}. {card.description}')
        for skill in card.skills:
            lines.append(f"    * skill: {skill.name} - {skill.description}")
    return "\n".join(lines)


def parse_plan(raw_text, known_agent_keys):
    """Read the JSON plan returned by the model and check it is safe to use."""
    cleaned = re.sub(r"^```(?:json)?|```$", "", raw_text.strip()).strip()
    try:
        plan = json.loads(cleaned)
    except json.JSONDecodeError as error:
        raise ValueError("The coordinator could not read the plan returned by the model.") from error

    steps = plan.get("steps") if isinstance(plan, dict) else None
    if not isinstance(steps, list):
        raise ValueError("The plan did not contain a list of steps.")

    for step in steps:
        if not isinstance(step, dict) or step.get("agent") not in known_agent_keys:
            raise ValueError(f"The plan contains an unknown agent: {step}")
        if not str(step.get("task", "")).strip():
            raise ValueError(f"The plan contains a step without a task: {step}")
    return steps


def ask_openai_for_plan(client, question, agent_catalogue, known_agent_keys):
    """Ask the Responses API which specialist agents to call for this question."""
    response = client.responses.create(
        model=OPENAI_MODEL,
        instructions=PLANNER_INSTRUCTIONS,
        input=f"AVAILABLE AGENTS:\n{agent_catalogue}\n\nUSER QUESTION:\n{question}",
    )
    return parse_plan(response.output_text, known_agent_keys)


FINAL_ANSWER_INSTRUCTIONS = """You are the Operations Coordinator. Write the final answer for a
business manager who is not technical.
Rules:
- Base the answer ONLY on the agent results provided. Do not add facts or numbers.
- If a result is missing or failed, say so clearly instead of guessing.
- Use short headings and bullet points. Put priority actions first.
- Do not describe internal steps, JSON or agent names unless it helps the reader."""


def ask_openai_for_final_answer(client, question, agent_results):
    """Combine all specialist results into one business-friendly answer."""
    results_text = "\n\n".join(
        f"--- Result from {agent_name} ---\n{result_text}" for agent_name, result_text in agent_results
    )
    response = client.responses.create(
        model=OPENAI_MODEL,
        instructions=FINAL_ANSWER_INSTRUCTIONS,
        input=f"USER QUESTION:\n{question}\n\nAGENT RESULTS:\n{results_text}",
    )
    return response.output_text


# ---------------------------------------------------------------------------
# A2A helpers: discovery and message sending
# ---------------------------------------------------------------------------

class SpecialistTaskError(Exception):
    """Raised when a specialist agent answers with a failed, rejected or cancelled task."""


def text_from_parts(parts):
    """Join the text pieces of an A2A message into one string."""
    return "\n".join(part.text for part in parts if part.text)


async def discover_agents(http_client):
    """Read each specialist's Agent Card and create an A2A client for it."""
    discovered_cards = {}
    a2a_clients = {}
    client_factory = ClientFactory(ClientConfig(streaming=False, httpx_client=http_client))

    for agent_key, base_url in AGENT_URLS.items():
        try:
            resolver = A2ACardResolver(httpx_client=http_client, base_url=base_url)
            agent_card = await resolver.get_agent_card()
        except Exception as error:
            # The A2A SDK wraps network errors, so we report both possible causes here.
            raise ConnectionError(
                f"Could not get the Agent Card for the {agent_key} agent at {base_url}. "
                f"Either it is not running, or its Agent Card is invalid. Details: {error}"
            ) from error

        discovered_cards[agent_key] = agent_card
        a2a_clients[agent_key] = client_factory.create(agent_card)
        log("DISCOVERY", f"{agent_card.name} discovered.")
        print(f"            Description: {agent_card.description}")

    return discovered_cards, a2a_clients


async def send_a2a_task(a2a_client, request_text):
    """Send one A2A message and return (task status, reply text)."""
    request = SendMessageRequest(
        message=Message(
            message_id=str(uuid.uuid4()),
            role=Role.ROLE_USER,
            parts=[Part(text=request_text)],
        )
    )

    final_status = "UNKNOWN"
    reply_text = ""
    async for response in a2a_client.send_message(request):
        if response.HasField("task"):
            task = response.task
            final_status = TaskState.Name(task.status.state)
            if task.status.HasField("message"):
                reply_text = text_from_parts(task.status.message.parts)
        elif response.HasField("message"):
            final_status = "MESSAGE"
            reply_text = text_from_parts(response.message.parts)

    if final_status in ("TASK_STATE_FAILED", "TASK_STATE_REJECTED", "TASK_STATE_CANCELED"):
        raise SpecialistTaskError(f"Task ended with status {final_status}: {reply_text}")
    return final_status, reply_text


# ---------------------------------------------------------------------------
# The workflow for one user question
# ---------------------------------------------------------------------------

async def handle_question(question, openai_client, discovered_cards, a2a_clients):
    log("COORDINATOR", "User request received.")

    # Step 1: planning with the Responses API.
    try:
        plan = ask_openai_for_plan(
            openai_client, question, build_agent_catalogue(discovered_cards), set(AGENT_URLS)
        )
    except Exception as error:
        print(f"[ERROR] Planning failed, no answer produced: {error}")
        return

    if not plan:
        print("I can only help with operations questions, such as KPIs, work orders, "
              "inventory and recommended actions.")
        return

    plan_summary = " -> ".join(step["agent"] for step in plan)
    log("COORDINATOR", f"Plan chosen: {plan_summary}")

    # Step 2: delegate each step to a specialist over A2A.
    collected_results = []  # (agent name, reply text) pairs
    for step in plan:
        agent_key = step["agent"]
        agent_name = discovered_cards[agent_key].name

        if agent_key == "data":
            log("A2A REQUEST", "Delegating operational data retrieval.")
            request_text = step["task"]
        else:
            log("A2A REQUEST", "Delegating operational analysis.")
            retrieved_data = "\n\n".join(text for _, text in collected_results) or "No data was retrieved."
            request_text = (
                f"USER QUESTION:\n{question}\n\nTASK:\n{step['task']}\n\n"
                f"RETRIEVED OPERATIONAL DATA:\n{retrieved_data}"
            )

        try:
            status, reply_text = await send_a2a_task(a2a_clients[agent_key], request_text)
        except httpx.ConnectError:
            print(f"[ERROR] {agent_name} is not reachable at {AGENT_URLS[agent_key]}.")
            print("        Check that its PowerShell window is still running. No answer was produced.")
            return
        except SpecialistTaskError as error:
            print(f"[ERROR] {agent_name}: {error}. No answer was produced.")
            return
        except Exception as error:
            print(f"[ERROR] Communication with {agent_name} failed: {error}. No answer was produced.")
            return

        if not reply_text:
            print(f"[ERROR] {agent_name} returned no content. No answer was produced.")
            return

        if agent_key == "data":
            log("A2A RESPONSE", f"Operational data received (status {status}).")
        else:
            log("A2A RESPONSE", f"Analysis received (status {status}).")
        collected_results.append((agent_name, reply_text))

    # Step 3: write the final business answer with the Responses API.
    log("COORDINATOR", "Generating final business response.")
    try:
        final_answer = ask_openai_for_final_answer(openai_client, question, collected_results)
    except Exception as error:
        print(f"[ERROR] The final answer could not be generated: {error}")
        return

    print("\n" + "=" * 70)
    print("FINAL BUSINESS RESPONSE")
    print("=" * 70)
    print(final_answer)
    print("=" * 70)
    log("COMPLETED", "Multi-agent workflow completed.")


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

async def main():
    print("=" * 70)
    print("OPERATIONS MANAGEMENT ASSISTANT (A2A multi-agent demo)")
    print("All operational data is SIMULATED training data.")
    print("=" * 70)

    openai_client = get_openai_client_or_exit()

    async with httpx.AsyncClient(timeout=120) as http_client:
        try:
            print("\nDiscovering specialist agents...")
            discovered_cards, a2a_clients = await discover_agents(http_client)
        except ConnectionError as error:
            print(f"\n[ERROR] {error}")
            print("Start the specialist agents first. See README.md, section 'How to start the specialist agents'.")
            sys.exit(1)

        print("\nType a question about operations, or 'exit' to quit.")
        print("Examples: 'Show me the current operational KPIs.'")
        print("          'Identify critical and delayed work orders.'")

        while True:
            try:
                question = input("\nYour question> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break

            if question.lower() == "exit":
                break
            if not question:
                print("Please type a question, or 'exit' to quit.")
                continue

            await handle_question(question, openai_client, discovered_cards, a2a_clients)

        for a2a_client in a2a_clients.values():
            await a2a_client.close()

    print("Goodbye.")


if __name__ == "__main__":
    asyncio.run(main())
