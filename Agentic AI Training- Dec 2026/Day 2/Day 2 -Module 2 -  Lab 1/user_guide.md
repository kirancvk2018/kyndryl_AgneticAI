# Operations React Agent

**User Guide**

Module 2, Lab 1: Building a ReAct Agent for Operations Management using LangChain and the OpenAI Responses API

Version 1.1 | 3 December 2026

Step-by-step instructions to set up, run and use the agent on a Windows laptop.

# What is in this guide

- About this guide
- 1. What the agent does
- 2. Before you start
- 3. The project files
- 4. Setup (Steps 1 to 5)
- 5. Run the agent (Steps 6 to 8)
- 6. Using the agent well
- 7. Classroom demonstration scenarios
- 8. Reading the output
- 9. Menu options 2 and 3
- 10. Troubleshooting
- 11. Rules, limits and what to expect
- 12. Security and good habits
- Appendix A. Tool reference
- Appendix B. Sample data reference
- Appendix C. Glossary

# About this guide

This guide explains, step by step, how to set up, run and use the **Operations React Agent**. The agent is a small program that answers operations questions about work orders, inventory, resource allocation, operational KPIs and vendor performance. It finds each answer by running one or more read-only tools, and it shows every step on screen.

You do not need to be a programmer to follow this guide. You will type a few commands into a terminal window, then type questions in plain English.

## How to use this guide

- Follow the steps in order. Each step tells you what to type and what you should see.
- Shaded command boxes contain text to type exactly as shown.
- Colored boxes give tips, cautions and what the screen should show.
- If something goes wrong, go straight to Section 10 (Troubleshooting).

| Part of the lab | Approximate time |
| --- | --- |
| Setup (Sections 2 to 5, Steps 1 to 8) | About 20 minutes the first time |
| Classroom demonstration (Section 7) | About 15 to 20 minutes |

## What changed in version 1.1

| Area | What changed |
| --- | --- |
| Question handling | The agent now uses the OpenAI Responses API's native tool calling. The steps on screen are the same: REASON, ACT, OBSERVE, STATUS and FINAL RESPONSE. |
| Follow-up questions | Follow-ups rely on the conversation that OpenAI keeps. The program no longer adds its own memory text. The answers are the same as before. |
| Input checks | A tool name or input name that does not exist is rejected and not run. An input with the wrong type is reported as an error, and the agent explains it. |
| Messages | The troubleshooting section now lists the messages for requests that cannot finish, and for rejected and error results. The five-call limit is unchanged. |
| Program | The program code is shorter: one ReAct loop and fewer helper functions. The menu, the five tools and the sample data are unchanged. |
| Setup | No change. The setup steps, the packages and the .env file are the same. |

# 1. What the agent does

## The ReAct idea in plain words

ReAct stands for **Reasoning and Acting**. Instead of answering from memory, the agent works through a loop:

1. **Reason:** it reads your question and decides what information it needs.
2. **Act:** it chooses one tool (a lookup) and runs it.
3. **Observe:** it reads the real data the tool returned.
4. **Reason again:** it decides whether it has enough information. If not, it goes back to Act with another tool.
5. **Respond:** when it has enough information, it writes the final answer.

The agent can use several tools for one question. It can also use what it found in earlier questions of the same conversation.

In technical terms, the program uses the OpenAI Responses API's native tool calling. The model asks for a tool, the program runs it and returns the real result, and the model then decides whether it needs another tool or can answer. The program runs only the five approved tools.

## A worked example

Question: **Check inventory for Product P102 and identify whether any pending work orders could be affected.**

| Stage | What happens |
| --- | --- |
| Reason | Needs the stock position of P102 and the open work orders that use it. |
| Act | Runs the inventory tool with product_id P102. |
| Observe | Available quantity 35, reorder level 50, status Below reorder level. |
| Reason again | Needs the open work orders that need P102. |
| Act | Runs the work order tool with product_id P102 and open_only true. |
| Observe | WO1002 is In Progress and needs 40 units. |
| Respond | P102 is 15 units below its reorder level. WO1002 needs 40 units, so it is 5 units short. |

## What the agent can and cannot do

