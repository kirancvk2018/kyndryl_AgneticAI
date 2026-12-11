"""GlobalTech Enterprise Operations Assistant - run it from the terminal.

Run these commands in the project folder:

    python assistant.py ask "Who is employee EMP1001?"
    python assistant.py chat
    python assistant.py tools

The operations server (src/mcp_server.py) starts by itself for each command and
stops again when the command ends. Nothing needs to be started separately.
"""

from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT / "src"))

import business_logic as bl  # noqa: E402
from mcp_client import answer_question, describe_mode, discover_tools, get_selector  # noqa: E402

SERVER_SCRIPT = PROJECT / "src" / "mcp_server.py"


def _port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex((bl.MCP_HOST, port)) == 0


@contextmanager
def operations_server():
    """Make sure the operations server is running. Stop it again when the command ends.

    If a server is already running on the port (for example, one started in another
    terminal), it is used and left running.
    """
    if _port_open(bl.MCP_PORT):
        yield None
        return
    log_path = bl.LOG_FILE.parent / "server_console.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as console:
        # The server watches this process ID and stops itself if this command stops.
        env = {**os.environ, "GLOBALTECH_PARENT_PID": str(os.getpid())}
        proc = subprocess.Popen([sys.executable, str(SERVER_SCRIPT)], cwd=PROJECT, env=env,
                                stdout=console, stderr=subprocess.STDOUT)
        try:
            deadline = time.time() + 30
            while not _port_open(bl.MCP_PORT):
                if proc.poll() is not None:
                    raise RuntimeError(f"The operations server stopped at start-up. See {log_path}")
                if time.time() > deadline:
                    raise RuntimeError("The operations server did not start within 30 seconds.")
                time.sleep(0.3)
            yield proc
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()


def cmd_tools() -> int:
    _, _, tools, err = discover_tools()
    if err:
        print(err)
        return 1
    for tool in tools:
        print(f"{tool.name}: {tool.description}")
    return 0


def cmd_ask(question: str) -> int:
    _, _, tools, err = discover_tools()
    if err:
        print(err)
        return 1
    print(f"AI mode: {describe_mode()}\n")
    reply = answer_question(question, tools, get_selector())
    print(reply.answer_markdown)
    return 0


def cmd_chat() -> int:
    _, _, tools, err = discover_tools()
    if err:
        print(err)
        return 1
    print("GlobalTech Operations Assistant. Type a question and press Enter.")
    print("Type exit to stop.")
    print("If the assistant asks for more details, answer in the next line. Type cancel to start again.")
    print(f"AI mode: {describe_mode()}")
    pending = ""  # the unfinished request, kept while the assistant asks for missing details
    while True:
        try:
            typed = input("\nYou> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if typed.lower() in ("exit", "quit"):
            break
        if not typed:
            continue
        if typed.lower() == "cancel":
            pending = ""
            print("\nAssistant> Cancelled. What would you like to do?")
            continue
        question = f"{pending} {typed}".strip() if pending else typed
        reply = answer_question(question, tools, get_selector())
        # A create request that is still missing details is kept for the next line.
        is_create = any(word in question.lower() for word in ("create", "raise", "submit", "make", "log "))
        pending = question if (reply.result is None and is_create) else ""
        print(f"\nAssistant> {reply.answer_markdown}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="assistant.py", description="GlobalTech Enterprise Operations Assistant")
    commands = parser.add_subparsers(dest="command", required=True)
    ask = commands.add_parser("ask", help="ask one question, for example: ask Who is employee EMP1001?")
    ask.add_argument("question", nargs="+", help="the question, in plain English")
    commands.add_parser("chat", help="ask questions one after another (type exit to stop)")
    commands.add_parser("tools", help="list the six business tools the server offers")
    args = parser.parse_args(argv)

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        with operations_server():
            if args.command == "tools":
                return cmd_tools()
            if args.command == "ask":
                return cmd_ask(" ".join(args.question))
            return cmd_chat()
    except RuntimeError as exc:
        print(f"Error: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
