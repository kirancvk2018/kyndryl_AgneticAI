"""
react_operations_agent.py
-------------------------
A beginner-friendly ReAct (Reason -> Act -> Observe) agent for a simulated
Operations Management environment.

 * The OpenAI Responses API decides what to do next: call a tool, or answer.
 * Five read-only LangChain @tool functions provide the operational data.
 * Native tool calling: the model returns function_call items, Python runs the
   matching approved tool, and the result goes back as a function_call_output.
   The loop repeats until the model answers. previous_response_id keeps the
   conversation, including earlier tool results, on the Responses API side.

Run with:  python react_operations_agent.py
"""

# ============================================================
# SECTION 1: IMPORT REQUIRED LIBRARIES
# ============================================================
import importlib.metadata  # reads installed package versions (display only)
import importlib.util      # checks whether pip is available (display only)
import json                # converts tool inputs and outputs to and from JSON text
import os                  # reads environment variables and file paths
import sys                 # reads the Python version and interpreter location

from dotenv import load_dotenv               # reads the .env file
from langchain.tools import tool             # decorator that turns a Python function into a LangChain tool
from openai import (                         # OpenAI SDK and its error types
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    OpenAI,
    RateLimitError,
)


# ============================================================
# SECTION 2: LOAD ENVIRONMENT VARIABLES
# ============================================================
# Read the .env file that sits next to this script (copy .env.example to .env).
SCRIPT_FOLDER = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(SCRIPT_FOLDER, ".env"))

PLACEHOLDER_API_KEY = "your_api_key_here"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "").strip() or "gpt-5.4"

# Guardrail settings
MAX_TOOL_CALLS_PER_REQUEST = 5   # hard limit on tool calls for one user request
SNAPSHOT_DATE = "2026-11-29"     # the sample data is a fixed snapshot; "overdue" is judged against this date


# ============================================================
# SECTION 3: DISPLAY EXISTING PYTHON ENVIRONMENT INFORMATION
# ============================================================
def show_python_environment():
    """Prints which Python interpreter is running and which packages are available."""
    print("PYTHON ENVIRONMENT")
    print(f"  Python version : {sys.version.split()[0]}")
    print(f"  Executable     : {sys.executable}")
    in_virtual_env = sys.prefix != sys.base_prefix
    print(f"  Virtual env    : {'yes' if in_virtual_env else 'no (using the installed Python)'}")
    print(f"  pip available  : {'yes' if importlib.util.find_spec('pip') else 'no'}")
    for package_name in ["openai", "python-dotenv", "langchain"]:
        try:
            version = importlib.metadata.version(package_name)
        except importlib.metadata.PackageNotFoundError:
            version = "NOT INSTALLED - run: python -m pip install -r requirements.txt"
        print(f"  {package_name:<14}: {version}")
    api_key_ready = bool(OPENAI_API_KEY) and OPENAI_API_KEY != PLACEHOLDER_API_KEY
    print(f"  API key loaded : {'yes' if api_key_ready else 'no'}")
    print(f"  Model          : {OPENAI_MODEL}")


# ============================================================
# SECTION 4: INITIALIZE THE OPENAI CLIENT
# ============================================================
def create_openai_client():
    """Creates the OpenAI client. Returns None when no real API key is configured."""
    if not OPENAI_API_KEY or OPENAI_API_KEY == PLACEHOLDER_API_KEY:
        return None
    return OpenAI(api_key=OPENAI_API_KEY)


openai_client = create_openai_client()


