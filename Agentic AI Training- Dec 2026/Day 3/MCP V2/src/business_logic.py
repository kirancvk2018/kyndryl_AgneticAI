"""Settings, company rules and data storage for GlobalTech Services.

This file holds the settings (addresses, departments, optional OpenAI key), the
business rules and the sample company data. It knows nothing about web pages.
The MCP server (mcp_server.py) exposes the business functions as tools. Each
function returns a dictionary:

    success: {"status": "success", ...}
    failure: {"status": "error", "error_code": "...", "message": "..."}

Data storage: the sample company data is inside this file (SEED_JSON).
New tickets and purchase requests are saved to data/runtime_store.json.
Delete that file to reset the demo.

Settings can be changed in a file named .env (copy .env.example to .env).
The demo works with the defaults below. No API key is required.
"""

from __future__ import annotations

import json
import logging
import os
import re
import threading
from datetime import date
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# Network
MCP_HOST = os.getenv("MCP_HOST", "127.0.0.1")
MCP_PORT = int(os.getenv("MCP_PORT", "8000"))
MCP_PATH = os.getenv("MCP_PATH", "/mcp")
MCP_URL = f"http://{MCP_HOST}:{MCP_PORT}{MCP_PATH}"

# MCP protocol: the stateless revision (no handshake, no session ID)
MCP_PROTOCOL_VERSION = "2026-07-28"
MCP_TRANSPORT = "Streamable HTTP (stateless, JSON responses)"

# Files
RUNTIME_DATA_FILE = PROJECT_ROOT / "data" / "runtime_store.json"
LOG_FILE = PROJECT_ROOT / "logs" / "app.log"

# Business reference lists (shown in the web page drop-downs)
DEPARTMENTS = ["Finance", "Operations", "IT", "Human Resources"]
TICKET_CATEGORIES = ["Hardware", "Software", "Network", "Access/Account", "Email", "Other"]
TICKET_PRIORITIES = ["Low", "Medium", "High", "Critical"]

# Optional OpenAI tool calling. Leave blank to use the free keyword rules.
# The key is never printed, logged or shown on screen.
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()


def openai_key_configured() -> bool:
    """True if an OpenAI key is set. The key value itself is never returned."""
    return bool(OPENAI_API_KEY)


