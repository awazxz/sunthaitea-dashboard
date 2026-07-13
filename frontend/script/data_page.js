document.addEventListener('DOMContentLoaded', async function () {
    if (typeof moment !== "undefined") {
        $.fn.dataTable.moment("MM/DD/YYYY");
    } else {
        console.error("Moment.js is not loaded properly!");
    }

    const table = $('#data-table').DataTable({
        paging: true,
        searching: true,
        ordering: true,
        info: true,
        pageLength: 10,
        lengthMenu: [[5, 10, 25, 50, -1], [5, 10, 25, 50, "All"]],
        columnDefs: [{ type: 'date', targets: 0 }],
        order: [[0, 'asc']],
    });

    async function fetchForecast() {
        try {
            const response = await fetch(`${API_BASE_URL}/api/forecast`);
            if (!response.ok) throw new Error(`API error: ${response.status}`);
            const report = await response.json();
            return report.history; // rows already include SARIMAX_Prediction etc.
        } catch (error) {
            console.error('Error fetching forecast from API:', error);
            return [];
        }
    }

    const data = await fetchForecast();
    document.getElementById("loading-message").style.display = "none";
    if (!data.length) {
        alert("Data not found or could not be loaded. Is the API server running?");
        return;
    }

    // Format tanggal dan hitung bulan + tahun
    data.forEach(row => {
        const date = moment(row["Day/Date"], ["M/D/YYYY", "MM/DD/YYYY", "YYYY-MM-DD"], true);
        row["Day/Date"] = date.isValid() ? date.format("YYYY-MM-DD") : "Invalid Date";

        if (date.isValid()) {
            row["Month"] = date.month() + 1;
            row["Year"] = date.year();
            row["MonthYear"] = `${row["Year"]}-${String(row["Month"]).padStart(2, '0')}`;
        } else {
            row["Month"] = null;
            row["Year"] = null;
            row["MonthYear"] = null;
        }
    });

    const uniqueMonthYears = [...new Set(data.map(d => d.MonthYear).filter(Boolean))].sort();

    const monthFilter = document.getElementById('categoryFilter');
    const monthNames = ["", "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"];

    monthFilter.innerHTML = `<option value="all">All Months</option>`;
    uniqueMonthYears.forEach(my => {
        const [year, month] = my.split("-");
        const label = `${monthNames[parseInt(month, 10)]} ${year}`;
        monthFilter.innerHTML += `<option value="${my}">${label}</option>`;
    });

    function populateTable(filteredData) {
        if (!filteredData.length) {
            alert("No matching data found.");
            return;
        }

        table.clear();
        filteredData = filteredData.filter(row => row["Day/Date"] !== "Invalid Date");
        filteredData.sort((a, b) => new Date(a["Day/Date"]) - new Date(b["Day/Date"]));

        filteredData.forEach(row => {
            table.row.add([
                moment(row["Day/Date"]).format("MM/DD/YYYY"),
                row["Production"], row["Outlet"], row["Operational"], row["OperationalCost"],
                row["Turnover"], row["Profit"], row["SARIMAX_Prediction"],
                monthNames[parseInt(row["Month"], 10)]
            ]);
        });

        table.draw();
    }

    populateTable(data);

    monthFilter.addEventListener('change', () => {
        const selectedMonthYear = monthFilter.value;
        const filteredData = selectedMonthYear === "all"
            ? data
            : data.filter(item => item.MonthYear === selectedMonthYear);
        populateTable(filteredData);
    });
});
