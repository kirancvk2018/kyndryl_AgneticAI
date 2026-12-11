# Memory-Augmented Operations Management Agent

A beginner-friendly command-line assistant for operations managers. It answers questions about work orders and KPIs, and it **remembers** your preferences and priorities between sessions.

**Lab title:** Building a Memory-Augmented Agent for Operations Management Using LangChain, FAISS, and the OpenAI Responses API

**Time needed:** 60–90 minutes
**Who it is for:** business and semi-technical learners. You do not need to be a Python expert.

---

## 1. What this project demonstrates

- A chat assistant that uses the **OpenAI Responses API**.
- **Tools** the assistant can call on its own: look up one work order, and get the operations KPIs.
- **Memory**: useful facts from your conversations are saved, and they are still available after you close and reopen the program.
- The difference between an ordinary chatbot and a **memory-augmented** one.

All data is simulated. The project does not connect to any real company system.

## 2. What is a memory-augmented agent?

A normal chatbot forgets everything once the conversation ends. A memory-augmented agent does three extra things:

1. **Decides what is worth remembering.** After each answer, the model picks out useful facts such as "the user prefers critical work orders first".
2. **Stores those facts** in a searchable memory store.
3. **Looks up relevant memories** before it answers a new question, so its answer is more tailored to you.

Greetings and small talk are not stored. Only operational facts and preferences are.

## 3. How FAISS is used

**FAISS** (Facebook AI Similarity Search) is a library that stores numerical "fingerprints" of text, called **embeddings**. Similar meanings get similar fingerprints.

- Each memory sentence is converted into an embedding by OpenAI.
- FAISS stores these embeddings in an index, and the index is saved to the `memory_store` folder.
- When you ask a question, the question is also converted into an embedding. FAISS finds the stored memories whose **meaning** is closest. This is semantic search, so the words do not have to match exactly.
- Each match gets a **similarity score** from -1 to 1 (1 means the same meaning, near 0 means unrelated). A **similarity threshold** (`MEMORY_SIMILARITY_THRESHOLD`, default 0.20 in `main.py`) filters out weak matches, so unrelated memories are not sent to the model. In testing, unrelated questions scored below about 0.13, and relevant ones scored about 0.25 to 0.40.

## 4. How LangChain is used

LangChain provides ready-made building blocks, so we do not have to write them ourselves:

- `OpenAIEmbeddings` (from `langchain-openai`) creates the embeddings.
- `FAISS` (from `langchain-community`) saves, loads, adds to and searches the memory index.

LangChain is **not** used to run the chat itself. The chat uses the OpenAI Responses API directly, which keeps the tool-calling steps easy to see.

## 5. How the OpenAI Responses API is used

The program calls `client.responses.create(...)` in two places:

1. **Answering questions.** The model receives your question, the relevant memories (inside its instructions), and the two tool definitions. If the model asks for a tool, the program runs it and sends the result back. This repeats until the model writes a plain text answer.
2. **Extracting memories.** After each answer, the model is asked to return a short JSON list of facts worth remembering. The Responses API is asked to use a fixed JSON format, so the result is easy to read in code.

## 6. Project folder structure

```text
Memory_Augmented_Operations_Agent/
│
├── main.py                  <- the whole application (one file)
├── requirements.txt         <- the Python packages to install
├── .env.example             <- template for your secret settings (copy to .env)
├── README.md                <- this guide
└── data/
    └── operations_data.json <- simulated work orders and KPIs
```

When you run the program for the first time, a `memory_store` folder is created automatically. It holds the saved memory files (`operations_memory.faiss` and `operations_memory.pkl`). Do not edit these files.

## 7. Python installation requirements

- **Python 3.10 or later.** Python 3.10 has been verified for this project. Newer versions may work, but if `faiss-cpu` fails to install, use Python 3.10 to 3.12.
- An **OpenAI API key** with some credit. Create one at https://platform.openai.com/api-keys
- An internet connection.

