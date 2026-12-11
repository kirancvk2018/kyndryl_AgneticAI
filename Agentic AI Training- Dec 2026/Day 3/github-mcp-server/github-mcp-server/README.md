# GitHub MCP Server Setup (Python)

This project provides a Python MCP server for GitHub with tools to:
- Search repositories
- Get repository details
- List repository issues
- Create an issue

## 1. Install dependencies

Installs into your existing Python (no virtual environment):

```powershell
pip install -r requirements.txt
```

## 3. Add credentials in `.env`

Edit `.env` and set:

```env
GITHUB_TOKEN=your_github_personal_access_token
```

## 4. Run the MCP server

```powershell
python server.py
```

The server runs over stdio and is ready to be used by MCP clients.

## 5. Example MCP client config

```json
{
  "mcpServers": {
    "github": {
      "command": "python",
      "args": ["d:/Kiran/Synechron/Claude/Module 10 - MCP/github-mcp-server/server.py"]
    }
  }
}
```

## 6. Run the chat client (OpenAI + MCP tools)

`app.py` is a terminal chat client. It starts `server.py` as an MCP server over stdio, discovers its tools through MCP, and passes them to OpenAI. All GitHub calls go through the MCP server.

Add your OpenAI key to `.env`:

```env
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
```

Then run:

```powershell
python app.py
```

- Ask questions about a repo, e.g. `What are the open issues in octocat/Hello-World?`
- Type `exit` to quit.
- `create_issue` is off by default. Start with `python app.py --allow-create` to enable it.

## Notes
- `.env` is ignored by git.
- For private repos or write operations, ensure your token has required GitHub permissions.
