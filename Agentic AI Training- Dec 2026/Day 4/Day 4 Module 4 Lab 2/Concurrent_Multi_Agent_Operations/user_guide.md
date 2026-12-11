# Multi-Agent Operations Management Lab

**User Guide: How to Set Up and Run the Project**

*Project: Concurrent_Multi_Agent_Operations. Estimated time: 30 to 45 minutes for the first setup.*

## 1. What You Will Do

This project runs a notebook in which four AI agents analyze simulated IT operations data at the same time. A fifth agent combines their results into one management report. You will set up Python, install the required packages, add your OpenAI API key, and run the notebook step by step.

**Important: all data in this project is simulated training data. It is fictional.**

## 2. What You Need Before You Start

- A Windows computer with PowerShell (included with Windows 10 and 11).
- Python 3.12 installed (Step 2 explains how).
- An OpenAI account with an API key that can use the Responses API. Running the lab costs a small amount per run.
- An internet connection.
- Visual Studio Code (recommended) or JupyterLab, to open the notebook.

### Files in the project folder

| File or folder | What it is |
| --- | --- |
| Concurrent_Multi_Agent_Operations.ipynb | The lab notebook. You run this. |
| requirements.txt | The list of Python packages to install. |
| .env.example | A template for your settings. You copy it to create .env. |
| README.md | Background information about the lab. |
| data\operations_data.json | The simulated operations dataset. Do not edit it. |
| user_guide.docx | This guide. |

## 3. Step 1: Get an OpenAI API Key

- Go to the OpenAI platform website and sign in to your account.
- Open the API keys page and create a new secret key.
- Copy the key and store it somewhere safe. You will paste it into the .env file in Step 6.

*Keep your key private. Do not share it, email it, or paste it into the notebook.*

## 4. Step 2: Install Python 3.12

Skip this step if you already have Python 3.12. To check, open PowerShell and type:

```powershell
py -3.12 --version
```

If you see a version number such as Python 3.12.x, you are ready. If you see an error:

- Download Python 3.12 from python.org (the Windows installer, 64-bit).
- Run the installer and tick the box Add python.exe to PATH before you click Install.
- Close PowerShell, open it again, and repeat the check above.

## 5. Step 3: Open PowerShell in the Project Folder

- Open File Explorer and go to the Concurrent_Multi_Agent_Operations folder.
- Click the address bar, type powershell, and press Enter. A PowerShell window opens in that folder.

Alternatively, type the following in PowerShell (replace the path with the location on your computer):

```powershell
cd "C:\path\to\Concurrent_Multi_Agent_Operations"
```

## 6. Step 4: Create and Activate a Virtual Environment

A virtual environment keeps this project's packages separate from other Python projects. Type these two commands, one after the other:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

When it works, the line at the start of PowerShell shows (.venv). If PowerShell says that running scripts is disabled, type the following once, answer Y if asked, and then run the Activate.ps1 command again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

## 7. Step 5: Install the Required Packages

With (.venv) showing, type:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Wait until the installation finishes. It can take a few minutes. The last line should say Successfully installed, followed by the package names.

## 8. Step 6: Create Your .env File

The .env file stores your API key and model name. The notebook reads it automatically.

```powershell
Copy-Item .env.example .env
```

- Open the new file named .env in a text editor such as Notepad or VS Code.
- Replace the placeholder text with your real key, so the first line looks like this: OPENAI_API_KEY=sk-your-key-here
- Leave the second line as OPENAI_MODEL=gpt-4.1-mini unless your instructor tells you otherwise.
- Save the file.

**Important: put your real key only in .env. Keep .env.example with the placeholder text, so the key is never shared with the template or the project zip.**

## 9. Step 7: Open the Notebook

### Option A: Visual Studio Code (recommended)

- In PowerShell, type code . and press Enter. The project opens in VS Code.
- Click Concurrent_Multi_Agent_Operations.ipynb to open it.
- At the top right, click Select Kernel, choose Python Environments, and pick the one in the .venv folder.

### Option B: JupyterLab

