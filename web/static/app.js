const form = document.getElementById("search-form");
const questionEl = document.getElementById("question");
const submitBtn = document.getElementById("submit-btn");
const loadingEl = document.getElementById("loading");
const resultsEl = document.getElementById("results");
const answerTextEl = document.getElementById("answer-text");
const sourcesListEl = document.getElementById("sources-list");
const statusBar = document.getElementById("status-bar");

// Load index stats on page load
fetch("/api/status")
  .then((r) => r.json())
  .then((data) => {
    if (data.ready) {
      statusBar.textContent = `${data.indexed_chunks.toLocaleString()} passages indexed across ${data.episodes} episodes and ${data.guests} guests`;
      statusBar.classList.remove("hidden");
    } else {
      statusBar.textContent = "Index not ready — run `python run_indexing.py` to get started.";
      statusBar.classList.remove("hidden");
    }
  })
  .catch(() => {});

// Submit handler
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = questionEl.value.trim();
  if (!question) return;

  setLoading(true);
  resultsEl.classList.add("hidden");

  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Something went wrong.");
    }

    const data = await res.json();
    renderResults(data);
  } catch (err) {
    answerTextEl.innerHTML = `<p style="color:#dc2626">${err.message}</p>`;
    sourcesListEl.innerHTML = "";
    resultsEl.classList.remove("hidden");
  } finally {
    setLoading(false);
  }
});

function setLoading(on) {
  submitBtn.disabled = on;
  loadingEl.classList.toggle("hidden", !on);
}

function renderResults({ answer, sources }) {
  // Render answer — convert newlines to paragraphs
  const paragraphs = answer
    .split(/\n{2,}/)
    .map((p) => `<p>${escapeHtml(p.trim()).replace(/\n/g, "<br>")}</p>`)
    .join("");
  answerTextEl.innerHTML = paragraphs;

  // Render source cards
  sourcesListEl.innerHTML = "";
  (sources || []).forEach((src, i) => {
    const card = document.createElement("div");
    card.className = "source-card";

    const ytLink = src.youtube_url
      ? `<a class="source-link" href="${escapeHtml(src.youtube_url)}" target="_blank" rel="noopener">Watch ↗</a>`
      : "";

    card.innerHTML = `
      <div class="source-header">
        <div class="source-meta">
          <div class="source-guest">${escapeHtml(src.guest)}</div>
          <div class="source-title">${escapeHtml(src.title)}</div>
        </div>
        <div class="source-actions">
          ${ytLink}
          <span class="source-toggle">Show passage</span>
        </div>
      </div>
      <div class="source-body">${escapeHtml(src.text)}</div>
    `;

    card.querySelector(".source-header").addEventListener("click", () => {
      const open = card.classList.toggle("open");
      card.querySelector(".source-toggle").textContent = open ? "Hide passage" : "Show passage";
    });

    sourcesListEl.appendChild(card);
  });

  resultsEl.classList.remove("hidden");
  resultsEl.scrollIntoView({ behavior: "smooth", block: "start" });
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
