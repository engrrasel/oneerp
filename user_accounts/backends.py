from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User


class EmailBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, email=None, **kwargs):
        login_email = (email or username or '').strip().lower()
        if not login_email or not password:
            return None

        user = User.objects.filter(email__iexact=login_email).first()
        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None