"""Terminal chat client for GitHub.

The app starts server.py as an MCP server over stdio, discovers its tools through
the MCP protocol, and gives them to OpenAI. Every GitHub call goes through the MCP
server's tools; this file never imports github_tools.

Usage:
    python app.py                     # read-only tools
    python app.py --allow-create      # also allow create_issue
"""

import asyncio
import json
import os
import sys

from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import OpenAI

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
MAX_TOOL_ROUNDS = 5
WRITE_TOOLS = {"create_issue"}


def system_prompt(default_repo: str | None) -> str:
    repo_line = (
        f"The user's default repository is {default_repo}. "
        if default_repo
        else "No default repository is set; ask the user for owner and repo when needed. "
    )
    return (
        "You are an assistant for GitHub repositories. "
        + repo_line
        + "Use the provided tools to fetch real data; never invent issues, repos or numbers. "
        "Keep answers concise and include links when tools return them."
    )


def mcp_result_text(result) -> str:
    parts = [c.text for c in result.content if getattr(c, "text", None)]
    text = "\n".join(parts) if parts else "(no output)"
    is_error = getattr(result, "isError", None) or getattr(result, "is_error", False)
    return f"Error: {text}" if is_error else text


def tool_schema(tool) -> dict:
    # mcp 1.x uses inputSchema; mcp 2.x uses input_schema.
    schema = getattr(tool, "inputSchema", None) or getattr(tool, "input_schema", None)
    return schema or {"type": "object", "properties": {}}


async def run_turn(session: ClientSession, client: OpenAI, messages: list[dict], tools: list[dict]) -> str:
    """Run one user turn. Tool calls are executed via the MCP session."""
    for _ in range(MAX_TOOL_ROUNDS):
        kwargs = {"model": OPENAI_MODEL, "messages": messages}
        if tools:
            kwargs["tools"] = tools
        msg = client.chat.completions.create(**kwargs).choices[0].message
        messages.append(msg.model_dump(exclude_none=True))

        if not msg.tool_calls:
            return msg.content or ""

        for call in msg.tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
                result = await session.call_tool(call.function.name, arguments=args)
                output = mcp_result_text(result)
            except Exception as exc:
                output = f"Error: {exc}"
            preview = " ".join(output.split())[:120]
            print(f"  [tool] {call.function.name} -> {preview}")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": output})

    return "Stopped after too many tool calls. Try a more specific question."


def to_openai_tools(mcp_tools, allow_create: bool) -> list[dict]:
    result = []
    for tool in mcp_tools:
        if tool.name in WRITE_TOOLS and not allow_create:
            continue
        result.append(
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool_schema(tool),
                },
            }
        )
    return result


async def main() -> None:
    allow_create = "--allow-create" in sys.argv
    if not OPENAI_API_KEY:
        sys.exit("OPENAI_API_KEY is not set. Add it to .env and run again.")

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[os.path.join(BASE_DIR, "server.py")],
        cwd=BASE_DIR,
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            tools = to_openai_tools(listed.tools, allow_create)
            print(f"Connected to MCP server. Tools: {', '.join(t['function']['name'] for t in tools)}")
            print(f"Model: {OPENAI_MODEL} | create_issue: {'on' if allow_create else 'off'}")
            print("Type a question, or 'exit' to quit.\n")

            default_repo = os.getenv("DEFAULT_REPO", "").strip() or None
            client = OpenAI(api_key=OPENAI_API_KEY)
            messages = [{"role": "system", "content": system_prompt(default_repo)}]

            while True:
                try:
                    user = input("You> ").strip()
                except (EOFError, KeyboardInterrupt):
                    break
                if not user:
                    continue
                if user.lower() in {"exit", "quit"}:
                    break

                messages.append({"role": "user", "content": user})
                try:
                    answer = await run_turn(session, client, messages, tools)
                except Exception as exc:
                    answer = f"Request failed: {exc}"
                print(f"\nAssistant> {answer}\n")


if __name__ == "__main__":
    asyncio.run(main())
