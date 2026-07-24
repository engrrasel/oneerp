from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render

from .models import Party
from .forms import PartyForm, TransactionForm

from transactions.models import (
    Transaction,
    TransactionHistory,
    AuditLog,
)

def calculate_party_summary(party):

    transactions = (
        Transaction.objects
        .filter(
            party=party,
            is_deleted=False
        )
        .order_by(
            '-transaction_date',
            '-id'
        )
    )

    total_receive = (
        transactions
        .filter(transaction_type='income')
        .aggregate(total=Sum('amount'))['total']
        or 0
    )

    total_pay = (
        transactions
        .filter(transaction_type='expense')
        .aggregate(total=Sum('amount'))['total']
        or 0
    )

    if party.opening_type == "receivable":
        balance = (
            party.opening_balance
            + total_pay
            - total_receive
        )
    else:
        balance = (
            total_receive
            - total_pay
            - party.opening_balance
        )

    if balance > 0:
        status = "You Will Receive"
        status_amount = balance

    elif balance < 0:
        status = "You Need To Pay"
        status_amount = abs(balance)

    else:
        status = "Settled"
        status_amount = 0

    return {
        "transactions": transactions,
        "total_receive": total_receive,
        "total_pay": total_pay,
        "status": status,
        "status_amount": status_amount,
    }


