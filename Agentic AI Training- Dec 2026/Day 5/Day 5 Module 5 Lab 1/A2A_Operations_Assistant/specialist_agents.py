"""
specialist_agents.py
====================
Runs the two SPECIALIST agents. Each agent is an independent web service that
speaks the A2A (Agent-to-Agent) protocol:

  * Data Retrieval Agent - reads the simulated operations data (no AI model needed)
  * Analysis Agent       - uses the OpenAI Responses API to analyse the data

Each agent publishes an "Agent Card" (its business ID card) so the Coordinator
can discover it. The Coordinator sends work to these agents as A2A messages.

HOW TO START (each agent in its OWN PowerShell window):

    python specialist_agents.py data
    python specialist_agents.py analysis
"""

import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI
from openai import OpenAI

# --- A2A SDK imports (official a2a-sdk package, version 1.x) ---
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandlerV2
from a2a.server.routes import add_a2a_routes_to_fastapi, create_jsonrpc_routes
from a2a.server.routes.agent_card_routes import create_agent_card_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    AgentSkill,
    Part,
    Task,
    TaskState,
    TaskStatus,
)
from a2a.utils.constants import PROTOCOL_VERSION_CURRENT, TransportProtocol


# ---------------------------------------------------------------------------
# Configuration (read from the .env file, with safe defaults)
# ---------------------------------------------------------------------------
load_dotenv()  # Reads the .env file in this folder, if it exists.

PROJECT_FOLDER = Path(__file__).resolve().parent
DATA_FILE = PROJECT_FOLDER / "data" / "operations_data.json"

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
DATA_AGENT_URL = os.getenv("DATA_AGENT_URL", "http://localhost:8001")
ANALYSIS_AGENT_URL = os.getenv("ANALYSIS_AGENT_URL", "http://localhost:8002")


def log(tag, message):
    """Print a simple, readable activity line, e.g. [DATA AGENT] ..."""
    print(f"[{tag}] {message}", flush=True)


async def open_task(context, event_queue):
    """Start an A2A task and return a TaskUpdater for reporting its progress.

    A2A rule: for a NEW task, the first event sent must be the Task object itself.
    After that, status updates (working, completed, failed...) can follow.
    """
    if context.current_task is None:
        await event_queue.enqueue_event(Task(
            id=context.task_id,
            context_id=context.context_id,
            status=TaskStatus(state=TaskState.TASK_STATE_SUBMITTED),
        ))
    updater = TaskUpdater(event_queue, context.task_id, context.context_id)
    await updater.start_work()
    return updater


# ---------------------------------------------------------------------------
# DATA RETRIEVAL AGENT - reads the operations dataset
# ---------------------------------------------------------------------------

ALL_SECTIONS = ["kpis", "work_orders", "inventory"]

# Simple keyword lists that decide which part of the dataset to return.
KEYWORDS_BY_SECTION = {
    "kpis": ["kpi", "sla", "availability", "resolution time", "performance", "metric"],
    "work_orders": ["work order", "work-order", "delayed", "critical", "priority",
                    "pending", "in progress", "completed"],
    "inventory": ["inventory", "stock", "shortage", "replenish", "spare", "equipment"],
}

# Broad questions ("situation", "summary", ...) need everything.
BROAD_KEYWORDS = ["situation", "summary", "overview", "everything", "all data",
                  "management", "analy", "recommend"]


def load_operations_data():
    """Read operations_data.json. Gives a clear error if the file is missing or broken."""
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Dataset not found at {DATA_FILE}. Check that the data folder exists.")
    try:
        with DATA_FILE.open(encoding="utf-8") as data_file:
            return json.load(data_file)
    except json.JSONDecodeError as error:
        raise ValueError(f"operations_data.json is not valid JSON: {error}") from error


def choose_sections(request_text):
    """Decide which dataset sections the request needs (KPIs, work orders, inventory)."""
    text = request_text.lower()
    if any(word in text for word in BROAD_KEYWORDS):
        return list(ALL_SECTIONS)
    chosen = [section for section, words in KEYWORDS_BY_SECTION.items()
              if any(word in text for word in words)]
    # If nothing specific was asked for, return everything so the caller still gets real data.
    return chosen or list(ALL_SECTIONS)


