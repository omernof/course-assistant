# Course Assistant - חלק 2 (MCP)

עוזר לניהול קורסים ומטלות בשפה טבעית. בחלק 1 שבעת הכלים ישבו בתוך הקוד של הסוכן, ובחלק 2 הם עברו לשרת MCP (`mcp_server.py`), וכל קליינט שמתחבר לשרת יכול להשתמש בהם: הלולאה הידנית שלנו, הסוכן עם LangChain ו-Claude Desktop. הבדיקות של קורס כפול ומטלה יתומה נמצאות בתוך הכלים בשרת, ולכן הן עובדות לא משנה איזה קליינט מתחבר.

הקוד של חלק 1 (`tools.py`, `manual_loop.py`) נמצא בהיסטוריה של git.

## התקנה

```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

אם מותקנת אצלכם `langchain-mcp-adapters`, צריך להסיר אותה (`pip uninstall langchain-mcp-adapters`), כי היא לא עובדת עם גרסה 2 של MCP. במקומה משתמשים ב-`langchain.mcp`, שמגיעה עם `langchain[mcp]`.

בדיקה שההתקנה תקינה (מדפיס `OK`, עם אזהרת beta שהיא תקינה):

```
python -c "from mcp.server import MCPServer; from langchain.mcp import MCPAdapter; print('OK')"
```

יוצרים בתיקייה הראשית קובץ `.env` עם המפתח (הקובץ לא עולה ל-git):

```
ANTHROPIC_API_KEY=your-key-here
```

## הרצה, לפי הסדר

### 1. השרת ב-streamable-http

בחלון טרמינל נפרד, והוא נשאר לרוץ:

```
python mcp_server.py
```

השרת מאזין על `http://localhost:8001/mcp`. שלבים 2 ו-3 מתחברים אליו, ולכן הוא צריך לרוץ לפניהם. שינוי בקוד השרת נכנס לתוקף רק אחרי שעוצרים אותו (Ctrl+C) ומריצים מחדש.

### 2. גילוי הכלים

```
python discover_tools.py
```

מדפיס את שבעת הכלים שהשרת חושף, ולכל אחד את השם, התיאור (מה-docstring) וה-schema (מה-type hints).

### 3. הלולאה הידנית מול Anthropic

```
python mcp_loop.py
python mcp_loop.py "מה צריך להגיש השבוע?"
```

לולאת tool calling עם ה-SDK של anthropic, כשהכלים מגיעים מהשרת (`list_tools`) ומופעלים עם `session.call_tool`. בלי פרמטרים היא מריצה את שתי השאלות של שלב 3. בכל קריאה לכלי מודפסים שם הכלי, הפרמטרים, `result.content` כמו שהוא, ומה נשלח ל-LLM.

### 4. הסוכן עם LangChain (stdio)

הסוכן מפעיל את השרת בעצמו ב-stdio, ולכן לא צריך להריץ את השרת לפני כן:

```
python agent.py              # צ'אט עם זיכרון, עד שכותבים exit
python agent.py --stage4     # שש הבקשות של שלב 4, כל אחת בשיחה חדשה, ובסוף בדיקה של הקבצים
```

בצ'אט כל בקשה נשלחת לסוכן יחד עם כל ההודעות הקודמות, ובכל סבב מודפס כמה הודעות נשלחו. הזיכרון נמצא בקליינט, ולכן אחרי הרצה מחדש השיחה מתחילה מאפס.

### 5. Claude Desktop

Claude Desktop מריץ את השרת בעצמו ב-stdio (`python mcp_server.py stdio`). מוסיפים לקובץ `claude_desktop_config.json` את הבלוק הבא, בלי למחוק הגדרות שכבר יש בקובץ, ומתאימים את הנתיבים למחשב שלכם:

```json
{
  "mcpServers": {
    "courses": {
      "command": "C:\\...\\course-assistant\\.venv\\Scripts\\python.exe",
      "args": ["C:\\...\\course-assistant\\mcp_server.py", "stdio"]
    }
  }
}
```

אחר כך יוצאים מ-Claude Desktop לגמרי (לא רק סוגרים את החלון, כי הוא ממשיך לרוץ ליד השעון) ופותחים מחדש. כדאי לערוך את הקובץ כשהתוכנה סגורה, כי היא שומרת אותו מחדש כשהיא נסגרת ועלולה לדרוס את השינוי.

### הדגמה של הבאג מחלק 1

```
python bug_demo.py
```

קורא ישירות ל-`add_course` ול-`add_assignment` מתוך `mcp_server.py`, על עותק זמני של `data/`, ומראה שהכלים דוחים קורס כפול ומטלה לקורס שלא קיים. הקבצים האמיתיים לא משתנים.

## מבנה

| קובץ | מה יש בו |
|---|---|
| `mcp_server.py` | שרת MCP עם `MCPServer` ושבעת הכלים עם `@mcp.tool()`. בלי פרמטר רץ ב-streamable-http על פורט 8001, ועם `stdio` רץ ב-stdio |
| `discover_tools.py` | קליינט שמדפיס את השם, התיאור וה-schema של כל כלי |
| `mcp_loop.py` | לולאת tool calling מול Anthropic, עם הכלים מהשרת. כולל את התיקון של הבאג משלב 3 |
| `agent.py` | סוכן עם `create_agent` של LangChain, שמקבל את הכלים דרך `MCPAdapter` ב-stdio |
| `bug_demo.py` | הדגמה של הבדיקות בכלים בלי LLM |
| `data/courses.json`, `data/assignments.json` | הנתונים. השתנו רק דרך הכלים |
| `data/notes.json` | נוצר על ידי `add_note`, לא נכנס ל-git |
| `screenshots/` | צילום הבאג משלב 3, ובקשת האישור והתשובה מ-Claude Desktop |
| `submission.pdf` | דף ההגשה של חלק 1 |
| `submission2.pdf` | דף ההגשה של חלק 2 |

את קבצי הנתונים לא עורכים ביד, כל שינוי עובר דרך הכלים.
