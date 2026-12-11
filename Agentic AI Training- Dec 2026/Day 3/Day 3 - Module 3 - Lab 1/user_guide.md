# User Guide

**Operations Management Agent (MCP Lab)**
How to run this project step by step on Windows.

---

## 1. What This Project Does

This project is a simple AI assistant for operations KPIs. You ask a question in plain English, such as "How many work orders are delayed?" The assistant gets the answer by calling a small custom tool (the MCP server) and then explains the result.

> **Note:** All numbers come from a simulated training dataset (`data/operations_data.json`). They are not real company data.

---

## 2. What You Need

- A Windows 10 or Windows 11 computer.
- Python 3.10 or later. Check with: `python --version`
- An internet connection.
- Your own OpenAI API key. Create one at https://platform.openai.com/api-keys
- Optional, only for MCP Inspector (Section 9): Node.js LTS from https://nodejs.org

---

## 3. Step 1: Open PowerShell in the Project Folder

1. Open the `Custom_MCP_Operations_Agent` folder in File Explorer.
2. Click the address bar, type `powershell`, and press Enter. A PowerShell window opens in that folder.

Alternatively, type the command below (change the path to where your folder is):

```powershell
cd "C:\path\to\Custom_MCP_Operations_Agent"
```

---

## 4. Step 2: Create and Activate a Virtual Environment

A virtual environment keeps this project's packages separate from the rest of your computer. Run these two commands:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

When it works, the start of the PowerShell line shows `(.venv)`.

If PowerShell says that scripts are disabled, run this once, then repeat the activate command:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

---

## 5. Step 3: Install the Required Packages

With `(.venv)` showing, run:

```powershell
python -m pip install -r requirements.txt
```

This installs the MCP SDK, the OpenAI SDK and python-dotenv. Wait until it finishes without errors. This step only needs to be done once.

---

## 6. Step 4: Add Your OpenAI API Key

1. Copy the template file to a new file named `.env`:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Open `.env` in Notepad:

   ```powershell
   notepad .env
   ```

3. Replace the placeholder with your own key, so the file looks like this:

   ```
   OPENAI_API_KEY=sk-your-own-key-here
   OPENAI_MODEL=gpt-4.1-mini
   ```

4. Save the file and close Notepad.

> **Important:** Put your key only in `.env`. Do not put it in `.env.example` or in any Python file, and do not share your `.env` file. If you share the project folder, delete `.env` first.

---

## 7. Step 5: Start the Agent

With `(.venv)` showing, run:

```powershell
python agent_client.py
```

You should see:

- `Starting and connecting to the MCP server (STDIO)...`
- `Discovered MCP tools:` followed by `get_operations_kpis` and a short description.
- `Ask me about operations KPIs. Type 'exit' to quit.`

The agent starts the MCP server (`mcp_server.py`) for you. You do not need to run the server yourself.

---

## 8. Step 6: Ask Questions

At the `You:` prompt, type a question and press Enter. Try these in order, in the same run:

| # | Type this question | Expected answer (from the dataset) |
|---|---|---|
| 1 | Show me the current operational KPIs. | All six KPIs are listed. |
| 2 | How many work orders are delayed? | 15 |
| 3 | What is our SLA compliance percentage? | 92.5% |
| 4 | Summarize the overall operational performance. | A short business summary |
| 5 | Compare completed and pending work orders. | 110 completed vs 25 pending |
| 6 | And what share of the total is completed? | About 73.3% (110 of 150) |

Question 6 uses the earlier conversation, so ask it in the same run as the others. Wording of the answers will vary each time, but the numbers should match the table.

To stop, type:

```
exit
```

Each new run of `python agent_client.py` starts a fresh conversation.

---

## 9. Optional: Test the Server with MCP Inspector

MCP Inspector is a web page that lets you test the tool without the AI model. It needs Node.js. Install Node.js LTS from https://nodejs.org, then open a new PowerShell window in the project folder and run:

```powershell
npx @modelcontextprotocol/inspector python mcp_server.py
```

1. Your browser opens the Inspector (usually http://localhost:6274). If it does not, open the link shown in PowerShell.
2. Make sure Transport Type is STDIO and then click Connect.
3. Open the Tools tab, click List Tools, then click `get_operations_kpis`.
4. Click Run Tool and read the KPI result.
5. Press Ctrl+C in PowerShell to stop the Inspector.

---

## 10. Troubleshooting

| Problem | What to do |
|---|---|
| `ERROR: OPENAI_API_KEY is missing` | Check that the file is named `.env` (not `.env.txt`) and is in the project folder. Check that your key replaced the placeholder. |
| `'python' is not recognized` | Reinstall Python from python.org and tick "Add python.exe to PATH". Or use `py` instead of `python`. |
| `ModuleNotFoundError` | Activate the environment (Step 2) and run the install command again (Step 3). |
| `Activate.ps1 cannot be loaded` | Run the `Set-ExecutionPolicy` command in Step 2, then activate again. |
| `Could not connect to the MCP server` | Check that `mcp_server.py` is in the same folder as `agent_client.py`. |
| `AuthenticationError` or `401` | Your key is wrong or expired. Create a new key and update `.env`. |
| `RateLimitError`, `429` or `insufficient_quota` | Your OpenAI account has no credit or has hit a limit. Check billing at platform.openai.com. |
| `npx` is not recognized | Install Node.js LTS and open a new PowerShell window. |
| Agent answers without using the tool | Ask more clearly, for example: "Use the KPI tool to tell me the delayed work orders." |

---

## Quick Reference

| Task | Command |
|---|---|
| Create environment | `python -m venv .venv` |
| Activate environment | `.\.venv\Scripts\Activate.ps1` |
| Install packages | `python -m pip install -r requirements.txt` |
| Start the agent | `python agent_client.py` |
| Leave the agent | `exit` |
| Start MCP Inspector | `npx @modelcontextprotocol/inspector python mcp_server.py` |
| Leave the environment | `deactivate` |
