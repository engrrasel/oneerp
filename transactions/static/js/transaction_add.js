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

    const walletSelect = document.getElementById("id_wallet");
    const balanceBox = document.getElementById("walletBalanceBox");
    const metaEl = document.getElementById("selectedWalletMeta");
    const subMetaEl = document.getElementById("selectedWalletSubMeta");
    const balanceEl = document.getElementById("selectedWalletBalance");

    if (!walletSelect || !balanceBox || !metaEl || !balanceEl) {
        return;
    }

    function formatBDT(value) {
        const num = Number(value);
        if (Number.isNaN(num)) return "৳ 0.00";
        return "৳ " + num.toLocaleString("en-US", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
        });
    }

    function syncWalletPreview() {
        const opt = walletSelect.options[walletSelect.selectedIndex];
        if (!opt || !opt.value) {
            balanceBox.classList.add("d-none");
            metaEl.textContent = "—";
            if (subMetaEl) subMetaEl.textContent = "";
            balanceEl.textContent = "৳ 0.00";
            return;
        }

        const label = opt.textContent.trim();
        const bankName = (opt.dataset.bankName || "").trim();
        const branchName = (opt.dataset.branchName || "").trim();
        const district = (opt.dataset.district || "").trim();
        const routingNo = (opt.dataset.routingNumber || "").trim();
        const balance = opt.dataset.balance || "0.00";

        metaEl.textContent = label;

        const details = [];
        if (bankName) details.push(bankName);
        if (branchName) details.push(`${branchName} Branch`);
        if (district) details.push(district);
        if (routingNo) details.push(`Routing: ${routingNo}`);

        if (subMetaEl) {
            subMetaEl.textContent = details.join(" • ");
        }

        balanceEl.textContent = formatBDT(balance);
        balanceBox.classList.remove("d-none");
    }

    walletSelect.addEventListener("change", syncWalletPreview);
    syncWalletPreview();
})();