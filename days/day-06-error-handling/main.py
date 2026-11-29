"""
FastAPI Error Handling Demo

Run:  fastapi dev main.py      (or: uvicorn main:app --reload)
Docs: http://127.0.0.1:8000/docs
"""

import logging

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("app")

app = FastAPI(title="Error Handling Demo")

# In-memory "database"
students: dict[int, dict] = {
    1: {"name": "Amina", "email": "amina@example.com"},
    2: {"name": "Brian", "email": "brian@example.com"},
}


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class StudentCreate(BaseModel):
    full_name: str = Field(min_length=2)
    email: EmailStr
    age: int = Field(ge=16, le=100)


class ErrorResponse(BaseModel):
    error: str
    message: str


# ---------------------------------------------------------------------------
# Custom exceptions (domain errors, no HTTP knowledge)
# ---------------------------------------------------------------------------
class StudentNotFoundError(Exception):
    def __init__(self, student_id: int):
        self.student_id = student_id


class DuplicateEmailError(Exception):
    def __init__(self, email: str):
        self.email = email


# ---------------------------------------------------------------------------
# Exception handlers (translate exceptions into HTTP responses)
# ---------------------------------------------------------------------------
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
    """Reshape Pydantic's 422 errors into a cleaner format."""
    errors = [
        {"field": ".".join(str(p)
                           for p in err["loc"][1:]), "message": err["msg"]}
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"success": False, "errors": errors},
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Make every HTTPException (including unknown routes) use one format."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "error": exc.detail},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Catch-all: log the details, send a vague message to the client."""
    logger.exception("Unhandled error on %s %s",
                     request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "internal_server_error",
            "message": "Something went wrong on our side.",
        },
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get(
    "/students/{student_id}",
    responses={404: {"model": ErrorResponse,
                     "description": "Student not found"}},
)
def get_student(student_id: int):
    if student_id not in students:
        raise StudentNotFoundError(student_id)
    return students[student_id]


@app.post(
    "/students",
    status_code=status.HTTP_201_CREATED,
    responses={
        409: {"model": ErrorResponse, "description": "Email already registered"}
    },
)
def create_student(data: StudentCreate):
    if any(s["email"] == data.email for s in students.values()):
        raise DuplicateEmailError(data.email)
    new_id = max(students, default=0) + 1
    students[new_id] = {"name": data.full_name, "email": data.email}
    return {"id": new_id, **students[new_id]}


@app.delete("/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(student_id: int):
    if student_id not in students:
        raise HTTPException(status_code=404, detail="Student not found")
    del students[student_id]


@app.get("/crash")
def crash():
    """Deliberate bug to demonstrate the catch-all 500 handler."""
    return 1 / 0
