# FastAPI Error Handling
 
Notes and a working example from my study session on handling errors in FastAPI.
 
**Date:** 2026-11-29
 
## What I learned
 
- How FastAPI turns raised exceptions into HTTP responses
- Using `HTTPException` with the right status codes
- How automatic validation errors (422) work, and how to customize them
- Writing custom exceptions with dedicated handlers
- Overriding the default `HTTPException` handler for a consistent error format
- Catching unexpected errors (500) without leaking internals
- Raising errors inside dependencies, and cleanup with `yield`
- Documenting error responses in Swagger with `responses=`
- Testing failure paths with `TestClient`
## Setup
 
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install "fastapi[standard]" email-validator pytest httpx
```
 
## Project structure
 
```
.
├── main.py
├── test_main.py
└── README.md
```
 
## The code
 
### `main.py`
 
```python
import logging
 
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field
from starlette.exceptions import HTTPException as StarletteHTTPException
 
logger = logging.getLogger("app")
app = FastAPI(title="Error Handling Demo")
 
# In-memory "database"
students: dict[int, dict] = {
    1: {"name": "Amina", "email": "amina@example.com"},
    2: {"name": "Brian", "email": "brian@example.com"},
}
 
 
# ---------- Models ----------
class StudentCreate(BaseModel):
    full_name: str = Field(min_length=2)
    email: EmailStr
    age: int = Field(ge=16, le=100)
 
 
class ErrorResponse(BaseModel):
    error: str
    message: str
 
 
# ---------- Custom exceptions ----------
class StudentNotFoundError(Exception):
    def __init__(self, student_id: int):
        self.student_id = student_id
 
 
class DuplicateEmailError(Exception):
    def __init__(self, email: str):
        self.email = email
 
 
# ---------- Exception handlers ----------
@app.exception_handler(StudentNotFoundError)
async def student_not_found_handler(request: Request, exc: StudentNotFoundError):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "error": "student_not_found",
            "message": f"Student {exc.student_id} does not exist",
        },
    )
 
 
@app.exception_handler(DuplicateEmailError)
async def duplicate_email_handler(request: Request, exc: DuplicateEmailError):
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={
            "error": "duplicate_email",
            "message": f"{exc.email} is already registered",
        },
    )
 
 
@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    errors = [
        {"field": ".".join(str(p) for p in err["loc"][1:]), "message": err["msg"]}
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"success": False, "errors": errors},
    )
 
 
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "error": exc.detail},
    )
 
 
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "internal_server_error",
            "message": "Something went wrong on our side.",
        },
    )
 
 
# ---------- Routes ----------
@app.get(
    "/students/{student_id}",
    responses={404: {"model": ErrorResponse, "description": "Student not found"}},
)
def get_student(student_id: int):
    if student_id not in students:
        raise StudentNotFoundError(student_id)
    return students[student_id]
 
 
@app.post(
    "/students",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse, "description": "Email already registered"}},
)
def create_student(data: StudentCreate):
    if any(s["email"] == data.email for s in students.values()):
        raise DuplicateEmailError(data.email)
    new_id = max(students) + 1
    students[new_id] = {"name": data.full_name, "email": data.email}
    return {"id": new_id, **students[new_id]}
 
 
