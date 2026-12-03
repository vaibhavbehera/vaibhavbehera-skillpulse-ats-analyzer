import re
from sentence_transformers import SentenceTransformer
import numpy as np

# Lightweight 80MB model; runs in <40ms on CPU
model = SentenceTransformer("all-MiniLM-L6-v2")

# Curated Data Science & Analytics skill taxonomy (expandable via JSON)
SKILL_TAXONOMY = {
    "python", "sql", "r", "pandas", "numpy", "scikit-learn", "pytorch",
    "tensorflow", "tableau", "power bi", "looker", "excel", "snowflake",
    "bigquery", "spark", "airflow", "dbt", "aws", "gcp", "azure", "docker",
    "git", "fastapi", "a/b testing", "causal inference", "time series",
    "nlp", "rag", "llm", "duckdb", "postgresql", "etl", "statistics"
}

def extract_skills(text: str) -> set[str]:
    text_lower = text.lower()
    found = set()
    for skill in SKILL_TAXONOMY:
        # Word-boundary regex so "r" doesn't match "spark"
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, text_lower):
            found.add(skill)
    return found

def analyze_match(resume_text: str, jd_text: str) -> dict:
    # 1. Semantic embedding similarity (captures context beyond exact keywords)
    embeddings = model.encode([resume_text, jd_text], normalize_embeddings=True)
    semantic_score = float(np.dot(embeddings[0], embeddings[1])) * 100

    # 2. Hard-skill overlap & gap detection
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(jd_text)

    matched_skills = sorted(list(resume_skills.intersection(jd_skills)))
    missing_skills = sorted(list(jd_skills - resume_skills))

    keyword_score = (len(matched_skills) / len(jd_skills) * 100) if jd_skills else semantic_score

    # Weighted hybrid ATS score (60% hard skills, 40% semantic context)
    final_score = round((0.6 * keyword_score) + (0.4 * semantic_score), 1)

    return {
        "final_score": final_score,
        "semantic_score": round(semantic_score, 1),
        "keyword_score": round(keyword_score, 1),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
    }