# School Management API

A FastAPI project demonstrating **path operation configuration**: the extra arguments passed to a route decorator that control how the route is documented, validated, and returned.

**Date:** 2026-11-29

## Concepts covered

| Parameter | Purpose |
|---|---|
| `tags` | Group routes into sections in Swagger UI |
| `summary` | Short title for a route |
| `description` | Longer explanation of what the route does |
| `response_description` | Describes the success response |
| `response_model` | Filters and validates the response data |
| `status_code` | Sets the default success status code |
| `deprecated` | Marks a route as outdated |
| `include_in_schema` | Hides a route from the docs |

## Setup

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install "fastapi[standard]"
```

## Run

```bash
fastapi dev main.py
```

- API: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Endpoints

| Method | Path | Tag | Description | Success code |
|---|---|---|---|---|
| GET | `/students` | Students | List all students | 200 |
| GET | `/students/{student_id}` | Students | Get one student by ID | 200 |
| POST | `/students/register` | Students | Register a new student | 201 |
| GET | `/students/old` | Students | Deprecated endpoint | 200 |
| GET | `/teachers` | Teachers | List all teachers | 200 |
| GET | `/courses` | Courses | List all courses | 200 |
| GET | `/health` | System | Health check (hidden from docs) | 200 |

## Code

### `main.py`

```python
from fastapi import FastAPI, status, HTTPException
from pydantic import BaseModel, Field
from typing import List

app = FastAPI(
    title="School Management API",
    description="An API for managing students, teachers and courses.",
    version="1.0.0"
)


class Student(BaseModel):
    id: int
    name: str = Field(min_length=2, max_length=50)
    age: int = Field(ge=18, le=35)


class Teacher(BaseModel):
    id: int
    name: str
    subject: str


class Course(BaseModel):
    id: int
    course_name: str
    duration: str


students = [
    {"id": 1, "name": "John", "age": 22},
    {"id": 2, "name": "Mary", "age": 24}
]

teachers = [
    {"id": 1, "name": "David", "subject": "Mathematics"},
    {"id": 2, "name": "Grace", "subject": "Computer Science"}
]

courses = [
    {"id": 1, "course_name": "Python", "duration": "3 months"},
    {"id": 2, "course_name": "Web Development", "duration": "6 months"}
]


@app.get(
    "/students",
    tags=["Students"],
    summary="Retrieve all students",
    description="Returns a list of all registered students.",
    response_description="A list of registered students.",
    response_model=List[Student],
    status_code=status.HTTP_200_OK
)
def get_students():
    return students


@app.get(
    "/teachers",
    tags=["Teachers"],
    summary="Retrieve all teachers",
    description="Returns all teachers registered in the school.",
    response_description="A list of registered teachers.",
    response_model=List[Teacher]
)
def get_teachers():
    return teachers


@app.get(
    "/courses",
    tags=["Courses"],
    summary="Retrieve all courses",
    description="Returns all available courses.",
    response_description="A list of available courses.",
    response_model=List[Course]
)
def get_courses():
    return courses


@app.post(
    "/students/register",
    tags=["Students"],
    summary="Register a new student",
    description="Registers a new student into the school system.",
    response_model=Student,
    status_code=status.HTTP_201_CREATED
)
def register_student(student: Student):

    for existing_student in students:
        if existing_student["id"] == student.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Student ID already exists"
            )

    students.append(student.model_dump())

    return student


@app.get(
    "/students/old",
    tags=["Students"],
    summary="Old student endpoint",
    description="This endpoint is outdated. Use /students instead.",
    deprecated=True
)
def old_students():
    return {
        "message": "This is an old student endpoint"
    }


@app.get(
    "/health",
    tags=["System"],
    summary="Check API health",
    include_in_schema=False
)
def health_check():
    return {
        "status": "Running",
        "message": "API is working properly"
    }


@app.get(
    "/students/{student_id}",
    tags=["Students"],
    summary="Retrieve a student by ID",
    response_model=Student
)
def get_student(student_id: int):

    for student in students:
        if student["id"] == student_id:
            return student

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Student not found"
    )
```

## Code breakdown

### 1. Imports

```python
from fastapi import FastAPI, status, HTTPException
from pydantic import BaseModel, Field
from typing import List
```

- `FastAPI` creates the application.
- `status` holds readable constants such as `status.HTTP_201_CREATED`, so there are no magic numbers.
- `HTTPException` is how a route raises errors like 404 and 409.
- `BaseModel` and `Field` define the shape and rules of the data.
- `List` is used in `response_model` to say "a list of Students". In modern Python, `list[Student]` works too.

### 2. The app instance

```python
app = FastAPI(
    title="School Management API",
    description="An API for managing students, teachers and courses.",
    version="1.0.0"
)
```

App-level configuration. The `title`, `description` and `version` do not change behavior. They appear at the top of `/docs`. Decorators configure individual routes, while this configures the whole app.

### 3. Pydantic models

```python
class Student(BaseModel):
    id: int
    name: str = Field(min_length=2, max_length=50)
    age: int = Field(ge=18, le=35)
