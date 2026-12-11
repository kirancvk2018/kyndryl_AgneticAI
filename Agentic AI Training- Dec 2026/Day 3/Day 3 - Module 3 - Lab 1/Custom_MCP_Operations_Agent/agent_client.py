"""
agent_client.py - An AI agent that answers operations questions using an MCP tool.

THE FLOW (what happens when you type a question):

    You type a question
          |
          v
    This Python agent client  --->  OpenAI Responses API (the "brain")
                                          |
                                          | "I need get_operations_kpis"
                                          v
    This client calls the tool through the MCP client connection
          |
          v
    mcp_server.py (FastMCP server) reads data/operations_data.json
          |
          v
    The result goes back to the OpenAI Responses API
          |
          v
    The AI writes a natural-language answer for you

HOW THE PIECES FIT TOGETHER:
    1. This file starts mcp_server.py as a child process (STDIO transport).
    2. The MCP client (ClientSession) asks the server "which tools do you have?"
       using the tools/list operation.
    3. We convert each MCP tool into an OpenAI "function" tool definition.
    4. We send your question plus those tool definitions to the Responses API.
    5. If the model wants a tool, it returns a "function_call" item. We run that
       tool through the MCP client and send the result back as a
       "function_call_output" item.
    6. The model then writes the final answer.
    7. Each answer stores a response ID, and the next question sends that ID as
       previous_response_id. This gives the conversation memory.
"""

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import OpenAI

# The MCP server file we will launch automatically (same folder as this file).
SERVER_SCRIPT_PATH = Path(__file__).resolve().parent / "mcp_server.py"

# Instructions that tell the model how to behave. These are sent with every request.
AGENT_INSTRUCTIONS = """
You are an Operations Management Assistant.
- Use the get_operations_kpis tool whenever the user asks about operational
  numbers, KPIs, work orders, SLA compliance or resolution time.
- Base every number you state on the tool result. Never invent figures.
- Answer in clear, business-friendly language. Keep answers short unless
  the user asks for detail.
- Remind the user, when relevant, that the data is a simulated training dataset.
"""


def load_configuration() -> tuple[str, str]:
    """Load the API key and model name from the .env file (or environment)."""
    load_dotenv(Path(__file__).resolve().parent / ".env")

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key or api_key == "your_openai_api_key_here":
        print("ERROR: OPENAI_API_KEY is missing.")
        print("Copy .env.example to .env and paste your own OpenAI API key into it.")
        sys.exit(1)

    # The model is configurable. If OPENAI_MODEL is not set, use gpt-4.1-mini.
    model_name = os.getenv("OPENAI_MODEL", "gpt-4.1-mini").strip()
    return api_key, model_name


def convert_mcp_tool_to_openai_tool(mcp_tool: Any) -> dict[str, Any]:
    """
    Convert one MCP tool definition into an OpenAI Responses API function tool.

    MCP tools describe their inputs with a JSON Schema called inputSchema.
    OpenAI function tools use the same JSON Schema idea under "parameters",
    so we copy the schema across. This keeps the tool definition dynamic:
    nothing about get_operations_kpis is hardcoded in this file.
    """
    input_schema = mcp_tool.inputSchema or {}
    return {
        "type": "function",
        "name": mcp_tool.name,
        "description": mcp_tool.description or "",
        "parameters": {
            "type": "object",
            "properties": input_schema.get("properties", {}),
            "required": input_schema.get("required", []),
        },
        "strict": False,
    }


def extract_text_from_tool_result(tool_result: Any) -> str:
    """Pull the readable text out of an MCP tool result."""
    text_parts = [
        item.text for item in tool_result.content if getattr(item, "type", "") == "text"
    ]
    text = "\n".join(text_parts) if text_parts else "The tool returned no text."
    if tool_result.isError:
        text = f"TOOL ERROR: {text}"
    return text


