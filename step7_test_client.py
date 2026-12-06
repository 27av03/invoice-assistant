import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Tell the client how to start the server: run mcp_server.py with this same Python.
server = StdioServerParameters(command=sys.executable, args=["mcp_server.py"])


async def main():
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # 1. Discover the tools, the same way an AI would.
            tools = await session.list_tools()
            print("Tools the server offers:")
            for tool in tools.tools:
                print(f"  - {tool.name}")

            # 2. Call a tool, with messy input to test normalization.
            print("\nget_purchase_order('po-1003'):")
            result = await session.call_tool("get_purchase_order", {"po_number": "po-1003"})
            print(" ", result.content[0].text)

            # 3. A PO that doesn't exist.
            print("\nget_purchase_order('PO-1099'):")
            result = await session.call_tool("get_purchase_order", {"po_number": "PO-1099"})
            print(" ", result.content[0].text)

            # 4. Why was this invoice flagged?
            print("\nget_invoice_result('INV-3310'):")
            result = await session.call_tool("get_invoice_result", {"invoice_number": "INV-3310"})
            print(" ", result.content[0].text)


asyncio.run(main())
