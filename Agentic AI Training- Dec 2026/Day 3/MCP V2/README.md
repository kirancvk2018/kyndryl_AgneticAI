# GlobalTech Enterprise Operations Assistant – User Guide

This guide explains how to set up and use the assistant from a terminal on a Windows laptop. Follow the steps in order. No programming is needed.

All companies, employees, tickets and figures in this application are fictional sample data.

## 1. What the assistant does

GlobalTech Services is a fictional company. From the terminal you can:

- Look up an **employee**.
- **Raise an IT support ticket** and check its progress.
- **Request a purchase** and see whether it is approved or waiting.
- Get a **department report**.
- Search the **internal knowledge** articles.
- Ask any of these in plain English with the **AI Assistant**.

Every answer comes from the operations server. The server starts by itself when you run a command and stops when the command ends.

## 2. What you need

- A Windows 10 or Windows 11 laptop.
- Python 3.10 or newer (Section 3 shows how to check and install it).
- An internet connection for the first setup only, so the required packages can download.
- No paid software and no account. An OpenAI key is optional (Section 6).

## 3. Step 1: Check that Python is installed

1. Press the **Windows key**, type **PowerShell** and press **Enter**.
2. Type the following and press **Enter**:

```
python --version
```

3. Check the result:
   - If it shows **Python 3.10** or higher, go to Step 2 (Section 4).
   - If it shows an error, or a version lower than 3.10, install Python as described below.

**To install Python:**

1. Open https://www.python.org/downloads/ in your browser and download the latest Python 3 installer.
2. Run the installer.
3. **Important:** on the first screen, tick **Add python.exe to PATH**.
4. Click **Install Now** and wait for it to finish.
5. Close PowerShell, open it again and check with `python --version`.

Do not install a second copy of Python if one already works.

## 4. Step 2: Set up the project

1. Open PowerShell in the project folder. The easy way: open the folder **enterprise_operations_assistant** in File Explorer, click the address bar, type `powershell` and press **Enter**.
2. **First time only:** install the required packages. This can take a few minutes:

```
python -m pip install -r requirements.txt
```

3. Check that the six tools are available. You should see six lines, one per tool:

```
python assistant.py tools
```

## 5. Step 3: Use the assistant

There are three commands. Run them in the project folder in PowerShell.

| Command | What it does | Example |
|---|---|---|
| `python assistant.py ask "your question"` | Answers one question and stops. | `python assistant.py ask "Who is employee EMP1001?"` |
| `python assistant.py chat` | Opens a conversation. Type a question and press **Enter**. Type **exit** to stop. | `python assistant.py chat` |
| `python assistant.py tools` | Lists the six business tools the server offers. | `python assistant.py tools` |

Each command prints **AI mode** first. It shows **Keyword rules (no AI key needed)** unless an OpenAI key is set (Section 6).

**Example questions to try:**

- `python assistant.py ask "Who is employee EMP1001?"`
- `python assistant.py ask "Create an IT ticket for EMP1002. Priority high, Excel keeps crashing"`
- `python assistant.py ask "What is the status of ticket TKT1001?"`
- `python assistant.py ask "Show pending purchase requests for Finance."`
- `python assistant.py ask "Give me the Operations department report."`
- `python assistant.py ask "How do I connect to the VPN from home?"`
- `python assistant.py ask "Create purchase request for EMP1004: item=Laptop stand; quantity=2; cost=120; justification=Needed for the new desk"`

Tip: in PowerShell, keep the question inside double quotes, as in the examples.

### Rules to remember

- Employee IDs look like **EMP1001** (EMP followed by 4 digits). Sample IDs: EMP1001 to EMP1010.
- Ticket numbers look like **TKT1001** (TKT followed by 4 digits). Sample numbers: TKT1001 to TKT1010.
- Ticket descriptions and purchase reasons must be at least **10 characters**.
- Purchases of **500 GBP or less** are approved automatically. Higher amounts wait for approval.
- Ticket problem types: Hardware, Software, Network, Access/Account, Email, Other.
- Ticket urgency: Low, Medium, High, Critical.
- Departments: Finance, Operations, IT, Human Resources.

## 6. Optional: use an OpenAI key

With a key, an OpenAI model chooses the tool for each question. Without a key, the keyword rules are used. Both give the same kind of answer.

1. In the project folder, copy **.env.example** and name the copy **.env** (in Notepad, choose **Save as**, type `.env` as the name and set the file type to **All Files**).
2. Open **.env** in Notepad. After `OPENAI_API_KEY=`, type your key on the same line.
3. Save the file and keep it on your own computer. Never share it or copy it into another project.
4. Run any command again. The **AI mode** line should now say **OpenAI tool calling**.

If OpenAI cannot be reached, the assistant uses the keyword rules automatically and tells you so.

The key is never shown on screen or written to the logs. The assistant works without it.

## 7. Stop the assistant

- **ask** and **tools** stop by themselves when the answer is printed.
- **chat**: type **exit** and press **Enter**, or press **Ctrl+C**.

The operations server stops with the command. If you see "Port 8000 is already in use", another copy of the server is still running. Close the PowerShell window that started it, or open Task Manager, end the **python.exe** processes, and try again.

## 8. Reset the sample data

New tickets and purchase requests are saved to **data\runtime_store.json**. To return to the original sample data:

1. Make sure no assistant command is running.
2. Open the **data** folder inside the project folder.
3. Delete the file **runtime_store.json**.
4. Run any command again. The original data is restored automatically.

## 9. Troubleshooting

| What you see | What to do |
|---|---|
| `python` is not recognised | Install Python (Section 3). Tick **Add python.exe to PATH**. Then open PowerShell again. |
| The packages could not be installed | Check your internet connection, then run the command in Step 2, item 2 again. |
| "Cannot reach the MCP server" | Look at **logs\server_console.log** for the reason. Then run the command again. |
| "Port 8000 is already in use" | Another server is still running. See Section 7. |
| "Employee not found" or "No employee found" | Use the sample IDs EMP1001 to EMP1010. |
| "No ticket found" | Use the sample numbers TKT1001 to TKT1010, or a number you have just created. |
| "Quantity must be between 1 and 100" | Enter a whole number from 1 to 100. |
| "Must be between 10 and 500 characters" | Write at least one full sentence. |
| The answer says "OpenAI call failed" | The question was still answered by the keyword rules. Check your internet connection and key. |
| The assistant does not understand a question | Include an employee or ticket number, a department name, or a word such as report, ticket, purchase or how. |
| Numbers look wrong after testing | Reset the sample data (Section 8). |

**Where to find the log:** **logs\app.log** records each request with its time. **logs\server_console.log** holds the operations server's own messages. Neither contains an OpenAI key.

## 10. For trainers: classroom demonstration (about 15 minutes)

Run each command in the project folder and point out the answer.

1. **Tools.** `python assistant.py tools`. "The list was not typed into the program. The server offers it."
2. **Employee.** `python assistant.py ask "Who is employee EMP1001?"`. "The answer was fetched from the server."
3. **IT ticket.** `python assistant.py ask "Create an IT ticket for EMP1009. Priority high, VPN keeps timing out at home"`. Note the new ticket number. Then check it: `python assistant.py ask "What is the status of ticket TKT1003?"` to compare.
4. **Purchases.** Ask for 900 GBP for EMP1004 (waits for approval), then 120 GBP (approved automatically). Explain the 500 GBP rule.
5. **Department report.** `python assistant.py ask "Give me the Finance department report."` Point out that the pending request from step 4 is counted.
6. **Chat.** `python assistant.py chat`. Ask two or three questions one after another, then type **exit**.
7. **Mode.** Point to the **AI mode** line. Show that it says keyword rules, or OpenAI if a key is set.

## 11. What is MCP? (plain explanation)

**MCP (Model Context Protocol)** is a standard way for an application to ask a separate program to do work for it.

Think of a restaurant:

- The **assistant command** is the customer. It asks the question.
- The **MCP client** is the waiter. It takes the order and brings back the answer.
- The **MCP server** is the kitchen. It publishes a menu of what it can do (the tools) and prepares each order.
- The **business tools** are the recipes that do the real work.

**Stateless** means the kitchen does not remember earlier orders. Every order slip is complete on its own, so any order can be handled in any sequence.

## 12. Project files

| File | What it is for |
|---|---|
| assistant.py | The terminal commands: `ask`, `chat` and `tools`. It starts and stops the operations server. |
| src\mcp_server.py | The operations server: offers the six business tools. |
| src\mcp_client.py | The MCP client and the AI Assistant keyword rules. |
| src\openai_client.py | The optional OpenAI tool calling (used only when a key is set). |
| src\business_logic.py | The settings, the company rules, and the fictional company data (employees, tickets, purchases, articles). |
| test_project.py | Automated tests for the server connection, the AI Assistant and the command start-up. |
| requirements.txt | The list of packages the project needs. |
| .env.example | Template for optional settings (the OpenAI key is left blank). Copy it to .env to use it. |
| README.md | This guide. |

The folders **data** (saved changes) and **logs** (activity logs) are created automatically when you first run a command.

## 13. Optional: run the automated tests

In PowerShell, in the project folder, run:

```
python -m unittest test_project -v
```

The last lines should read **OK**. The tests start their own server on a separate port, so they do not disturb a running server. They take about 10 seconds.

## Appendix A: Sample data

**Employees**

| ID | Name | Department |
|---|---|---|
| EMP1001 | Aisha Rahman | Finance |
| EMP1002 | Marcus Lee | Finance |
| EMP1003 | Priya Nair | Operations |
| EMP1004 | Tom Becker | Operations |
| EMP1005 | Sofia Mendes | IT |
| EMP1006 | Daniel Okoro | IT |
| EMP1007 | Hannah Clarke | Human Resources |
| EMP1008 | James Walker | Human Resources |
| EMP1009 | Liam Turner | IT |
| EMP1010 | Olivia Grant | Operations |

**Tickets:** TKT1001 to TKT1010 exist. New tickets continue from TKT1011.

**Purchase requests:** PR2001 to PR2005 exist. New requests continue from PR2006.

## Appendix B: Addresses and commands

| Item | Value |
|---|---|
| Operations server (for technical use only) | http://127.0.0.1:8000/mcp |
| Ask one question | `python assistant.py ask "your question"` |
| Chat | `python assistant.py chat` (type exit to stop) |
| List the tools | `python assistant.py tools` |