def build_data_response(request_text):
    """Return a dictionary with the REAL values from the dataset for the requested sections."""
    dataset = load_operations_data()
    sections = choose_sections(request_text)

    response = {
        "data_source": dataset.get("disclaimer", "Simulated operations dataset"),
        "sections_returned": sections,
    }
    for section in sections:
        if section not in dataset:
            raise ValueError(f"The section '{section}' is missing from the dataset.")
        response[section] = dataset[section]
    return response


class DataRetrievalExecutor(AgentExecutor):
    """Handles A2A tasks sent to the Data Retrieval Agent. It only READS data."""

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        updater = await open_task(context, event_queue)
        request_text = context.get_user_input().strip()
        log("DATA AGENT", f"Task received: {request_text!r}")

        # Invalid (empty) request: reply politely instead of failing silently.
        if not request_text:
            await updater.reject(updater.new_agent_message(
                [Part(text="The request was empty. Please send a data request.")]))
            return

        log("DATA AGENT", "Retrieving operational information.")
        try:
            result = build_data_response(request_text)
        except (FileNotFoundError, ValueError) as error:
            log("DATA AGENT", f"Retrieval failed: {error}")
            await updater.failed(updater.new_agent_message(
                [Part(text=f"Data retrieval failed: {error}")]))
            return

        log("DATA AGENT", f"Returning sections: {', '.join(result['sections_returned'])}")
        result_text = json.dumps(result, indent=2)
        await updater.complete(updater.new_agent_message([Part(text=result_text)]))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        updater = TaskUpdater(event_queue, context.task_id, context.context_id)
        await updater.cancel()


# ---------------------------------------------------------------------------
# ANALYSIS AGENT - uses the OpenAI Responses API
# ---------------------------------------------------------------------------

ANALYSIS_INSTRUCTIONS = """You are the Operations Analysis Agent.
You receive a question and operational data retrieved from the company's systems.
Rules:
- Use ONLY the numbers and records provided. Never invent metrics, dates or records.
- If information needed for an answer is missing, say so clearly.
- Identify operational risks, critical and delayed work orders, KPI concerns and
  inventory shortages (stock below the minimum required quantity).
- Give actionable recommendations, and name the record ID (for example WO1004 or INV003)
  that each recommendation is based on.
- Keep the answer short and structured with clear headings and bullet points."""


