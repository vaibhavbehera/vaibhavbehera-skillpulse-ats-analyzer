import io
import os
import re
from datetime import datetime

import duckdb
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pypdf import PdfReader

from nlp_engine import analyze_match

app = FastAPI(title="SkillPulse ATS Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^chrome-extension://.*$",
    allow_methods=["*"],
    allow_headers=["*"],
)

con = duckdb.connect("jobs.duckdb")
con.execute("""
    CREATE TABLE IF NOT EXISTS job_scans (
        scanned_at TIMESTAMP,
        url VARCHAR,
        title VARCHAR,
        company VARCHAR,
        final_score DOUBLE,
        semantic_score DOUBLE,
        matched_skills VARCHAR[],
        missing_skills VARCHAR[],
        status VARCHAR DEFAULT 'Scanned'
    )
""")

class JobPayload(BaseModel):
    url: str
    title: str
    company: str
    jd_text: str
    log_to_db: bool = True

def extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    pages_text = []
    for page in reader.pages:
        raw = page.extract_text() or ""
        # Normalize broken line wraps common in multi-column PDF resumes
        cleaned = re.sub(r"\s+", " ", raw).strip()
        pages_text.append(cleaned)
    return "\n".join(pages_text)

def load_resume() -> tuple[str, str]:
    """Returns (resume_text, source_filename)."""
    if os.path.exists("resume.pdf"):
        with open("resume.pdf", "rb") as f:
            return extract_text_from_pdf(f.read()), "resume.pdf"
    if os.path.exists("resume.txt"):
        with open("resume.txt", "r", encoding="utf-8") as f:
            return f.read(), "resume.txt"
    return (
        "Data Analyst skilled in Python, SQL, Pandas, Tableau, A/B Testing, and Excel.",
        "default_sample",
    )

@app.get("/resume-status")
def resume_status():
    text, source = load_resume()
    return {"source": source, "char_count": len(text)}

@app.post("/upload-resume")
async def upload_resume(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf files are supported.")

    contents = await file.read()
    extracted_text = extract_text_from_pdf(contents)

    if len(extracted_text.strip()) < 50:
        raise HTTPException(
            status_code=422,
            detail="Could not extract text. Ensure the PDF is text-based, not a scanned image.",
        )

    # Save locally as resume.pdf (ignored by Git)
    with open("resume.pdf", "wb") as f:
        f.write(contents)

    return {
        "message": f"Loaded {file.filename}",
        "char_count": len(extracted_text),
    }

@app.post("/analyze")
def analyze_job(payload: JobPayload):
    resume_text, source = load_resume()
    result = analyze_match(resume_text, payload.jd_text)
    result["resume_source"] = source

    if payload.log_to_db:
        con.execute(
            "INSERT INTO job_scans VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                datetime.now(),
                payload.url,
                payload.title,
                payload.company,
                result["final_score"],
                result["semantic_score"],
                result["matched_skills"],
                result["missing_skills"],
                "Scanned",
            ],
        )
    return result