# ============================================================
# SECTION 5: ASSISTANT INSTRUCTIONS (sent with every request)
# ============================================================
ASSISTANT_INSTRUCTIONS = """
You are an operations management assistant for a manufacturing company.
You investigate work orders, inventory, resource allocation, operational KPIs and vendor performance.

HOW YOU WORK (ReAct loop):
1. REASON: decide what information the question needs.
2. ACT: if data is missing, call the most suitable tool. Call several tools, one after another, when the question needs more than one source.
3. OBSERVE: read each tool result. Decide whether you can answer now or need another tool.
4. Repeat only while information is missing. When you have enough information, write the final answer and do not call any tool.

RULES:
- All tools are read-only. You cannot create, change or approve any record.
- State only facts (IDs, statuses, quantities, dates, percentages, ratings) that come from tool results in this conversation. Never invent data.
- The earlier questions and tool results of this conversation are available to you. Use them for follow-up questions. Call a tool again only if you need data that is not already there.
- If a record is not found or a tool reports an error, say so clearly. Do not guess.
- If the data does not contain something the answer needs (for example labour hours required by a work order), state that as a limitation.
- Before calling a tool, write one short sentence that explains why you need it.
- For simple questions, give a short, direct answer.
- For analysis questions, use this structure:
  Summary
  Key findings (quote the IDs and numbers from the tool results)
  Risks and issues
  Recommended actions
"""


# ============================================================
# SECTION 6: OPERATIONS DATASETS (read-only sample data)
# ============================================================
# How the datasets relate to each other:
#   - A work order needs a product (inventory) and is worked on by resources.
#   - A product is supplied by a vendor.
#   - The KPIs summarise the performance of the whole operation.

PRODUCTS = {
    "P101": {
        "product_name": "Hydraulic Seal Kit",
        "available_quantity": 120,
        "reorder_level": 40,
        "warehouse_location": "Warehouse North - Bay A1",
    },
    "P102": {
        "product_name": "Industrial Bearing 6204",
        "available_quantity": 35,
        "reorder_level": 50,
        "warehouse_location": "Warehouse North - Bay B2",
    },
    "P103": {
        "product_name": "24V Control Relay",
        "available_quantity": 0,
        "reorder_level": 15,
        "warehouse_location": "Warehouse South - Bay C1",
    },
    "P104": {
        "product_name": "Conveyor Belt Section",
        "available_quantity": 18,
        "reorder_level": 10,
        "warehouse_location": "Warehouse South - Bay D3",
    },
    "P105": {
        "product_name": "Gearbox Lubricant LX-5",
        "available_quantity": 60,
        "reorder_level": 25,
        "warehouse_location": "Warehouse North - Bay A4",
    },
}

WORK_ORDERS = {
    "WO1001": {
        "description": "Replace hydraulic seals on Press 3",
        "assigned_team": "Maintenance Team A",
        "priority": "High",
        "status": "Completed",
        "due_date": "2026-11-20",
        "product_id": "P101",
        "required_quantity": 10,
    },
    "WO1002": {
        "description": "Replace worn bearings on Conveyor Line 2",
        "assigned_team": "Maintenance Team B",
        "priority": "High",
        "status": "In Progress",
        "due_date": "2026-12-03",
        "product_id": "P102",
        "required_quantity": 40,
    },
    "WO1003": {
        "description": "Replace worn belt section on Line 1",
        "assigned_team": "Maintenance Team B",
        "priority": "Medium",
        "status": "Pending",
        "due_date": "2026-12-10",
        "product_id": "P104",
        "required_quantity": 2,
    },
    "WO1004": {
        "description": "Replace control relay on Packaging Line 4",
        "assigned_team": "Electrical Team",
        "priority": "High",
        "status": "On Hold - Awaiting Parts",
        "due_date": "2026-11-25",
        "product_id": "P103",
        "required_quantity": 6,
    },
    "WO1005": {
        "description": "Quarterly lubrication service for Gearbox G7",
        "assigned_team": "Maintenance Team A",
        "priority": "Low",
        "status": "Scheduled",
        "due_date": "2026-12-15",
        "product_id": "P105",
        "required_quantity": 8,
    },
    "WO1006": {
        "description": "Emergency repair of Compressor C2",
        "assigned_team": "Mechanical Team",
        "priority": "Critical",
        "status": "In Progress",
        "due_date": "2026-11-30",
        "product_id": None,
        "required_quantity": 0,
    },
}

