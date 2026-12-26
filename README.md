# Course Assistant - חלק 1 (Tool Calling)

עוזר לניהול קורסים ומטלות בשפה טבעית, שרץ בטרמינל. ה-LLM מקבל שבעה כלים שקוראים וכותבים לקבצי JSON, ומחליט לבד באילו מהם להשתמש ובאיזה סדר.

## התקנה

```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

יוצרים בתיקייה הראשית קובץ `.env` עם המפתח (הקובץ לא עולה ל-git):

```
ANTHROPIC_API_KEY=your-key-here
```

## הרצה

הסוכן עם LangChain ושבעת הכלים:

```
python agent.py                 # מצב אינטראקטיבי, כל שורה היא בקשה נפרדת, שורה ריקה יוצאת
python agent.py --stage3        # שש הבקשות של שלב 3
python agent.py --stage4        # בקשות 4 ו-5 שלוש פעמים כל אחת, עם בדיקה של הקבצים אחרי כל הרצה
python agent.py --stage6        # שתי הבקשות של שלב 6, כל אחת ב-invoke נפרד
python agent.py "מה צריך להגיש השבוע?"
```

על כל בקשה מודפסים הכלים שהופעלו לפי הסדר, מה כל כלי החזיר, כמה פניות היו ל-LLM, והתשובה הסופית.

הלולאה הידנית מול ה-SDK של Anthropic, עם שלושת כלי הקריאה. בלי פרמטרים היא מריצה את שתי השאלות של שלב 2:

```
python manual_loop.py
python manual_loop.py "what courses do I have?"
```

הדגמה של הבאג משלב 4 בלי LLM. הסקריפט קורא ישירות ל-`add_course` ול-`add_assignment` על עותק זמני של `data/`, כך שהקבצים האמיתיים לא משתנים:

```
python bug_demo.py
```

בדיקה ידנית של הכלים בלי LLM (שימו לב, היא כותבת לקבצים האמיתיים):

```
python tools.py
```

## מבנה

| קובץ | מה יש בו |
|---|---|
| `tools.py` | שבעת הכלים עם `@tool`. הנתיבים לקבצים נבנים עם `Path(__file__).parent` |
| `manual_loop.py` | לולאת tool calling שכתובה ביד עם ה-SDK של anthropic, סכימה כתובה ביד לשלושה כלים |
| `agent.py` | סוכן עם `create_agent` של LangChain |
| `bug_demo.py` | הדגמה של הבאג (קורס כפול ומטלה יתומה) בלי LLM |
| `data/courses.json`, `data/assignments.json` | הנתונים. התחילו מנתוני ההתחלה והשתנו רק דרך הכלים |
| `data/notes.json` | נוצר על ידי `add_note`, לא נכנס ל-git |
| `submission.pdf` | דף ההגשה |

את קבצי הנתונים לא עורכים ביד, כל שינוי עובר דרך הכלים.
