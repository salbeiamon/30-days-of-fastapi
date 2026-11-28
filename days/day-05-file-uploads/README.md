# Student Document Upload API

A FastAPI project where I learned how **file requests** work: how a client sends a file to the server, and how the server checks it, saves it, and keeps track of it.

Everything lives in one file: [`main.py`](main.py).

## What It Does

- Registers a student (form data)
- Uploads **one** document for a student
- Uploads **many** documents at once
- Lists uploaded documents, with filters
- Reports server health

## Setup

```bash
# 1. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 2. Install what we need
pip install fastapi uvicorn python-multipart

# 3. Run the server
uvicorn main:app --reload
```

Open the interactive docs at **http://127.0.0.1:8000/docs** to try every endpoint from the browser.

> `python-multipart` is required. Without it, FastAPI cannot read forms or uploaded files.

## Project Structure

```
.
├── main.py        # the whole API
├── uploads/       # created automatically; uploaded files are saved here
└── README.md
```

## Endpoints

| Method | Endpoint                  | What it does                          |
|--------|---------------------------|---------------------------------------|
| POST   | `/students/register`      | Register a student                    |
| POST   | `/students/upload`        | Upload one document                   |
| POST   | `/students/upload-multiple` | Upload up to 10 documents at once   |
| GET    | `/students/documents`     | List documents (optional filters)     |
| GET    | `/students/health`        | Check the server is alive             |

---

## The File Request

### What is a file request?

When a browser or app sends a file, it can't use JSON. Files are sent as **`multipart/form-data`**: one request carrying several "parts", where each part is either a text field or a file.

```
POST /students/upload
Content-Type: multipart/form-data

part 1: student_id     = "19275b1b..."
part 2: document_type  = "transcript"
part 3: file           = (the bytes of transcript.pdf)
```

Here is how `main.py` reads those parts:

```python
@app.post("/students/upload")
async def upload_document(
    student_id: str = Form(...),               # text part
    document_type: DocumentType = Form(...),   # text part (dropdown choice)
    file: UploadFile = File(...),              # file part
):
```

- `Form(...)` reads a text field.
- `File(...)` with `UploadFile` reads a file.
- The `...` means the field is **required**.

> Because the request is `multipart/form-data`, a file upload **cannot** share a request with a JSON body.

### Example requests

**1. Register a student**

```bash
curl -X POST http://127.0.0.1:8000/students/register \
  -F "full_name=Amon Kiprop" \
  -F "email=amon@example.com" \
  -F "password=secret123"
```

Response (`201 Created`). The password is never sent back:

```json
{
  "id": "19275b1b5cd4421789880bf095c1c4e0",
  "full_name": "Amon Kiprop",
  "email": "amon@example.com",
  "registered_at": "2026-11-28T17:30:18.654466Z"
}
```

**2. Upload one document**

```bash
curl -X POST http://127.0.0.1:8000/students/upload \
  -F "student_id=19275b1b5cd4421789880bf095c1c4e0" \
  -F "document_type=transcript" \
  -F "file=@transcript.pdf"
```

Response (`201 Created`):

```json
{
  "id": "53a83e0b20fc47e7afc311bbda88a7b6",
  "student_id": "19275b1b5cd4421789880bf095c1c4e0",
  "document_type": "transcript",
  "original_filename": "transcript.pdf",
  "content_type": "application/pdf",
  "size_bytes": 48213,
  "uploaded_at": "2026-11-28T17:31:02.118Z"
}
```

**3. Upload many documents**

Use the **same field name** (`files`) for every file:

```bash
curl -X POST http://127.0.0.1:8000/students/upload-multiple \
  -F "student_id=19275b1b5cd4421789880bf095c1c4e0" \
  -F "document_type=certificate" \
  -F "files=@a.pdf" \
  -F "files=@b.png" \
  -F "files=@notes.txt"
```

One bad file doesn't cancel the rest. The response tells you what worked and what didn't:

```json
{
  "uploaded_count": 2,
  "failed_count": 1,
  "uploaded": [ ... ],
  "failed": [
    { "filename": "notes.txt", "reason": "Only PDF, PNG and JPEG files are allowed." }
  ]
}
```

**4. List documents**

```bash
curl "http://127.0.0.1:8000/students/documents"
curl "http://127.0.0.1:8000/students/documents?student_id=19275b1b..."
curl "http://127.0.0.1:8000/students/documents?document_type=certificate"
```

