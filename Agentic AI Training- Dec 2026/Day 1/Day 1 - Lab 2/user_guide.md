# Operations Planner Agent

**User Guide** - Lab 2: Single-Agent Planner Agent using LangChain and the OpenAI Responses API

| Item | Details |
| --- | --- |
| Version | 1.0 |
| Date | 29 November 2026 |
| Who this is for | Lab participants on a Windows laptop, and the trainer running the session |
| Project folder | operations-planner-agent (contains planner_agent.py, requirements.txt, .env.example) |
| What you need | Python 3.10 or newer already installed, internet access, and an OpenAI API key |

### Contents

1. About this guide
2. What the program does
3. Before you start
4. Project files
5. Setup - step by step (Steps 1 to 6)
6. Run the program - step by step
7. Menu options explained
8. Using the planner
9. Classroom walkthrough - five scenarios
10. How the program checks its work
11. Tools and sample data
12. Troubleshooting
13. Security, limitations and trainer checklist
14. Quick reference

## 1. About this guide

This guide takes you from a Windows laptop with Python installed to a working planner agent. Follow the steps **in order**. Each step tells you what to type or click, and what you should see.

Text in a code block is a command. Type it exactly as shown, then press **Enter**.

```
python --version
```

Text labelled TIP is a tip. Text labelled WARNING is a warning. Read warnings before you continue.

> **WARNING** Do not create a new Python environment for this project. Do not use venv, conda or any .venv folder. This guide uses the Python that is already installed on your laptop.

## 2. What the program does

You type an operational question in plain English, for example **Check inventory for Product P102**. The program then works through five stages:

| Stage | What happens | What you see on screen |
| --- | --- | --- |
| 1. Plan | OpenAI writes a numbered plan: up to five tasks, each with one tool and its input. | STEP 1 OF 3 - PLAN |
| 2. Validate plan | The program checks the plan before anything runs. | Plan validation: PASSED |
| 3. Execute | The program runs each chosen tool, one after another. All tools are read-only. | STEP 2 OF 3 - EXECUTE, with the actual data returned |
| 4. Respond | OpenAI writes a business answer using only the real tool results. | STEP 3 OF 3 - RESPOND, with four sections |
| 5. Validate answer | The program checks the answer. Every work order, product, shipment and vendor ID in it must come from a tool result. | Response validation: PASSED |

The program remembers earlier questions in the same session, so you can ask follow-up questions such as **Is it below the reorder level?** The word "it" refers to the product from the previous question.

## 3. Before you start

Tick each item before you begin.

| Checklist item | How to check |
| --- | --- |
| Windows laptop with PowerShell | Click the Start button and type PowerShell. It should appear in the results. |
| Python 3.10 or newer | Open PowerShell and type `python --version`. You should see Python 3.10 or higher (Step 2). |
| The operations-planner-agent folder | Open it in File Explorer. It should contain planner_agent.py, requirements.txt and .env.example. |
| Internet connection | Needed for planner questions (menu option 1). Menu options 2 to 5 work offline. |
| OpenAI API key | Your trainer will tell you whether to use a shared key or create your own (Step 4). |

## 4. Project files

| File | What it is for | Do you edit it? |
| --- | --- | --- |
| planner_agent.py | The whole program: menu, planner, five tools and the sample data. | No |
| requirements.txt | The list of packages the program needs: openai, langchain-core, python-dotenv. | No |
| .env.example | A template for your settings. It is copied to .env in Step 5. | No (copy it, do not type your key here) |
| .env | Your personal settings: your API key and the model name. Created in Step 5. | Yes, once. Never share it. |
| user_guide.docx | This guide. | No |

## 5. Setup - step by step

You only do Steps 1 to 6 once. After that, go straight to Section 6 to run the program.

#### Step 1 - Open a terminal in the project folder

1. Open **File Explorer** and go to the **operations-planner-agent** folder.
2. Click in the **address bar** at the top of the window. Type `powershell` and press **Enter**.
3. A blue PowerShell window opens. Its prompt ends with the folder name, `operations-planner-agent>`.

