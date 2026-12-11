# User Guide

**Multi-Agent Operations Assistant (A2A Protocol and OpenAI Responses API)**

> Written for: trainers and learners who will run this lab on a Windows laptop. No programming experience is needed.

> **Note:** All operational data in this project is SIMULATED training data.

---

## 1. What this project does

The project runs three small programs. Each one runs in its own PowerShell window:

- **Data Retrieval Agent:** reads the operations data (KPIs, work orders, inventory).
- **Analysis Agent:** analyses that data and recommends actions, using OpenAI.
- **Operations Coordinator:** the program you type questions into. It asks the other two agents for help and writes the final answer.

## 2. Before you start

Check that you have the following:

- A Windows 10 or Windows 11 laptop.
- Python 3.12 installed. Check it with the command in Step 1 below.
- An OpenAI API key, and internet access.
- The project folder, named `A2A_Operations_Assistant`.

> **Note:** If Python 3.12 is not installed, download it from https://www.python.org/downloads/. During setup, tick **"Add python.exe to PATH"**.

## 3. Step-by-step procedure

### Step 1: Check your Python version

Open PowerShell (click Start, type `PowerShell`, press Enter). Type this and press Enter:

```powershell
py -3.12 --version
```

You should see a line such as `Python 3.12.x`. If you see an error, install Python 3.12 first.

### Step 2: Go to the project folder

Replace the path with the location where you saved the project:

```powershell
cd "C:\Path\To\A2A_Operations_Assistant"
```

### Step 3: Create a virtual environment

A virtual environment is a private space for this project's packages. Create it once:

```powershell
py -3.12 -m venv .venv
```

A new folder named `.venv` appears in the project folder. Do not delete it.

### Step 4: Activate the virtual environment

Type this and press Enter:

```powershell
.\.venv\Scripts\Activate.ps1
```

The text at the start of the line changes to `(.venv)`. You must do this in every new PowerShell window you open for this project.

If PowerShell shows an error about scripts being disabled, type this once and try Step 4 again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### Step 5: Install the required packages

With `(.venv)` showing, type:

```powershell
python -m pip install -r requirements.txt
```

Wait until the installation finishes. This can take a few minutes. You may see notice messages about pip; they can be ignored.

### Step 6: Add your OpenAI API key

Create your settings file by copying the template:

```powershell
Copy-Item .env.example .env
```

Open the new `.env` file in Notepad:

```powershell
notepad .env
```

Replace the text `your_openai_api_key_here` with your own OpenAI API key. The file should look like this:

```
OPENAI_API_KEY=your-own-key-goes-here
OPENAI_MODEL=gpt-4.1-mini
DATA_AGENT_URL=http://localhost:8001
ANALYSIS_AGENT_URL=http://localhost:8002
```

Save the file and close Notepad.

> **Note:** Keep your API key private. Do not email it, post it, or copy it into a shared document. The Data Retrieval Agent does not need the key, but the Analysis Agent and the Coordinator do.

### Step 7: Start the Data Retrieval Agent (Window 1)

Open a new PowerShell window. Repeat Step 2 (go to the project folder) and Step 4 (activate the environment). Then type:

```powershell
python specialist_agents.py data
```

Wait until you see:

```
Starting 'Operations Data Retrieval Agent' at http://localhost:8001
```

Leave this window open.

### Step 8: Start the Analysis Agent (Window 2)

Open a second new PowerShell window. Repeat Step 2 and Step 4. Then type:

```powershell
python specialist_agents.py analysis
```

Wait until you see:

```
Starting 'Operations Analysis Agent' at http://localhost:8002
```

Leave this window open.

> **Note:** Start Windows 1 and 2 before Window 3. The Coordinator reads the agents' cards when it starts, so the agents must already be running.

### Step 9: Start the Operations Coordinator (Window 3)

Open a third new PowerShell window. Repeat Step 2 and Step 4. Then type:

```powershell
python coordinator_agent.py
```

You should see the two agents listed as discovered:

```
[DISCOVERY] Operations Data Retrieval Agent discovered.
[DISCOVERY] Operations Analysis Agent discovered.
```

Then the prompt `Your question>` appears. The Coordinator is ready.

### Step 10: Ask questions

Type a question at the `Your question>` prompt and press Enter. Wait for the final answer. You can ask as many questions as you like in one session. Try these five questions from the classroom scenarios:

| # | Question to type | What to look for |
|---|---|---|
| 1 | Show me the current operational KPIs. | KPI figures only. Total work orders: 150. |
| 2 | Identify critical and delayed work orders. | Work order WO1004 is flagged (Critical and Delayed). |
| 3 | Identify inventory shortages and recommend replenishment priorities. | Network routers (8 of 10) and Server memory modules (4 of 8). |
| 4 | Analyze the current operational situation and recommend priority actions. | A combined answer from both agents with priority actions. |
| 5 | Prepare a management summary of operational risks and corrective actions. | A short summary written for managers. |

The status lines in the Coordinator window show the work being passed between agents, for example:

```
[A2A REQUEST] Delegating operational analysis.
[A2A RESPONSE] Analysis received (status TASK_STATE_COMPLETED).
```

The Data and Analysis windows also show their own activity lines. Wording of the final answer can vary from run to run, but the numbers should match the dataset.

### Step 11: Stop the project

- In Window 3, type `exit` and press Enter.
- In Windows 1 and 2, press `Ctrl+C` to stop each agent.
- Close the PowerShell windows when you are finished.

## 4. Troubleshooting

| Message or problem | What to do |
|---|---|
| `OPENAI_API_KEY is missing` | Check that the `.env` file exists in the project folder and that your key is pasted in it (Step 6). Start again from Window 3. |
| Scripts are disabled / cannot run `Activate.ps1` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate again (Step 4). |
| `ModuleNotFoundError` | The environment is not active. Activate it (Step 4), then run Step 5 again. |
| `Could not get the Agent Card ... Either it is not running` | Start Windows 1 and 2 first (Steps 7 and 8). Then start the Coordinator again. |
| `[ERROR] ... is not reachable` | An agent window was closed or stopped. Restart that agent, then restart the Coordinator. |
| Port 8001 or 8002 already in use | Another agent is still running. Press `Ctrl+C` in its window, or close that window. |
| `Analysis failed: Error code: 401` | The OpenAI key is wrong or no longer active. Correct it in `.env` and restart Windows 2 and 3. |
| The `python` command opens the Microsoft Store | Use `py -3.12` for Steps 3 and 5. Use `python` only after the environment is active. |
| The answer says data is missing | Ask a more specific question, for example "Show the work orders", and try again. |
| I can only help with operations questions | The question was not about operations. Ask about KPIs, work orders, inventory or actions. |

## 5. Quick reference

Every time you start the project again, do this:

- **Window 1:** go to the folder, activate, run: `python specialist_agents.py data`
- **Window 2:** go to the folder, activate, run: `python specialist_agents.py analysis`
- **Window 3:** go to the folder, activate, run: `python coordinator_agent.py`

Steps 3, 5 and 6 are needed only the first time, or when the key or packages change.