RESOURCES = {
    "R201": {
        "resource_name": "Maintenance Crew A",
        "resource_type": "Labor",
        "assigned_work_orders": ["WO1001", "WO1005"],
        "total_capacity_hours": 80,
        "allocated_hours": 72,
    },
    "R202": {
        "resource_name": "Bearing Press Tool Kit",
        "resource_type": "Equipment",
        "assigned_work_orders": ["WO1002"],
        "total_capacity_hours": 40,
        "allocated_hours": 16,
    },
    "R203": {
        "resource_name": "Maintenance Crew B",
        "resource_type": "Labor",
        "assigned_work_orders": ["WO1002", "WO1003"],
        "total_capacity_hours": 80,
        "allocated_hours": 78,
    },
    "R204": {
        "resource_name": "Mobile Crane Unit",
        "resource_type": "Equipment",
        "assigned_work_orders": ["WO1006"],
        "total_capacity_hours": 40,
        "allocated_hours": 40,
    },
    "R205": {
        "resource_name": "Electrical Technician Pool",
        "resource_type": "Labor",
        "assigned_work_orders": ["WO1004"],
        "total_capacity_hours": 80,
        "allocated_hours": 30,
    },
    "R206": {
        "resource_name": "Hydraulic Test Rig",
        "resource_type": "Equipment",
        "assigned_work_orders": ["WO1001"],
        "total_capacity_hours": 40,
        "allocated_hours": 0,
    },
}

VENDORS = {
    "V101": {
        "vendor_name": "Nordic Bearings Ltd",
        "supplied_product_ids": ["P102"],
        "delivery_performance_pct": 91.5,
        "quality_score": 94.0,
        "total_orders": 128,
    },
    "V102": {
        "vendor_name": "Apex Electrical Supply",
        "supplied_product_ids": ["P103"],
        "delivery_performance_pct": 68.5,
        "quality_score": 85.0,
        "total_orders": 64,
    },
    "V103": {
        "vendor_name": "Hydraulic Sealing Co",
        "supplied_product_ids": ["P101"],
        "delivery_performance_pct": 97.0,
        "quality_score": 96.5,
        "total_orders": 210,
    },
    "V104": {
        "vendor_name": "Metro Conveyor Components",
        "supplied_product_ids": ["P104"],
        "delivery_performance_pct": 58.0,
        "quality_score": 74.0,
        "total_orders": 22,
    },
}

OPERATIONS_KPIS = {
    "order_fulfilment_rate": {"label": "Order Fulfilment Rate", "value": 93.2, "target": 95.0},
    "inventory_accuracy": {"label": "Inventory Accuracy", "value": 97.8, "target": 98.0},
    "on_time_delivery": {"label": "On-Time Delivery", "value": 88.4, "target": 92.0},
    "work_order_completion_rate": {"label": "Work Order Completion Rate", "value": 81.0, "target": 85.0},
    "operational_efficiency": {"label": "Operational Efficiency", "value": 82.7, "target": 85.0},
}


# ============================================================
# SECTION 7: LANGCHAIN CUSTOM TOOLS (all read-only)
# ============================================================
# @tool turns each function into a LangChain tool. LangChain uses the function
# name, the docstring and the type hints to build the input schema sent to the model.
# Every tool returns the same JSON shape: status, message and (optionally) records.

def build_tool_result(status, message, records=None):
    """Creates the JSON text that every tool returns, so the model always sees one format."""
    result = {"status": status, "message": message}
    if records is not None:
        result["records"] = records
    return json.dumps(result)


def format_work_order(work_order_id, record):
    """Converts one stored work order into the fields the tool returns."""
    is_open = record["status"] != "Completed"
    return {
        "work_order_id": work_order_id,
        "work_order_description": record["description"],
        "assigned_team": record["assigned_team"],
        "priority": record["priority"],
        "current_status": record["status"],
        "due_date": record["due_date"],
        "is_overdue": is_open and record["due_date"] < SNAPSHOT_DATE,
        "linked_product_id": record["product_id"],
        "required_quantity": record["required_quantity"],
    }


