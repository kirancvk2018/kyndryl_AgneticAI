# Custom MCP Server and Agent Client for Operations Management

An Agentic AI training lab. You will build a small **Operations Management Assistant**
that answers questions about work-order KPIs. The AI gets its numbers by calling a
**custom MCP tool** that you can inspect and test.

> **Simulated data:** All numbers come from `data/operations_data.json`. This is a
> **simulated training dataset**, not real company data.

---

## 1. Lab Overview

You will run two programs that talk to each other:

| Program | File | What it does |
|---|---|---|
| MCP server | `mcp_server.py` | Offers one tool, `get_operations_kpis`, which reads the KPI data |
| Agent client | `agent_client.py` | Chats with you, lets the AI decide when to use the tool, and writes the answers |

**Normally you start only `agent_client.py`.** It starts `mcp_server.py` for you
in the background. MCP Inspector (Section 10) is optional and is started separately.

## 2. Learning Objectives

By the end of this lab you will be able to:

1. Explain what MCP is and why AI agents use it.
2. Tell the difference between an MCP **client** and an MCP **server**.
3. Build a simple MCP tool with **FastMCP**.
4. Show how an agent **discovers** tools (`tools/list`) and **calls** them.
5. Connect an MCP tool to the **OpenAI Responses API** using function calling.
6. Use **MCP Inspector** to test a server without an AI model.
7. Keep a conversation going across several questions.

---

## 3. What Is MCP?

**MCP (Model Context Protocol)** is a standard way for AI applications to connect to
outside tools and data. Without a standard, every AI app needs custom code for every
system. With MCP, a tool is written once and any MCP-aware application can use it.

Think of it like a USB port: the port is the standard, and the device behind it can
be anything.

## 4. MCP Client and MCP Server

| Role | Meaning in this lab |
|---|---|
| **MCP server** | Offers tools. `mcp_server.py` is the server. It holds the KPI data access logic. |
| **MCP client** | Connects to a server, asks what tools it has, and calls them. The `ClientSession` inside `agent_client.py` is the client. |

The two talk over **STDIO** (standard input and output), which means the client starts
the server as a child process and they exchange messages through the terminal pipes.
This is the simplest transport and works well on a laptop with no network setup.

## 5. What Is FastMCP?

**FastMCP** is the high-level helper in the official MCP Python SDK. You write a normal
Python function and add a decorator:

```python
@mcp.tool()
def get_operations_kpis() -> dict:
    """Retrieves operational KPI information..."""
```

FastMCP reads the function name, docstring and type hints, and publishes them as an MCP
tool. You do not write any protocol code yourself.

## 6. What Is an MCP Tool?

A **tool** is one action the server offers. Each tool has:

- a **name** (`get_operations_kpis`)
- a **description** (the AI reads this to decide when to use the tool)
- an **input schema** (the parameters it accepts; this tool accepts none)

In this lab the AI does not know anything about the data until it calls the tool.

---

## 7. Project Structure

```
Custom_MCP_Operations_Agent/
│
├── mcp_server.py          # MCP server (FastMCP) with the get_operations_kpis tool
├── agent_client.py        # AI agent client (MCP client + OpenAI Responses API)
├── requirements.txt       # Python packages to install
├── .env.example           # Template for your settings (copy it to .env)
├── README.md              # This guide
└── data/
    └── operations_data.json   # Simulated operations dataset
```

Create your own `.env` file (Section 10). Do not share it.

---

## 8. Requirements

