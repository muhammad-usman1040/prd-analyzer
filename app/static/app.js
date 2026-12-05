const form = document.querySelector("#upload-form");
const input = document.querySelector("#file-input");
const fileLabel = document.querySelector("#file-label");
const fileDetail = document.querySelector("#file-detail");
const fileMeta = document.querySelector("#file-meta");
const dropZone = document.querySelector("#drop-zone");
const clearFile = document.querySelector("#clear-file");
const errorBox = document.querySelector("#error");
const progressPanel = document.querySelector("#progress-panel");
const resultsPanel = document.querySelector("#results-panel");
const output = document.querySelector("#output");
const statusLabel = document.querySelector("#status-label");
const progressItems = [...document.querySelectorAll(".progress-list li")];
const submitButton = document.querySelector("#submit-button");
let results = null;
let currentTab = "agent1";

function formatBytes(bytes) {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function showSelectedFile(file) {
  fileLabel.textContent = file?.name || "Drop your PRD here";
  fileDetail.textContent = file
    ? `${file.name.split(".").pop().toUpperCase()} document selected`
    : "or click to browse · PDF, DOCX, JPG, PNG";
  fileMeta.textContent = file ? `${formatBytes(file.size)} · 5 MB maximum` : "";
  clearFile.classList.toggle("hidden", !file);
}

input.addEventListener("change", () => showSelectedFile(input.files[0]));

clearFile.addEventListener("click", () => {
  input.value = "";
  showSelectedFile(null);
  input.focus();
});

dropZone.addEventListener("dragover", (event) => {
  event.preventDefault();
  dropZone.classList.add("dragging");
});

dropZone.addEventListener("dragleave", (event) => {
  if (!dropZone.contains(event.relatedTarget)) dropZone.classList.remove("dragging");
});

dropZone.addEventListener("drop", (event) => {
  event.preventDefault();
  dropZone.classList.remove("dragging");
  const file = event.dataTransfer?.files[0];
  if (!file) return;
  input.files = event.dataTransfer.files;
  showSelectedFile(file);
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorBox.textContent = "";
  resultsPanel.classList.add("hidden");
  results = null;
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
  statusLabel.textContent = "Queued";
  submitButton.disabled = true;
  progressItems.forEach((item) => item.className = "");
  try {
    const body = new FormData();
    body.append("file", file);
    const response = await fetch("/api/analyze", { method: "POST", body });
    const created = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(created.detail || "Upload failed.");
    await watchJob(created.job_id);
  } catch (error) {
    errorBox.textContent = error.message || "The analysis could not be completed. Please try again.";
    statusLabel.textContent = "Failed";
    const runningStep = progressItems.find((item) => item.classList.contains("running"));
    runningStep?.classList.replace("running", "failed");
  } finally {
    submitButton.disabled = false;
  }
});

async function watchJob(jobId) {
  while (true) {
    const response = await fetch(`/api/status/${jobId}`);
    if (!response.ok) throw new Error("Could not read the analysis status. Please retry.");
    const state = await response.json();
    statusLabel.textContent = state.stage;
    (state.progress || []).forEach((stage) => {
      const match = stage.match(/Agent ([1-4]) (running|complete)/);
      if (!match) return;
      const index = Number(match[1]) - 1;
      progressItems[index].className = match[2] === "complete" ? "done" : "running";
    });
    if (state.status === "failed") throw new Error(state.error || "Analysis failed.");
    if (state.status === "complete") {
      const resultResponse = await fetch(`/api/result/${jobId}`);
      if (!resultResponse.ok) throw new Error("The analysis finished, but its results could not be loaded.");
      results = await resultResponse.json();
      currentTab = "agent1";
      showOutput();
      resultsPanel.classList.remove("hidden");
      document.querySelectorAll("[data-format]").forEach((link) => {
        link.href = `/api/export/${jobId}/${link.dataset.format}`;
        link.download = `prd-specification.${link.dataset.format}`;
        link.setAttribute("aria-disabled", "false");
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
