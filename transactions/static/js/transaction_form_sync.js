(function () {
    document.addEventListener("DOMContentLoaded", function () {
        const form =
            document.getElementById("transactionForm") ||
            document.getElementById("transactionEditForm");
        const walletSelect = document.getElementById("id_wallet");
        const currencySelect = document.getElementById("id_currency");
        const symbolEl = document.getElementById("amountCurrencySymbol");
        const hintEl = document.getElementById("currencyHint");
        const fxWrap = document.getElementById("fxRateWrap");
        const rateInput = document.getElementById("id_exchange_rate");
        const balanceBox = document.getElementById("walletBalanceBox");
        const primaryBalanceEl = document.getElementById("selectedWalletBalance");
        const secondaryBalanceEl = document.getElementById("selectedWalletSecondaryBalance");
        const dateInput = document.getElementById("id_transaction_date");

        if (dateInput && !dateInput.value) {
            const now = new Date();
            const localDate = new Date(now.getTime() - now.getTimezoneOffset() * 60000)
                .toISOString()
                .split("T")[0];
            dateInput.value = localDate;
        }

        let initialCurrency = (form?.dataset.initialCurrency || "").trim().toUpperCase();

        function syncWalletCurrency(useInitialOnce = false) {
            if (!walletSelect || !currencySelect) return;

            const opt = walletSelect.options[walletSelect.selectedIndex];
            if (!opt || !opt.value) {
                currencySelect.innerHTML = '<option value="BDT" data-symbol="৳">৳ (BDT)</option>';
                currencySelect.disabled = true;
                if (symbolEl) symbolEl.textContent = "৳";
                if (hintEl) hintEl.textContent = "Select a wallet to load its currency.";
                if (fxWrap) fxWrap.classList.add("d-none");
                return;
            }

            const isDual = opt.dataset.isDual === "1";
            const pCode = (opt.dataset.primaryCode || "BDT").trim().toUpperCase();
            const pSym = (opt.dataset.primarySymbol || pCode || "৳").trim();
            const sCode = (opt.dataset.secondaryCode || "").trim().toUpperCase();
            const sSym = (opt.dataset.secondarySymbol || sCode).trim();
            const rate = opt.dataset.rate || "";

            const pBal = Number(opt.dataset.balance || 0).toLocaleString(undefined, {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
            });
            const sBal = Number(opt.dataset.secondaryBalance || 0).toLocaleString(undefined, {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
            });

            const options = [{ code: pCode, symbol: pSym, label: `${pSym} (${pCode})` }];
            if (isDual && sCode) {
                options.push({ code: sCode, symbol: sSym, label: `${sSym} (${sCode})` });
            }

            const preferred =
                useInitialOnce && initialCurrency
                    ? initialCurrency
                    : (currencySelect.value || "").trim().toUpperCase();
            if (useInitialOnce) initialCurrency = "";

            currencySelect.innerHTML = "";
            options.forEach((item) => {
                const optionEl = new Option(item.label, item.code);
                optionEl.dataset.symbol = item.symbol;
                currencySelect.add(optionEl);
            });

            const selectedCode = options.some((o) => o.code === preferred) ? preferred : pCode;
            currencySelect.value = selectedCode;
            currencySelect.disabled = options.length === 1;

            if (hintEl) {
                hintEl.textContent = isDual
                    ? "Dual-currency wallet: choose Primary or Secondary currency."
                    : `Single-currency wallet (${pCode}).`;
            }

            if (balanceBox) {
                balanceBox.classList.remove("d-none");
                if (primaryBalanceEl) primaryBalanceEl.textContent = `${pSym} ${pBal}`;
                if (secondaryBalanceEl) {
                    if (isDual && sCode) {
                        secondaryBalanceEl.textContent = `${sSym} ${sBal}`;
                        secondaryBalanceEl.classList.remove("d-none");
                    } else {
                        secondaryBalanceEl.classList.add("d-none");
                    }
                }
            }

            syncCurrencySymbol(isDual, sCode, pSym, rate);
        }

        function syncCurrencySymbol(
            forceDual = null,
            forceSecondary = null,
            fallbackSym = null,
            defaultRate = ""
        ) {
            if (!walletSelect || !currencySelect) return;

            const walletOpt = walletSelect.options[walletSelect.selectedIndex];
            const isDual = forceDual !== null ? forceDual : walletOpt?.dataset.isDual === "1";
            const sCode =
                forceSecondary !== null
                    ? forceSecondary
                    : (walletOpt?.dataset.secondaryCode || "").trim().toUpperCase();
            const pSym = fallbackSym || walletOpt?.dataset.primarySymbol || "৳";
            const rate = defaultRate || walletOpt?.dataset.rate || "";

            const currOpt = currencySelect.options[currencySelect.selectedIndex];
            if (symbolEl) symbolEl.textContent = currOpt?.dataset.symbol || pSym;

            const isSecondarySelected = isDual && sCode && currencySelect.value === sCode;
            if (fxWrap) fxWrap.classList.toggle("d-none", !isSecondarySelected);
            if (isSecondarySelected && rateInput && !rateInput.value && rate) {
                rateInput.value = rate;
            }
        }

        form?.addEventListener("submit", function () {
            if (currencySelect) currencySelect.disabled = false;
        });

        document.addEventListener("wallet:synced", () => syncWalletCurrency(false));
        walletSelect?.addEventListener("change", () => syncWalletCurrency(false));
        currencySelect?.addEventListener("change", () => syncCurrencySymbol());
        syncWalletCurrency(true);

        // Quick Add Customer / Party Modal + AJAX
        const modalEl = document.getElementById("quickPartyModal");
        const quickPartyBtn = document.querySelector('[data-bs-target="#quickPartyModal"]');
        const quickForm = document.getElementById("quickPartyForm");

        function removeFallbackBackdrop() {
            document.querySelectorAll(".modal-backdrop.tx-fallback-backdrop").forEach((el) => el.remove());
        }

        function openQuickPartyModal() {
            if (!modalEl) return;

            if (window.bootstrap?.Modal) {
                const instance = window.bootstrap.Modal.getOrCreateInstance(modalEl);
                instance.show();
                return;
            }

            removeFallbackBackdrop();
            const backdrop = document.createElement("div");
            backdrop.className = "modal-backdrop fade show tx-fallback-backdrop";
            document.body.appendChild(backdrop);

            modalEl.classList.add("show");
            modalEl.style.display = "block";
            modalEl.style.zIndex = "1055";
            backdrop.style.zIndex = "1050";
            modalEl.removeAttribute("aria-hidden");
            document.body.classList.add("modal-open");
        }

        function closeQuickPartyModal() {
            if (!modalEl) return;

            if (window.bootstrap?.Modal) {
                const instance = window.bootstrap.Modal.getInstance(modalEl);
                if (instance) {
                    instance.hide();
                    return;
                }
            }

            modalEl.classList.remove("show");
            modalEl.style.display = "none";
            modalEl.style.zIndex = "";
            modalEl.setAttribute("aria-hidden", "true");
            document.body.classList.remove("modal-open");
            removeFallbackBackdrop();
        }

        quickPartyBtn?.addEventListener("click", function (e) {
            if (!window.bootstrap?.Modal) {
                e.preventDefault();
                openQuickPartyModal();
            }
        });

        modalEl?.querySelectorAll('[data-bs-dismiss="modal"]').forEach((btn) => {
            btn.addEventListener("click", function () {
                if (!window.bootstrap?.Modal) {
                    closeQuickPartyModal();
                }
            });
        });

        modalEl?.addEventListener("click", function (e) {
            if (e.target === modalEl && !window.bootstrap?.Modal) {
                closeQuickPartyModal();
            }
        });

        quickForm?.addEventListener("submit", async function (e) {
            e.preventDefault();
            const quickUrl = quickForm.dataset.quickPartyUrl;
            const errorEl = document.getElementById("quickPartyError");
            const saveBtn = document.getElementById("saveQuickPartyBtn");
            const partySelect = document.getElementById("id_party");

            if (!quickUrl) return;

            errorEl?.classList.add("d-none");
            if (saveBtn) saveBtn.disabled = true;

            try {
                const response = await fetch(quickUrl, {
                    method: "POST",
                    headers: { "X-Requested-With": "XMLHttpRequest" },
                    body: new FormData(quickForm),
                });
                const data = await response.json();

                if (!response.ok || !data.ok) {
                    if (errorEl) {
                        errorEl.textContent = data.error || "Could not save customer.";
                        errorEl.classList.remove("d-none");
                    }
                    return;
                }

                if (partySelect) {
                    const newOpt = new Option(data.name, data.id, true, true);
                    partySelect.add(newOpt);
                    partySelect.value = String(data.id);
                    partySelect.dispatchEvent(new Event("change", { bubbles: true }));
                }

                quickForm.reset();
                closeQuickPartyModal();
            } catch (err) {
                if (errorEl) {
                    errorEl.textContent = "Network error. Please try again.";
                    errorEl.classList.remove("d-none");
                }
            } finally {
                if (saveBtn) saveBtn.disabled = false;
            }
        });
    });
})();