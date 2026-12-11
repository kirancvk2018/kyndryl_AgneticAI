# Operations AI Assistant: User Guide

Step-by-step setup and run instructions for the openai-operations-assistant project

Windows 10 or 11  |  Python 3.10 or newer  |  About 15 minutes for first-time setup

### What's in this guide

1. What you will build
2. Before you start
3. Project files
4. Setup: Steps 1 to 6
5. Using the menu
6. Try it: guided scenarios
7. What the messages on screen mean
8. Troubleshooting
9. macOS and Linux
10. Stopping, costs and keeping your key safe
11. Quick reference

## 1. What you will build

The Operations AI Assistant is a program you run in a terminal (a text window). You type questions about operations management, such as warehouse KPIs or inventory accuracy, and the program answers.

- It **remembers earlier questions** in the same conversation, so you can ask follow-up questions.
- It can use OpenAI's **built-in Web Search** tool to look up current information and show the sources.
- It can **compare** the older Chat Completions API with the Responses API, which this program uses.

The whole program is one Python file. You do not need to write any code to run it.

## 2. Before you start

Check that you have all of the following before you begin.

- A computer running **Windows 10 or 11**. (macOS and Linux steps are in Section 9.)
- **Python 3.10 or newer**. This guide was checked with Python 3.10.11.
- An **internet connection**.
- An **OpenAI account** with API access and billing set up. Every question is billed to this account.

> **Tip:** Follow the steps in order. Each step depends on the one before it.

## 3. Project files

The project folder, openai-operations-assistant, contains the files below.

| File | What it is | What you do with it |
|---|---|---|
| `operations_assistant.py` | The whole program. | Run it. You do not need to edit it. |
| `requirements.txt` | The list of Python packages the program needs. | Install them once (Step 3). |
| `.env.example` | A template for your settings. | Copy it to `.env` (Step 5). Do not put your real key in this file. |
| `.env` | Your private settings, including your API key. | Create it in Step 5. Never share it. |
| `user_guide.docx` | This guide. | Read it. |

## 4. Setup: Steps 1 to 6

### Step 1: Open a terminal in the project folder

1. Open **File Explorer** and go to the `openai-operations-assistant` folder.
2. Click in the **address bar** at the top, type `cmd`, and press **Enter**. A black window opens already inside the folder.
3. Check the prompt. It should end with the folder name, for example `...\openai-operations-assistant>`.

> **Tip:** Every command in this guide is typed into this window. Press **Enter** after each command.

### Step 2: Check that Python is installed

1. Type the command below and press **Enter**.

```cmd
python --version
```

1. You should see a line such as `Python 3.10.11`. Any version 3.10 or newer is fine.

If you see **'python' is not recognized**, go to Troubleshooting, row 1, then come back to Step 2.

### Step 3: Install the required packages

1. Type the command below and press **Enter**.

```cmd
python -m pip install -r requirements.txt
```

1. Wait for the download to finish. This can take a few minutes.
2. The last line should start with `Successfully installed`.

**What this does:** `openai` is the official OpenAI library that sends your questions to OpenAI. `python-dotenv` is the library that reads your `.env` file.

### Step 4: Create your OpenAI API key

1. Sign in at **platform.openai.com**.
2. Open the **API keys** page from the dashboard. Menu wording can change, so look for "API keys".
3. Select **Create new secret key**, give it a name such as "Ops Assistant", and select **Create**.
4. **Copy the key now.** It starts with `sk-`. OpenAI does not show it again, so if you lose it you must create a new one.
5. Keep the key private. Anyone who has it can use your account and your billing.

> **Warning:** Your key works like a password. Do not paste it into a document, email, chat, screenshot, or the `.env.example` file.

### Step 5: Create your .env file

1. Type the command below and press **Enter**. You should see `1 file(s) copied.`

```cmd
copy .env.example .env
```

> **Note:** If Windows asks whether to overwrite `.env`, type **N** unless you want to replace your existing settings.

1. Open the new file in Notepad by typing the command below and pressing **Enter**.

```cmd
notepad .env
```

1. Find the line `OPENAI_API_KEY=your_api_key_here`. Replace `your_api_key_here` with your key, so the line reads `OPENAI_API_KEY=` followed by your key.
2. Leave the next line as `OPENAI_MODEL=gpt-5.4`.
3. Save with **Ctrl+S** and close Notepad.

> **Important:** The file must be named exactly `.env`. If Notepad saves it as `.env.txt`, rename it to `.env`. Only put your key in `.env`, never in `.env.example`.

