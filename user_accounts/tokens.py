from django.conf import settings
from django.core import signing

SALT = 'user_accounts.email_verification'
MAX_AGE_SECONDS = getattr(settings, 'EMAIL_VERIFICATION_TIMEOUT', 120)


def make_email_verification_token(user) -> str:
    payload = {'uid': user.pk, 'email': (user.email or '').lower()}
    return signing.dumps(payload, salt=SALT)


def verify_email_token(token: str, max_age: int = MAX_AGE_SECONDS) -> dict | None:
    try:
        return signing.loads(token, salt=SALT, max_age=max_age)
    except (signing.BadSignature, signing.SignatureExpired):
        return None