@tool
def work_order_lookup(work_order_id: str = "", product_id: str = "", open_only: bool = False) -> str:
    """Look up work orders: description, assigned team, priority, current status and due date.
    Use work_order_id (for example WO1002) for one work order.
    Use product_id (for example P102) to find the work orders that need a product.
    Set open_only to true to include only work orders that are not completed.
    Leave all inputs empty to list every work order."""
    wanted_id = work_order_id.strip().upper()
    wanted_product = product_id.strip().upper()
    matches = []
    for current_id, record in WORK_ORDERS.items():
        if wanted_id and current_id != wanted_id:
            continue
        if wanted_product and record["product_id"] != wanted_product:
            continue
        if open_only and record["status"] == "Completed":
            continue
        matches.append(format_work_order(current_id, record))

    if not matches:
        return build_tool_result("not_found", f"No matching work orders. Known work order IDs: {', '.join(WORK_ORDERS)}.")
    return build_tool_result("success", f"{len(matches)} work order(s) found.", matches)


def stock_status_for(quantity, reorder_level):
    """Simple stock rule: zero is out of stock, below the reorder level is a warning, otherwise in stock."""
    if quantity == 0:
        return "Out of stock"
    if quantity < reorder_level:
        return "Below reorder level"
    return "In stock"


@tool
def inventory_status(product_id: str = "") -> str:
    """Check inventory for a product: available quantity, reorder level, warehouse location and stock status.
    Use product_id (for example P102). Leave it empty to list all products."""
    wanted = product_id.strip().upper()
    matches = []
    for current_id, record in PRODUCTS.items():
        if wanted and current_id != wanted:
            continue
        quantity = record["available_quantity"]
        reorder_level = record["reorder_level"]
        matches.append({
            "product_id": current_id,
            "product_name": record["product_name"],
            "available_quantity": quantity,
            "reorder_level": reorder_level,
            "units_below_reorder_level": max(reorder_level - quantity, 0),
            "warehouse_location": record["warehouse_location"],
            "stock_status": stock_status_for(quantity, reorder_level),
        })

    if not matches:
        return build_tool_result("not_found", f"No matching product. Known product IDs: {', '.join(PRODUCTS)}.")
    return build_tool_result("success", f"{len(matches)} product(s) found.", matches)


def resource_status_for(utilization_percentage):
    """Turns a utilization percentage into a simple status label."""
    if utilization_percentage >= 100:
        return "Fully allocated"
    if utilization_percentage >= 90:
        return "Near capacity"
    return "Available"


@tool
def resource_allocation_summary(resource_id: str = "", work_order_id: str = "") -> str:
    """Check resource allocation (labour crews and equipment): assigned work orders, available capacity, utilization and status.
    Use resource_id (for example R203) for one resource.
    Use work_order_id (for example WO1002) to find the resources assigned to a work order.
    Leave both inputs empty to list all resources."""
    wanted_resource = resource_id.strip().upper()
    wanted_work_order = work_order_id.strip().upper()
    matches = []
    for current_id, record in RESOURCES.items():
        if wanted_resource and current_id != wanted_resource:
            continue
        if wanted_work_order and wanted_work_order not in record["assigned_work_orders"]:
            continue
        total_hours = record["total_capacity_hours"]
        allocated_hours = record["allocated_hours"]
        utilization = round(allocated_hours / total_hours * 100, 1) if total_hours else 0.0
        matches.append({
            "resource_id": current_id,
            "resource_name": record["resource_name"],
            "resource_type": record["resource_type"],
            "assigned_work_orders": record["assigned_work_orders"],
            "total_capacity_hours": total_hours,
            "allocated_hours": allocated_hours,
            "available_capacity_hours": total_hours - allocated_hours,
            "utilization_percentage": utilization,
            "resource_status": resource_status_for(utilization),
        })

    if not matches:
        return build_tool_result("not_found", f"No matching resource. Known resource IDs: {', '.join(RESOURCES)}.")
    return build_tool_result("success", f"{len(matches)} resource(s) found.", matches)


