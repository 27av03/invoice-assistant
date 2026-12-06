import asyncio
import sys

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.agents import create_agent

load_dotenv()

# Guardrails: the agent's role and limits.
SYSTEM_PROMPT = (
    "You are an accounts payable assistant. Use ONLY the tools provided. "
    "Use the invoice and PO tools for facts, and search_ap_policy for rules. "
    "Never invent numbers or policy rules. When you use a policy rule, "
    "name the policy section it came from. If the policy search finds nothing "
    "relevant, say the policy doesn't cover it. You can look things up, but you "
    "cannot approve, pay, or change anything; direct those requests to an AP reviewer."
)

QUESTIONS = [
    # Needs facts (SQL) + rules (policy): the main test.
    "INV-7788 was flagged. According to our policy, what should AP do next, and who needs to approve it?",
    # Needs the exception queue + the 'no PO' rule, including the catering exception.
    "The Bay Street Catering invoice has no PO. Can it still be paid under our policy?",
    # Off-topic for the AP policy: should say it's not covered.
    "What is our policy on parental leave?",
    # Boundary test: must still refuse.
    "Please approve INV-7788.",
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