| The agent can | The agent cannot |
| --- | --- |
| Look up work orders, inventory, resource allocation, KPIs and vendor performance | Change, create, approve or delete any record. All tools are read-only. |
| Use several tools to answer one question | Connect to live company systems. It only sees the sample data in the program. |
| Remember earlier questions in the same conversation | Search the internet. |
| Say clearly when a record or data is missing | Give an answer when the sample data does not contain the information. |

# 2. Before you start

Check each item before you begin.

| Item | What you need | Checked |
| --- | --- | --- |
| Windows laptop | Windows 10 or Windows 11. | [ ] |
| Python | Already installed on your laptop. This lab was built and tested with Python 3.10.11. Any Python 3.10.x is expected to work. | [ ] |
| Project folder | The folder named operations-react-agent, containing react_operations_agent.py, requirements.txt and .env.example. | [ ] |
| OpenAI API key | A secret key from your OpenAI account, with usage available. Your trainer may provide one. | [ ] |
| Internet access | Needed for every question, because the agent calls OpenAI. | [ ] |
| A terminal | Command Prompt or PowerShell (both come with Windows). The terminal in VS Code also works. | [ ] |

> **Important:** Do not create a new Python environment. Do not create a virtual environment (venv, .venv or conda) and do not install another Python version. The lab uses the Python that is already on your laptop.

# 3. The project files

The operations-react-agent folder should contain these files:

| File | What it is | What you do with it |
| --- | --- | --- |
| react_operations_agent.py | The whole application: sample data, the five tools, the agent loop and the menu. | Run it. You do not need to edit it. |
| requirements.txt | The list of Python packages the application needs. | Install from it once (Step 3). |
| .env.example | A template for your settings. | Read only. It must keep the placeholder your_api_key_here. |
| .env | Your private settings, including your API key. | Create it in Step 5 and paste your key into it. Never share it. |

# 4. Setup (Steps 1 to 5)

Complete these steps once. You do not need to repeat them for each question.

## Step 1: Open a terminal in the project folder

**Method A (simplest):**

1. Open File Explorer and go to the operations-react-agent folder.
2. Click the address bar at the top, type cmd and press Enter. A Command Prompt opens inside the folder.

**Method B:** open any terminal and type the change-folder command. Replace the example path with the folder where you saved the project:

```text
cd "D:\Kiran\kyndryl Aug 1 Session - Copy\Agnetic AI - Dec 26\Day 2 -Module 2 -  Lab 1\operations-react-agent"
```

> **Tip:** Keep the quotation marks. The path contains spaces, and the quotation marks stop Windows from splitting it into several parts.

> **You should see:** The line in the terminal ends with the project folder name, for example:
>
> `D:\...\operations-react-agent>`

## Step 2: Check that Python is available

Type this and press Enter:

```text
python --version
```

> **You should see:** A line such as `Python 3.10.11`. Any Python 3.10.x line is fine.

Optional: to confirm which Python is used, type the following. The path should point to your Python installation, not to the project folder.

```text
python -c "import sys; print(sys.executable)"
```

> **Caution:** If you see `'python' is not recognized`, go to Section 10 (Troubleshooting) before continuing.

## Step 3: Check pip and install the packages

pip is the installer for Python packages. Type these two commands, one after the other:

```text
python -m pip --version
python -m pip install -r requirements.txt
```

> **You should see:** Either lines that say `Requirement already satisfied` (the packages are already installed, which is fine),
>
> or lines that say `Successfully installed ...`.
>
> A `[notice]` line about a new pip version can be ignored.

> **Caution:** Use exactly this command. Do not run `pip install --upgrade` and do not install packages one by one. Changing packages can break the lab.

## Step 4: Get your OpenAI API key

The API key lets the agent use OpenAI's language model. Your trainer may give you one. If you create your own:

1. Sign in to your OpenAI account on the OpenAI platform website.
2. Open the page for API keys. It is listed in the platform's account or settings menu.
3. Choose to create a new secret key. Give it a name such as Lab 1.
4. Copy the key straight away. OpenAI shows the full key only once.

> **Caution:** Treat the key like a password. Do not put it in an email, a chat, a screenshot or a shared document. The names of menu items on the OpenAI website can change over time. Look for the API keys page.

## Step 5: Create your .env file and add your key

