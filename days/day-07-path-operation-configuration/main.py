# path operation configuration means the extra arguments you pass to the decorator
# tags, summary, description, response-description, deprecated, response_model, operation_id, include_in_scheme, status_code,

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
    {"id": 1, "name": "Amon", "age": 19},
    {"id": 2, "name": "Toddy", "age": 15}
]

teachers = [
    {"id": 1, "name": "Shadrack", "subject": "Mathematics"},
    {"id": 2, "name": "Watima", "subject": "Computer Science"}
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
