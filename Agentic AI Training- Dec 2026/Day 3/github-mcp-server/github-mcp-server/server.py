"""MCP server exposing the GitHub tools from github_tools.py over stdio.

Used by MCP clients, such as the terminal client in app.py or Claude Desktop.
"""

try:
    from mcp.server.fastmcp import FastMCP as Server  # mcp 1.x
except ImportError:
    from mcp.server.mcpserver import MCPServer as Server  # mcp 2.x

import github_tools

mcp = Server("github-mcp-server")

mcp.tool()(github_tools.search_repositories)
mcp.tool()(github_tools.get_repository)
mcp.tool()(github_tools.list_issues)
mcp.tool()(github_tools.create_issue)


if __name__ == "__main__":
    mcp.run(transport="stdio")
