# Multi-Agent Operations Management Assistant

**Lab:** Building a Multi-Agent System for Operations Management Using LangGraph Sequential Workflows and the OpenAI Responses API

> All data in this lab is **simulated training data**. It is fictional and does not describe any real organization.

## 1. Lab overview

This lab builds a small assistant for an IT Operations team. A manager asks a question such as *"Analyze the current operational performance."* Four AI agents then work one after another:

1. **Data Retrieval Agent** finds the relevant work orders and KPIs.
2. **Operations Analysis Agent** identifies issues, delays and SLA concerns.
3. **Recommendation Agent** proposes prioritized corrective actions.
4. **Summary Agent** writes a short report for a business manager.

Everything is in one Jupyter Notebook, so you can run it one cell at a time.

## 2. Learning objectives

- Explain what a multi-agent system is.
- Explain what sequential orchestration is.
- Describe the role of each of the four agents.
- Build a shared state that carries information between agents.
- Connect agents into a workflow with LangGraph `StateGraph`.
- Call the OpenAI Responses API from each agent.
- Read agent execution logs to follow the workflow.

## 3. What is a multi-agent system?

A multi-agent system splits one large task into smaller jobs. Each **agent** is a small program with one clear responsibility. Here, every agent uses an AI model to do its job. Like a team of specialists, the agents combine their work into one result.

## 4. What is sequential orchestration?

**Orchestration** is the way the agents are coordinated. In **sequential** orchestration they run in a fixed order:

```
START -> Data Retrieval -> Operations Analysis -> Recommendation -> Summary -> END
```

Each agent receives the previous agent's output, adds its own work, and passes the result on, like an assembly line.

## 5. Role of LangGraph

[LangGraph](https://langchain-ai.github.io/langgraph/) is a Python library for building workflows as graphs.
- **State** is a shared record that all agents can read and update.
- **Nodes** are the agent functions.
- **Edges** define the order in which the nodes run.
- `StateGraph` is the builder. `compile()` turns it into an app you can run.

This lab uses only straight-line (sequential) edges.

## 6. Role of the OpenAI Responses API

Each agent sends its instructions and input to the [OpenAI Responses API](https://platform.openai.com/docs/api-reference/responses) using the official `openai` Python package. The notebook uses one helper function, `call_responses_api`, for all four agents. The model is set in `.env`, and all agents use the same model.

## 7. The four agents

| Agent | Input | Output |
|---|---|---|
| Data Retrieval Agent | User query and `operations_data.json` | `retrieved_data` (selected records, KPIs, short summary) |
| Operations Analysis Agent | `retrieved_data` | `operational_analysis` (issues, delays, SLA, bottlenecks) |
| Recommendation Agent | `operational_analysis` | `recommendations` (priority actions, follow-up, benefit) |
| Summary Agent | Everything above | `final_summary` (executive report) |

## 8. Project structure

```
Sequential_Multi_Agent_Operations/
│
├── Sequential_Multi_Agent_Operations.ipynb   # All code and explanations
├── requirements.txt                          # Pinned Python packages
├── .env.example                              # Template for your API key settings
├── README.md                                 # This file
└── data/
    └── operations_data.json                  # Simulated operations dataset
```

## 9. Python requirements

- **Python 3.12** (the lab is written and pinned for 3.12).
- Windows PowerShell, VS Code or JupyterLab.
- An OpenAI API key with access to the Responses API.

## 10. Dependency installation (Windows PowerShell)

Open PowerShell in the project folder and run:

```powershell
# Check that Python 3.12 is available
py -3.12 --version

# Create a virtual environment named .venv
py -3.12 -m venv .venv

# Allow the activation script to run in this PowerShell window only
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# Activate the virtual environment
.\.venv\Scripts\Activate.ps1

# Install the required packages
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 11. OpenAI API key configuration

1. Copy `.env.example` and rename the copy to `.env`:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Open `.env` in a text editor and replace the placeholder:

   ```
   OPENAI_API_KEY=sk-your-real-key
   OPENAI_MODEL=gpt-4.1-mini
   ```

3. Save the file. **Never commit `.env` or share your key.** The notebook reads the key from this file and never stores it in the code.

If the key is missing, the Environment Setup cell stops and shows a clear message.

## 12. Open the notebook

**VS Code**
1. Open the `Sequential_Multi_Agent_Operations` folder (*File > Open Folder*).
2. Open `Sequential_Multi_Agent_Operations.ipynb`.
3. Click *Select Kernel*, choose the Python 3.12 interpreter from `.venv`.

**JupyterLab**
```powershell
python -m jupyter lab
```
Open the notebook in the browser window, then choose the `.venv` kernel.

## 13. How to run the cells

- Run cells from top to bottom with **Shift + Enter**.
- Sections 2 to 4 set up the environment, data and state.
- Sections 5 to 8 test each agent on its own.
- Section 10 is the main run. Change `user_query` and rerun the cell to try other questions.
- If you change the code, rerun the cells above it so the functions are updated.

## 14. Classroom demonstration scenarios

| Scenario | User query | What to expect |
|---|---|---|
| 1 | `Analyze the current operational performance.` | All four agents run and produce a business summary. |
| 2 | `Identify critical and delayed work orders and recommend corrective actions.` | The agents focus on WO1004 (Delayed, Critical) and other open high-priority orders. |
| 3 | `Evaluate our SLA performance and suggest improvements.` | The workflow uses the KPI data (SLA 92.5%, average resolution 18.5 hours) and suggests improvements. |
| 4 | `Prepare an executive summary of the operational situation.` | A short, management-ready report. |

## 15. Expected outputs

Because the agents call a live language model, the wording changes slightly from run to run. The structure stays the same:

- **Section 3:** a table of 5 work orders and a table of 6 KPIs.
- **Section 9:** a line confirming the graph compiled, with the execution order.
- **Section 10:** four labelled output blocks (retrieval, analysis, recommendations, summary).
- **Section 11:** four numbered log entries, each with input, output and start and end times.

The figures should match the dataset: 150 total work orders, 110 completed, 25 pending, 15 delayed, 92.5% SLA compliance, and 18.5 hours average resolution time.

## 16. Common errors and troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `OPENAI_API_KEY is missing` | `.env` not created or key not pasted | Follow section 11, then rerun the setup cell. |
| `ModuleNotFoundError: No module named 'langgraph'` (or another package) | Packages installed in another Python, or the venv is not active | Activate `.venv` and run `python -m pip install -r requirements.txt`. |
| `FileNotFoundError: data\operations_data.json` | Notebook opened from the wrong folder | Open the `Sequential_Multi_Agent_Operations` folder itself in VS Code or start JupyterLab from it. |
| `AuthenticationError` / 401 | Key is wrong, revoked or has extra spaces | Create a new key on the OpenAI platform and paste it again. |
| `NotFoundError` for the model | Your account does not have access to the model in `OPENAI_MODEL` | Set `OPENAI_MODEL=gpt-4.1-mini` or another model you can access. |
| `RateLimitError` / 429 | Too many requests or no credit | Wait a minute, or check billing on your OpenAI account. |
| Kernel uses the wrong Python | Notebook kernel is not the `.venv` | Select the `.venv` kernel in VS Code or JupyterLab. |
| Changes to a function have no effect | Cell with the function was not rerun | Rerun the cell, then the cells that use it. |
| `python` is not recognized | Python not installed or not on PATH | Use `py -3.12` instead, or reinstall Python 3.12 with *Add to PATH*. |
| PowerShell says scripts are disabled | Execution policy blocks `Activate.ps1` | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that window. |
