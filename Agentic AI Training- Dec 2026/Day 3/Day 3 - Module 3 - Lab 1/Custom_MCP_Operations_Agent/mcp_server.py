"""
mcp_server.py - A custom MCP server for operations KPIs.

WHAT IS FASTMCP?
    FastMCP is a helper library (part of the official MCP Python SDK) that makes
    it easy to build an MCP server. You write normal Python functions, decorate
    them with @mcp.tool(), and FastMCP takes care of the protocol details.

WHAT IS AN MCP SERVER?
    An MCP (Model Context Protocol) server is a small program that offers
    "tools" to any AI application that knows how to talk MCP. Think of it as a
    menu of actions the AI is allowed to use.

WHAT IS AN MCP TOOL?
    A tool is one action the server offers, for example "get the KPIs".
    Each tool has a name, a description and a list of inputs. The description
    is important: the AI reads it to decide when to use the tool.

HOW THE TOOL IS REGISTERED?
    The @mcp.tool() decorator below registers get_operations_kpis with the
    server. Its docstring becomes the tool description, and its type hints
    become the input schema. Any MCP client that calls "tools/list" will see it.

HOW THE SERVER STARTS?
    The last lines call mcp.run(transport="stdio"). The server then waits for
    messages on standard input and replies on standard output. The agent
    client starts this file for you, so you normally never run it by hand.

IMPORTANT:
    Because standard output is used for MCP messages, this file must NEVER
    print normal text. All diagnostic messages go to standard error (stderr)
    through the logger below.
"""

import json
import logging
import sys
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------------------------
# Logging: send messages to standard error only (never standard output).
# ---------------------------------------------------------------------------
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="[mcp_server] %(levelname)s: %(message)s",
)
logger = logging.getLogger("operations_mcp_server")

# ---------------------------------------------------------------------------
# Create the FastMCP server. The name is shown to clients and in MCP Inspector.
# ---------------------------------------------------------------------------
mcp = FastMCP("Operations KPI Server")

# Path to the simulated dataset. Built from this file's location so the server
# works no matter which folder you start it from.
DATA_FILE_PATH = Path(__file__).resolve().parent / "data" / "operations_data.json"

# The KPI fields the dataset must contain.
REQUIRED_KPI_FIELDS = [
    "total_work_orders",
    "completed_work_orders",
    "pending_work_orders",
    "delayed_work_orders",
    "average_resolution_time_hours",
    "sla_compliance_percentage",
]


def load_operations_data() -> dict[str, Any]:
    """
    Read the operations dataset from disk and return it as a Python dictionary.

    Raises:
        FileNotFoundError: if the JSON file does not exist.
        json.JSONDecodeError: if the file is not valid JSON.
        ValueError: if the JSON is valid but a required KPI field is missing.
    """
    # Open the file in read-only mode. This function never writes to the file.
    with open(DATA_FILE_PATH, "r", encoding="utf-8") as data_file:
        data = json.load(data_file)

    if not isinstance(data, dict):
        raise ValueError("The dataset must be a JSON object.")

    missing_fields = [field for field in REQUIRED_KPI_FIELDS if field not in data]
    if missing_fields:
        raise ValueError(f"Missing KPI fields in dataset: {', '.join(missing_fields)}")

    return data


@mcp.tool(
    description=(
        "Retrieves operational KPI information from the operations dataset. "
        "Returns total, completed, pending and delayed work orders, the average "
        "resolution time in hours, and the SLA compliance percentage. "
        "This tool is read-only and does not change any data."
    )
)
def get_operations_kpis() -> dict[str, Any]:
    """Return the operational KPIs read from the dataset file (read-only)."""
    try:
        kpi_data = load_operations_data()
    except FileNotFoundError:
        logger.error("Dataset not found at %s", DATA_FILE_PATH)
        return {
            "status": "error",
            "message": f"Operations dataset not found at {DATA_FILE_PATH.name}.",
        }
    except json.JSONDecodeError as error:
        logger.error("Dataset is not valid JSON: %s", error)
        return {
            "status": "error",
            "message": "Operations dataset is not valid JSON.",
        }
    except (ValueError, OSError) as error:
        logger.error("Could not read dataset: %s", error)
        return {
            "status": "error",
            "message": f"Could not read operations dataset: {error}",
        }

    # Return a clear, structured result that the AI can explain to the user.
    return {
        "status": "success",
        "data_source": "Simulated training dataset (data/operations_data.json)",
        "kpis": {field: kpi_data[field] for field in REQUIRED_KPI_FIELDS},
    }


if __name__ == "__main__":
    logger.info("Starting Operations KPI MCP server over STDIO...")
    # Start the server. It communicates with the client through STDIO
    # (standard input and output) until the client closes the connection.
    mcp.run(transport="stdio")