@tool
def operations_kpi_retrieval(kpi_name: str = "all") -> str:
    """Retrieve operational performance KPIs with their targets: order fulfilment rate, inventory accuracy,
    on-time delivery, work order completion rate and operational efficiency.
    Use kpi_name such as "operational efficiency" or "on-time delivery".
    Use "all" or leave it empty to list every KPI."""
    query = kpi_name.strip().lower().replace("-", " ").replace(" ", "_")
    query = query.replace("fulfillment", "fulfilment")  # accept US and UK spelling
    selected = []
    for kpi_id, record in OPERATIONS_KPIS.items():
        label_key = record["label"].lower().replace(" ", "_")
        if query in ("", "all") or query in kpi_id or query in label_key:
            value = record["value"]
            target = record["target"]
            selected.append({
                "kpi_name": kpi_id,
                "label": record["label"],
                "value_percent": value,
                "target_percent": target,
                "gap_to_target_points": round(value - target, 1),
                "status": "On target" if value >= target else "Below target",
            })

    if not selected:
        return build_tool_result("not_found", f"No matching KPI. Known KPI names: {', '.join(OPERATIONS_KPIS)}.")
    return build_tool_result("success", f"{len(selected)} KPI(s) found.", selected)


def performance_rating_for(overall_score):
    """Turns an overall vendor score (0-100) into a rating label."""
    if overall_score >= 90:
        return "Excellent"
    if overall_score >= 80:
        return "Good"
    if overall_score >= 70:
        return "Fair"
    return "Poor"


@tool
def vendor_performance_query(vendor_id: str = "") -> str:
    """Retrieve vendor (supplier) performance: delivery performance, quality score, total orders,
    supplied products and an overall performance rating.
    Use vendor_id (for example V101). Leave it empty to list all vendors."""
    wanted = vendor_id.strip().upper()
    matches = []
    for current_id, record in VENDORS.items():
        if wanted and current_id != wanted:
            continue
        overall_score = round((record["delivery_performance_pct"] + record["quality_score"]) / 2, 1)
        matches.append({
            "vendor_id": current_id,
            "vendor_name": record["vendor_name"],
            "supplied_product_ids": record["supplied_product_ids"],
            "delivery_performance_pct": record["delivery_performance_pct"],
            "quality_score": record["quality_score"],
            "total_orders": record["total_orders"],
            "overall_score": overall_score,
            "performance_rating": performance_rating_for(overall_score),
        })

    if not matches:
        return build_tool_result("not_found", f"No matching vendor. Known vendor IDs: {', '.join(VENDORS)}.")
    return build_tool_result("success", f"{len(matches)} vendor(s) found.", matches)


# ============================================================
# SECTION 8: TOOL REGISTRY (the only tools the agent may run)
# ============================================================
APPROVED_TOOLS = {
    "work_order_lookup": work_order_lookup,
    "inventory_status": inventory_status,
    "resource_allocation_summary": resource_allocation_summary,
    "operations_kpi_retrieval": operations_kpi_retrieval,
    "vendor_performance_query": vendor_performance_query,
}


def build_tool_definitions():
    """
    Describes every approved tool in the format the Responses API expects:
    name, description and a JSON schema for the inputs (taken from the @tool functions).
    """
    definitions = []
    for tool_name, lc_tool in APPROVED_TOOLS.items():
        schema = lc_tool.tool_call_schema.model_json_schema()
        definitions.append({
            "type": "function",
            "name": tool_name,
            "description": lc_tool.description,
            "parameters": {
                "type": "object",
                "properties": schema.get("properties", {}),
                "required": schema.get("required", []),
                "additionalProperties": False,
            },
            "strict": False,
        })
    return definitions


TOOL_DEFINITIONS = build_tool_definitions()


# ============================================================
# SECTION 9: THE REACT LOOP (native Responses API tool calling)
# ============================================================
# One loop, four steps:
#   1. Send the question (or the tool results) to the Responses API.
#   2. If the response contains function_call items, run each approved tool.
#   3. Send the results back as function_call_output items, linked by call_id.
#   4. If the response contains no function_call items, it is the final answer.
# previous_response_id links every request to the one before it, so the model
# keeps the whole conversation, including earlier tool results.

def print_banner(text):
    print("\n" + "=" * 60)
    print(text)
    print("=" * 60)


def print_cycle_header(cycle_number):
    print("\n" + "-" * 60)
    print(f"REACT CYCLE {cycle_number}")
    print("-" * 60)


