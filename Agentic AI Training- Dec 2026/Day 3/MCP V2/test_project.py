"""Tests for the GlobalTech Operations Assistant (connection, assistant and web page).

Run:  python -m unittest test_project -v

The business tools themselves are not unit-tested here. The tests start their own
MCP server on other ports, so they do not disturb a
running demo. No real OpenAI request is made: the OpenAI path uses a fake client.
"""

import asyncio
import json
import os
import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

PROJECT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "src"))

import httpx  # noqa: E402
from mcp import Client  # noqa: E402

import business_logic as bl  # noqa: E402
from mcp_client import (  # noqa: E402
    FALLBACK_LABEL,
    DeterministicSelector,
    ResilientSelector,
    ToolInfo,
    answer_question,
    describe_mode,
    discover_tools,
    get_selector,
)
from openai_client import OpenAIToolSelector  # noqa: E402

MCP_TEST_PORT = 8011
TEST_URL = f"http://127.0.0.1:{MCP_TEST_PORT}/mcp"
EXPECTED_TOOLS = {
    "get_employee_details", "create_support_ticket", "get_ticket_status",
    "create_purchase_request", "get_department_report", "search_internal_knowledge",
}
TOOLS = [
    ToolInfo("get_employee_details", "Look up an employee.", {"type": "object", "properties": {"employee_id": {"type": "string"}}}),
    ToolInfo("get_ticket_status", "Check a ticket.", {"type": "object", "properties": {"ticket_id": {"type": "string"}}}),
]


def _port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def _wait_for_port(port: int, seconds: float = 30) -> bool:
    deadline = time.time() + seconds
    while time.time() < deadline:
        if _port_open(port):
            return True
        time.sleep(0.3)
    return False


def _raw_call(name, arguments, meta=True, version_header="2026-07-28"):
    params = {"name": name, "arguments": arguments}
    if meta:
        params["_meta"] = {
            "io.modelcontextprotocol/protocolVersion": "2026-07-28",
            "io.modelcontextprotocol/clientInfo": {"name": "unit-test", "version": "1.0"},
            "io.modelcontextprotocol/clientCapabilities": {},
        }
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
               "Mcp-Method": "tools/call", "Mcp-Name": name}
    if version_header:
        headers["MCP-Protocol-Version"] = version_header
    return httpx.post(TEST_URL, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params},
                      headers=headers, timeout=10)


def _stop(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


# ===========================================================================
# 1. MCP server: startup, negotiation, the six tools are offered, errors
# ===========================================================================
class McpServerTests(unittest.TestCase):
    server = None

    @classmethod
    def setUpClass(cls):
        bl.MCP_URL = TEST_URL
        cls.server_log = open(PROJECT / "logs" / "test_server.log", "w", encoding="utf-8")
        cls.server = subprocess.Popen(
            [sys.executable, str(PROJECT / "src" / "mcp_server.py")], cwd=PROJECT,
            env={**os.environ, "MCP_PORT": str(MCP_TEST_PORT)},
            stdout=cls.server_log, stderr=subprocess.STDOUT)
        if not _wait_for_port(MCP_TEST_PORT, 20):
            raise RuntimeError("Test MCP server did not start")

    @classmethod
    def tearDownClass(cls):
        _stop(cls.server)
        cls.server_log.close()

    def test_server_listens_and_negotiates_2026_07_28(self):
        self.assertTrue(_port_open(MCP_TEST_PORT))
        version, _, _, err = discover_tools()
        self.assertEqual(err, "")
        self.assertEqual(version, "2026-07-28")

    def test_auto_negotiation_also_selects_2026_07_28(self):
        async def run():
            async with Client(TEST_URL, mode="auto") as c:
                return c.protocol_version
        self.assertEqual(asyncio.run(run()), "2026-07-28")

    def test_bad_protocol_version_and_missing_meta_are_rejected(self):
        self.assertGreaterEqual(_raw_call("get_employee_details", {"employee_id": "EMP1001"}, version_header="1999-01-01").status_code, 400)
        resp = _raw_call("get_employee_details", {"employee_id": "EMP1001"}, meta=False)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("protocolVersion", resp.text)

    def test_discovery_lists_all_six_tools(self):
        _, _, tools, err = discover_tools()
        self.assertEqual(err, "")
        self.assertEqual({t.name for t in tools}, EXPECTED_TOOLS)
        for t in tools:
            self.assertTrue(t.description)
            self.assertIn("properties", t.input_schema)

    def test_unreachable_server_gives_friendly_message(self):
        saved = bl.MCP_URL
        bl.MCP_URL = "http://127.0.0.1:1/mcp"
        try:
            _, _, tools, err = discover_tools()
        finally:
            bl.MCP_URL = saved
        self.assertEqual(tools, [])
        self.assertIn("Cannot reach the MCP server", err)


# ===========================================================================
# 2. AI Assistant: keyword rules and OpenAI tool choice (simulated)
# ===========================================================================
def _tool_call_response(name, arguments):
    call = SimpleNamespace(function=SimpleNamespace(name=name, arguments=json.dumps(arguments)))
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(tool_calls=[call], content=None))])


def _text_response(text):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(tool_calls=None, content=text))])


class _FakeCompletions:
    def __init__(self, response=None, error=None):
        self.response, self.error, self.last_kwargs = response, error, None

    def create(self, **kwargs):
        self.last_kwargs = kwargs
        if self.error:
            raise self.error
        return self.response


def _fake_client(completions):
    return SimpleNamespace(chat=SimpleNamespace(completions=completions))


