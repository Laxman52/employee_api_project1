# Project 1 — Employee Data Processing API

## What this is
A fully working REST API built in Python using FastAPI.
Same concept as a webMethods IS REST flow service — but in Python.

## webMethods → Python mapping
| webMethods IS          | This Project               |
|------------------------|----------------------------|
| IS Package             | The `employee_api/` folder |
| Flow Service           | Each `@app.get/post/...`   |
| IS Document Type       | Pydantic `BaseModel` class |
| JDBC Adapter Service   | `read_database()` / `write_database()` |
| MAP step               | Processing logic in each endpoint |
| BRANCH step            | `if` conditions in code    |
| ISRuntimeException     | `HTTPException`            |
| IS Admin /invoke URL   | `http://localhost:8000`    |
| Swagger Test page      | `http://localhost:8000/docs` |

---

## Setup (do this once)

**Step 1 — Make sure Python is installed**
```
python --version
```
Should show Python 3.10 or higher.

**Step 2 — Create virtual environment**
```
cd employee_api
python -m venv venv
```

**Step 3 — Activate virtual environment**
- Windows: `venv\Scripts\activate`
- Mac/Linux: `source venv/bin/activate`

You'll see `(venv)` in your terminal — that means it's active.

**Step 4 — Install dependencies**
```
pip install -r requirements.txt
```

**Step 5 — Run the server**
```
python main.py
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
```

---

## Test it

### Option A — Swagger UI (easiest, like IS Admin test page)
Open browser: `http://localhost:8000/docs`

You'll see every endpoint listed. Click any endpoint → "Try it out" → fill the form → Execute.
This is exactly like IS Admin → Packages → Browse Services → Test.

### Option B — Postman
1. Open Postman
2. Click Import
3. Select the file `postman_collection.json`
4. Run requests in order 1 through 15

### Option C — curl (terminal)
```bash
# Health check
curl http://localhost:8000/health

# Create employee
curl -X POST http://localhost:8000/employees \
  -H "Content-Type: application/json" \
  -d '{"name":"Arjun Kumar","email":"arjun@co.com","department":"Integration","salary":650000,"role":"Developer"}'

# Get all employees
curl http://localhost:8000/employees
```

---

## What to try after running it

1. **Send wrong data** — remove a required field, send salary as -1000, send a 1-letter name
   → See how Pydantic rejects it with a detailed error *before your code runs*

2. **Check the data file** — open `data/employees.json` after creating a few employees
   → See exactly what's stored (like reading the IS database directly)

3. **Use the filter params** — `GET /employees?department=Integration`
   → Same as IS JDBC Select with WHERE clause

4. **Update only salary** — PATCH with just `{"salary": 1200000}`
   → Watch salary_grade automatically change to A
   → Name, email, department unchanged

5. **Break it intentionally** — duplicate email, missing fields, wrong types
   → Understand what each error response looks like

---

## File structure
```
employee_api/
├── main.py              ← All the code (read this carefully)
├── requirements.txt     ← Dependencies
├── postman_collection.json  ← Import into Postman
├── README.md            ← This file
└── data/
    └── employees.json   ← Auto-created when you add first employee
```

---

## Concepts you just saw in action

- **FastAPI** = IS (runs your services, handles HTTP)
- **Pydantic** = IS Document Types (validates data shape)
- **@app.post()** = IS flow service with REST directive
- **HTTPException(404)** = IS throwing error when record not found
- **JSON file** = database (same concept as IS JDBC, different storage)
- **Query params** = IS service input variables passed via URL
- **Response model** = IS output document type enforcing output shape
- **calculate_salary_grade()** = IS MAP step transformer

Once this is running and you've tested all 15 Postman requests,
you understand FastAPI and Pydantic completely.
Next step → add OpenAI API to one endpoint and make it intelligent.
