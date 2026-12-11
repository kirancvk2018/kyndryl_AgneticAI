# End-to-End Operations MCP Assistant

A beginner-friendly lab. One AI assistant answers operations questions by using tools from **two** sources:

1. **A local MCP server** that you can read and change (`local_mcp_server.py`). It uses **simulated training data**, stored separately in `data/work_orders.json`.
2. **A real, hosted, authenticated MCP server**: the official **GitHub Remote MCP Server**. It is used in **read-only** mode.

You will type questions in plain English. The assistant decides which tools to use, runs them, and writes one combined answer.

---

## 1. What you will build

```
You (question in the terminal)
   |
   v
main.py  ---- the "bridge" (Python acts as the MCP client) ----
   |                                   |
   | STDIO (starts a background        | Streamable HTTP + your GitHub token
   v   process on your computer)      v
local_mcp_server.py               GitHub Remote MCP Server (hosted by GitHub)
(simulated work orders, KPIs)     (read-only: repositories, issues)
   |                                   |
   +---------------+-------------------+
                   v
        OpenAI Responses API  -->  one consolidated answer
```

---

## 2. Key concepts (plain English)

| Term | Meaning |
|---|---|
| **MCP (Model Context Protocol)** | A standard way for AI applications to use tools provided by other programs. |
| **MCP server** | A program that offers tools (actions the AI can request), such as "look up a work order". |
| **Local MCP server** | An MCP server running on your own computer. In this lab, `local_mcp_server.py`. It is started by `main.py` and talks through **STDIO** (standard input and output). |
| **Remote MCP server** | An MCP server running on another computer, reached over the internet. In this lab, GitHub's hosted server. It is reached over **Streamable HTTP** and requires your token. |
| **Tool discovery** | The app asks each server "What tools do you offer?" and receives a list of names, descriptions, and required inputs. |
| **Tool invocation** | The app asks a server to run one tool with specific inputs, then receives the result. |
| **OpenAI Responses API** | The OpenAI service that reads your question, decides which tools to use, and writes the final answer. |

### How the Responses API uses the discovered tools

1. `main.py` converts each discovered MCP tool into a **function** description (name, description, inputs).
2. It sends your question and these function descriptions to the Responses API.
3. The model replies with **function calls** such as "run `lookup_work_order` with `WO101`".
4. `main.py` runs each call on the correct MCP server and gets the real result.
5. `main.py` sends the real results back to the model.
6. The model writes the final answer using those results. This repeats until no more tools are needed, with a safety limit.

> **Important:** the Responses API cannot start a local MCP server or log in to GitHub by itself. `main.py` does those steps and passes the real results back. That is why `main.py` is called a **bridge**.

---

## 3. Project folder structure

```
End_to_End_Operations_MCP_Assistant/
├── main.py                 # The Operations Assistant (the AI agent and MCP client)
├── local_mcp_server.py     # Our local MCP server with 2 tools (reads the data file)
├── data/
│   └── work_orders.json    # SIMULATED work order data, kept separate from the server code
├── requirements.txt        # Python packages to install
├── .env.example            # Template for your secret settings (copy it to .env)
└── README.md               # This guide
```

Your `.env` file (created in Step 9) is not part of the project folder listing above. It holds your secret keys and must never be shared.

---

## 4. Prerequisites

- Windows 10 or 11
- **Visual Studio Code** (VS Code) with the **Python** extension (optional but recommended)
- **Python 3.12** already installed. The code was tested with Python 3.10; Python 3.12 is the lab's target version and should also work. Do **not** install another Python distribution.
- An **OpenAI API key** (a billing-enabled account is needed for API use)
- A **GitHub account** (to create a read-only access token)
- An internet connection

---

## 5. Step-by-step setup in PowerShell

### Step 1: Open the project folder

Open VS Code, choose **File > Open Folder**, and select `End_to_End_Operations_MCP_Assistant`.
Then open a terminal with **Terminal > New Terminal**. It should be PowerShell.

Or, in PowerShell, go to the folder directly (edit the path to match where you saved the project):

```powershell
cd "C:\Path\To\End_to_End_Operations_MCP_Assistant"
```

### Step 2: Check your Python version

```powershell
python --version
```

You should see `Python 3.12.x` (or at least `Python 3.10`). If the command is not found, try:

```powershell
py -3.12 --version
```

If neither command works, close and reopen VS Code, then try again. If it still fails, ask your instructor. Do not install a second Python distribution just for this lab.

### Step 3: Create a virtual environment

A virtual environment keeps this project's packages separate from everything else on your computer.

```powershell
python -m venv .venv
```

### Step 4: Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

Your prompt should now start with `(.venv)`.