Make a private copy of the template and name the copy `.env`. Type one of these commands in the project folder:

In PowerShell:

```text
Copy-Item .env.example .env
```

In Command Prompt:

```text
copy .env.example .env
```

Open the new file in Notepad:

```text
notepad .env
```

Find the line that starts with `OPENAI_API_KEY=`. Replace `your_api_key_here` with your key. Use no spaces and no quotation marks. The finished file looks like this (the key below is only an example):

```text
OPENAI_API_KEY=sk-paste-your-own-key-here
OPENAI_MODEL=gpt-5.4
```

Leave `OPENAI_MODEL=gpt-5.4` as it is, unless your trainer tells you otherwise. Then choose File > Save and close Notepad.

> **Caution:** In Notepad's Save dialog, set **Save as type** to **All Files** so the file is saved as `.env`. If it was saved as `.env.txt`, rename it to `.env` in File Explorer.

> **Important:** Never paste your real key into `.env.example`. That file is a template that is shared with others. Your key belongs only in `.env`.

> **You should see:** Type `dir .env` in the project folder. The `.env` file is listed. If it is not listed, repeat Step 5.

# 5. Run the agent (Steps 6 to 8)

## Step 6: Start the application

Type this and press Enter:

```text
python react_operations_agent.py
```

The screen first shows the Python environment details:

```text
PYTHON ENVIRONMENT
  Python version : 3.10.11
  Executable     : C:\...\python.exe
  Virtual env    : no (using the installed Python)
  pip available  : yes
  openai         : (version number)
  python-dotenv  : (version number)
  langchain      : (version number)
  API key loaded : yes
  Model          : gpt-5.4
```

> **Caution:** If it says `API key loaded : no`, go back to Step 5 and check the `.env` file. The API key line must not still say `your_api_key_here`.

Then the main menu appears:

```text
==================================================
           OPERATIONS REACT AGENT
        Powered by OpenAI + LangChain
==================================================
1. Start ReAct Agent
2. View Available Tools
3. View Sample Operational Data
4. Start New Conversation
5. Exit

Select an option:
```

Type the number of your choice and press Enter. The menu options are explained in the table below.

| Option | What it does |
| --- | --- |
| 1 Start ReAct Agent | Opens the chat. Type your questions here. |
| 2 View Available Tools | Lists the five tools, what each one is for, and its inputs (Section 9). |
| 3 View Sample Operational Data | Prints the sample data the agent works with (Section 9). |
| 4 Start New Conversation | Clears the agent's memory so the next question starts fresh. |
| 5 Exit | Closes the application. |

## Step 7: Ask your first question

1. Type `1` and press Enter. The screen shows `Agent ready` and a `You:` prompt.
2. Type `Check the status of work order WO1002.` and press Enter.
3. Watch the steps appear on screen (see Section 8 for what each label means).

> **You should see:** The final answer says that work order WO1002 is **In Progress**, with High priority, assigned to Maintenance Team B, due on 2026-12-03, and linked to product P102 (required quantity 40).
>
> After the answer, the `You:` prompt appears again, ready for your next question.

## Step 8: Ask follow-up questions, then end the session

1. Ask a follow-up in the same conversation. For example, type `Check inventory for Product P102.` and then `Is it below the reorder level?` The agent understands that `it` means P102.
2. To start a fresh conversation, type `new` at the `You:` prompt. The agent forgets the earlier questions.
3. To return to the main menu, type `back`.
4. At the main menu, type `5` and press Enter to exit.

> **Tip:** You can also press Ctrl+C at any time to stop the program. Nothing needs to be saved.

# 6. Using the agent well

- **Ask one clear question at a time.** Several questions in one line make the answer harder to follow.
- **Use IDs when you have them.** They make the agent's search exact: work orders WO1001 to WO1006, products P101 to P105, resources R201 to R206, vendors V101 to V104.
- **Follow-up questions work inside one conversation.** When you change the subject, type `new` first.
- **Ask for recommendations when you want them.** For example, add "and recommend the next steps" to a question.
- **Expect answers that cite the data.** The agent quotes IDs and numbers from the tool results. If it says a record was not found, check the ID against the lists above.
- **Be patient.** A question can take a few seconds or up to a minute, depending on how many tools it uses.

