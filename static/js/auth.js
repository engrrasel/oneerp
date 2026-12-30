document.addEventListener('DOMContentLoaded', () => {
    const buttons = document.querySelectorAll('.auth-toggle-pw');

    buttons.forEach((btn) => {
        btn.addEventListener('click', () => {
            const wrap = btn.closest('.auth-password-wrap');
            const input = wrap ? wrap.querySelector('input') : null;
            if (!input) return;

            const isPassword = input.type === 'password';
            input.type = isPassword ? 'text' : 'password';

            const icon = btn.querySelector('i');
            if (icon) {
                icon.classList.toggle('fa-eye', !isPassword);
                icon.classList.toggle('fa-eye-slash', isPassword);
            }
        });
    });
});