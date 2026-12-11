"""
planner_agent.py - Operations Planner Agent (Lab 2)

A single-agent Planner-Executor application.

Every request goes through these steps:
  1. PLAN      - the OpenAI Responses API returns a structured JSON plan
  2. VALIDATE  - Python checks the plan (task count, order, tools, inputs)
  3. EXECUTE   - Python runs the approved LangChain tools one after another
  4. RESPOND   - the OpenAI Responses API writes the final business response
  5. VALIDATE  - Python checks the final response before it is shown

Run with:  python planner_agent.py
"""

# =============================================================
# 1. IMPORT REQUIRED LIBRARIES
# =============================================================
import datetime
import json
import os
import re
import sys

from dotenv import load_dotenv               # reads the .env file
from langchain_core.tools import tool        # turns a Python function into a LangChain tool
from openai import (                         # official OpenAI SDK and its error types
    OpenAI,
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    RateLimitError,
)

# =============================================================
# 2. LOAD ENVIRONMENT VARIABLES
# =============================================================
# Read the .env file that sits next to this script, so the lab also works
# when VS Code starts the script from a different folder.
ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(ENV_FILE)

PLACEHOLDER_KEY = "your_api_key_here"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "").strip() or "gpt-5.4"

# Limits used by the planner (kept small for the classroom)
MAX_TASKS = 5               # a plan may contain at most 5 tasks
MAX_PLAN_ATTEMPTS = 3       # first try + 2 corrected plans
MAX_RESPONSE_ATTEMPTS = 2   # first try + 1 corrected final response
MAX_HISTORY_TURNS = 5       # earlier questions kept for follow-up questions
MAX_STORED_RESULTS = 10     # earlier tool results kept for follow-up questions
NO_TOOL = "none"            # tool name for a task that needs no tool (analysis step)
ANALYSIS_STATUS = "Analysis step (no tool run)"

# =============================================================
# 3. INITIALISE OPENAI CLIENT
# =============================================================
def create_openai_client():
    """Create the OpenAI client. Returns None when no real API key is set,
    so the menu still works (tools and sample data do not need a key)."""
    if not OPENAI_API_KEY or OPENAI_API_KEY == PLACEHOLDER_KEY:
        return None
    # The key is never printed. max_retries lets the SDK retry short network glitches.
    return OpenAI(api_key=OPENAI_API_KEY, timeout=60.0, max_retries=2)


client = create_openai_client()


def show_python_environment():
    """Show which Python interpreter runs the lab (useful when troubleshooting)."""
    print(f"Python version : {sys.version.split()[0]}")
    print(f"Python path    : {sys.executable}")


# =============================================================
# 4. SYSTEM INSTRUCTIONS
# =============================================================
# Instructions are sent with EVERY Responses API request. They are not carried
# over automatically by previous_response_id, so we always send them again.
# "{tool_catalog}" is replaced with the live list of approved tools (section 6).

PLANNER_INSTRUCTIONS = """
You are the Planner Agent for an Operations Management team.
Read one operational request and break it into a short, ordered execution plan.

RULES
1. Create between 1 and 5 tasks. Number them 1, 2, 3 in the order they must run.
2. Each task uses exactly one approved tool, OR tool_name "none" when no tool is needed
   (for example the final analysis or recommendation step).
3. Only use tool names from the APPROVED TOOLS list. Never invent tools, functions or code.
4. In tool_input, set every input you do not need to null. Only use input names that
   are listed for the chosen tool.
5. Use exact IDs when the user gives them (for example WO1002, P102, SH1001, V101).
6. For general questions (for example "all pending work orders"), use the search inputs
   (status, product_id, kpi_name) and leave the ID inputs null.
7. All tools are read-only. Never plan an action that changes operational data.
8. For follow-up questions, use the EARLIER CONVERSATION section to resolve words such as
   "it", "that product" or "the vendor".
9. If the request asks for analysis, risks or recommendations, end the plan with a task
   that uses tool_name "none".
10. execution_order must list the task numbers in the same order as the tasks.

APPROVED TOOLS
{tool_catalog}
"""

FINAL_RESPONSE_INSTRUCTIONS = """
You are the Operations Analyst who writes the final business response for an
Operations Management team.

RULES
1. Base every statement ONLY on the tool outputs and earlier results given in the input.
   Do not invent records, numbers, dates, causes or IDs.
2. If a task returned no matching records or an error, or a needed fact is missing,
   state it in information_not_retrieved. Never claim data was retrieved when it was not.
3. Use the exact IDs and numbers from the data.
4. Recommended actions must follow from the findings and be practical for managers.
5. Keep every item short and clear.
"""

# =============================================================
# 5. OPERATIONS DATASETS (sample data stored in this file)
# =============================================================
# Read-only lists of dictionaries. They are linked by IDs:
#   work orders -> products, shipments -> vendors and products.