```

A model is a blueprint for the data:

- `id` must be an integer.
- `name` must be text between 2 and 50 characters.
- `age` must be between 18 and 35 (`ge` is "greater than or equal", `le` is "less than or equal").

Data that breaks a rule is rejected with a 422 automatically. `Teacher` and `Course` only enforce types.

Models do two jobs here. As a function parameter (`student: Student`) they validate incoming data. As `response_model` they shape outgoing data.

### 4. Sample data

```python
students = [
    {"id": 1, "name": "John", "age": 22},
    {"id": 2, "name": "Mary", "age": 24}
]
```

Lists stand in for a database. The data lives in memory and resets when the server restarts. The items are plain dictionaries, and FastAPI converts them to the response model when sending.

### 5. `GET /students`: the fully configured route

| Argument | Effect |
|---|---|
| `"/students"` | The URL |
| `tags=["Students"]` | Places the route in the Students section of `/docs` |
| `summary` | Short title next to the route |
| `description` | Longer explanation when the route is expanded |
| `response_description` | Text beside the 200 response |
| `response_model=List[Student]` | Validates every item against `Student` and strips extra fields |
| `status_code=status.HTTP_200_OK` | Success code (200 is already the default for GET) |

The function is one line. The documentation and validation all live in the decorator, which is the point of path operation configuration. `response_model` also checks the output, so a stored item that breaks the `Student` rules would cause a server error instead of being sent.

### 6. `GET /teachers` and `GET /courses`

Same pattern with different tags and models. Each tag creates its own section in `/docs` (Students, Teachers, Courses), which keeps a growing API organized.

### 7. `POST /students/register`

```python
def register_student(student: Student):

    for existing_student in students:
        if existing_student["id"] == student.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Student ID already exists"
            )

    students.append(student.model_dump())

    return student
```

1. `student: Student` makes FastAPI read the JSON body and validate it. Invalid data never reaches the function.
2. `status_code=201` is the correct code for creating a resource.
3. The loop checks whether the ID is already taken.
4. A duplicate raises `HTTPException` with 409 Conflict, which stops the function.
5. `student.model_dump()` converts the object to a dictionary, matching the other items in the list.
6. `return student` is filtered through `response_model=Student`.

Possible responses: 201 (created), 409 (duplicate ID), 422 (invalid body).

### 8. The deprecated route

`deprecated=True` shows `/students/old` crossed out in `/docs`. It still works, so existing clients do not break, but new users are warned off. The `description` says which endpoint to use instead, because a strikethrough alone does not.

### 9. The hidden route

`include_in_schema=False` removes `/health` from `/docs` and the OpenAPI schema. Health checks are usually for monitoring tools rather than API users. The route still responds, so this is not a security measure. Because it is hidden, its `tags` and `summary` are never displayed.

### 10. `GET /students/{student_id}`

```python
def get_student(student_id: int):

    for student in students:
        if student["id"] == student_id:
            return student

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Student not found"
    )
```

- `{student_id}` in the path is a path parameter, and `student_id: int` converts it to an integer. `/students/abc` returns a 422.
- The loop returns the first match immediately.
- If nothing matches, the function reaches the `raise` and returns a 404.

This route is declared last on purpose. FastAPI checks routes from top to bottom, so fixed paths like `/students/old` and `/students/register` must come before `/students/{student_id}`.

### Request flow

```
Request comes in
      ↓
FastAPI matches the URL to a route (top to bottom)
      ↓
Path / query / body data is validated  →  invalid?  →  422
      ↓
Your function runs  →  raises HTTPException?  →  404 / 409
      ↓
Return value is filtered through response_model
      ↓
Response is sent with the configured status_code
```

### What each section teaches

| Section | Lesson |
|---|---|
| App instance | App-level metadata for the docs |
| Models | Validation rules and data shape |
| GET lists | The full set of documentation parameters |
| POST register | `status_code`, body validation, `HTTPException`, `model_dump()` |
| Deprecated route | `deprecated=True` |
| Health route | `include_in_schema=False` |
| Get by ID | Path parameters, 404 handling, route ordering |

## Try it

```bash
# List students
curl http://127.0.0.1:8000/students

# Get one student
curl http://127.0.0.1:8000/students/1

# Register a student (201)
curl -X POST http://127.0.0.1:8000/students/register \
  -H "Content-Type: application/json" \
  -d '{"id": 3, "name": "Peter", "age": 21}'

# Duplicate ID (409)
curl -X POST http://127.0.0.1:8000/students/register \
  -H "Content-Type: application/json" \
  -d '{"id": 1, "name": "Another", "age": 20}'

# Invalid age (422)
curl -X POST http://127.0.0.1:8000/students/register \
  -H "Content-Type: application/json" \
  -d '{"id": 4, "name": "Sam", "age": 10}'

# Student not found (404)
curl http://127.0.0.1:8000/students/99

# Hidden route (works, but is not shown in /docs)
curl http://127.0.0.1:8000/health
```

## Notes

- `/students/old` is declared before `/students/{student_id}`. FastAPI matches routes in the order they are defined, so the static path must come first or `old` would be treated as a `student_id` and fail validation.
- `include_in_schema=False` only hides `/health` from the docs. The route is still publicly reachable.
- `response_model` ensures only the fields in the model are returned, which is useful when stored data contains fields that should not be exposed.

## Resources

- [FastAPI: Path Operation Configuration](https://fastapi.tiangolo.com/tutorial/path-operation-configuration/)
- [FastAPI: Response Model](https://fastapi.tiangolo.com/tutorial/response-model/)
