"""MCP client and AI Assistant.

Part 1 - MCP client: connects to the MCP server, finds the tools, calls them.
         Every call opens a NEW connection (this is what "stateless" means here).
Part 2 - AI Assistant: turns a question into one tool call.
         - With OPENAI_API_KEY set: OpenAI chooses the tool (tool calling).
         - Without a key, or if OpenAI fails: keyword rules choose the tool.
         Either way the chosen tool is run through the MCP client in Part 1.
"""

from __future__ import annotations

import asyncio
import json
import re
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

from mcp import Client

import business_logic as bl
from business_logic import DEPARTMENTS, MCP_PROTOCOL_VERSION, MCP_URL, get_logger, openai_key_configured

log = get_logger("mcp_client")

FALLBACK_LABEL = "Keyword rules (no AI key needed)"


# ===========================================================================
# Part 1: MCP client
# ===========================================================================
@dataclass
class ToolInfo:
    name: str
    description: str
    input_schema: dict[str, Any]


@dataclass
class ToolResult:
    """Outcome of one tool call, with the details the web page displays."""

    tool_name: str
    arguments: dict[str, Any]
    ok: bool
    data: dict[str, Any] = field(default_factory=dict)
    error: str = ""
    protocol_version: str = ""
    elapsed_ms: float = 0.0


def _client(mode: str = MCP_PROTOCOL_VERSION) -> Client:
    return Client(bl.MCP_URL, mode=mode, read_timeout_seconds=15)


async def _discover_async() -> tuple[str, str, list[ToolInfo]]:
    async with _client() as client:
        tools = await client.list_tools()
        infos = [ToolInfo(t.name, (t.description or "").strip(), t.input_schema or {}) for t in tools.tools]
        server_name = client.server_info.name if client.server_info else "unknown"
        return client.protocol_version, server_name, infos


def discover_tools() -> tuple[str, str, list[ToolInfo], str]:
    """Connect, negotiate the protocol and list the tools.

    Returns (protocol_version, server_name, tools, error_message). error_message is '' on success.
    """
    try:
        version, server_name, tools = asyncio.run(_discover_async())
        log.info("Tool discovery OK | protocol=%s | tools=%d", version, len(tools))
        return version, server_name, tools, ""
    except Exception as exc:  # noqa: BLE001 - show any failure to the user
        log.error("Tool discovery failed | %s", type(exc).__name__)
        return "", "", [], _friendly_error(exc)


async def _call_async(tool_name: str, arguments: dict[str, Any]) -> ToolResult:
    started = time.perf_counter()
    async with _client() as client:
        version = client.protocol_version
        result = await client.call_tool(tool_name, arguments)
        elapsed = (time.perf_counter() - started) * 1000
        text = result.content[0].text if result.content and getattr(result.content[0], "text", None) else ""
        try:
            data = json.loads(text) if text else {}
        except json.JSONDecodeError:
            data = {"status": "error", "message": text}
        if result.is_error:
            return ToolResult(tool_name, arguments, False, data, text or "Tool reported an error.", version, elapsed)
        if data.get("status") == "error":
            return ToolResult(tool_name, arguments, False, data, data.get("message", "Request failed."), version, elapsed)
        return ToolResult(tool_name, arguments, True, data, "", version, elapsed)


def call_tool(tool_name: str, arguments: dict[str, Any]) -> ToolResult:
    """Call one MCP tool through a new, independent connection."""
    started = time.perf_counter()
    try:
        result = asyncio.run(_call_async(tool_name, arguments))
        outcome = "success" if result.ok else f"error: {result.error[:120]}"
        log.info("Tool call finished | tool=%s | %s | %.1f ms", tool_name, outcome, result.elapsed_ms)
        return result
    except Exception as exc:  # noqa: BLE001
        elapsed = (time.perf_counter() - started) * 1000
        log.error("Tool call failed | tool=%s | %s", tool_name, type(exc).__name__)
        return ToolResult(tool_name, arguments, False, {}, _friendly_error(exc), elapsed_ms=elapsed)