WORK_ORDERS = [
    {"work_order_id": "WO1001", "description": "Calibrate packaging line sensors", "assigned_team": "Automation", "priority": "Medium", "status": "Completed", "due_date": "2026-11-15", "related_product_id": None},
    {"work_order_id": "WO1002", "description": "Replace worn roller bearings on Conveyor Line 5", "assigned_team": "Maintenance", "priority": "High", "status": "Pending Parts", "due_date": "2026-12-02", "related_product_id": "P102"},
    {"work_order_id": "WO1003", "description": "Quarterly forklift safety inspection", "assigned_team": "Safety", "priority": "Medium", "status": "In Progress", "due_date": "2026-12-05", "related_product_id": None},
    {"work_order_id": "WO1004", "description": "Install replacement PLC module in Control Cabinet 3", "assigned_team": "Automation", "priority": "High", "status": "Pending Approval", "due_date": "2026-11-30", "related_product_id": "P104"},
    {"work_order_id": "WO1005", "description": "Assemble spare roller sets for Conveyor Line 5", "assigned_team": "Production Support", "priority": "High", "status": "Open", "due_date": "2026-12-08", "related_product_id": "P102"},
    {"work_order_id": "WO1006", "description": "Restock M8 fastener bins in Warehouse B", "assigned_team": "Warehouse Operations", "priority": "Low", "status": "Pending Parts", "due_date": "2026-12-10", "related_product_id": "P103"},
    {"work_order_id": "WO1007", "description": "Repair hydraulic press leak at Station 7", "assigned_team": "Maintenance", "priority": "High", "status": "In Progress", "due_date": "2026-11-25", "related_product_id": "P101"},
    {"work_order_id": "WO1008", "description": "Update dock scheduling procedure for Q1 2027", "assigned_team": "Logistics", "priority": "Low", "status": "On Hold", "due_date": "2027-01-15", "related_product_id": None},
]

INVENTORY = [
    {"product_id": "P101", "product_name": "Hydraulic Pump Seal Kit", "available_quantity": 150, "reorder_level": 50, "warehouse_location": "WH-A / Aisle 3 / Bin 12"},
    {"product_id": "P102", "product_name": "Conveyor Roller Bearing", "available_quantity": 40, "reorder_level": 60, "warehouse_location": "WH-A / Aisle 5 / Bin 04"},
    {"product_id": "P103", "product_name": "M8 Stainless Fastener Pack", "available_quantity": 0, "reorder_level": 200, "warehouse_location": "WH-B / Aisle 1 / Bin 09"},
    {"product_id": "P104", "product_name": "PLC Control Module", "available_quantity": 22, "reorder_level": 15, "warehouse_location": "WH-B / Aisle 4 / Bin 02"},
    {"product_id": "P105", "product_name": "Pneumatic Filter Cartridge", "available_quantity": 64, "reorder_level": 60, "warehouse_location": "WH-A / Aisle 2 / Bin 07"},
]

SHIPMENTS = [
    {"shipment_id": "SH1001", "destination": "Pune Distribution Centre", "dispatch_date": "2026-11-18", "expected_delivery_date": "2026-11-26", "shipment_status": "Delayed", "carrier": "SwiftFreight Logistics", "vendor_id": "V101", "product_id": "P102"},
    {"shipment_id": "SH1002", "destination": "Chennai Assembly Plant", "dispatch_date": "2026-11-24", "expected_delivery_date": "2026-12-01", "shipment_status": "In Transit", "carrier": "Coastline Express", "vendor_id": "V103", "product_id": "P103"},
    {"shipment_id": "SH1003", "destination": "Hyderabad Warehouse", "dispatch_date": "2026-11-20", "expected_delivery_date": "2026-11-25", "shipment_status": "Delivered", "carrier": "Coastline Express", "vendor_id": "V102", "product_id": "P101"},
    {"shipment_id": "SH1004", "destination": "Pune Distribution Centre", "dispatch_date": "2026-11-27", "expected_delivery_date": "2026-12-03", "shipment_status": "In Transit", "carrier": "SwiftFreight Logistics", "vendor_id": "V104", "product_id": "P104"},
]

VENDORS = [
    {"vendor_id": "V101", "vendor_name": "Apex Industrial Supplies", "delivery_performance_pct": 71.5, "quality_score": 93, "total_orders": 128, "performance_rating": "Needs Improvement"},
    {"vendor_id": "V102", "vendor_name": "Northwind Components", "delivery_performance_pct": 96.8, "quality_score": 97, "total_orders": 85, "performance_rating": "Excellent"},
    {"vendor_id": "V103", "vendor_name": "Summit Fasteners Co", "delivery_performance_pct": 88.4, "quality_score": 90, "total_orders": 60, "performance_rating": "Good"},
    {"vendor_id": "V104", "vendor_name": "Delta Electrical Parts", "delivery_performance_pct": 64.2, "quality_score": 81, "total_orders": 41, "performance_rating": "At Risk"},
]

