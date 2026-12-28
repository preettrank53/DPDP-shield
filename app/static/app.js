const DOMAIN_EXAMPLES = {
    fintech: [
        {
            id: "fintech_upi",
            label: "Failed UPI transaction (Synthetic Demo)",
            text:
                "Hello support team,\n" +
                "My UPI payment failed today morning but the amount was debited.\n" +
                "My registered mobile number is 9876543210 and my UPI ID is rahul.verma@okaxis.\n" +
                "For KYC verification, my PAN is ABCDE1234F.\n" +
                "Please check and confirm when the refund will be credited."
        },
        {
            id: "fintech_bank",
            label: "Refund bank details update (Synthetic Demo)",
            text:
                "Hi team,\n" +
                "I need to update my bank details for a pending loan refund.\n" +
                "Account Details:\n" +
                "Account Number: 123456789012\n" +
                "Registered Mobile: 9876543210\n" +
                "UPI ID: preet@ybl\n" +
                "Please update my profile and let me know."
        }
    ],
    healthcare: [
        {
            id: "healthcare_appointment",
            label: "Appointment change request (Synthetic Demo)",
            text:
                "Hello clinic desk,\n" +
                "My name is Priya Sharma and I need to reschedule my Friday appointment.\n" +
                "My contact number is 9876543210.\n" +
                "My Aadhaar number is 1234 5678 9012 for patient record verification.\n" +
                "I live in Ahmedabad and would prefer an afternoon slot."
        },
        {
            id: "healthcare_lab",
            label: "Lab report status inquiry (Synthetic Demo)",
            text:
                "Dear hospital team,\n" +
                "I am Amit Patel and I have not received my blood test report yet.\n" +
                "You can reach me on mobile no. 9123456789.\n" +
                "My Aadhaar details: 2345 6789 0123.\n" +
                "Please share an update on my report status."
        }
    ],
    general_support: [
        {
            id: "general_access",
            label: "Account access after phone change (Synthetic Demo)",
            text:
                "Hi support,\n" +
                "My name is Rohan Mehta and I cannot log in after changing my SIM card.\n" +
                "My old mobile number was 9876543210.\n" +
                "Please help me recover access to my account."
        },
        {
            id: "general_kyc",
            label: "Identity verification help (Synthetic Demo)",
            text:
                "Hello team,\n" +
                "My name is Neha Kulkarni and my verification step is stuck.\n" +
                "Here are my details:\n" +
                "PAN: QWERT1234Z\n" +
                "Phone: 9876543210\n" +
                "Aadhaar: 3456 7890 1234\n" +
                "Please let me know what else is needed."
        }
    ]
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

function populateExamplesForDomain(domain) {
    const examples = DOMAIN_EXAMPLES[domain] || DOMAIN_EXAMPLES.fintech;
    exampleSelect.replaceChildren();
    for (const ex of examples) {
        const option = document.createElement("option");
        option.value = ex.id;
        option.textContent = ex.label;
        exampleSelect.appendChild(option);
    }
}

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

domainSelect.addEventListener("change", () => {
    populateExamplesForDomain(domainSelect.value);
    clearError();
});

loadExampleBtn.addEventListener("click", () => {
    const examples = DOMAIN_EXAMPLES[domainSelect.value] || [];
    const selected = examples.find((ex) => ex.id === exampleSelect.value);
    if (selected) {
        messageInput.value = selected.text;
        clearError();
    }
});

clearBtn.addEventListener("click", () => {
    messageInput.value = "";
    clearResults();
});

scanBtn.addEventListener("click", runScan);

copyBtn.addEventListener("click", async () => {
    const text = maskedOutput.textContent;
    if (!text) return;
    try {
        await navigator.clipboard.writeText(text);
        copyStatus.textContent = "Copied.";
    } catch (_err) {
        copyStatus.textContent = "Copy failed.";
    }
});

populateExamplesForDomain(domainSelect.value);
