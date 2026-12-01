# Day 10 – FastAPI Security Fundamentals, Middleware and CORS

## Project: University Student Management API

**Date:** 1 December 2026  
**Technology:** Python, FastAPI, Pydantic  
**Level:** Beginner  
**Focus:** API Security, Middleware, Dependencies and Cross-Origin Resource Sharing (CORS)

---

## 1. Project Overview

Today's project focuses on understanding how to secure and manage a FastAPI application using three important concepts:

1. Security Fundamentals
2. Middleware
3. Cross-Origin Resource Sharing (CORS)

We developed a simple University Student Management API that allows users to register, retrieve, update and delete student records while protecting sensitive endpoints using API key authentication.

The project also implements middleware for logging HTTP requests and measuring request processing time.

---

## 2. Learning Objectives

By the end of this project, I learned how to:

- Understand authentication and authorization.
- Implement API key authentication.
- Use FastAPI security utilities.
- Protect endpoints using dependency injection.
- Understand how HTTP middleware works.
- Create custom middleware using `@app.middleware("http")`.
- Access request information using the `Request` object.
- Process requests using `call_next()`.
- Add custom headers to HTTP responses.
- Configure CORS using `CORSMiddleware`.
- Manage secret information using environment variables.
- Handle HTTP errors using `HTTPException`.

---

# 3. Security Fundamentals

Security is important when developing APIs because not every user should have access to every resource.

### 3.1 Authentication

Authentication is the process of verifying the identity of a user or client.

Example:

A university administrator provides an API key before accessing student records. The application checks whether the supplied key is valid.

### 3.2 Authorization

Authorization determines what an authenticated user is allowed to do.

Example:

- An administrator can register and delete students.
- A student can view their own records.
- A lecturer can access student academic information.

**Difference:**

| Authentication | Authorization |
|---|---|
| Who are you? | What can you access? |
| Verifies identity | Checks permissions |
| Happens before access is granted | Determines permitted actions |

### 3.3 API Key Authentication

An API key is a secret token used to identify a client requesting access to an API.

In our project, we store the API key inside an environment variable.

`.env`

```env
API_KEY=university-secret-2026
```

We retrieve the secret using:

```python
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("API_KEY")
```

This prevents us from hardcoding sensitive information directly into our Python application.

### 3.4 FastAPI Security Dependencies

FastAPI provides security utilities such as `APIKeyHeader` for retrieving API keys from HTTP headers.

Our implementation:

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader
import secrets

api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


def verify_api_key(api_key: str = Depends(api_key_header)):

    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key is missing"
        )

    if not secrets.compare_digest(api_key, API_KEY):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key"
        )

    return api_key
```

**Important concepts:**

- `APIKeyHeader()` retrieves the API key from the request header.
- `Depends()` injects the result of another function.
- `HTTPException()` stops execution and returns an HTTP error.
- `401 Unauthorized` indicates missing or invalid authentication credentials.
- `403 Forbidden` indicates that access is refused.
- `secrets.compare_digest()` performs a timing-resistant comparison of secret values.

### 3.5 Protecting API Endpoints

We use FastAPI's dependency injection system to protect endpoints.

Example:

```python
@app.get(
    "/students",
    dependencies=[Depends(verify_api_key)]
)
def get_students():

    return {
        "students": list(students.values())
    }
```

Before executing `get_students()`, FastAPI executes `verify_api_key()`.

If authentication fails, the endpoint is not executed.

---

# 4. Middleware in FastAPI

Middleware is a function that processes requests before they reach the application endpoint and processes responses before they are returned to the client.

It is useful for:

- Request logging.
- Measuring processing time.
- Adding response headers.
- Request monitoring.
- Certain security-related processing.

### 4.1 How Middleware Works

The request follows this process:

1. Client sends an HTTP request.
2. Middleware receives the request.
3. Middleware executes code before the endpoint.
4. `call_next(request)` passes the request through the application.
5. The endpoint processes the request.
6. Middleware receives the response.
7. Middleware can modify the response.
8. Response is returned to the client.

### 4.2 Creating Custom Middleware

In our project, we implemented middleware to log requests and measure processing time.

```python
import time
import logging

