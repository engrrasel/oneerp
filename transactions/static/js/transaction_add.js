(function () {
    const typeButtons = document.querySelectorAll(".type-btn");
    const typeSelect = document.getElementById("id_transaction_type");

    function setTransactionType(type) {
        if (typeSelect) {
            typeSelect.value = type;
        }
        typeButtons.forEach((btn) => {
            const btnType = btn.dataset.type;
            btn.classList.remove("active-income", "active-expense");
            if (btnType === type) {
                btn.classList.add(type === "income" ? "active-income" : "active-expense");
            }
        });
    }

    typeButtons.forEach((btn) => {
        btn.addEventListener("click", () => {
            setTransactionType(btn.dataset.type);
        });
    });

    if (typeSelect && typeSelect.value) {
        setTransactionType(typeSelect.value);
    }

    const walletSelect = document.getElementById("id_wallet");
    const balanceBox = document.getElementById("walletBalanceBox");
    const metaEl = document.getElementById("selectedWalletMeta");
    const subMetaEl = document.getElementById("selectedWalletSubMeta");
    const balanceEl = document.getElementById("selectedWalletBalance");
    const secondaryBalanceEl = document.getElementById("selectedWalletSecondaryBalance");

    if (!walletSelect || !balanceBox || !metaEl || !balanceEl) {
        return;
    }

    function formatMoney(value, symbol = "৳") {
        const num = Number(value);
        const safeNum = Number.isNaN(num) ? 0 : num;
        const formatted = safeNum.toLocaleString("en-US", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
        });
        return `${symbol} ${formatted}`;
    }

    function syncWalletPreview() {
        const opt = walletSelect.options[walletSelect.selectedIndex];
        if (!opt || !opt.value) {
            balanceBox.classList.add("d-none");
            metaEl.textContent = "—";
            if (subMetaEl) subMetaEl.textContent = "";
            balanceEl.textContent = "৳ 0.00";
            if (secondaryBalanceEl) {
                secondaryBalanceEl.textContent = "";
                secondaryBalanceEl.classList.add("d-none");
            }
            return;
        }

        const label = opt.textContent.trim();
        const bankName = (opt.dataset.bankName || "").trim();
        const branchName = (opt.dataset.branchName || "").trim();
        const district = (opt.dataset.district || "").trim();
        const routingNo = (opt.dataset.routingNumber || "").trim();

        const isDual = opt.dataset.isDual === "1";
        const pCode = (opt.dataset.primaryCode || "BDT").trim();
        const pSym = (opt.dataset.primarySymbol || pCode || "৳").trim();
        const sCode = (opt.dataset.secondaryCode || "").trim();
        const sSym = (opt.dataset.secondarySymbol || sCode).trim();

        const primaryBalance = opt.dataset.balance || "0.00";
        const secondaryBalance = opt.dataset.secondaryBalance || "0.00";

        metaEl.textContent = label;

        const details = [];
        if (bankName) details.push(bankName);
        if (branchName) details.push(`${branchName} Branch`);
        if (district) details.push(district);
        if (routingNo) details.push(`Routing: ${routingNo}`);

        if (subMetaEl) {
            subMetaEl.textContent = details.join(" • ");
        }

        balanceEl.textContent = formatMoney(primaryBalance, pSym);

        if (secondaryBalanceEl) {
            if (isDual && sCode) {
                secondaryBalanceEl.textContent = formatMoney(secondaryBalance, sSym);
                secondaryBalanceEl.classList.remove("d-none");
            } else {
                secondaryBalanceEl.textContent = "";
                secondaryBalanceEl.classList.add("d-none");
            }
        }

        balanceBox.classList.remove("d-none");
        document.dispatchEvent(new CustomEvent("wallet:synced", { detail: { option: opt } }));
    }

    walletSelect.addEventListener("change", syncWalletPreview);
    syncWalletPreview();
})();