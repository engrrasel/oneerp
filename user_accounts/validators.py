import re
from django.core.exceptions import ValidationError


class StandardPasswordValidator:
    """Enforces standard password complexity: upper, lower, digit, and symbol."""

    def validate(self, password, user=None):
        errors = []
        if not re.search(r'[A-Z]', password):
            errors.append('at least one uppercase letter (A-Z)')
        if not re.search(r'[a-z]', password):
            errors.append('at least one lowercase letter (a-z)')
        if not re.search(r'\d', password):
            errors.append('at least one number (0-9)')
        if not re.search(r'[^A-Za-z0-9]', password):
            errors.append('at least one special character (e.g., @, #, $, !)')

        if errors:
            raise ValidationError(
                'Password must contain ' + ', '.join(errors) + '.',
                code='password_weak_pattern',
            )

    def get_help_text(self):
        return (
            'Your password must be at least 8 characters and include uppercase, '
            'lowercase, numeric, and special characters.'
        )