# University Student API – Day 9

## Overview

Today, I learned three important concepts in FastAPI:

1. JSON Encoding
2. Body Updates (PUT and PATCH)
3. Dependencies using `Depends()`

To practise these concepts, I developed a **University Student Management API** that allows users to register students, retrieve student information, update student profiles, and delete student records.

The project uses Python dictionaries as temporary storage instead of a database.

---

## Learning Objectives

By the end of this lesson, I was able to:

- Understand JSON encoding and its importance in APIs.
- Convert Python objects into JSON-compatible data.
- Understand the difference between PUT and PATCH methods.
- Perform full and partial updates of existing records.
- Understand dependencies in FastAPI.
- Create reusable dependency functions.
- Use `Depends()` to inject dependency results into endpoints.
- Handle errors using `HTTPException`.
- Understand the use of `yield` in dependencies.

---

## 1. JSON Encoding

### What is JSON Encoding?

JSON encoding is the process of converting Python objects into JSON-compatible structures that can be exchanged between applications.

FastAPI provides the `jsonable_encoder()` function.

### Import

```python
from fastapi.encoders import jsonable_encoder
```

### Example

```python
from fastapi.encoders import jsonable_encoder
from datetime import datetime

student = {
    "name": "Amon",
    "email": "amon@gmail.com",
    "registered_at": datetime.now()
}

encoded_student = jsonable_encoder(student)

print(encoded_student)
```

### Key Takeaways

- JSON does not natively support Python datetime objects.
- `jsonable_encoder()` converts datetime objects into JSON-compatible strings.
- It is useful when preparing Python data for JSON storage and database operations.
- It returns Python data structures, not a JSON-formatted string.

---

## 2. Body Updates in FastAPI

Body updates allow clients to modify existing resources by sending data through an API request.

I learned two important HTTP methods:

### A. PUT Method

PUT is used to replace an existing resource.

Example:

```python
@app.put("/students/{student_id}")
def replace_student(
    student_id: int,
    student: StudentCreate
):
    pass
```

In this project, PUT requires all the student's required information.

### B. PATCH Method

PATCH is used to partially update an existing resource without replacing all its information.

Example:

```python
@app.patch("/students/{student_id}")
def update_student(
    student_id: int,
    student: StudentUpdate
):
    pass
```

### Understanding `model_dump()`

Pydantic provides `model_dump()` to convert model data into a Python dictionary.

```python
update_data = student.model_dump(
    exclude_unset=True
)
```

The `exclude_unset=True` option ensures that only fields explicitly provided by the client are included.

Example request:

```json
{
    "course": "Software Engineering"
}
```

Only the course is updated, while the remaining student information is preserved.

### PUT vs PATCH

| PUT | PATCH |
|---|---|
| Replaces an existing resource | Partially updates a resource |
| Requires complete data in this project | Accepts selected fields |
| Uses `model_dump()` | Uses `exclude_unset=True` |

---

## 3. Dependencies in FastAPI

### What are Dependencies?

Dependencies are reusable functions or callables that provide functionality required by other functions.

FastAPI uses `Depends()` to execute dependency functions and inject their returned values into endpoint functions.

### Import

```python
from fastapi import Depends
```

### Example

```python
def get_current_user():
    return {
        "name": "Amon",
        "role": "student"
    }


@app.get("/profile")
def get_profile(
    user: dict = Depends(get_current_user)
):
    return user
```

### Understanding the Execution

1. The client sends a request.
2. FastAPI executes the dependency function.
3. The dependency returns a value.
4. FastAPI passes that value into the endpoint.
5. The endpoint processes the request.

### Practical Application: Checking Student Existence

```python
def get_student(student_id: int):

    if student_id not in students:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    return students[student_id]
```

Using the dependency:

```python
@app.get("/students/{student_id}/profile")
def student_profile(
    student: dict = Depends(get_student)
):
    return student
```

This avoids repeating student existence checks in multiple endpoints.

---

## 4. Dependencies Using Yield

I also learned that `yield` can be used in dependencies to manage resources that require setup and cleanup.

Example:

```python
def get_database():

    database = "Database connection opened"

    try:
        yield database

    finally:
        print("Database connection closed")
```

### Execution Process

1. Open or prepare a resource.
2. Execute `yield` to provide it to the endpoint.
3. Allow the endpoint to execute.
4. Execute cleanup code after the endpoint finishes.

This approach is useful when managing database sessions and other resources.

---

## 5. Error Handling

I used `HTTPException` to handle situations where a student does not exist.

Example:

```python
raise HTTPException(
    status_code=404,
    detail="Student not found"
)
```

Some important HTTP status codes:

| Status Code | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 400 | Bad request |
| 403 | Forbidden |
| 404 | Resource not found |
| 500 | Internal server error |

---

## 6. Practical Project: University Student API

### Project Description

I developed a small Student Management API using FastAPI.

The API supports student registration, profile retrieval, full updates, partial updates, and deletion.

### Project Structure

```text
University_Student_API/
│
├── main.py
├── requirements.txt
└── README.md
```

### Technologies Used

- Python
- FastAPI
- Pydantic
- Uvicorn
- VS Code

### Installation

```bash
pip install fastapi uvicorn email-validator
```

### Running the Application

```bash
uvicorn main:app --reload
```

### API Documentation

After starting the server, access the interactive Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

---

## 7. API Endpoints Implemented

| HTTP Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Welcome endpoint |
| POST | `/students/register` | Register a new student |
| GET | `/students` | Retrieve all students |
| GET | `/students/{student_id}/profile` | Retrieve student profile |
| PUT | `/students/{student_id}` | Replace student information |
| PATCH | `/students/{student_id}` | Partially update student information |
| DELETE | `/students/{student_id}` | Delete a student |

---

## 8. Key Functions and Concepts Learned

| Function / Concept | Purpose |
|---|---|
| `jsonable_encoder()` | Converts Python data into JSON-compatible structures |
| `model_dump()` | Converts Pydantic models into dictionaries |
| `exclude_unset=True` | Excludes fields not provided by the client |
| `Depends()` | Injects reusable dependency results |
| `yield` | Supports resource setup and cleanup |
| `HTTPException` | Raises HTTP errors |
| `BaseModel` | Defines Pydantic data models |
| `Field()` | Defines validation rules |

---

## 9. Challenges and Further Practice

To improve my understanding, I plan to implement the following improvements:

-  Prevent duplicate student email registration.
-  Create a search endpoint to find students by name.
-  Filter students according to their courses.
-  Create an endpoint to count students enrolled in each course.
-  Implement administrator authentication using dependencies.
-  Replace dictionary storage with a proper SQL database.

---

## 10. What I Learned Today

Today's lesson helped me understand how FastAPI handles data transformation, resource updates, and reusable application logic.

I now understand how to:

- Prepare Python objects for JSON-compatible responses.
- Update existing resources using PUT and PATCH.
- Build reusable dependencies using `Depends()`.
- Check whether requested resources exist.
- Manage resource setup and cleanup using `yield`.

**Next Learning Goal:** Continue exploring FastAPI authentication, security, middleware, and database integration.

---

**Author:** Amon Kiprop  
**Project:** University Student Management API  
**Learning Track:** Python Backend Development with FastAPI