**5. Health check**

```bash
curl http://127.0.0.1:8000/students/health
```

```json
{ "status": "ok", "time": "2026-11-28T17:30:18Z", "students": 1, "documents": 3 }
```

### Sending a file from an HTML form

```html
<form action="http://127.0.0.1:8000/students/upload"
      method="post" enctype="multipart/form-data">
  <input type="text" name="student_id" placeholder="Student ID" required>
  <select name="document_type">
    <option value="transcript">Transcript</option>
    <option value="national_id">National ID</option>
    <option value="certificate">Certificate</option>
    <option value="other">Other</option>
  </select>
  <input type="file" name="file" required>
  <button type="submit">Upload</button>
</form>
```

The two things that matter: `enctype="multipart/form-data"` and each input's `name` matching the parameter name in `main.py`.

### How the server checks every file

Both upload endpoints use one helper, `process_upload`, so the rules live in one place:

1. **Type check**: only PDF, PNG and JPEG are accepted (`415` if not).
2. **Empty check**: an empty file is rejected (`400`).
3. **Magic bytes check**: the first bytes of the file must match its claimed type, so a renamed `.exe` can't pass as a PDF (`415`).
4. **Unique name**: the file is saved as a random id (e.g. `53a83e0b....pdf`) so nothing gets overwritten.
5. **Size limit**: files are read in 1 MB chunks, and anything over 5 MB is stopped and deleted (`413`).
6. **Record it**: the details are saved in the `documents` dictionary.

### Status codes used

| Code | Meaning                | When                                     |
|------|------------------------|------------------------------------------|
| 201  | Created                | Register or upload succeeded             |
| 400  | Bad Request            | Empty file, or more than 10 files        |
| 404  | Not Found              | Student ID doesn't exist                 |
| 409  | Conflict               | Email already registered                 |
| 413  | Content Too Large      | File over 5 MB                           |
| 415  | Unsupported Media Type | Wrong or fake file type                  |
| 422  | Unprocessable Entity   | Bad email, short password, bad dropdown value |

---

## What I Learned Today

### 1. Form data and file uploads
- `Form(...)` reads text fields and `File(...)` reads files, both from a `multipart/form-data` request.
- `UploadFile` is better than raw `bytes` because it doesn't load the whole file into memory, and it gives me `filename`, `content_type`, and async methods like `read()` and `seek()`.
- `python-multipart` must be installed for any of this to work.

### 2. Validation
- `Form(..., min_length=8)` validates a field before my code even runs (FastAPI answers `422` by itself).
- An `Enum` (`DocumentType`) turns a field into a fixed list of choices.
- I can't trust what a client says about a file. `content_type` can be faked, so I also check the real first bytes (magic bytes).

### 3. Pydantic models
- `BaseModel` describes the shape of my data.
- `response_model=StudentOut` controls what goes back to the client. Leaving the password out of the model means it can never leak.

### 4. Errors and status codes
- `raise HTTPException(status_code, detail)` stops the request and sends a clear error.
- Each situation has a proper code: `201` created, `404` missing, `409` duplicate, `413` too big, `415` wrong type.

### 5. Writing safer code
- Passwords are **hashed with a salt** (`hashlib.pbkdf2_hmac`), never stored as plain text.
- Files get random `uuid` names, and `Path(filename).name` strips any folder tricks like `../../`.
- Big files are saved **in chunks**, and a half-saved file is deleted if the upload fails.

### 6. Organizing code
- One shared helper (`process_upload`) used by both upload endpoints means one place to change a rule.
- A `try/except` inside a loop (in `upload_multiple`) lets one bad file fail without stopping the others.

### 7. Small mistakes that break routes
- A route path must start with `/` (`"/students/health"`, not `"students/health"`).
- Keep route names consistent (`/students/...` everywhere, not `/student/...`).

## Limitations

- Data is stored **in memory**: restarting the server erases students and document records. (The files in `uploads/` stay, but the records pointing to them are lost.)
- There is no login yet, so anyone who knows a `student_id` can upload for that student.

## Next Steps

- [ ] Store students and documents in SQLite so they survive restarts
- [ ] Add endpoints to download and delete a document
- [ ] Add login, so students only reach their own documents
- [ ] Write automated tests with `TestClient`

## Author

**Amon Kipngetich Kiprop**