@app.delete("/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(student_id: int):
    if student_id not in students:
        raise HTTPException(status_code=404, detail="Student not found")
    del students[student_id]
 
 
@app.get("/crash")
def crash():
    return 1 / 0  # triggers the catch-all 500 handler
```
 
### `test_main.py`
 
```python
from fastapi.testclient import TestClient
 
from main import app
 
# raise_server_exceptions=False lets us test the 500 handler's response
client = TestClient(app, raise_server_exceptions=False)
 
 
def test_get_student_ok():
    assert client.get("/students/1").status_code == 200
 
 
def test_student_not_found():
    r = client.get("/students/999")
    assert r.status_code == 404
    assert r.json()["error"] == "student_not_found"
 
 
def test_validation_error():
    r = client.post("/students", json={"full_name": "A", "email": "bad", "age": 5})
    assert r.status_code == 422
    assert r.json()["success"] is False
 
 
def test_duplicate_email():
    payload = {"full_name": "Amina Test", "email": "amina@example.com", "age": 20}
    r = client.post("/students", json=payload)
    assert r.status_code == 409
 
 
def test_unknown_route_uses_custom_format():
    r = client.get("/nope")
    assert r.status_code == 404
    assert r.json()["success"] is False
 
 
def test_unhandled_error_returns_500():
    r = client.get("/crash")
    assert r.status_code == 500
    assert r.json()["error"] == "internal_server_error"
```
 
## Run it
 
```bash
fastapi dev main.py          # or: uvicorn main:app --reload
```
 
- App: http://127.0.0.1:8000
- Swagger docs: http://127.0.0.1:8000/docs
Run the tests:
 
```bash
pytest -v
```
 
## Try the errors
 
```bash
# 404 - custom exception
curl -i http://127.0.0.1:8000/students/99
 
# 422 - validation failure (custom format)
curl -i -X POST http://127.0.0.1:8000/students \
  -H "Content-Type: application/json" \
  -d '{"full_name": "A", "email": "nope", "age": 5}'
 
# 409 - duplicate email
curl -i -X POST http://127.0.0.1:8000/students \
  -H "Content-Type: application/json" \
  -d '{"full_name": "Amina Again", "email": "amina@example.com", "age": 20}'
 
# 404 - unknown route (goes through the HTTPException handler)
curl -i http://127.0.0.1:8000/nope
 
# 500 - unexpected crash
curl -i http://127.0.0.1:8000/crash
```
 
## Status code cheat sheet
 
| Code | Meaning | When to use |
|------|---------|-------------|
| 400 | Bad Request | Malformed or logically invalid input |
| 401 | Unauthorized | Not logged in / bad credentials |
| 403 | Forbidden | Logged in but not allowed |
| 404 | Not Found | Resource doesn't exist |
| 409 | Conflict | Duplicate resource (e.g. email already used) |
| 422 | Unprocessable Entity | Validation failed (automatic in FastAPI) |
| 429 | Too Many Requests | Rate limiting |
| 500 | Internal Server Error | Unexpected bug on the server |
| 502 | Bad Gateway | Upstream service returned a bad response |
| 503 | Service Unavailable | Database or upstream service is down |
| 504 | Gateway Timeout | Upstream service timed out |
 
## Quick reference
 
| I want to... | Use |
|---|---|
| Return an error from a route | `raise HTTPException(status_code, detail)` |
| Reshape validation errors | `@app.exception_handler(RequestValidationError)` |
| Reshape all HTTP errors | `@app.exception_handler(StarletteHTTPException)` |
| Create domain-specific errors | Custom exception class + `@app.exception_handler` |
| Catch unexpected crashes | `@app.exception_handler(Exception)` or middleware |
| Fail early on auth | Raise inside a dependency |
| Show errors in Swagger | `responses={404: {...}}` |
 
## Best practices
 
1. Use the correct status code. Never return `200` with `{"error": ...}`.
2. Keep one consistent error format across the whole API.
3. Never leak stack traces, SQL, or file paths to clients.
4. Log details server-side; send a vague message to the client.
5. Prefer custom domain exceptions over `HTTPException` in deep service code.
6. Roll back database transactions on failure.
7. For logins, say "Invalid credentials" rather than revealing which part was wrong.
8. Use timeouts and specific `except` clauses for external calls. No bare `except:`.
9. Document error responses with `responses=`.
10. Test the failure paths as much as the happy paths.
## Practice exercises
 
- [ ] Build GET, PUT, and DELETE for `/students/{id}` that return 404 when missing
- [ ] Add a POST that returns 409 for a duplicate email
- [ ] Move the 404 logic into a custom `StudentNotFoundError` and handler
- [ ] Override the 422 handler to return `{"field": ..., "message": ...}`
- [ ] Add a catch-all 500 handler and trigger it with `1/0`
- [ ] Write `TestClient` tests for each error type
- [ ] Add an API-key dependency that raises 403
## Resources
 
- [FastAPI: Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/)
- [FastAPI: Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [MDN: HTTP response status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status)
 
