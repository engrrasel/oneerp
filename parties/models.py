from django.conf import settings
from django.db import models
from django.db.models import Q, UniqueConstraint

from .utils import normalize_bd_phone


class Party(models.Model):

    ROLE_CHOICES = (
        ('customer', 'Customer'),
        ('supplier', 'Supplier'),
        ('both', 'Customer & Supplier'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='parties'
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='customer'
    )

    name = models.CharField(
        max_length=255
    )

    phone = models.CharField(
        max_length=20,
        blank=True
    )

    email = models.EmailField(
        blank=True
    )

    address = models.TextField(
        blank=True
    )

    opening_balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    OPENING_TYPES = (
        ('receivable', 'Receivable'),
        ('payable', 'Payable'),
    )

    opening_type = models.CharField(
        max_length=20,
        choices=OPENING_TYPES,
        default='receivable'
    )

    notes = models.TextField(
        blank=True
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ['name']
        constraints = [
            # ফোন নম্বর ফাঁকা না হলে একই ইউজারের অধীনে ডুপ্লিকেট ফোন ব্লক করবে
            UniqueConstraint(
                'user',
                'phone',
                condition=~Q(phone=''),
                name='unique_party_user_phone_nonempty',
            ),
        ]

    def save(self, *args, **kwargs):
        if self.phone:
            self.phone = normalize_bd_phone(self.phone)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Transaction(models.Model):

    # ওয়ালেটের সিঙ্কের সুবিধার জন্য চয়েসেসগুলোর ডাটাবেজ ভ্যালু income/expense এ আপডেট করা হলো
    TRANSACTION_TYPES = (
        ('income', 'Receive'),
        ('expense', 'Pay'),
    )

    party = models.ForeignKey(
        Party,
        on_delete=models.CASCADE,
        related_name='transactions'
    )

    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_TYPES
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    # ১. ওয়ালেট অ্যাপের সাথে ForeignKey সম্পর্ক স্থাপন
    wallet = models.ForeignKey(
        'wallets.Wallet',
        on_delete=models.PROTECT,
        related_name='party_transactions',  # ওয়ালেট মডেলে যেন কনফ্লিক্ট না করে
        null=True,
        blank=True
    )

    # ২. ইনভয়েস নাম্বারের জন্য নতুন ফিল্ড
    invoice_number = models.CharField(
        max_length=50,
        blank=True,
        null=True
    )

    notes = models.TextField(
        blank=True
    )

    date = models.DateField()

    # ওয়ালেট প্রোপার্টির সুরক্ষার জন্য সফট ডিলিট ফ্ল্যাগ (যদি ডিলিট হিস্ট্রি রাখতে চান)
    is_deleted = models.BooleanField(
        default=False
    )

    deleted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"{self.party.name} - {self.amount} ({self.get_transaction_type_display()})"


class TransactionHistory(models.Model):

    transaction = models.ForeignKey(
        Transaction,
        on_delete=models.CASCADE,
        related_name='history'
    )

    action = models.CharField(
        max_length=20
    )

    transaction_type = models.CharField(
        max_length=20
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    notes = models.TextField(
        blank=True
    )

    date = models.DateField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ['-created_at']