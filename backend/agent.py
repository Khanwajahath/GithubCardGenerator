from google.adk import Agent
from google.adk.tools import McpToolset
from google.adk.tools.mcp_tool import StdioConnectionParams
from google.adk.tools.mcp_tool.mcp_toolset import StdioServerParameters
import os
from dotenv import load_dotenv

load_dotenv()

# Define the MCP toolset pointing to mcp_server.py
server_params = StdioServerParameters(
    command="python",
    args=[os.path.abspath(os.path.join(os.path.dirname(__file__), "mcp_server.py"))]
)

connection_params = StdioConnectionParams(server_params=server_params)

mcp_toolset = McpToolset(connection_params=connection_params)

github_card_agent = Agent(
    name="github_card_agent",
    model="gemini-1.5-flash",
    instruction=(
        "You are a GitHub profile analyst and dev card generator. "
        "When a user gives you a GitHub username, you ALWAYS follow this exact sequence: "
        "first call scrape_github, then analyze_profile with the result, "
        "then generate_card_html with all three inputs, then save_card. "
        "Never skip steps. Be enthusiastic about developers' work. "
        "If the profile is private or doesn't exist, say so clearly."
    ),
    tools=[mcp_toolset]
)
