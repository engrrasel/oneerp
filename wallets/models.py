from decimal import Decimal

from django.contrib.auth.models import User
from django.db import models
from django.db.models import Q, Sum
from django.utils import timezone


class Wallet(models.Model):

    WALLET_GROUPS = (
        ('personal', 'Personal'),
        ('business', 'Business'),
    )

    WALLET_TYPES = (
        ('cash', 'Cash'),
        ('bank', 'Bank'),
        ('mobile_banking', 'Mobile Banking'),
        ('card', 'Card'),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='wallets'
    )

    name = models.CharField(max_length=100)

    wallet_group = models.CharField(
        max_length=20,
        choices=WALLET_GROUPS,
        default='personal'
    )

    wallet_type = models.CharField(
        max_length=20,
        choices=WALLET_TYPES,
        default='cash'
    )

    is_active = models.BooleanField(default=True)

    primary_currency = models.CharField(max_length=3, default='BDT')
    primary_currency_symbol = models.CharField(max_length=8, blank=True, default='')

    opening_balance = models.DecimalField(
        max_digits=30,
        decimal_places=2,
        default=Decimal('0.00')
    )

    is_dual_currency = models.BooleanField(default=False)

    secondary_currency = models.CharField(max_length=3, null=True, blank=True)
    secondary_currency_symbol = models.CharField(max_length=8, blank=True, default='')

    secondary_opening_balance = models.DecimalField(
        max_digits=30,
        decimal_places=2,
        default=Decimal('0.00')
    )

    exchange_rate = models.DecimalField(
        max_digits=18,
        decimal_places=6,
        null=True,
        blank=True
    )

    bank_name = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    branch_name = models.CharField(max_length=100, blank=True)
    account_name = models.CharField(max_length=150, blank=True)
    account_number = models.CharField(max_length=100, blank=True)
    routing_number = models.CharField(max_length=50, blank=True)
    mobile_number = models.CharField(max_length=20, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Wallet'
        verbose_name_plural = 'Wallets'

    def _tx_currency_q(self, code, is_primary):
        q = Q(currency__iexact=code)
        if is_primary:
            q |= Q(currency__isnull=True) | Q(currency='')
        return q

    def balance_for_currency(self, currency_code):
        code = (currency_code or self.primary_currency or 'BDT').strip().upper()
        primary_code = (self.primary_currency or 'BDT').strip().upper()
        secondary_code = (self.secondary_currency or '').strip().upper()

        is_primary = code == primary_code
        is_secondary = bool(self.is_dual_currency and secondary_code and code == secondary_code)

        if is_primary:
            opening = self.opening_balance
        elif is_secondary:
            opening = self.secondary_opening_balance
        else:
            opening = Decimal('0.00')

        from transactions.models import Transaction

        tx_filter = Q(wallet=self, is_deleted=False) & self._tx_currency_q(code, is_primary)

        income = (
            Transaction.objects.filter(tx_filter, transaction_type='income')
            .aggregate(total=Sum('amount'))['total']
            or Decimal('0.00')
        )

        expense = (
            Transaction.objects.filter(tx_filter, transaction_type='expense')
            .aggregate(total=Sum('amount'))['total']
            or Decimal('0.00')
        )

        incoming_transfer = Decimal('0.00')
        for tr in self.incoming_transfers.select_related('from_wallet', 'to_wallet'):
            tr_curr = (tr.currency or primary_code).strip().upper()

            if tr_curr == code:
                incoming_transfer += tr.amount or Decimal('0.00')
            elif (
                tr.converted_amount is not None
                and tr.from_wallet_id != self.id
                and is_primary
                and tr_curr != primary_code
            ):
                incoming_transfer += tr.converted_amount

        outgoing_qs = self.outgoing_transfers.filter(
            Q(currency__iexact=code) | (Q(currency__isnull=True) if is_primary else Q(pk__in=[]))
        )
        outgoing_transfer = (
            outgoing_qs.aggregate(total=Sum('amount'))['total']
            or Decimal('0.00')
        )

        return opening + income - expense + incoming_transfer - outgoing_transfer

    @property
    def current_balance(self):
        return self.balance_for_currency(self.primary_currency or 'BDT')

    @property
    def secondary_current_balance(self):
        if not self.is_dual_currency or not self.secondary_currency:
            return Decimal('0.00')
        return self.balance_for_currency(self.secondary_currency)

    def __str__(self):
        if self.account_number:
            return f'{self.name} ({self.account_number})'
        return self.name


class WalletTransfer(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='wallet_transfers'
    )

    from_wallet = models.ForeignKey(
        Wallet,
        on_delete=models.PROTECT,
        related_name='outgoing_transfers'
    )

    to_wallet = models.ForeignKey(
        Wallet,
        on_delete=models.PROTECT,
        related_name='incoming_transfers'
    )

    currency = models.CharField(max_length=3, default='BDT')

    amount = models.DecimalField(max_digits=30, decimal_places=2)

    converted_amount = models.DecimalField(
        max_digits=30,
        decimal_places=2,
        null=True,
        blank=True
    )

    exchange_rate_used = models.DecimalField(
        max_digits=18,
        decimal_places=6,
        null=True,
        blank=True
    )

    note = models.TextField(blank=True)
    transfer_date = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-transfer_date', '-id']
        verbose_name = 'Wallet Transfer'
        verbose_name_plural = 'Wallet Transfers'

    def __str__(self):
        return f'{self.from_wallet.name} → {self.to_wallet.name}'