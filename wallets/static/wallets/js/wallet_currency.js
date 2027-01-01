(function () {
    const dualToggle = document.getElementById('enableDualCurrency');
    const secondaryPanel = document.getElementById('secondaryCurrencyFields');
    const primarySelect = document.getElementById('id_primary_currency');
    const secondarySelect = document.getElementById('id_secondary_currency');
    const primaryAddon = document.getElementById('primarySymbolAddon');
    const secondaryAddon = document.getElementById('secondarySymbolAddon');

    const customBox = document.getElementById('customCurrencyFields');
    const customCodeInput = document.getElementById('id_custom_currency_code');
    const customSymbolInput = document.getElementById('id_custom_currency_symbol');

    if (!primarySelect) return;

    function initSearchableSelect(selectEl) {
        if (!selectEl || typeof window.TomSelect === 'undefined') return null;
        if (selectEl.tomselect) return selectEl.tomselect;

        return new window.TomSelect(selectEl, {
            create: false,
            allowEmptyOption: false,
            maxOptions: 300,
            searchField: ['text', 'value'],
            placeholder: 'Type code, name, or symbol (e.g. USD, Riyal)...',
            render: {
                option: function (data, escape) {
                    return '<div class="py-1">' + escape(data.text) + '</div>';
                },
                item: function (data, escape) {
                    return '<div>' + escape(data.text) + '</div>';
                },
            },
        });
    }

    const primaryTS = initSearchableSelect(primarySelect);
    const secondaryTS = initSearchableSelect(secondarySelect);

    function getOptionSymbol(selectEl) {
        if (!selectEl || selectEl.selectedIndex < 0) return '';
        const opt = selectEl.options[selectEl.selectedIndex];
        return (opt && opt.dataset && opt.dataset.symbol) || selectEl.value || '';
    }

    function syncCustomCurrency() {
        const currentPrimary = primaryTS ? primaryTS.getValue() : primarySelect.value;
        const isCustom = currentPrimary === 'CUSTOM';

        if (customBox) {
            customBox.classList.toggle('d-none', !isCustom);
        }
        if (customCodeInput) {
            customCodeInput.required = isCustom;
        }

        if (!primaryAddon) return;
        if (isCustom) {
            const code = ((customCodeInput && customCodeInput.value) || 'CUR').trim().toUpperCase();
            const sym = ((customSymbolInput && customSymbolInput.value) || '').trim();
            primaryAddon.textContent = sym || code;
        } else {
            primaryAddon.textContent = getOptionSymbol(primarySelect);
        }
    }

    function syncDualCurrency() {
        const isDual = Boolean(dualToggle && dualToggle.checked);

        if (secondaryPanel) {
            secondaryPanel.classList.toggle('d-none', !isDual);
        }

        if (secondarySelect) {
            secondarySelect.required = isDual;
            secondarySelect.disabled = !isDual;
        }

        if (secondaryTS) {
            if (isDual) {
                secondaryTS.enable();
            } else {
                secondaryTS.disable();
            }
        }

        const currentPrimary = primaryTS ? primaryTS.getValue() : primarySelect.value;
        const currentSecondary = secondaryTS ? secondaryTS.getValue() : (secondarySelect && secondarySelect.value);

        if (isDual && secondarySelect && currentPrimary !== 'CUSTOM' && currentPrimary === currentSecondary) {
            const fallbackOpt = Array.from(secondarySelect.options).find(
                (opt) => opt.value !== currentPrimary && opt.value !== 'CUSTOM'
            );
            if (fallbackOpt) {
                if (secondaryTS) {
                    secondaryTS.setValue(fallbackOpt.value, true);
                } else {
                    secondarySelect.value = fallbackOpt.value;
                }
            }
        }

        if (secondaryAddon) {
            secondaryAddon.textContent = getOptionSymbol(secondarySelect);
        }
    }

    function syncAll() {
        syncCustomCurrency();
        syncDualCurrency();
    }

    if (dualToggle) {
        dualToggle.addEventListener('change', syncAll);
    }

    if (primaryTS) {
        primaryTS.on('change', syncAll);
    } else {
        primarySelect.addEventListener('change', syncAll);
    }

    if (secondaryTS) {
        secondaryTS.on('change', syncDualCurrency);
    } else if (secondarySelect) {
        secondarySelect.addEventListener('change', syncDualCurrency);
    }

    if (customCodeInput) {
        customCodeInput.addEventListener('input', syncCustomCurrency);
    }
    if (customSymbolInput) {
        customSymbolInput.addEventListener('input', syncCustomCurrency);
    }

    syncAll();
})();