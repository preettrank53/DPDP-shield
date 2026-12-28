const EXAMPLES = {
    pan_phone: "My PAN is QWERT1234Z and my phone is 9876543210.",
    aadhaar: "My Aadhaar number is 1234 5678 9012.",
    upi: "Please refund to my UPI ID: preet@okaxis",
    multiline_bank:
        "Bank Name: HDFC Bank\nCustomer Name: Preet\nBranch: Surat\n\nAccount Details:\n123456789012\n\nPlease check my account.",
    hinglish: "Bhai mera PAN QWERT1234Z hai aur mobile no 9876543210 hai, jaldi check krdo.",
    all_five:
        "My PAN is QWERT1234Z, Aadhaar is 1234 5678 9012, phone is 9876543210, UPI is preet@okaxis and bank account is 12345678901.",
    ambiguous: "My number is 123456789012.",
    reference: "Bank Name: HDFC Bank\nReference Number:\n123456789012"
};

const messageInput = document.getElementById("messageInput");
const domainSelect = document.getElementById("domainSelect");
const exampleSelect = document.getElementById("exampleSelect");
const scanBtn = document.getElementById("scanBtn");
const clearBtn = document.getElementById("clearBtn");
const loadExampleBtn = document.getElementById("loadExampleBtn");
const copyBtn = document.getElementById("copyBtn");

const errorBox = document.getElementById("errorBox");
const resultsSection = document.getElementById("resultsSection");
const selectedDomain = document.getElementById("selectedDomain");
const totalDetections = document.getElementById("totalDetections");
const detectedTypes = document.getElementById("detectedTypes");
const typeCounts = document.getElementById("typeCounts");
const explanationBody = document.getElementById("explanationBody");
const maskedOutput = document.getElementById("maskedOutput");
const copyStatus = document.getElementById("copyStatus");

function showError(message) {
    errorBox.textContent = message;
    errorBox.classList.remove("hidden");
}

function clearError() {
    errorBox.textContent = "";
    errorBox.classList.add("hidden");
}

function clearResults() {
    clearError();
    resultsSection.classList.add("hidden");
    totalDetections.textContent = "0";
    detectedTypes.textContent = "None";
    typeCounts.textContent = "None";
    explanationBody.replaceChildren();
    maskedOutput.textContent = "";
    copyStatus.textContent = "";
}

function renderResults(data) {
    clearError();
    selectedDomain.textContent = data.domain || "fintech";
    totalDetections.textContent = String(data.detection_count);
    detectedTypes.textContent =
        data.detected_types.length > 0 ? data.detected_types.join(", ") : "None";

    const counts = {};
    for (const item of data.detections) {
        counts[item.entity_type] = (counts[item.entity_type] || 0) + 1;
    }
    const countEntries = Object.entries(counts).map(([k, v]) => `${k}: ${v}`);
    typeCounts.textContent = countEntries.length > 0 ? countEntries.join(", ") : "None";

    explanationBody.replaceChildren();
    if (data.detections.length === 0) {
        const row = document.createElement("tr");
        const cell = document.createElement("td");
        cell.colSpan = 4;
        cell.textContent = "No supported personal data patterns detected.";
        row.appendChild(cell);
        explanationBody.appendChild(row);
    } else {
        for (const item of data.detections) {
            const row = document.createElement("tr");

            const typeCell = document.createElement("td");
            typeCell.textContent = item.entity_type;

            const classCell = document.createElement("td");
            classCell.textContent = item.confidence;

            const reasonCell = document.createElement("td");
            reasonCell.textContent = item.reason;

            const placeholderCell = document.createElement("td");
            placeholderCell.textContent = item.placeholder;

            row.appendChild(typeCell);
            row.appendChild(classCell);
            row.appendChild(reasonCell);
            row.appendChild(placeholderCell);
            explanationBody.appendChild(row);
        }
    }

    maskedOutput.textContent = data.masked_text;
    copyStatus.textContent = "";
    resultsSection.classList.remove("hidden");
}

async function runScan() {
    clearError();
    const text = messageInput.value;
    if (!text.trim()) {
        showError("Please enter a message before scanning.");
        return;
    }

    try {
        const response = await fetch("/v1/scan", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text, domain: domainSelect.value })
        });

        if (!response.ok) {
            if (response.status === 422) {
                showError("Message must be 1 to 10,000 non-whitespace characters.");
            } else {
                showError("Unable to process the message safely.");
            }
            resultsSection.classList.add("hidden");
            return;
        }

        const data = await response.json();
        renderResults(data);
    } catch (_err) {
        showError("Network error while contacting the scan service.");
        resultsSection.classList.add("hidden");
    }
}

loadExampleBtn.addEventListener("click", () => {
    const key = exampleSelect.value;
    if (EXAMPLES[key]) {
        messageInput.value = EXAMPLES[key];
        clearError();
    }
});

clearBtn.addEventListener("click", () => {
    messageInput.value = "";
    clearResults();
});

scanBtn.addEventListener("click", runScan);

copyBtn.addEventListener("click", async () => {
    const masked = maskedOutput.textContent;
    if (!masked) {
        return;
    }
    try {
        await navigator.clipboard.writeText(masked);
        copyStatus.textContent = "Copied masked text.";
    } catch (_err) {
        copyStatus.textContent = "Copy failed. Please copy manually.";
    }
});
