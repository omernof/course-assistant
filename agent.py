"""The LangChain agent from part 1, but the tools now come from the MCP server.
The agent starts the server by itself over stdio, there is no need to run it first.
    python agent.py            chat with memory, until exit
    python agent.py --stage4   the six requests of stage 4, each in a new conversation"""
import asyncio
import json
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.mcp import MCPAdapter
from langchain_anthropic import ChatAnthropic

load_dotenv()
sys.stdout.reconfigure(encoding="utf-8")

MODEL = "claude-opus-5-5"
DATA_DIR = Path(__file__).parent / "data"

# stdio: the adapter runs "python mcp_server.py stdio" as a child process and talks
# to it over stdin/stdout. sys.executable is the python of the venv we are running in
SERVER_CONFIG = {
    "mcpServers": {
        "courses": {
            "command": sys.executable,
            "args": [str(Path(__file__).parent / "mcp_server.py"), "stdio"],
        }
    }
}

SYSTEM_PROMPT = """You are a course assistant for a university student.
You help them manage their courses, assignments and notes using the tools you have.
Answer in the language the user wrote in, short and clear.

Rules:
- Never add a course that already exists.
- Never add an assignment to a course that does not exist."""

# the six requests from part 1. "אתיקה" was already added in part 1,
# so requests 2-4 use a different course
STAGE4_REQUESTS = [
    "אילו קורסים אני לומד?",
    "הוסיפו את הקורס רשתות תקשורת, מרצה ד״ר רונית כהן, 3 נק״ז",
    "לקורס רשתות תקשורת הוסיפו מטלה 'תרגיל בית 1' לתאריך 15.1, משקל 10",
    "הוסיפו את הקורס רשתות תקשורת שוב",
    "לקורס מערכות הפעלה הוסיפו מטלה 'תרגיל 1' לתאריך 20.1, משקל 5",
    "מה צריך להגיש בחודש הקרוב?",
]


def check_files() -> tuple[bool, bool]:
    """Looks at the JSON files: is there a duplicate course? an assignment of a course that doesn't exist?"""
    courses = json.loads((DATA_DIR / "courses.json").read_text(encoding="utf-8"))
    assignments = json.loads((DATA_DIR / "assignments.json").read_text(encoding="utf-8"))
    names = [c["name"].strip().lower() for c in courses]
    duplicate = len(names) != len(set(names))
    orphan = any(a["course"].strip().lower() not in names for a in assignments)
    return duplicate, orphan


def build_agent(tools):
    model = ChatAnthropic(model=MODEL, max_tokens=16000)
    return create_agent(model=model, tools=tools, system_prompt=SYSTEM_PROMPT)


async def ask(agent, question: str) -> list[str]:
    """Runs one request (a new conversation every time) and prints which tools were called."""
    print("\n>>>", question)
    # the MCP tools are async, so the agent has to run with ainvoke
    result = await agent.ainvoke({"messages": [{"role": "user", "content": question}]})

    called = []
    for msg in result["messages"]:
        if msg.type == "ai":
            for call in msg.tool_calls:
                called.append(call["name"])
                print(f"  tool: {call['name']}({call['args']})")
        elif msg.type == "tool":
            print(f"    -> {msg.content}")

    print(f"  order: {' -> '.join(called) or '(no tools)'}")
    print("answer:", result["messages"][-1].text)
    return called


async def chat(agent) -> None:
    """A chat: every request is sent together with all the messages before it.
    MCP keeps nothing between calls, so the history lives here, in the client."""
    messages = []
    print("Course assistant. Type a request, or exit to quit.")
    while True:
        try:
            question = input("\n> ").strip()
        except EOFError:
            break
        if question.lower() == "exit":
            break
        if not question:
            continue

        messages.append({"role": "user", "content": question})
        print(f"  messages sent to the agent: {len(messages)}")
        result = await agent.ainvoke({"messages": messages})

        # keep everything the agent added (tool calls, tool results, the answer)
        # so the next request sees the whole conversation
        new_messages = result["messages"][len(messages):]
        for msg in new_messages:
            if msg.type == "ai":
                for call in msg.tool_calls:
                    print(f"  tool: {call['name']}({call['args']})")
        messages = result["messages"]
        print("answer:", messages[-1].text)


async def main() -> None:
    async with MCPAdapter(SERVER_CONFIG) as adapter:
        tools = await adapter.list_tools()
        agent = build_agent(tools)

        if sys.argv[1:] == ["--stage4"]:
            # stage 4: the six requests, each one in a new conversation
            print("tools from the server:", [t.name for t in tools])
            for q in STAGE4_REQUESTS:
                await ask(agent, q)
            duplicate, orphan = check_files()
            print(f"\nfiles: duplicate course={duplicate}, orphan assignment={orphan}")
        else:
            await chat(agent)


if __name__ == "__main__":
    asyncio.run(main())
