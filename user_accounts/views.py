import time

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.crypto import get_random_string
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import EmailLoginForm, EmailSignupForm
from .tokens import MAX_AGE_SECONDS, make_email_verification_token, verify_email_token

RESEND_COOLDOWN_SECONDS = MAX_AGE_SECONDS  # 120 seconds (2 minutes)


def _cooldown_key(email: str) -> str:
    return f'verify_resend_until:{email.strip().lower()}'


def _set_resend_cooldown(email: str) -> float:
    until = time.time() + RESEND_COOLDOWN_SECONDS
    cache.set(_cooldown_key(email), until, timeout=RESEND_COOLDOWN_SECONDS + 5)
    return until


def _get_resend_remaining(email: str) -> int:
    if not email:
        return 0
    until = cache.get(_cooldown_key(email))
    if not until:
        return 0
    return max(0, int(until - time.time()))


def _unique_username(email: str) -> str:
    base = (email.split('@')[0] or 'user')[:20]
    candidate = base
    while User.objects.filter(username__iexact=candidate).exists():
        candidate = f"{base}_{get_random_string(4).lower()}"
    return candidate


def _send_verification_email(request, user: User) -> None:
    token = make_email_verification_token(user)
    verify_url = request.build_absolute_uri(
        reverse('verify_email', kwargs={'token': token})
    )
    send_mail(
        subject='Verify your email (expires in 2 minutes)',
        message=(
            f"Hi,\n\n"
            f"Verify your email to activate your account:\n"
            f"{verify_url}\n\n"
            f"This link expires in 2 minutes."
        ),
        from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@oneerp.local'),
        recipient_list=[user.email],
        fail_silently=False,
    )


def _get_safe_next(request, fallback='dashboard'):
    nxt = request.POST.get('next') or request.GET.get('next')
    if nxt and url_has_allowed_host_and_scheme(
        url=nxt,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return nxt
    return fallback


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = EmailSignupForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']

            existing = User.objects.filter(email__iexact=email).first()
            if existing:
                request.session['pending_verification_email'] = email
                if not existing.is_active:
                    remaining = _get_resend_remaining(email)
                    if remaining > 0:
                        messages.warning(
                            request,
                            f'A verification link was already sent. Please wait {remaining}s before resending.',
                        )
                    else:
                        _send_verification_email(request, existing)
                        _set_resend_cooldown(email)
                        messages.info(
                            request,
                            'A new verification link has been sent. It expires in 2 minutes.',
                        )
                else:
                    messages.info(
                        request,
                        'If this email can be registered, a verification link has been sent.',
                    )
                return redirect('verification_pending')

            with transaction.atomic():
                user = User.objects.create_user(
                    username=_unique_username(email),
                    email=email,
                    password=password,
                    is_active=False,
                )
                _send_verification_email(request, user)

            _set_resend_cooldown(email)
            request.session['pending_verification_email'] = email
            messages.info(
                request,
                'Verification link sent! Verify within 2 minutes to log in.',
            )
            return redirect('verification_pending')
    else:
        form = EmailSignupForm()

    return render(request, 'user_accounts/register.html', {'form': form})


def verification_pending_view(request):
    email = request.session.get('pending_verification_email', '')
    remaining = _get_resend_remaining(email)
    return render(request, 'user_accounts/verify_pending.html', {
        'email': email,
        'expires_seconds': MAX_AGE_SECONDS,
        'resend_remaining': remaining,
    })


def resend_verification_view(request):
    if request.method != 'POST':
        return redirect('verification_pending')

    email = (
        request.POST.get('email')
        or request.session.get('pending_verification_email')
        or ''
    ).strip().lower()

    if not email:
        messages.error(request, 'Please enter a valid email address.')
        return redirect('verification_pending')

    request.session['pending_verification_email'] = email
    remaining = _get_resend_remaining(email)

    if remaining > 0:
        messages.warning(
            request,
            f'Please wait {remaining} seconds before requesting another verification link.',
        )
        return redirect('verification_pending')

    user = User.objects.filter(email__iexact=email, is_active=False).first()
    if user:
        _send_verification_email(request, user)
        _set_resend_cooldown(email)

    messages.info(request, 'If an unverified account exists, a new 2-minute link was sent.')
    return redirect('verification_pending')


def verify_email_view(request, token: str):
    data = verify_email_token(token)
    if not data:
        messages.error(request, 'Verification link is invalid or expired (2-minute limit).')
        return redirect('verification_pending')

    try:
        user = User.objects.get(pk=data['uid'], email__iexact=data['email'])
    except User.DoesNotExist:
        messages.error(request, 'Account not found.')
        return redirect('register')

    if not user.is_active:
        user.is_active = True
        user.save(update_fields=['is_active'])
        messages.success(request, 'Email verified! You can log in now.')
    else:
        messages.info(request, 'Email is already verified. Please log in.')

    cache.delete(_cooldown_key(user.email))
    request.session.pop('pending_verification_email', None)
    return redirect('login')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = EmailLoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']

            user = authenticate(request, email=email, password=password)
            if user is not None:
                login(request, user)
                return redirect(_get_safe_next(request, fallback='dashboard'))

            unverified = User.objects.filter(email__iexact=email, is_active=False).first()
            if unverified and unverified.check_password(password):
                request.session['pending_verification_email'] = email
                messages.warning(
                    request,
                    'Your email is not verified yet. Verify using the link sent to your email.',
                )
                return redirect('verification_pending')

            messages.error(request, 'Invalid email or password.')
    else:
        form = EmailLoginForm()

    return render(request, 'user_accounts/login.html', {'form': form})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')