# Observable Multi-Agent Operations Lab

*User Guide: step-by-step instructions to run the project on Windows*

> **Note:** All data in this project is SIMULATED TRAINING DATA. Do not use it for real decisions.

## 1. What You Need

- Windows 10 or 11 with PowerShell

- Python 3.12 (check in Step 1)

- Docker Desktop, installed and running

- An OpenAI API key with credit available

- VS Code (optional) or a web browser for JupyterLab

The project folder is named Observable_Multi_Agent_Operations. It contains the notebook, requirements.txt, .env.example, docker-compose.yml, README.md and this guide.

## 2. Step-by-Step Procedure

### Step 1: Check the Python version

Open PowerShell and run:

```powershell
python --version
```

The result should show Python 3.12.x. If it does not, list the installed versions:

```powershell
py -0p
```

If Python 3.12 is listed, use py -3.12 in place of python in the commands below. Do not install a second Python just for this lab.

### Step 2: Open the project folder

Replace the path with the location where you saved the project:

```powershell
cd "C:\path\to\Observable_Multi_Agent_Operations"
```

### Step 3: Create a virtual environment

A virtual environment keeps the lab packages separate from other Python work. Run:

```powershell
python -m venv .venv
```

### Step 4: Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

Your prompt should now start with (.venv).

> **If you see an error about scripts being disabled,** run this once, answer Y, and then repeat Step 4:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### Step 5: Install the required packages

With (.venv) showing, run:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

This installs LangGraph, the OpenAI SDK, OpenTelemetry, python-dotenv, JupyterLab and ipykernel. It can take a few minutes.

### Step 6: Create the .env file and add your API key

Copy the example file to a new file named .env:

```powershell
Copy-Item .env.example .env
```

Open .env in Notepad:

```powershell
notepad .env
```

Set the two lines as shown below. Replace the placeholder with your own key, and do not add spaces around the = sign:

```powershell
OPENAI_API_KEY=your-own-openai-key
OPENAI_MODEL=gpt-4.1-mini
```

> **Keep your key private.** Do not share the .env file, post it in screenshots, or store your key in any file that is shared or uploaded. If a key is exposed, create a new key in the OpenAI dashboard and delete the old one.

### Step 7: Start Docker Desktop and Jaeger

Start Docker Desktop and wait until it shows Engine running. Then, in PowerShell from the project folder, run:

```powershell
docker compose up -d
docker compose ps
```

The first command downloads the Jaeger image the first time, which can take a minute. In the second command, the Jaeger status should show running.

### Step 8: Open JupyterLab

From the project folder, with (.venv) showing, run:

```powershell
python -m jupyter lab
```

Your browser opens JupyterLab. If it does not, copy the address shown in PowerShell (it starts with http://localhost:8888) into your browser.

Using VS Code instead: open the project folder, select the .venv interpreter (Ctrl+Shift+P, then Python: Select Interpreter), and open the notebook. Choose the .venv kernel in the top-right corner.

### Step 9: Run the notebook

Open Observable_Multi_Agent_Operations.ipynb and run the cells from top to bottom. Click a cell and press Shift+Enter to run it. Check each section as follows:

- Section 2: the message says OpenAI client is ready. If it says the key is missing, return to Step 6.

- Sections 3 and 4: the simulated data and the state fields are displayed.

- Sections 5 and 6: the agents and the workflow are defined, and the graph diagram is printed.

- Section 7: OpenTelemetry is set up, and traces are sent to http://localhost:4318/v1/traces.

- Section 8: the Jaeger check reports whether the Jaeger UI is reachable.

- Section 9: the four agents run in order. Their outputs are shown, followed by the final report. Write down the Trace ID that is printed.

To start again from the beginning at any time, choose Kernel, then Restart Kernel and Run All Cells.

### Step 10: Open the Jaeger UI and view the trace

Open this address in your browser:

```powershell
http://localhost:16686
```

Then follow these steps:

- In the Service box, select operations-multi-agent-lab.

- Click Find Traces.

- Click the newest trace. Its ID matches the Trace ID from Step 9.

- Check that there is one parent span, operations_workflow, with four child spans: operations_data_agent, work_order_agent, analysis_agent and recommendation_agent.

- Click a span to see its tags, such as agent.status. A red span means that step failed.

- Compare the bar lengths to see which agent took the longest.

### Step 11: Stop Jaeger and leave the environment

When you have finished, stop Jaeger:

```powershell
docker compose down
```

To close the virtual environment, run:

```powershell
deactivate
```

Traces are kept in memory only, so they are cleared when Jaeger stops. Finish reading your traces before you stop it.

## 3. Troubleshooting

| Problem | What to do |
| --- | --- |
| python is not recognized | Reinstall Python from python.org and tick Add to PATH, or use py instead. Then open a new PowerShell window. |
| Activate.ps1 cannot be loaded | Run Set-ExecutionPolicy -Scope CurrentUser RemoteSigned, answer Y, and try Step 4 again. |
| OPENAI_API_KEY is missing | Check that the file is named .env (not .env.txt) and is in the project folder. Restart the kernel. |
| 401 or invalid_api_key | The key in .env is wrong or was revoked. Copy your key again. |
| 429 or insufficient_quota | Your OpenAI account has no credit or hit a rate limit. Check billing, then wait and run again. |
| Jaeger UI is not reachable | Start Docker Desktop, wait for Engine running, then run docker compose up -d again. |
| docker is not recognized | Docker Desktop is not installed or not running. Restart PowerShell after installing. |
| Port 16686 or 4318 is in use | Close the other program using the port, or run docker compose down and then docker compose up -d. |
| transient error or Failed to export | Jaeger is not running. The workflow still runs, but traces will not appear. Start Jaeger and run the workflow again. |
| Trace does not appear in Jaeger | Click Find Traces again. Check the service name and a time range that includes the last few minutes. |
| ModuleNotFoundError | Select the .venv kernel, or run python -m pip install -r requirements.txt again with (.venv) active. |
| Results look wrong or stuck | Choose Kernel, then Restart Kernel and Run All Cells. |

## 4. Quick Reference

| Task | Command |
| --- | --- |
| Create environment | python -m venv .venv |
| Activate | .\.venv\Scripts\Activate.ps1 |
| Install packages | python -m pip install -r requirements.txt |
| Start Jaeger | docker compose up -d |
| Open JupyterLab | python -m jupyter lab |
| Jaeger UI | http://localhost:16686  (service: operations-multi-agent-lab) |
| Stop Jaeger | docker compose down |
| Leave environment | deactivate |
