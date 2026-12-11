"""OpenAI tool calling for the AI Assistant (optional).

Only this file talks to OpenAI. The OpenAI model reads the question and the list of
MCP tools, then chooses one tool. mcp_client.py then calls that tool on the MCP server.
No key is set in this file: the key comes from the .env file (see README.md).
"""

from __future__ import annotations

import json
from typing import Any

from mcp_client import Plan, ToolInfo

SYSTEM_PROMPT = (
    "You are the operations assistant for GlobalTech Services. "
    "If the user's request matches one of the available tools, call exactly one tool. "
    "Use only the IDs the user actually gave you; never invent IDs. "
    "For support tickets: if the user gives an employee ID, call create_support_ticket right away. "
    "Choose the category (Hardware, Software, Network, Access/Account, Email or Other) and the priority "
    "(Low, Medium, High or Critical) yourself from the issue text, using Medium if no priority is stated. "
    "Use the user's own words as the description. Do not ask for details that are already present or can be inferred. "
    "Only if the employee ID is missing, do not call a tool; reply in one short sentence asking for it."
)


class OpenAIToolSelector:
    """Lets an OpenAI model choose the MCP tool using native tool calling."""

    def __init__(self, client: Any, model: str) -> None:
        self._client = client
        self._model = model
        self.label = f"OpenAI tool calling (model: {model})"

    def plan(self, question: str, tools: list[ToolInfo]) -> Plan:
        tool_specs = [
            {"type": "function", "function": {
                "name": t.name, "description": t.description,
                "parameters": t.input_schema or {"type": "object", "properties": {}}}}
            for t in tools
        ]
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": question}],
            tools=tool_specs,
            tool_choice="auto",
            # temperature=0,
        )
        message = response.choices[0].message
        if message.tool_calls:
            call = message.tool_calls[0]
            name = call.function.name
            return Plan(intent=name, tool=name, arguments=json.loads(call.function.arguments or "{}"),
                        explanation="Tool chosen by the OpenAI model through tool calling.")
        text = (message.content or "").strip()
        return Plan(intent="unknown", clarification=text or "Please rephrase your question.")


def make_openai_selector(api_key: str, model: str) -> OpenAIToolSelector:
    """Create the selector with a real OpenAI client. The key is never printed or logged."""
    from openai import OpenAI  # imported here so the app still runs without the package

    client = OpenAI(api_key=api_key, timeout=20.0, max_retries=1)
    return OpenAIToolSelector(client, model)
