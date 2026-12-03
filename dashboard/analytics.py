import streamlit as st
import duckdb
import pandas as pd

st.set_page_config(page_title="Job Market Skill-Gap Analytics", layout="wide")
st.title("Job Market Demand & ATS Readiness Dashboard")

con = duckdb.connect("../backend/jobs.duckdb", read_only=True)
df = con.execute("SELECT * FROM job_scans ORDER BY scanned_at DESC").df()

if df.empty:
    st.info("Scan a few job postings using the Chrome extension to populate analytics!")
else:
    col1, col2, col3 = st.columns(3)
    col1.metric("Jobs Analyzed", len(df))
    col2.metric("Avg ATS Match Score", f"{df['final_score'].mean():.1f}%")
    col3.metric("Avg Semantic Fit", f"{df['semantic_score'].mean():.1f}%")

    # Unnest missing skills in DuckDB SQL to find top skill bottlenecks
    missing_df = con.execute("""
        SELECT unnest(missing_skills) AS skill, COUNT(*) AS demand_count
        FROM job_scans
        GROUP BY skill
        ORDER BY demand_count DESC
        LIMIT 10
    """).df()

    st.subheader("Top Missing Skills Across Target Roles")
    st.bar_chart(missing_df.set_index("skill"))

    st.subheader("Scanned Job History")
    st.dataframe(df[["scanned_at", "title", "final_score", "missing_skills", "url"]])