from fastapi import Request

logger = logging.getLogger(__name__)


@app.middleware("http")
async def log_requests(request: Request, call_next):

    start_time = time.perf_counter()

    response = await call_next(request)

    process_time = time.perf_counter() - start_time

    response.headers["X-Process-Time"] = str(
        round(process_time, 4)
    )

    logger.info(
        "%s %s - Status: %s - Time: %.4fs",
        request.method,
        request.url.path,
        response.status_code,
        process_time
    )

    return response
```

### 4.3 Understanding the Important Components

| Component | Explanation |
|---|---|
| `@app.middleware("http")` | Registers custom HTTP middleware |
| `Request` | Provides access to incoming request information |
| `request.method` | Retrieves the HTTP method |
| `request.url.path` | Retrieves the requested URL path |
| `call_next(request)` | Passes the request to the next application component |
| `time.perf_counter()` | Measures elapsed time |
| `response.headers` | Allows modification of response headers |
| `return response` | Returns the processed response |

### 4.4 Custom Response Headers

Our middleware adds:

```python
response.headers["X-Process-Time"] = str(process_time)
```

This allows clients to inspect how long the server took to process a request.

Example:

```text
X-Process-Time: 0.0021
```

This is useful for monitoring application performance.

---

# 5. Cross-Origin Resource Sharing (CORS)

CORS stands for Cross-Origin Resource Sharing.

It is a browser security mechanism that allows a server to specify which external origins can access its resources.

### 5.1 Understanding Origins

An origin consists of:

- Protocol (HTTP or HTTPS).
- Domain or hostname.
- Port number.

For example:

```text
Frontend:
http://localhost:5173

Backend:
http://127.0.0.1:8000
```

These are different origins.

A browser may block frontend JavaScript from accessing the backend response unless the backend permits the frontend through CORS.

### 5.2 Configuring CORS in FastAPI

FastAPI provides `CORSMiddleware` from Starlette.

Our implementation:

```python
from fastapi.middleware.cors import CORSMiddleware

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
```

### 5.3 Understanding CORS Parameters

| Parameter | Purpose |
|---|---|
| `allow_origins` | Specifies trusted frontend origins |
| `allow_credentials` | Allows credentials such as cookies |
| `allow_methods` | Specifies permitted HTTP methods |
| `allow_headers` | Specifies permitted request headers |

**Important:** CORS does not provide authentication. It controls browser cross-origin access; it does not stop non-browser clients from sending requests.

For production applications, only trusted origins should be allowed.

---

# 6. Project Structure

```text
University_Student_API_Security/
│
├── main.py
├── requirements.txt
├── .env
├── .gitignore
│
└── README.md
```

| File | Responsibility |
|---|---|
| `main.py` | Contains the FastAPI application |
| `requirements.txt` | Contains project dependencies |
| `.env` | Stores the secret API key |
| `.gitignore` | Prevents sensitive files from being committed |
| `README.md` | Documents the project |

---

# 7. Project Implementation

The following code excerpts demonstrate how the concepts work together.

### 7.1 Creating the FastAPI Application

```python
from fastapi import FastAPI

app = FastAPI(
    title="University Student Management API",
    description="An API demonstrating security, middleware and CORS.",
    version="1.0.0"
)
```

### 7.2 Student Pydantic Model

We use Pydantic models to validate incoming student information.

```python
from pydantic import BaseModel, Field


