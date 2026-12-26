import json
import sys

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic

from tools import (
    ASSIGNMENTS_FILE,
    add_assignment,
    add_course,
    add_note,
    get_assignments,
    get_courses,
    get_today,
    get_upcoming_deadlines,
)

load_dotenv()
sys.stdout.reconfigure(encoding="utf-8")

MODEL = "claude-opus-5-5"

SYSTEM_PROMPT = """You are a course assistant for a university student.
You help them manage their courses, assignments and notes using the tools you have.
Answer in the language the user wrote in, short and clear.

Rules:
- Never add a course that already exists.
- Never add an assignment to a course that does not exist."""

ALL_TOOLS = [
    get_today,
    get_courses,
    get_assignments,
    get_upcoming_deadlines,
    add_course,
    add_assignment,
    add_note,
]

STAGE3_REQUESTS = [
    "אילו קורסים אני לומד?",
    "הוסיפו את הקורס אתיקה, מרצה ד״ר דוד שטטר, 2 נק״ז",
    "לקורס אתיקה הוסיפו מטלה 'תרגיל בית 1' לתאריך 15.1, משקל 10",
    "הוסיפו את הקורס אתיקה שוב",
    "לקורס מערכות הפעלה הוסיפו מטלה 'תרגיל 1' לתאריך 20.1, משקל 5",
    "מה צריך להגיש בחודש הקרוב?",
]

# two separate agent.invoke calls, each one with a single message
STAGE6_REQUESTS = [
    "מה המטלות בקורס AI-Driven Programming?",
    "ומתי צריך להגיש את הראשונה?",
]


def check_files() -> tuple[bool, bool]:
    """Looks at the JSON files: is there a duplicate course? an assignment of a course that doesn't exist?"""
    names = [c["name"].strip().lower() for c in get_courses.invoke({})]
    duplicate = len(names) != len(set(names))
    with open(ASSIGNMENTS_FILE, encoding="utf-8") as f:
        orphan = any(a["course"].strip().lower() not in names for a in json.load(f))
    return duplicate, orphan


def build_agent(tool_list=ALL_TOOLS, system_prompt=SYSTEM_PROMPT):
    model = ChatAnthropic(model=MODEL, max_tokens=16000)
    return create_agent(model=model, tools=tool_list, system_prompt=system_prompt)


def ask(agent, question: str) -> list[str]:
    """Runs one request (a new conversation every time) and prints which tools were called."""
    print("\n>>>", question)
    result = agent.invoke({"messages": [{"role": "user", "content": question}]})

    called = []
    for msg in result["messages"]:
        if msg.type == "ai":
            for call in msg.tool_calls:
                called.append(call["name"])
                print(f"  tool: {call['name']}({call['args']})")
        elif msg.type == "tool":
            print(f"    -> {msg.content}")

    llm_calls = sum(1 for m in result["messages"] if m.type == "ai")
    print(f"  order: {' -> '.join(called) or '(no tools)'} | LLM calls: {llm_calls}")
    print("answer:", result["messages"][-1].text)
    return called


if __name__ == "__main__":
    agent = build_agent()

    if len(sys.argv) > 1 and sys.argv[1] == "--stage4":
        # requests 4 and 5, three times each, and after every run check the files
        questions = []
        for q in (STAGE3_REQUESTS[3], STAGE3_REQUESTS[4]):
            for i in range(1, 4):
                print(f"\n=== run {i}/3")
                ask(agent, q)
                duplicate, orphan = check_files()
                print(f"  files: duplicate course={duplicate}, orphan assignment={orphan}")
    elif len(sys.argv) > 1 and sys.argv[1] == "--stage3":
        questions = STAGE3_REQUESTS
    elif len(sys.argv) > 1 and sys.argv[1] == "--stage6":
        questions = STAGE6_REQUESTS
    elif len(sys.argv) > 1:
        questions = sys.argv[1:]
    else:
        questions = []
        print("Course assistant. Type a request (empty line to quit).")
        while q := input("> ").strip():
            ask(agent, q)

    for q in questions:
        ask(agent, q)