async def run_tool_cycle(
    openai_client: OpenAI,
    model_name: str,
    mcp_session: ClientSession,
    openai_tools: list[dict[str, Any]],
    user_input: Any,
    previous_response_id: str | None,
) -> Any:
    """
    Send one user message to the model and keep going until it stops asking for tools.

    Returns the final Responses API response object.
    """
    # Step A: send the user's question (and the tool definitions) to the model.
    response = openai_client.responses.create(
        model=model_name,
        instructions=AGENT_INSTRUCTIONS,
        input=user_input,
        tools=openai_tools,
        previous_response_id=previous_response_id,
    )

    # Step B: if the model asked to call a function, run it and send back the result.
    # The model may ask for several tools in a row, so we loop until it is finished.
    while True:
        function_calls = [item for item in response.output if item.type == "function_call"]
        if not function_calls:
            break  # No more tool requests: the model has written its answer.

        tool_outputs = []
        for function_call in function_calls:
            print(f"   [Agent is calling MCP tool: {function_call.name}]")

            # The model sends arguments as a JSON string, e.g. "{}".
            try:
                arguments = json.loads(function_call.arguments or "{}")
            except json.JSONDecodeError:
                arguments = {}

            # Run the real tool on the MCP server through our MCP client session.
            mcp_result = await mcp_session.call_tool(function_call.name, arguments)
            tool_outputs.append(
                {
                    "type": "function_call_output",
                    "call_id": function_call.call_id,  # links result to the request
                    "output": extract_text_from_tool_result(mcp_result),
                }
            )

        # Step C: send the tool results back. previous_response_id keeps the context.
        response = openai_client.responses.create(
            model=model_name,
            instructions=AGENT_INSTRUCTIONS,
            input=tool_outputs,
            tools=openai_tools,
            previous_response_id=response.id,
        )

    return response


async def chat_loop(
    openai_client: OpenAI,
    model_name: str,
    mcp_session: ClientSession,
    openai_tools: list[dict[str, Any]],
) -> None:
    """Ask questions in a loop until the user types 'exit'."""
    previous_response_id: str | None = None  # empty at the start of the session

    print("\nAsk me about operations KPIs. Type 'exit' to quit.")
    while True:
        # input() is blocking, so run it in a thread to keep the event loop happy.
        user_text = (await asyncio.to_thread(input, "\nYou: ")).strip()
        if not user_text:
            continue
        if user_text.lower() == "exit":
            print("Goodbye!")
            break

        try:
            response = await run_tool_cycle(
                openai_client,
                model_name,
                mcp_session,
                openai_tools,
                user_text,
                previous_response_id,
            )
            # Remember this response so the next question continues the conversation.
            previous_response_id = response.id
            print(f"\nAgent: {response.output_text}")
        except Exception as error:  # Keep the session alive if one question fails.
            print(f"\nERROR while answering: {error}")
            print("Try the question again, or type 'exit' to quit.")


async def main() -> None:
    api_key, model_name = load_configuration()
    openai_client = OpenAI(api_key=api_key)

    # Describe how to start the MCP server. We use the same Python interpreter
    # that is running this file, so the same installed packages are available.
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_SCRIPT_PATH)],
    )

    print("Starting and connecting to the MCP server (STDIO)...")
    try:
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as mcp_session:
                # Handshake: the MCP client and server agree on protocol details.
                await mcp_session.initialize()

                # Discover the tools the server offers (MCP "tools/list").
                tools_response = await mcp_session.list_tools()
                print("\nDiscovered MCP tools:")
                for tool in tools_response.tools:
                    print(f"  - {tool.name}: {tool.description}")

                openai_tools = [
                    convert_mcp_tool_to_openai_tool(tool) for tool in tools_response.tools
                ]

                await chat_loop(openai_client, model_name, mcp_session, openai_tools)
    except Exception as error:
        print(f"\nERROR: Could not connect to the MCP server: {error}")
        print("Check that mcp_server.py is in the same folder and the packages are installed.")
        sys.exit(1)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nStopped by user.")
