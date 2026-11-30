
from fastapi import FastAPI, HTTPException, Depends
from fastapi.encoders import jsonable_encoder

from pydantic import BaseModel, Field, EmailStr

from datetime import datetime


# ==========================================
# 1. INITIALIZE FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="University Student API",
    description="A Student Management API built with FastAPI",
    version="1.0.0"
)


# ==========================================
# 2. TEMPORARY DATABASE
# ==========================================

# Dictionary used to store student records.
# In a real application, we would use SQL databases.

students = {}

# Automatically generates student IDs.
next_student_id = 1


# ==========================================
# 3. PYDANTIC MODELS
# ==========================================

# Model for creating a new student.

class StudentCreate(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=100,
        description="Student's full name"
    )

    email: EmailStr

    age: int = Field(
        ge=16,
        le=100
    )

    course: str = Field(
        min_length=2,
        max_length=100
    )


# Model for updating an existing student.
# Every field is optional because students
# may want to update only selected information.

class StudentUpdate(BaseModel):

    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    email: EmailStr | None = None

    age: int | None = Field(
        default=None,
        ge=16,
        le=100
    )

    course: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )


# ==========================================
# 4. DEPENDENCY: CHECK STUDENT EXISTENCE
# ==========================================

def get_student(student_id: int):

    # Check whether the student exists.

    if student_id not in students:

        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    # Return the student information.

    return students[student_id]


# ==========================================
# 5. STUDENT REGISTRATION
# ==========================================

@app.post("/students/register", status_code=201)

def register_student(student: StudentCreate):

    global next_student_id

    # Generate a unique student ID.

    student_id = next_student_id

    # Prepare student information.

    student_data = {
        "id": student_id,
        "name": student.name,
        "email": student.email,
        "age": student.age,
        "course": student.course,
        "registered_at": datetime.now()
    }

    # Convert Python data into JSON-compatible data.

    encoded_student = jsonable_encoder(student_data)

    # Save student information.

    students[student_id] = encoded_student

    # Increase ID for the next student.

    next_student_id += 1

    return {
        "message": "Student registered successfully",
        "student": encoded_student
    }


# ==========================================
# 6. VIEW STUDENT PROFILE
# ==========================================

@app.get("/students/{student_id}/profile")

def student_profile(
    student: dict = Depends(get_student)
):

    # The dependency checks whether the student exists.

    return {
        "message": "Student profile retrieved successfully",
        "student": student
    }


# ==========================================
# 7. VIEW ALL STUDENTS
# ==========================================

@app.get("/students")

def get_all_students():

    return {
        "total_students": len(students),
        "students": list(students.values())
    }


# ==========================================
# 8. PUT: FULL STUDENT UPDATE
# ==========================================

@app.put("/students/{student_id}")

def replace_student(
    student_id: int,
    student: StudentCreate,
    existing_student: dict = Depends(get_student)
):

    # Replace all existing student information.

    updated_student = {
        "id": student_id,
        "name": student.name,
        "email": student.email,
        "age": student.age,
        "course": student.course,

        # Preserve the original registration date.

        "registered_at": existing_student["registered_at"]
    }

    # Store the replacement.

    students[student_id] = jsonable_encoder(updated_student)

    return {
        "message": "Student information replaced successfully",
        "student": students[student_id]
    }


# ==========================================
# 9. PATCH: PARTIAL STUDENT UPDATE
# ==========================================

@app.patch("/students/{student_id}")

def update_student(
    student_id: int,
    student: StudentUpdate,
    existing_student: dict = Depends(get_student)
):

    # Get only fields supplied by the client.

    update_data = student.model_dump(
        exclude_unset=True
    )

    # Update the existing student information.

    existing_student.update(update_data)

    # Ensure the updated data is JSON compatible.

    students[student_id] = jsonable_encoder(existing_student)

    return {
        "message": "Student information updated successfully",
        "updated_fields": list(update_data.keys()),
        "student": students[student_id]
    }


# ==========================================
# 10. DELETE STUDENT
# ==========================================

@app.delete("/students/{student_id}")

def delete_student(
    student_id: int,
    student: dict = Depends(get_student)
):

    # Delete the student from the dictionary.

    del students[student_id]

    return {
        "message": "Student deleted successfully",
        "deleted_student_id": student_id
    }


# ==========================================
# 11. ROOT ENDPOINT
# ==========================================

@app.get("/")

def home():

    return {
        "message": "Welcome to University Student API",
        "documentation": "/docs",
        "available_students": len(students)
    }
