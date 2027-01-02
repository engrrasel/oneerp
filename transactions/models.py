from decimal import Decimal

from django.db import models, transaction as db_transaction
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator

from expenses.models import Category
from wallets.models import Wallet
from parties.models import Party


class Transaction(models.Model):

    TRANSACTION_TYPES = (
        ('income', 'Income'),
        ('expense', 'Expense'),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='transactions'
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='transactions'
    )

    wallet = models.ForeignKey(
        Wallet,
        on_delete=models.PROTECT,
        related_name='transactions'
    )

    party = models.ForeignKey(
        Party,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='expense_transactions'
    )

    invoice_number = models.CharField(
        max_length=50,
        blank=True,
        null=True
    )

    transaction_type = models.CharField(
        max_length=10,
        choices=TRANSACTION_TYPES
    )

    currency = models.CharField(
        max_length=3,
        default='BDT'
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )

    exchange_rate = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        null=True,
        blank=True
    )

    note = models.TextField(
        blank=True,
        null=True
    )

    transaction_date = models.DateField()

    # Audit Fields

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_transactions'
    )

    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_transactions'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    # Soft Delete

    is_deleted = models.BooleanField(
        default=False
    )

    deleted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    deleted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deleted_transactions'
    )

    class Meta:
        ordering = [
            '-transaction_date',
            '-id'
        ]

    def _resolve_currency(self):
        code = (self.currency or '').strip().upper()
        if code:
            return code
        if self.wallet_id and getattr(self.wallet, 'primary_currency', None):
            return (self.wallet.primary_currency or 'BDT').strip().upper()
        return 'BDT'

    def _allowed_currencies(self):
        if not self.wallet_id:
            return {'BDT'}
        allowed = {(self.wallet.primary_currency or 'BDT').strip().upper()}
        if (
            getattr(self.wallet, 'is_dual_currency', False)
            and getattr(self.wallet, 'secondary_currency', None)
        ):
            allowed.add(self.wallet.secondary_currency.strip().upper())
        return allowed

    @staticmethod
    def _is_writable_field(model_cls, field_name):
        if not hasattr(model_cls, field_name):
            return False
        attr = getattr(model_cls, field_name, None)
        if isinstance(attr, property):
            return False
        try:
            field = model_cls._meta.get_field(field_name)
            return isinstance(field, models.Field) and not field.primary_key
        except Exception:
            return False

    def _apply_wallet_delta(self, wallet, currency_code, tx_type, amount, sign):
        """
        sign = +1 means apply effect; sign = -1 means revert effect.
        """
        if not wallet or amount is None or tx_type not in ('income', 'expense'):
            return

        delta = Decimal(str(amount)) * Decimal(str(sign))
        if tx_type == 'expense':
            delta = -delta

        curr = (currency_code or getattr(wallet, 'primary_currency', None) or 'BDT').strip().upper()
        primary = (getattr(wallet, 'primary_currency', None) or 'BDT').strip().upper()
        secondary = (getattr(wallet, 'secondary_currency', None) or '').strip().upper()
        is_dual = bool(getattr(wallet, 'is_dual_currency', False) and secondary)

        if hasattr(wallet, 'adjust_balance') and callable(wallet.adjust_balance):
            wallet.adjust_balance(delta, currency=curr)
            return

        wallet_cls = type(wallet)

        if is_dual and curr == secondary:
            for field_name in (
                'secondary_balance',
                'secondary_opening_balance',
                'secondary_initial_balance',
                'balance',
            ):
                if self._is_writable_field(wallet_cls, field_name):
                    current_val = Decimal(str(getattr(wallet, field_name) or 0))
                    setattr(wallet, field_name, current_val + delta)
                    wallet.save(update_fields=[field_name])
                    return

        if curr == primary or not is_dual:
            for field_name in (
                'balance',
                'opening_balance',
                'initial_balance',
            ):
                if self._is_writable_field(wallet_cls, field_name):
                    current_val = Decimal(str(getattr(wallet, field_name) or 0))
                    setattr(wallet, field_name, current_val + delta)
                    wallet.save(update_fields=[field_name])
                    return

        raise ValidationError({
            'currency': (
                f'Cannot update balance for {curr} on wallet {wallet.name}: '
                f'no writable balance field found.'
            )
        })

    def clean(self):
        if not self.category_id:
            raise ValidationError({'category': 'Please select a category.'})

        if not self.wallet_id:
            raise ValidationError({'wallet': 'Please select a wallet.'})

        if self.category.user != self.user:
            raise ValidationError({'category': 'Invalid category selected.'})

        if self.wallet.user != self.user:
            raise ValidationError({'wallet': 'Invalid wallet selected.'})

        if self.party and self.party.user != self.user:
            raise ValidationError({'party': 'Invalid party selected.'})

        if self.amount is None:
            raise ValidationError({'amount': 'Amount is required.'})

        amount_dec = Decimal(str(self.amount))
        if amount_dec <= 0:
            raise ValidationError({'amount': 'Amount must be greater than zero.'})

        if self.transaction_date and self.transaction_date > timezone.localdate():
            raise ValidationError({'transaction_date': 'Future dates are not allowed.'})

        curr = self._resolve_currency()
        if curr not in self._allowed_currencies():
            raise ValidationError({'currency': 'Selected currency is not supported by this wallet.'})

        if self.transaction_type == 'expense' and not self.is_deleted:
            if hasattr(self.wallet, 'balance_for_currency'):
                wallet_balance = Decimal(str(self.wallet.balance_for_currency(curr)))
            else:
                wallet_balance = Decimal(str(self.wallet.current_balance))

            if self.pk:
                prev = Transaction.objects.select_related('wallet').filter(pk=self.pk).first()
                if prev and not prev.is_deleted and prev.wallet_id == self.wallet_id:
                    prev_curr = (
                        prev.currency or getattr(prev.wallet, 'primary_currency', None) or 'BDT'
                    ).strip().upper()
                    if prev_curr == curr:
                        if prev.transaction_type == 'expense':
                            wallet_balance += Decimal(str(prev.amount))
                        elif prev.transaction_type == 'income':
                            wallet_balance -= Decimal(str(prev.amount))

            if amount_dec > wallet_balance:
                raise ValidationError({
                    'amount': (
                        f'Insufficient {curr} balance. '
                        f'Available balance: {wallet_balance}'
                    )
                })

    def save(self, *args, **kwargs):
        self.currency = self._resolve_currency()
        self.full_clean()

        with db_transaction.atomic():
            prev = None
            if self.pk:
                prev = (
                    Transaction.objects.select_related('wallet')
                    .filter(pk=self.pk)
                    .first()
                )

            super().save(*args, **kwargs)

            if prev and not prev.is_deleted:
                self._apply_wallet_delta(
                    prev.wallet,
                    prev.currency,
                    prev.transaction_type,
                    prev.amount,
                    sign=-1,
                )

            if not self.is_deleted:
                self._apply_wallet_delta(
                    self.wallet,
                    self.currency,
                    self.transaction_type,
                    self.amount,
                    sign=1,
                )

    def soft_delete(self, user=None):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.deleted_by = user
        self.save()

    def restore(self):
        self.is_deleted = False
        self.deleted_at = None
        self.deleted_by = None
        self.save()

    def __str__(self):
        party = self.party.name if self.party else "No Party"
        return (
            f"{party} | "
            f"{self.get_transaction_type_display()} | "
            f"{self.wallet.name} | "
            f"{self.currency} {self.amount}"
        )


class TransactionHistory(models.Model):

    transaction = models.ForeignKey(
        Transaction,
        on_delete=models.CASCADE,
        related_name='histories'
    )

    changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    category_name = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    transaction_type = models.CharField(
        max_length=10
    )

    note = models.TextField(
        blank=True,
        null=True
    )

    transaction_date = models.DateField()

    changed_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ['-changed_at']

    def __str__(self):
        return f"History #{self.transaction_id}"


class AuditLog(models.Model):

    ACTIONS = (
        ('create', 'Create'),
        ('update', 'Update'),
        ('delete', 'Delete'),
        ('restore', 'Restore'),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='audit_logs'
    )

    action = models.CharField(
        max_length=20,
        choices=ACTIONS
    )

    transaction = models.ForeignKey(
        Transaction,
        on_delete=models.CASCADE,
        related_name='audit_logs'
    )

    description = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.action} - {self.transaction_id}"