class StudentCreate(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=100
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
```

### 7.3 Temporary Database

For this beginner project, we use a Python dictionary to store student records.

```python
students = {}

next_student_id = 1
```

This is temporary storage. Data disappears when the server restarts.

### 7.4 Registering a Student

```python
@app.post(
    "/students",
    status_code=201,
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
```

### 7.5 Retrieving Students

```python
@app.get(
    "/students",
    dependencies=[Depends(verify_api_key)]
)
def get_students():

    return {
        "total_students": len(students),
        "students": list(students.values())
    }
```

### 7.6 Updating Student Information

We use `model_dump(exclude_unset=True)` to retrieve only fields supplied by the client.

```python
update_data = student.model_dump(exclude_unset=True)

for field, value in update_data.items():

    if value is not None:
        existing_student[field] = value
```

### 7.7 Deleting a Student

```python
@app.delete(
    "/students/{student_id}",
    dependencies=[Depends(verify_api_key)]
)
def delete_student(student_id: int):

    student = students.get(student_id)

    if student is None:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    del students[student_id]

    return {
        "message": "Student deleted successfully"
    }
```

---

# 8. Installation and Running the Project

### Step 1: Create a virtual environment

```bash
python -m venv venv
```

### Step 2: Activate the environment (Windows)

```bash
venv\Scripts\activate
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure the API key

Create `.env`:

```env
API_KEY=university-secret-2026
```

### Step 5: Start the application

```bash
uvicorn main:app --reload
```

### Step 6: Open the API documentation

Swagger UI:

```text
http://127.0.0.1:8000/docs
```

ReDoc:

```text
http://127.0.0.1:8000/redoc
```

---

# 9. API Endpoints

| HTTP Method | Endpoint | Description | Authentication |
|---|---|---|---|
| GET | `/` | Welcome message | Public |
| GET | `/health` | Check API status | Public |
| GET | `/students` | Retrieve all students | Required |
| GET | `/students/{student_id}` | Retrieve one student | Required |
| POST | `/students` | Register a student | Required |
| PUT | `/students/{student_id}` | Update student | Required |
| DELETE | `/students/{student_id}` | Delete student | Required |

---

# 10. Testing the Application

Testing was performed using FastAPI Swagger UI.

### Test 1: Public endpoint

GET `/`

Expected result: HTTP 200 OK.

### Test 2: Accessing protected endpoint without API key

GET `/students`

Expected result: HTTP 401 Unauthorized.

### Test 3: Invalid API key

Expected result: HTTP 403 Forbidden.

### Test 4: Valid API key

Enter the API key through Swagger UI's Authorize option:

```text
university-secret-2026
```

Expected result: HTTP 200 OK.

### Test 5: Registering a student

POST `/students`

Expected result: HTTP 201 Created.

### Test 6: Middleware

Inspect the terminal logs and response headers.

Look for:

```text
X-Process-Time
```

### Test 7: CORS

Send a browser request from an approved frontend origin and inspect the response.

---

# 11. Important Security Lessons

1. Never hardcode production secrets in your Python source code.
2. Never upload `.env` files containing real credentials to GitHub.
3. Use HTTPS in production.
4. Protect sensitive endpoints using authentication.
5. Authentication and authorization are different concepts.
6. CORS is not a replacement for API authentication.
7. Avoid exposing secret API keys in publicly accessible frontend applications.
8. Use proper user authentication and role-based authorization when developing larger applications.

**Current project limitation:** Our application uses a single shared API key. It is a learning implementation, not a complete production user authentication system.

---

# 12. Official FastAPI Documentation

The following official documentation pages were used as learning references:

- [FastAPI Security](https://fastapi.tiangolo.com/tutorial/security/)
- [FastAPI Middleware](https://fastapi.tiangolo.com/tutorial/middleware/)
- [FastAPI CORS](https://fastapi.tiangolo.com/tutorial/cors/)
- [FastAPI Dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/)
- [FastAPI Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/)
- [FastAPI Request Body](https://fastapi.tiangolo.com/tutorial/body/)

---

# 13. What I Learned Today

Today I gained practical experience in securing a FastAPI application and managing HTTP requests.

My key takeaways:

- Security protects API resources from unauthorized access.
- API keys can be used to authenticate API clients.
- Dependencies help reuse authentication and validation logic.
- Middleware allows us to process requests and responses globally.
- CORS enables approved frontend applications to communicate with a backend.
- Environment variables help protect sensitive configuration information.

## 14. Future Improvements

The next stage of this project will involve:

- Implementing OAuth2 and JWT authentication.
- Introducing user registration and login.
- Implementing role-based access control.
- Connecting the application to SQLite or PostgreSQL.
- Adding automated tests using Pytest.
- Implementing more advanced security features.

---

**Project Status:** Completed – Learning implementation.

**Repository:** University Student Management API Security

**Main Learning Focus:** Security Fundamentals, Middleware and CORS in FastAPI.