To check your Python version, open **PowerShell** and run:

```powershell
python --version
```

If Python is not installed, download it from https://www.python.org/downloads/ and tick **"Add python.exe to PATH"** during installation.

## 8. Virtual environment setup (optional, recommended)

A virtual environment keeps this project's packages separate from everything else on your laptop.

Open PowerShell and go to the project folder:

```powershell
cd "C:\path\to\Memory_Augmented_Operations_Agent"
```

Create and activate the environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell says scripts are disabled, run this once and then activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

When the environment is active, your prompt starts with `(venv)`.

## 9. Installing the requirements

With the project folder open in PowerShell, run:

```powershell
pip install -r requirements.txt
```

This installs the exact package versions the project was built and checked with:

| Package | Version | Why it is needed |
|---|---|---|
| openai | 3.62.2 | Calls the Responses API and the embeddings API |
| langchain-openai | 1.7.4 | LangChain connection to OpenAI embeddings |
| langchain-community | 0.4.2 | LangChain FAISS vector store |
| faiss-cpu | 1.16.0 | The FAISS search engine (CPU version) |
| python-dotenv | 1.2.4 | Reads your `.env` settings file |

## 10. Configuring the OpenAI API key

1. Copy the template file. In PowerShell:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Open the new `.env` file in Notepad:

   ```powershell
   notepad .env
   ```

3. Replace `your_openai_api_key_here` with your real API key. Keep the quotes off and do not add spaces around the `=` sign:

   ```text
   OPENAI_API_KEY=sk-your-real-key-goes-here
   OPENAI_MODEL=gpt-4.1-mini
   OPENAI_EMBEDDING_MODEL=text-embedding-3-small
   ```

4. Save the file and close Notepad.

**Important:** never share your `.env` file or post your key online. The file is only for your own laptop.

## 11. Running main.py

From the project folder (with the virtual environment active, if you use one):

```powershell
python main.py
```

You will see a welcome message and a prompt that starts with `You:`. Type a question and press Enter. Type `exit` to quit.

## 12. Classroom demonstration scenarios

Run these in order in one session. Scenarios 1–5 build the memory. Scenario 6 restarts the program. Scenario 7 proves the memory survived the restart.

| # | Type this | What to observe |
|---|---|---|
| 1 | `Tell me about work order WO1001.` | The assistant uses the work order lookup tool and reports: server maintenance, In Progress, High priority, Infrastructure Team, due 5 Dec 2026. |
| 2 | `What are the current operational KPIs?` | The assistant uses the KPI tool and reports total, completed, pending and delayed work orders, average resolution time and SLA compliance. |
| 3 | `I prefer to see critical work orders first.` | A line like `[memory saved: ...]` appears. This is a preference being stored. |
| 4 | `WO1004 is particularly important for my team.` | A `[memory saved: ...]` line appears about WO1004 being important. |
| 5 | `What should I prioritize today?` | Lines like `[memories used for this answer:]` appear. The answer should put WO1004 (Critical, Delayed) at the top, because of your saved preference and your saved interest in WO1004. |
| 6 | Type `exit`, then run `python main.py` again. | The start-up messages say `Loaded N saved memories`. The earlier memories are still there. |
| 7 | `What do you remember about my operational priorities?` | The assistant lists the stored preferences and the WO1004 note in plain language, even though this is a brand-new session. |

**Tip for trainers:** Scenario 5 is the clearest comparison. Ask the same question first in a fresh session with the `memory_store` folder deleted. Then ask it again after the memories exist. The difference in the answer is the memory effect.

### How to show a "without memory" comparison

1. Close the program.
2. Rename the `memory_store` folder to `memory_store_backup` (in File Explorer or with `Rename-Item memory_store memory_store_backup`).
3. Run `python main.py` and ask `What should I prioritize today?`. The answer is generic.
4. Close the program, rename the folder back to `memory_store`, and ask the same question. The answer is now personalised.

