(function () {
    const typeButtons = document.querySelectorAll('.type-btn');
    const typeSelect = document.getElementById('id_transaction_type');

    if (typeButtons.length && typeSelect) {
        function setType(type) {
            typeSelect.value = type;
            typeButtons.forEach((btn) => {
                btn.classList.remove('active-income', 'active-expense');
                if (btn.dataset.type === type) {
                    btn.classList.add(type === 'income' ? 'active-income' : 'active-expense');
                }
            });
        }

        typeButtons.forEach((btn) => {
            btn.addEventListener('click', () => setType(btn.dataset.type));
        });
    }

    const dateInput = document.getElementById('id_transaction_date');
    if (dateInput && !dateInput.value) {
        const now = new Date();
        const localIso = new Date(now.getTime() - now.getTimezoneOffset() * 60000)
            .toISOString()
            .slice(0, 10);
        dateInput.value = localIso;
        dateInput.max = localIso;
    }
})();