OPERATIONS_KPIS = [
    {"kpi_name": "Order Fulfilment Rate", "current_value": 94.2, "previous_value": 92.8, "target": 97.0, "unit": "%"},
    {"kpi_name": "Inventory Accuracy", "current_value": 98.1, "previous_value": 98.4, "target": 99.0, "unit": "%"},
    {"kpi_name": "On-Time Delivery", "current_value": 86.5, "previous_value": 89.1, "target": 92.0, "unit": "%"},
    {"kpi_name": "Work Order Completion Rate", "current_value": 81.0, "previous_value": 84.3, "target": 90.0, "unit": "%"},
    {"kpi_name": "Operational Efficiency", "current_value": 76.4, "previous_value": 75.9, "target": 85.0, "unit": "%"},
]

# =============================================================
# 6. LANGCHAIN CUSTOM TOOLS AND SCHEMAS
# =============================================================
# Each @tool function is a READ-ONLY lookup over the datasets above.
# LangChain builds the input schema from the type hints and the "Args:" section
# of the docstring, so the planner can see what each tool expects.
# Every tool returns the same result envelope, so results are predictable.

def _normalise(text):
    """Lower-case the text and remove spaces and punctuation.
    This lets 'on-time delivery' match 'On-Time Delivery'."""
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def _stock_status(available, reorder_level):
    """Work out the stock status label from the quantities."""
    if available == 0:
        return "Out of Stock"
    if available < reorder_level:
        return "Below Reorder Level"
    return "In Stock"


def _tool_result(tool_name, records, not_found_message):
    """Build the standard result returned by every tool."""
    if records:
        return {"tool": tool_name, "status": "success", "record_count": len(records), "records": records}
    # Missing records are a normal outcome, not a crash.
    return {"tool": tool_name, "status": "not_found", "record_count": 0, "records": [], "message": not_found_message}


@tool(parse_docstring=True)
def work_order_lookup(work_order_id: str = "", product_id: str = "", status: str = "") -> dict:
    """Look up work orders (maintenance, production and logistics tasks) by ID, related product or status. Read-only.

    Args:
        work_order_id: Exact work order ID, for example WO1002. Leave empty to ignore.
        product_id: Product ID that the work order relates to, for example P102. Leave empty to ignore.
        status: Text to match in the work order status, for example 'pending' or 'in progress'. Leave empty to ignore.
    """
    matches = []
    for order in WORK_ORDERS:
        if work_order_id and order["work_order_id"] != work_order_id.strip().upper():
            continue
        if product_id and (order["related_product_id"] or "") != product_id.strip().upper():
            continue
        if status and status.strip().lower() not in order["status"].lower():
            continue
        matches.append(dict(order))   # return a copy so the dataset cannot be changed
    return _tool_result("work_order_lookup", matches, "No work orders matched the search.")


@tool(parse_docstring=True)
def inventory_status(product_id: str = "", status: str = "") -> dict:
    """Check stock levels, reorder levels and stock status for products, by product ID or stock status. Read-only.

    Args:
        product_id: Exact product ID, for example P102. Leave empty to ignore.
        status: Text to match in the stock status, for example 'below reorder', 'out of stock' or 'in stock'. Leave empty to ignore.
    """
    matches = []
    for item in INVENTORY:
        stock_status = _stock_status(item["available_quantity"], item["reorder_level"])
        if product_id and item["product_id"] != product_id.strip().upper():
            continue
        if status and status.strip().lower() not in stock_status.lower():
            continue
        matches.append({**item, "stock_status": stock_status})
    return _tool_result("inventory_status", matches, "No products matched the search.")


@tool(parse_docstring=True)
def shipment_tracking(shipment_id: str = "", status: str = "") -> dict:
    """Track shipments by ID or status: destination, dates, shipment status, carrier, linked vendor and product. Read-only.

    Args:
        shipment_id: Exact shipment ID, for example SH1001. Leave empty to ignore.
        status: Text to match in the shipment status, for example 'delayed' or 'in transit'. Leave empty to ignore.
    """
    matches = []
    for shipment in SHIPMENTS:
        if shipment_id and shipment["shipment_id"] != shipment_id.strip().upper():
            continue
        if status and status.strip().lower() not in shipment["shipment_status"].lower():
            continue
        matches.append(dict(shipment))
    return _tool_result("shipment_tracking", matches, "No shipments matched the search.")


@tool(parse_docstring=True)
def vendor_performance(vendor_id: str = "", vendor_name: str = "") -> dict:
    """Show vendor (supplier) performance: on-time delivery, quality score, total orders and rating, by vendor ID or name. Read-only.

    Args:
        vendor_id: Exact vendor ID, for example V101. Leave empty to ignore.
        vendor_name: Text to match in the vendor name, for example 'Apex'. Leave empty to ignore.
    """
    matches = []
    for vendor in VENDORS:
        if vendor_id and vendor["vendor_id"] != vendor_id.strip().upper():
            continue
        if vendor_name and vendor_name.strip().lower() not in vendor["vendor_name"].lower():
            continue
        matches.append(dict(vendor))
    return _tool_result("vendor_performance", matches, "No vendors matched the search.")


