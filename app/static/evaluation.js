async function loadEvaluationReport() {
    const errorBox = document.getElementById("evalError");
    try {
        const response = await fetch("/static/evaluation-v3-results.json");
        if (!response.ok) {
            throw new Error("Failed to load V3 evaluation report");
        }
        const report = await response.json();
        const overall = report.overall || {};

        document.getElementById("overallPrecision").textContent =
            `${(Number(overall.precision) * 100).toFixed(2)}%`;
        document.getElementById("overallRecall").textContent =
            `${(Number(overall.recall) * 100).toFixed(2)}%`;
        document.getElementById("overallF1").textContent =
            `${(Number(overall.f1) * 100).toFixed(2)}%`;

        document.getElementById("totalExamples").textContent = String(report.total_examples);
        document.getElementById("summaryMessages").textContent = String(report.total_examples);
        document.getElementById("totalExpected").textContent = String(report.total_expected_detections);
        document.getElementById("totalTp").textContent = String(overall.tp);
        document.getElementById("totalFp").textContent = String(overall.fp);
        document.getElementById("totalFn").textContent = String(overall.fn);
    } catch (_err) {
        errorBox.textContent = "Unable to load evaluation results.";
        errorBox.classList.remove("hidden");
    }
}

loadEvaluationReport();
