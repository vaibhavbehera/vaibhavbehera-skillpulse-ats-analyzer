const API_BASE = "http://127.0.0.1:8000";

// Check currently loaded resume when popup opens
document.addEventListener("DOMContentLoaded", async () => {
  const infoEl = document.getElementById("resumeInfo");
  try {
    const res = await fetch(`${API_BASE}/resume-status`);
    const data = await res.json();
    infoEl.textContent = `Active Resume: ${data.source} (${data.char_count} chars)`;
  } catch {
    infoEl.textContent = "Backend offline (start FastAPI on :8000)";
  }
});

// Upload PDF resume to FastAPI
document.getElementById("uploadBtn").addEventListener("click", async () => {
  const fileInput = document.getElementById("pdfInput");
  const status = document.getElementById("status");
  if (!fileInput.files.length) {
    status.textContent = "Select a .pdf file first.";
    return;
  }

  const formData = new FormData();
  formData.append("file", fileInput.files[0]);
  status.textContent = "Extracting PDF text...";

  try {
    const res = await fetch(`${API_BASE}/upload-resume`, {
      method: "POST",
      body: formData
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Upload failed");

    document.getElementById("resumeInfo").textContent =
      `Active Resume: resume.pdf (${data.char_count} chars)`;
    status.textContent = "PDF resume updated!";
  } catch (err) {
    status.textContent = `Error: ${err.message}`;
  }
});

// Scrape active tab and analyze JD
document.getElementById("scanBtn").addEventListener("click", async () => {
  const status = document.getElementById("status");
  status.textContent = "Extracting job description...";

  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

  const [{ result: scraped }] = await chrome.scripting.executeScript({
    target: { tabId: tab.id },
    func: () => {
      const jdEl =
        document.querySelector(".jobs-description__content") ||
        document.querySelector("#jobDescriptionText") ||
        document.querySelector("main") ||
        document.body;

      const titleEl =
        document.querySelector(".job-details-jobs-unified-top-card__job-title") ||
        document.querySelector("h1");

      return {
        url: window.location.href,
        title: titleEl ? titleEl.innerText.trim() : document.title,
        company: window.location.hostname,
        jd_text: jdEl.innerText.slice(0, 12000)
      };
    }
  });

  status.textContent = "Running NLP embedding comparison...";

  chrome.runtime.sendMessage({ type: "ANALYZE_JD", payload: scraped }, (response) => {
    if (!response || !response.success) {
      status.textContent = "Error: Is FastAPI running on port 8000?";
      return;
    }

    status.textContent = "Saved to DuckDB!";
    const d = response.data;
    document.getElementById("results").style.display = "block";
    document.getElementById("finalScore").textContent = `${d.final_score}% Match`;
    document.getElementById("subScores").textContent =
      `Hard Skills: ${d.keyword_score}% | Semantic Context: ${d.semantic_score}%`;

    document.getElementById("matchedList").innerHTML =
      d.matched_skills.map((s) => `<span class="tag match">${s}</span>`).join("") || "None";

    document.getElementById("missingList").innerHTML =
      d.missing_skills.map((s) => `<span class="tag miss">${s}</span>`).join("") || "None!";
  });
});