def print_error(message):
    print(f"\n[ERROR] {message}")


def get_function_calls(response):
    """Returns the function_call items the model produced in this response (may be an empty list)."""
    output_items = getattr(response, "output", None) or []
    return [item for item in output_items if getattr(item, "type", None) == "function_call"]


def get_output_text(response):
    """Returns any plain text the model wrote in this response (may be empty)."""
    return (getattr(response, "output_text", "") or "").strip()


def ask_model(model_input, previous_response_id, tools_allowed=True):
    """
    One call to the OpenAI Responses API.
      model_input          - the question (first call) or the function_call_output items (later calls)
      previous_response_id - the response this call continues from (None for a new conversation)
      tools_allowed        - False forces a plain-text answer (used after the tool-call limit)
    Returns the response, or None if the call failed (the reason is printed).
    """
    if openai_client is None:
        print_error("No OpenAI API key is configured. Copy .env.example to .env and add your key.")
        return None

    request = {
        "model": OPENAI_MODEL,
        "instructions": ASSISTANT_INSTRUCTIONS,  # sent with every request
        "input": model_input,
        "tools": TOOL_DEFINITIONS,
    }
    if previous_response_id:
        request["previous_response_id"] = previous_response_id
    if not tools_allowed:
        request["tool_choice"] = "none"

    try:
        return openai_client.responses.create(**request)
    except AuthenticationError:
        print_error("Invalid API key. Check OPENAI_API_KEY in your .env file.")
    except RateLimitError:
        print_error("Rate limit or quota reached. Wait a moment and try again.")
    except APIConnectionError:
        print_error("Network connection problem. Check your internet connection and try again.")
    except NotFoundError:
        print_error(
            f"OpenAI could not find model '{OPENAI_MODEL}' or the saved conversation step. "
            "Check OPENAI_MODEL in .env, or start a new conversation (menu option 4)."
        )
    except BadRequestError as error:
        print_error(f"OpenAI rejected the request: {error.message}")
    except APIStatusError as error:
        print_error(f"OpenAI returned an error (HTTP {error.status_code}). Try again later.")
    return None


def parse_arguments(tool_name, raw_text):
    """Turns the model's JSON arguments into a dictionary. Raises ValueError if they are not valid for the tool."""
    arguments = json.loads(raw_text or "{}")
    if not isinstance(arguments, dict):
        raise ValueError("the tool arguments must be a JSON object")
    # A null value means "not provided", so it is dropped.
    arguments = {name: value for name, value in arguments.items() if value is not None}
    # LangChain ignores inputs it does not know, so unknown names are rejected here instead.
    unknown = [name for name in arguments if name not in APPROVED_TOOLS[tool_name].args]
    if unknown:
        raise ValueError(f"unknown input(s): {', '.join(unknown)}")
    return arguments


def run_tool_call(call, call_number):
    """
    ACT and OBSERVE for one tool request from the model.
    Only approved tool names run. LangChain checks the inputs against each tool's schema.
    Returns the output text that is sent back to the model.
    """
    label = f"ACT [{call_number}/{MAX_TOOL_CALLS_PER_REQUEST}]"

    if call.name not in APPROVED_TOOLS:
        print(f"{label} : REJECTED '{call.name}' - not an approved tool")
        output_text = build_tool_result(
            "rejected",
            f"'{call.name}' is not an approved tool. Approved tools: {', '.join(APPROVED_TOOLS)}.",
        )
        show_observation(output_text)
        return output_text

    try:
        arguments = parse_arguments(call.name, call.arguments)
    except ValueError as error:
        print(f"{label} : REJECTED '{call.name}' - {error}")
        output_text = build_tool_result("rejected", f"Invalid tool arguments: {error}.")
        show_observation(output_text)
        return output_text

    print(f"{label} : {call.name}  input={json.dumps(arguments)}")
    try:
        output_text = str(APPROVED_TOOLS[call.name].invoke(arguments))
    except Exception as error:  # inputs that break the schema, or a tool failure: the app keeps running
        output_text = build_tool_result("error", f"The tool could not run with these inputs: {error}")
    show_observation(output_text)
    return output_text


