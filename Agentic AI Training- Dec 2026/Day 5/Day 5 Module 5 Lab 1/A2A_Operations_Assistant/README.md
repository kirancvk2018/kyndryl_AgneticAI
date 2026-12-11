# Building a Multi-Agent Operations Assistant Using the A2A Protocol and OpenAI Responses API

A classroom lab for business and semi-technical learners. Three AI agents, each running as its
own program, find each other, pass messages and work together to answer an operations question.

> **All operational data in this project is SIMULATED training data.** It does not describe any real company.

---

## 1. Lab overview

You will run three small programs in three PowerShell windows:

| Program | What it is | Window |
|---|---|---|
| `specialist_agents.py data` | **Data Retrieval Agent** - reads the operations data | 1 |
| `specialist_agents.py analysis` | **Analysis Agent** - analyses the data with OpenAI | 2 |
| `coordinator_agent.py` | **Operations Coordinator Agent** - takes your questions and delegates | 3 |

You type a question into window 3. The Coordinator decides which specialists to involve, sends them
messages, collects their answers and writes one business-friendly reply.

## 2. Learning objectives

By the end of the lab, you will be able to:

1. Explain what Agent-to-Agent (A2A) communication is and why agents need it.
2. Explain what an Agent Card is and how it lets one agent discover another.
3. Follow a task as it is delegated from one agent to another, and read the activity log.
4. Describe the role of each of the three agents.
5. Run a multi-agent system on a Windows laptop and test it with business questions.

---

## 3. Key concepts

### What is Agent-to-Agent (A2A) communication?

An **agent** is a program that uses AI to do a job. **Agent-to-Agent communication** means one agent
sends a request to another agent and gets a reply, the way people send requests to colleagues.
Each agent runs independently, like a separate service, and they talk over the network (here, on
your own laptop at `localhost`).

### What is the A2A protocol?

The **A2A protocol** is a shared set of rules for how agents talk to each other: how they
describe themselves, how they format messages, and how they report the status of a task
(submitted, working, completed, failed). Because everyone follows the same rules, agents built by
different teams can still work together. This project uses the official **A2A Python SDK**
(`a2a-sdk`), not hand-written web requests.

### What is an Agent Card?

An **Agent Card** is a short, machine-readable "business ID card" that every A2A agent publishes
at a standard web address: `http://localhost:8001/.well-known/agent-card.json`. It states:

- the agent's **name** and **description**,
- its **skills** (what it can do),
- its **address** (where to send messages),
- which **features** it supports.

### How agent discovery works

1. The Coordinator is told the web address of each specialist (for example `http://localhost:8001`).
2. It asks each address for the Agent Card (`/.well-known/agent-card.json`).
3. It reads the name, description and skills, and prints them in the terminal:

   ```
   [DISCOVERY] Operations Data Retrieval Agent discovered.
               Description: Retrieves operational KPIs, work orders and inventory information.
   ```

4. The planner uses these skills to decide which agent to ask. Nothing about the agents' skills
   is hard-coded in the Coordinator's plan. It comes from the cards.

If an agent is not running, its card cannot be read, and the Coordinator says so clearly.

### How task delegation works

1. **Plan.** The Coordinator sends your question and the discovered skills to the OpenAI Responses API.
   The model returns a short plan, for example "data, then analysis", or "data only".
2. **Delegate.** For each step, the Coordinator sends an A2A message to the right specialist.
   Analysis messages also include the data already retrieved.
3. **Respond.** The specialist does its work and returns a task result (completed, or failed with a reason).
4. **Summarise.** The Coordinator sends all the results to the OpenAI Responses API, which writes the final answer.

---

## 4. The three agents

### 1) Operations Coordinator Agent (`coordinator_agent.py`)
- The entry point. It takes your questions in the command window.
- Discovers the specialists through their Agent Cards.
- Plans the work with the OpenAI Responses API, then delegates over A2A.
- Writes the final business answer.

### 2) Data Retrieval Agent (`specialist_agents.py data`, port 8001)
- Publishes its Agent Card: *Operations Data Retrieval Agent*.
- Reads `data/operations_data.json` and returns the **actual values** for KPIs, work orders and inventory.
- Only reads data. It cannot change it.
- Handles invalid or empty requests with a clear message.

### 3) Analysis Agent (`specialist_agents.py analysis`, port 8002)
- Publishes its Agent Card: *Operations Analysis Agent*.
- Receives the retrieved data and uses the OpenAI Responses API to find risks, critical and delayed
  work orders, KPI concerns and inventory shortages.
- Gives recommendations that name the record IDs they are based on.
- Is instructed not to invent numbers.

