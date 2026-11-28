# Student Document Upload API
# Run it:   uvicorn main:app --reload
# Try it:   http://127.0.0.1:8000/docs
# Install:  pip install fastapi uvicorn python-multipart

import hashlib
import os
import re
import uuid
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel

# Create the app (think of it as the front desk of the school office)
app = FastAPI(
    title="Student Document Upload API",
    description="Register students and upload their documents.",
    version="1.0.0",
)

# ------------------------------------------------------------
# SETTINGS
# ------------------------------------------------------------

# Folder where uploaded files are saved (the filing cabinet)
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)  # make the folder if it is missing

MAX_FILE_SIZE = 5 * 1024 * 1024  # biggest file allowed: 5 MB
MAX_FILES_PER_REQUEST = 10       # most files in one upload-multiple call
CHUNK_SIZE = 1024 * 1024         # read files 1 MB at a time

# File types we accept, and the ending we save each one with
ALLOWED_TYPES = {
    "application/pdf": ".pdf",
    "image/png": ".png",
    "image/jpeg": ".jpg",
}

# Every real file starts with special bytes. We use them to spot fakes.
MAGIC_BYTES = {
    "application/pdf": b"%PDF",
    "image/png": b"\x89PNG\r\n\x1a\n",
    "image/jpeg": b"\xff\xd8\xff",
}

# A simple pattern to check that an email looks like name@site.com
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ------------------------------------------------------------
# MODELS (the shape of our data)
# ------------------------------------------------------------

# The only document types a student can choose from
class DocumentType(str, Enum):
    transcript = "transcript"
    national_id = "national_id"
    certificate = "certificate"
    other = "other"


# What we send back about a student (no password!)
class StudentOut(BaseModel):
    id: str
    full_name: str
    email: str
    registered_at: datetime


# What we keep and send back about an uploaded document
class DocumentInfo(BaseModel):
    id: str
    student_id: str
    document_type: DocumentType
    original_filename: str
    content_type: str
    size_bytes: int
    uploaded_at: datetime


# Temporary storage in memory (it is erased when the server restarts)
students: dict[str, StudentOut] = {}
password_hashes: dict[str, str] = {}
documents: dict[str, DocumentInfo] = {}


# ------------------------------------------------------------
# HELPER FUNCTIONS (small jobs used by the endpoints)
# ------------------------------------------------------------

# Scramble the password so we never store the real one
def hash_password(password: str) -> str:
    salt = os.urandom(16)  # random extra ingredient
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return salt.hex() + ":" + digest.hex()


# Make sure the student exists, otherwise return a 404 error
def require_student(student_id: str) -> StudentOut:
    student = students.get(student_id)
    if student is None:
        raise HTTPException(
            status_code=404, detail="Student not found. Register first.")
    return student


# Save the uploaded file to disk, a little piece at a time
async def save_upload(file: UploadFile, destination: Path) -> int:
    size = 0
    with destination.open("wb") as buffer:
        while chunk := await file.read(CHUNK_SIZE):  # read one piece
            size += len(chunk)                       # count the bytes
            if size > MAX_FILE_SIZE:                 # too big? stop now
                raise HTTPException(
                    status_code=413,
                    detail=f"File too large. Maximum is {MAX_FILE_SIZE // (1024 * 1024)} MB.",
                )
            buffer.write(chunk)                      # write the piece
    return size