> **TIP** You can also open the folder in VS Code and choose **Terminal > New Terminal**. Every command in this guide works in that terminal too.

#### Step 2 - Check that Python is available

1. Type the command below and press **Enter**.

```
python --version
```

**You should see:** `Python 3.10.11` (any version 3.10 or newer is fine).

If you see `'python' is not recognized`, go to Section 12, row 1. Your trainer can also help.

#### Step 3 - Install the required packages

1. Type the command below and press **Enter**. This can take a minute.

```
python -m pip install -r requirements.txt
```

**You should see:** many lines of text. Lines that end with `Requirement already satisfied` are normal. The command has finished when the prompt comes back.

**Success means:** there is no line starting with `ERROR`.

> **TIP** Running the command again is safe. It only installs what is missing.

#### Step 4 - Get your OpenAI API key

1. Ask your trainer whether you should use the shared key or create your own.
2. To create your own: sign in at **platform.openai.com**, open the **API keys** page and choose **Create new secret key**.
3. **Copy the key immediately.** OpenAI shows the full key only once. It starts with `sk-`.
4. Keep the key private. Do not paste it into chats, emails, screenshots or files that you share.

> **WARNING** Never type your key into **.env.example**. That file is a template and may be shared. The key goes only into **.env** (Step 5).

#### Step 5 - Create your .env file and add the key

> **WARNING** Run the copy command below **only once**. If a `.env` file already exists, the command replaces it and your key is lost. If you have already done this step, skip to the Notepad command.

1. In the PowerShell window, type the command below and press **Enter**. This creates a new file called `.env`.

```
copy .env.example .env
```

2. Open the new file in Notepad. Type the command below and press **Enter**.

```
notepad .env
```

3. Find the line `OPENAI_API_KEY=your_api_key_here`. Replace `your_api_key_here` with your key. Keep it on one line, with no spaces around the `=` sign and no quotation marks.
4. Check the second line: `OPENAI_MODEL=gpt-5.4`. Change it only if your trainer tells you to.
5. Save with **Ctrl + S** and close Notepad.

> **WARNING** The file must be named exactly **.env**. Windows sometimes adds `.txt` to the end, which creates `.env.txt`. To check, open File Explorer, choose **View > Show > File name extensions**, and look at the name.

#### Step 6 - Check the setup

1. Start the program (Section 6, Step 1). The first lines of output show your Python version and path.
2. If you see **WARNING: OPENAI_API_KEY is not set**, go back to Step 5. The `.env` file is missing, misnamed, or still has the placeholder text.
3. If there is no warning, the setup is complete. Choose **5** to exit.

## 6. Run the program - step by step

#### Step 1 - Start the program

1. In the PowerShell window from Section 5, type the command below and press **Enter**.

```
python planner_agent.py
```

#### Step 2 - Read the start-up lines

The first lines show which Python is running the program:

```
Python version : 3.10.11
Python path    : C:\...\Python310\python.exe
```

If the key is missing, a WARNING appears here. The menu still works, but Option 1 will not answer questions.

#### Step 3 - Use the main menu

The main menu looks like this. Type a number and press **Enter**.

```
==================================================
          OPERATIONS PLANNER AGENT
       OpenAI Responses API + LangChain
==================================================
1. Start Planner Agent
2. View Available Tools
3. View Sample Operational Data
4. Start New Conversation
5. Exit

Select an option:
```

#### Step 4 - Try the menu without the AI (no key needed)

1. Type `2` and press **Enter**. The five tools and their inputs are listed, and the menu appears again below them.
2. Type `3` and press **Enter**. Five tables of sample operational data are shown.
3. Type `5` and press **Enter** to exit. You should see `Goodbye.`

#### Step 5 - Ask your first question

1. Start the program again with `python planner_agent.py`.
2. Type `1` and press **Enter**. The planner chat opens.
3. At `Your request:` type `Find the current status of work order WO1002.` and press **Enter**.
4. Wait for the three steps to finish. The answer appears at the end.
5. Press **Enter** on an empty line to return to the menu.
6. Type `5` and press **Enter** to exit.

> **TIP** While a question is being answered, the window may pause for up to a minute. This is normal. Do not close the window until the answer is shown.

