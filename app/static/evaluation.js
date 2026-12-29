async function loadEvaluationReport() {
    const errorBox = document.getElementById("evalError");
    try {
        const response = await fetch("/static/evaluation-v2-results.json");
        if (!response.ok) {
            throw new Error("Failed to load V2 evaluation report");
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
        document.getElementById("totalExpected").textContent = String(report.total_expected_detections);
        document.getElementById("totalTp").textContent = String(overall.tp);
        document.getElementById("totalFp").textContent = String(overall.fp);
        document.getElementById("totalFn").textContent = String(overall.fn);

        const tbody = document.getElementById("v2EntityBody");
        tbody.replaceChildren();
        for (const [etype, stats] of Object.entries(report.per_type || {})) {
            const tr = document.createElement("tr");
            const values = [
                etype,
                stats.support,
                stats.predicted,
                stats.tp,
                stats.fp,
                stats.fn,
                `${(Number(stats.precision) * 100).toFixed(2)}%`,
                `${(Number(stats.recall) * 100).toFixed(2)}%`,
                `${(Number(stats.f1) * 100).toFixed(2)}%`,
            ];
            for (const val of values) {
                const td = document.createElement("td");
                td.textContent = String(val);
                tr.appendChild(td);
            }
            tbody.appendChild(tr);
        }

        const v1 = report.v1_baseline || {};
        const v1Ov = v1.overall || {};
        if (v1.total_examples) {
            document.getElementById("v1Examples").textContent = String(v1.total_examples);
            document.getElementById("v1Expected").textContent = String(v1.total_expected_detections);
            document.getElementById("v1Precision").textContent =
                `${(Number(v1Ov.precision) * 100).toFixed(1)}%`;
            document.getElementById("v1Recall").textContent =
                `${(Number(v1Ov.recall) * 100).toFixed(1)}%`;
            document.getElementById("v1F1").textContent =
                `${(Number(v1Ov.f1) * 100).toFixed(1)}%`;
        }
    } catch (_err) {
        errorBox.textContent = "Unable to load evaluation results.";
        errorBox.classList.remove("hidden");
    }
}

loadEvaluationReport();
