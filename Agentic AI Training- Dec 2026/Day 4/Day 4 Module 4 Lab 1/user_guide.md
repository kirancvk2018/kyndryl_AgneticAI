# User Guide

# Multi-Agent Operations Management Assistant

**Step-by-step guide for Windows (PowerShell)**

*Note: all operational data is simulated training data. It is fictional and does not describe any real organization.*

## 1. What you need

- Windows 10 or 11 with PowerShell.

- Python 3.12. If it is not installed, download it from python.org and tick "Add python.exe to PATH" during setup.

- An internet connection.

- An OpenAI API key with access to the Responses API. Create one at platform.openai.com. Keep it private.

- VS Code (recommended), or JupyterLab.

## 2. Open the project folder

1. Open File Explorer and go to the folder Sequential_Multi_Agent_Operations.

2. Click the address bar, type powershell, and press Enter. A PowerShell window opens inside the project folder.

3. Check that you are in the right place. The prompt should end with Sequential_Multi_Agent_Operations>.

The folder should contain these files:

| Item | Purpose |
| --- | --- |
| Sequential_Multi_Agent_Operations.ipynb | The notebook with all the code and explanations. |
| requirements.txt | The list of Python packages to install. |
| .env.example | A template for your API key settings. |
| README.md | Full reference documentation. |
| data\operations_data.json | The simulated operations dataset. |

## 3. Check your Python version

In the PowerShell window, type:

```powershell
py -3.12 --version
```

You should see a line such as Python 3.12.x. If you see an error, install Python 3.12 (see Section 1) and try again.

## 4. Create a virtual environment

A virtual environment keeps this project's packages separate from other Python projects on your computer. Type:

```powershell
py -3.12 -m venv .venv
```

A folder named .venv appears in the project folder. This takes a minute or so.

## 5. Activate the virtual environment

Type:

```powershell
.\.venv\Scripts\Activate.ps1
```

The prompt now starts with (.venv). This means the environment is active.

If PowerShell shows an error about scripts being disabled, type the following line and then run the activation line again. It only affects this PowerShell window.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## 6. Install the required packages

With (.venv) showing, type these two lines one at a time:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Wait until the installation finishes. The last lines should say Successfully installed followed by a list of packages. This can take a few minutes.

## 7. Add your OpenAI API key

1. In the project folder, copy the file .env.example. Name the copy .env. In PowerShell you can type:

```powershell
Copy-Item .env.example .env
```

2. Open the file .env in a text editor such as Notepad or VS Code.

3. Replace the placeholder text so the file looks like this, with your own key:

```powershell
OPENAI_API_KEY=sk-your-real-key
OPENAI_MODEL=gpt-4.1-mini
```

4. Save the file.

**Important: put your key only in the file named .env. Do not write it into .env.example, do not paste it into the notebook, and do not share it with anyone. The .env file is for your computer only.**

## 8. Open the notebook

### Option A: VS Code (recommended)

1. Open VS Code. Choose File > Open Folder and select Sequential_Multi_Agent_Operations.

2. In the Explorer panel, click Sequential_Multi_Agent_Operations.ipynb.

3. Click Select Kernel at the top right of the notebook. Choose the Python interpreter in .venv (it is listed as .venv or Python 3.12 from the .venv folder).

### Option B: JupyterLab

1. In the PowerShell window, with (.venv) showing, type:

```powershell
python -m jupyter lab
```

2. Your browser opens JupyterLab. Click Sequential_Multi_Agent_Operations.ipynb.

3. If asked, choose the .venv kernel.

## 9. Run the notebook one cell at a time

A cell is a block of code or text in the notebook. To run a code cell, click it and press Shift + Enter. Run the cells from top to bottom.

| Section | What happens | What to check |
| --- | --- | --- |
| Section 2: Environment Setup | Loads your .env file and creates the OpenAI client. | You see: Environment loaded successfully and the model name. |
| Section 3: Load Operational Data | Shows the 5 sample work orders and the KPI table. | Two tables appear. The KPI table shows 150 total work orders. |
| Section 4: Shared Agent State | Defines the shared state that the agents use. | A list of six state fields is printed. |
| Sections 5 to 8: Build each agent | Tests each agent on its own. Each test calls the OpenAI API. | Each agent prints a short written output. |
| Section 9: Build the workflow | Connects the four agents into one workflow. | You see: Graph compiled successfully. |
| Section 10: Run the workflow | Runs all four agents in order and prints their outputs. | Four output blocks, then the final business summary. |
| Section 11: Execution logs | Shows each agent's step, input, output and times. | Four numbered log entries. |

Tip: if a cell is waiting, the number in the brackets on its left shows an asterisk [*]. It finishes once the API replies. A single agent call usually takes a few seconds.

## 10. Try different questions

1. Go to Section 10 in the notebook.

2. Find the line that starts with user_query =.

3. Replace the text in quotes with a new question. For example: user_query = "Evaluate our SLA performance and suggest improvements."

4. Run the cell again. All four agents run with the new question.

Good questions to try:

| Scenario | Question to enter |
| --- | --- |
| 1. Overall performance | Analyze the current operational performance. |
| 2. Critical and delayed orders | Identify critical and delayed work orders and recommend corrective actions. |
| 3. SLA performance | Evaluate our SLA performance and suggest improvements. |
| 4. Executive summary | Prepare an executive summary of the operational situation. |

If you change the code in a function, run that cell again, then run the cells below it.

## 11. What a successful run looks like

- Section 2 shows the model name, for example gpt-4.1-mini.

- Section 3 shows 5 work orders and KPIs: 150 total, 110 completed, 25 pending, 15 delayed, 92.5% SLA compliance, and 18.5 hours average resolution time.

- Section 10 shows four blocks in order: Data Retrieval, Operations Analysis, Recommendation and Summary.

- Section 11 shows four log entries numbered [1] to [4].

The exact wording changes from run to run because the AI writes the text. The figures and work order IDs should match the dataset.

## 12. Troubleshooting

| Message or problem | What to do |
| --- | --- |
| OPENAI_API_KEY is missing | Make sure the file is named .env (not .env.txt) and contains your key after OPENAI_API_KEY=. Save it, restart the notebook kernel, and run the cell again. |
| ModuleNotFoundError | The environment is not active or the packages are missing. Activate .venv (Section 5) and run the install command (Section 6). |
| 'py' is not recognized or Python 3.12 not found | Install Python 3.12 from python.org and tick Add python.exe to PATH. Then reopen PowerShell. |
| Activate.ps1 cannot be loaded | Run Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass in the same window, then activate again. |
| FileNotFoundError for operations_data.json | Open the Sequential_Multi_Agent_Operations folder itself in VS Code, or start JupyterLab from that folder. |
| AuthenticationError or 401 | The key is wrong or was revoked. Create a new key on platform.openai.com and update .env. |
| NotFoundError for the model | Your account cannot use the model in OPENAI_MODEL. Set OPENAI_MODEL=gpt-4.1-mini in .env. |
| RateLimitError or 429 | Wait one minute and try again, or check billing on your OpenAI account. |
| Notebook uses the wrong Python | Select the .venv kernel (Section 8) and run the cells again from the top. |

## 13. Closing the project

1. Save the notebook (Ctrl + S).

2. Stop the JupyterLab server, if you started it, by pressing Ctrl + C in the PowerShell window and typing Y.

3. To leave the virtual environment, type deactivate and press Enter.

To run the project again later, repeat Sections 2, 5 and 8. You do not need to install the packages again.