def _leaf_texts(exc: BaseException) -> list[str]:
    """Flatten nested ExceptionGroups (raised by the async task runner) into readable messages."""
    sub = getattr(exc, "exceptions", None)
    if sub:
        texts: list[str] = []
        for inner in sub:
            texts.extend(_leaf_texts(inner))
        return texts
    return [f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__]


_NETWORK_ERROR_NAMES = ("ConnectError", "ConnectTimeout", "ReadError", "ReadTimeout",
                        "RemoteProtocolError", "ConnectionError", "ConnectionRefusedError", "OSError")


def _friendly_error(exc: BaseException) -> str:
    text = " | ".join(_leaf_texts(exc))
    lowered = text.lower()
    if any(n in text for n in _NETWORK_ERROR_NAMES) or "connect" in lowered or "refused" in lowered:
        return (
            f"Cannot reach the MCP server at {bl.MCP_URL}. Check logs\\server_console.log for details."
        )
    return text


# ===========================================================================
# Part 2: AI Assistant
# ===========================================================================
@dataclass
class Plan:
    """The selector's decision: which tool to run and with which arguments."""

    intent: str
    tool: str | None = None
    arguments: dict[str, Any] = field(default_factory=dict)
    explanation: str = ""
    clarification: str = ""  # set when a question needs more information and no tool should run


@dataclass
class AssistantReply:
    question: str
    selector: str
    plan: Plan
    result: ToolResult | None
    answer_markdown: str


class ToolSelector(Protocol):
    label: str

    def plan(self, question: str, tools: list[ToolInfo]) -> Plan: ...


EMP_RE = re.compile(r"\bEMP\d{4}\b", re.IGNORECASE)
TKT_RE = re.compile(r"\bTKT\d{4}\b", re.IGNORECASE)


def _find_employee(text: str) -> str | None:
    m = EMP_RE.search(text)
    return m.group(0).upper() if m else None


def _find_ticket(text: str) -> str | None:
    m = TKT_RE.search(text)
    return m.group(0).upper() if m else None


def _find_department(text: str) -> str | None:
    lowered = text.lower()
    for dept in DEPARTMENTS:
        if dept.lower() in lowered:
            return dept
    if re.search(r"\bHR\b", text):
        return "Human Resources"
    if re.search(r"\bIT\b", text):
        return "IT"
    return None


def _guess_category(text: str) -> str:
    lowered = text.lower()
    rules = [
        ("Network", ["network", "wifi", "wi-fi", "vpn", "internet", "connection"]),
        ("Email", ["email", "mailbox", "outlook", "calendar"]),
        ("Access/Account", ["password", "login", "log in", "access", "account", "locked"]),
        ("Hardware", ["laptop", "hardware", "printer", "scanner", "monitor", "keyboard", "mouse", "docking"]),
        ("Software", ["software", "excel", "word", "install", "crash", "application", "app"]),
    ]
    for category, words in rules:
        if any(w in lowered for w in words):
            return category
    return "Other"


def _guess_priority(text: str) -> str:
    lowered = text.lower()
    if any(w in lowered for w in ["critical", "urgent", "outage", "down for everyone", "security"]):
        return "Critical"
    if re.search(r"\bhigh\b", lowered):
        return "High"
    if re.search(r"\blow\b", lowered):
        return "Low"
    return "Medium"


def _parse_purchase_fields(text: str) -> dict[str, str]:
    """Read item=, quantity=, cost= and justification= from anywhere in the text.

    Works for the command format and for a follow-up answer, for example:
    'Create purchase request for EMP1004: item=Laptop stand; quantity=2; cost=120; justification=...'
    """
    pairs = re.findall(r"\b(item|quantity|cost|justification)\s*=\s*([^;]+)", text, flags=re.IGNORECASE)
    return {key.lower(): value.strip() for key, value in pairs}