def ask_openai_for_analysis(request_text):
    """Send the question and data to the OpenAI Responses API and return the text answer."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        raise RuntimeError("OPENAI_API_KEY is missing. Add your key to the .env file.")

    client = OpenAI(api_key=api_key)
    response = client.responses.create(
        model=OPENAI_MODEL,
        instructions=ANALYSIS_INSTRUCTIONS,
        input=request_text,
    )
    return response.output_text


class AnalysisExecutor(AgentExecutor):
    """Handles A2A tasks sent to the Analysis Agent."""

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        updater = await open_task(context, event_queue)
        request_text = context.get_user_input().strip()
        log("ANALYSIS AGENT", f"Task received ({len(request_text)} characters).")

        if not request_text:
            await updater.reject(updater.new_agent_message(
                [Part(text="The request was empty. Please send data to analyse.")]))
            return

        log("ANALYSIS AGENT", "Analyzing operational information.")
        try:
            analysis_text = ask_openai_for_analysis(request_text)
        except Exception as error:  # Covers missing key and OpenAI API errors.
            log("ANALYSIS AGENT", f"Analysis failed: {error}")
            await updater.failed(updater.new_agent_message(
                [Part(text=f"Analysis failed: {error}")]))
            return

        log("ANALYSIS AGENT", "Analysis complete. Sending result back to the Coordinator.")
        await updater.complete(updater.new_agent_message([Part(text=analysis_text)]))

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        updater = TaskUpdater(event_queue, context.task_id, context.context_id)
        await updater.cancel()


# ---------------------------------------------------------------------------
# AGENT CARDS - the "business ID cards" that let other agents discover us
# ---------------------------------------------------------------------------

def build_agent_card(name, description, skills, base_url):
    """Create the Agent Card that is published at <base_url>/.well-known/agent-card.json."""
    return AgentCard(
        name=name,
        description=description,
        version="1.0.0",
        supported_interfaces=[
            AgentInterface(
                url=base_url,
                protocol_binding=TransportProtocol.JSONRPC,
                protocol_version=PROTOCOL_VERSION_CURRENT,
            )
        ],
        capabilities=AgentCapabilities(streaming=False, push_notifications=False),
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        skills=skills,
    )


DATA_AGENT_CARD_SKILLS = [
    AgentSkill(id="kpi_retrieval", name="KPI retrieval",
               description="Returns current operational KPIs such as SLA compliance and availability.",
               tags=["kpi", "operations"]),
    AgentSkill(id="work_order_retrieval", name="Work order retrieval",
               description="Returns work order records with status, priority and assigned team.",
               tags=["work orders", "operations"]),
    AgentSkill(id="inventory_lookup", name="Inventory lookup",
               description="Returns inventory items with available and minimum required quantities.",
               tags=["inventory", "stock"]),
]

ANALYSIS_AGENT_CARD_SKILLS = [
    AgentSkill(id="operational_analysis", name="Operational analysis",
               description="Analyzes operational information supplied in the request.",
               tags=["analysis", "operations"]),
    AgentSkill(id="risk_identification", name="Risk identification",
               description="Identifies critical and delayed work orders and KPI concerns.",
               tags=["risk"]),
    AgentSkill(id="recommendations", name="Recommendations",
               description="Produces actionable, data-grounded recommendations.",
               tags=["recommendations"]),
]


def build_app(agent_card, executor):
    """Create a FastAPI web app that serves the Agent Card and the A2A endpoint."""
    request_handler = DefaultRequestHandlerV2(
        agent_executor=executor,
        task_store=InMemoryTaskStore(),
        agent_card=agent_card,
    )
    app = FastAPI(title=agent_card.name)
    add_a2a_routes_to_fastapi(
        app,
        agent_card_routes=create_agent_card_routes(agent_card),
        jsonrpc_routes=create_jsonrpc_routes(request_handler, rpc_url="/"),
    )
    return app


def check_openai_key_or_exit():
    """The Analysis Agent cannot work without an OpenAI key, so stop early with a clear message."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        print("ERROR: OPENAI_API_KEY is missing.")
        print("Copy .env.example to .env and paste your real OpenAI API key into it.")
        sys.exit(1)


if __name__ == "__main__":
    valid_choices = ("data", "analysis")
    if len(sys.argv) != 2 or sys.argv[1] not in valid_choices:
        print("Usage:  python specialist_agents.py data")
        print("        python specialist_agents.py analysis")
        sys.exit(1)

    chosen_agent = sys.argv[1]

    if chosen_agent == "data":
        agent_card = build_agent_card(
            name="Operations Data Retrieval Agent",
            description="Retrieves operational KPIs, work orders and inventory information.",
            skills=DATA_AGENT_CARD_SKILLS,
            base_url=DATA_AGENT_URL,
        )
        agent_executor = DataRetrievalExecutor()
        service_url = DATA_AGENT_URL
    else:
        check_openai_key_or_exit()
        agent_card = build_agent_card(
            name="Operations Analysis Agent",
            description="Analyzes operational information and produces actionable recommendations.",
            skills=ANALYSIS_AGENT_CARD_SKILLS,
            base_url=ANALYSIS_AGENT_URL,
        )
        agent_executor = AnalysisExecutor()
        service_url = ANALYSIS_AGENT_URL

    port = urlparse(service_url).port or 80
    print(f"Starting '{agent_card.name}' at {service_url}")
    print("Agent Card: " + service_url.rstrip("/") + "/.well-known/agent-card.json")
    print("Keep this window open. Press Ctrl+C to stop.")

    uvicorn.run(build_app(agent_card, agent_executor), host="localhost", port=port)
