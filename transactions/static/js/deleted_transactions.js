(function () {
    "use strict";

    try {
        const searchInput = document.getElementById("dtSearchInput");
        const filterButtons = Array.from(document.querySelectorAll(".dt-filter-btn"));
        const rows = Array.from(document.querySelectorAll(".dt-tx-row"));
        const visibleCountEl = document.getElementById("dtVisibleCount");
        const noMatchRow = document.getElementById("dtNoMatchRow");
        const restoreButtons = Array.from(document.querySelectorAll(".dt-restore-btn"));

        let activeType = "all";

        function updateCount(count) {
            if (!visibleCountEl) return;
            visibleCountEl.textContent = `${count} Item${count === 1 ? "" : "s"}`;
        }

        function applyFilters() {
            const query = (searchInput?.value || "").trim().toLowerCase();
            let visible = 0;

            rows.forEach((row) => {
                const rowType = (row.dataset.type || "").toLowerCase();
                const rowText = (row.dataset.search || row.textContent || "").toLowerCase();

                const matchesType = activeType === "all" || rowType === activeType;
                const matchesQuery = !query || rowText.includes(query);

                if (matchesType && matchesQuery) {
                    row.classList.remove("d-none");
                    visible += 1;
                } else {
                    row.classList.add("d-none");
                }
            });

            updateCount(visible);

            if (noMatchRow) {
                noMatchRow.classList.toggle("d-none", !(rows.length > 0 && visible === 0));
            }
        }

        if (searchInput) {
            searchInput.addEventListener("input", applyFilters);
        }

        filterButtons.forEach((btn) => {
            btn.addEventListener("click", () => {
                activeType = (btn.dataset.filter || "all").toLowerCase();
                filterButtons.forEach((b) => b.classList.toggle("is-active", b === btn));
                applyFilters();
            });
        });

        restoreButtons.forEach((btn) => {
            btn.addEventListener("click", () => {
                btn.classList.add("is-loading");
                btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Restoring...';
            });
        });
    } catch (err) {
        if (window.console && typeof window.console.error === "function") {
            window.console.error("Deleted transactions script error:", err);
        }
    }
})();