@tool(parse_docstring=True)
def operations_kpi_retrieval(kpi_name: str = "") -> dict:
    """Retrieve operational KPIs (fulfilment, inventory accuracy, on-time delivery, work order completion, efficiency) with current value, target and trend. Read-only.

    Args:
        kpi_name: KPI name or part of it, for example 'on-time delivery' or 'efficiency'. Leave empty to return all KPIs.
    """
    wanted = _normalise(kpi_name)
    matches = []
    for kpi in OPERATIONS_KPIS:
        if wanted and wanted not in _normalise(kpi["kpi_name"]):
            continue
        current, previous, target = kpi["current_value"], kpi["previous_value"], kpi["target"]
        matches.append({
            "kpi_name": kpi["kpi_name"],
            "current_value": current,
            "previous_value": previous,
            "target": target,
            "unit": kpi["unit"],
            "gap_to_target": round(current - target, 1),
            "target_status": "On target" if current >= target else "Below target",
            "trend": "Improving" if current > previous else ("Declining" if current < previous else "Stable"),
        })
    return _tool_result("operations_kpi_retrieval", matches, "No KPI matched the search.")


# The approved tool registry. ONLY these five tools can ever run.
APPROVED_TOOLS = {
    t.name: t
    for t in [work_order_lookup, inventory_status, shipment_tracking, vendor_performance, operations_kpi_retrieval]
}


def build_tool_catalog():
    """Describe every approved tool and its inputs. This text is given to the planner."""
    lines = []
    for name, tool_obj in APPROVED_TOOLS.items():
        lines.append(f"- {name}: {tool_obj.description}")
        for input_name, schema in tool_obj.args.items():
            lines.append(f"    input '{input_name}' (text, optional): {schema.get('description', '')}")
    return "\n".join(lines)


def describe_input(tool_name, tool_input):
    """Readable text for the inputs of one task (used in the plan and execution displays)."""
    if tool_name == NO_TOOL:
        return "not applicable"
    cleaned = clean_tool_input(tool_input)
    return json.dumps(cleaned, ensure_ascii=False) if cleaned else "(empty - the tool returns all records)"


def clean_tool_input(tool_input):
    """Keep only inputs that have a value. Null and empty inputs are dropped."""
    if not isinstance(tool_input, dict):
        return {}
    return {key: value for key, value in tool_input.items() if value not in (None, "")}


def check_tool_request(tool_name, tool_input):
    """Tool usage validation: is the tool approved, and do the inputs match its schema?
    Returns a list of problems. An empty list means the tool request is allowed."""
    if not isinstance(tool_name, str) or tool_name not in APPROVED_TOOLS:
        return [f"'{tool_name}' is not an approved tool. Approved tools: {', '.join(APPROVED_TOOLS)}."]
    tool_obj = APPROVED_TOOLS[tool_name]
    allowed_inputs = set(tool_obj.args.keys())
    unknown = [key for key in tool_input if key not in allowed_inputs]
    if unknown:
        return [f"input(s) {', '.join(unknown)} are not accepted by {tool_name}."]
    try:
        tool_obj.args_schema(**tool_input)   # pydantic checks the input types against the schema
    except Exception:
        return [f"input values do not match the schema of {tool_name} (all inputs must be text)."]
    return []


# =============================================================
# 7. GENERATE EXECUTION PLAN (OpenAI Responses API)
# =============================================================
# Structured output: the model must return JSON that follows PLAN_SCHEMA.
# "strict": True makes the model keep to the names, types and fields in the schema.

ALL_TOOL_INPUTS = sorted({name for tool_obj in APPROVED_TOOLS.values() for name in tool_obj.args})

PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "original_request": {"type": "string"},
        "overall_objective": {"type": "string"},
        "execution_order": {"type": "array", "items": {"type": "integer"}},
        "tasks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "task_number": {"type": "integer"},
                    "description": {"type": "string"},
                    "tool_name": {"type": "string", "enum": list(APPROVED_TOOLS) + [NO_TOOL]},
                    # One field per possible input. Unused inputs are set to null.
                    "tool_input": {
                        "type": "object",
                        "properties": {name: {"type": ["string", "null"]} for name in ALL_TOOL_INPUTS},
                        "required": ALL_TOOL_INPUTS,
                        "additionalProperties": False,
                    },
                },
                "required": ["task_number", "description", "tool_name", "tool_input"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["original_request", "overall_objective", "execution_order", "tasks"],
    "additionalProperties": False,
}


def call_responses_api(instructions, input_text, schema_name, schema, store=True, previous_response_id=None):
    """Make ONE OpenAI Responses API request that must return JSON matching `schema`.
    Returns (parsed_dict_or_None, response_id). None means the text was not valid JSON."""
    if client is None:
        raise RuntimeError("OPENAI_API_KEY is not configured.")
    request = {
        "model": OPENAI_MODEL,
        "instructions": instructions,
        "input": input_text,
        "text": {"format": {"type": "json_schema", "name": schema_name, "schema": schema, "strict": True}},
        "store": store,
    }
    if previous_response_id:
        request["previous_response_id"] = previous_response_id   # links this call to the chat
    response = client.responses.create(**request)
    try:
        parsed = json.loads(response.output_text)
    except (json.JSONDecodeError, TypeError):
        return None, response.id
    return (parsed if isinstance(parsed, dict) else None), response.id


