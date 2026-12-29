document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('transaction-form');
    if (!form) return;

    const typeSelect = form.querySelector('[name="transaction_type"]');
    const amountInput = form.querySelector('#id_amount') || form.querySelector('[name="amount"]');
    const notesInput = form.querySelector('[name="notes"]');
    const submitBtn = document.getElementById('submit-btn');

    if (!typeSelect || !amountInput || !submitBtn) return;

    // Amount ফিল্ডে ফোকাস করলে আগের ভ্যালু সহজে রিপ্লেস করার জন্য সিলেক্ট করা
    function selectAmountValue() {
        try {
            if (typeof amountInput.select === 'function') {
                amountInput.select();
            } else if (typeof amountInput.setSelectionRange === 'function') {
                const len = String(amountInput.value || '').length;
                amountInput.setSelectionRange(0, len);
            }
        } catch (_) {
            // type="number" বা কিছু মোবাইল ব্রাউজারে select() সীমাবদ্ধ থাকলে এড়িয়ে যাবে
        }
    }

    amountInput.addEventListener('focus', function () {
        requestAnimationFrame(selectAmountValue);
    });

    const isEditMode = form.dataset.editMode === 'true';
    const currentStatus = form.dataset.currentStatus || '';
    const currentAmount = parseFloat(form.dataset.currentAmount) || 0;

    const previewDiv = document.createElement('div');
    previewDiv.className = 'tx-preview';
    previewDiv.style.display = 'none';
    submitBtn.parentNode.insertBefore(previewDiv, submitBtn);

    function formatAmount(val) {
        return val.toLocaleString(undefined, {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    }

    function updateFormUI() {
        const type = typeSelect.value;
        const amount = parseFloat(amountInput.value) || 0;

        submitBtn.classList.remove('save-btn--receive', 'save-btn--pay');

        if (!isEditMode) {
            if (type === 'receive' || type === 'income') {
                submitBtn.innerHTML = '<i class="fas fa-arrow-down" aria-hidden="true"></i> Collect Money';
                submitBtn.classList.add('save-btn--receive');
                if (notesInput) notesInput.placeholder = 'e.g., Received advance payment / Partial cash collect';
            } else if (type === 'pay' || type === 'expense') {
                submitBtn.innerHTML = '<i class="fas fa-arrow-up" aria-hidden="true"></i> Make Payment';
                submitBtn.classList.add('save-btn--pay');
                if (notesInput) notesInput.placeholder = 'e.g., Paid for invoice / Supplier payment';
            } else {
                submitBtn.innerHTML = '<i class="fas fa-plus" aria-hidden="true"></i> Save Transaction';
                if (notesInput) notesInput.placeholder = 'Write a brief note...';
            }
        }

        if (!type || amount <= 0) {
            previewDiv.style.display = 'none';
            return;
        }

        let newBalance = currentStatus === 'You Will Receive' ? currentAmount : -currentAmount;

        if (type === 'receive' || type === 'income') {
            newBalance -= amount;
        } else if (type === 'pay' || type === 'expense') {
            newBalance += amount;
        }

        let previewHTML = '';
        if (newBalance > 0) {
            previewHTML = `New Balance will be: <span class="tx-preview__val--receive">You Will Receive ৳ ${formatAmount(newBalance)}</span>`;
        } else if (newBalance < 0) {
            previewHTML = `New Balance will be: <span class="tx-preview__val--pay">You Need To Pay ৳ ${formatAmount(Math.abs(newBalance))}</span>`;
        } else {
            previewHTML = 'New Balance will be: <span class="tx-preview__val--settled">Settled (৳ 0.00)</span>';
        }

        previewDiv.style.display = 'block';
        previewDiv.innerHTML = `<i class="fas fa-calculator" aria-hidden="true"></i> ${previewHTML}`;
    }

    typeSelect.addEventListener('change', updateFormUI);
    amountInput.addEventListener('input', updateFormUI);
    updateFormUI();
});