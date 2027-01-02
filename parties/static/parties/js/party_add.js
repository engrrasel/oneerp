document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('partyForm');
    if (!form) return;

    const submitBtn = document.getElementById('partySubmitBtn');
    const phoneInput = document.getElementById('id_phone');
    const resultBox = document.getElementById('partyLookupResult');
    const lookupUrl = form.dataset.lookupUrl || '';
    const excludePk = form.dataset.excludePk || '';

    let debounceTimer = null;
    let activeController = null;
    let duplicateDetected = false;

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text == null ? '' : String(text);
        return div.innerHTML;
    }

    function setSubmitBlocked(blocked, message) {
        duplicateDetected = blocked;
        if (!submitBtn) return;

        submitBtn.disabled = blocked;
        submitBtn.classList.toggle('is-disabled', blocked);

        if (blocked && message) {
            submitBtn.title = message;
        } else {
            submitBtn.removeAttribute('title');
        }
    }

    function renderLookup(data, phone) {
        if (!resultBox) return;

        if (!phone) {
            resultBox.innerHTML = '';
            setSubmitBlocked(false);
            return;
        }

        if (data && data.found) {
            const amountText = data.status_amount ? `৳ ${escapeHtml(data.status_amount)}` : '';
            resultBox.innerHTML = `
                <div class="party-lookup-box" role="status">
                    <div class="party-lookup-header">
                        <div>
                            <strong>এই নম্বরে Party ইতিমধ্যে আছে:</strong> ${escapeHtml(data.name)}
                        </div>
                        <a href="${escapeHtml(data.detail_url)}" class="party-lookup-link">
                            <i class="fas fa-external-link-alt" aria-hidden="true"></i>
                            <span>Open Details</span>
                        </a>
                    </div>
                    <div class="party-lookup-meta">
                        <span>Role: <strong>${escapeHtml(data.role)}</strong></span>
                        <span>Phone: <strong>${escapeHtml(data.phone)}</strong></span>
                        <span>Status: <strong>${escapeHtml(data.status)}</strong> ${amountText}</span>
                    </div>
                </div>
            `;
            setSubmitBlocked(true, 'এই ফোন নম্বর দিয়ে ইতিমধ্যে একটি Party রয়েছে।');
        } else {
            resultBox.innerHTML = `
                <div class="party-lookup-box party-lookup-box--new" role="status">
                    নতুন নম্বর — নিচের তথ্য পূরণ করে Party যুক্ত করতে পারেন।
                </div>
            `;
            setSubmitBlocked(false);
        }
    }

    async function runLookup() {
        if (!phoneInput || !lookupUrl) return;
        const phone = phoneInput.value.trim();

        if (activeController) {
            activeController.abort();
        }

        if (!phone || phone.length < 6) {
            if (resultBox) resultBox.innerHTML = '';
            setSubmitBlocked(false);
            return;
        }

        activeController = new AbortController();
        const params = new URLSearchParams({ phone: phone });
        if (excludePk) {
            params.set('exclude_pk', excludePk);
        }

        try {
            const response = await fetch(`${lookupUrl}?${params.toString()}`, {
                method: 'GET',
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
                signal: activeController.signal,
            });
            if (!response.ok) return;
            const data = await response.json();
            renderLookup(data, phone);
        } catch (err) {
            if (err.name !== 'AbortError') {
                console.error('Phone lookup failed:', err);
            }
        }
    }

    if (phoneInput) {
        // Add Party পেজে ঢুকলেই অটো ফোনের ঘরে কার্সর থাকবে
        if (!excludePk) {
            setTimeout(function () {
                phoneInput.focus();
                const len = phoneInput.value.length;
                if (len > 0 && phoneInput.setSelectionRange) {
                    phoneInput.setSelectionRange(len, len);
                }
            }, 50);
        }

        phoneInput.addEventListener('input', function () {
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(runLookup, 300);
        });
        phoneInput.addEventListener('blur', runLookup);

        if (phoneInput.value.trim().length >= 6) {
            runLookup();
        }
    }

    form.addEventListener('submit', function (e) {
        if (duplicateDetected) {
            e.preventDefault();
            if (phoneInput) phoneInput.focus();
            return;
        }

        if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.classList.add('is-submitting');
            const label = submitBtn.querySelector('span');
            if (label) {
                label.textContent = 'Saving...';
            }
        }
    });
});