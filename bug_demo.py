"""Shows the stage 4 bug without the LLM: calls the write tools directly,
the way the agent would if it skipped get_courses.
Runs on a temporary copy of data/, so the real files are not touched."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import tools

sys.stdout.reconfigure(encoding="utf-8")

with tempfile.TemporaryDirectory() as tmp:
    tmp_data = Path(tmp) / "data"
    shutil.copytree(tools.DATA_DIR, tmp_data)
    tools.DATA_DIR = tmp_data
    tools.COURSES_FILE = tmp_data / "courses.json"
    tools.ASSIGNMENTS_FILE = tmp_data / "assignments.json"
    tools.NOTES_FILE = tmp_data / "notes.json"

    print("request 4 - add_course('אתיקה') again:")
    print("  ", tools.add_course.invoke({"name": "אתיקה", "lecturer": "ד״ר דוד שטטר", "credits": 2}))
    print("request 5 - add_assignment to 'מערכות הפעלה':")
    print("  ", tools.add_assignment.invoke({"course_name": "מערכות הפעלה", "title": "תרגיל 1",
                                             "due_date": "2027-01-20", "weight": 5}))

    print("\ncourses.json now:")
    for c in json.loads(tools.COURSES_FILE.read_text(encoding="utf-8")):
        print("  ", c)
    print("assignments.json now:")
    for a in json.loads(tools.ASSIGNMENTS_FILE.read_text(encoding="utf-8")):
        print("  ", a)
