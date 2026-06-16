const API_BASE = "/api/v1";

const uploadForm = document.getElementById("uploadForm");
const uploadStatus = document.getElementById("uploadStatus");

const refreshReportsButton = document.getElementById("refreshReports");
const reportsList = document.getElementById("reportsList");
const reportSelect = document.getElementById("reportSelect");

const chatForm = document.getElementById("chatForm");
const chatStatus = document.getElementById("chatStatus");
const answerBox = document.getElementById("answerBox");
const answerText = document.getElementById("answerText");
const routeBadge = document.getElementById("routeBadge");
const contextCount = document.getElementById("contextCount");
const citationsList = document.getElementById("citationsList");

function setMessage(element, message, type = "info") {
    element.className = `message ${type}`;
    element.textContent = message;
}

function clearMessage(element) {
    element.className = "message";
    element.textContent = "";
}

function escapeHtml(value) {
    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

uploadForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const companyName = document.getElementById("companyName").value.trim();
    const fiscalYear = document.getElementById("fiscalYear").value;
    const reportType = document.getElementById("reportType").value;
    const pdfFile = document.getElementById("pdfFile").files[0];

    if (!companyName || !pdfFile) {
        setMessage(uploadStatus, "Please enter company name and choose a PDF.", "error");
        return;
    }

    const formData = new FormData();
    formData.append("company_name", companyName);
    formData.append("report_type", reportType);
    formData.append("file", pdfFile);

    if (fiscalYear) {
        formData.append("fiscal_year", fiscalYear);
    }

    try {
        setMessage(uploadStatus, "Uploading report. Processing will start after upload...", "info");

        const response = await fetch(`${API_BASE}/upload/report`, {
            method: "POST",
            body: formData,
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Upload failed.");
        }

        setMessage(
            uploadStatus,
            `Uploaded successfully. Report ID: ${data.report_id}. Click Refresh until status becomes ready.`,
            "success"
        );

        uploadForm.reset();
        await loadReports();

    } catch (error) {
        setMessage(uploadStatus, error.message, "error");
    }
});

refreshReportsButton.addEventListener("click", async () => {
    await loadReports();
});

async function loadReports() {
    try {
        reportsList.innerHTML = `<p class="muted">Loading reports...</p>`;

        const response = await fetch(`${API_BASE}/reports`);
        const reports = await response.json();

        if (!response.ok) {
            throw new Error("Could not load reports.");
        }

        renderReports(reports);
        renderReportSelect(reports);

    } catch (error) {
        reportsList.innerHTML = `<p class="message error">${escapeHtml(error.message)}</p>`;
    }
}

function renderReports(reports) {
    if (!reports.length) {
        reportsList.innerHTML = `<p class="muted">No reports uploaded yet.</p>`;
        return;
    }

    reportsList.innerHTML = reports.map((report) => {
        const status = escapeHtml(report.status);

        return `
            <div class="report-item">
                <div class="report-title">
                    ${escapeHtml(report.company_name)}
                    ${report.fiscal_year ? `(${escapeHtml(report.fiscal_year)})` : ""}
                </div>

                <div class="report-meta">
                    Report ID: ${escapeHtml(report.id)}<br />
                    File: ${escapeHtml(report.filename)}<br />
                    Type: ${escapeHtml(report.report_type)}<br />
                    Pages: ${report.total_pages || "Not processed yet"}<br />
                    Status:
                    <span class="status ${status}">
                        ${status}
                    </span>
                    ${report.error_message ? `<br />Error: ${escapeHtml(report.error_message)}` : ""}
                </div>
            </div>
        `;
    }).join("");
}

function renderReportSelect(reports) {
    const currentValue = reportSelect.value;

    reportSelect.innerHTML = `
        <option value="">All reports / no specific report</option>
    `;

    reports.forEach((report) => {
        const label = `${report.id} - ${report.company_name} ${report.fiscal_year || ""} [${report.status}]`;
        const option = document.createElement("option");
        option.value = report.id;
        option.textContent = label;

        if (String(report.id) === currentValue) {
            option.selected = true;
        }

        reportSelect.appendChild(option);
    });
}

chatForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const reportId = reportSelect.value;
    const query = document.getElementById("query").value.trim();
    const topK = Number(document.getElementById("topK").value || 6);

    if (!query) {
        setMessage(chatStatus, "Please enter a question.", "error");
        return;
    }

    const payload = {
        query,
        top_k: topK,
    };

    if (reportId) {
        payload.report_id = Number(reportId);
    }

    try {
        answerBox.classList.add("hidden");
        setMessage(chatStatus, "Thinking with Advanced RAG retrieval...", "info");

        const response = await fetch(`${API_BASE}/chat`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(payload),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Chat request failed.");
        }

        clearMessage(chatStatus);
        renderAnswer(data);

    } catch (error) {
        setMessage(chatStatus, error.message, "error");
    }
});

function renderAnswer(data) {
    answerBox.classList.remove("hidden");

    routeBadge.textContent = `Route: ${data.route}`;
    contextCount.textContent = `Retrieved Contexts: ${data.retrieved_context_count}`;
    answerText.textContent = data.answer || "No answer returned.";

    if (!data.citations || !data.citations.length) {
        citationsList.innerHTML = `<p class="muted">No citations returned.</p>`;
        return;
    }

    citationsList.innerHTML = data.citations.map((citation) => {
        return `
            <div class="citation-item">
                <strong>${escapeHtml(citation.company_name)}</strong><br />
                Report ID: ${escapeHtml(citation.report_id)}<br />
                Fiscal Year: ${citation.fiscal_year || "N/A"}<br />
                Page: ${citation.page_start || "N/A"}${citation.page_end && citation.page_end !== citation.page_start ? `-${citation.page_end}` : ""}<br />
                Chunk ID: ${escapeHtml(citation.chunk_id)}<br />
                Score: ${citation.score ? Number(citation.score).toFixed(4) : "N/A"}
            </div>
        `;
    }).join("");
}

loadReports();