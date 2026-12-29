"""Connects to the MCP server that is already running (python mcp_server.py in another
terminal) and prints what it exposes: for every tool its name, description and schema."""
import asyncio
import json
import sys

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

sys.stdout.reconfigure(encoding="utf-8")

SERVER_URL = "http://localhost:8001/mcp"


async def main() -> None:
    async with streamable_http_client(SERVER_URL) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.list_tools()

            print(f"{len(result.tools)} tools on {SERVER_URL}\n")
            for t in result.tools:
                print("=" * 70)
                print("name:", t.name)
                print("description:", t.description)
                print("schema:", json.dumps(t.input_schema, ensure_ascii=False, indent=2))
                print()


if __name__ == "__main__":
    asyncio.run(main())