## 7. Menu options explained

| Option | What it does | Needs the API key? |
| --- | --- | --- |
| 1. Start Planner Agent | Opens the planner chat. Type a request and press Enter. Press Enter on an empty line to return to the menu. Earlier questions are remembered. | Yes |
| 2. View Available Tools | Lists the five approved tools, what each one does and the inputs it accepts. | No |
| 3. View Sample Operational Data | Prints the work orders, inventory, shipments, vendors and KPIs in tables. | No |
| 4. Start New Conversation | Clears the planner's memory. The next question starts from nothing. | No |
| 5. Exit | Closes the program. Memory is also cleared, because it is kept only while the program runs. | No |

## 8. Using the planner

Each question you type in option 1 produces the same three steps. Here is how to read them.

#### STEP 1 OF 3 - PLAN

- **Task N** is one step of the plan, in the order it runs.
- **Selected tool** is the tool that step uses. `none` means an analysis step, where no tool runs.
- **Required input** is the value the tool will search for, such as `{"product_id": "P102"}`. `(empty - the tool returns all records)` means the tool lists everything it holds.
- **Plan validation: PASSED** means the plan is safe to run.
- **Plan rejected by the validator** means the plan broke a rule. The program asks the planner again, showing the reason, up to three attempts in total.

#### STEP 2 OF 3 - EXECUTE

- Each task is shown with its **Input provided**, its **Execution** status and the **Actual result**.
- **Completed** means the tool found data. **No matching records** means the search found nothing. **Failed** means the tool raised an error. **Analysis step (no tool run)** means no tool was needed.

#### STEP 3 OF 3 - RESPOND

- **1. Operational summary** - a short overview.
- **2. Key findings** - facts taken from the data.
- **3. Identified issues and risks** - problems the data points to.
- **4. Recommended actions** - what management could do next.
- **Information that could not be retrieved** - anything the data did not contain. Read this section: it tells you what the answer does not cover.
- **Response validation: PASSED** means every ID in the answer appears in the tool results.

#### Asking follow-up questions

Type the next question at `Your request:`. The planner knows what was asked and found earlier in this session, so words such as **it**, **that product** or **the vendor** can refer back to earlier answers. Use **Start New Conversation** (menu option 4) when you want to begin a fresh topic.

## 9. Classroom walkthrough - five scenarios

Type each question exactly as written. Your answer may be worded differently from the one below, but the numbers, IDs and status words should match.

| No. | Type this | What you should see |
| --- | --- | --- |
| 1 | Find the current status of work order WO1002. | One task using **work_order_lookup**.<br>WO1002: Replace worn roller bearings on Conveyor Line 5. Status **Pending Parts**, priority **High**, due **2026-12-02**, team **Maintenance**, product **P102**. |
| 2 | Check inventory for Product P102 and identify any pending work orders that may be affected. | Two tools: **inventory_status** then **work_order_lookup**, then an analysis step.<br>P102 (Conveyor Roller Bearing): **40** available against a reorder level of **60**, so **Below Reorder Level**.<br>Pending work order linked to P102: **WO1002**. |
| 3 | Check shipment SH1001, review the associated vendor's performance and identify delivery risks. | Three steps: **shipment_tracking**, then **vendor_performance**, then an analysis step.<br>SH1001 is **Delayed** (expected 2026-11-26). Its vendor is **V101 Apex Industrial Supplies**: **71.5%** on-time delivery, rating **Needs Improvement**.<br>Note: the vendor step may list all four vendors. This is a known limitation (Section 13). |
| 4 | Retrieve the current operational KPIs and identify the areas that require management attention. | Two steps: **operations_kpi_retrieval** (all five KPIs), then an analysis step.<br>All five KPIs are **below target**. The largest gap is **Work Order Completion Rate**: 81.0% against 90.0%, a gap of -9.0. |
| 5 | Follow-up chain (type each line, pressing Enter after each):<br>a) Check inventory for Product P102.<br>b) Is it below the reorder level?<br>c) What action should we take? | a) Shows P102 inventory, as in Scenario 2.<br>b) Answers **yes**: 40 against 60. No new lookup is needed, because the planner remembers P102.<br>c) Recommends replenishing P102 and monitoring stock until it is above 60. |

