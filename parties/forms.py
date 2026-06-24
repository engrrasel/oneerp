from django import forms
from .models import Party

from django.utils import timezone
from .models import Transaction



class PartyForm(forms.ModelForm):

    class Meta:
        model = Party

        fields = [
            'role',
            'name',
            'phone',
            'email',
            'address',
            'opening_balance',
            'notes',
            'is_active',
        ]

        widgets = {
            'address': forms.Textarea(
                attrs={'rows': 3}
            ),

            'notes': forms.Textarea(
                attrs={'rows': 3}
            ),
        }








class TransactionForm(forms.ModelForm):

    class Meta:
        model = Transaction

        fields = [
            'transaction_type',
            'amount',
            'date',
            'notes'
        ]

        widgets = {
            'transaction_type': forms.Select(
                attrs={'class': 'form-control'}
            ),

            'amount': forms.NumberInput(
                attrs={'class': 'form-control'}
            ),

            'date': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date'
                }
            ),

            'notes': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['date'].initial = timezone.localdate()