class KeywordRulesTests(unittest.TestCase):
    def route(self, text):
        return DeterministicSelector().plan(text, [])

    def test_example_questions_pick_the_right_tool(self):
        self.assertEqual(self.route("Who is employee EMP1001?").tool, "get_employee_details")
        p = self.route("Create an IT ticket for EMP1002.")
        self.assertEqual((p.tool, p.arguments["employee_id"]), ("create_support_ticket", "EMP1002"))
        p = self.route("What is the status of ticket TKT1001?")
        self.assertEqual((p.tool, p.arguments["ticket_id"]), ("get_ticket_status", "TKT1001"))
        p = self.route("Show pending purchase requests for Finance.")
        self.assertEqual((p.tool, p.arguments["department"]), ("get_department_report", "Finance"))
        self.assertEqual(self.route("Give me the Operations department report.").arguments["department"], "Operations")
        self.assertEqual(self.route("How do I connect to the VPN from home?").tool, "search_internal_knowledge")

    def test_missing_information_asks_a_question(self):
        self.assertIn("employee", self.route("Create a ticket, my laptop is broken").clarification.lower())
        self.assertIn("Who is employee", self.route("tell me a joke about penguins").clarification)

    def test_purchase_command_format(self):
        p = self.route("Create purchase request for EMP1004: item=Laptop stand; quantity=2; cost=120; justification=Needed for the new desk")
        self.assertEqual(p.tool, "create_purchase_request")
        self.assertEqual((p.arguments["quantity"], p.arguments["estimated_cost"]), (2, 120.0))

    def test_no_tools_offered_by_server_is_refused(self):
        reply = answer_question("Who is employee EMP1001?", tools=[])
        self.assertIsNone(reply.result)
        self.assertIn("did not offer", reply.plan.clarification)


class OpenAISelectorTests(unittest.TestCase):
    def test_tool_call_becomes_a_plan(self):
        comp = _FakeCompletions(_tool_call_response("get_employee_details", {"employee_id": "EMP1001"}))
        plan = OpenAIToolSelector(_fake_client(comp), "m").plan("Who is EMP1001?", TOOLS)
        self.assertEqual((plan.tool, plan.arguments), ("get_employee_details", {"employee_id": "EMP1001"}))

    def test_discovered_tools_are_sent_to_the_model(self):
        comp = _FakeCompletions(_text_response("Which employee?"))
        OpenAIToolSelector(_fake_client(comp), "test-model").plan("hello", TOOLS)
        self.assertEqual([t["function"]["name"] for t in comp.last_kwargs["tools"]], ["get_employee_details", "get_ticket_status"])
        self.assertEqual(comp.last_kwargs["tool_choice"], "auto")

    def test_plain_text_reply_becomes_clarification(self):
        comp = _FakeCompletions(_text_response("Which employee is this for?"))
        plan = OpenAIToolSelector(_fake_client(comp), "m").plan("make a ticket", TOOLS)
        self.assertIsNone(plan.tool)
        self.assertEqual(plan.clarification, "Which employee is this for?")

    def test_failure_falls_back_to_keyword_rules(self):
        primary = OpenAIToolSelector(_fake_client(_FakeCompletions(error=ConnectionError("network down"))), "m")
        resilient = ResilientSelector(primary, DeterministicSelector())
        plan = resilient.plan("Who is employee EMP1001?", TOOLS)
        self.assertEqual(plan.tool, "get_employee_details")
        self.assertIn("ConnectionError", plan.explanation)
        self.assertEqual(resilient.label, FALLBACK_LABEL + " (OpenAI call failed)")

    def test_success_keeps_the_openai_label(self):
        comp = _FakeCompletions(_tool_call_response("get_ticket_status", {"ticket_id": "TKT1001"}))
        primary = OpenAIToolSelector(_fake_client(comp), "m")
        resilient = ResilientSelector(primary, DeterministicSelector())
        resilient.plan("status?", TOOLS)
        self.assertEqual(resilient.label, primary.label)

    def test_no_key_uses_keyword_rules(self):
        with mock.patch.object(bl, "OPENAI_API_KEY", ""):
            self.assertIsInstance(get_selector(), DeterministicSelector)
            self.assertEqual(describe_mode(), FALLBACK_LABEL)

    def test_key_selects_openai_and_is_never_displayed(self):
        secret = "sk-test-SECRET-VALUE-123"
        with mock.patch.object(bl, "OPENAI_API_KEY", secret):
            self.assertIsInstance(get_selector(), ResilientSelector)
            self.assertNotIn(secret, describe_mode())
            self.assertNotIn(secret, get_selector().label)


# ===========================================================================
# 3. Terminal command: the operations server runs during a command, then stops
# ===========================================================================
ASSISTANT_TEST_PORT = 8013


class OperationsServerTests(unittest.TestCase):
    def test_server_runs_during_a_command_and_stops_afterwards(self):
        import assistant

        with mock.patch.dict(os.environ, {"MCP_PORT": str(ASSISTANT_TEST_PORT)}), \
                mock.patch.object(bl, "MCP_PORT", ASSISTANT_TEST_PORT):
            self.assertFalse(_port_open(ASSISTANT_TEST_PORT))
            with assistant.operations_server() as proc:
                self.assertTrue(_wait_for_port(ASSISTANT_TEST_PORT, 20))
                self.assertIsNone(proc.poll())
            proc.wait(timeout=15)
        self.assertIsNotNone(proc.poll())

if __name__ == "__main__":
    unittest.main()
