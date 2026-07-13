document.addEventListener("DOMContentLoaded", function () {
    const filterDropdown = document.getElementById("categoryFilter");
    const totalTurnoverElement = document.getElementById("total-turnover");
    const totalOperationalCostElement = document.getElementById("total-operational-cost");
    const totalProfitElement = document.getElementById("total-profit");

    const monthNames = ["", "January", "February", "March", "April", "May", "June", "July",
        "August", "September", "October", "November", "December"];
    let allData = [];

    fetch(`${API_BASE_URL}/api/data`)
        .then(response => {
            if (!response.ok) throw new Error(`API error: ${response.status}`);
            return response.json();
        })
        .then(data => {
            allData = data.map(item => {
                const dateParts = item["Day/Date"].split("/"); // [month, day, year]
                return {
                    ...item,
                    Month: parseInt(dateParts[0]),
                    Year: parseInt(dateParts[2])
                };
            }).filter(item => item.Month && item.Year);

            populateDropdown(allData);
            updateDashboard(allData);

            filterDropdown.addEventListener("change", function () {
                if (filterDropdown.value === "clear") {
                    filterDropdown.value = "";
                    updateDashboard(allData);
                } else {
                    const [month, year] = filterDropdown.value.split("-").map(Number);
                    updateDashboard(allData, month, year);
                }
            });
        })
        .catch(error => console.error("Error loading data from API:", error));

    function populateDropdown(data) {
        const uniqueMonthYear = [
            ...new Set(data.map(item => `${item.Month}-${item.Year}`))
        ];

        uniqueMonthYear.sort((a, b) => {
            const [monthA, yearA] = a.split("-").map(Number);
            const [monthB, yearB] = b.split("-").map(Number);
            return yearA === yearB ? monthA - monthB : yearA - yearB;
        });

        const clearOption = document.createElement("option");
        clearOption.value = "clear";
        clearOption.textContent = "Clear";
        filterDropdown.appendChild(clearOption);

        uniqueMonthYear.forEach(key => {
            const [month, year] = key.split("-").map(Number);
            if (month >= 1 && month <= 12) {
                const option = document.createElement("option");
                option.value = key;
                option.textContent = `${monthNames[month]} ${year}`;
                filterDropdown.appendChild(option);
            }
        });
    }

    function updateDashboard(data, selectedMonth = null, selectedYear = null) {
        const filteredData = (selectedMonth && selectedYear)
            ? data.filter(item => item.Month === selectedMonth && item.Year === selectedYear)
            : data;

        const totalTurnover = filteredData.reduce((sum, row) => sum + (row.Turnover || 0), 0);
        const totalOperationalCost = filteredData.reduce((sum, row) => sum + (row.OperationalCost || 0), 0);
        const totalProfit = filteredData.reduce((sum, row) => sum + (row.Profit || 0), 0);

        totalTurnoverElement.textContent = isNaN(totalTurnover) ? "0" : totalTurnover.toLocaleString();
        totalOperationalCostElement.textContent = isNaN(totalOperationalCost) ? "0" : totalOperationalCost.toLocaleString();
        totalProfitElement.textContent = isNaN(totalProfit) ? "0" : totalProfit.toLocaleString();
    }
});
