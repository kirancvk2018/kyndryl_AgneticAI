# Multi-Agent Operations Management Lab

**Building a Multi-Agent System for Operations Management Using LangGraph Concurrent Workflows and the OpenAI Responses API**

> All data in this lab is **simulated training data**. It is fictional and was created only for classroom use.

---

## 1. Lab overview

You will build an **Operations Management Assistant** for a fictional IT operations team. Four specialist agents analyze different areas at the same time:

1. **Operations Metrics Agent**: overall performance (SLA, resolution time, availability).
2. **Work Order Agent**: risky, delayed, and high-priority work orders.
3. **Inventory Agent**: stock shortages and replenishment priorities.
4. **Insights Agent**: connections, bottlenecks and business risks across the whole dataset.

Their outputs are then combined by a fifth agent, the **Operations Aggregation Agent**, into one management report.

Everything lives in one notebook: `Concurrent_Multi_Agent_Operations.ipynb`.

## 2. Learning objectives

By the end of the lab, you will be able to:

- Explain what a multi-agent system is and why it is useful.
- Explain concurrent execution and how it differs from a sequential workflow.
- Describe the role of LangGraph (graph, nodes, edges, shared state).
- Describe the role of the OpenAI Responses API.
- Read an execution log and prove which agents ran in parallel.
- Explain why the aggregation agent must wait for all four branches.

## 3. What is concurrent multi-agent execution?

A **multi-agent system** divides one large job among several specialized agents. Each agent has:

- one clear role,
- its own instructions,
- its own part of the data.

**Concurrent execution** means that several agents are working at the same time. While one agent waits for the OpenAI service to reply, the others keep going.

## 4. Sequential vs. concurrent workflow

| | Sequential | Concurrent (this lab) |
|---|---|---|
| Order | One agent after another | Four agents start together |
| Total waiting time (roughly) | Sum of all four agent times | Slowest agent time, plus the aggregation |
| Best for | Steps that depend on earlier results | Independent analyses |

```
Sequential:  Metrics --> Work Orders --> Inventory --> Insights --> Aggregation

Concurrent:              +--> Metrics ------+
                         +--> Work Orders --+
            START -------+--> Inventory ----+--> Aggregation --> END
                         +--> Insights -----+
```

## 5. Role of LangGraph