- **Windows 10 or 11**
- **Python 3.10 or later** (check with `python --version`)
- An **OpenAI API key** of your own (from https://platform.openai.com/api-keys)
- **Node.js** (only for MCP Inspector, Section 12). Download the LTS version from https://nodejs.org

---

## 9. Installation

Open **PowerShell** and go to the project folder:

```powershell
cd "C:\path\to\Custom_MCP_Operations_Agent"
```

Create a virtual environment (recommended):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks the activation script, run this once and try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Install the packages:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Check that they installed:

```powershell
python -m pip show mcp openai python-dotenv
```

> **Why `mcp` is below 2.0:** `mcp` 2.x renamed `FastMCP` to `MCPServer`. This lab uses
> the `FastMCP` name, so `requirements.txt` keeps `mcp` on the 1.x line.

---

## 10. OpenAI API Key Configuration

1. Copy the template file:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Open `.env` in Notepad:

   ```powershell
   notepad .env
   ```

3. Replace the placeholder with your own key:

   ```
   OPENAI_API_KEY=sk-your-real-key-here
   OPENAI_MODEL=gpt-4.1-mini
   ```

4. Save and close the file.

**Important:** Never paste your key into the Python code and never share your `.env`
file. If the program says the key is missing, check that the file is named exactly `.env`
(not `.env.txt`) and sits in the same folder as `agent_client.py`.

---

## 11. Running the Agent (the normal way)

Start the agent client. It launches `mcp_server.py` automatically:

```powershell
python agent_client.py
```

You should see the discovered tool:

```
Starting and connecting to the MCP server (STDIO)...

Discovered MCP tools:
  - get_operations_kpis: Retrieves operational KPI information from the operations dataset...

Ask me about operations KPIs. Type 'exit' to quit.

You: Show me the current operational KPIs.
   [Agent is calling MCP tool: get_operations_kpis]

Agent: Here are the current operational KPIs (simulated training data): ...
```

Type `exit` to stop.

### How the server runs in the background

You do **not** start `mcp_server.py` yourself. When `agent_client.py` runs, it starts
`mcp_server.py` as a child process and connects to it over STDIO. When you type `exit`,
the server stops too.

---

## 12. Using MCP Inspector

MCP Inspector is a web-based testing tool made by the MCP project. It lets you see the
server's tools and call them **without** an AI model or an OpenAI key. It is installed
and run separately through `npx`; it is **not** in `requirements.txt`.

Open a **second** PowerShell window in the project folder (keep the agent closed or use
a different window) and run:

```powershell
npx @modelcontextprotocol/inspector python mcp_server.py
```

Then:

1. Your browser opens the Inspector page (usually `http://localhost:6274`). If it does
   not open, copy the URL printed in the terminal.
2. In the left panel, check that **Transport Type** is `STDIO`, **Command** is `python`,
   and **Arguments** is `mcp_server.py`. Click **Connect**.
3. Click the **Tools** tab, then **List Tools**. You should see `get_operations_kpis`.
4. Click `get_operations_kpis`, then **Run Tool**.
5. Read the result panel. It shows the KPI JSON.

### What to observe in the Inspector

- **Tool discovery:** the tool name and description appear without any AI involved.
  This is the same `tools/list` step the agent client performs.
- **Input schema:** the tool has no parameters, so the form is empty.
- **Structured result:** `status`, `data_source` and `kpis` come back exactly as the
  server built them.
- **Read-only behaviour:** running the tool many times never changes the data file.

Press `Ctrl+C` in the terminal to stop the Inspector.

---

## 13. Classroom Demonstration Scenarios

Start the agent (`python agent_client.py`) and ask these questions in order.
Scenario 6 depends on the earlier questions in the same session.

| # | You type | What should happen |
|---|---|---|
| 1 | `Show me the current operational KPIs.` | The agent calls `get_operations_kpis` and lists all six KPIs. |
| 2 | `How many work orders are delayed?` | The agent calls the tool and answers **15**. |
| 3 | `What is our SLA compliance percentage?` | The agent calls the tool and answers **92.5%**. |
| 4 | `Summarize the overall operational performance.` | The agent calls the tool and writes a short, business-friendly summary. |
| 5 | `Compare completed and pending work orders.` | The agent compares **110 completed** with **25 pending**. |
| 6 | `And what share of the total is that?` | Uses the earlier context (the comparison) to answer about completed work and total work orders without restating the question. |

Scenario 6 only works if you ask in the **same** run of `agent_client.py`. Restarting
the program starts a new conversation.

---

## 14. Expected Outputs

The reference values come from the dataset:

| KPI | Value |
|---|---|
| Total work orders | 150 |
| Completed work orders | 110 |
| Pending work orders | 25 |
| Delayed work orders | 15 |
| Average resolution time | 18.5 hours |
| SLA compliance | 92.5% |

Check: 110 completed + 25 pending + 15 delayed = 150 total work orders.

The AI's wording will differ each time, but the **numbers should match the table**. If a
number is wrong, check the tool result in the MCP Inspector (Section 12).

---

## 15. Troubleshooting

| Problem | Likely cause and fix |
|---|---|
| `ERROR: OPENAI_API_KEY is missing.` | You have not created `.env`, or the key is still the placeholder. Follow Section 10. |
| `'python' is not recognized` | Python is not on your PATH. Reinstall Python and tick **Add python.exe to PATH**, or use `py` instead of `python`. |
| `ModuleNotFoundError: No module named 'mcp'` (or `openai`, `dotenv`) | The packages are not installed in the active environment. Activate `.venv` and run `python -m pip install -r requirements.txt`. |
| `.\.venv\Scripts\Activate.ps1 cannot be loaded because running scripts is disabled` | Run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`, then activate again. |
| `ERROR: Could not connect to the MCP server` | `mcp_server.py` is not in the same folder as `agent_client.py`, or the server crashed. Run the Inspector (Section 12) to see the error. |
| `Operations dataset is not valid JSON.` in the answer | `data/operations_data.json` has been edited and is broken. Restore the original file (the values are listed in Section 14). |
| `Operations dataset not found` | The `data` folder or `operations_data.json` is missing or in the wrong place. |
| `AuthenticationError` / `401` | The API key is wrong, expired or copied with extra spaces. Create a new key and update `.env`. |
| `RateLimitError` / `429` or `insufficient_quota` | Your OpenAI account has no available credit or has hit a rate limit. Check your billing page. |
| `npx : The term 'npx' is not recognized` | Node.js is not installed. Install the LTS version from https://nodejs.org and open a new PowerShell window. |
| Inspector page is blank or will not connect | Check the terminal running `npx` for errors. Make sure you are in the project folder so `mcp_server.py` is found. |
| The agent answers without calling the tool | Ask more clearly, for example "Use the KPI tool to tell me the delayed work orders." |

**Tip:** Log messages from the server appear in the same terminal as lines starting with
`[mcp_server]`. They do not appear in the chat answers.

---

## Appendix: How the Agent Works (for the trainer)

1. `agent_client.py` starts `mcp_server.py` over STDIO and sends `initialize`.
2. It calls `tools/list` and prints the tool name and description.
3. It converts each MCP tool into an OpenAI **function tool** using the MCP input schema.
4. Your question goes to `client.responses.create(...)` with those tools.
5. If the model returns a `function_call` item, the client calls the same tool through
   the MCP session (`tools/call`) and sends the result back as a
   `function_call_output` item.
6. The model writes the final answer.
7. Each response ID is stored and sent as `previous_response_id` next time, which keeps
   the conversation going.

No second, hardcoded copy of the tool exists in the agent. If you add a new tool to
`mcp_server.py`, the agent discovers it automatically on the next start.