> If PowerShell says that scripts are disabled, run this once, answer `Y`, and then repeat Step 4:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
> ```

### Step 5: Install the packages

```powershell
python -m pip install -r requirements.txt
```

This installs the MCP SDK (pinned to version 1.30.0), the OpenAI SDK, and python-dotenv. Always install with `(.venv)` showing. A newer MCP version installed outside the project will not work with this project.

### Step 6: Check that the local MCP server file runs

This does not start a server to keep open. It only checks that the file imports correctly. The assistant starts it for you later.

```powershell
python -c "import local_mcp_server; print('Local MCP server file OK')"
```

### Step 7: Create your `.env` file from the template

```powershell
Copy-Item .env.example .env
```

Then open `.env` in VS Code (`code .env`).

### Step 8: Add your OpenAI API key

1. Go to <https://platform.openai.com/api-keys> and create a key.
2. In `.env`, replace `your_openai_api_key_here` with your key.
3. Save the file.

`OPENAI_MODEL` can stay as `gpt-4.1`. Change it only if your account uses a different model.

### Step 9: Create a GitHub access token (read-only)

**GitHub token and OpenAI key are two separate credentials.** The OpenAI key pays for the AI. The GitHub token lets this app read GitHub data.

1. Sign in to GitHub and open **Settings > Developer settings > Personal access tokens > Fine-grained tokens**.
2. Click **Generate new token**.
3. Give it a name such as `ops-lab-readonly` and choose an expiration date.
4. Under **Repository access**, choose **Public repositories** or select only the repositories you want to read.
5. Under **Permissions**, set these to **Read-only** and nothing else:
   - **Contents**: Read
   - **Issues**: Read
   - **Metadata**: Read
6. Generate the token and **copy it right away**. GitHub shows it only once.

> Never grant write permissions for this lab. The assistant is designed to read only, but the token should also be read-only as a second layer of protection.

### Step 10: Configure the GitHub remote MCP endpoint

In `.env`, make sure this line is present (it is the official GitHub remote MCP endpoint):

```
GITHUB_MCP_URL=https://api.githubcopilot.com/mcp/
```

Then paste your token:

```
GITHUB_TOKEN=github_pat_xxxxxxxxxxxxxxxxxxxx
```

Save the file. Your `.env` should now contain your real OpenAI key and your GitHub token.

> The `.env` file is local to your computer. Do not commit it to Git, email it, or paste it into chat.

---

## 6. Starting and testing the application

Make sure the virtual environment is active (you see `(.venv)`), then run:

```powershell
python main.py
```

You should see something like this:

```
============================================================
  Operations Assistant
============================================================
  Local MCP Server:        Connected
  Remote MCP Server:       Connected
  OpenAI API:              Configured (model: gpt-4.1)
  Local Tools Discovered:  2
  Remote Tools Discovered: 40 (read-only allowed: 9)
============================================================

Available tools:
  [LOCAL ] lookup_work_order - ...
  [LOCAL ] get_operations_kpis - ...
  [GITHUB] get_issue - ...
  ...

Enter your operations question (or 'exit'):
```

The GitHub numbers in this example are illustrative. They depend on the server version and your token's access.

To stop the program, type `exit` and press Enter.

---

## 6a. Testing the local server with MCP Inspector

MCP Inspector is a web tool that lets you list and run the tools of an MCP server by hand. It needs **Node.js** (LTS) installed. Check with `node --version`.

**Important:** always use the project's virtual environment (`.venv`) so the pinned `mcp` version (1.30.0) is used. Activate it first (Step 4), then run the commands below from the project folder.

### Option A: let Inspector start the server (STDIO)

```powershell
npx @modelcontextprotocol/inspector .\.venv\Scripts\python.exe local_mcp_server.py
```

The Inspector opens in your browser. Click **Connect**, then **Tools > List Tools**.

### Option B: start the server yourself (HTTP)

1. In one PowerShell window, start the server and leave this window open:

   ```powershell
   python local_mcp_server.py --transport http --port 8000
   ```

   It keeps running and waits for connections. Stop it with `Ctrl+C`.

2. In a second PowerShell window, start the Inspector:

   ```powershell
   npx @modelcontextprotocol/inspector
   ```

3. In the Inspector, set **Transport Type** to **Streamable HTTP** and **URL** to `http://127.0.0.1:8000/mcp`. Click **Connect**, then **Tools > List Tools**.

Try `lookup_work_order` with `WO101`, and `get_operations_kpis` with no input.

### Option C: test without Inspector (Python only)

If Node.js is not installed, run the automated test. It connects over both STDIO and HTTP, lists the tools, calls them and checks the results:

```powershell
python test_local_server.py
```

Each transport should print `PASS`, and the last line should be `All local server tests passed.`

> The `main.py` assistant does not use HTTP mode. It always starts the server itself over STDIO, so do not run `--transport http` while `main.py` is running.

---

## 7. Three sample queries

Type each question at the `Enter your operations question` prompt:

1. `Show the operational KPIs.`
2. `Look up work order WO101 and explain its current status.`
3. `Check work order WO103, retrieve operational KPIs, and look for relevant GitHub issues.`

> For query 3, the GitHub part works best when you name a repository the token can read, for example: `... look for relevant GitHub issues in octocat/Hello-World.` The assistant only reads repositories your token allows.

---

## 8. Understanding the execution logs

Each line starts with a time stamp. The main events are:

| Log message | Meaning |
|---|---|
| `Local MCP server connected.` | `main.py` started `local_mcp_server.py` and connected through STDIO. |
| `Remote GitHub MCP server connected.` | The app connected to GitHub with your token. |
| `Local tools discovered: 2` | The app asked the local server for its tools. |
| `Remote tools discovered: N (read-only allowed: M)` | GitHub offered N tools. Only M read-only tools are allowed. |
| `Agent received user request.` | Your question was received. |
| `Asking OpenAI Responses API (round 1)...` | The model is being asked for an answer or for tool requests. |
| `Tool invocation started: <name> [LOCAL]` or `[GITHUB]` | A tool is being called on that source. |
| `Tool invocation completed: <name> [...]` | The tool returned a result. |
| `Tool invocation failed: <name> [...]` | The tool failed. The error is sent to the model, which reports it. |
| `Final response generated.` | The final answer was written. |

**Execution summary** (printed after every answer):

- **Tools discovered:** all tools found on both servers.
- **Tools invoked:** how many tool calls the model requested.
- **Successful / failed calls:** outcomes of those calls.
- **Final answer created:** `Yes` when the model finished.

The logs never show your API key or GitHub token.

---

## 9. Troubleshooting

| Problem | What to do |
|---|---|
| `OPENAI_API_KEY is missing` | Create `.env` (Step 7) and add your key (Step 8). |
| `OpenAI rejected the API key` | Check the key for typos. Create a new key if needed. |
| `GITHUB_TOKEN is missing in .env` | Add your token (Step 10). The local tools still work. |
| `authentication failed - check GITHUB_TOKEN` | The token is wrong, expired, or lacks **Read** permissions. Create a new token (Step 9). |
| `network problem - could not reach ...` | Check your internet connection, VPN, or firewall. |
| `Local MCP server connection FAILED` | Make sure `local_mcp_server.py` is in the same folder as `main.py`, and that the virtual environment is active. |
| `ModuleNotFoundError: No module named 'mcp'` | Activate the environment (Step 4) and run Step 5 again. |
| `No module named 'mcp.server.fastmcp'` (message mentions "mcp 2.x") | A newer `mcp` package is installed. Use the project's `.venv` and run `python -m pip install -r requirements.txt` there. Do not use a global Python. |
| MCP Inspector cannot start or connect to the local server | Use the `.venv` Python path (Section 6a, Option A), or start the server with `--transport http` and connect to `http://127.0.0.1:8000/mcp` (Option B). |
| `running scripts is disabled on this system` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` (see Step 4). |
| `No work order named WO999 exists` | That ID is not in the simulated data. Try WO101 to WO105. |
| `OpenAI API error` / `429` | Your OpenAI account may have no credit or has hit a rate limit. Check your billing page. |
| `Tool invocation failed` for a GitHub tool | The token may lack permission for that repository. Check repository access and permissions. |

---

## 10. Classroom exercises

### Exercise 1: Local MCP (change the KPI numbers)

The KPIs are calculated from the work orders, so change the data:

1. Open `data/work_orders.json` in VS Code.
2. In the `WO102` entry, change `"status"` from `"Completed"` to `"Pending"`.
3. Save the file, run `python main.py`, and ask: `Show the operational KPIs.`
4. Check that completed work orders went down by one and pending work orders went up by one.

### Exercise 2: Work order lookup (add a new work order)

1. In `data/work_orders.json`, add a new entry. Put a comma after the `WO105` entry's closing `}`, then add (JSON uses `null`, not `None`):

```json
  "WO106": {
    "description": "Cooling fan inspection",
    "priority": "Low",
    "status": "Pending",
    "assigned_team": "Maintenance Team B",
    "resolution_time_hours": null
  }
```

2. Run `python main.py` and ask: `Look up work order WO106 and explain its status.`
3. Confirm the assistant returns the new work order.

### Exercise 3: Multiple MCP sources

Ask a question that needs both sources, for example:

`Check work order WO101, retrieve the latest operational KPIs, and check whether there are any relevant GitHub issues in octocat/Hello-World that could help explain the operational problem.`

Then identify:

- **Which information came from the local MCP server?** (Look for the `[LOCAL]` tool calls and the `SIMULATED` label.)
- **Which information came from the remote MCP server?** (Look for the `[GITHUB]` tool calls.)
- **Which tools were invoked?** (Look at the `Tool invocation started` log lines.)
- **How did the Responses API combine the results?** (It received every tool result and wrote one answer.)

---

## 11. Safety notes

- The GitHub remote server is used **read-only**. Only tools whose names begin with `get_`, `list_`, or `search_` are allowed, and tools with names that suggest changes (create, update, delete, merge, and similar) are blocked. The assistant also sends GitHub's `X-MCP-Readonly` header as a request for read-only mode (not yet verified against GitHub's current documentation, so the name filter above is the main safeguard). Your read-only token is a third layer of protection.
- The local dataset is **simulated training information**. It is not real operations data.
- If a source is unavailable, the assistant says so. It never replaces GitHub information with made-up data.