def request_plan(user_request, context_text, feedback=""):
    """Ask the Responses API for an execution plan. `feedback` lists the problems
    found in an earlier plan, so the model can correct them."""
    instructions = PLANNER_INSTRUCTIONS.replace("{tool_catalog}", build_tool_catalog())
    input_text = (
        f"TODAY'S DATE: {datetime.date.today().isoformat()}\n\n"
        f"{context_text}\n\n"
        f"NEW USER REQUEST:\n{user_request}\n"
    )
    if feedback:
        input_text += (
            "\nYOUR PREVIOUS PLAN WAS REJECTED BY THE PLAN VALIDATOR.\n"
            f"Problems found:\n{feedback}\n"
            "Return a complete corrected plan that fixes every problem.\n"
        )
    # store=False: planning calls are not part of the chat chain.
    # The plan is passed to the final-answer call as text instead.
    plan, _ = call_responses_api(
        instructions=instructions,
        input_text=input_text,
        schema_name="execution_plan",
        schema=PLAN_SCHEMA,
        store=False,
    )
    return plan


# =============================================================
# 8. VALIDATE EXECUTION PLAN
# =============================================================
def validate_plan(plan):
    """Check the plan BEFORE anything is executed.
    Returns a list of problems. An empty list means the plan is valid."""
    if not isinstance(plan, dict):
        return ["The planner did not return a JSON object."]
    for field in ["original_request", "overall_objective", "execution_order", "tasks"]:
        if field not in plan:
            return [f"Required field '{field}' is missing."]

    problems = []
    tasks = plan["tasks"]
    if not isinstance(tasks, list) or not tasks:
        return ["The plan must contain at least one task."]
    if len(tasks) > MAX_TASKS:
        problems.append(f"The plan has {len(tasks)} tasks. The maximum is {MAX_TASKS}.")

    # Task numbers must run 1, 2, 3 ... and execution_order must match them.
    task_numbers = [t.get("task_number") if isinstance(t, dict) else None for t in tasks]
    if task_numbers != list(range(1, len(tasks) + 1)):
        problems.append(f"Task numbers must be 1 to {len(tasks)} in order. Found: {task_numbers}.")
    if plan["execution_order"] != task_numbers:
        problems.append(f"execution_order {plan['execution_order']} does not match the task numbers {task_numbers}.")

    for task in tasks:
        if not isinstance(task, dict):
            problems.append("A task is not a JSON object.")
            continue
        number = task.get("task_number")
        for field in ["task_number", "description", "tool_name", "tool_input"]:
            if field not in task:
                problems.append(f"Task {number}: required field '{field}' is missing.")
        if "tool_input" in task and not isinstance(task["tool_input"], dict):
            problems.append(f"Task {number}: tool_input must be an object.")
        if not str(task.get("description", "")).strip():
            problems.append(f"Task {number}: description is empty.")
        if task.get("tool_name") == NO_TOOL:
            continue   # analysis step: there is no tool to check
        for problem in check_tool_request(task.get("tool_name"), clean_tool_input(task.get("tool_input"))):
            problems.append(f"Task {number}: {problem}")
    return problems


def create_validated_plan(user_request, context_text):
    """Ask for a plan and validate it. If it is rejected, ask again with the problems
    listed (limited retries). Returns (plan_or_None, attempt_number, problems)."""
    feedback = ""
    problems = []
    for attempt in range(1, MAX_PLAN_ATTEMPTS + 1):
        print(f"  Planning attempt {attempt} of {MAX_PLAN_ATTEMPTS}...")
        plan = request_plan(user_request, context_text, feedback)
        problems = validate_plan(plan) if plan is not None else ["The planner response was not valid JSON."]
        if not problems:
            return plan, attempt, []
        print("  Plan rejected by the validator:")
        for problem in problems:
            print(f"    - {problem}")
        feedback = "\n".join(f"- {p}" for p in problems)
    return None, MAX_PLAN_ATTEMPTS, problems


def print_plan(plan, attempt):
    """Display the validated plan."""
    print(f"Original request : {plan['original_request']}")
    print(f"Overall objective: {plan['overall_objective']}")
    print(f"Execution order  : {' -> '.join(str(n) for n in plan['execution_order'])}")
    for task in plan["tasks"]:
        print(f"\n  Task {task['task_number']}: {task['description']}")
        print(f"    Selected tool : {task['tool_name']}")
        print(f"    Required input: {describe_input(task['tool_name'], task['tool_input'])}")
    print(f"\nPlan validation: PASSED (attempt {attempt} of {MAX_PLAN_ATTEMPTS})")