def run_react_request(user_request, state):
    """
    Runs one question through the ReAct loop: Reason -> Act -> Observe, repeated, then Respond.
    Returns True when a final answer was given, otherwise False.
    """
    print_banner(f'USER REQUEST: "{user_request}"')

    model_input = user_request
    previous_response_id = state["previous_response_id"]
    tools_allowed = True
    tool_calls_used = 0
    limit_reached = False

    # The loop always ends: each cycle either runs tools (at most MAX_TOOL_CALLS_PER_REQUEST of them)
    # or switches tools off once the limit is reached. The last two cycles cover that final answer.
    for cycle_number in range(1, MAX_TOOL_CALLS_PER_REQUEST + 3):
        response = ask_model(model_input, previous_response_id, tools_allowed)
        if response is None:
            return False  # the reason has already been printed
        previous_response_id = response.id
        function_calls = get_function_calls(response)
        model_text = get_output_text(response)

        # No tool requested: this response is the final answer (Respond).
        if not function_calls:
            print_cycle_header(cycle_number)
            print("REASON : The model has enough information to answer.")
            print("STATUS : COMPLETING - generating the final response.")
            show_final_response(model_text, limit_reached)
            state["previous_response_id"] = response.id  # the next question continues from here
            return True

        # Tools were switched off after the limit, yet the model still asked for one.
        if not tools_allowed:
            print_error("The model kept asking for tools after the limit. Stopping this request.")
            return False

        # Tool(s) requested: Reason -> Act -> Observe.
        print_cycle_header(cycle_number)
        print(f"REASON : {model_text or 'The model selected the next tool(s) to gather missing information.'}")

        # One function_call_output per call, linked to it by call_id.
        model_input = []
        for call in function_calls:
            if tool_calls_used < MAX_TOOL_CALLS_PER_REQUEST:
                tool_calls_used += 1
                output_text = run_tool_call(call, tool_calls_used)
            else:
                limit_reached = True
                output_text = build_tool_result(
                    "not_executed", "Not executed: the tool-call limit for this request was reached."
                )
            model_input.append({"type": "function_call_output", "call_id": call.call_id, "output": output_text})

        if limit_reached:
            tools_allowed = False
            print(f"STATUS : TOOL LIMIT REACHED ({MAX_TOOL_CALLS_PER_REQUEST}) - "
                  "asking the model to answer with the information gathered so far.")
        else:
            print(f"STATUS : CONTINUING - observations sent back to the model "
                  f"({tool_calls_used} of {MAX_TOOL_CALLS_PER_REQUEST} tool calls used).")

    print_error("The request did not finish within the allowed number of steps.")
    return False


# ============================================================
# SECTION 10: OBSERVATION AND FINAL RESPONSE DISPLAY
# ============================================================
def show_observation(output_text):
    """Prints the actual tool output, so the audience sees exactly what the model receives."""
    try:
        pretty_text = json.dumps(json.loads(output_text), indent=2)
    except (json.JSONDecodeError, TypeError):
        pretty_text = str(output_text)
    print("OBSERVE: actual tool output:")
    for line in pretty_text.splitlines():
        print(f"    {line}")


def show_final_response(answer_text, limit_reached):
    """Displays the model's final answer. If the tool limit was reached, says so first."""
    print("\n" + "=" * 60)
    if limit_reached:
        print(f"NOTICE: This request could not be completed within the limit of {MAX_TOOL_CALLS_PER_REQUEST} tool call(s).")
        print("        The answer below is based only on the information gathered so far.")
        print("-" * 60)
    print("FINAL RESPONSE")
    print("-" * 60)
    print(answer_text or "(The model returned no text. Please rephrase the request.)")
    print("=" * 60)


# ============================================================
# SECTION 11: CONVERSATION STATE
# ============================================================
# The only state kept in Python is the ID of the last response. The Responses API keeps the
# conversation (questions, tool calls and tool results) and each new question continues from this ID.
def new_conversation_state():
    return {"previous_response_id": None}


def reset_conversation(state):
    """Starts a fresh conversation: the next question is not linked to any earlier response."""
    state["previous_response_id"] = None


