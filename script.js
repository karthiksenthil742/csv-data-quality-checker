
const fileInput = document.getElementById("fileInput");
const dropZone = document.getElementById("dropZone");
const analyzeBtn = document.getElementById("analyzeBtn");
const fileInfo = document.getElementById("fileInfo");
const statusText = document.getElementById("status");

let selectedFile = null;
let analysisResult = null;


// ==========================================
// 1. FILE SELECTION
// ==========================================

function selectFile(file) {

    if (!file) return;

    const extension = file.name.split(".").pop().toLowerCase();

    if (!["csv", "zip"].includes(extension)) {
        statusText.textContent = "Please select a CSV or ZIP file.";
        return;
    }

    if (file.size > 4 * 1024 * 1024) {
        statusText.textContent = "File exceeds the 4 MB limit.";
        return;
    }

    selectedFile = file;

    fileInfo.classList.remove("hidden");
    fileInfo.textContent =
        `Selected: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;

    analyzeBtn.disabled = false;
    statusText.textContent = "";

    document.getElementById("zipSelection").classList.add("hidden");
}

fileInput.addEventListener("change", () => {
    selectFile(fileInput.files[0]);
});

dropZone.addEventListener("dragover", event => {
    event.preventDefault();
    dropZone.classList.add("dragging");
});

dropZone.addEventListener("dragleave", () => {
    dropZone.classList.remove("dragging");
});

dropZone.addEventListener("drop", event => {
    event.preventDefault();
    dropZone.classList.remove("dragging");
    selectFile(event.dataTransfer.files[0]);
});


// ==========================================
// 2. ZIP FILE SELECTION
// ==========================================

async function getZipFiles() {

    const formData = new FormData();
    formData.append("file", selectedFile);

    const response = await fetch("/api/files", {
        method: "POST",
        body: formData
    });

    const result = await response.json();

    if (!response.ok) {
        throw new Error(result.error || "Unable to read ZIP file.");
    }

    const select = document.getElementById("csvSelect");
    select.innerHTML = "";

    result.csv_files.forEach(name => {

        const option = document.createElement("option");
        option.value = name;
        option.textContent = name;

        select.appendChild(option);
    });

    if (!result.csv_files.length) {
        throw new Error("No CSV files found in ZIP.");
    }

    document.getElementById("zipSelection")
        .classList.remove("hidden");
}


// ==========================================
// 3. DATASET ANALYSIS
// ==========================================

analyzeBtn.addEventListener("click", analyzeDataset);

async function analyzeDataset() {

    if (!selectedFile) return;

    analyzeBtn.disabled = true;
    statusText.textContent = "Analysing your dataset...";

    try {

        const extension = selectedFile.name.split(".").pop().toLowerCase();

        if (extension === "zip") {
            await getZipFiles();
        }

        const formData = new FormData();

        formData.append("file", selectedFile);

        if (extension === "zip") {
            formData.append(
                "csv_member",
                document.getElementById("csvSelect").value
            );
        }

        const response = await fetch("/api/analyze", {
            method: "POST",
            body: formData
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Analysis failed.");
        }

        analysisResult = result;

        renderDashboard(result);

        document.getElementById("results")
            .classList.remove("hidden");

        statusText.textContent = "Analysis completed successfully!";

        document.getElementById("results")
            .scrollIntoView({ behavior: "smooth" });

    } catch (error) {

        statusText.textContent = error.message;

    } finally {

        analyzeBtn.disabled = false;
    }
}


// ==========================================
// 4. RENDER DASHBOARD
// ==========================================

function renderDashboard(result) {

    const overview = result.analysis.overview;
    const score = result.quality_score;

    document.getElementById("qualityScore").textContent =
        score.quality_score + "/100";

    document.getElementById("qualityGrade").textContent =
        score.grade;

    document.getElementById("totalRows").textContent =
        overview.total_rows.toLocaleString();

    document.getElementById("totalColumns").textContent =
        overview.total_columns;

    document.getElementById("missingCount").textContent =
        overview.missing_values.toLocaleString();

    document.getElementById("duplicateCount").textContent =
        overview.duplicate_rows.toLocaleString();

    renderMissingChart(result.analysis.missing_values);
    renderDuplicateChart(overview);
    renderOutlierChart(result.analysis.outliers);
    renderColumnTable(result.analysis.data_types);
}


// ==========================================
// 5. MISSING VALUE CHART
// ==========================================

function renderMissingChart(data) {

    const filtered = data.filter(item => item.missing_count > 0);

    Plotly.newPlot("missingChart", [{
        x: filtered.map(item => item.column),
        y: filtered.map(item => item.missing_count),
        type: "bar",
        marker: { color: "#38bdf8" }
    }], {
        template: "plotly_dark",
        paper_bgcolor: "rgba(0,0,0,0)",
        plot_bgcolor: "rgba(0,0,0,0)",
        margin: { t: 20, b: 65, l: 45, r: 10 },
        yaxis: { title: "Missing count" },
        annotations: filtered.length ? [] : [{
            text: "No missing values detected",
            showarrow: false,
            x: 0.5,
            y: 0.5,
            xref: "paper",
            yref: "paper"
        }]
    }, { responsive: true });
}


// ==========================================
// 6. DUPLICATE CHART
// ==========================================

function renderDuplicateChart(overview) {

    const duplicates = overview.duplicate_rows;
    const unique = overview.total_rows - duplicates;

    Plotly.newPlot("duplicateChart", [{
        labels: ["Unique Rows", "Duplicate Rows"],
        values: [unique, duplicates],
        type: "pie",
        hole: 0.55,
        marker: {
            colors: ["#38bdf8", "#f59e0b"]
        }
    }], {
        template: "plotly_dark",
        paper_bgcolor: "rgba(0,0,0,0)",
        showlegend: true,
        margin: { t: 15, b: 15, l: 15, r: 15 }
    }, { responsive: true });
}


// ==========================================
// 7. OUTLIER CHART
// ==========================================

function renderOutlierChart(data) {

    Plotly.newPlot("outlierChart", [{
        x: data.map(item => item.column),
        y: data.map(item => item.outlier_count),
        type: "bar",
        marker: { color: "#f59e0b" }
    }], {
        template: "plotly_dark",
        paper_bgcolor: "rgba(0,0,0,0)",
        plot_bgcolor: "rgba(0,0,0,0)",
        margin: { t: 20, b: 65, l: 45, r: 10 },
        yaxis: { title: "Outlier count" }
    }, { responsive: true });
}


// ==========================================
// 8. COLUMN INFORMATION TABLE
// ==========================================

function renderColumnTable(data) {

    const table = document.getElementById("columnTable");
    table.innerHTML = "";

    data.forEach(item => {

        const row = document.createElement("tr");

        [
            item.column,
            item.data_type,
            item.unique_values,
            item.null_values
        ].forEach(value => {

            const cell = document.createElement("td");
            cell.textContent = value;
            row.appendChild(cell);

        });

        table.appendChild(row);
    });
}


// ==========================================
// 9. CLEAN AND DOWNLOAD
// ==========================================

document.getElementById("cleanBtn")
    .addEventListener("click", async () => {

    if (!selectedFile) return;

    const formData = new FormData();

    formData.append("file", selectedFile);
    formData.append("missing_strategy", "median_mode");

    const extension = selectedFile.name.split(".").pop().toLowerCase();

    if (extension === "zip") {
        formData.append(
            "csv_member",
            document.getElementById("csvSelect").value
        );
    }

    const button = document.getElementById("cleanBtn");
    const cleanStatus = document.getElementById("cleanStatus");

    button.disabled = true;
    cleanStatus.textContent = "Cleaning dataset...";

    try {

        const response = await fetch("/api/clean", {
            method: "POST",
            body: formData
        });

        if (!response.ok) {

            const error = await response.json();
            throw new Error(error.error || "Cleaning failed.");
        }

        const blob = await response.blob();
        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");
        link.href = url;
        link.download = "cleaned_dataset.csv";
        link.click();

        URL.revokeObjectURL(url);

        cleanStatus.textContent = "Cleaned CSV downloaded successfully!";

    } catch (error) {

        cleanStatus.textContent = error.message;

    } finally {

        button.disabled = false;
    }
});
