
import atexit
import hashlib
import sys
import threading
import uuid

from pathlib import Path

from pypdf import PdfReader

from qdrant_client.models import (
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    FilterSelector
)

from flask import (
    Flask,
    render_template,
    request,
    flash,
    redirect,
    url_for,
    jsonify
)

from werkzeug.utils import secure_filename


# ==========================================
# 1. PROJECT PATHS AND IMPORTS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
SRC_DIR = BASE_DIR / "src"

sys.path.insert(0, str(SRC_DIR))

from chunker import create_chunks
from embeddings import generate_embeddings
from qdrant_store import (
    client,
    COLLECTION_NAME,
    create_collection
)
from search_document import search_documents


# ==========================================
# 2. FLASK CONFIGURATION
# ==========================================

app = Flask(__name__)

app.secret_key = "change-this-to-a-random-secret-key"

UPLOAD_FOLDER = BASE_DIR / "data" / "uploads"
TEMP_FOLDER = BASE_DIR / "data" / "upload_temp"

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
TEMP_FOLDER.mkdir(parents=True, exist_ok=True)

app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {".pdf", ".txt"}

BATCH_SIZE = 20


# ==========================================
# 3. UPLOAD JOB MANAGEMENT
# ==========================================

upload_jobs = {}
jobs_lock = threading.Lock()


class UploadCancelled(Exception):
    pass
class GeminiQuotaExceeded(Exception):
    pass


def update_upload_progress(job_id, completed, total):

    with jobs_lock:

        job = upload_jobs.get(job_id)

        if job:
            job["completed"] = completed
            job["total"] = total


# ==========================================
# 4. CALCULATE DOCUMENT HASH
# ==========================================

def calculate_file_hash(file_path):

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:

        for block in iter(lambda: file.read(4096), b""):
            sha256.update(block)

    return sha256.hexdigest()


# ==========================================
# 5. CHECK DUPLICATE DOCUMENT
# ==========================================

def is_duplicate_document(document_hash):

    for existing_file in UPLOAD_FOLDER.iterdir():

        if not existing_file.is_file():
            continue

        if existing_file.suffix.lower() not in ALLOWED_EXTENSIONS:
            continue

        existing_hash = calculate_file_hash(existing_file)

        if existing_hash == document_hash:
            return existing_file.name

    return None


# ==========================================
# 6. GENERATE BATCH EMBEDDINGS SAFELY
# ==========================================


def generate_embeddings_safely(texts, cancel_event):

    max_retries = 3

    for attempt in range(max_retries):

        if cancel_event.is_set():
            raise UploadCancelled("Upload cancelled.")

        try:
            if cancel_event.wait(0.75):
                raise UploadCancelled("Upload cancelled.")

            vectors = generate_embeddings(
                texts,
                task_type="RETRIEVAL_DOCUMENT"
            )

            if cancel_event.is_set():
                raise UploadCancelled("Upload cancelled.")

            if len(vectors) != len(texts):
                raise ValueError(
                    "Embedding count does not match input count."
                )

            for vector in vectors:
                if vector is None or len(vector) != 3072:
                    raise ValueError("Invalid embedding dimension.")

            return vectors

        except UploadCancelled:
            raise

        except Exception as error:

            error_message = str(error).lower()

            is_rate_limit = (
                "429" in error_message
                or "resource_exhausted" in error_message
            )

            if not is_rate_limit:
                raise

            # Daily quota exhaustion cannot be fixed by
            # waiting a few seconds and retrying.
            daily_quota_exhausted = any(
                phrase in error_message
                for phrase in [
                    "requests per day",
                    "per day limit exceeded",
                    "daily quota",
                    "quota exceeded for metric",
                ]
            )

            if daily_quota_exhausted:
                raise GeminiQuotaExceeded(
                    "Gemini daily embedding quota has been "
                    "exhausted. Please try again after the "
                    "quota resets or check your billing limits."
                ) from error

            if attempt == max_retries - 1:
                raise

            wait_time = 60 * (attempt + 1)

            print(
                f"Temporary Gemini rate limit. "
                f"Retrying in {wait_time} seconds..."
            )

            if cancel_event.wait(wait_time):
                raise UploadCancelled("Upload cancelled.")

    raise RuntimeError("Batch embedding generation failed.")


