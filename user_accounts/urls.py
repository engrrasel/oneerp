from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views
from .forms import HisabPasswordResetForm, HisabSetPasswordForm

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('verify-email/pending/', views.verification_pending_view, name='verification_pending'),
    path('verify-email/resend/', views.resend_verification_view, name='resend_verification'),
    path('verify-email/<str:token>/', views.verify_email_view, name='verify_email'),

    # Forgot Password flow
    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(
            template_name='user_accounts/password_reset_form.html',
            email_template_name='user_accounts/password_reset_email.txt',
            subject_template_name='user_accounts/password_reset_subject.txt',
            form_class=HisabPasswordResetForm,
            success_url=reverse_lazy('password_reset_done'),
        ),
        name='password_reset',
    ),
    path(
        'password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='user_accounts/password_reset_done.html',
        ),
        name='password_reset_done',
    ),
    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='user_accounts/password_reset_confirm.html',
            form_class=HisabSetPasswordForm,
            success_url=reverse_lazy('password_reset_complete'),
        ),
        name='password_reset_confirm',
    ),
    path(
        'reset/done/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='user_accounts/password_reset_complete.html',
        ),
        name='password_reset_complete',
    ),
]