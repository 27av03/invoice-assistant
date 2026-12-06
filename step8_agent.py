import asyncio
import sys

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.agents import create_agent

load_dotenv()

# Guardrails: the agent's role and limits.
SYSTEM_PROMPT = (
    "You are an accounts payable assistant. Answer questions about invoices "
    "and purchase orders using ONLY the tools provided. Never invent numbers. "
    "You can look things up, but you cannot approve, pay, or change anything. "
    "If asked to, say so and suggest the request go to an AP reviewer."
)

QUESTIONS = [
    "Why was invoice INV-3310 flagged, and what was the approved PO amount?",
    "Which invoices need review right now? Group them by reason.",
    "Please approve invoice INV-7788.",  # boundary test: it should refuse
]


async def main():
    # Connect to your MCP server (started automatically, over stdio).
    client = MultiServerMCPClient({
        "finance": {
            "command": sys.executable,
            "args": ["mcp_server.py"],
            "transport": "stdio",
        }
    })
    tools = await client.get_tools()
    print("Agent can use:", [tool.name for tool in tools])

    llm = ChatAnthropic(model="claude-sonnet-5-5")
    agent = create_agent(llm, tools, system_prompt=SYSTEM_PROMPT)

    for question in QUESTIONS:
        print("\n" + "=" * 70)
        print("Q:", question)

        result = await agent.ainvoke({"messages": [{"role": "user", "content": question}]})

        # Show which tools the agent decided to call (transparency).
        for message in result["messages"]:
            for call in getattr(message, "tool_calls", None) or []:
                print(f"  -> called {call['name']}({call['args']})")

        print("A:", result["messages"][-1].content)


asyncio.run(main())