# ==========================================
# 7. DELETE QDRANT DOCUMENT CHUNKS
# ==========================================

def delete_qdrant_document(source):

    client.delete(
        collection_name=COLLECTION_NAME,
        points_selector=FilterSelector(
            filter=Filter(
                must=[
                    FieldCondition(
                        key="source",
                        match=MatchValue(value=source)
                    )
                ]
            )
        ),
        wait=True
    )


# ==========================================
# 8. PROCESS AND INDEX DOCUMENT
# ==========================================

def process_uploaded_document(
    file_path,
    document_hash,
    cancel_event,
    job_id,
    source_name
):

    file_path = Path(file_path)
    extension = file_path.suffix.lower()

    # Use final filename as Qdrant source.
    source = source_name

    # STEP 1: Extract text

    pages = []

    if extension == ".pdf":

        reader = PdfReader(str(file_path))

        if reader.is_encrypted:
            raise ValueError(
                "Encrypted PDFs are not supported."
            )

        for page_number, page in enumerate(
            reader.pages,
            start=1
        ):

            if cancel_event.is_set():
                raise UploadCancelled()

            text = page.extract_text() or ""

            if text.strip():

                pages.append({
                    "page": page_number,
                    "text": text
                })

    elif extension == ".txt":

        text = file_path.read_text(
            encoding="utf-8",
            errors="replace"
        )

        if text.strip():

            pages.append({
                "page": 1,
                "text": text
            })

    else:

        raise ValueError("Unsupported document format.")

    if not pages:
        raise ValueError(
            "No readable text found in this document."
        )

    if cancel_event.is_set():
        raise UploadCancelled()

    # STEP 2: Create chunks

    document_chunks = []

    for page_data in pages:

        if cancel_event.is_set():
            raise UploadCancelled()

        chunks = create_chunks(page_data["text"])

        for chunk in chunks:

            document_chunks.append({
                "chunk_id": str(uuid.uuid4()),
                "page": page_data["page"],
                "source": source,
                "text": chunk
            })

    if not document_chunks:
        raise ValueError("No text chunks were created.")

    # STEP 3: Generate batch embeddings

    create_collection()

    points = []

    total = len(document_chunks)

    for start in range(0, total, BATCH_SIZE):

        if cancel_event.is_set():
            raise UploadCancelled()

        batch = document_chunks[
            start:start + BATCH_SIZE
        ]

        batch_texts = [
            chunk["text"] for chunk in batch
        ]

        batch_end = start + len(batch)

        print(
            f"Generating embeddings: "
            f"{start + 1}/{total} to {batch_end}/{total}"
        )

        vectors = generate_embeddings_safely(
            batch_texts,
            cancel_event
        )

        # Match vectors to their original chunks.

        for chunk, vector in zip(batch, vectors):

            point = PointStruct(
                id=chunk["chunk_id"],
                vector=vector,
                payload={
                    "chunk_id": chunk["chunk_id"],
                    "page": chunk["page"],
                    "source": source,
                    "text": chunk["text"],
                    "document_hash": document_hash
                }
            )

            points.append(point)

        update_upload_progress(
            job_id,
            batch_end,
            total
        )

    # STEP 4: Safely transition to saving.
    # Cancellation and this transition use the same lock.

    with jobs_lock:

        job = upload_jobs[job_id]

        if cancel_event.is_set():
            raise UploadCancelled()

        job["status"] = "saving"

    # STEP 5: Save complete document to Qdrant.

    client.upsert(
        collection_name=COLLECTION_NAME,
        points=points,
        wait=True
    )

    return {
        "source": source,
        "pages": len(pages),
        "characters": sum(
            len(page["text"]) for page in pages
        ),
        "chunks": total
    }


