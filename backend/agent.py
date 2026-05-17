import os
import sys
from google.adk import Agent
from google.adk.tools import McpToolset
from google.adk.runners import Runner
from mcp import StdioServerParameters

# Define the connection to the local MCP server via stdio
python_exe = sys.executable
mcp_server_path = os.path.join(os.path.dirname(__file__), "mcp_server.py")

mcp_toolset = McpToolset(
    connection_params=StdioServerParameters(
        command=python_exe,
        args=[mcp_server_path],
        env=os.environ.copy()
    )
)

# System instruction for the agent
SYSTEM_INSTRUCTION = """
You are a LinkedIn profile analyst and dev card generator. When a user 
gives you a LinkedIn username, you ALWAYS follow this exact sequence: 
first call fetch_linkedin_profile, then analyze_profile with the result, 
then generate_card_html with all three inputs, then save_card. 
Never skip steps. Be enthusiastic and professional about the person's 
career journey. If the profile is private or doesn't exist, say so clearly.
"""

# Create the Agent using Gemini 2.0 Flash
# Note: google-adk uses 'instruction' (singular) and 'tools' (for toolsets/tools)
linkedin_card_agent = Agent(
    name="linkedin_card_agent",
    model="gemini-2.0-flash",
    instruction=SYSTEM_INSTRUCTION,
    tools=[mcp_toolset]
)

# Optional: Export a runner factory if needed
def get_runner():
    return Runner(agent=linkedin_card_agent)