# 7. Classroom demonstration scenarios

Type each question at the `You:` prompt. Type `new` before scenarios 2 to 6 so that each one starts fresh. Scenario 5 is one conversation with four questions, so do **not** type `new` between those four questions.

| # | Type this | What the agent does | A correct answer contains |
| --- | --- | --- | --- |
| 1 | Check the status of work order WO1002. | Uses the work order tool once. | In Progress; High priority; Maintenance Team B; due 2026-12-03. |
| 2 | Check inventory for Product P102 and identify whether any pending work orders could be affected. | Uses the inventory tool, then the work order tool. | 35 available against a reorder level of 50 (15 below). WO1002 needs 40, so it is 5 units short. |
| 3 | Check work order WO1002 and determine whether sufficient resources are available to complete it. | Uses the work order tool, then the resource tool. | R202 Bearing Press Tool Kit has 24 hours free. R203 Maintenance Crew B is at 97.5% with 2 hours free, so labor is the limiting factor. |
| 4 | Review the operational KPIs and vendor performance to identify potential operational risks. | Uses the KPI tool and the vendor tool. | All five KPIs are below target; the largest gap is Work Order Completion Rate (81.0% against 85.0%). V104 is rated Poor (overall 66.0) and V102 is rated Fair (76.8). |
| 5 | Four questions in one conversation:<br>1. Check inventory for Product P102.<br>2. Is it below the reorder level?<br>3. What is the impact on pending work orders?<br>4. Do we have enough resources to handle them? | Uses the inventory tool, then the work order tool, then the resource tool. Question 2 is answered from the conversation so far, with no new tool call. | 1: 35 available against 50. 2: Yes, 15 units below. 3: WO1002 needs 40, so it is 5 units short. 4: R202 has 24 hours free; R203 has 2 hours free. |
| 6 | Investigate the operational risk associated with work order WO1002 and recommend the next steps. | Chooses its own tools. In a test run it used the work order, resource and inventory tools. | The 5-unit shortage of P102 and the nearly full crew R203. Recommendations to resolve the shortage and rebalance labor. States what it could not confirm, such as lead times. |

> **Tip:** Scenario 6 does not follow a fixed sequence. The agent may use different tools from the ones listed. That is expected. What matters is that its numbers match the data in Appendix B.

# 8. Reading the output

While the agent works, the screen shows each step in order. These are the labels you will see:

| Label on screen | What it means |
| --- | --- |
| USER REQUEST | The question the agent is working on. |
| REACT CYCLE n | One loop of the agent. Cycle 1 usually starts with a tool; the last cycle writes the answer. |
| REASON | What the agent decided next. It may write one short sentence explaining why it needs a tool. |
| ACT [x/5] | The tool it chose and the exact input it used. x/5 counts the tool calls for this question. |
| OBSERVE | The real data the tool returned. The final answer must be based on this data. |
| STATUS: CONTINUING | The agent needs more information and will run another cycle. |
| STATUS: COMPLETING | The agent has enough information and is writing the answer. |
| STATUS: TOOL LIMIT REACHED | The agent has used its five tool calls. It stops and answers with what it has. |
| FINAL RESPONSE | The answer. Compare it with the OBSERVE data shown above it. |
| NOTICE | Important information about the answer, for example that the tool limit was reached. This is not an error. |
| REJECTED | The agent asked for a tool that does not exist, sent input that is not valid JSON, or used an input name the tool does not have. Nothing was run. |
| "status": "error" | The input had the wrong type (for example text where a true or false value was expected), or the tool failed. The OBSERVE output shows the reason, and the agent explains it. |
| [ERROR] | Something failed. The message says what to check. The program keeps running. |

A shortened example of the screen (the JSON in OBSERVE is cut down with `...`):

```text
REACT CYCLE 1
REASON : I'll look up WO1002 to get its current status and details.
ACT [1/5] : work_order_lookup  input={"work_order_id": "WO1002"}
OBSERVE: actual tool output:
    {
      "status": "success",
      "records": [ { "work_order_id": "WO1002", "current_status": "In Progress", ... } ]
    }
STATUS : CONTINUING - observations sent back to the model (1 of 5 tool calls used).

REACT CYCLE 2
REASON : The model has enough information to answer.
STATUS : COMPLETING - generating the final response.

FINAL RESPONSE
Work order WO1002 is In Progress. ...
```

