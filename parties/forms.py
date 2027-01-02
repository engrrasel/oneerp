from django import forms
from django.utils import timezone
from .models import Party
from transactions.models import Transaction
from wallets.models import Wallet  # ওয়ালেট মডেলটি ইম্পোর্ট করা হলো
from expenses.models import Category


class PartyForm(forms.ModelForm):

    class Meta:
        model = Party
        fields = [
            'phone',
            'role',
            'name',
            'email',
            'address',
            'opening_balance',
            'opening_type',
            'notes',
            'is_active',
        ]
        widgets = {
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Enter address...'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Optional notes...'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter party name'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone number'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email address'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        # লুপ ব্যবহার করে সব ফিল্ডে একসাথে 'form-control' ক্লাস দেওয়া হয়েছে
        for field_name, field in self.fields.items():
            if field_name not in ['address', 'notes']:  # এগুলো উইজেটেই ডিফাইন করা আছে
                field.widget.attrs.update({'class': 'form-control'})

        phone_attrs = {
            'type': 'tel',
            'inputmode': 'tel',
            'autocomplete': 'tel',
        }
        if not self.instance.pk:
            phone_attrs['autofocus'] = 'autofocus'

        self.fields['phone'].widget.attrs.update(phone_attrs)
        self.fields['opening_balance'].widget.attrs.update({'placeholder': '0.00'})

    def clean_phone(self):
        phone = (self.cleaned_data.get('phone') or '').strip()
        user = self.user or getattr(self.instance, 'user', None)

        if not phone or not user:
            return phone

        qs = Party.objects.filter(user=user, phone=phone)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise forms.ValidationError('এই ফোন নম্বর দিয়ে ইতিমধ্যে একটি Party রয়েছে।')

        return phone


class TransactionForm(forms.ModelForm):

    class Meta:
        model = Transaction

        fields = [
            'transaction_type',
            'wallet',
            'category',
            'invoice_number',
            'amount',
            'transaction_date',
            'note',
        ]

        widgets = {
            'transaction_type': forms.Select(
                attrs={'class': 'form-control'}
            ),

            'wallet': forms.Select(
                attrs={'class': 'form-control'}
            ),

            'category': forms.Select(
                attrs={'class': 'form-control'}
            ),

            'invoice_number': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'e.g. INV-2026-001'
                }
            ),

            'amount': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': '0.00'
                }
            ),

            'transaction_date': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date'
                }
            ),

            'note': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Write a brief note...'
                }
            ),
        }

    def __init__(self, *args, **kwargs):

        user = kwargs.pop('user', None)

        super().__init__(*args, **kwargs)

        if user:

            self.fields['wallet'].queryset = Wallet.objects.filter(
                user=user,
                is_active=True
            )

            self.fields['category'].queryset = Category.objects.filter(
                user=user
            )

        self.fields['wallet'].empty_label = (
            "Select Wallet / Account"
        )

        self.fields['category'].empty_label = (
            "Select Category"
        )

        choices = list(
            self.fields['transaction_type'].choices
        )

        if choices and choices[0][0] == '':

            choices[0] = (
                '',
                'Select Transaction Type'
            )

            self.fields['transaction_type'].choices = choices

        if not self.instance.pk:

            self.fields['transaction_date'].initial = (
                timezone.localtime(
                    timezone.now()
                ).date()
            )