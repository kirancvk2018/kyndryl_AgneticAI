# User Guide

## Memory-Augmented Operations Management Agent

Step-by-step guide for running the project on Windows (PowerShell).

---

## 1. What this project does

This is a chat assistant for an operations manager. You type questions at the command line. The assistant:

- looks up work order details (for example WO1001);
- reports operational KPIs (totals, delays, SLA compliance);
- remembers your preferences and priorities, even after you close the program and open it again.

All data is simulated. No company system is needed.

## 2. What you need before you start

- A Windows laptop with Python 3.10 or later. Check with: `python --version`
- An OpenAI API key with some credit. Create one at https://platform.openai.com/api-keys
- An internet connection.
- The project folder, `Memory_Augmented_Operations_Agent`, unzipped from `Memory_Augmented_Operations_Agent.zip`.

> **Note:** Never share your API key. Do not put it in any file you share or send.

## 3. Installation and setup

### Step 1: Open PowerShell in the project folder

Open the project folder in File Explorer. Click the address bar, type `powershell`, and press Enter. A PowerShell window opens in that folder.

### Step 2: Create a virtual environment (recommended)

This keeps the project's packages separate from the rest of your computer. Type:

```powershell
python -m venv venv
```

### Step 3: Turn on the virtual environment

Type:

```powershell
.\venv\Scripts\Activate.ps1
```

Your prompt now starts with `(venv)`.

> **Note:** If you see "running scripts is disabled on this system", type the line below and press Enter, then repeat Step 3:
>
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
> ```

### Step 4: Install the required packages

Type:

```powershell
pip install -r requirements.txt
```

Wait until the text stops scrolling and the prompt returns. This can take a few minutes.

### Step 5: Create your settings file

Type:

```powershell
Copy-Item .env.example .env
```

This creates a new file named `.env`. Leave the original `.env.example` file unchanged.

### Step 6: Enter your API key

Type:

```powershell
notepad .env
```

In Notepad, find the line that starts with `OPENAI_API_KEY=` and replace the placeholder text with your real key. The line should look like this, with no spaces around the `=` sign:

```text
OPENAI_API_KEY=sk-your-real-key-here
```

Leave the other two lines (`OPENAI_MODEL` and `OPENAI_EMBEDDING_MODEL`) as they are. Save the file (Ctrl+S) and close Notepad.

> **Note:** Enter the key in `.env` only. Do not type it into `.env.example`.

## 4. Running the program

### Step 7: Start the assistant

In PowerShell, in the project folder, type:

```powershell
python main.py
```

You will see a title banner, the message `Loading memory...`, and a prompt that starts with `You:`. The first time you run the program, it says `No saved memories yet`. This is normal.

### Step 8: Ask a question

Type a question after `You:` and press Enter. For example:

```text
Tell me about work order WO1001.
```

The answer appears after `Assistant:`. Lines in square brackets, such as `[tool used: lookup_work_order]`, show what the program did in the background. They are normal.

### Step 9: Stop the program

Type `exit` and press Enter. The program says `Goodbye! Your memories have been saved for next time.`

## 5. Classroom scenarios (run in this order)

Run Scenarios 1 to 5 in one session, then exit and restart for Scenario 6 and Scenario 7. Type each line after `You:` and press Enter.

| # | Type this | What you should see |
|---|---|---|
| 1 | Tell me about work order WO1001. | WO1001 is server maintenance, In Progress, High priority, Infrastructure Team, due December 5, 2026. |
| 2 | What are the current operational KPIs? | Total 5, completed 1, pending 1, delayed 1, average resolution time 38.5 hours, SLA compliance 60%. |
| 3 | I prefer to see critical work orders first. | A line `[memory saved: ...]` appears about this preference. |
| 4 | WO1004 is particularly important for my team. | A `[memory saved: ...]` line appears about WO1004. |
| 5 | What should I prioritize today? | Lines `[memories used for this answer:]` appear. WO1004 (Critical and Delayed) should be near the top. |
| 6 | Type `exit`, then run `python main.py` again. | The start-up text says `Loaded N saved memories`, where N is 1 or more. |
| 7 | What do you remember about my operational priorities? | The assistant describes your saved preferences, such as critical work orders first and WO1004 being important. |

Answers are written by the AI, so the wording will differ each time. The facts (numbers, dates, names) should match the table above.

## 6. Checking that memory is saved

### Step 10: Look at the memory files

After you exit the program, type this in PowerShell, in the project folder:

```powershell
Get-ChildItem .\memory_store
```

You should see two files: `operations_memory.faiss` and `operations_memory.pkl`. Do not edit these files.

### Step 11: Start over with an empty memory (optional)

Close the program first. Then type:

```powershell
Remove-Item -Recurse -Force .\memory_store
```

The next time you run `python main.py`, the assistant starts with no memories.

## 7. Quick check of the data file (optional)

This step does not call OpenAI. Trainers can use it to check that the data file loads. Type:

```powershell
python -c "import json; d=json.load(open('data/operations_data.json', encoding='utf-8')); print(len(d['work_orders']), 'work orders loaded')"
```

The output should be: `5 work orders loaded.`

## 8. Troubleshooting

| What you see | What to do |
|---|---|
| `'python' is not recognized` | Python is not installed, or it was not added to PATH. Reinstall Python from python.org and tick "Add python.exe to PATH". Then open a new PowerShell window. |
| `'running scripts is disabled on this system'` | Type: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate the virtual environment again (Step 3). |
| `ModuleNotFoundError: No module named ...` | The packages are not installed in the active environment. Activate the virtual environment (Step 3), then run `pip install -r requirements.txt` (Step 4). |
| `ERROR: No OpenAI API key was found` | Step 5 or Step 6 was missed, or the key line still says `your_openai_api_key_here`. Open `.env` and check it. The file must be named `.env`, not `.env.txt`. |
| `ERROR from the OpenAI service: ... 401` | The API key is wrong or was copied incorrectly. Create a new key at platform.openai.com and paste it into `.env` again. |
| `ERROR from the OpenAI service: ... 429 or insufficient_quota` | Your OpenAI account has no credit, or too many requests were sent. Check billing on the OpenAI website, wait a minute, and try again. |
| `WARNING: The data file was not found` | The `data` folder or `data\operations_data.json` is missing. Unzip the project again. |
| `WARNING: Could not load saved memories` | The memory files are damaged. Start over with an empty memory (Step 11). |
| The assistant did not use a memory you expected | Ask the question in similar words. Advanced users can lower `MEMORY_SIMILARITY_THRESHOLD` (for example to 0.15) near the top of `main.py`. |
| Nothing happens after you press Enter | A request can take up to a minute. If it stays stuck, press Ctrl+C, check your internet connection, and run `python main.py` again. |

## 9. Quick reference

| Task | Command |
|---|---|
| Create the virtual environment | `python -m venv venv` |
| Turn it on | `.\venv\Scripts\Activate.ps1` |
| Install packages | `pip install -r requirements.txt` |
| Create the settings file | `Copy-Item .env.example .env` |
| Add your API key | `notepad .env` |
| Start the assistant | `python main.py` |
| Stop the assistant | Type `exit` at the `You:` prompt |
| Clear saved memory | `Remove-Item -Recurse -Force .\memory_store` |