---

## 5. Architecture

```mermaid
flowchart TD
    U[You - question in the terminal] --> C[Operations Coordinator Agent<br/>coordinator_agent.py]
    C -- "1. Read Agent Card" --> D[Data Retrieval Agent<br/>port 8001]
    C -- "1. Read Agent Card" --> A[Analysis Agent<br/>port 8002]
    C -- "2. A2A task: get data" --> D
    D -- "reads" --> DS[(operations_data.json)]
    D -- "3. A2A result: data" --> C
    C -- "4. A2A task: analyse data" --> A
    A -- "5. A2A result: analysis" --> C
    C -- "Responses API: plan and final answer" --> O[(OpenAI)]
    A -- "Responses API: analysis" --> O
    C --> F[Final business answer]
```

---

## 6. Project structure

```
A2A_Operations_Assistant/
│
├── coordinator_agent.py     Coordinator: discovery, planning, delegation, final answer, CLI
├── specialist_agents.py     Data Retrieval Agent + Analysis Agent (A2A servers and Agent Cards)
├── requirements.txt         Python packages to install
├── .env.example             Template for your settings (copy it to .env)
├── README.md                This guide
└── data/
    └── operations_data.json SIMULATED KPIs, work orders and inventory
```

---

## 7. Requirements

- Windows 10 or 11
- **Python 3.12** (the lab is written for 3.12)
- An **OpenAI API key** with access to the Responses API
- Internet access (for OpenAI calls)

Check your Python version in PowerShell:

```powershell
py -3.12 --version
```

If that says "not found", install Python 3.12 from https://www.python.org/downloads/ and tick
**"Add python.exe to PATH"** during setup. Then open a new PowerShell window.

---

## 8. Installation

Open PowerShell and go to the project folder (change the path to match where you saved it):

```powershell
cd "C:\Path\To\A2A_Operations_Assistant"
```