# =============================================================
# 9. EXECUTE TOOLS SEQUENTIALLY
# =============================================================
def execute_plan(plan):
    """Run the validated tasks one after another. Python controls the order.
    Returns one result record per task."""
    results = []
    for task in plan["tasks"]:
        number = task["task_number"]
        tool_name = task["tool_name"]
        tool_input = clean_tool_input(task["tool_input"])

        print(f"\n--- TASK {number}: {task['description']}")
        print(f"    Selected tool : {tool_name}")
        print(f"    Input provided: {describe_input(tool_name, tool_input)}")

        if tool_name == NO_TOOL:
            # Analysis step: no tool runs. The analysis happens in the final response.
            status, output = ANALYSIS_STATUS, None
        else:
            # Tool usage is checked again right before the call (defence in depth).
            problems = check_tool_request(tool_name, tool_input)
            if problems:
                status, output = "Rejected", {"status": "rejected", "message": "; ".join(problems)}
            else:
                try:
                    # Real LangChain tool invocation on the operational datasets.
                    output = APPROVED_TOOLS[tool_name].invoke(tool_input)
                    status = "Completed" if output.get("status") == "success" else "No matching records"
                except Exception as exc:   # a tool failure must not crash the application
                    status, output = "Failed", {"status": "error", "message": str(exc)}

        print(f"    Execution     : {status}")
        if output is not None:
            print("    Actual result:")
            text = json.dumps(output, indent=2, ensure_ascii=False, default=str)
            print("\n".join("      " + line for line in text.splitlines()))

        results.append({
            "task_number": number,
            "description": task["description"],
            "tool_name": tool_name,
            "tool_input": tool_input,
            "execution_status": status,
            "output": output,
        })
    return results


# =============================================================
# 10. GENERATE AND VALIDATE THE FINAL RESPONSE (OpenAI Responses API)
# =============================================================
FINAL_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "operational_summary": {"type": "string"},
        "key_findings": {"type": "array", "items": {"type": "string"}},
        "identified_issues_and_risks": {"type": "array", "items": {"type": "string"}},
        "recommended_actions": {"type": "array", "items": {"type": "string"}},
        "information_not_retrieved": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "operational_summary",
        "key_findings",
        "identified_issues_and_risks",
        "recommended_actions",
        "information_not_retrieved",
    ],
    "additionalProperties": False,
}

# Work order, product, shipment and vendor IDs look like this (used for grounding checks).
ID_PATTERN = re.compile(r"\b(?:WO\d{4}|SH\d{4}|P\d{3}|V\d{3})\b")


def request_final_response(user_request, plan, results, context_text, feedback=""):
    """Ask the Responses API to write the final business response from the ACTUAL tool outputs."""
    tool_outputs = [
        {
            "task_number": r["task_number"],
            "tool_name": r["tool_name"],
            "tool_input": r["tool_input"],
            "execution_status": r["execution_status"],
            "output": r["output"],
        }
        for r in results
        if r["tool_name"] != NO_TOOL
    ]
    input_text = (
        f"ORIGINAL USER REQUEST:\n{user_request}\n\n"
        f"VALIDATED EXECUTION PLAN:\n{json.dumps(plan, indent=2, ensure_ascii=False)}\n\n"
        f"ACTUAL TOOL OUTPUTS FOR THIS REQUEST:\n"
        f"{json.dumps(tool_outputs, indent=2, ensure_ascii=False, default=str)}\n\n"
        f"{context_text}\n"
    )
    if feedback:
        input_text += f"\nYOUR PREVIOUS ANSWER FAILED VALIDATION:\n{feedback}\nWrite the corrected answer.\n"
    # previous_response_id continues the chat from the last answer.
    return call_responses_api(
        instructions=FINAL_RESPONSE_INSTRUCTIONS,
        input_text=input_text,
        schema_name="business_response",
        schema=FINAL_RESPONSE_SCHEMA,
        store=True,
        previous_response_id=conversation["previous_response_id"],
    )


def validate_final_response(answer, results, allowed_source_text):
    """Check the final response before it is shown. Returns a list of problems (empty = valid)."""
    problems = []
    for field, expected_type in [
        ("operational_summary", str),
        ("key_findings", list),
        ("identified_issues_and_risks", list),
        ("recommended_actions", list),
        ("information_not_retrieved", list),
    ]:
        if not isinstance(answer.get(field), expected_type):
            problems.append(f"Section '{field}' is missing or has the wrong type.")
    if problems:
        return problems

    if not answer["operational_summary"].strip():
        problems.append("The operational summary is empty.")
    if not answer["recommended_actions"]:
        problems.append("No recommended actions were given.")

    # If a tool found no data or failed, the response must say what could not be retrieved.
    unsuccessful = [r for r in results if r["execution_status"] not in ("Completed", ANALYSIS_STATUS)]
    if unsuccessful and not answer["information_not_retrieved"]:
        problems.append("Some tasks returned no data or failed, but information_not_retrieved is empty.")

    # Grounding check: every ID in the answer must appear in the request, the
    # earlier conversation or the tool outputs. This catches invented records.
    allowed_ids = set(ID_PATTERN.findall(allowed_source_text.upper()))
    mentioned_ids = set(ID_PATTERN.findall(json.dumps(answer, ensure_ascii=False).upper()))
    unknown_ids = sorted(mentioned_ids - allowed_ids)
    if unknown_ids:
        problems.append(f"The response mentions IDs that no tool returned: {', '.join(unknown_ids)}.")
    return problems


