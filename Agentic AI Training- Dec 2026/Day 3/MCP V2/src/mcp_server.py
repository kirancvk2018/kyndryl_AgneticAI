"""GlobalTech Operations MCP Server (stateless Streamable HTTP).

Start it with:  python src/mcp_server.py
Address:        http://127.0.0.1:8000/mcp

This file only handles MCP protocol details: tool names, descriptions and input
rules. The work itself happens in business_logic.py.

stateless_http=True means the server keeps no session between requests.
Every request is handled on its own.
"""

from __future__ import annotations

import ctypes
import os
import threading
import time
from typing import Annotated, Any

import uvicorn
from mcp.server.mcpserver import MCPServer
from pydantic import Field

import business_logic as bl
from business_logic import DEPARTMENTS, MCP_HOST, MCP_PATH, MCP_PORT, TICKET_CATEGORIES, TICKET_PRIORITIES, get_logger

log = get_logger("mcp_server")

mcp = MCPServer(
    "GlobalTech Operations MCP Server",
    instructions="Enterprise operations tools for GlobalTech Services (fictional sample data).",
)


def _run(tool_name: str, func, **kwargs: Any) -> dict[str, Any]:
    """Run one business function, log the call and return its result."""
    started = time.perf_counter()
    log.info("Request received | tool=%s | args=%s", tool_name, kwargs)
    result = func(**kwargs)
    elapsed = (time.perf_counter() - started) * 1000
    log.info("Response sent | tool=%s | status=%s %s | %.1f ms",
             tool_name, result.get("status"), result.get("error_code", ""), elapsed)
    return result


@mcp.tool()
def get_employee_details(
    employee_id: Annotated[str, Field(description="Employee ID, for example EMP1001", examples=["EMP1001"])],
) -> dict[str, Any]:
    """Look up an employee's name, department, designation, location and manager by Employee ID."""
    return _run("get_employee_details", bl.get_employee_details, employee_id=employee_id)


@mcp.tool()
def create_support_ticket(
    employee_id: Annotated[str, Field(description="Employee raising the ticket, for example EMP1002")],
    category: Annotated[str, Field(description=f"Issue category. One of: {', '.join(TICKET_CATEGORIES)}")],
    description: Annotated[
        str, Field(description="What is going wrong, in 10 to 500 characters", min_length=1, max_length=500)
    ],
    priority: Annotated[str, Field(description=f"Priority. One of: {', '.join(TICKET_PRIORITIES)}")],
) -> dict[str, Any]:
    """Create a new IT support ticket. Returns the ticket ID, its status and the assigned team."""
    return _run("create_support_ticket", bl.create_support_ticket,
                employee_id=employee_id, category=category, description=description, priority=priority)


@mcp.tool()
def get_ticket_status(
    ticket_id: Annotated[str, Field(description="Ticket ID, for example TKT1001", examples=["TKT1001"])],
) -> dict[str, Any]:
    """Check an IT support ticket. Returns its details, current status, assigned team and last update date."""
    return _run("get_ticket_status", bl.get_ticket_status, ticket_id=ticket_id)


@mcp.tool()
def create_purchase_request(
    employee_id: Annotated[str, Field(description="Employee requesting the purchase, for example EMP1001")],
    item_name: Annotated[str, Field(description="Name of the item to buy")],
    quantity: Annotated[int, Field(description="Number of items, 1 to 100", ge=1, le=100)],
    business_justification: Annotated[str, Field(description="Why the business needs this item (10 to 500 characters)")],
    estimated_cost: Annotated[float, Field(description="Total estimated cost in GBP", gt=0, le=100000)],
) -> dict[str, Any]:
    """Submit a purchase request. Returns the request ID, approval status and request details."""
    return _run("create_purchase_request", bl.create_purchase_request, employee_id=employee_id,
                item_name=item_name, quantity=quantity, business_justification=business_justification,
                estimated_cost=estimated_cost)


@mcp.tool()
def get_department_report(
    department: Annotated[str, Field(description=f"Department name. One of: {', '.join(DEPARTMENTS)}")],
) -> dict[str, Any]:
    """Get operational statistics for a department: employee count, open tickets, pending purchase requests and a summary."""
    return _run("get_department_report", bl.get_department_report, department=department)


@mcp.tool()
def search_internal_knowledge(
    query: Annotated[str, Field(description="A question or keyword, for example 'vpn' or 'reset password'",
                                min_length=2, max_length=200)],
) -> dict[str, Any]:
    """Search internal knowledge articles. Returns matching titles, descriptions and recommended actions."""
    return _run("search_internal_knowledge", bl.search_internal_knowledge, query=query)


# The web application for the MCP server. stateless_http=True is the key setting.
app = mcp.streamable_http_app(stateless_http=True, json_response=True)


def _process_alive(pid: int) -> bool:
    """Is the process with this ID still running?"""
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    SYNCHRONIZE = 0x00100000
    WAIT_TIMEOUT = 0x102
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(SYNCHRONIZE, False, pid)
    if not handle:
        return False
    try:
        return kernel32.WaitForSingleObject(handle, 0) == WAIT_TIMEOUT
    finally:
        kernel32.CloseHandle(handle)


def _exit_when_parent_stops(parent_pid: int) -> None:
    """The web application starts this server. If the web application stops for any reason
    (Ctrl+C, closing the window, a crash), this server stops too."""
    while _process_alive(parent_pid):
        time.sleep(1)
    log.info("Web application stopped (process %s). Operations server stopping.", parent_pid)
    os._exit(0)


if __name__ == "__main__":
    parent = os.getenv("GLOBALTECH_PARENT_PID", "")
    if parent.isdigit():
        threading.Thread(target=_exit_when_parent_stops, args=(int(parent),), daemon=True).start()
    log.info("MCP server starting on http://%s:%s%s (stateless Streamable HTTP)", MCP_HOST, MCP_PORT, MCP_PATH)
    uvicorn.run(app, host=MCP_HOST, port=MCP_PORT, log_level="warning")
