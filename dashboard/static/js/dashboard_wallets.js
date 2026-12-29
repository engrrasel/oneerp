(function () {
    "use strict";

    try {
        const items = Array.from(document.querySelectorAll(".yc-wallet-item"));
        const totalEl = document.getElementById("walletCardsTotalBalance");
        const countEl = document.getElementById("walletCardsCount");

        const stageCard = document.getElementById("ycActiveCard");
        const balanceEl = document.getElementById("ycBalance");
        const holderEl = document.getElementById("ycHolder");
        const typeEl = document.getElementById("ycType");
        const numberEl = document.getElementById("ycNumber");
        const bankEl = document.getElementById("ycBank");
        const metaEl = document.getElementById("ycMeta");

        const prevBtn = document.getElementById("ycPrevBtn");
        const nextBtn = document.getElementById("ycNextBtn");
        const dotsWrap = document.getElementById("ycDots");
        const eyeBtn = document.getElementById("ycToggleMask");

        if (!items.length) {
            if (countEl) countEl.textContent = "0";
            return;
        }

        let activeIndex = 0;
        let masked = true;
        let touchStartX = 0;
        let touchStartY = 0;
        let didSwipe = false;

        function getWalletHistoryUrl(dataset) {
            if (!dataset) return "";
            if (dataset.historyUrl) return dataset.historyUrl;
            if (dataset.id) {
                const template = stageCard?.dataset.historyUrlTemplate || "/wallets/{id}/";
                return template.replace("{id}", encodeURIComponent(dataset.id));
            }
            return "";
        }

        function formatBDT(value) {
            const num = Number(value);
            if (Number.isNaN(num)) return "৳ 0.00";
            return "৳ " + num.toLocaleString("en-US", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
            });
        }

        function maskNumber(raw) {
            const cleaned = String(raw || "").trim();
            if (!cleaned) return "•••• •••• ••••";
            if (!masked) {
                return cleaned.replace(/(.{4})/g, "$1 ").trim();
            }
            const last4 = cleaned.slice(-4);
            return `**** **** **** ${last4}`;
        }

        function renderDots() {
            if (!dotsWrap) return;
            dotsWrap.innerHTML = "";
            items.forEach((_, idx) => {
                const btn = document.createElement("button");
                btn.type = "button";
                btn.className = "yc-dot" + (idx === activeIndex ? " is-active" : "");
                btn.setAttribute("aria-label", `Wallet ${idx + 1}`);
                btn.addEventListener("click", () => {
                    activeIndex = idx;
                    render();
                });
                dotsWrap.appendChild(btn);
            });
        }

        function render() {
            const d = items[activeIndex].dataset;

            if (balanceEl) balanceEl.textContent = formatBDT(d.balance || "0");
            if (holderEl) holderEl.textContent = d.accountName || d.name || "Wallet";
            if (typeEl) typeEl.textContent = d.type || "Wallet";
            if (numberEl) numberEl.textContent = maskNumber(d.number || "");
            if (bankEl) bankEl.textContent = d.bank || d.name || "Ledger Wallet";

            if (metaEl) {
                const parts = [];
                if (d.branch) parts.push(d.branch);
                if (d.district) parts.push(d.district);
                if (d.routing) parts.push(`R: ${d.routing}`);
                metaEl.textContent = parts.join(" · ");
            }

            if (stageCard) {
                const palettes = [
                    "linear-gradient(125deg, #1e3a8a 0%, #2563eb 52%, #0ea5e9 100%)",
                    "linear-gradient(125deg, #5b21b6 0%, #7c3aed 55%, #6366f1 100%)",
                    "linear-gradient(125deg, #065f46 0%, #059669 55%, #14b8a6 100%)",
                ];
                stageCard.style.background = palettes[activeIndex % palettes.length];

                const historyUrl = getWalletHistoryUrl(d);
                stageCard.dataset.activeHistoryUrl = historyUrl;
                stageCard.setAttribute("role", "link");
                stageCard.setAttribute("tabindex", "0");
                stageCard.setAttribute(
                    "aria-label",
                    `${d.name || "Wallet"} card — click to view transaction history`
                );
            }

            renderDots();
        }

        function openActiveWalletHistory() {
            const d = items[activeIndex]?.dataset;
            const historyUrl = getWalletHistoryUrl(d);
            if (!historyUrl) return;
            window.location.assign(historyUrl);
        }

        if (stageCard) {
            stageCard.addEventListener("touchstart", (event) => {
                const touch = event.touches && event.touches[0];
                if (!touch) return;
                touchStartX = touch.clientX;
                touchStartY = touch.clientY;
                didSwipe = false;
            }, { passive: true });

            stageCard.addEventListener("touchmove", (event) => {
                const touch = event.touches && event.touches[0];
                if (!touch) return;
                const dx = touch.clientX - touchStartX;
                const dy = touch.clientY - touchStartY;
                if (Math.abs(dx) > 12 && Math.abs(dx) > Math.abs(dy)) {
                    didSwipe = true;
                }
            }, { passive: true });

            stageCard.addEventListener("touchend", (event) => {
                const touch = event.changedTouches && event.changedTouches[0];
                if (!touch) return;
                const dx = touch.clientX - touchStartX;
                const dy = touch.clientY - touchStartY;
                if (Math.abs(dx) >= 40 && Math.abs(dx) > Math.abs(dy)) {
                    if (dx < 0) {
                        activeIndex = (activeIndex + 1) % items.length;
                    } else {
                        activeIndex = (activeIndex - 1 + items.length) % items.length;
                    }
                    render();
                }
            }, { passive: true });

            stageCard.addEventListener("click", (event) => {
                if (didSwipe) {
                    didSwipe = false;
                    return;
                }
                if (event.target.closest("#ycToggleMask")) return;
                openActiveWalletHistory();
            });

            stageCard.addEventListener("keydown", (event) => {
                if (event.key === "Enter" || event.key === " ") {
                    if (event.target.closest("#ycToggleMask")) return;
                    event.preventDefault();
                    openActiveWalletHistory();
                }
            });
        }

        if (prevBtn) {
            prevBtn.addEventListener("click", () => {
                activeIndex = (activeIndex - 1 + items.length) % items.length;
                render();
            });
        }

        if (nextBtn) {
            nextBtn.addEventListener("click", () => {
                activeIndex = (activeIndex + 1) % items.length;
                render();
            });
        }

        // Touch swipe support for mobile card switching
        const stageWrap = stageCard?.closest(".yc-stage-wrap");
        if (stageWrap && items.length > 1) {
            let touchStartX = 0;
            let touchStartY = 0;
            let swipeHandled = false;

            stageWrap.addEventListener(
                "touchstart",
                (event) => {
                    const touch = event.changedTouches?.[0];
                    if (!touch) return;
                    touchStartX = touch.clientX;
                    touchStartY = touch.clientY;
                    swipeHandled = false;
                },
                { passive: true }
            );

            stageWrap.addEventListener(
                "touchend",
                (event) => {
                    const touch = event.changedTouches?.[0];
                    if (!touch) return;
                    const dx = touch.clientX - touchStartX;
                    const dy = touch.clientY - touchStartY;

                    if (Math.abs(dx) > 42 && Math.abs(dx) > Math.abs(dy) * 1.25) {
                        swipeHandled = true;
                        if (dx < 0) {
                            activeIndex = (activeIndex + 1) % items.length;
                        } else {
                            activeIndex = (activeIndex - 1 + items.length) % items.length;
                        }
                        render();
                    }
                },
                { passive: true }
            );

            if (stageCard) {
                stageCard.addEventListener("click", (event) => {
                    if (swipeHandled) {
                        swipeHandled = false;
                        event.preventDefault();
                        event.stopImmediatePropagation();
                    }
                }, true);
            }
        }

        if (eyeBtn) {
            eyeBtn.addEventListener("click", () => {
                masked = !masked;
                const icon = eyeBtn.querySelector("i");
                if (icon) {
                    icon.className = masked ? "fa-regular fa-eye-slash" : "fa-regular fa-eye";
                }
                render();
            });
        }

        if (countEl) {
            countEl.textContent = String(items.length);
        }

        if (totalEl && totalEl.dataset.serverRendered !== "true") {
            const sum = items.reduce((acc, el) => {
                const num = Number(el.dataset.balance);
                return acc + (Number.isNaN(num) ? 0 : num);
            }, 0);
            totalEl.textContent = formatBDT(sum);
        }

        render();
    } catch (err) {
        if (window.console && typeof window.console.error === "function") {
            window.console.error("Dashboard wallet carousel error:", err);
        }
    }
})();