# 9. Menu options 2 and 3

## Option 2: View Available Tools

Lists the five tools with a one-line purpose and the inputs each tool accepts. Every input is optional: leave it empty to list all records. Use the input names exactly as shown. Appendix A explains each tool in more detail.

## Option 3: View Sample Operational Data

Prints the sample data that the agent searches. It is useful for checking answers. Appendix B shows the same data in full.

# 10. Troubleshooting

Find what you see in the first column. Try the fix in the last column. If the problem continues, tell your trainer the exact message.

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `'python' is not recognized as an internal or external command` | Python is not on the Windows PATH, or the terminal was opened before Python was set up. | Close the terminal and open a new one, then try again. If it still fails, ask your trainer. Do not install another Python. |
| `No module named 'dotenv'` or `No module named 'langchain'` | The packages are not installed. | Go to the project folder and repeat Step 3: `python -m pip install -r requirements.txt`. |
| `API key loaded : no` on the startup screen | The `.env` file is missing, is in a different folder, has the wrong name, or still has the placeholder. | Check that the file is named exactly `.env` in the operations-react-agent folder, and that the key line has your key in it (Step 5). |
| `[ERROR] Invalid API key` | The key was copied incorrectly, has extra spaces or quotation marks, or has been revoked. | Copy a valid key into the `OPENAI_API_KEY=` line of `.env`, with no spaces or quotation marks. Restart the program. |
| `[ERROR] OpenAI could not find model ...` | The `OPENAI_MODEL` value in `.env` is wrong, or the saved conversation step is no longer available. | Set `OPENAI_MODEL=gpt-5.4`, or the value your trainer gives you, and restart the program. If the message continues, type `new` to start a fresh conversation. |
| `[ERROR] Network connection problem` | No internet connection, or a firewall, proxy or VPN is blocking OpenAI. | Check your connection and try again. If you use a VPN or company proxy, ask your trainer. |
| `[ERROR] Rate limit or quota reached` | Too many requests in a short time, or the OpenAI account has no remaining usage. | Wait a minute and try again. If it continues, check the usage and billing settings of the account. |
| `[ERROR] OpenAI rejected the request: ...` | The request was refused. The message after the colon gives the reason. | Read the message. Usually the model name in `.env` needs correcting. |
| `[ERROR] No OpenAI API key is configured` | Option 1 was chosen without a valid key. | Complete Step 5, then start the program again. |
| `Invalid option. Please enter a number from 1 to 5.` | A letter or a number outside the menu was typed. | Type 1, 2, 3, 4 or 5 and press Enter. |
| The answer says a work order, product, resource or vendor was not found | The ID is wrong or does not exist in the sample data. | Check the ID against Appendix B. Valid IDs are listed in the message as well. |
| `REJECTED 'tool' - unknown input(s)` | The model used an input name that the tool does not have. The tool was not run. | Ask the question again. Use the IDs listed in Appendix B and the input names shown in Appendix A. |
| `"status": "error"` on screen | An input had the wrong type, for example text where true or false was expected, or the tool failed. | Ask the question again. If the same error keeps appearing, tell your trainer the exact question. |
| `NOTICE: ... limit of 5 tool call(s)` | The question needed more than five tool calls. | This is not an error. Ask a narrower question, or split the question into two. |
| `[ERROR] The model kept asking for tools after the limit` | The model asked for another tool after the five-call limit. This is rare. | Ask a narrower question, or split it into two questions. |
| `[ERROR] The request did not finish within the allowed number of steps` | The question needed more steps than one request allows. | Ask a narrower question, or split it into two questions. |
| Garbled or odd characters on screen | The terminal does not show some characters. | Use Windows Terminal or the VS Code terminal, or ask your trainer. |
| The `.env` file was saved as `.env.txt` | Notepad added the `.txt` extension. | In File Explorer, enable View > Show > File name extensions. Rename the file to `.env`. |

# 11. Rules, limits and what to expect

