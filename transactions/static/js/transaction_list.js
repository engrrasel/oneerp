(function () {
    document.addEventListener("DOMContentLoaded", function () {
        const rows = Array.from(document.querySelectorAll("tr.tx-row"));
        const filterBtns = Array.from(document.querySelectorAll(".tx-filter-btn"));
        const searchInput = document.getElementById("txSearchInput");
        const emptyRow = document.getElementById("txFilterEmptyRow");

        const totalReceivedEl = document.getElementById("txTotalReceived");
        const totalPaidEl = document.getElementById("txTotalPaid");
        const netPrimaryEl = document.getElementById("txNetPrimary");
        const netSecondaryEl = document.getElementById("txNetSecondary");

        // Modern Date Range Picker elements
        const pickerWrap = document.getElementById("txDatePicker");
        const triggerBtn = document.getElementById("txDateTrigger");
        const triggerLabel = document.getElementById("txDateLabel");
        const popover = document.getElementById("txDatePopover");
        const dateFromInput = document.getElementById("txDateFrom");
        const dateToInput = document.getElementById("txDateTo");
        const presetBtns = Array.from(document.querySelectorAll(".tx-preset-btn"));
        const applyDateBtn = document.getElementById("txApplyDatesBtn");
        const clearDateBtn = document.getElementById("txClearDatesBtn");

        let activeType = "all";
        let appliedFrom = "";
        let appliedTo = "";

        function toIsoDate(dateObj) {
            const offsetMs = dateObj.getTimezoneOffset() * 60000;
            return new Date(dateObj.getTime() - offsetMs).toISOString().split("T")[0];
        }

        function setPopoverOpen(open) {
            if (!popover || !triggerBtn) return;
            popover.classList.toggle("d-none", !open);
            triggerBtn.setAttribute("aria-expanded", open ? "true" : "false");
        }

        function updateDateTriggerUI() {
            if (!triggerLabel || !triggerBtn) return;
            if (appliedFrom && appliedTo) {
                triggerLabel.textContent =
                    appliedFrom === appliedTo ? appliedFrom : `${appliedFrom} → ${appliedTo}`;
                triggerBtn.classList.add("is-active");
            } else if (appliedFrom) {
                triggerLabel.textContent = `From ${appliedFrom}`;
                triggerBtn.classList.add("is-active");
            } else if (appliedTo) {
                triggerLabel.textContent = `Until ${appliedTo}`;
                triggerBtn.classList.add("is-active");
            } else {
                triggerLabel.textContent = "Date Range";
                triggerBtn.classList.remove("is-active");
            }
        }

        function formatSingleEntry(code, val, signed = false) {
            const prefix = code === "BDT" ? "৳" : code;
            const sign = signed && val > 0 ? "+" : signed && val < 0 ? "-" : "";
            const formatted = Math.abs(val).toLocaleString(undefined, {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
            });
            return `${sign} ${prefix} ${formatted}`.trim();
        }

        function formatCurrencyMap(totalsMap, signed = false) {
            const entries = Object.entries(totalsMap).filter(([, val]) => Math.abs(val) > 0.0001);
            if (!entries.length) {
                return "৳ 0.00";
            }
            return entries
                .map(([code, val]) => formatSingleEntry(code, val, signed))
                .join(" • ");
        }

        function splitNetTotals(netByCurr) {
            const entries = Object.entries(netByCurr).filter(([, val]) => Math.abs(val) > 0.0001);
            const primaryEntry = entries.find(([code]) => code === "BDT") || entries[0] || null;
            const secondaryEntries = entries.filter(
                ([code]) => primaryEntry && code !== primaryEntry[0]
            );

            return {
                primaryText: primaryEntry
                    ? formatSingleEntry(primaryEntry[0], primaryEntry[1], true)
                    : "৳ 0.00",
                secondaryText: secondaryEntries.length
                    ? secondaryEntries
                          .map(([code, val]) => formatSingleEntry(code, val, true))
                          .join(" • ")
                    : "—",
            };
        }

        function applyFilters() {
            const query = (searchInput?.value || "").trim().toLowerCase();

            const receivedByCurr = {};
            const paidByCurr = {};
            const netByCurr = {};
            let visibleCount = 0;

            rows.forEach((row) => {
                const rowType = row.dataset.type || "";
                const rowDate = row.dataset.date || "";
                const rowSearch = (row.dataset.search || "").toLowerCase();
                const curr = (row.dataset.currency || "BDT").toUpperCase();
                const amount = Number(row.dataset.amount || 0);

                const matchesType = activeType === "all" || rowType === activeType;
                const matchesSearch = !query || rowSearch.includes(query);
                const matchesFrom = !appliedFrom || (rowDate && rowDate >= appliedFrom);
                const matchesTo = !appliedTo || (rowDate && rowDate <= appliedTo);

                const show = matchesType && matchesSearch && matchesFrom && matchesTo;
                row.classList.toggle("d-none", !show);

                if (show) {
                    visibleCount += 1;
                    if (rowType === "income") {
                        receivedByCurr[curr] = (receivedByCurr[curr] || 0) + amount;
                        netByCurr[curr] = (netByCurr[curr] || 0) + amount;
                    } else if (rowType === "expense") {
                        paidByCurr[curr] = (paidByCurr[curr] || 0) + amount;
                        netByCurr[curr] = (netByCurr[curr] || 0) - amount;
                    }
                }
            });

            if (emptyRow) {
                emptyRow.classList.toggle("d-none", !(rows.length > 0 && visibleCount === 0));
            }

            if (totalReceivedEl) totalReceivedEl.textContent = formatCurrencyMap(receivedByCurr);
            if (totalPaidEl) totalPaidEl.textContent = formatCurrencyMap(paidByCurr);

            const splitNet = splitNetTotals(netByCurr);
            if (netPrimaryEl) netPrimaryEl.textContent = splitNet.primaryText;
            if (netSecondaryEl) netSecondaryEl.textContent = splitNet.secondaryText;
        }

        // Preset buttons
        presetBtns.forEach((btn) => {
            btn.addEventListener("click", function () {
                const preset = btn.dataset.preset;
                const now = new Date();
                const todayStr = toIsoDate(now);

                let from = "";
                let to = todayStr;

                if (preset === "today") {
                    from = todayStr;
                    to = todayStr;
                } else if (preset === "7d") {
                    const d = new Date(now);
                    d.setDate(d.getDate() - 6);
                    from = toIsoDate(d);
                } else if (preset === "month") {
                    from = toIsoDate(new Date(now.getFullYear(), now.getMonth(), 1));
                } else if (preset === "last_month") {
                    from = toIsoDate(new Date(now.getFullYear(), now.getMonth() - 1, 1));
                    to = toIsoDate(new Date(now.getFullYear(), now.getMonth(), 0));
                }

                if (dateFromInput) dateFromInput.value = from;
                if (dateToInput) dateToInput.value = to;
                presetBtns.forEach((b) => b.classList.toggle("active", b === btn));
            });
        });

        triggerBtn?.addEventListener("click", function (e) {
            e.stopPropagation();
            const isOpen = popover && !popover.classList.contains("d-none");
            setPopoverOpen(!isOpen);
        });

        applyDateBtn?.addEventListener("click", function () {
            appliedFrom = dateFromInput?.value || "";
            appliedTo = dateToInput?.value || "";
            updateDateTriggerUI();
            applyFilters();
            setPopoverOpen(false);
        });

        clearDateBtn?.addEventListener("click", function () {
            appliedFrom = "";
            appliedTo = "";
            if (dateFromInput) dateFromInput.value = "";
            if (dateToInput) dateToInput.value = "";
            presetBtns.forEach((b) => b.classList.remove("active"));
            updateDateTriggerUI();
            applyFilters();
            setPopoverOpen(false);
        });

        document.addEventListener("click", function (e) {
            if (pickerWrap && !pickerWrap.contains(e.target)) {
                setPopoverOpen(false);
            }
        });

        document.addEventListener("keydown", function (e) {
            if (e.key === "Escape") setPopoverOpen(false);
        });

        filterBtns.forEach((btn) => {
            btn.addEventListener("click", function () {
                activeType = btn.dataset.filter || "all";
                filterBtns.forEach((b) => b.classList.toggle("active", b === btn));
                applyFilters();
            });
        });

        searchInput?.addEventListener("input", applyFilters);

        updateDateTriggerUI();
        applyFilters();
    });
})();