CONVERSATION = new_conversation_state()


# ============================================================
# SECTION 12: TERMINAL MENU
# ============================================================
def print_main_menu():
    print("\n" + "=" * 50)
    print("           OPERATIONS REACT AGENT")
    print("        Powered by OpenAI + LangChain")
    print("=" * 50)
    print("1. Start ReAct Agent")
    print("2. View Available Tools")
    print("3. View Sample Operational Data")
    print("4. Start New Conversation")
    print("5. Exit")


def start_agent_conversation():
    """Menu option 1: a chat loop. Each question is one ReAct request, and the conversation carries over."""
    if openai_client is None:
        print_error("No OpenAI API key is configured. Copy .env.example to .env, add your key, then restart the app.")
        return

    print("\nAgent ready. Ask an operations question.")
    print("Commands: 'new' = start a new conversation | 'back' = return to the main menu")
    while True:
        user_text = input("\nYou: ").strip()
        if not user_text:
            print("Please type a request (or 'back' to return to the menu).")
            continue
        if user_text.lower() == "back":
            return
        if user_text.lower() == "new":
            reset_conversation(CONVERSATION)
            print("New conversation started. Earlier context has been cleared.")
            continue
        try:
            run_react_request(user_text, CONVERSATION)
        except Exception as error:  # last-resort safety net so the chat keeps running
            print_error(f"Unexpected problem while processing the request: {error}")


def show_available_tools():
    print("\nAVAILABLE TOOLS (all read-only)")
    for number, definition in enumerate(TOOL_DEFINITIONS, start=1):
        input_labels = []
        for field_name, field_schema in definition["parameters"]["properties"].items():
            kind = "true/false" if field_schema.get("type") == "boolean" else "text"
            input_labels.append(f"{field_name} ({kind})")
        print(f"\n{number}. {definition['name']}")
        print(f"   Purpose: {definition['description'].splitlines()[0]}")
        print(f"   Inputs : {', '.join(input_labels)}")


def show_sample_data():
    print(f"\nSAMPLE OPERATIONAL DATA (snapshot date {SNAPSHOT_DATE})")

    print("\nWork orders:")
    for work_order_id, record in WORK_ORDERS.items():
        product = record["product_id"] or "none"
        print(f"  {work_order_id} | {record['priority']:<8} | {record['status']:<26} | due {record['due_date']} | {record['assigned_team']} | product {product}")

    print("\nProducts (inventory):")
    for product_id, record in PRODUCTS.items():
        print(f"  {product_id} | {record['product_name']} | available {record['available_quantity']} | reorder level {record['reorder_level']} | {record['warehouse_location']}")

    print("\nResources (allocation):")
    for resource_id, record in RESOURCES.items():
        work_orders = ", ".join(record["assigned_work_orders"])
        print(f"  {resource_id} | {record['resource_name']} | {record['resource_type']} | {work_orders} | {record['allocated_hours']}/{record['total_capacity_hours']} hours allocated")

    print("\nVendors:")
    for vendor_id, record in VENDORS.items():
        print(f"  {vendor_id} | {record['vendor_name']} | delivery {record['delivery_performance_pct']}% | quality {record['quality_score']} | orders {record['total_orders']}")

    print("\nOperations KPIs:")
    for kpi_id, record in OPERATIONS_KPIS.items():
        print(f"  {record['label']}: {record['value']}% (target {record['target']}%)")


def main():
    show_python_environment()
    while True:
        print_main_menu()
        choice = input("\nSelect an option: ").strip()
        if choice == "1":
            start_agent_conversation()
        elif choice == "2":
            show_available_tools()
        elif choice == "3":
            show_sample_data()
        elif choice == "4":
            reset_conversation(CONVERSATION)
            print("\nNew conversation started. Earlier context has been cleared.")
        elif choice == "5":
            print("\nGoodbye.")
            return
        else:
            print("\nInvalid option. Please enter a number from 1 to 5.")


# ============================================================
# SECTION 13: START THE APPLICATION
# ============================================================
if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n\nExiting. Goodbye.")
