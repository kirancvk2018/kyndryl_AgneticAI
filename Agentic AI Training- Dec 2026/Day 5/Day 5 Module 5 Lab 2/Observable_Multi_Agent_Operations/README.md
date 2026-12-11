# Observable Multi-Agent Operations Lab

A beginner-friendly lab for Windows, VS Code, PowerShell and JupyterLab.

Four AI agents run one after another in a **LangGraph** workflow to produce an operations report. **OpenTelemetry** records what happened, and **Jaeger** shows it as a timeline you can inspect.

> All data in this lab is **SIMULATED TRAINING DATA**.

---

## 1. Project overview

The workflow runs in this fixed order:

```
START → Operations Data Agent → Work Order Agent → Analysis Agent → Recommendation Agent → END
```

| Agent | Job |
|---|---|
| Operations Data Agent | Reads the KPI and inventory data (simulated) and summarizes it. |
| Work Order Agent | Finds pending, completed and high-priority work orders. |
| Analysis Agent | Finds issues, bottlenecks and risks. |
| Recommendation Agent | Writes the final consolidated operations report. |

Every run creates **one trace** in Jaeger: a parent span `operations_workflow` with four child spans, one per agent.

## 2. Learning objectives

By the end of the lab you will be able to:

- Explain what a multi-agent system and sequential orchestration are.
- Run a LangGraph workflow in a Jupyter notebook.
- Explain what a trace and a span are.
- Start Jaeger with Docker Compose and open its web UI.
- Find a workflow trace and read its parent and child spans.
- Use span durations and status to see the sequence, errors and slowest step.

## 3. Prerequisites

- Windows 10 or 11 with **PowerShell**.
- **Python 3.12** (see section 4).
- **VS Code** with the Python extension (optional, but recommended).
- **Docker Desktop**, installed and running (see section 8).
- An **OpenAI API key** with billing or credits available.

## 4. Python version check

Open PowerShell and run:

```powershell
python --version
```

You should see `Python 3.12.x`. If you see a different version, check whether the `py` launcher has 3.12:

```powershell
py -0p
```

If 3.12 is listed, use it in the next step as `py -3.12`. If it is not listed, use the Python you already have. Do **not** install a second Python distribution just for this lab.

## 5. Virtual environment setup

Go to the project folder (change the path to where you saved it):

```powershell
cd "C:\path\to\Observable_Multi_Agent_Operations"
```

Create a virtual environment named `.venv`:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Your prompt should now start with `(.venv)`.

If PowerShell says that running scripts is disabled, allow scripts for your user account once, then try the activate command again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## 6. Package installation

With the virtual environment active:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

This installs LangGraph, the OpenAI SDK, OpenTelemetry, python-dotenv, JupyterLab and ipykernel.

## 7. `.env` configuration

1. Copy the example file:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Open `.env` in Notepad:

   ```powershell
   notepad .env
   ```

3. Replace `your_openai_api_key_here` with your real OpenAI API key. Keep the quotes out, and do not add spaces around `=`:

   ```
   OPENAI_API_KEY=sk-...your key...
   OPENAI_MODEL=gpt-4.1-mini
   ```

4. Save the file and close Notepad.

Never share your `.env` file or post your key in screenshots. If you accidentally share it, create a new key in the OpenAI dashboard and delete the old one.

## 8. Docker Desktop requirement

Jaeger runs in a Docker container, so you need **Docker Desktop**:

1. Download and install Docker Desktop for Windows from the official Docker site.
2. Start Docker Desktop and wait until it shows **Engine running**.
3. Check in PowerShell:

   ```powershell
   docker --version
   docker compose version
   ```

## 9. Starting Jaeger

From the project folder (with `.venv` active or not, it does not matter):

```powershell
docker compose up -d
```

The first run downloads the Jaeger image, which can take a minute. Check that it is running:

```powershell
docker compose ps
```

The status should show `running`.

## 10. Opening JupyterLab

From the project folder, with `.venv` active:

```powershell
python -m jupyter lab
```

