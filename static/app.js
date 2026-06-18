/* ============================================================
   RepoChat-AI — app.js
   Frontend logic: upload, analyze, chat, toasts, animations
   ============================================================ */

// ── State ────────────────────────────────────────────────────
let repoLoaded = false;

// ── DOM Ready ────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
    setupDropZone();
    setupFileInput();
    setupEnterKey();
    checkStatus();
});

// ── Status Check ─────────────────────────────────────────────
async function checkStatus() {
    try {
        const res = await fetch("/status");
        const data = await res.json();
        if (data.repository_loaded) {
            setRepoLoaded(data.repository_name, null);
        }
    } catch (_) {}
}

// ── Drop Zone ────────────────────────────────────────────────
function setupDropZone() {
    const zone = document.getElementById("dropZone");
    if (!zone) return;

    zone.addEventListener("dragover", (e) => {
        e.preventDefault();
        zone.classList.add("dragover");
    });
    zone.addEventListener("dragleave", () => zone.classList.remove("dragover"));
    zone.addEventListener("drop", (e) => {
        e.preventDefault();
        zone.classList.remove("dragover");
        const file = e.dataTransfer.files[0];
        if (file) setSelectedFile(file);
    });
}

function setupFileInput() {
    const input = document.getElementById("zipFile");
    if (!input) return;
    input.addEventListener("change", () => {
        if (input.files[0]) setSelectedFile(input.files[0]);
    });
}

function setSelectedFile(file) {
    document.getElementById("zipFile").files; // keep ref
    // Transfer to input via DataTransfer if from drop
    const dt = new DataTransfer();
    dt.items.add(file);
    document.getElementById("zipFile").files = dt.files;

    // Show file name
    const nameEl = document.getElementById("selectedFileName");
    document.getElementById("fileNameText").textContent = file.name;
    nameEl.classList.remove("d-none");

    // Enable button
    document.getElementById("btnUploadZip").disabled = false;
}

// ── Enter Key in Chat ─────────────────────────────────────────
function setupEnterKey() {
    const input = document.getElementById("question");
    if (!input) return;
    input.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            sendQuestion();
        }
    });
}

// ── Upload ZIP ────────────────────────────────────────────────
async function uploadZip() {
    const fileInput = document.getElementById("zipFile");
    if (!fileInput.files || !fileInput.files[0]) {
        showToast("Please select a ZIP file first.", "error");
        return;
    }

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);

    showLoading("Extracting and indexing ZIP file...");
    disableInputs(true);

    try {
        const res = await fetch("/upload-zip", {
            method: "POST",
            body: formData,
        });
        const data = await res.json();

        if (!res.ok || data.error) {
            showToast(data.error || "Upload failed.", "error");
            return;
        }

        showToast(`✓ ${data.repository_name} indexed (${data.file_count} files)`, "success");
        setRepoLoaded(data.repository_name, data.file_count);
        await fetchAISummary();

    } catch (e) {
        showToast("Network error. Is the Flask server running?", "error");
    } finally {
        hideLoading();
        disableInputs(false);
    }
}

// ── Analyze GitHub Repo ───────────────────────────────────────
async function analyzeGithub() {
    const urlInput = document.getElementById("repoUrl");
    const url = urlInput.value.trim();

    if (!url) {
        showToast("Please enter a GitHub repository URL.", "error");
        urlInput.focus();
        return;
    }

    showLoading("Cloning and analyzing GitHub repository...");
    disableInputs(true);

    try {
        const res = await fetch("/analyze-github", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ url }),
        });
        const data = await res.json();

        if (!res.ok || data.error) {
            showToast(data.error || "Analysis failed.", "error");
            return;
        }

        showToast(`✓ ${data.repository_name} cloned and indexed (${data.file_count} files)`, "success");
        setRepoLoaded(data.repository_name, data.file_count);
        await fetchAISummary();

    } catch (e) {
        showToast("Network error. Is the Flask server running?", "error");
    } finally {
        hideLoading();
        disableInputs(false);
    }
}

// ── AI Summary ────────────────────────────────────────────────
async function fetchAISummary() {
    const summaryEmpty   = document.getElementById("summaryEmpty");
    const summaryContent = document.getElementById("summaryContent");

    summaryEmpty.classList.add("d-none");
    summaryContent.classList.remove("d-none");
    summaryContent.innerHTML = `
        <div style="display:flex;align-items:center;gap:10px;color:var(--text-muted);padding:10px 0;">
            <div class="loading-spinner" style="width:20px;height:20px;border-width:2px;margin:0;"></div>
            Generating AI summary…
        </div>`;

    document.getElementById("btnRefreshSummary").classList.remove("d-none");

    try {
        const res = await fetch("/generate-summary", { method: "POST" });
        const data = await res.json();

        if (!res.ok || data.error) {
            summaryContent.textContent = data.error || "Could not generate summary.";
            return;
        }

        summaryContent.innerHTML = formatSummary(data.summary);

    } catch (e) {
        summaryContent.textContent = "⚠️ Failed to load summary. Check your HF API key.";
    }
}

async function refreshSummary() {
    await fetchAISummary();
}

// ── Send Chat Question ────────────────────────────────────────
async function sendQuestion() {
    const input    = document.getElementById("question");
    const question = input.value.trim();

    if (!question) return;

    if (!repoLoaded) {
        showToast("Load a repository first before asking questions.", "error");
        return;
    }

    // Append user message
    appendMessage("user", question);
    input.value = "";

    // Show typing indicator
    showTyping(true);
    scrollChatToBottom();

    try {
        const res = await fetch("/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question }),
        });
        const data = await res.json();

        const answer = data.answer || "⚠️ No response received.";
        const isError = answer.startsWith("⚠️") || !!data.error;
        appendMessage("bot", data.error || answer, isError);

    } catch (e) {
        appendMessage("bot", "⚠️ Network error. Please check your connection.", true);
    } finally {
        showTyping(false);
        scrollChatToBottom();
    }
}