@login_required
@transaction.atomic
def party_detail(request, pk):

    party = get_object_or_404(
        Party,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':

        transaction_form = TransactionForm(
            request.POST,
            user=request.user
        )

        if transaction_form.is_valid():

            transaction_obj = transaction_form.save(
                commit=False
            )

            transaction_obj.user = request.user

            transaction_obj.created_by = request.user

            transaction_obj.party = party

            transaction_obj.save()

            TransactionHistory.objects.create(

                transaction=transaction_obj,

                changed_by=request.user,

                amount=transaction_obj.amount,

                category_name=transaction_obj.category.name,

                transaction_type=transaction_obj.transaction_type,

                note=transaction_obj.note,

                transaction_date=transaction_obj.transaction_date,
            )

            AuditLog.objects.create(

                user=request.user,

                action='create',

                transaction=transaction_obj,

                description=(
                    f'Created transaction #{transaction_obj.id}'
                )
            )

            messages.success(
                request,
                'Transaction added successfully.'
            )

            return redirect(
                'parties:party_detail',
                pk=party.pk
            )

    else:

        transaction_form = TransactionForm(
            user=request.user
        )

    summary = calculate_party_summary(
        party
    )

    context = {

        'party': party,

        'transactions': summary['transactions'],

        'transaction_form': transaction_form,

        'opening_balance': party.opening_balance,

        'opening_type': party.opening_type,

        'total_receive': summary['total_receive'],

        'total_pay': summary['total_pay'],

        'net_balance': summary['status_amount'],

        'status': summary['status'],

        'status_amount': summary['status_amount'],
    }

    return render(
        request,
        'parties/party_detail.html',
        context
    )


@login_required
@transaction.atomic
def transaction_update(request, pk):

    transaction_obj = get_object_or_404(
        Transaction.objects.select_related(
            'party',
            'category',
            'wallet'
        ),
        pk=pk,
        party__user=request.user
    )

    party = transaction_obj.party

    if request.method == 'POST':

        form = TransactionForm(
            request.POST,
            instance=transaction_obj,
            user=request.user
        )

        if form.is_valid():

            updated_transaction = form.save(
                commit=False
            )

            updated_transaction.user = request.user

            updated_transaction.updated_by = request.user

            updated_transaction.party = party

            updated_transaction.save()

            TransactionHistory.objects.create(

                transaction=updated_transaction,

                changed_by=request.user,

                amount=updated_transaction.amount,

                category_name=updated_transaction.category.name,

                transaction_type=updated_transaction.transaction_type,

                note=updated_transaction.note,

                transaction_date=updated_transaction.transaction_date,
            )

            AuditLog.objects.create(

                user=request.user,

                action='update',

                transaction=updated_transaction,

                description=(
                    f'Updated transaction #{updated_transaction.id}'
                )
            )

            messages.success(
                request,
                'Transaction updated successfully.'
            )

            return redirect(
                'parties:party_detail',
                pk=party.pk
            )

    else:

        form = TransactionForm(
            instance=transaction_obj,
            user=request.user
        )

    summary = calculate_party_summary(
        party
    )

    context = {
        'party': party,
        'transactions': summary['transactions'],
        'transaction_form': form,
        'edit_mode': True,
        'editing_transaction': transaction_obj,
        'opening_balance': party.opening_balance,
        'opening_type': party.opening_type,
        'total_receive': summary['total_receive'],
        'total_pay': summary['total_pay'],
        'net_balance': summary['status_amount'],
        'status': summary['status'],
        'status_amount': summary['status_amount'],
    }

    return render(
        request,
        'parties/party_detail.html',
        context
    )

@login_required
@transaction.atomic
def transaction_delete(request, pk):

    transaction_obj = get_object_or_404(
        Transaction.objects.select_related(
            'party',
            'category',
            'wallet'
        ),
        pk=pk,
        party__user=request.user
    )

    party_pk = transaction_obj.party.pk

    TransactionHistory.objects.create(

        transaction=transaction_obj,

        changed_by=request.user,

        amount=transaction_obj.amount,

        category_name=transaction_obj.category.name,

        transaction_type=transaction_obj.transaction_type,

        note=f"[Deleted Backup] {transaction_obj.note or ''}".strip(),

        transaction_date=transaction_obj.transaction_date,
    )

    AuditLog.objects.create(

        user=request.user,

        action='delete',

        transaction=transaction_obj,

        description=(
            f'Deleted transaction #{transaction_obj.id}'
        )
    )

    transaction_obj.soft_delete(
        request.user
    )

    messages.success(
        request,
        'Transaction deleted successfully.'
    )

    return redirect(
        'parties:party_detail',
        pk=party_pk
    )



from .models import Party
from .forms import PartyForm

@login_required
def party_list(request):
    """পার্টিদের তালিকা দেখানোর ভিউ"""
    parties = Party.objects.filter(user=request.user).order_by('name')
    
    # সার্চ ফিল্টার (যদি আপনার আগে থেকে থেকে থাকে)
    search_query = request.GET.get('search')
    if search_query:
        parties = parties.filter(name__icontains=search_query)
        
    return render(request, 'parties/party_list.html', {'parties': parties})


@login_required
def party_create(request):
    """নতুন পার্টি যোগ করার ভিউ"""
    if request.method == 'POST':
        form = PartyForm(request.POST)
        if form.is_valid():
            party = form.save(commit=False)
            party.user = request.user  # কারেন্ট ইউজারকে অ্যাসাইন করা
            party.save()
            messages.success(request, 'Party created successfully.')
            return redirect('parties:party_list')
    else:
        form = PartyForm()
    return render(request, 'parties/party_form.html', {'form': form, 'action': 'Create'})


@login_required
def party_update(request, pk):
    """বিদ্যমান পার্টির প্রোফাইল এডিট করার ভিউ"""
    party = get_object_or_404(Party, pk=pk, user=request.user)
    if request.method == 'POST':
        form = PartyForm(request.POST, instance=party)
        if form.is_valid():
            form.save()
            messages.success(request, 'Party updated successfully.')
            return redirect('parties:party_detail', pk=party.pk)
    else:
        form = PartyForm(instance=party)
    return render(request, 'parties/party_form.html', {'form': form, 'party': party, 'action': 'Update'})


@login_required
@transaction.atomic
def party_delete_view(request, pk):
    """সম্পূর্ণ পার্টি এবং তার সাথে যুক্ত ট্রানজেকশন ডিলিট করার ভিউ"""
    party = get_object_or_404(Party, pk=pk, user=request.user)
    
    # পার্টির সাথে যুক্ত সব ট্রানজেকশন ডিলিট করা (যাতে ওয়ালেট ব্যালেন্স ঠিক থাকে)
    # নোট: আপনার বিজনেসের পলিসি অনুযায়ী যদি ট্রানজেকশন ডিলিট করতে চান:
    for transaction_obj in party.transactions.all():
        transaction_obj.delete()
        
    party.delete()
    messages.success(request, 'Party and all associated transactions deleted successfully.')
    return redirect('parties:party_list')

@login_required
def transaction_history(request, pk):

    transaction_obj = get_object_or_404(

        Transaction.objects.select_related(
            'party'
        ),

        pk=pk,

        party__user=request.user
    )

    histories = (

        TransactionHistory.objects

        .filter(
            transaction=transaction_obj
        )

        .select_related(
            'changed_by'
        )

        .order_by(
            '-changed_at'
        )
    )

    context = {

        'transaction': transaction_obj,

        'party': transaction_obj.party,

        'histories': histories,
    }

    return render(

        request,

        'parties/transaction_history.html',

        context
    )