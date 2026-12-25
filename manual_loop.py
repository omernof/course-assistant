import json
import sys

import anthropic
from dotenv import load_dotenv

import tools

load_dotenv()
sys.stdout.reconfigure(encoding="utf-8")

MODEL = "claude-opus-5-5"
client = anthropic.Anthropic()

# the schema the LLM sees - written by hand
TOOLS = [
    {
        "name": "get_today",
        "description": "Returns today's date in YYYY-MM-DD format. Use it when you need "
                       "the current date or year.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_courses",
        "description": "Returns the list of all the student's courses (name, lecturer, credits). "
                       "Use it to know which courses exist and their exact names.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_assignments",
        "description": "Returns all the assignments of one course with due dates and weights. "
                       "course_name must be the exact course name from get_courses.",
        "input_schema": {
            "type": "object",
            "properties": {
                "course_name": {"type": "string", "description": "exact course name"},
            },
            "required": ["course_name"],
        },
    },
]

# tool name -> the python function that runs it
# (.func because since stage 3 the functions in tools.py are wrapped with @tool)
TOOL_FUNCTIONS = {
    "get_today": tools.get_today.func,
    "get_courses": tools.get_courses.func,
    "get_assignments": tools.get_assignments.func,
}


def run(question: str) -> str:
    messages = [{"role": "user", "content": question}]
    total_input_tokens = 0
    llm_calls = 0

    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            tools=TOOLS,
            messages=messages,
        )
        llm_calls += 1
        total_input_tokens += response.usage.input_tokens

        requested = [b for b in response.content if b.type == "tool_use"]
        print(f"  round {llm_calls}: stop_reason={response.stop_reason}, "
              f"tools={[b.name for b in requested]}, input_tokens={response.usage.input_tokens}")

        if response.stop_reason != "tool_use":
            break

        # the assistant message must go back exactly as it came
        messages.append({"role": "assistant", "content": response.content})

        results = []
        for block in requested:
            func = TOOL_FUNCTIONS[block.name]
            output = func(**block.input)
            results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": json.dumps(output, ensure_ascii=False),
            })
        messages.append({"role": "user", "content": results})

    answer = "".join(b.text for b in response.content if b.type == "text")
    print(f"  => LLM calls: {llm_calls}, total input tokens: {total_input_tokens}")
    return answer


if __name__ == "__main__":
    questions = sys.argv[1:] or [
        "אילו קורסים אני לומד?",
        "כמה מטלות יש לי בסך הכול, בכל הקורסים?",
    ]
    for q in questions:
        print("\n>>>", q)
        print(run(q))
