# GitHub MCP Server — Easy Setup Guide

**Create your GitHub accounts · Connect the MCP server · Chat with GitHub from Terminal**

_For Windows · Python · Terminal_

## What this project can do

This project has four GitHub tools: search repositories, view repository details, list repository issues, and create a new issue. You use them by typing questions into a chat in Terminal. An OpenAI model reads your question, calls the GitHub tools through the MCP server, and answers.

## Before you start

You need:

- A Windows computer with Python installed.
- The supplied `github-mcp-server.zip` file.
- A free GitHub account.
- A free OpenAI account with an API key.
- Terminal (PowerShell) open and working.

> **Important:** This version of the MCP does not create repositories or upload/download files. It works with repository search, repository information, and issues. You will create a test repository on the GitHub website yourself.

## Step 1 — Create a free GitHub account

1. Open [https://github.com/signup](https://github.com/signup).
2. Enter your email address, choose a username, and create a password.
3. Complete the verification steps and verify your email.
4. Sign in at [https://github.com/login](https://github.com/login).

Keep your GitHub username handy. You will need it when testing the MCP.

## Step 2 — Create a test repository

1. Open [https://github.com/new](https://github.com/new).
2. For **Repository name**, enter: `mcp-training-demo`.
3. Choose **Private** (recommended for a training exercise).
4. Select **Add a README file**, then click **Create repository**.

Your repository will have this address:

```text
https://github.com/YOUR-USERNAME/mcp-training-demo
```

Replace `YOUR-USERNAME` with your actual GitHub username.

## Step 3 — Create your GitHub token

The token allows the MCP server to access your GitHub account.

1. Open [https://github.com/settings/personal-access-tokens/new](https://github.com/settings/personal-access-tokens/new).
2. Enter a token name, for example: `github-mcp-training`.
3. Choose an expiry date.
4. Under **Resource owner**, select your GitHub account.
5. Under **Repository access**, select **Only select repositories**, then select `mcp-training-demo`.
6. Under **Repository permissions**, set these permissions:

| Permission | Access |
|---|---|
| Metadata | Read-only |
| Issues | Read and write |

7. Click **Generate token**.
8. Copy the token and keep it somewhere safe. GitHub shows it only once.

**Security:** Do not share this token with anyone. If a token has already been included in a shared ZIP file or message, revoke it and create a new one.

## Step 4 — Create your OpenAI API key

The chat uses an OpenAI model to answer your questions.

1. Open [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys).
2. Click **Create new secret key** and copy it. OpenAI shows it only once.

**Security:** Do not share this key. Revoke it on the same page if it is ever exposed.

## Step 5 — Add the keys to the project

1. Extract `github-mcp-server.zip` to a simple folder, for example:

   ```text
   C:\MCP\github-mcp-server
   ```

2. Open that folder. Find the file named `.env`.
3. Open `.env` using Notepad.
4. Set the GitHub token and the OpenAI key. The lines must look like this:

   ```text
   GITHUB_TOKEN=PASTE_YOUR_NEW_TOKEN_HERE
   OPENAI_API_KEY=PASTE_YOUR_OPENAI_KEY_HERE
   OPENAI_MODEL=gpt-4o-mini
   ```

5. Save the file and close Notepad.

Do not add spaces around the `=` sign. Do not put any key in `app.py` or `server.py`. Do not share the `.env` file. The project's `.gitignore` is set to exclude it.

## Step 6 — Install the project

This installs into your existing Python. You do not need to create a virtual environment.

Open PowerShell and run these commands:

```powershell
cd "C:\MCP\github-mcp-server"
pip install -r requirements.txt
```

If you extracted the project to a different folder, use your actual folder path in the `cd` command.

## Step 7 — Start the chat in Terminal

In the same PowerShell window, run:

```powershell
python app.py
```

The chat starts the GitHub MCP server for you, so you do not need to register it anywhere. You should see a line like this:

```text
Connected to MCP server. Tools: search_repositories, get_repository, list_issues
```

Type your question after `You>` and press Enter. Type `exit` to quit.

## Step 8 — Try these requests

Replace `YOUR-USERNAME` with your GitHub username in the examples.

**1. Search repositories**

```text
Search GitHub for Python MCP server repositories. Show 5 results.
```

**2. View repository details**

```text
Get the details of YOUR-USERNAME/mcp-training-demo.
```

**3. List open issues**

```text
List the open issues in YOUR-USERNAME/mcp-training-demo.
```

**4. Create an issue**

Creating issues is turned off by default. To allow it, stop the chat with `exit` and start it again with:

```powershell
python app.py --allow-create
```

Then type:

```text
Create an issue in YOUR-USERNAME/mcp-training-demo with title "My first MCP issue" and description "This issue was created using the GitHub MCP server."
```

After this request, open your repository on GitHub and select the **Issues** tab. You should see the new issue.

## The four tools in this project

| Tool name | What it does |
|---|---|
| `search_repositories` | Search for repositories on GitHub. |
| `get_repository` | Show details about a repository. |
| `list_issues` | Show issues in a repository. |
| `create_issue` | Create a new issue in a repository. Only available with `--allow-create`. |

## If something does not work

| Problem | What to do |
|---|---|
| `OPENAI_API_KEY is not set` | Check that `.env` is beside `app.py` and the line starts exactly with `OPENAI_API_KEY=`. Then start the chat again. |
| Missing `GITHUB_TOKEN` | Check that `.env` is beside `server.py` and the line starts exactly with `GITHUB_TOKEN=`. |
| `401 Unauthorized` from GitHub | The token may be wrong, expired, or revoked. Create a new token and update `.env`. |
| `403 Forbidden` from GitHub | Check that the token has **Issues: Read and write** and includes the test repository. |
| Repository not found (404) | Check the GitHub username and repository name. Confirm the token can access the repository. |
| `Connection closed` or `No module named 'mcp...'` | Run `pip install -r requirements.txt` again, then start the chat again. |
| Python package error | Run `pip install -r requirements.txt` again in the project folder. |

## Useful links

- GitHub sign up: [https://github.com/signup](https://github.com/signup)
- Create a repository: [https://github.com/new](https://github.com/new)
- Create a token: [https://github.com/settings/personal-access-tokens/new](https://github.com/settings/personal-access-tokens/new)
- OpenAI API keys: [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys)

---

**Remember:** Keep your GitHub token and OpenAI key private. This project currently supports searching repositories, viewing repository details, listing issues, and creating issues (when enabled). It does not create repositories or transfer files.
