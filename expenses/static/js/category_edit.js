(function () {
    const form = document.getElementById('categoryAddForm') || document.getElementById('categoryEditForm');
    const nameInput = document.getElementById('id_category_name');
    const typeSelect = document.getElementById('id_category_type');
    const submitBtn = document.getElementById('catSubmitBtn');
    const presetButtons = document.querySelectorAll('.cat-preset-btn');
    const typePills = document.querySelectorAll('.cat-type-pill');

    function syncTypePills() {
        if (!typeSelect || !typePills.length) return;
        const current = typeSelect.value;
        typePills.forEach((pill) => {
            const val = pill.dataset.typeValue;
            pill.classList.remove('active-income', 'active-expense');
            if (val === current && val === 'income') {
                pill.classList.add('active-income');
            } else if (val === current && val === 'expense') {
                pill.classList.add('active-expense');
            }
        });
    }

    presetButtons.forEach((btn) => {
        btn.addEventListener('click', () => {
            if (!nameInput) return;
            nameInput.value = btn.dataset.preset || '';
            nameInput.focus();
        });
    });

    typePills.forEach((pill) => {
        pill.addEventListener('click', () => {
            if (!typeSelect) return;
            typeSelect.value = pill.dataset.typeValue || 'expense';
            syncTypePills();
        });
    });

    if (typeSelect) {
        typeSelect.addEventListener('change', syncTypePills);
        syncTypePills();
    }

    if (form) {
        form.addEventListener('submit', () => {
            if (!submitBtn) return;
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin me-1"></i> Saving...';
        });
    }
})();