# ==========================================
# 9. GET UPLOADED DOCUMENTS
# ==========================================

def get_uploaded_documents():

    documents = []

    for file_path in UPLOAD_FOLDER.iterdir():

        if (
            file_path.is_file()
            and file_path.suffix.lower() in ALLOWED_EXTENSIONS
        ):

            documents.append({
                "name": file_path.name,
                "size": round(
                    file_path.stat().st_size / 1024,
                    2
                )
            })

    return sorted(
        documents,
        key=lambda item: item["name"].lower()
    )


# ==========================================
# 10. HOME PAGE AND QUESTION ANSWERING
# ==========================================

@app.route("/", methods=["GET", "POST"])
def home():

    result = None
    question = ""

    if request.method == "POST":

        question = request.form.get(
            "question", ""
        ).strip()

        if question:

            try:

                allowed_sources = [
                    document["name"]
                    for document in get_uploaded_documents()
                ]

                result = search_documents(
                    question,
                    allowed_sources=allowed_sources
                )

            except Exception:

                app.logger.exception("Search failed")

                result = {
                    "status": "error",
                    "answer": (
                        "Something went wrong while processing "
                        "your question. Please try again."
                    )
                }

    documents = get_uploaded_documents()

    return render_template(
        "index.html",
        result=result,
        question=question,
        documents=documents
    )


# ==========================================
# 11. BACKGROUND UPLOAD WORKER
# ==========================================

def run_upload_job(
    job_id,
    temporary_path,
    final_path,
    document_hash,
    cancel_event
):

    indexed = False

    try:

        details = process_uploaded_document(
            temporary_path,
            document_hash,
            cancel_event,
            job_id,
            final_path.name
        )

        indexed = True

        # Make file visible only after indexing succeeds.
        temporary_path.rename(final_path)

        with jobs_lock:

            upload_jobs[job_id].update({
                "status": "completed",
                "completed": details["chunks"],
                "total": details["chunks"],
                "message": (
                    f"Document uploaded successfully: "
                    f"{final_path.name}. "
                    f"Pages: {details['pages']}, "
                    f"Chunks: {details['chunks']}."
                )
            })

    except UploadCancelled:

        temporary_path.unlink(missing_ok=True)

        with jobs_lock:

            upload_jobs[job_id].update({
                "status": "cancelled",
                "message": (
                    "Upload cancelled. "
                    "No incomplete document was saved."
                )
            })
    except GeminiQuotaExceeded as error:

        temporary_path.unlink(missing_ok=True)

        with jobs_lock:
            upload_jobs[job_id].update({
                "status": "quota_exceeded",
                "message": str(error)
            })

    except Exception:

        app.logger.exception("Background upload failed")

        temporary_path.unlink(missing_ok=True)

        # If indexing succeeded but the file could not be
        # moved into the uploads folder, remove its Qdrant data.
        if indexed:

            try:
                delete_qdrant_document(final_path.name)

            except Exception:
                app.logger.exception(
                    "Could not clean up incomplete Qdrant document"
                )

        with jobs_lock:

            upload_jobs[job_id].update({
                "status": "failed",
                "message": (
                    "Document processing failed. "
                    "Check the VS Code terminal."
                )
            })


# ==========================================
# 12. START UPLOAD
# ==========================================