def create_validated_final_response(user_request, plan, results, context_text):
    """Write the final answer and validate it (limited retries).
    Returns (answer_or_None, response_id, problems)."""
    allowed_source_text = (
        user_request + "\n" + context_text + "\n" + json.dumps([r["output"] for r in results], default=str)
    )
    feedback = ""
    answer, response_id, problems = None, None, []
    for attempt in range(1, MAX_RESPONSE_ATTEMPTS + 1):
        print(f"  Writing final response, attempt {attempt} of {MAX_RESPONSE_ATTEMPTS}...")
        answer, response_id = request_final_response(user_request, plan, results, context_text, feedback)
        if answer is None:
            problems = ["The response was not valid JSON."]
        else:
            problems = validate_final_response(answer, results, allowed_source_text)
        if not problems:
            break
        feedback = "\n".join(f"- {p}" for p in problems)
    return answer, response_id, problems


def print_final_response(answer, problems):
    """Display the consolidated business response."""
    def bullets(title, items):
        print(f"\n{title}")
        for item in items or ["None"]:
            print(f"   - {item}")

    print(f"1. Operational summary\n   {answer.get('operational_summary', '')}")
    bullets("2. Key findings", answer.get("key_findings"))
    bullets("3. Identified issues and risks", answer.get("identified_issues_and_risks"))
    bullets("4. Recommended actions", answer.get("recommended_actions"))
    if answer.get("information_not_retrieved"):
        bullets("Information that could not be retrieved", answer["information_not_retrieved"])
    if problems:
        print("\nResponse validation: WARNING - check these points before using the answer:")
        for problem in problems:
            print(f"   - {problem}")
    else:
        print("\nResponse validation: PASSED (every ID in the answer traces back to tool results)")


# =============================================================
# 11. MAINTAIN CONVERSATION CONTEXT
# =============================================================
# Two kinds of memory are kept:
#   previous_response_id -> lets the OpenAI side continue the chat (final answers only).
#   conversation (below) -> the application's own copy of questions, answers and tool results.
# previous_response_id does not guarantee that every tool result is available, so the
# application also passes the earlier questions and results to each new plan.

def new_conversation():
    return {"previous_response_id": None, "turns": [], "tool_results": []}


conversation = new_conversation()


def reset_conversation():
    """Start New Conversation: forget the chat chain and all stored results."""
    global conversation
    conversation = new_conversation()


def build_context_text():
    """Summarise the earlier conversation for the model."""
    if not conversation["turns"]:
        return "EARLIER CONVERSATION: none. This is the first question of this session."
    lines = ["EARLIER CONVERSATION (kept by the application):"]
    for turn in conversation["turns"]:
        lines.append(f"- Earlier question: {turn['request']}")
        lines.append(f"  Earlier answer summary: {turn['summary']}")
    lines.append("PREVIOUSLY RETRIEVED TOOL RESULTS (reuse them for follow-up questions; do not invent):")
    for item in conversation["tool_results"]:
        lines.append(json.dumps(item, ensure_ascii=False, default=str))
    return "\n".join(lines)


def record_turn(user_request, results, answer, response_id):
    """Save this question, its answer and its tool results for follow-up questions."""
    conversation["previous_response_id"] = response_id
    conversation["turns"].append({
        "request": user_request,
        "summary": str(answer.get("operational_summary", "")),
    })
    conversation["turns"] = conversation["turns"][-MAX_HISTORY_TURNS:]
    for result in results:
        if result["tool_name"] != NO_TOOL:
            conversation["tool_results"].append({
                "tool": result["tool_name"],
                "input": result["tool_input"],
                "status": result["execution_status"],
                "output": result["output"],
            })
    conversation["tool_results"] = conversation["tool_results"][-MAX_STORED_RESULTS:]


# =============================================================
# 12. TERMINAL MENU AND ERROR MESSAGES
# =============================================================
def explain_error(exc):
    """Turn an exception into a short message for the user. The API key is never shown."""
    if isinstance(exc, AuthenticationError):
        return "Invalid API key. Check OPENAI_API_KEY in the .env file."
    if isinstance(exc, RateLimitError):
        return "OpenAI rate limit or quota reached. Wait a minute and try again, or check your usage limits."
    if isinstance(exc, APITimeoutError):
        return "The request to OpenAI timed out. Check the network connection and try again."
    if isinstance(exc, APIConnectionError):
        return "Network problem: could not reach the OpenAI API. Check the internet connection."
    if isinstance(exc, NotFoundError):
        return f"OpenAI could not find the requested resource: {exc.message}. Check OPENAI_MODEL in .env (current: {OPENAI_MODEL})."
    if isinstance(exc, BadRequestError):
        return f"OpenAI rejected the request: {exc.message}. Check OPENAI_MODEL in .env (current: {OPENAI_MODEL})."
    if isinstance(exc, APIStatusError):
        return f"OpenAI API error (HTTP {exc.status_code}): {exc.message}"
    return f"Unexpected error ({type(exc).__name__}): {exc}"


