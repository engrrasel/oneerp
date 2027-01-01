document.addEventListener("DOMContentLoaded", function () {
    const personalEl = document.getElementById("personal-wallets-data");
    const businessEl = document.getElementById("business-wallets-data");
    const draftEl = document.getElementById("transfer-draft-data");

    window.personalWallets = personalEl ? JSON.parse(personalEl.textContent) : [];
    window.businessWallets = businessEl ? JSON.parse(businessEl.textContent) : [];
    window.transferDraft = draftEl ? JSON.parse(draftEl.textContent) : null;

    const form = document.getElementById("quick_transfer_form");
    const transferType = document.getElementById("transfer_type");
    const fromWallet = document.getElementById("send_from");
    const toWallet = document.getElementById("send_to");
    const currencySelect = document.getElementById("transfer_currency");
    const rateGroup = document.getElementById("exchange_rate_group");
    const rateInput = document.getElementById("exchange_rate");
    const amountInput = document.getElementById("transfer_amount");
    const noteInput = document.getElementById("transfer_note");
    const balanceEl = document.getElementById("from_balance");
    const secRow = document.getElementById("from_secondary_row");
    const secBalEl = document.getElementById("from_secondary_balance");

    if (!transferType || !fromWallet || !toWallet) {
        return;
    }

    const DRAFT_KEY = "wallet_quick_transfer_draft_v1";
    const personalWallets = window.personalWallets || [];
    const businessWallets = window.businessWallets || [];
    const allWallets = [...personalWallets, ...businessWallets];
    const walletMap = Object.fromEntries(allWallets.map((w) => [String(w.id), w]));

    function getActiveDraft() {
        if (window.transferDraft) {
            return window.transferDraft;
        }
        try {
            const raw = sessionStorage.getItem(DRAFT_KEY);
            return raw ? JSON.parse(raw) : null;
        } catch (e) {
            return null;
        }
    }

    function saveDraftToSession() {
        try {
            const payload = {
                transfer_type: transferType ? transferType.value : "pp",
                send_from: fromWallet ? fromWallet.value : "",
                send_to: toWallet ? toWallet.value : "",
                transfer_currency: currencySelect ? currencySelect.value : "",
                exchange_rate: rateInput ? rateInput.value : "",
                amount: amountInput ? amountInput.value : "",
                note: noteInput ? noteInput.value : "",
            };
            sessionStorage.setItem(DRAFT_KEY, JSON.stringify(payload));
        } catch (e) {}
    }

    function fillSelect(select, wallets, selectedValue) {
        select.innerHTML = '<option value="">Select Wallet</option>';

        wallets.forEach(function (wallet) {
            const option = document.createElement("option");
            option.value = wallet.id;
            option.textContent = wallet.name;
            select.appendChild(option);
        });

        if (selectedValue && Array.from(select.options).some((o) => String(o.value) === String(selectedValue))) {
            select.value = String(selectedValue);
        }
    }

    function syncCurrencyOptions(preferredCurrency) {
        if (!currencySelect) return;

        const fromW = walletMap[fromWallet.value];
        const toW = walletMap[toWallet.value];
        const prev = preferredCurrency || currencySelect.value;

        currencySelect.innerHTML = "";
        if (!fromW) {
            currencySelect.add(new Option("BDT", "BDT"));
            if (rateGroup) rateGroup.style.display = "none";
            if (secRow) secRow.style.display = "none";
            return;
        }

        const primary = (fromW.primary_currency || "BDT").toUpperCase();
        const secondary = fromW.secondary_currency ? String(fromW.secondary_currency).toUpperCase() : "";

        currencySelect.add(new Option(`${primary} (Primary)`, primary));
        if (secondary && secondary !== primary) {
            currencySelect.add(new Option(`${secondary} (Secondary)`, secondary));
        }

        if (prev && Array.from(currencySelect.options).some((o) => o.value === prev)) {
            currencySelect.value = prev;
        }

        const selectedCurr = currencySelect.value;
        const toPrimary = toW ? (toW.primary_currency || "BDT").toUpperCase() : primary;
        if (rateGroup) {
            rateGroup.style.display = toW && selectedCurr !== toPrimary ? "" : "none";
        }

        if (secRow && secBalEl) {
            if (secondary && secondary !== primary) {
                const secSym = fromW.secondary_currency_symbol || secondary;
                secBalEl.textContent = `${secSym} ${Number(fromW.secondary_balance || 0).toFixed(2)}`;
                secRow.style.display = "";
            } else {
                secRow.style.display = "none";
            }
        }
    }

    function updateWalletInfo() {
        const card = document.getElementById("from_wallet_info");
        if (!card) return;

        const selectedId = fromWallet.value;
        const wallet = allWallets.find((w) => String(w.id) === String(selectedId));

        if (!wallet) {
            card.style.display = "none";
            syncCurrencyOptions();
            return;
        }

        const accountEl = document.getElementById("from_account_no");
        if (accountEl) {
            accountEl.textContent = wallet.account_number || "-";
        }

        if (balanceEl) {
            const sym = wallet.primary_currency_symbol || (wallet.primary_currency || "BDT").toUpperCase();
            balanceEl.textContent = `${sym} ${Number(wallet.balance || 0).toFixed(2)}`;
        }

        card.style.display = "block";
        syncCurrencyOptions();
    }

    function updateWallets(preferredFrom, preferredTo) {
        const type = transferType.value;

        if (type === "pp") {
            fillSelect(fromWallet, personalWallets, preferredFrom);
            fillSelect(toWallet, personalWallets, preferredTo);
        } else if (type === "pb") {
            fillSelect(fromWallet, personalWallets, preferredFrom);
            fillSelect(toWallet, businessWallets, preferredTo);
        } else if (type === "bb") {
            fillSelect(fromWallet, businessWallets, preferredFrom);
            fillSelect(toWallet, businessWallets, preferredTo);
        } else if (type === "bp") {
            fillSelect(fromWallet, businessWallets, preferredFrom);
            fillSelect(toWallet, personalWallets, preferredTo);
        }

        updateWalletInfo();
    }

    const initialDraft = getActiveDraft();
    if (initialDraft) {
        if (initialDraft.transfer_type) transferType.value = initialDraft.transfer_type;
        if (rateInput && initialDraft.exchange_rate) rateInput.value = initialDraft.exchange_rate;
        if (amountInput && initialDraft.amount) amountInput.value = initialDraft.amount;
        if (noteInput && initialDraft.note) noteInput.value = initialDraft.note;
    }

    if (form) {
        form.addEventListener("submit", saveDraftToSession);
        form.addEventListener("input", saveDraftToSession);
        form.addEventListener("change", saveDraftToSession);
    }

    transferType.addEventListener("change", function () {
        updateWallets();
        saveDraftToSession();
    });

    fromWallet.addEventListener("change", function () {
        updateWalletInfo();
        saveDraftToSession();
    });

    toWallet.addEventListener("change", function () {
        syncCurrencyOptions();
        saveDraftToSession();
    });

    if (currencySelect) {
        currencySelect.addEventListener("change", function () {
            syncCurrencyOptions();
            saveDraftToSession();
        });
    }

    updateWallets(
        initialDraft ? initialDraft.send_from : "",
        initialDraft ? initialDraft.send_to : ""
    );
    syncCurrencyOptions(initialDraft ? initialDraft.transfer_currency : "");

    if (!window.transferDraft) {
        try {
            sessionStorage.removeItem(DRAFT_KEY);
        } catch (e) {}
    }
});