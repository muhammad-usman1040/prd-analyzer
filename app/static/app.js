const form = document.querySelector("#upload-form");
const input = document.querySelector("#file-input");
const fileLabel = document.querySelector("#file-label");
const errorBox = document.querySelector("#error");
const progressPanel = document.querySelector("#progress-panel");
const resultsPanel = document.querySelector("#results-panel");
const output = document.querySelector("#output");
const statusLabel = document.querySelector("#status-label");
const progressItems = [...document.querySelectorAll(".progress-list li")];
let results = null;
let currentTab = "agent1";

input.addEventListener("change", () => {
  fileLabel.textContent = input.files[0]?.name || "Choose a PRD document";
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorBox.textContent = "";
  resultsPanel.classList.add("hidden");
  const file = input.files[0];
  if (!file) return;
  if (!/\.(pdf|docx|jpe?g|png)$/i.test(file.name)) {
    errorBox.textContent = "Unsupported file format. Allowed formats: PDF, DOCX, JPG/JPEG, PNG. Maximum size: 5 MB.";
    return;
  }
  if (file.size > 5 * 1024 * 1024) {
    errorBox.textContent = "File exceeds the 5 MB limit. Allowed formats: PDF, DOCX, JPG/JPEG, PNG.";
    return;
  }
  progressPanel.classList.remove("hidden");
  document.querySelector("#submit-button").disabled = true;
  progressItems.forEach((item) => item.className = "");
  try {
    const body = new FormData();
    body.append("file", file);
    const response = await fetch("/api/analyze", { method: "POST", body });
    const created = await response.json();
    if (!response.ok) throw new Error(created.detail || "Upload failed.");
    await watchJob(created.job_id);
  } catch (error) {
    errorBox.textContent = error.message;
    statusLabel.textContent = "Failed";
  } finally {
    document.querySelector("#submit-button").disabled = false;
  }
});

async function watchJob(jobId) {
  while (true) {
    const response = await fetch(`/api/status/${jobId}`);
    const state = await response.json();
    statusLabel.textContent = state.stage;
    state.progress.forEach((stage) => {
      const match = stage.match(/Agent ([1-4]) (running|complete)/);
      if (!match) return;
      const index = Number(match[1]) - 1;
      progressItems[index].className = match[2] === "complete" ? "done" : "running";
    });
    if (state.status === "failed") throw new Error(state.error || "Analysis failed.");
    if (state.status === "complete") {
      const resultResponse = await fetch(`/api/result/${jobId}`);
      results = await resultResponse.json();
      currentTab = "agent1";
      showOutput();
      resultsPanel.classList.remove("hidden");
      document.querySelectorAll("[data-format]").forEach((link) => {
        link.href = `/api/export/${jobId}/${link.dataset.format}`;
        link.download = `prd-specification.${link.dataset.format}`;
      });
      return;
    }
    await new Promise((resolve) => setTimeout(resolve, 900));
  }
}

function showOutput() {
  document.querySelectorAll(".tab").forEach((tab) => tab.classList.toggle("active", tab.dataset.tab === currentTab));
  output.textContent = JSON.stringify(results[currentTab], null, 2);
}

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    currentTab = tab.dataset.tab;
    if (results) showOutput();
  });
});