def get_logger(name: str) -> logging.Logger:
    """Logger that writes to the console and to logs/app.log."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s")
    logger.setLevel(logging.INFO)
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(fmt)
    console = logging.StreamHandler()
    console.setFormatter(fmt)
    logger.addHandler(file_handler)
    logger.addHandler(console)
    logger.propagate = False
    return logger


# ---------------------------------------------------------------------------
# Business rules
# ---------------------------------------------------------------------------
AUTO_APPROVAL_LIMIT_GBP = 500.00
CLOSED_TICKET_STATUSES = {"Resolved", "Closed"}
PENDING_PR_STATUS = "Pending Approval"
CATEGORY_TEAM = {
    "Hardware": "Hardware Support",
    "Software": "Application Support",
    "Network": "Network Team",
    "Access/Account": "IT Service Desk",
    "Email": "IT Service Desk",
    "Other": "IT Service Desk",
}

_EMP_RE = re.compile(r"^EMP\d{4}$")
_TKT_RE = re.compile(r"^TKT\d{4}$")
_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Data storage
# ---------------------------------------------------------------------------
def _write_seed() -> None:
    """Write the original sample data to the runtime file."""
    RUNTIME_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    RUNTIME_DATA_FILE.write_text(SEED_JSON, encoding="utf-8")


def _ensure_runtime_file() -> None:
    if not RUNTIME_DATA_FILE.exists():
        _write_seed()


def load_data() -> dict[str, Any]:
    """Read the whole data set from disk. Every request reads the file again (no memory between requests)."""
    with _lock:
        _ensure_runtime_file()
        with RUNTIME_DATA_FILE.open("r", encoding="utf-8") as fh:
            return json.load(fh)


def save_data(data: dict[str, Any]) -> None:
    """Write the whole data set back to disk."""
    with _lock:
        RUNTIME_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = RUNTIME_DATA_FILE.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
        tmp.replace(RUNTIME_DATA_FILE)


def reset_data() -> None:
    """Restore the original sample data."""
    with _lock:
        _write_seed()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _error(code: str, message: str) -> dict[str, Any]:
    return {"status": "error", "error_code": code, "message": message}


def _clean_id(value: Any) -> str:
    return str(value or "").strip().upper()


def _find_employee(data: dict, employee_id: str) -> dict | None:
    return next((e for e in data["employees"] if e["employee_id"] == employee_id), None)


def _employee_name(data: dict, employee_id: str) -> str:
    emp = _find_employee(data, employee_id)
    return emp["name"] if emp else "Unknown"


def _validate_employee_id(employee_id: Any) -> tuple[str, dict | None]:
    cleaned = _clean_id(employee_id)
    if not _EMP_RE.match(cleaned):
        return cleaned, _error("INVALID_INPUT", "Employee ID must look like EMP1001 (EMP followed by 4 digits).")
    return cleaned, None


def _validate_text(value: Any, label: str, min_len: int, max_len: int) -> tuple[str, dict | None]:
    text = str(value or "").strip()
    if len(text) < min_len or len(text) > max_len:
        return text, _error("INVALID_INPUT", f"{label} must be between {min_len} and {max_len} characters.")
    return text, None


# ---------------------------------------------------------------------------
# Tool 1: employee details
# ---------------------------------------------------------------------------
def get_employee_details(employee_id: str) -> dict[str, Any]:
    """Return the business profile of one employee (no personal or pay information)."""
    emp_id, err = _validate_employee_id(employee_id)
    if err:
        return err
    data = load_data()
    emp = _find_employee(data, emp_id)
    if not emp:
        return _error("EMPLOYEE_NOT_FOUND", f"No employee found with ID {emp_id}.")
    manager = _employee_name(data, emp["manager_id"]) if emp.get("manager_id") else "None (senior leader)"
    return {
        "status": "success",
        "employee_id": emp["employee_id"],
        "name": emp["name"],
        "department": emp["department"],
        "designation": emp["designation"],
        "location": emp["location"],
        "manager": manager,
    }


# ---------------------------------------------------------------------------
# Tool 2: create support ticket
# ---------------------------------------------------------------------------
def create_support_ticket(employee_id: str, category: str, description: str, priority: str) -> dict[str, Any]:
    """Create an IT support ticket for an existing employee."""
    emp_id, err = _validate_employee_id(employee_id)
    if err:
        return err
    cat = str(category or "").strip()
    matches = [c for c in TICKET_CATEGORIES if c.lower() == cat.lower()]
    if not matches:
        return _error("INVALID_INPUT", f"Category must be one of: {', '.join(TICKET_CATEGORIES)}.")
    pri = str(priority or "").strip().title()
    if pri not in TICKET_PRIORITIES:
        return _error("INVALID_INPUT", f"Priority must be one of: {', '.join(TICKET_PRIORITIES)}.")
    desc, err = _validate_text(description, "Issue description", 10, 500)
    if err:
        return err

    data = load_data()
    if not _find_employee(data, emp_id):
        return _error("EMPLOYEE_NOT_FOUND", f"No employee found with ID {emp_id}.")

    numbers = [int(t["ticket_id"][3:]) for t in data["support_tickets"]]
    new_id = f"TKT{max(numbers, default=1000) + 1:04d}"
    today = date.today().isoformat()
    team = CATEGORY_TEAM[matches[0]]
    data["support_tickets"].append({
        "ticket_id": new_id,
        "employee_id": emp_id,
        "category": matches[0],
        "description": desc,
        "priority": pri,
        "status": "Open",
        "assigned_team": team,
        "created_date": today,
        "last_updated": today,
    })
    save_data(data)
    return {
        "status": "success",
        "ticket_id": new_id,
        "ticket_status": "Open",
        "assigned_team": team,
        "confirmation": f"Ticket {new_id} was submitted for {_employee_name(data, emp_id)} and assigned to {team}.",
    }


# ---------------------------------------------------------------------------
# Tool 3: ticket status
# ---------------------------------------------------------------------------
def get_ticket_status(ticket_id: str) -> dict[str, Any]:
    """Return the details and current status of one ticket."""
    tid = _clean_id(ticket_id)
    if not _TKT_RE.match(tid):
        return _error("INVALID_INPUT", "Ticket ID must look like TKT1001 (TKT followed by 4 digits).")
    data = load_data()
    ticket = next((t for t in data["support_tickets"] if t["ticket_id"] == tid), None)
    if not ticket:
        return _error("TICKET_NOT_FOUND", f"No ticket found with ID {tid}.")
    return {
        "status": "success",
        "ticket_id": ticket["ticket_id"],
        "employee_name": _employee_name(data, ticket["employee_id"]),
        "category": ticket["category"],
        "description": ticket["description"],
        "priority": ticket["priority"],
        "current_status": ticket["status"],
        "assigned_team": ticket["assigned_team"],
        "last_updated": ticket["last_updated"],
    }


# ---------------------------------------------------------------------------
# Tool 4: purchase request
# ---------------------------------------------------------------------------
def create_purchase_request(
    employee_id: str, item_name: str, quantity: int, business_justification: str, estimated_cost: float
) -> dict[str, Any]:
    """Submit a purchase request. Up to 500 GBP is approved automatically; more waits for approval."""
    emp_id, err = _validate_employee_id(employee_id)
    if err:
        return err
    item, err = _validate_text(item_name, "Item name", 2, 100)
    if err:
        return err
    try:
        qty = int(quantity)
        cost = round(float(estimated_cost), 2)
    except (TypeError, ValueError):
        return _error("INVALID_INPUT", "Quantity must be a whole number and estimated cost must be a number.")
    if not 1 <= qty <= 100:
        return _error("INVALID_INPUT", "Quantity must be between 1 and 100.")
    if not 0.01 <= cost <= 100000:
        return _error("INVALID_INPUT", "Estimated cost must be between 0.01 and 100000 GBP.")
    justification, err = _validate_text(business_justification, "Business justification", 10, 500)
    if err:
        return err

    data = load_data()
    if not _find_employee(data, emp_id):
        return _error("EMPLOYEE_NOT_FOUND", f"No employee found with ID {emp_id}.")

    numbers = [int(r["request_id"][2:]) for r in data["purchase_requests"]]
    new_id = f"PR{max(numbers, default=2000) + 1:04d}"
    approval = "Approved" if cost <= AUTO_APPROVAL_LIMIT_GBP else PENDING_PR_STATUS
    data["purchase_requests"].append({
        "request_id": new_id,
        "employee_id": emp_id,
        "item_name": item,
        "quantity": qty,
        "business_justification": justification,
        "estimated_cost": cost,
        "approval_status": approval,
        "submitted_date": date.today().isoformat(),
    })
    save_data(data)
    return {
        "status": "success",
        "request_id": new_id,
        "approval_status": approval,
        "request_details": {
            "employee_name": _employee_name(data, emp_id),
            "item_name": item,
            "quantity": qty,
            "estimated_cost_gbp": cost,
            "business_justification": justification,
        },
        "note": (
            "Approved automatically because the cost is within the 500 GBP limit."
            if approval == "Approved"
            else "Sent to the manager and finance for approval because the cost is over 500 GBP."
        ),
    }


# ---------------------------------------------------------------------------
# Tool 5: department report
# ---------------------------------------------------------------------------
def get_department_report(department: str) -> dict[str, Any]:
    """Return operational statistics for one department."""
    name = str(department or "").strip()
    match = next((d for d in DEPARTMENTS if d.lower() == name.lower()), None)
    if not match:
        return _error("DEPARTMENT_NOT_FOUND", f"Department must be one of: {', '.join(DEPARTMENTS)}.")

    data = load_data()
    dept_emp_ids = {e["employee_id"] for e in data["employees"] if e["department"] == match}
    open_tickets = [
        t["ticket_id"] for t in data["support_tickets"]
        if t["employee_id"] in dept_emp_ids and t["status"] not in CLOSED_TICKET_STATUSES
    ]
    pending = [
        r for r in data["purchase_requests"]
        if r["employee_id"] in dept_emp_ids and r["approval_status"] == PENDING_PR_STATUS
    ]
    pending_value = round(sum(r["estimated_cost"] for r in pending), 2)
    summary = (
        f"{match} has {len(dept_emp_ids)} employees, {len(open_tickets)} open support ticket(s) "
        f"and {len(pending)} pending purchase request(s) worth {pending_value:,.2f} GBP."
    )
    return {
        "status": "success",
        "department": match,
        "employee_count": len(dept_emp_ids),
        "open_support_tickets": len(open_tickets),
        "open_ticket_ids": open_tickets,
        "pending_purchase_requests": len(pending),
        "pending_purchase_request_ids": [r["request_id"] for r in pending],
        "pending_purchase_value_gbp": pending_value,
        "department_summary": summary,
    }


# ---------------------------------------------------------------------------
# Tool 6: knowledge search
# ---------------------------------------------------------------------------
def search_internal_knowledge(query: str) -> dict[str, Any]:
    """Search the internal knowledge articles by keyword. Best matches first."""
    text = str(query or "").strip().lower()
    if len(text) < 2:
        return _error("INVALID_INPUT", "Search text must contain at least 2 characters.")
    if len(text) > 200:
        return _error("INVALID_INPUT", "Search text must be 200 characters or fewer.")

    words = set(re.findall(r"[a-z0-9\-]+", text))
    data = load_data()
    scored = []
    for art in data["knowledge_articles"]:
        score = sum(2 for kw in art["keywords"] if kw in text)
        score += sum(1 for w in words if len(w) > 2 and w in (art["title"] + " " + art["description"]).lower())
        if score > 0:
            scored.append((score, art))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    results = [
        {
            "article_id": a["article_id"],
            "title": a["title"],
            "description": a["description"],
            "recommended_action": a["recommended_action"],
            "relevance_score": s,
        }
        for s, a in scored[:3]
    ]
    if not results:
        return {
            "status": "success",
            "match_count": 0,
            "articles": [],
            "message": "No matching article found. Raise a support ticket so the IT Service Desk can help.",
        }
    return {"status": "success", "match_count": len(results), "articles": results}

# ---------------------------------------------------------------------------
# Sample company data (fictional). Written to data/runtime_store.json on first run.
# ---------------------------------------------------------------------------
SEED_JSON = r'''{
  "company": "GlobalTech Services (fictional)",
  "as_of_date": "2026-12-04",
  "departments": [
    {"name": "Finance", "head": "Marcus Lee", "description": "Budgeting, payroll processing, accounts payable and receivable, financial reporting."},
    {"name": "Operations", "head": "Olivia Grant", "description": "Logistics, service delivery, facilities and day-to-day operational performance."},
    {"name": "IT", "head": "Daniel Okoro", "description": "Laptops, business applications, networks, accounts and the IT Service Desk."},
    {"name": "Human Resources", "head": "James Walker", "description": "Recruitment, employee records, onboarding, learning and wellbeing."}
  ],
  "employees": [
    {"employee_id": "EMP1001", "name": "Aisha Rahman", "department": "Finance", "designation": "Senior Accountant", "location": "London", "manager_id": "EMP1002"},
    {"employee_id": "EMP1002", "name": "Marcus Lee", "department": "Finance", "designation": "Finance Manager", "location": "London", "manager_id": "EMP1010"},
    {"employee_id": "EMP1003", "name": "Priya Nair", "department": "Operations", "designation": "Logistics Coordinator", "location": "Manchester", "manager_id": "EMP1010"},
    {"employee_id": "EMP1004", "name": "Tom Becker", "department": "Operations", "designation": "Operations Supervisor", "location": "Manchester", "manager_id": "EMP1010"},
    {"employee_id": "EMP1005", "name": "Sofia Mendes", "department": "IT", "designation": "Systems Administrator", "location": "London", "manager_id": "EMP1006"},
    {"employee_id": "EMP1006", "name": "Daniel Okoro", "department": "IT", "designation": "IT Manager", "location": "London", "manager_id": "EMP1010"},
    {"employee_id": "EMP1007", "name": "Hannah Clarke", "department": "Human Resources", "designation": "HR Specialist", "location": "Birmingham", "manager_id": "EMP1008"},
    {"employee_id": "EMP1008", "name": "James Walker", "department": "Human Resources", "designation": "HR Manager", "location": "Birmingham", "manager_id": "EMP1010"},
    {"employee_id": "EMP1009", "name": "Liam Turner", "department": "IT", "designation": "Helpdesk Analyst", "location": "Remote", "manager_id": "EMP1006"},
    {"employee_id": "EMP1010", "name": "Olivia Grant", "department": "Operations", "designation": "Operations Director", "location": "London", "manager_id": null}
  ],
  "support_tickets": [
    {"ticket_id": "TKT1001", "employee_id": "EMP1001", "category": "Software", "description": "Excel crashes when opening the month-end consolidation workbook.", "priority": "High", "status": "In Progress", "assigned_team": "Application Support", "created_date": "2026-11-20", "last_updated": "2026-12-01"},
    {"ticket_id": "TKT1002", "employee_id": "EMP1003", "category": "Hardware", "description": "Barcode scanner at the Manchester depot is not connecting to the laptop.", "priority": "Medium", "status": "Open", "assigned_team": "Hardware Support", "created_date": "2026-11-25", "last_updated": "2026-11-25"},
    {"ticket_id": "TKT1003", "employee_id": "EMP1004", "category": "Network", "description": "Wi-Fi drops every hour on the second floor of the Manchester office.", "priority": "High", "status": "In Progress", "assigned_team": "Network Team", "created_date": "2026-11-18", "last_updated": "2026-12-02"},
    {"ticket_id": "TKT1004", "employee_id": "EMP1007", "category": "Access/Account", "description": "Cannot access the new recruitment portal after role change.", "priority": "Medium", "status": "Waiting for User", "assigned_team": "IT Service Desk", "created_date": "2026-11-28", "last_updated": "2026-12-01"},
    {"ticket_id": "TKT1005", "employee_id": "EMP1008", "category": "Email", "description": "Shared HR mailbox is not receiving external applications.", "priority": "Critical", "status": "Open", "assigned_team": "Network Team", "created_date": "2026-12-02", "last_updated": "2026-12-02"},
    {"ticket_id": "TKT1006", "employee_id": "EMP1002", "category": "Software", "description": "Request to install the latest budgeting add-in on the finance laptop.", "priority": "Low", "status": "Resolved", "assigned_team": "Application Support", "created_date": "2026-11-10", "last_updated": "2026-11-14"},
    {"ticket_id": "TKT1007", "employee_id": "EMP1005", "category": "Access/Account", "description": "Password reset required for the service account used by the backup job.", "priority": "High", "status": "Resolved", "assigned_team": "IT Service Desk", "created_date": "2026-11-05", "last_updated": "2026-11-05"},
    {"ticket_id": "TKT1008", "employee_id": "EMP1009", "category": "Hardware", "description": "Docking station for remote laptop does not charge the device.", "priority": "Low", "status": "Open", "assigned_team": "Hardware Support", "created_date": "2026-12-01", "last_updated": "2026-12-01"},
    {"ticket_id": "TKT1009", "employee_id": "EMP1006", "category": "Network", "description": "VPN gateway timeout for staff working from home.", "priority": "Critical", "status": "Closed", "assigned_team": "Network Team", "created_date": "2026-10-30", "last_updated": "2026-11-02"},
    {"ticket_id": "TKT1010", "employee_id": "EMP1001", "category": "Email", "description": "Calendar invitations from the finance team are not syncing to the phone.", "priority": "Low", "status": "In Progress", "assigned_team": "IT Service Desk", "created_date": "2026-12-03", "last_updated": "2026-12-03"}
  ],
  "purchase_requests": [
    {"request_id": "PR2001", "employee_id": "EMP1001", "item_name": "Ergonomic office chair", "quantity": 1, "business_justification": "Replacement for a damaged chair to support long finance working hours.", "estimated_cost": 420.00, "approval_status": "Approved", "submitted_date": "2026-11-12"},
    {"request_id": "PR2002", "employee_id": "EMP1002", "item_name": "Financial planning software licence", "quantity": 5, "business_justification": "Five additional seats needed for the new forecasting team.", "estimated_cost": 4800.00, "approval_status": "Pending Approval", "submitted_date": "2026-11-27"},
    {"request_id": "PR2003", "employee_id": "EMP1003", "item_name": "Barcode scanners", "quantity": 4, "business_justification": "Replace aging scanners at the Manchester depot to reduce dispatch errors.", "estimated_cost": 1960.00, "approval_status": "Pending Approval", "submitted_date": "2026-11-30"},
    {"request_id": "PR2004", "employee_id": "EMP1007", "item_name": "Interview room display screen", "quantity": 1, "business_justification": "Video interview screen for the Birmingham recruitment room.", "estimated_cost": 650.00, "approval_status": "Pending Approval", "submitted_date": "2026-12-01"},
    {"request_id": "PR2005", "employee_id": "EMP1009", "item_name": "Noise-cancelling headsets", "quantity": 3, "business_justification": "Helpdesk analysts need clear audio on busy support calls.", "estimated_cost": 285.00, "approval_status": "Approved", "submitted_date": "2026-11-22"}
  ],
  "knowledge_articles": [
    {"article_id": "KB001", "title": "How to reset your network password", "keywords": ["password", "reset", "login", "account", "locked"], "description": "Steps to reset a corporate password through the self-service portal and unlock a locked account.", "recommended_action": "Use the self-service password portal. If still locked after 15 minutes, raise an Access/Account ticket."},
    {"article_id": "KB002", "title": "Connecting to the VPN from home", "keywords": ["vpn", "remote", "home", "work from home", "connect"], "description": "Install the corporate VPN client and sign in with your company account.", "recommended_action": "Restart the VPN client and reconnect. If the gateway times out, raise a Network ticket."},
    {"article_id": "KB003", "title": "Printer setup on the Manchester depot network", "keywords": ["printer", "print", "depot", "manchester"], "description": "Add the depot printers using the standard print server path.", "recommended_action": "Map the printer from the Print Server menu. Contact Hardware Support if it remains offline."},
    {"article_id": "KB004", "title": "Excel crashes and add-in troubleshooting", "keywords": ["excel", "crash", "add-in", "spreadsheet", "workbook"], "description": "Disable faulty add-ins and repair the Office installation.", "recommended_action": "Start Excel in safe mode. If the crash continues, raise a Software ticket for Application Support."},
    {"article_id": "KB005", "title": "Requesting a new laptop or hardware", "keywords": ["laptop", "hardware", "device", "monitor", "request", "new"], "description": "Standard hardware catalogue and the approval route for new devices.", "recommended_action": "Raise a Hardware ticket or submit a Purchase Request with a business justification."},
    {"article_id": "KB006", "title": "Purchase request approval limits", "keywords": ["purchase", "buy", "approval", "budget", "cost", "spend"], "description": "Requests under 500 GBP are auto-approved; higher amounts need manager and finance approval.", "recommended_action": "Include item, quantity, cost and a clear business justification in your request."},
    {"article_id": "KB007", "title": "Shared mailbox not receiving email", "keywords": ["email", "mailbox", "shared", "outlook", "receive"], "description": "Check mail flow rules and delegate access for shared mailboxes.", "recommended_action": "Raise an Email ticket with the mailbox name. Critical if business applications are affected."},
    {"article_id": "KB008", "title": "Onboarding checklist for new starters", "keywords": ["onboarding", "new starter", "joiner", "induction", "hr"], "description": "Equipment, accounts and training steps for a new employee's first week.", "recommended_action": "HR raises an Access/Account ticket and a Hardware ticket at least five working days before start."},
    {"article_id": "KB009", "title": "Mobile calendar and email sync", "keywords": ["mobile", "phone", "calendar", "sync", "invitation"], "description": "Re-add the work account on your phone to restore calendar syncing.", "recommended_action": "Remove and re-add the work account. Raise an Email ticket if invitations still do not sync."},
    {"article_id": "KB010", "title": "Reporting a security incident", "keywords": ["security", "phishing", "suspicious", "breach", "scam"], "description": "How to report phishing emails and suspected security incidents quickly.", "recommended_action": "Do not click links. Forward the email to the security mailbox and raise a Critical ticket."}
  ]
}'''
