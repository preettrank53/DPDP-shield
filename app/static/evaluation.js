async function loadEvaluationReport() {
    const errorBox = document.getElementById("evalError");
    try {
        const response = await fetch("/static/evaluation-v2-results.json");
        if (!response.ok) {
            throw new Error("Failed to load evaluation report");
        }
        const report = await response.json();
        const overall = report.overall || {};

        document.getElementById("overallPrecision").textContent =
            `${(Number(overall.precision) * 100).toFixed(2)}%`;
        document.getElementById("overallRecall").textContent =
            `${(Number(overall.recall) * 100).toFixed(2)}%`;
        document.getElementById("overallF1").textContent =
            `${(Number(overall.f1) * 100).toFixed(2)}%`;

        document.getElementById("totalExamples").textContent = Number(report.total_examples).toLocaleString();
        document.getElementById("totalExpected").textContent = Number(report.total_expected_detections).toLocaleString();
        document.getElementById("totalTp").textContent = Number(overall.tp).toLocaleString();
        document.getElementById("totalFp").textContent = Number(overall.fp).toLocaleString();
        document.getElementById("totalFn").textContent = Number(overall.fn).toLocaleString();
    } catch (_err) {
        errorBox.textContent = "Unable to load evaluation results.";
        errorBox.classList.remove("hidden");
    }
}

loadEvaluationReport();