### Step 6: Run the program

1. Type the command below and press **Enter**.

```cmd
python operations_assistant.py
```

1. The first lines should look like this:

```text
API key found (hidden for security). Model: gpt-5.4

==================================================
       OPERATIONS AI ASSISTANT
       Powered by OpenAI Responses API
==================================================
1. Normal Operations Assistant
2. Operations Assistant with Web Search
3. Compare Chat Completions and Responses API
4. Start New Conversation
5. Exit

Select an option (1-5):
```

1. Type a number and press **Enter** to choose an option. Section 5 explains each one.

If you see **SETUP ERROR** instead, go to Troubleshooting, row 3.

## 5. Using the menu

At the prompt **Select an option (1-5):**, type a number and press **Enter**.

| Option | What it does | When to use it |
|---|---|---|
| **1** Normal Operations Assistant | Chat with the assistant. Answers come from the model's own knowledge. | Everyday questions and follow-up questions. |
| **2** Operations Assistant with Web Search | The same chat, but OpenAI's Web Search tool can look up current information. Sources are shown. | Questions about recent trends or news. |
| **3** Compare Chat Completions and Responses API | Sends one question to both APIs and explains the differences. | Learning how the two APIs differ. Your conversation is not changed. |
| **4** Start New Conversation | Clears the memory of earlier questions. | When you change topics. |
| **5** Exit | Closes the program. | When you have finished. |

#### Inside chat mode (options 1 and 2)

- Type a question and press **Enter** to get an answer.
- Type `back` and press **Enter** to return to the menu.
- Type `new` and press **Enter** to start a new conversation.
- Pressing **Enter** on an empty line shows a reminder to type a question.

Options 1 and 2 share the same conversation, so switching between them keeps the context.

## 6. Try it: guided scenarios

Follow these scenarios to see each feature. Type exactly the questions shown.

### Scenario 1: A basic question (option 1)

1. Type `1` and press **Enter**.
2. Type: `What are the five important KPIs for warehouse operations?` and press **Enter**.
3. **Expected:** a numbered list of KPIs with short explanations.

### Scenario 2: Follow-up questions remember the conversation (option 1)

1. Type `1` and press **Enter**.
2. Type: `Explain inventory accuracy.`
3. Type: `How do organizations calculate it?`
4. Type: `What are three ways to improve it?`
5. Type `back` and press **Enter**.

**Look for:** the line `Conversation context is being retained`. Questions 2 and 3 never name the topic, so the assistant has to remember that "it" means inventory accuracy.

### Scenario 3: Web search (option 2)

1. Type `2` and press **Enter**. A diagram of the tool flow appears.
2. Type: `What are the latest trends in supply chain automation?` and press **Enter**.
3. **Look for:** `[Web Search] ENABLED`, a `[Tool check]` line that shows the search query, and a `[Sources]` list with links.
4. Type `back` and press **Enter**.

> **Note:** Web search results change over time, and the model decides for itself whether to search. If it does not search, the tool check says so. That is normal behaviour, not an error.

### Scenario 4: Compare the two APIs (option 3)

1. Type `3` and press **Enter**.
2. Press **Enter** without typing anything. This uses the default question.
3. Read answer **A** (Chat Completions) and answer **B** (Responses API). Then read the **WHAT IS DIFFERENT?** table.

The answers will be similar in content. The differences are in how each request is built and how the conversation context is handled.

### Scenario 5: Start a fresh conversation (option 4)

1. Type `4` and press **Enter**. The message `Conversation reset` appears.
2. Type `1` and press **Enter**, then type: `What are three ways to improve it?`
3. **Look for:** `No earlier context yet`. The assistant has no earlier topic to refer to, so it may ask what "it" means or give general advice.
4. Type `back` and press **Enter**, then type `5` and press **Enter** to exit.

## 7. What the messages on screen mean

The program prints short labels in square brackets. This table explains them.

| Message | What it means |
|---|---|
| `[NORMAL MODE]` / `[Normal mode] Web Search is OFF` | The model answers from its own knowledge. No search is attached to your question. |
| `[WEB SEARCH MODE]` / `[Web Search] ENABLED` | OpenAI's built-in Web Search tool is attached to your question. |
| `[Context] Conversation context is being retained` | Earlier questions are being used. The previous response ID is sent with your question. |
| `[Context] No earlier context yet` | This is the first question of a conversation, or the first one after a reset. |
| `[Context] Saved response ID ...` | The ID of this answer. It is sent with your next question so the conversation continues. |
| `[Tool check] Built-in Web Search ran` | OpenAI ran a search while preparing the answer. The search query is shown. |
| `[Tool check] ... did NOT run a web search` | The model answered without searching. |
| `[Sources]` | Web pages the answer cites, with links. The links are shown as OpenAI returned them. |
| `[Context] Conversation reset` | The memory of earlier questions has been cleared. |