**Extra check - conversation reset.** Choose menu option **4**, then option **1**. Type **Is it below the reorder level?** The planner should ask which product you mean, because its memory was cleared.

> **TIP** Tick each scenario off as you go. For each one, check the STEP 2 results and confirm the answer uses the same IDs.

## 10. How the program checks its work

The program does not trust the AI blindly. It checks three things at three points.

#### Check 1 - Plan validation (before any tool runs)

- The plan has no more than **5 tasks**.
- Task numbers run **1, 2, 3** in order, and the execution order matches them.
- Every tool is one of the **five approved tools**, or `none` for an analysis step. Any other name is rejected.
- Every input belongs to the chosen tool, and is text.
- Every task has a description.

#### Check 2 - Tool validation (just before each tool runs)

- The tool is approved and the inputs match its schema.
- The tools only read data. They cannot change orders, stock or shipments.
- A missing record returns a clear message, such as `No matching records`. It does not crash the program.

#### Check 3 - Response validation (before the answer is shown)

- All four sections are present, and the summary and recommended actions are not empty.
- If any task found nothing or failed, the answer must say so under **Information that could not be retrieved**.
- Every ID in the answer (WO, P, SH or V followed by digits) must appear in your question, the earlier results or the tool results. An ID that does not appear is flagged as a warning.

> **TIP** If the program prints a validation WARNING, read the answer with care and check the numbers in menu option 3.

## 11. Tools and sample data

#### The five tools (all read-only)

| Tool | What it does | Exact lookup input | Search input | Examples |
| --- | --- | --- | --- | --- |
| work_order_lookup | Finds work orders by ID, linked product or status. | work_order_id, product_id | status | WO1002; status `pending` |
| inventory_status | Shows stock, reorder level, warehouse and stock status. | product_id | status | P102; status `below reorder` |
| shipment_tracking | Shows destination, dates, status, carrier and linked vendor and product. | shipment_id | status | SH1001; status `delayed` |
| vendor_performance | Shows on-time delivery, quality score, orders and rating. | vendor_id | vendor_name | V101; name `apex` |
| operations_kpi_retrieval | Shows current value, previous value, target, gap and trend for each KPI. | (none) | kpi_name | `on-time delivery`; leave empty for all five |

Stock status rules: **Out of Stock** when available quantity is 0; **Below Reorder Level** when it is lower than the reorder level; otherwise **In Stock**.

#### The sample data

| Dataset | Records | Key links |
| --- | --- | --- |
| Work orders | WO1001 to WO1008 (8) | Each work order may link to a product (for example WO1002 to P102). |
| Inventory | P101 to P105 (5) | Product IDs used by work orders and shipments. |
| Shipments | SH1001 to SH1004 (4) | Each shipment links to a vendor and a product (SH1001 to V101 and P102). |
| Vendors | V101 to V104 (4) | V101 Apex Industrial Supplies; V102 Northwind Components; V103 Summit Fasteners Co; V104 Delta Electrical Parts. |
| Operations KPIs | 5 KPIs | Order Fulfilment Rate, Inventory Accuracy, On-Time Delivery, Work Order Completion Rate, Operational Efficiency. |

The datasets are fictional and stored inside planner_agent.py. Option 3 in the menu shows them in full.

## 12. Troubleshooting

Find the message or symptom in the first column. Try the fix in the last column, in order.

