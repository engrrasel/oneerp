function showAccountInfo() {
    const modal = document.getElementById('accountModal');
    if (modal) {
        modal.classList.add('show');
    }
}

function hideAccountInfo() {
    const modal = document.getElementById('accountModal');
    if (modal) {
        modal.classList.remove('show');
    }
}

function copyAccountInfo() {
    const text = [
        `Account Name: ${window.walletAccountName || '-'}`,
        `Account Number: ${window.walletAccountNumber || '-'}`,
        `Bank: ${window.walletBankName || '-'}`,
        `Branch: ${window.walletBranchName || '-'}`,
    ].join('\n');

    if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard
            .writeText(text)
            .then(() => {
                showToast('Account information copied successfully.');
            })
            .catch(() => {
                fallbackCopy(text);
            });
    } else {
        fallbackCopy(text);
    }
}

function fallbackCopy(text) {
    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.setAttribute('readonly', '');
    textarea.style.position = 'fixed';
    textarea.style.left = '-9999px';

    document.body.appendChild(textarea);
    textarea.focus();
    textarea.select();

    try {
        const ok = document.execCommand('copy');
        showToast(
            ok
                ? 'Account information copied successfully.'
                : 'Copy failed. Please copy manually.'
        );
    } catch (err) {
        showToast('Copy failed. Please copy manually.');
    } finally {
        document.body.removeChild(textarea);
    }
}

function showToast(message) {
    const toast = document.getElementById('toast');
    if (!toast) return;

    const label = toast.querySelector('span');
    if (label) {
        label.textContent = message;
    }

    toast.classList.add('show');

    clearTimeout(toast.hideTimer);
    toast.hideTimer = setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

document.addEventListener('click', function (event) {
    const modal = document.getElementById('accountModal');
    if (modal && event.target === modal) {
        hideAccountInfo();
    }
});

document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') {
        hideAccountInfo();
    }
});