from django import forms
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError


class EmailSignupForm(forms.Form):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'placeholder': 'name@hishaberp.com',
            'autocomplete': 'email',
        }),
    )
    password = forms.CharField(
        required=True,
        min_length=8,
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Create a strong password (min 8 chars)',
            'autocomplete': 'new-password',
        }),
    )
    confirm_password = forms.CharField(
        required=True,
        min_length=8,
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Repeat your password',
            'autocomplete': 'new-password',
        }),
    )
    website = forms.CharField(required=False, widget=forms.HiddenInput)

    def clean_email(self):
        return (self.cleaned_data.get('email') or '').strip().lower()

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('website'):
            raise ValidationError('Invalid submission.')

        email = cleaned.get('email') or ''
        password = cleaned.get('password') or ''
        confirm = cleaned.get('confirm_password') or ''

        if password and confirm and password != confirm:
            self.add_error('confirm_password', 'Passwords do not match.')

        if password:
            local_part = email.split('@')[0] if '@' in email else email
            stub = User(username=local_part, email=email)
            try:
                validate_password(password, user=stub)
            except ValidationError as exc:
                self.add_error('password', exc.messages)

        return cleaned


class EmailLoginForm(forms.Form):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'placeholder': 'name@hishaberp.com',
            'autocomplete': 'email',
        }),
    )
    password = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Your password',
            'autocomplete': 'current-password',
        }),
    )

    def clean_email(self):
        return (self.cleaned_data.get('email') or '').strip().lower()


class HisabPasswordResetForm(PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].widget.attrs.update({
            'placeholder': 'name@hishaberp.com',
            'autocomplete': 'email',
        })

    def clean_email(self):
        return (self.cleaned_data.get('email') or '').strip().lower()


class HisabSetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['new_password1'].widget.attrs.update({
            'placeholder': 'New password (min 8 chars)',
            'autocomplete': 'new-password',
        })
        self.fields['new_password2'].widget.attrs.update({
            'placeholder': 'Repeat new password',
            'autocomplete': 'new-password',
        })