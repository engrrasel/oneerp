(function () {
    const filterButtons = document.querySelectorAll('.tx-filter-btn');
    const searchInput = document.getElementById('txSearchInput');
    const rows = document.querySelectorAll('.tx-row');
    const emptyFilterRow = document.getElementById('txFilterEmptyRow');

    let activeType = 'all';

    function applyFilters() {
        const query = (searchInput ? searchInput.value : '').trim().toLowerCase();
        let visibleCount = 0;

        rows.forEach((row) => {
            const rowType = row.dataset.type || '';
            const rowText = (row.dataset.search || '').toLowerCase();

            const matchesType = activeType === 'all' || rowType === activeType;
            const matchesQuery = !query || rowText.includes(query);
            const show = matchesType && matchesQuery;

            row.style.display = show ? '' : 'none';
            if (show) {
                visibleCount += 1;
            }
        });

        if (emptyFilterRow) {
            emptyFilterRow.classList.toggle('d-none', visibleCount > 0 || rows.length === 0);
        }
    }

    filterButtons.forEach((btn) => {
        btn.addEventListener('click', () => {
            activeType = btn.dataset.filter || 'all';
            filterButtons.forEach((b) => b.classList.toggle('active', b === btn));
            applyFilters();
        });
    });

    if (searchInput) {
        searchInput.addEventListener('input', applyFilters);
    }
})();