The search runs on OpenAI's side during the same request. This program does not run a search itself.

## 8. Troubleshooting

Find the message you see in the first column, then follow the fix in the last column.

| What you see | What it means | What to do |
|---|---|---|
| 1. `'python' is not recognized` | Python is not installed, or it is not on your PATH. | Install Python 3.10 or newer from python.org. During setup, tick **Add python.exe to PATH**. Close and reopen the terminal, then retry Step 2. |
| 2. `No module named 'dotenv'` or `No module named 'openai'` | Step 3 was not completed. | In the project folder, run `python -m pip install -r requirements.txt`. |
| 3. `SETUP ERROR: OPENAI_API_KEY is missing` | The `.env` file is missing or misnamed, or the placeholder is still there. | Repeat Step 5. Check that the file is named `.env` and that your key is on the `OPENAI_API_KEY=` line. |
| 4. `ERROR (invalid API key)` | OpenAI rejected the key. It may be copied incompletely or revoked. | Check for missing characters or extra spaces in `.env`. If it still fails, create a new key (Step 4) and update `.env`. |
| 5. `ERROR (model not available)` | The model name in `OPENAI_MODEL` is not available to your account. | Ask your trainer for a model name your account can use, then change `OPENAI_MODEL` in `.env`. |
| 6. `ERROR (rate limit or quota)` | You sent too many requests in a short time, or your usage credit has run out. | Wait a minute and try again. Check usage and billing in your OpenAI dashboard. |
| 7. `ERROR (network)` | Your computer could not reach OpenAI. | Check your internet connection. On a company network, ask IT whether OpenAI is allowed. Then retry. |
| 8. `ERROR (request rejected)` | OpenAI did not accept the request. The **Details** line explains why. | Type `new` (or choose option 4) to start a fresh conversation. If the message mentions the web search tool, the model may not support it; tell your trainer. |
| 9. `ERROR (HTTP number)` | Another error returned by OpenAI. | Read the **Details** line. Try again later. |
| 10. `'9' is not a valid option` | You typed something other than 1 to 5 at the menu. | Type a number from 1 to 5. |
| 11. `Please type a question` | You pressed Enter on an empty line. | Type your question, or type `back`. |
| 12. Nothing happens for a long time | Web search and long answers can take some seconds. | Wait up to a minute. If it still does not respond, press **Ctrl+C** to stop, then run the program again. |

## 9. macOS and Linux

The program is the same. Only the commands differ. Open a terminal in the project folder and use:

| Task | Windows (Section 4) | macOS or Linux |
|---|---|---|
| Check Python | `python --version` | `python3 --version` |
| Install packages | `python -m pip install -r requirements.txt` | `python3 -m pip install -r requirements.txt` |
| Create the settings file | `copy .env.example .env` | `cp .env.example .env` |
| Edit the settings file | `notepad .env` | `nano .env` or any text editor |
| Run the program | `python operations_assistant.py` | `python3 operations_assistant.py` |

## 10. Stopping, costs and keeping your key safe

#### Stopping

- To leave chat mode, type `back`. To close the program, choose `5`.
- In an emergency, press **Ctrl+C**.
- The conversation memory exists only while the program is running. Closing the program clears it.

#### Costs

- Every question is billed to your OpenAI account.
- Web search questions usually cost more than normal questions.
- Check your usage in the OpenAI dashboard from time to time.

#### Keeping your key safe

- Keep the `.env` file private. Do not share it, email it, or upload it to a shared drive.
- Put your key only in `.env`, never in `.env.example`.
- If your key was exposed, revoke it in the OpenAI dashboard, create a new key (Step 4), and update `.env`.

## 11. Quick reference

| Task | Command or action |
|---|---|
| Open a terminal in the project folder | Type `cmd` in the File Explorer address bar, then press Enter |
| Check Python | `python --version` |
| Install the packages | `python -m pip install -r requirements.txt` |
| Create the settings file | `copy .env.example .env` |
| Edit the settings file | `notepad .env` |
| Run the program | `python operations_assistant.py` |
| Return to the menu | Type `back` |
| Start a fresh conversation | Type `new` in chat, or choose option `4` |
| Exit the program | Choose option `5`, or press Ctrl+C |