// ── Message Rendering ─────────────────────────────────────────
function appendMessage(role, text, isError = false) {
    const chatBox = document.getElementById("chatBox");

    // Hide welcome message after first real message
    const welcome = document.getElementById("chatWelcome");
    if (welcome) welcome.style.display = "none";

    const row    = document.createElement("div");
    row.className = `message-row ${role === "user" ? "user-row" : ""}`;

    const avatar  = document.createElement("div");
    avatar.className = `message-avatar ${role === "user" ? "user-avatar" : "bot-avatar"}`;
    avatar.innerHTML = role === "user"
        ? '<i class="bi bi-person-fill"></i>'
        : '<i class="bi bi-robot"></i>';

    const bubble  = document.createElement("div");
    bubble.className = `message-bubble ${role === "user" ? "user-bubble" : "bot-bubble"} ${isError ? "error" : ""}`;
    bubble.innerHTML = formatText(text);

    const time    = document.createElement("div");
    time.className = "message-time";
    time.textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

    row.appendChild(avatar);
    row.appendChild(bubble);
    row.appendChild(time);

    chatBox.appendChild(row);
}

function clearChat() {
    const chatBox = document.getElementById("chatBox");
    chatBox.innerHTML = `
        <div class="chat-welcome" id="chatWelcome">
            <div class="welcome-icon"><i class="bi bi-robot"></i></div>
            <p class="welcome-text">Chat cleared. Ask me anything about the loaded repository!</p>
        </div>`;
}

// ── Text Formatting ───────────────────────────────────────────
function formatText(text) {
    // Escape HTML
    let escaped = text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");

    // Bold **text**
    escaped = escaped.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
    // Code `inline`
    escaped = escaped.replace(/`([^`]+)`/g, `<code style="font-family:var(--font-mono);background:rgba(0,0,0,0.3);padding:1px 5px;border-radius:4px;font-size:0.82em;">$1</code>`);
    // Newlines
    escaped = escaped.replace(/\n/g, "<br>");

    return escaped;
}

function formatSummary(text) {
    // Apply basic markdown formatting for the summary panel
    let html = text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");

    // Bold **text**
    html = html.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
    // Inline code
    html = html.replace(/`([^`]+)`/g, `<code style="font-family:var(--font-mono);background:rgba(0,0,0,0.3);padding:1px 5px;border-radius:4px;font-size:0.82em;">$1</code>`);
    // Newlines
    html = html.replace(/\n/g, "<br>");

    return html;
}

// ── UI Helpers ────────────────────────────────────────────────
function setRepoLoaded(name, fileCount) {
    repoLoaded = true;

    // Sidebar status
    const statusEl = document.getElementById("repoStatus");
    statusEl.classList.remove("d-none");
    document.getElementById("repoStatusName").textContent = name;
    if (fileCount !== null) {
        document.getElementById("repoFilesCount").textContent = `${fileCount} files indexed`;
    }

    // Header badge
    const badge = document.getElementById("headerBadge");
    badge.classList.remove("d-none");
    document.getElementById("headerBadgeName").textContent = name;

    // Header subtitle
    document.querySelector(".header-sub").textContent =
        `Loaded: ${name} — Ask questions in the chat below`;
}

function showLoading(msg = "Processing...") {
    document.getElementById("loadingText").textContent = msg;
    document.getElementById("loadingOverlay").classList.remove("d-none");
}
function hideLoading() {
    document.getElementById("loadingOverlay").classList.add("d-none");
}

function showTyping(show) {
    const indicator = document.getElementById("typingIndicator");
    if (show) indicator.classList.remove("d-none");
    else       indicator.classList.add("d-none");
}

function scrollChatToBottom() {
    const chatBox = document.getElementById("chatBox");
    chatBox.scrollTop = chatBox.scrollHeight;
}

function disableInputs(disabled) {
    document.getElementById("btnUploadZip").disabled    = disabled || !document.getElementById("zipFile").files.length;
    document.getElementById("btnAnalyzeGithub").disabled = disabled;
    document.getElementById("btnSend").disabled           = disabled;
    document.getElementById("question").disabled          = disabled;
    document.getElementById("repoUrl").disabled           = disabled;
}

// ── Toast Notifications ───────────────────────────────────────
function showToast(message, type = "info") {
    const container = document.getElementById("toastContainer");

    const typeMap = {
        success: { icon: "bi-check-circle-fill", color: "var(--success)" },
        error:   { icon: "bi-exclamation-triangle-fill", color: "var(--danger)" },
        info:    { icon: "bi-info-circle-fill", color: "var(--accent-1)" },
    };
    const t = typeMap[type] || typeMap.info;

    const toast = document.createElement("div");
    toast.className = `toast-custom toast-${type} d-flex align-items-start gap-2 p-3 mb-2`;
    toast.innerHTML = `
        <i class="bi ${t.icon} mt-1" style="color:${t.color};flex-shrink:0;"></i>
        <span style="font-size:0.85rem;line-height:1.5;">${escapeHtml(message)}</span>
        <button onclick="this.parentElement.remove()" style="background:none;border:none;color:var(--text-muted);cursor:pointer;margin-left:auto;font-size:1rem;line-height:1;">×</button>
    `;
    container.appendChild(toast);

    // Auto-remove after 5s
    setTimeout(() => {
        if (toast.parentElement) {
            toast.style.opacity = "0";
            toast.style.transition = "opacity 0.3s";
            setTimeout(() => toast.remove(), 300);
        }
    }, 5000);
}

function escapeHtml(str) {
    return str
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}