[LangGraph](https://langchain-ai.github.io/langgraph/) is a Python library for building workflows as graphs:

- **State**: a shared set of fields that every agent can read and write.
- **Nodes**: the agents (Python functions).
- **Edges**: the arrows that say which node runs next.
- **Parallel branches**: several edges leaving `START` start several nodes in the same step.
- **Waiting edge**: an edge that lists several sources makes the next node wait until all of them finish.

This lab uses `StateGraph`, so each agent writes to its own state key, and the shared `agent_logs` list uses a rule that **adds** new entries instead of replacing them.

## 6. Role of the OpenAI Responses API

Every agent calls the **OpenAI Responses API** (`client.responses.create`) through one shared helper function. The helper sends:

- `instructions`: the agent's role and rules,
- `input`: the user request plus the business data.

It returns the model's text. The Chat Completions API is not used in this lab.

## 7. The four agents and the aggregation agent

| Agent | Reads | Writes to state key |
|---|---|---|
| Operations Metrics Agent | Operational KPIs | `operations_metrics_result` |
| Work Order Agent | Work order records | `work_order_result` |
| Inventory Agent | Inventory records | `inventory_result` |
| Insights Agent | The complete dataset (independently) | `insights_result` |
| Operations Aggregation Agent | The four results above | `final_report` |

The aggregation agent produces a report with seven sections:

1. Executive Summary
2. Operational Performance
3. Critical Work Order Findings
4. Inventory Risks
5. Cross-Functional Insights
6. Priority Recommendations
7. Suggested Next Actions

## 8. Project structure

```
Concurrent_Multi_Agent_Operations/
│
├── Concurrent_Multi_Agent_Operations.ipynb   <- the complete lab
├── requirements.txt                           <- Python packages
├── .env.example                               <- template for your API key settings
├── README.md                                  <- this file
└── data/
    └── operations_data.json                   <- simulated operations dataset
```

## 9. Python requirements

- **Python 3.12** (the lab was designed for 3.12).
- An **OpenAI API key** with access to the Responses API.
- Internet access.

Packages (pinned in `requirements.txt`):

| Package | Version | Purpose |
|---|---|---|
| openai | 3.63.0 | OpenAI SDK (Responses API) |
| langgraph | 1.2.25 | Concurrent graph orchestration |
| python-dotenv | 1.2.4 | Loads the `.env` file |
| pandas | 2.3.3 | Displays tables |
| ipykernel | 7.3.0 | Lets Jupyter run Python code |

## 10. Installing dependencies (Windows PowerShell)

Open PowerShell and go to the project folder:

```powershell
cd "C:\path\to\Concurrent_Multi_Agent_Operations"
```

Create and activate a virtual environment that uses Python 3.12:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks the activation script, run this once and then try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Install the packages:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 11. OpenAI API key configuration

1. Copy the template file (PowerShell):

   ```powershell
   Copy-Item .env.example .env
   ```

2. Open `.env` in a text editor and replace the placeholder with your real key:

   ```
   OPENAI_API_KEY=sk-your-real-key
   OPENAI_MODEL=gpt-4.1-mini
   ```

3. Save the file.

**Important:**
- Never share your `.env` file or paste your key into the notebook or into a shared document.
- `OPENAI_MODEL` controls the model used by all five agents. You can change it, for example to another model your account supports.
- If the key is missing, the notebook prints a clear error in Section 2 and does not start the workflow.

## 12. Opening the notebook

### Option A: VS Code
1. Run `code .` in the project folder (or open the folder in VS Code).
2. Open `Concurrent_Multi_Agent_Operations.ipynb`.
3. At the top right, click **Select Kernel** and choose the Python environment in `.venv`.

### Option B: JupyterLab
```powershell
python -m jupyter lab
```
In the browser window, open `Concurrent_Multi_Agent_Operations.ipynb` and choose the Python 3.12 kernel from the `.venv` folder.

## 13. Running the notebook

1. Run the cells in order from top to bottom (**Shift + Enter** runs one cell and moves to the next).
2. Stop at Section 2 and check that it shows `OpenAI client is ready.`.
3. In Section 12, the workflow runs once for the selected scenario.
4. In Section 13, read the execution log and check the three checks.
5. To try another question, change `selected_scenario` or `custom_query` in Section 12, then run Sections 12 and 13 again.

## 14. Classroom demonstration scenarios

| # | Query | What to observe |
|---|---|---|
| 1 | "Analyze the current overall operational situation." | All four agents run and their findings are combined. |
| 2 | "Identify work order risks and inventory shortages." | Work Order and Inventory analyses are highlighted in the report. |
| 3 | "Evaluate operational performance and identify potential business risks." | All four run concurrently; the report focuses on risk. |
| 4 | "Prepare an executive operations report with recommended actions." | The report is written in executive style with recommendations. |

Learners can edit the query and run the graph again.

## 15. Expected outputs

- **Section 2:** `OpenAI client is ready.` and the configured model name.
- **Section 3:** three tables with the simulated metrics, work orders and inventory.
- **Section 11:** `Graph compiled successfully.` and a Mermaid graph description.
- **Section 12:** `START` lines for the four analysis agents appear together, then their `COMPLETED` lines, then the aggregation agent's `START` and `COMPLETED`. Four agent result sections and one final report are displayed.
- **Section 13:** the readable log and three checks, each printing `True` (or `None` for missing outputs and failed agents).

The exact wording of the model's answers will differ between runs. The order of the log lines can also change slightly between runs, because the four analysis agents run at the same time. The log always shows the real order. The aggregation agent always starts after all four analysis agents have finished.

## 16. Error handling

The notebook handles these cases:

| Problem | What you will see |
|---|---|
| Missing or placeholder API key | A clear error message in Section 2. The workflow does not start. |
| Missing dataset file | `FileNotFoundError` explaining where the file should be. |
| Invalid JSON in the dataset | `ValueError` naming the file. |
| OpenAI API error (for example, invalid key or rate limit) | The affected agent is marked `FAILED`, and its result text starts with `[INCOMPLETE]`. |
| One agent fails | The other agents still finish. The failure is shown in the log and in the "Failed agents" line. |
| Missing agent output | The aggregation agent reports the missing outputs and does not invent them. |
| Aggregation failure | The final report says `[INCOMPLETE]` and explains why. |

A failed agent is never silently replaced with invented content. Its section is clearly marked as incomplete.

## 17. Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `ModuleNotFoundError: No module named 'langgraph'` | The notebook is using the wrong kernel. Select the `.venv` kernel, or run `python -m pip install -r requirements.txt` again. |
| `OPENAI_API_KEY is missing` | Check that `.env` (not `.env.example`) exists in the same folder as the notebook and contains your key. Restart the kernel after editing `.env`. |
| `AuthenticationError` or `401` | The key is wrong or has been revoked. Create a new key in your OpenAI account. |
| `NotFoundError` mentioning the model | The model in `OPENAI_MODEL` is not available to your account. Use `gpt-4.1-mini` or another model you can access. |
| `RateLimitError` or `429` | Too many requests in a short time. Wait a minute and run the workflow again. |
| `FileNotFoundError` for the dataset | Open the notebook from inside the `Concurrent_Multi_Agent_Operations` folder, so that `data/operations_data.json` can be found. |
| `ValueError: ... is not valid JSON` | The dataset file was edited incorrectly. Restore it from the original download. |
| `Activate.ps1 cannot be loaded because running scripts is disabled` | Run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`, then activate again. |
| Agent results appear as `[INCOMPLETE]` | Read the reason in the text. It is usually an API error (key, model or rate limit). Fix the cause and run again. |
| Kernel keeps old code after an edit | Use **Kernel > Restart Kernel and Run All Cells**. |
