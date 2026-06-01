# ============================================================
# PROJECT 1 — Employee Data Processing API
# Built with FastAPI + Pydantic
# This is the same concept as a webMethods IS REST service
# but written in Python
# ============================================================

# FastAPI is the framework — like webMethods IS for REST services
# It handles routing, validation, and responses automatically
from fastapi import FastAPI, HTTPException

# Pydantic is for data validation — like IS document type / spec
# It checks that incoming data has the right fields and types
from pydantic import BaseModel, EmailStr, Field

# These are Python standard libraries — no install needed
from typing import Optional  # for optional fields
import json                  # to read/write JSON files (our "database")
import uuid                  # to generate unique IDs
from datetime import datetime  # to get current date/time

# ============================================================
# STEP 1: CREATE THE FASTAPI APP
# This is like creating an IS package — it's the container
# for all your services (routes/endpoints)
# ============================================================
app = FastAPI(
    title="Employee Data Processing API",
    description="A REST API to manage employee records. "
                "Built with FastAPI + Pydantic. "
                "Equivalent to a webMethods IS REST flow service.",
    version="1.0.0"
)

# ============================================================
# STEP 2: DEFINE DATA MODELS (like IS Document Types / Specs)
# Pydantic models define:
#   - what fields are allowed
#   - what type each field must be
#   - which fields are optional
#   - default values
# If someone sends wrong data → FastAPI auto-rejects it with 422
# ============================================================

class EmployeeCreate(BaseModel):
    """
    Model for creating a new employee.
    This is what the caller SENDS to us (input spec).
    Like IS input document type.
    """
    name: str = Field(
        ...,                    # ... means REQUIRED — no default
        min_length=2,           # must be at least 2 characters
        max_length=100,         # must be at most 100 characters
        example="Arjun Kumar"   # shown in Swagger docs
    )
    email: str = Field(
        ...,
        example="arjun.kumar@company.com"
    )
    department: str = Field(
        ...,
        example="Integration"
    )
    salary: float = Field(
        ...,
        gt=0,                   # gt = greater than 0 (must be positive)
        example=600000.0
    )
    role: str = Field(
        ...,
        example="Developer"
    )
    # Optional field — caller doesn't have to send this
    # If not sent, it defaults to None
    phone: Optional[str] = Field(
        default=None,
        example="+91-9876543210"
    )


class EmployeeResponse(BaseModel):
    """
    Model for what we SEND BACK to the caller (output spec).
    Like IS output document type.
    This is the processed, enriched employee record.
    """
    id: str                    # unique ID we generate
    name: str
    email: str
    department: str
    salary: float
    role: str
    phone: Optional[str]
    # These fields are added by our processing logic:
    salary_grade: str          # A, B, C based on salary
    created_at: str            # timestamp when record was created
    status: str                # always "ACTIVE" for new employees


class EmployeeUpdate(BaseModel):
    """
    Model for updating an employee.
    All fields are Optional — caller only sends what they want to change.
    This is a PATCH pattern — partial update.
    """
    name: Optional[str] = None
    department: Optional[str] = None
    salary: Optional[float] = None
    role: Optional[str] = None
    phone: Optional[str] = None


# ============================================================
# STEP 3: DATABASE HELPER FUNCTIONS
# We use a JSON file as our database (simple, no setup needed)
# In a real project, you'd use JDBC → PostgreSQL/MySQL
# The concept is the same: read, write, update data
# ============================================================

DATABASE_FILE = "data/employees.json"