class DeterministicSelector:
    """Keyword and pattern rules that map a question to one of the six tools. No internet, no key."""

    label = FALLBACK_LABEL

    def plan(self, question: str, tools: list[ToolInfo]) -> Plan:
        text = question.strip()
        lowered = text.lower()
        emp = _find_employee(text)
        tkt = _find_ticket(text)
        dept = _find_department(text)
        wants_create = bool(re.search(r"\b(create|raise|log|open|submit|make|new)\b", lowered))

        if "ticket" in lowered and wants_create:
            if not emp:
                return Plan("create_support_ticket", clarification="Which employee is raising the ticket? Include an ID such as EMP1002.")
            return Plan(
                "create_support_ticket", "create_support_ticket",
                {"employee_id": emp, "category": _guess_category(text),
                 "description": text if len(text) >= 10 else f"Support request raised for {emp}.",
                 "priority": _guess_priority(text)},
                "Intent: create a support ticket. Category and priority were read from the question.",
            )

        if tkt:
            return Plan("get_ticket_status", "get_ticket_status", {"ticket_id": tkt},
                        "Intent: check ticket status. A ticket ID was found in the question.")

        if "purchase" in lowered and wants_create:
            if not emp:
                return Plan("create_purchase_request", clarification="Which employee is making the request? Include an ID such as EMP1004.")
            kv = _parse_purchase_fields(text)
            missing = [k for k in ["item", "quantity", "cost", "justification"] if k not in kv]
            if missing:
                return Plan(
                    "create_purchase_request",
                    clarification=(
                        "To create a purchase request, write it in this format:\n\n"
                        f"`Create purchase request for {emp}: item=Laptop stand; quantity=2; "
                        "cost=120; justification=Needed for the new starter desk`\n\n"
                        f"Missing: {', '.join(missing)}."
                    ),
                )
            try:
                qty = int(kv["quantity"])
                cost = float(kv["cost"].replace("GBP", "").replace("£", "").replace(",", "").strip())
            except ValueError:
                return Plan("create_purchase_request", clarification="Quantity must be a whole number and cost must be a number.")
            return Plan(
                "create_purchase_request", "create_purchase_request",
                {"employee_id": emp, "item_name": kv["item"], "quantity": qty,
                 "business_justification": kv["justification"], "estimated_cost": cost},
                "Intent: create a purchase request. Details were read from the key=value text.",
            )

        if "purchase" in lowered and dept:
            return Plan("get_department_report", "get_department_report", {"department": dept},
                        "Intent: pending purchase requests for a department. The department report lists them.")

        if dept and re.search(r"report|statistic|overview|summary|performance|department", lowered):
            return Plan("get_department_report", "get_department_report", {"department": dept},
                        "Intent: department operational report.")

        if emp:
            return Plan("get_employee_details", "get_employee_details", {"employee_id": emp},
                        "Intent: employee information. An employee ID was found in the question.")

        if re.search(r"how|what|why|help|guide|steps|reset|vpn|policy|procedure|knowledge|article|printer|password|email|excel", lowered):
            return Plan("search_internal_knowledge", "search_internal_knowledge", {"query": text[:200]},
                        "Intent: knowledge question. Searching internal articles by keyword.")

        return Plan("unknown", clarification=(
            "I could not tell which operation you need. Try one of these:\n\n"
            "- Who is employee EMP1001?\n"
            "- Create an IT ticket for EMP1002. Priority high, Wi-Fi keeps dropping\n"
            "- What is the status of ticket TKT1001?\n"
            "- Show pending purchase requests for Finance.\n"
            "- Give me the Operations department report.\n"
            "- How do I connect to the VPN from home?"
        ))


class ResilientSelector:
    """Uses OpenAI, and the keyword rules if OpenAI fails for any reason."""

    def __init__(self, primary: ToolSelector, fallback: ToolSelector) -> None:
        self._primary = primary
        self._fallback = fallback
        self.label = primary.label

    def plan(self, question: str, tools: list[ToolInfo]) -> Plan:
        try:
            plan = self._primary.plan(question, tools)
            self.label = self._primary.label
            return plan
        except Exception as exc:  # noqa: BLE001 - any failure must fall back safely
            # Log the error type and a short, key-free part of the message (to diagnose the problem).
            detail = str(exc)[:300]
            if bl.OPENAI_API_KEY:
                detail = detail.replace(bl.OPENAI_API_KEY, "[key hidden]")
            log.error("OpenAI tool selection failed | %s: %s; using keyword rules", type(exc).__name__, detail)
            self.label = f"{FALLBACK_LABEL} (OpenAI call failed)"
            plan = self._fallback.plan(question, tools)
            plan.explanation = (
                f"OpenAI call failed ({type(exc).__name__}), so the keyword rules chose this tool. "
                + plan.explanation
            ).strip()
            return plan


