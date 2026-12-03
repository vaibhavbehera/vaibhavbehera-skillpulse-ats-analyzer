# SkillPulse — Real-Time ATS Skill-Gap Analyzer & Job Market BI Pipeline

A manifest browser extension backed by a local **FastAPI + Sentence-Transformers + DuckDB** inference engine that scores job descriptions against your PDF resume in real time and logs skill demand trends to a **Streamlit** analytics dashboard.

![SkillPulse Demo](assets/demo.gif)

## Architecture
`Chrome Extension (Manifest V3)` ➔ `FastAPI Local API` ➔ `pypdf + all-MiniLM-L6-v2` ➔ `DuckDB` ➔ `Streamlit BI Dashboard`

- **Direct PDF Resume Parsing:** Extracts and normalizes text directly from your `.pdf` resume via `pypdf`—upload or swap resumes anytime straight from the extension popup.
- **Hybrid ATS Scoring Engine:** Combines deterministic hard-skill gap detection (60%) with dense vector cosine similarity (`all-MiniLM-L6-v2`, 40%) running locally in `<45ms` on CPU.
- **Privacy-First Local Storage:** Zero external cloud calls; your PDF resume and scanned job history remain strictly local in `DuckDB`.

## Quickstart

### 1. Start the Local NLP & DuckDB Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --port 8000