def read_database() -> dict:
    """
    Read all employee records from the JSON file.
    Like an IS JDBC Select adapter service.
    Returns a dict where keys are employee IDs.
    """
    try:
        with open(DATABASE_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        # File doesn't exist yet — return empty dict
        # This happens on first run before any employee is created
        return {}

def write_database(data: dict):
    """
    Write all employee records to the JSON file.
    Like an IS JDBC Insert/Update adapter service.
    """
    with open(DATABASE_FILE, "w") as f:
        # indent=2 makes the JSON file human-readable
        json.dump(data, f, indent=2)

def calculate_salary_grade(salary: float) -> str:
    """
    Business logic: classify salary into a grade.
    This is the 'processing' part — transforming raw data.
    Like an IS MAP step with a transformer.
    """
    if salary >= 1200000:    # 12 LPA and above
        return "A"
    elif salary >= 800000:   # 8-12 LPA
        return "B"
    elif salary >= 500000:   # 5-8 LPA
        return "C"
    else:                    # below 5 LPA
        return "D"


# ============================================================
# STEP 4: API ENDPOINTS (like IS flow services / REST resources)
#
# HTTP Methods:
#   GET    → retrieve data (like IS JDBC Select)
#   POST   → create new data (like IS JDBC Insert)
#   PUT    → replace entire record (full update)
#   PATCH  → update part of a record (partial update)
#   DELETE → remove data (like IS JDBC Delete)
#
# URL pattern: /employees/{employee_id}
#   /employees          → all employees
#   /employees/abc123   → specific employee with id abc123
# ============================================================


# --------------------------------------------------
# ENDPOINT 1: Health Check
# GET /health
# Always add this — tells callers the API is running
# Like IS /invoke/pub.service:ping
# --------------------------------------------------
@app.get("/health")
def health_check():
    """
    Simple health check endpoint.
    Returns 200 OK if the service is running.
    """
    return {
        "status": "healthy",
        "service": "Employee Data Processing API",
        "timestamp": datetime.now().isoformat()
    }


# --------------------------------------------------
# ENDPOINT 2: Create Employee
# POST /employees
# Caller sends employee data → we validate, process, store, return
# Like IS flow: receive input → MAP → JDBC Insert → return output
# --------------------------------------------------
@app.post(
    "/employees",
    response_model=EmployeeResponse,  # enforce output shape
    status_code=201                   # 201 = Created (not 200)
)
def create_employee(employee: EmployeeCreate):
    """
    Create a new employee record.

    What happens step by step:
    1. FastAPI validates incoming JSON against EmployeeCreate model
    2. If invalid → auto-reject with 422 Unprocessable Entity
    3. If valid → our code runs
    4. We enrich the data (add ID, grade, timestamp)
    5. We store to JSON file
    6. We return the full record as EmployeeResponse
    """

    # Read current database
    db = read_database()

    # Check for duplicate email — business validation
    # Like an IS BRANCH checking a condition
    for existing in db.values():
        if existing["email"] == employee.email:
            # HTTPException is like IS throwing an ISRuntimeException
            # status_code=400 tells caller "your request was wrong"
            raise HTTPException(
                status_code=400,
                detail=f"Employee with email '{employee.email}' already exists."
            )

    # Generate unique ID — like IS contextId
    employee_id = str(uuid.uuid4())

    # Process the data — add computed fields
    # This is the "integration" logic — transforming and enriching
    processed_employee = {
        "id": employee_id,
        "name": employee.name,
        "email": employee.email,
        "department": employee.department,
        "salary": employee.salary,
        "role": employee.role,
        "phone": employee.phone,
        # Computed fields — added by our processing:
        "salary_grade": calculate_salary_grade(employee.salary),
        "created_at": datetime.now().isoformat(),
        "status": "ACTIVE"
    }

    # Store in database
    db[employee_id] = processed_employee
    write_database(db)

    print(f"[CREATE] New employee created: {employee.name} | ID: {employee_id}")

    # Return the processed record
    # FastAPI auto-converts dict to JSON using EmployeeResponse model
    return processed_employee


# --------------------------------------------------
# ENDPOINT 3: Get All Employees
# GET /employees
# Returns list of all employees with optional filtering
# Like IS JDBC Select with optional WHERE clause
# --------------------------------------------------
@app.get("/employees")
def get_all_employees(
    department: Optional[str] = None,   # query param: ?department=Integration
    salary_grade: Optional[str] = None  # query param: ?salary_grade=A
):
    """
    Get all employees.
    Optional query params to filter results.

    Examples:
      GET /employees                         → all employees
      GET /employees?department=Integration  → only Integration dept
      GET /employees?salary_grade=A          → only grade A earners
    """
    db = read_database()

    # Convert dict values to list
    employees = list(db.values())

    # Apply filters if provided — like IS BRANCH + conditional logic
    if department:
        employees = [e for e in employees if e["department"].lower() == department.lower()]

    if salary_grade:
        employees = [e for e in employees if e["salary_grade"] == salary_grade.upper()]

    return {
        "total": len(employees),
        "employees": employees
    }


# --------------------------------------------------
# ENDPOINT 4: Get Single Employee
# GET /employees/{employee_id}
# Like IS JDBC Select with WHERE id = ?
# --------------------------------------------------
@app.get("/employees/{employee_id}", response_model=EmployeeResponse)
def get_employee(employee_id: str):
    """
    Get a single employee by their ID.
    Returns 404 if not found — standard REST convention.
    """
    db = read_database()

    # Check if employee exists
    if employee_id not in db:
        raise HTTPException(
            status_code=404,
            detail=f"Employee with ID '{employee_id}' not found."
        )

    return db[employee_id]


# --------------------------------------------------
# ENDPOINT 5: Update Employee (partial)
# PATCH /employees/{employee_id}
# Only updates the fields the caller sends
# Like IS JDBC Dynamic adapter service
# --------------------------------------------------
@app.patch("/employees/{employee_id}", response_model=EmployeeResponse)
def update_employee(employee_id: str, updates: EmployeeUpdate):
    """
    Partially update an employee record.
    Only the fields you send will be updated.
    Other fields stay unchanged.
    """
    db = read_database()

    if employee_id not in db:
        raise HTTPException(
            status_code=404,
            detail=f"Employee with ID '{employee_id}' not found."
        )

    employee = db[employee_id]

    # Apply only the fields that were sent (not None)
    # model_dump() converts Pydantic model to dict
    # exclude_none=True skips fields that are None
    update_data = updates.model_dump(exclude_none=True)

    for field, value in update_data.items():
        employee[field] = value

    # Recalculate salary grade if salary was updated
    if "salary" in update_data:
        employee["salary_grade"] = calculate_salary_grade(employee["salary"])

    # Add update timestamp
    employee["updated_at"] = datetime.now().isoformat()

    # Save back to database
    db[employee_id] = employee
    write_database(db)

    print(f"[UPDATE] Employee updated: {employee['name']} | Fields: {list(update_data.keys())}")

    return employee


# --------------------------------------------------
# ENDPOINT 6: Delete Employee
# DELETE /employees/{employee_id}
# Like IS JDBC Delete adapter service
# --------------------------------------------------
@app.delete("/employees/{employee_id}")
def delete_employee(employee_id: str):
    """
    Delete an employee by ID.
    Returns confirmation message on success.
    """
    db = read_database()

    if employee_id not in db:
        raise HTTPException(
            status_code=404,
            detail=f"Employee with ID '{employee_id}' not found."
        )

    deleted_name = db[employee_id]["name"]
    del db[employee_id]
    write_database(db)

    print(f"[DELETE] Employee deleted: {deleted_name} | ID: {employee_id}")

    return {
        "message": f"Employee '{deleted_name}' deleted successfully.",
        "deleted_id": employee_id
    }


# --------------------------------------------------
# ENDPOINT 7: Department Summary
# GET /departments/summary
# Aggregated report — like IS flow service calling multiple
# JDBC selects and combining results
# --------------------------------------------------
@app.get("/departments/summary")
def department_summary():
    """
    Returns a summary of employees grouped by department.
    Shows count, average salary, and grade distribution per department.
    This is a data aggregation endpoint — no direct DB equivalent,
    logic is written in Python.
    """
    db = read_database()
    employees = list(db.values())

    if not employees:
        return {"message": "No employees found.", "departments": {}}

    # Group by department using a dict
    departments = {}
    for emp in employees:
        dept = emp["department"]
        if dept not in departments:
            departments[dept] = {
                "department": dept,
                "employee_count": 0,
                "total_salary": 0,
                "grade_breakdown": {"A": 0, "B": 0, "C": 0, "D": 0},
                "employees": []
            }
        departments[dept]["employee_count"] += 1
        departments[dept]["total_salary"] += emp["salary"]
        departments[dept]["grade_breakdown"][emp["salary_grade"]] += 1
        departments[dept]["employees"].append(emp["name"])

    # Calculate averages
    for dept_data in departments.values():
        dept_data["average_salary"] = round(
            dept_data["total_salary"] / dept_data["employee_count"], 2
        )
        del dept_data["total_salary"]  # remove raw total, keep average

    return {
        "total_departments": len(departments),
        "departments": list(departments.values())
    }


# ============================================================
# STEP 5: RUN THE SERVER
# This block runs only when you execute: python main.py
# It starts the uvicorn server on port 8000
# Like starting Integration Server
# ============================================================
if __name__ == "__main__":
    import uvicorn
    # host="0.0.0.0" means accept connections from any IP
    # reload=True means auto-restart when you save a file change
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