A browser window opens with JupyterLab. If it does not, copy the address shown in PowerShell (it starts with `http://localhost:8888`) into your browser.

**Using VS Code instead:** open the project folder in VS Code, press `Ctrl+Shift+P`, choose **Python: Select Interpreter**, and select the `.venv` interpreter. Then open `Observable_Multi_Agent_Operations.ipynb`. Choose the `.venv` kernel in the top-right corner.

## 11. Running the notebook

1. Open `Observable_Multi_Agent_Operations.ipynb`.
2. Run the cells **from top to bottom**. Click a cell and press `Shift+Enter` to run it.
   - To start clean at any time, choose **Kernel → Restart Kernel and Run All Cells**.
3. In Section 2, check that the message says `OpenAI client is ready`.
4. In Section 8, check that the Jaeger UI is reachable.
5. In Section 9, the four agents run in order. Their outputs and the final report appear below.

## 12. Opening the Jaeger UI

Open this address in your browser:

**http://localhost:16686**

In the **Service** box, select **operations-multi-agent-lab**, then click **Find Traces**.

## 13. Finding and analyzing traces

1. Click the newest trace. Its ID matches the **Trace ID** printed in Section 9 of the notebook.
2. You should see:
   - one parent span: `operations_workflow`
   - four child spans: `operations_data_agent`, `work_order_agent`, `analysis_agent`, `recommendation_agent`
3. Click each span to see its tags:
   - `agent.name` – which agent it is
   - `agent.status` – `success` or `error`
   - `workflow.name` – `operations_workflow`
   - `agent.output_chars` – the length of the agent's output (the text itself is not stored)
4. Check the sequence: the spans start in the order Data → Work Order → Analysis → Recommendation.
5. Compare the bar lengths to see which agent was the slowest.
6. A red span means an error. Click it to read the message.

## 14. Stopping Jaeger

When you are finished, stop Jaeger in PowerShell from the project folder:

```powershell
docker compose down
```

Traces are kept in memory only, so they are cleared when Jaeger stops. Finish reading your traces before you stop it.

To leave the virtual environment:

```powershell
deactivate
```

---

## 15. Troubleshooting

| Problem | What to do |
|---|---|
| `python` is not recognized | Reinstall Python from python.org with **Add to PATH** ticked, or use `py` instead. Then open a new PowerShell window. |
| `Activate.ps1 cannot be loaded because running scripts is disabled` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then answer `Y`. |
| `OPENAI_API_KEY is missing` in the notebook | Check that the file is named exactly `.env` (not `.env.txt`) and is in the project folder. Then restart the kernel. |
| `OpenAI API call failed: ... 401` or `invalid_api_key` | The key in `.env` is wrong or was revoked. Copy the key again. |
| `OpenAI API call failed: ... 429` or `insufficient_quota` | Your OpenAI account has no credit or hit a rate limit. Check your billing settings, then wait and run again. |
| `Jaeger UI is not reachable` | Start Docker Desktop, wait for "Engine running", then run `docker compose up -d` again. |
| `docker` is not recognized | Docker Desktop is not installed or not running. Restart PowerShell after installing. |
| Port 16686 or 4318 is already in use | Close the other program using the port, or run `docker compose down` and then `docker compose up -d`. |
| The notebook shows `transient error` / `Failed to export` messages | Jaeger is not running. The workflow still works, but no traces are shown. Start Jaeger and run the workflow again. |
| The trace does not appear in Jaeger | Click **Find Traces** again. Make sure the service is `operations-multi-agent-lab` and the time range includes the last few minutes. |
| `ModuleNotFoundError` in the notebook | The kernel is not using `.venv`. Select the `.venv` kernel, or run `python -m pip install -r requirements.txt` again in the activated environment. |
| Notebook is stuck or results look wrong | Choose **Kernel → Restart Kernel and Run All Cells**. |

---

## Notes for instructors

- The lab uses one OpenAI Responses API call per agent, so one full run makes four API calls.
- The `.env` file, the virtual environment and the Jaeger container are all local to this lab.