Create a virtual environment (a private space for this project's packages):

```powershell
py -3.12 -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks the activation script with a message about execution policy, run this once and try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Install the required packages:

```powershell
python -m pip install -r requirements.txt
```

---

## 9. OpenAI API key configuration

1. Copy the template to a file called `.env`:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Open `.env` in Notepad:

   ```powershell
   notepad .env
   ```

3. Replace `your_openai_api_key_here` with your real key. Keep the file in the project folder.

   ```
   OPENAI_API_KEY=sk-...your key...
   OPENAI_MODEL=gpt-4.1-mini
   DATA_AGENT_URL=http://localhost:8001
   ANALYSIS_AGENT_URL=http://localhost:8002
   ```

Notes:
- Never share your `.env` file or paste your key into a document or chat.
- `OPENAI_MODEL` controls which model all agents use. You can change it without touching the code.
- The Data Retrieval Agent does not need the key. The Analysis Agent and the Coordinator do.

---

## 10. How to start the specialist agents

**The specialist agents must be started before the Coordinator.** The Coordinator reads their
Agent Cards when it starts, so if they are not running, it cannot find them.

Use **three separate PowerShell windows**. In each one, go to the project folder and activate the environment:

```powershell
cd "C:\Path\To\A2A_Operations_Assistant"
.\.venv\Scripts\Activate.ps1
```

**Window 1 - Data Retrieval Agent:**

```powershell
python specialist_agents.py data
```

**Window 2 - Analysis Agent:**

```powershell
python specialist_agents.py analysis
```

Each window should show lines such as:

```
Starting 'Operations Data Retrieval Agent' at http://localhost:8001
Agent Card: http://localhost:8001/.well-known/agent-card.json
Keep this window open. Press Ctrl+C to stop.
```

Leave these windows open during the whole lab.

---

## 11. How to run the Coordinator

**Window 3 - Coordinator (command-line assistant):**

```powershell
cd "C:\Path\To\A2A_Operations_Assistant"
.\.venv\Scripts\Activate.ps1
python coordinator_agent.py
```

The Coordinator first discovers the two specialists, then waits for your question:

```
[DISCOVERY] Operations Data Retrieval Agent discovered.
            Description: Retrieves operational KPIs, work orders and inventory information.
[DISCOVERY] Operations Analysis Agent discovered.
            Description: Analyzes operational information and produces actionable recommendations.

Your question>
```

Type a question and press Enter. Type `exit` to stop.

---

## 12. How the agents communicate

For a question such as *"Analyze the current operational situation and recommend priority actions."*,
the log shows the steps. Each line comes from the program that actually did the work:

| Log line | Printed by | Meaning |
|---|---|---|
| `[COORDINATOR] User request received.` | Coordinator | Your question arrived |
| `[COORDINATOR] Plan chosen: data -> analysis` | Coordinator | The model chose the agents and their order |
| `[A2A REQUEST] Delegating operational data retrieval.` | Coordinator | Task sent to the Data agent |
| `[DATA AGENT] Task received: ...` | Data agent window | The Data agent got the task |
| `[DATA AGENT] Retrieving operational information.` | Data agent window | It is reading the dataset |
| `[A2A RESPONSE] Operational data received (status TASK_STATE_COMPLETED).` | Coordinator | Data reply arrived with status "completed" |
| `[A2A REQUEST] Delegating operational analysis.` | Coordinator | Task sent to the Analysis agent |
| `[ANALYSIS AGENT] Analyzing operational information.` | Analysis agent window | It is calling OpenAI |
| `[A2A RESPONSE] Analysis received (status TASK_STATE_COMPLETED).` | Coordinator | Analysis reply arrived |
| `[COORDINATOR] Generating final business response.` | Coordinator | Writing the final answer |
| `[COMPLETED] Multi-agent workflow completed.` | Coordinator | Done |

Each A2A message has a **status**. If an agent fails, the status is `TASK_STATE_FAILED` and the
Coordinator reports the reason. It does not invent an answer.

---

## 13. Classroom demonstration scenarios

Type these into the Coordinator, one at a time.

| # | Question | What to observe |
|---|---|---|
| 1 | `Show me the current operational KPIs.` | Plan is *data* only. No analysis step. |
| 2 | `Identify critical and delayed work orders.` | Data agent returns work orders. The answer should flag WO1004 (Critical, Delayed). |
| 3 | `Identify inventory shortages and recommend replenishment priorities.` | Data agent returns inventory. The answer should flag INV001 (8 of 10) and INV003 (4 of 8). |
| 4 | `Analyze the current operational situation and recommend priority actions.` | Both agents are used. The answer combines KPIs, work orders and inventory. |
| 5 | `Prepare a management summary of operational risks and corrective actions.` | Three-way collaboration. The answer is written for managers. |

The planner may pick slightly different steps for the same question. That is expected, and the
log shows what was chosen.

---

## 14. Expected outputs

The dataset gives these facts, which the agents should quote correctly:

- 150 work orders in total: 110 completed, 25 pending, 15 delayed.
- SLA compliance 92.5%, average resolution time 18.5 hours, availability 98.7%.
- WO1004 "Application patching" is **Delayed** and **Critical**.
- Inventory below minimum: **INV001** Network routers (8 vs 10) and **INV003** Server memory modules (4 vs 8).

The wording of the final answer varies from run to run, because the model writes it. The numbers and
record IDs should match the dataset. If a number in the answer is not in `data/operations_data.json`,
treat it as an error and ask the instructor.

---

## 15. Troubleshooting

| Problem | What to do |
|---|---|
| `OPENAI_API_KEY is missing` | Create `.env` from `.env.example` and paste your real key. Restart the window. |
| `Cannot run scripts` / activation blocked | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again. |
| `Could not get the Agent Card ... Either it is not running` | Start the specialist agents first (section 10). Check their windows show no errors. |
| `[ERROR] ... is not reachable` during a question | The specialist window was closed or crashed. Restart it, then restart the Coordinator. |
| `Port 8001 is already in use` or similar | Another copy of an agent is still running. Close its window or press Ctrl+C there. |
| `Dataset not found` or `not valid JSON` | Check that `data\operations_data.json` exists and was not edited into invalid JSON. |
| `Analysis failed: Error code: 401` | Your OpenAI key is wrong or inactive. Check it in `.env`. |
| `Analysis failed: Error code: 404` or model error | Check `OPENAI_MODEL` in `.env` (default `gpt-4.1-mini`) and that your account can use it. |
| `ModuleNotFoundError` | Activate `.venv` (section 8), then run `python -m pip install -r requirements.txt`. |
| `python` opens the Microsoft Store | Use `py -3.12` to create the environment, and `python` only after activating `.venv`. |
| Answer says data is missing | Make the question more specific, for example "Show the work orders", then retry. |

---

## 16. Simulated dataset

`data/operations_data.json` contains invented values for training only. It has three parts:

- `kpis` - totals and performance measures for all 150 work orders.
- `work_orders` - five sample work orders with status, priority and team.
- `inventory` - five items with available and minimum required quantities.

To test how agents react to different data, edit the file and restart the Data Retrieval Agent window.
Keep the JSON valid, and keep the numbers consistent: completed + pending + delayed = 150 in the KPIs.