def print_section(title):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def print_menu():
    print("\n" + "=" * 50)
    print("          OPERATIONS PLANNER AGENT")
    print("       OpenAI Responses API + LangChain")
    print("=" * 50)
    print("1. Start Planner Agent")
    print("2. View Available Tools")
    print("3. View Sample Operational Data")
    print("4. Start New Conversation")
    print("5. Exit")


def show_available_tools():
    print_section("APPROVED TOOLS (all read-only)")
    for name, tool_obj in APPROVED_TOOLS.items():
        print(f"\n{name}")
        print(f"  Purpose: {tool_obj.description}")
        for input_name, schema in tool_obj.args.items():
            print(f"  Input  : {input_name} - {schema.get('description', '')}")


def print_table(title, records):
    """Print a list of dictionaries as a simple text table."""
    print(f"\n{title} ({len(records)} records)")
    columns = list(records[0].keys())
    rows = [["-" if r.get(c) is None else str(r.get(c)) for c in columns] for r in records]
    widths = [max(len(c), *(len(row[i]) for row in rows)) for i, c in enumerate(columns)]
    print(" | ".join(c.ljust(widths[i]) for i, c in enumerate(columns)))
    print("-+-".join("-" * w for w in widths))
    for row in rows:
        print(" | ".join(v.ljust(widths[i]) for i, v in enumerate(row)))


def show_sample_data():
    print_section("SAMPLE OPERATIONAL DATA (read-only, stored in planner_agent.py)")
    print_table("Work orders", WORK_ORDERS)
    print_table("Inventory", INVENTORY)
    print_table("Shipments", SHIPMENTS)
    print_table("Vendors", VENDORS)
    print_table("Operations KPIs", OPERATIONS_KPIS)


def run_planner_turn(user_request):
    """One full Planner-Executor cycle for one user request."""
    if client is None:
        print("\nNo OpenAI API key is configured. Copy .env.example to .env, add your key, then restart.")
        return
    context_text = build_context_text()

    # Stage 2 - plan and validate
    print_section("STEP 1 OF 3 - PLAN (OpenAI Responses API)")
    try:
        plan, attempt, problems = create_validated_plan(user_request, context_text)
    except Exception as exc:
        print(f"\n{explain_error(exc)}")
        return
    if plan is None:
        print("\nThe plan could not be validated after several attempts, so NO tools were run.")
        print("Try rephrasing the request and include an ID if you have one (WO, P, SH or V number).")
        return
    print_plan(plan, attempt)

    # Stage 5 - sequential tool execution
    print_section("STEP 2 OF 3 - EXECUTE (approved LangChain tools, in order)")
    results = execute_plan(plan)

    # Stage 6 - final response
    print_section("STEP 3 OF 3 - RESPOND (OpenAI Responses API)")
    try:
        answer, response_id, problems = create_validated_final_response(user_request, plan, results, context_text)
    except Exception as exc:
        print(f"\n{explain_error(exc)}")
        return
    if answer is None:
        print("\nThe final response could not be generated. The tool results are shown above.")
        return
    print_final_response(answer, problems)
    record_turn(user_request, results, answer, response_id)


def planner_chat():
    """Accept requests until the user presses Enter on an empty line."""
    print_section("PLANNER AGENT")
    print(f"Earlier questions in this conversation: {len(conversation['turns'])}")
    print("Type a request. Press Enter on an empty line to return to the menu.")
    while True:
        user_request = input("\nYour request: ").strip()
        if not user_request:
            print("Returning to the main menu.")
            return
        try:
            run_planner_turn(user_request)
        except Exception as exc:   # last safety net: never crash the menu
            print(f"\n{explain_error(exc)}")


def main():
    """Menu-driven terminal application."""
    show_python_environment()
    if client is None:
        print("\nWARNING: OPENAI_API_KEY is not set (or still has the placeholder value).")
        print("Menu options 2 and 3 still work. To use the planner, copy .env.example to .env and add your key.")
    while True:
        print_menu()
        choice = input("\nSelect an option: ").strip()
        if choice == "1":
            planner_chat()
        elif choice == "2":
            show_available_tools()
        elif choice == "3":
            show_sample_data()
        elif choice == "4":
            reset_conversation()
            print("\nNew conversation started. Earlier questions and tool results have been cleared.")
        elif choice == "5":
            print("\nGoodbye.")
            return
        else:
            print("\nInvalid option. Please enter a number from 1 to 5.")


# =============================================================
# 13. START APPLICATION
# =============================================================
if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")