| # | What you see | Likely cause | What to do |
| --- | --- | --- | --- |
| 1 | `'python' is not recognized` | Python is not on the PATH in this terminal. | Type `py --version`. If it works, use `py` in place of `python` in every command, for example `py planner_agent.py`. Otherwise ask your trainer. |
| 2 | `No module named ...` (for example `dotenv` or `langchain_core`) | The packages were not installed. | Go to the project folder and run the Step 3 command again: `python -m pip install -r requirements.txt`. |
| 3 | `WARNING: OPENAI_API_KEY is not set` | The .env file is missing, misnamed (.env.txt) or still has the placeholder. | Repeat Step 5. Check the file name, and check that the key line has your key. |
| 4 | `Invalid API key` | The key was mistyped, has spaces or quotation marks, or was revoked. | Copy the key again into .env. If it still fails, ask your trainer for a new key. |
| 5 | `OpenAI could not find the requested resource` and a mention of OPENAI_MODEL | The model name is wrong or not available to your key. | Set `OPENAI_MODEL=gpt-5.4` in .env, or the model your trainer names. |
| 6 | `Network problem: could not reach the OpenAI API` | No internet connection, or a firewall or VPN is blocking OpenAI. | Check your connection, then ask the same question again. Ask your trainer if it persists. |
| 7 | `OpenAI rate limit or quota reached` | Too many requests, or the usage limit for the key has been reached. | Wait a minute and try again. Your trainer can check the usage limits. |
| 8 | `The request to OpenAI timed out` | A slow connection. | Ask the question again. |
| 9 | `Plan rejected by the validator` and then `NO tools were run` | The planner could not produce a valid plan after three tries. | Rephrase the question and include an exact ID, such as WO1002, P102, SH1001 or V101. |
| 10 | `Response validation: WARNING` | The answer mentions an ID that the tools did not return. | Read the answer carefully. Check the facts in menu option 3, or ask the question again. |
| 11 | `Execution: No matching records` | The search found nothing. This is normal for an unknown ID. | Check the spelling of the ID. Use option 3 to see which IDs exist. |
| 12 | `Execution: Failed` | A tool raised an error. | Note the message shown, ask the question again, and tell your trainer if it repeats. |
| 13 | The answer ignores an earlier question | Option 4 was used, or the program was restarted. Memory is cleared in both cases. | Ask the question again with the product or ID included. |
| 14 | Odd characters such as a diamond or question mark in the text | The terminal cannot display one special character. | Cosmetic only. The data and answer are not affected. |
| 15 | The window closes straight away | The file was double-clicked instead of run from PowerShell. | Open PowerShell in the project folder (Section 5, Step 1) and run the command there. |

## 13. Security, limitations and trainer checklist

#### Security

- Never share your **.env** file, and never paste your key into a chat, email, screenshot or document.
- Never put a real key into **.env.example**. That file is the template that other people receive.
- If your key is ever exposed, sign in to your OpenAI account, **revoke** the key and create a new one. Then update your .env file.
- The program never prints your key. Each planner question makes several calls to OpenAI, which use your account's usage.

#### Known limitations

- **Plans are written before any tool runs.** A later task cannot use what an earlier task found. In Scenario 3, the vendor step may return all four vendors. The answer still identifies V101 from the shipment record.
- **Answers come from the AI model.** The program checks structure and IDs. It does not check every number, so compare important figures with menu option 3.
- **The data is sample data.** The program does not connect to any real ERP, warehouse or shipping system.
- **Memory lasts only while the program runs.** Exit or option 4 clears it.

#### Trainer checklist before sharing the folder

1. Open **.env.example**. The key line must read `OPENAI_API_KEY=your_api_key_here`. Never leave a real key in this file.
2. Delete any **.env** file from the folder before you share it, so that no one receives your key.
3. If a real key was ever placed in .env.example, revoke it in the OpenAI account and create a new one.
4. Run `python planner_agent.py` once and check the five scenarios in Section 9.

## 14. Quick reference

| Task | What to type in PowerShell (inside the project folder) |
| --- | --- |
| Open a terminal in the folder | In File Explorer's address bar, type `powershell` and press Enter |
| Check Python | `python --version` |
| Install packages (once) | `python -m pip install -r requirements.txt` |
| Create the settings file (once) | `copy .env.example .env` |
| Add your key | `notepad .env`, then replace `your_api_key_here` and save |
| Run the program | `python planner_agent.py` |
| Ask a planner question | Choose `1`, type the question, press Enter. Empty line returns to the menu. |
| Show the tools | Choose `2` in the menu |
| Show the sample data | Choose `3` in the menu |
| Clear the memory | Choose `4` in the menu |
| Exit | Choose `5` in the menu |
