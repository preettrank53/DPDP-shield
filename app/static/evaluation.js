async function loadEvaluationReport() {
    const errorBox = document.getElementById("evalError");
    try {
        const response = await fetch("/static/evaluation-results.json");
        if (!response.ok) {
            throw new Error("Failed to load evaluation report");
        }
        const report = await response.json();

        document.getElementById("datasetName").textContent =
            `${report.dataset_name} (v${report.dataset_version})`;
        document.getElementById("totalExamples").textContent = String(report.total_examples);
        document.getElementById("totalExpected").textContent = String(report.total_expected_detections);
        document.getElementById("evaluationDate").textContent = report.evaluation_date;

        const tbody = document.getElementById("metricsBody");
        tbody.replaceChildren();

        const rows = [
            ...Object.entries(report.per_type),
            ["OVERALL", report.overall],
        ];

        for (const [label, stats] of rows) {
            const tr = document.createElement("tr");

            const typeCell = document.createElement("td");
            typeCell.textContent = label;

            const pCell = document.createElement("td");
            pCell.textContent = Number(stats.precision).toFixed(4);

            const rCell = document.createElement("td");
            rCell.textContent = Number(stats.recall).toFixed(4);

            const f1Cell = document.createElement("td");
            f1Cell.textContent = Number(stats.f1).toFixed(4);

            tr.appendChild(typeCell);
            tr.appendChild(pCell);
            tr.appendChild(rCell);
            tr.appendChild(f1Cell);
            tbody.appendChild(tr);
        }

        document.getElementById("totalFp").textContent = String(report.overall.fp);
        document.getElementById("totalFn").textContent = String(report.overall.fn);
        document.getElementById("errorTotalExamples").textContent = String(report.total_examples);

        const list = document.getElementById("limitationsList");
        list.replaceChildren();
        for (const text of report.known_limitations || []) {
            const li = document.createElement("li");
            li.textContent = text;
            list.appendChild(li);
        }
    } catch (_err) {
        errorBox.textContent = "Unable to load evaluation results.";
        errorBox.classList.remove("hidden");
    }
}

loadEvaluationReport();
