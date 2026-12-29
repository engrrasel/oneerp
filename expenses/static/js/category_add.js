(function () {
    const form = document.getElementById('categoryAddForm');
    const nameInput = document.getElementById('id_category_name');
    const submitBtn = document.getElementById('catSubmitBtn');
    const presetButtons = document.querySelectorAll('.cat-preset-btn');

    presetButtons.forEach((btn) => {
        btn.addEventListener('click', () => {
            if (!nameInput) return;
            nameInput.value = btn.dataset.preset || '';
            nameInput.focus();
        });
    });

    if (form) {
        form.addEventListener('submit', () => {
            if (!submitBtn) return;
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin me-1"></i> Saving...';
        });
    }
})();