
import os
import time
import logging
import secrets

from typing import Optional

from dotenv import load_dotenv

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    status,
    Request,
)

from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel, Field


# Load secret values from the .env file
load_dotenv()

API_KEY = os.getenv("API_KEY")

# Stop the application if the API key is missing
if not API_KEY:
    raise RuntimeError("API_KEY is missing from the .env file")


# 2. CREATE FASTAPI APPLICATION


app = FastAPI(
    title="University Student Management API",
    description="A simple API demonstrating security, middleware and CORS.",
    version="1.0.0"
)

# 3. CONFIGURE LOGGING


# Display request information in the terminal
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


# 4. CORS CONFIGURATION


# Allow trusted frontend applications to communicate
# with our FastAPI backend.

app.add_middleware(
    CORSMiddleware,

    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000"
    ],

    allow_credentials=False,

    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "DELETE"
    ],

    allow_headers=[
        "Content-Type",
        "X-API-Key"
    ]
)


# 5. MIDDLEWARE - REQUEST LOGGING AND PROCESS TIME


@app.middleware("http")
async def log_requests(request: Request, call_next):

    # Record the time when the request arrives
    start_time = time.perf_counter()

    # Send the request to the endpoint
    response = await call_next(request)

    # Calculate how long the request took
    process_time = time.perf_counter() - start_time

    # Add processing time to the response headers
    response.headers["X-Process-Time"] = str(
        round(process_time, 4)
    )

    # Log the request details
    logger.info(
        "%s %s - Status: %s - Time: %.4fs",
        request.method,
        request.url.path,
        response.status_code,
        process_time
    )

    return response


# 6. SECURITY - API KEY AUTHENTICATION


# Tell FastAPI to expect an API key in the request header.
# The header name will be X-API-Key.

api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


def verify_api_key(
    api_key: Optional[str] = Depends(api_key_header)
):
    """
    Check whether the client provided a valid API key.
    """

    # Reject requests without an API key
    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key is missing"
        )

    # Compare the supplied key with the secret key
    if not secrets.compare_digest(api_key, API_KEY):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key"
        )

    # Authentication successful
    return api_key


# =====================================================
# 7. PYDANTIC MODELS
# =====================================================

# Model for registering a new student

class StudentCreate(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=100,
        description="Student full name"
    )

    email: str = Field(
        min_length=5,
        max_length=150
    )

    age: int = Field(
        ge=16,
        le=100
    )

    course: str = Field(
        min_length=2,
        max_length=100
    )


# Model for updating existing student information

class StudentUpdate(BaseModel):

    name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    email: Optional[str] = Field(
        default=None,
        min_length=5,
        max_length=150
    )

    age: Optional[int] = Field(
        default=None,
        ge=16,
        le=100
    )

    course: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=100
    )


# =====================================================
# 8. TEMPORARY STUDENT DATABASE
# =====================================================

# We use a Python dictionary instead of SQL for now.
# Data will disappear when the application restarts.

students = {}

next_student_id = 1


# =====================================================
# 9. PUBLIC ENDPOINTS
# =====================================================

# Anyone can access this endpoint without an API key.

@app.get("/", tags=["Public"])
def home():

    return {
        "message": "Welcome to University Student Management API",
        "documentation": "/docs",
        "security": "Protected endpoints require an API key"
    }


@app.get("/health", tags=["Public"])
def health_check():

    return {
        "status": "running",
        "message": "API is working correctly"
    }


# =====================================================
# 10. PROTECTED ENDPOINTS
# =====================================================

# Every endpoint below requires a valid API key.


# GET - Retrieve all students

@app.get(
    "/students",
    tags=["Students"],
    dependencies=[Depends(verify_api_key)]
)
def get_students():

    return {
        "total_students": len(students),
        "students": list(students.values())
    }


# GET - Retrieve one student by ID

@app.get(
    "/students/{student_id}",
    tags=["Students"],
    dependencies=[Depends(verify_api_key)]
)
def get_student(student_id: int):

    student = students.get(student_id)

    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )

    return student


# POST - Register a new student

@app.post(
    "/students",
    tags=["Students"],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_api_key)]
)
def create_student(student: StudentCreate):

    global next_student_id

    new_student = {
        "id": next_student_id,
        **student.model_dump()
    }

    students[next_student_id] = new_student

    next_student_id += 1

    return {
        "message": "Student registered successfully",
        "student": new_student
    }


# PUT - Update student information

@app.put(
    "/students/{student_id}",
    tags=["Students"],
    dependencies=[Depends(verify_api_key)]
)
def update_student(
    student_id: int,
    student: StudentUpdate
):

    existing_student = students.get(student_id)

    if existing_student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )

    # Get only the fields supplied by the client
    update_data = student.model_dump(exclude_unset=True)

    # Prevent optional fields from replacing existing data
    for field, value in update_data.items():

        if value is not None:
            existing_student[field] = value

    return {
        "message": "Student updated successfully",
        "student": existing_student
    }


# DELETE - Remove a student

@app.delete(
    "/students/{student_id}",
    tags=["Students"],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(verify_api_key)]
)
def delete_student(student_id: int):

    student = students.get(student_id)

    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )

    del students[student_id]

    return {
        "message": "Student deleted successfully",
        "deleted_student": student
    }


# =====================================================
# END OF APPLICATION
# =====================================================