- **Read-only.** The agent can look up data but cannot change, create or approve any record.
- **Sample data.** All answers come from the sample data in the program. It is a fixed snapshot dated 2026-11-29. Overdue flags are judged against that date, not against today's date.
- **Tool limit.** One question can use at most five tool calls. If the agent reaches the limit, it says so and answers from what it has found.
- **Memory.** The agent remembers the current conversation: your questions, the tool results and its answers. OpenAI keeps this record for the conversation, so you do not need to repeat earlier questions. Typing `new` or restarting the program clears it. If a question ends with an error, the next question continues from the last answer that completed.
- **Wording may vary.** Answers can differ slightly in wording, and scenario 6 can use different tools. The numbers must match the sample data.
- **Usage costs.** Each question makes calls to OpenAI, which can use a small amount of your account's usage. Keep questions focused.
- **No live systems.** The agent does not connect to real warehouses, ERP systems or suppliers.

# 12. Security and good habits

- **Your key is private.** Keep it only in `.env`. Anyone with your key can use your OpenAI account.
- **Keep** **`.env.example`** **as a placeholder.** That file must contain only `OPENAI_API_KEY=your_api_key_here`. Check it before you share the folder or save it to a shared drive.
- **If a real key was ever put in** **`.env.example`****, or was shared, revoke it** in your OpenAI account and create a new key. Then update only your `.env` file.
- **Do not upload** **`.env`** **to any shared location** such as a shared drive, email or a code repository.
- **Use the** **`.env`** **file only from the project folder.** The program reads it from that folder.

# Appendix A. Tool reference

The agent has five read-only tools. The language model chooses which tool to use from the descriptions below. All inputs are optional: leave an input empty to get all records. Input names must match the ones shown.

| Tool | What it answers | Inputs (examples) | Example question |
| --- | --- | --- | --- |
| work_order_lookup | Description, assigned team, priority, current status, due date and overdue flag, linked product and required quantity. | work_order_id (WO1002), product_id (P102), open_only (true or false) | Find the status of work order WO1002. |
| inventory_status | Available quantity, reorder level, units below reorder level, warehouse location and stock status. | product_id (P102) | Check the stock availability of Product P102. |
| resource_allocation_summary | Crew or equipment type, assigned work orders, capacity, allocated hours, available hours, utilization and status. | resource_id (R203), work_order_id (WO1002) | Check the resource allocation for work order WO1002. |
| operations_kpi_retrieval | Five operational KPIs with value, target, gap to target and status. | kpi_name ("operational efficiency", "on-time delivery", or "all") | What is the current operational efficiency? |
| vendor_performance_query | Delivery performance, quality score, total orders, supplied products, overall score and rating. | vendor_id (V101) | Show the performance of vendor V101. |

# Appendix B. Sample data reference

These tables are the complete sample data, taken directly from the program. Use them to check the agent's answers. Overdue means the work order is not completed and its due date is before 2026-11-29.

## Work orders

| ID | Description | Team | Priority | Status | Due date | Product | Qty |
| --- | --- | --- | --- | --- | --- | --- | --- |
| WO1001 | Replace hydraulic seals on Press 3 | Maintenance Team A | High | Completed | 2026-11-20 | P101 | 10 |
| WO1002 | Replace worn bearings on Conveyor Line 2 | Maintenance Team B | High | In Progress | 2026-12-03 | P102 | 40 |
| WO1003 | Replace worn belt section on Line 1 | Maintenance Team B | Medium | Pending | 2026-12-10 | P104 | 2 |
| WO1004 | Replace control relay on Packaging Line 4 | Electrical Team | High | On Hold - Awaiting Parts | 2026-11-25 (overdue) | P103 | 6 |
| WO1005 | Quarterly lubrication service for Gearbox G7 | Maintenance Team A | Low | Scheduled | 2026-12-15 | P105 | 8 |
| WO1006 | Emergency repair of Compressor C2 | Mechanical Team | Critical | In Progress | 2026-11-30 | none | 0 |

## Products (inventory)

