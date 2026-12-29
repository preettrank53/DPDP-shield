const EVIDENCE_DOCS = {
    dpdp_act: {
        title: "DPDP Act, 2023 - Section 8 (Printed page 7)",
        subtitle: "MeitY Gazette PDF, page 7 - Data Fiduciary obligations, security safeguards, and erasure.",
        localSrc: "/static/evidence/dpdp-act-2023.pdf#page=7",
        officialUrl: "https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf#page=7",
        officialLabel: "Open Official PDF (DPDP Act, 2023)"
    },
    dpdp_rules: {
        title: "DPDP Rules, 2025 - Rule 6 (Printed page 26)",
        subtitle: "DPDP Rules Gazette PDF, page 26 - Reasonable security safeguards including masking and logs.",
        localSrc: "/static/evidence/dpdp-rules-2025.pdf#page=26",
        officialUrl: "https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf#page=26",
        officialLabel: "Open Official PDF (DPDP Rules, 2025)"
    },
    commencement: {
        title: "Commencement Notification G.S.R. 843(E) - Clause (c) (Page 2)",
        subtitle: "MeitY Commencement Notification, page 2 - Phased commencement schedule (18-month group).",
        localSrc: "/static/evidence/commencement-notification-gsr-843e.pdf#page=2",
        officialUrl: "https://www.meity.gov.in/static/uploads/2025/11/c56ceae6c383460ca69577428d36828b.pdf#page=2",
        officialLabel: "Open Official PDF (G.S.R. 843(E))"
    }
};

const docButtons = document.querySelectorAll(".doc-btn");
const pdfViewer = document.getElementById("pdfViewer");
const previewTitle = document.getElementById("previewTitle");
const previewSubtitle = document.getElementById("previewSubtitle");
const openOfficialPdf = document.getElementById("openOfficialPdf");

function selectDocument(docKey) {
    const doc = EVIDENCE_DOCS[docKey];
    if (!doc) return;

    for (const btn of docButtons) {
        const isSelected = btn.dataset.doc === docKey;
        btn.classList.toggle("active", isSelected);
        btn.setAttribute("aria-pressed", isSelected ? "true" : "false");
    }

    previewTitle.textContent = doc.title;
    previewSubtitle.textContent = doc.subtitle;
    openOfficialPdf.href = doc.officialUrl;
    openOfficialPdf.textContent = doc.officialLabel;
    pdfViewer.src = doc.localSrc;
    pdfViewer.title = doc.title;
}

for (const btn of docButtons) {
    btn.addEventListener("click", () => {
        selectDocument(btn.dataset.doc);
    });
}
