(function () {
    const filterButtons = document.querySelectorAll('.cat-filter-btn');
    const searchInput = document.getElementById('catSearchInput');
    const rows = document.querySelectorAll('.cat-row');
    const emptyFilterRow = document.getElementById('catFilterEmptyRow');

    let activeType = 'all';

    function applyFilters() {
        const query = (searchInput ? searchInput.value : '').trim().toLowerCase();
        let visibleCount = 0;

        rows.forEach((row) => {
            const rowType = (row.dataset.type || '').toLowerCase();
            const rowName = (row.dataset.name || '').toLowerCase();

            const matchesType = activeType === 'all' || rowType === activeType;
            const matchesQuery = !query || rowName.includes(query) || rowType.includes(query);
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

    document.querySelectorAll('.cat-delete-link').forEach((link) => {
        link.addEventListener('click', (event) => {
            const name = link.dataset.categoryName || 'this category';
            if (!window.confirm(`Delete "${name}"?`)) {
                event.preventDefault();
            }
        });
    });
})();