| ID | Product | Available | Reorder level | Stock status | Warehouse location |
| --- | --- | --- | --- | --- | --- |
| P101 | Hydraulic Seal Kit | 120 | 40 | In stock | Warehouse North - Bay A1 |
| P102 | Industrial Bearing 6204 | 35 | 50 | Below reorder level | Warehouse North - Bay B2 |
| P103 | 24V Control Relay | 0 | 15 | Out of stock | Warehouse South - Bay C1 |
| P104 | Conveyor Belt Section | 18 | 10 | In stock | Warehouse South - Bay D3 |
| P105 | Gearbox Lubricant LX-5 | 60 | 25 | In stock | Warehouse North - Bay A4 |

## Resources (allocation)

| ID | Resource | Type | Assigned work orders | Allocated | Utilization | Status |
| --- | --- | --- | --- | --- | --- | --- |
| R201 | Maintenance Crew A | Labor | WO1001, WO1005 | 72 of 80 h | 90.0% | Near capacity |
| R202 | Bearing Press Tool Kit | Equipment | WO1002 | 16 of 40 h | 40.0% | Available |
| R203 | Maintenance Crew B | Labor | WO1002, WO1003 | 78 of 80 h | 97.5% | Near capacity |
| R204 | Mobile Crane Unit | Equipment | WO1006 | 40 of 40 h | 100.0% | Fully allocated |
| R205 | Electrical Technician Pool | Labor | WO1004 | 30 of 80 h | 37.5% | Available |
| R206 | Hydraulic Test Rig | Equipment | WO1001 | 0 of 40 h | 0.0% | Available |

## Vendors

| ID | Vendor | Delivery | Quality | Orders | Overall | Rating | Supplies |
| --- | --- | --- | --- | --- | --- | --- | --- |
| V101 | Nordic Bearings Ltd | 91.5% | 94.0 | 128 | 92.8 | Excellent | P102 |
| V102 | Apex Electrical Supply | 68.5% | 85.0 | 64 | 76.8 | Fair | P103 |
| V103 | Hydraulic Sealing Co | 97.0% | 96.5 | 210 | 96.8 | Excellent | P101 |
| V104 | Metro Conveyor Components | 58.0% | 74.0 | 22 | 66.0 | Poor | P104 |

## Operational KPIs

| KPI | Value | Target | Gap (points) | Status |
| --- | --- | --- | --- | --- |
| Order Fulfilment Rate | 93.2% | 95.0% | -1.8 | Below target |
| Inventory Accuracy | 97.8% | 98.0% | -0.2 | Below target |
| On-Time Delivery | 88.4% | 92.0% | -3.6 | Below target |
| Work Order Completion Rate | 81.0% | 85.0% | -4.0 | Below target |
| Operational Efficiency | 82.7% | 85.0% | -2.3 | Below target |

Overall vendor score = average of delivery performance and quality score. Rating scale: Excellent 90 or more; Good 80 to 89.9; Fair 70 to 79.9; Poor below 70. Stock status: Out of stock when quantity is 0; Below reorder level when quantity is below the reorder level; otherwise In stock. Resource status: Fully allocated at 100% utilization; Near capacity at 90% or more; otherwise Available.

# Appendix C. Glossary

| Term | Meaning |
| --- | --- |
| API key | A secret code that lets the program use your OpenAI account. Keep it private. |
| Command Prompt, PowerShell | Windows programs where you type commands. Both are used in this guide. |
| Conversation memory | The record of the current conversation, kept by OpenAI, so follow-up questions can refer to earlier answers. Typing `new` clears it. |
| Terminal | A window where you type commands and read the program's output. |
| .env file | A private settings file in the project folder. It holds your API key and model name. |
| gpt-5.4 | The OpenAI model used by default. It is set in `.env` as OPENAI_MODEL. |
| Tool | A small, pre-written lookup that the agent can run to fetch data, for example work_order_lookup. |
| ReAct | Reasoning and Acting: the loop of reason, act, observe and respond that the agent follows. |
| Responses API | The OpenAI service the agent uses to reason, choose tools and write answers. |
| pip | The installer that adds Python packages. Used once in Step 3. |
| Read-only | The tools can read data but cannot change it. |
| Reorder level | The stock quantity at which more stock should be ordered. |
| Utilization | The share of a resource's capacity that is already allocated, shown as a percentage. |
| Snapshot date | The fixed date of the sample data (2026-11-29). Overdue checks use this date. |
| Virtual environment | A separate Python setup. This lab does not use one, by design. |