def describe_mode() -> str:
    """Human-readable AI mode. Never reveals the key."""
    if openai_key_configured():
        return f"OpenAI tool calling ({bl.OPENAI_MODEL}), with keyword rules as backup"
    return FALLBACK_LABEL


def get_selector() -> ToolSelector:
    """Return the selector for the next question."""
    if not openai_key_configured():
        return DeterministicSelector()
    from openai_client import make_openai_selector  # imported here so the app still runs without the package

    return ResilientSelector(make_openai_selector(bl.OPENAI_API_KEY, bl.OPENAI_MODEL), DeterministicSelector())


def _format_answer(plan: Plan, result: ToolResult) -> str:
    d = result.data
    if not result.ok:
        return f"**Something went wrong:** {result.error}"
    tool = plan.tool
    if tool == "get_employee_details":
        return (f"**{d['name']}** ({d['employee_id']})\n\n"
                f"- Department: {d['department']}\n- Designation: {d['designation']}\n"
                f"- Location: {d['location']}\n- Manager: {d['manager']}")
    if tool == "create_support_ticket":
        return f"**{d['confirmation']}**\n\nStatus: {d['ticket_status']}"
    if tool == "get_ticket_status":
        return (f"**Ticket {d['ticket_id']}** ({d['category']}, {d['priority']} priority)\n\n"
                f"- Status: {d['current_status']}\n- Assigned team: {d['assigned_team']}\n"
                f"- Last updated: {d['last_updated']}\n- Raised by: {d['employee_name']}\n"
                f"- Description: {d['description']}")
    if tool == "create_purchase_request":
        return f"**Purchase request {d['request_id']}: {d['approval_status']}**\n\n{d['note']}"
    if tool == "get_department_report":
        if "purchase" in plan.explanation.lower() or "purchase" in plan.intent:
            pending = ", ".join(d["pending_purchase_request_ids"]) or "none"
            return (f"**{d['department']}: pending purchase requests**\n\n"
                    f"- Pending requests: {d['pending_purchase_requests']} ({pending})\n"
                    f"- Total pending value: {d['pending_purchase_value_gbp']:,.2f} GBP")
        return (f"**{d['department']} department report**\n\n"
                f"- Employees: {d['employee_count']}\n- Open support tickets: {d['open_support_tickets']}\n"
                f"- Pending purchase requests: {d['pending_purchase_requests']}\n\n{d['department_summary']}")
    if tool == "search_internal_knowledge":
        if not d.get("articles"):
            return d.get("message", "No matching article found.")
        return "\n\n---\n\n".join(
            f"**{a['article_id']} - {a['title']}**\n\n{a['description']}\n\n*Recommended action:* {a['recommended_action']}"
            for a in d["articles"])
    return str(d)


def answer_question(question: str, tools: list[ToolInfo], selector: ToolSelector | None = None) -> AssistantReply:
    """Choose a tool for the question, run it through MCP, and format the answer."""
    selector = selector or DeterministicSelector()
    plan = selector.plan(question, tools)
    if plan.clarification or not plan.tool:
        return AssistantReply(question, selector.label, plan, None, plan.clarification or "Nothing to run.")

    available = {t.name for t in tools}
    if plan.tool not in available:
        plan.clarification = (f"The MCP server did not offer the tool '{plan.tool}'. "
                              f"Tools offered: {', '.join(sorted(available))}.")
        return AssistantReply(question, selector.label, plan, None, plan.clarification)

    result = call_tool(plan.tool, plan.arguments)
    return AssistantReply(question, selector.label, plan, result, _format_answer(plan, result))