# Check, save and record ONE file (both upload endpoints use this)
async def process_upload(
    student_id: str, document_type: DocumentType, file: UploadFile
) -> DocumentInfo:
    # Step 1: is the file type allowed?
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(415, "Only PDF, PNG and JPEG files are allowed.")

    # Step 2: peek at the first 8 bytes, then go back to the start
    header = await file.read(8)
    await file.seek(0)

    # Step 3: is the file empty? does it really match its type?
    if not header:
        raise HTTPException(400, "The uploaded file is empty.")
    if not header.startswith(MAGIC_BYTES[file.content_type]):
        raise HTTPException(
            415, "File content does not match its declared type.")

    # Step 4: give the file a unique random name so nothing is overwritten
    doc_id = uuid.uuid4().hex
    save_path = UPLOAD_DIR / f"{doc_id}{ALLOWED_TYPES[file.content_type]}"

    # Step 5: save it. If it fails (too big), delete the half-saved file.
    try:
        size = await save_upload(file, save_path)
    except HTTPException:
        save_path.unlink(missing_ok=True)
        raise

    # Step 6: write the details in our records
    doc = DocumentInfo(
        id=doc_id,
        student_id=student_id,
        document_type=document_type,
        # keep only the file name
        original_filename=Path(file.filename or "unnamed").name,
        content_type=file.content_type,
        size_bytes=size,
        uploaded_at=datetime.now(timezone.utc),
    )
    documents[doc_id] = doc
    return doc


# ------------------------------------------------------------
# ENDPOINTS
# ------------------------------------------------------------

# 1. Register a new student
@app.post(
    "/students/register",
    response_model=StudentOut,
    status_code=status.HTTP_201_CREATED,
)
def register_student(
    full_name: str = Form(..., min_length=2, max_length=100),
    email: str = Form(...),
    password: str = Form(..., min_length=8),
):
    email = email.strip().lower()  # "A@X.com " becomes "a@x.com"

    # Reject bad or repeated emails
    if not EMAIL_PATTERN.match(email):
        raise HTTPException(422, "Please enter a valid email address.")
    if any(s.email == email for s in students.values()):
        raise HTTPException(
            409, "A student with this email is already registered.")

    # Create the student and keep the scrambled password separately
    student = StudentOut(
        id=uuid.uuid4().hex,
        full_name=full_name.strip(),
        email=email,
        registered_at=datetime.now(timezone.utc),
    )
    students[student.id] = student
    password_hashes[student.id] = hash_password(password)
    return student


# 2. Upload ONE document
@app.post(
    "/students/upload",
    response_model=DocumentInfo,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    student_id: str = Form(...),
    document_type: DocumentType = Form(...),
    file: UploadFile = File(...),
):
    require_student(student_id)  # the student must exist
    return await process_upload(student_id, document_type, file)


# 3. Upload MANY documents at once
@app.post("/students/upload-multiple", status_code=status.HTTP_201_CREATED)
async def upload_multiple(
    student_id: str = Form(...),
    document_type: DocumentType = Form(...),
    files: list[UploadFile] = File(...),
):
    require_student(student_id)

    # Do not allow too many files in one go
    if len(files) > MAX_FILES_PER_REQUEST:
        raise HTTPException(
            400, f"Upload at most {MAX_FILES_PER_REQUEST} files at once.")

    uploaded = []  # files that worked
    failed = []    # files that did not work, and why

    # Try each file. One bad file does not stop the others.
    for file in files:
        try:
            uploaded.append(await process_upload(student_id, document_type, file))
        except HTTPException as err:
            failed.append({"filename": file.filename, "reason": err.detail})

    return {
        "uploaded_count": len(uploaded),
        "failed_count": len(failed),
        "uploaded": uploaded,
        "failed": failed,
    }


# 4. See uploaded documents (you can filter them)
@app.get("/students/documents", response_model=list[DocumentInfo])
def uploaded_documents(
    student_id: str | None = None,
    document_type: DocumentType | None = None,
):
    results = list(documents.values())

    # Keep only what matches the filters the user gave
    if student_id is not None:
        results = [d for d in results if d.student_id == student_id]
    if document_type is not None:
        results = [d for d in results if d.document_type == document_type]
    return results


# 5. Health check: is the server alive?
@app.get("/students/health")
def health_status():
    return {
        "status": "ok",
        "time": datetime.now(timezone.utc),
        "students": len(students),
        "documents": len(documents),
    }