@app.route("/upload", methods=["POST"])
def upload_document():
        # Prevent multiple uploads from running simultaneously.
    with jobs_lock:

        active_upload = any(
            job["status"] in ("processing", "saving")
            for job in upload_jobs.values()
        )

        if active_upload:
            return jsonify({
                "message": (
                    "Another document is currently being processed. "
                    "Please wait until it finishes."
                )
            }), 409

    file = request.files.get("document")

    if not file or file.filename == "":

        return jsonify({
            "error": "Please select a document."
        }), 400

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:

        return jsonify({
            "error": "Only PDF and TXT files are allowed."
        }), 400

    original_name = secure_filename(
        Path(file.filename).stem
    )

    if not original_name:

        return jsonify({
            "error": "Invalid filename."
        }), 400

    temporary_path = None

    try:

        # STEP 1: Save temporary file.

        job_id = uuid.uuid4().hex

        temporary_path = TEMP_FOLDER / (
            f"{job_id}{extension}"
        )

        file.save(temporary_path)

        # STEP 2: Calculate hash.

        document_hash = calculate_file_hash(
            temporary_path
        )

        # STEP 3: Check duplicate.

        duplicate = is_duplicate_document(
            document_hash
        )

        if duplicate:

            temporary_path.unlink(missing_ok=True)

            return jsonify({
                "error": (
                    f"Duplicate document detected: {duplicate}"
                )
            }), 409

        # STEP 4: Create final filename.

        unique_name = (
            f"{original_name}_"
            f"{uuid.uuid4().hex[:8]}{extension}"
        )

        final_path = UPLOAD_FOLDER / unique_name

        cancel_event = threading.Event()

        # STEP 5: Register job.

        with jobs_lock:

            upload_jobs[job_id] = {
                "status": "processing",
                "completed": 0,
                "total": 0,
                "message": "Preparing document...",
                "cancel_event": cancel_event
            }

        # STEP 6: Start background worker.

        worker = threading.Thread(
            target=run_upload_job,
            args=(
                job_id,
                temporary_path,
                final_path,
                document_hash,
                cancel_event
            ),
            daemon=True
        )

        worker.start()

        return jsonify({
            "job_id": job_id,
            "message": "Upload processing started."
        })

    except Exception:

        app.logger.exception("Upload initialization failed")

        if temporary_path:
            temporary_path.unlink(missing_ok=True)

        return jsonify({
            "error": "Could not start document upload."
        }), 500


# ==========================================
# 13. CHECK UPLOAD PROGRESS
# ==========================================

@app.route("/upload-status/<job_id>")
def upload_status(job_id):

    with jobs_lock:

        job = upload_jobs.get(job_id)

        if not job:

            return jsonify({
                "error": "Upload job not found."
            }), 404

        return jsonify({
            "status": job["status"],
            "completed": job["completed"],
            "total": job["total"],
            "message": job["message"]
        })


# ==========================================
# 14. CANCEL UPLOAD
# ==========================================

@app.route("/cancel-upload/<job_id>", methods=["POST"])
def cancel_upload(job_id):

    with jobs_lock:

        job = upload_jobs.get(job_id)

        if not job:

            return jsonify({
                "error": "Upload job not found."
            }), 404
        print("CANCEL REQUEST - Current job status:", job["status"])
        if job["status"] != "processing":
            

            return jsonify({
                "message": (
                    "Upload can no longer be cancelled."
                ),
                "status": job["status"]
            }), 409

        job["cancel_event"].set()

        return jsonify({
            "message": "Cancellation requested.",
            "status": "cancelling"
        })


# ==========================================
# 15. DELETE DOCUMENT
# ==========================================

@app.route("/delete/<filename>", methods=["POST"])
def delete_document(filename):

    safe_name = secure_filename(filename)

    if not safe_name or safe_name != filename:

        flash("Invalid document name.")

        return redirect(url_for("home"))

    file_path = UPLOAD_FOLDER / safe_name

    if not file_path.is_file():

        flash("Document not found.")

        return redirect(url_for("home"))

    try:

        delete_qdrant_document(safe_name)

        file_path.unlink()

        flash(
            f"Document deleted successfully: {safe_name}"
        )

    except Exception:

        app.logger.exception("Document deletion failed")

        flash(
            "Could not delete document. "
            "Check the VS Code terminal."
        )

    return redirect(url_for("home"))


# ==========================================
# 16. CLEANUP QDRANT CONNECTION
# ==========================================

atexit.register(client.close)


# ==========================================
# 17. START FLASK SERVER
# ==========================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        threaded=True
    )
