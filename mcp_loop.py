"""The tool calling loop from part 1, but the tools now come from the MCP server.
Run the server first in another terminal: python mcp_server.py"""
import asyncio
import sys

import anthropic
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

load_dotenv()
sys.stdout.reconfigure(encoding="utf-8")

MODEL = "claude-opus-5-5"
SERVER_URL = "http://localhost:8001/mcp"
client = anthropic.AsyncAnthropic()


async def run(session: ClientSession, tools: list, question: str) -> str:
    messages = [{"role": "user", "content": question}]
    llm_calls = 0

    while True:
        response = await client.messages.create(
            model=MODEL,
            max_tokens=16000,
            tools=tools,
            messages=messages,
        )
        llm_calls += 1
        print(f"  round {llm_calls}: stop_reason={response.stop_reason}")

        if response.stop_reason != "tool_use":
            break

        messages.append({"role": "assistant", "content": response.content})

        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            result = await session.call_tool(block.name, block.input)
            print(f"    tool: {block.name}({block.input})")
            print(f"    result.content: {result.content}")

            # a list comes back as one content block per item, and an empty result can come
            # back with no blocks at all - so pass on every block, not only content[0]
            texts = [c.text for c in result.content if c.type == "text"]
            output = "\n".join(texts) if texts else "(the tool returned no results)"
            print(f"    sent to the LLM: {output!r}")
            results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": output,
                "is_error": bool(result.is_error),
            })
        messages.append({"role": "user", "content": results})

    return "".join(b.text for b in response.content if b.type == "text")


async def main() -> None:
    questions = sys.argv[1:] or [
        "אילו קורסים אני לומד?",
        "מה המטלות בקורס Data Structures?",
    ]
    async with streamable_http_client(SERVER_URL) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # the tools list for Anthropic is built from what the server exposes
            listed = await session.list_tools()
            tools = [
                {"name": t.name, "description": t.description, "input_schema": t.input_schema}
                for t in listed.tools
            ]

            for q in questions:
                print("\n>>>", q)
                print(await run(session, tools, q))


if __name__ == "__main__":
    asyncio.run(main())
