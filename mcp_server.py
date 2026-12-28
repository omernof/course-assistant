import json
from datetime import date, datetime, timedelta
from pathlib import Path

from langchain.tools import tool

DATA_DIR = Path(__file__).parent / "data"
COURSES_FILE = DATA_DIR / "courses.json"
ASSIGNMENTS_FILE = DATA_DIR / "assignments.json"
NOTES_FILE = DATA_DIR / "notes.json"


def _load(path: Path) -> list:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _save(path: Path, data: list) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _course_names() -> list[str]:
    return [c["name"] for c in _load(COURSES_FILE)]


@tool
def get_today() -> str:
    """Returns today's date in YYYY-MM-DD format.
    Use this whenever the user mentions a date without a year (like "15.1"),
    or says things like "this week" / "next month", so you know the current
    date and year instead of guessing it."""
    return date.today().isoformat()


@tool
def get_courses() -> list:
    """Returns the list of all courses the student is taking
    (name, lecturer, credits).
    Use it when the user asks which courses they have, and also before writing
    anything that refers to a course, to get the exact course name as it is saved."""
    return _load(COURSES_FILE)


@tool
def get_assignments(course_name: str) -> list | str:
    """Returns all assignments of one course, with due dates and weights.
    Use it when the user asks about the assignments or deadlines of a specific course.
    course_name must be the exact name as returned by get_courses."""
    if course_name not in _course_names():
        return f"Error: course '{course_name}' was not found. Existing courses: {_course_names()}"
    return [a for a in _load(ASSIGNMENTS_FILE) if a["course"] == course_name]


@tool
def get_upcoming_deadlines(days: int) -> list | str:
    """Returns the assignments (from all courses) that are due between today
    and `days` days from today, sorted by due date.
    Use it for questions like "what do I need to submit this week / this month?"."""
    if days < 0:
        return "Error: days must be zero or a positive number."
    today = date.today()
    last_day = today + timedelta(days=days)
    upcoming = []
    for a in _load(ASSIGNMENTS_FILE):
        due = date.fromisoformat(a["due"])
        if today <= due <= last_day:
            upcoming.append(a)
    return sorted(upcoming, key=lambda a: a["due"])


@tool
def add_course(name: str, lecturer: str, credits: int) -> str:
    """Adds a new course to the course list.
    Use it only when the user explicitly asks to add a new course.
    Returns a confirmation, or an error message if the input is not valid
    or the course already exists."""
    name = name.strip()
    if not name:
        return "Error: course name can't be empty."
    if credits <= 0:
        return "Error: credits must be a positive number."

    courses = _load(COURSES_FILE)
    for c in courses:
        if c["name"].strip().lower() == name.lower():
            return f"Error: the course '{c['name']}' already exists. Nothing was added."
    courses.append({"name": name, "lecturer": lecturer, "credits": credits})
    _save(COURSES_FILE, courses)
    return f"Course '{name}' was added (lecturer: {lecturer}, credits: {credits})."


@tool
def add_assignment(course_name: str, title: str, due_date: str, weight: int) -> str:
    """Adds a new assignment to an existing course.
    Use it when the user asks to add an assignment / homework / exercise.
    due_date must be in YYYY-MM-DD format (if the user didn't give a year, check
    get_today first). course_name must exactly match an existing course name,
    so call get_courses first if you are not sure about the name.
    Returns a confirmation or an error message."""
    if course_name not in _course_names():
        return (f"Error: there is no course named '{course_name}'. "
                f"The assignment was NOT added. Existing courses: {_course_names()}")
    try:
        datetime.strptime(due_date, "%Y-%m-%d")
    except ValueError:
        return f"Error: due_date '{due_date}' is not in YYYY-MM-DD format."
    if not 0 < weight <= 100:
        return "Error: weight must be between 1 and 100."

    assignments = _load(ASSIGNMENTS_FILE)
    assignments.append({"course": course_name, "title": title, "due": due_date, "weight": weight})
    _save(ASSIGNMENTS_FILE, assignments)
    return f"Assignment '{title}' was added to '{course_name}', due {due_date}, weight {weight}%."


@tool
def add_note(course_name: str, note: str) -> str:
    """Saves a free text note on a course (for example "the exam is open book").
    Use it when the user wants to remember something about a course that is
    not an assignment. course_name must exactly match an existing course name."""
    if course_name not in _course_names():
        return f"Error: there is no course named '{course_name}'. Existing courses: {_course_names()}"
    notes = _load(NOTES_FILE)
    notes.append({"course": course_name, "note": note, "created": datetime.now().isoformat(timespec="seconds")})
    _save(NOTES_FILE, notes)
    return f"Note saved for '{course_name}'."


if __name__ == "__main__":
    # quick manual check, without any LLM
    # (since stage 3 the functions are wrapped with @tool, so they are called with .invoke)
    print("today:", get_today.invoke({}))
    print(add_course.invoke({"name": "Linear Algebra", "lecturer": "Dr. Levi", "credits": 4}))
    print("courses:", get_courses.invoke({}))
    print("AI-Driven Programming:", get_assignments.invoke({"course_name": "AI-Driven Programming"}))
    print("Operating Systems:", get_assignments.invoke({"course_name": "Operating Systems"}))
    print(add_assignment.invoke({"course_name": "Linear Algebra", "title": "HW1", "due_date": "15.1", "weight": 10}))
    print(add_assignment.invoke({"course_name": "Linear Algebra", "title": "HW1", "due_date": "2027-01-12", "weight": 10}))
    print("Linear Algebra:", get_assignments.invoke({"course_name": "Linear Algebra"}))
    print("next 30 days:", get_upcoming_deadlines.invoke({"days": 30}))
    print(add_note.invoke({"course_name": "Linear Algebra", "note": "the exam is open book"}))
