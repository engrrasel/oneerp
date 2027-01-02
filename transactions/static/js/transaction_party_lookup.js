document.addEventListener('DOMContentLoaded', function () {
    const phoneSearch = document.getElementById('partyPhoneSearch');
    const partySelect = document.getElementById('id_party');
    const resultBox = document.getElementById('txPartyLookupResult');
    const quickPartyModalEl = document.getElementById('quickPartyModal');
    const quickPartyForm = document.getElementById('quickPartyForm');
    const quickPartyPhone = document.getElementById('quickPartyPhone');
    const quickPartyName = document.getElementById('quickPartyName');
    const quickPartyError = document.getElementById('quickPartyError');

    if (!phoneSearch || !partySelect || !resultBox) return;

    const lookupUrl = partySelect.dataset.lookupUrl || '';
    let debounceTimer = null;
    let activeController = null;

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text == null ? '' : String(text);
        return div.innerHTML;
    }

    function openQuickPartyModal(prefillPhone) {
        if (!quickPartyModalEl) return;

        if (quickPartyPhone) {
            quickPartyPhone.value = prefillPhone || phoneSearch.value.trim() || '';
        }
        if (quickPartyError) {
            quickPartyError.classList.add('d-none');
            quickPartyError.textContent = '';
        }

        if (window.bootstrap && window.bootstrap.Modal) {
            const modalInstance = window.bootstrap.Modal.getOrCreateInstance(quickPartyModalEl);
            modalInstance.show();
        } else {
            // Fallback যদি Bootstrap JS লোড না থাকে
            quickPartyModalEl.classList.add('show');
            quickPartyModalEl.style.display = 'block';
            quickPartyModalEl.removeAttribute('aria-hidden');
        }
    }

    function ensurePartyOption(id, name, phone) {
        const strId = String(id);
        let option = partySelect.querySelector(`option[value="${strId}"]`);
        if (!option) {
            option = document.createElement('option');
            option.value = strId;
            option.textContent = phone ? `${name} (${phone})` : name;
            option.dataset.phone = phone || '';
            partySelect.appendChild(option);
        }
        partySelect.value = strId;
        partySelect.dispatchEvent(new Event('change', { bubbles: true }));
    }

    function renderFound(data) {
        const amountText = data.status_amount ? `৳ ${escapeHtml(data.status_amount)}` : '';
        resultBox.innerHTML = `
            <div class="p-2 rounded border bg-warning-subtle border-warning-subtle small">
                <div class="d-flex justify-content-between align-items-center gap-2 flex-wrap">
                    <div>
                        <strong>${escapeHtml(data.name)}</strong>
                        <span class="text-muted">(${escapeHtml(data.role)})</span>
                    </div>
                    <div class="d-flex gap-1">
                        <button type="button" class="btn btn-sm btn-dark py-0 px-2" id="selectFoundPartyBtn">
                            Select
                        </button>
                        <a href="${escapeHtml(data.detail_url)}" target="_blank" class="btn btn-sm btn-outline-dark py-0 px-2">
                            Details
                        </a>
                    </div>
                </div>
                <div class="text-muted mt-1">
                    ${escapeHtml(data.status)} ${amountText}
                </div>
            </div>
        `;

        const selectBtn = document.getElementById('selectFoundPartyBtn');
        if (selectBtn) {
            selectBtn.addEventListener('click', function () {
                ensurePartyOption(data.id, data.name, data.phone);
            });
        }
    }

    function renderNotFound(phone) {
        resultBox.innerHTML = `
            <div class="p-2 rounded border bg-light small d-flex justify-content-between align-items-center gap-2 flex-wrap">
                <span class="text-muted">এই নম্বরে Party নেই</span>
                <button
                    type="button"
                    class="btn btn-sm btn-primary py-0 px-2"
                    id="addNewPartyFromLookupBtn">
                    + Add New Party
                </button>
            </div>
        `;

        const addBtn = document.getElementById('addNewPartyFromLookupBtn');
        if (addBtn) {
            addBtn.addEventListener('click', function () {
                openQuickPartyModal(phone);
            });
        }
    }

    async function lookupByPhone() {
        const phone = phoneSearch.value.trim();

        if (activeController) {
            activeController.abort();
        }

        if (!phone || phone.length < 6 || !lookupUrl) {
            resultBox.innerHTML = '';
            return;
        }

        activeController = new AbortController();
        const params = new URLSearchParams({ phone: phone });

        try {
            const res = await fetch(`${lookupUrl}?${params.toString()}`, {
                method: 'GET',
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
                signal: activeController.signal,
            });
            if (!res.ok) return;
            const data = await res.json();

            if (data && data.found) {
                ensurePartyOption(data.id, data.name, data.phone);
                renderFound(data);
            } else {
                renderNotFound(phone);
            }
        } catch (err) {
            if (err.name !== 'AbortError') {
                console.error('Transaction party lookup error:', err);
            }
        }
    }

    phoneSearch.addEventListener('input', function () {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(lookupByPhone, 300);
    });

    // Dropdown থেকে পার্টি বদলালে ফোন বক্সেও ওই ফোন দেখাবে
    partySelect.addEventListener('change', function () {
        const selected = partySelect.options[partySelect.selectedIndex];
        if (selected && selected.dataset && selected.dataset.phone) {
            phoneSearch.value = selected.dataset.phone;
        }
    });

    if (quickPartyModalEl) {
        quickPartyModalEl.addEventListener('shown.bs.modal', function () {
            if (quickPartyPhone && quickPartyPhone.value.trim() && quickPartyName) {
                quickPartyName.focus();
            } else if (quickPartyPhone) {
                quickPartyPhone.focus();
            }
        });
    }

    // Quick party create AJAX
    if (quickPartyForm) {
        quickPartyForm.addEventListener('submit', async function (e) {
            e.preventDefault();
            const url = quickPartyForm.dataset.quickPartyUrl;
            if (!url) return;

            const formData = new FormData(quickPartyForm);
            const submitBtn = document.getElementById('saveQuickPartyBtn');
            if (submitBtn) submitBtn.disabled = true;

            try {
                const res = await fetch(url, {
                    method: 'POST',
                    headers: { 'X-Requested-With': 'XMLHttpRequest' },
                    body: formData,
                });
                const data = await res.json();

                if (!res.ok || !data.ok) {
                    if (quickPartyError) {
                        quickPartyError.textContent = data.error || 'Could not create party.';
                        quickPartyError.classList.remove('d-none');
                    }
                    return;
                }

                const createdPhone = (formData.get('phone') || '').trim();
                ensurePartyOption(data.id, data.name, createdPhone);
                phoneSearch.value = createdPhone;
                quickPartyForm.reset();

                if (window.bootstrap && quickPartyModalEl) {
                    const modalInstance = window.bootstrap.Modal.getInstance(quickPartyModalEl);
                    if (modalInstance) modalInstance.hide();
                }

                lookupByPhone();
            } catch (err) {
                console.error('Quick party create failed:', err);
            } finally {
                if (submitBtn) submitBtn.disabled = false;
            }
        });
    }
});