- In PowerShell, type python -m jupyter lab and press Enter. Your web browser opens.
- Click Concurrent_Multi_Agent_Operations.ipynb.
- If asked for a kernel, choose the Python 3.12 kernel from the .venv folder.

## 10. Step 8: Run the Notebook

Run the cells in order from top to bottom. To run one cell, click it and press Shift + Enter. A cell is one block of code or text in the notebook.

- Section 2 (Environment Setup): check that the message OpenAI client is ready appears. If you see an ERROR about the API key, go back to Step 6.
- Section 3 (Load Dataset): three tables show the metrics, work orders and inventory.
- Sections 6 to 10: each agent can be tested alone. These cells call the OpenAI service, so they take a few seconds each.
- Section 11 (Build the Workflow): the message Graph compiled successfully appears.
- Section 12 (Execute the Workflow): the workflow runs the four agents at the same time and then the aggregation agent. Their results and the final report are displayed.
- Section 13 (Execution Logs): the log of events and three checks are displayed.

To run everything again from the beginning, open the Kernel menu (or the Run menu in VS Code) and choose Restart Kernel and Run All Cells.

### What a successful run looks like

- The log shows the four START lines close together, then their COMPLETED lines.
- The Operations Aggregation Agent starts only after the last of the four has completed.
- Check 1 and Check 2 show True. Check 3 shows Missing agent outputs: None.
- Failed agents shows None.

*The exact wording of the answers changes from run to run. The order of the lines inside the four-agent group may vary slightly.*

## 11. Step 9: Choose a Different Question

In Section 12, find these two lines:

```powershell
selected_scenario = 1
custom_query = ""
```

- To use a classroom scenario, change selected_scenario to 1, 2, 3 or 4, then run Section 12 and Section 13 again.
- To ask your own question, type it between the quotation marks in custom_query, for example "Which team should fix the most urgent work first?" Then run Section 12 and Section 13 again.

| Number | Question for the agents | What to look for |
| --- | --- | --- |
| 1 | Analyze the current overall operational situation. | All four agents contribute to the report. |
| 2 | Identify work order risks and inventory shortages. | Work order and inventory findings are emphasized. |
| 3 | Evaluate operational performance and identify potential business risks. | The report focuses on risk. |
| 4 | Prepare an executive operations report with recommended actions. | The report is written for executives. |

## 12. Step 10: Stop the Notebook

- When you finish, close the notebook tab.
- In PowerShell, type deactivate to leave the virtual environment.
- Close PowerShell or VS Code when you are done.

## 13. Troubleshooting

| Problem | What to do |
| --- | --- |
| OPENAI_API_KEY is missing in Section 2 | Check that a file named .env (not .env.example) is in the project folder, with your real key on the first line. Restart the kernel. |
| AuthenticationError or error 401 | The key is wrong or was revoked. Create a new key on the OpenAI platform and update .env. |
| NotFoundError that mentions the model | Your account cannot use the model in .env. Set OPENAI_MODEL=gpt-4.1-mini or ask your instructor which model to use. |
| RateLimitError or error 429 | Too many requests at once. Wait one minute and run Section 12 again. |
| ModuleNotFoundError, for example langgraph | The notebook is using the wrong kernel. Select the .venv kernel, then run Step 5 again. |
| Activate.ps1 cannot be loaded | Run the Set-ExecutionPolicy command in Step 4, then activate again. |
| FileNotFoundError for the dataset | Open the notebook from inside the Concurrent_Multi_Agent_Operations folder, so that the data folder can be found. |
| A result shows [INCOMPLETE] | Read the reason after it. It is usually a key, model or rate-limit problem. Fix it and run Section 12 again. |
| Changes to .env have no effect | Save the file, then choose Restart Kernel in the notebook and run the cells again. |

## 14. Security Reminders

- Keep your API key only in the .env file.
- Do not share the .env file, and do not paste the key into the notebook, a document or a chat.
- If your key is ever exposed, revoke it on the OpenAI platform and create a new one.
- The project data is simulated. Do not enter real company or customer information into this lab.