## 13. How to verify memory persistence after restarting

1. Complete scenarios 3 and 4.
2. Type `exit`.
3. Check that the memory files exist. In PowerShell:

   ```powershell
   Get-ChildItem .\memory_store
   ```

   You should see `operations_memory.faiss` and `operations_memory.pkl`.

4. Run `python main.py` again. Look for a line such as `Loaded 3 saved memories from the memory_store folder.`
5. Complete scenario 7.

If you see `No saved memories yet`, the earlier conversation did not save anything. Check your API key, then repeat scenarios 3 and 4.

## 14. Common errors and troubleshooting

| What you see | What it means | What to do |
|---|---|---|
| `ERROR: No OpenAI API key was found.` | The `.env` file is missing or still has the placeholder text. | Follow section 10 again. Make sure the file is named exactly `.env`, not `.env.txt`. |
| `Error code: 401 - Incorrect API key` | The key is wrong or was copied incorrectly. | Create a new key on the OpenAI site and paste it into `.env` again. |
| `Error code: 429` or `insufficient_quota` | Your OpenAI account has no credit or has hit a rate limit. | Check billing at https://platform.openai.com, or wait a minute and try again. |
| `ModuleNotFoundError: No module named ...` | Packages are not installed in the Python you are running. | Activate the virtual environment (section 8), then run `pip install -r requirements.txt`. |
| `'python' is not recognized` | Python is not on the PATH. | Reinstall Python and tick "Add python.exe to PATH", or use `py` instead of `python`. |
| `running scripts is disabled on this system` | PowerShell is blocking the activation script. | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again. |
| `WARNING: The data file was not found` or `not valid JSON` | `data\operations_data.json` was moved, renamed or edited incorrectly. | Restore the file from the original project ZIP. |
| `WARNING: Could not load saved memories` | The `memory_store` files are damaged or were edited by hand. | Delete the `memory_store` folder and start again. The program creates a new one. |
| `No saved memories yet` after a restart | Nothing useful was saved, or the program was run from a different folder. | Always run `python main.py` from inside the project folder. |
| The assistant does not use a memory you expected | The memory was not similar enough to the question. | Ask the question using similar words, or lower `MEMORY_SIMILARITY_THRESHOLD` slightly (for example to 0.15) in `main.py`. |
| `Could not extract memories this turn` | The model's reply could not be read. | This is usually temporary. Continue the chat, or repeat the message. |

## 15. Expected outputs and learning outcomes

### Expected outputs

- The assistant gives answers that quote real values from `operations_data.json`, such as WO1004 being **Critical** and **Delayed**.
- Lines in square brackets show what the program did behind the scenes:
  - `[tool used: lookup_work_order]` means the work order tool ran.
  - `[memories used for this answer:]` lists the memories sent to the model.
  - `[memory saved: ...]` shows a new memory was stored.

### Learning outcomes

By the end of the lab, learners can:

1. Explain what a memory-augmented agent is and why it gives more relevant answers.
2. Explain, in simple words, how semantic search with FAISS differs from keyword search.
3. Describe how LangChain supplies embeddings and the vector store.
4. Describe the tool-calling cycle: question, tool request, tool result, final answer.
5. Show that memory survives a restart, and explain where it is stored.
6. Adjust a setting (the similarity threshold or the model name) and observe the effect.

---

## Trainer notes

- The data in `data/operations_data.json` is simulated. You can edit it to create new classroom scenarios, as long as the counts in the `kpis` section still match the `work_orders` list.
- Model names are set in `.env`. Change `OPENAI_MODEL` to try a different model.
- `main.py` is intentionally a single file with clear section headings, so you can walk through it from top to bottom.
- Note on packages: `langchain-community` shows a notice that it is being phased out. It still works for this lab. A later LangChain release may move FAISS to a separate package, and the import line would then need updating.
