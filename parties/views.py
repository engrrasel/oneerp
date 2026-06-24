from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect

from .models import Party, Transaction
from .forms import PartyForm, TransactionForm
from django.contrib import messages
from .models import Party
from .forms import PartyForm

from .models import Party, Transaction, TransactionHistory

from django.db.models import Sum

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)


@login_required
def party_list(request):

    parties = Party.objects.filter(
        user=request.user
    ).order_by('name')

    context = {
        'parties': parties
    }

    return render(
        request,
        'parties/party_list.html',
        context
    )


@login_required
def party_create(request):

    if request.method == 'POST':

        form = PartyForm(request.POST)

        if form.is_valid():

            party = form.save(
                commit=False
            )

            party.user = request.user

            party.save()

            return redirect(
                'parties:party_list'
            )

    else:

        form = PartyForm()

    context = {
        'form': form
    }

    return render(
        request,
        'parties/party_form.html',
        context
    )



@login_required
def party_detail(request, pk):

    party = get_object_or_404(
        Party,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':

        transaction_form = TransactionForm(
            request.POST
        )

        if transaction_form.is_valid():

            transaction = transaction_form.save(
                commit=False
            )

            transaction.party = party
            transaction.save()

            TransactionHistory.objects.create(
                transaction=transaction,
                action='created',
                transaction_type=transaction.transaction_type,
                amount=transaction.amount,
                notes=transaction.notes,
                date=transaction.date,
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

        transaction_form = TransactionForm()

    transactions = party.transactions.all()

    # =========================
    # CALCULATIONS
    # =========================

    total_receive = (
        transactions.filter(
            transaction_type='receive'
        ).aggregate(
            total=Sum('amount')
        )['total'] or 0
    )

    total_pay = (
        transactions.filter(
            transaction_type='pay'
        ).aggregate(
            total=Sum('amount')
        )['total'] or 0
    )

    net_balance = total_receive - total_pay

    if net_balance > 0:
        status = 'Receivable'
        status_amount = net_balance

    elif net_balance < 0:
        status = 'Payable'
        status_amount = abs(net_balance)

    else:
        status = 'Settled'
        status_amount = 0

    context = {
        'party': party,
        'transactions': transactions,
        'transaction_form': transaction_form,

        'total_receive': total_receive,
        'total_pay': total_pay,

        'net_balance': net_balance,

        'status': status,
        'status_amount': status_amount,
    }

    return render(
        request,
        'parties/party_detail.html',
        context
    )

@login_required
def transaction_update(request, pk):

    transaction = get_object_or_404(
        Transaction,
        pk=pk,
        party__user=request.user
    )

    party = transaction.party

    if request.method == 'POST':

        form = TransactionForm(
            request.POST,
            instance=transaction
        )

        if form.is_valid():

            TransactionHistory.objects.create(
                transaction=transaction,
                action='updated',
                transaction_type=transaction.transaction_type,
                amount=transaction.amount,
                notes=transaction.notes,
                date=transaction.date,
            )

            form.save()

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
            instance=transaction
        )

    transactions = party.transactions.all()

    return render(
        request,
        'parties/party_detail.html',   # <-- এখানে পরিবর্তন
        {
            'party': party,
            'transactions': transactions,
            'transaction_form': form,
            'edit_mode': True,
            'editing_transaction': transaction,
        }
    )


@login_required
def party_update(request, pk):

    party = get_object_or_404(
        Party,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':

        form = PartyForm(
            request.POST,
            instance=party
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Party updated successfully.'
            )

            return redirect(
                'parties:party_detail',
                pk=party.pk
            )

    else:

        form = PartyForm(
            instance=party
        )

    return render(
        request,
        'parties/party_form.html',
        {
            'form': form,
            'party': party,
        }
    )


@login_required
def party_delete_view(request, pk):
    party = get_object_or_404(
        Party,
        pk=pk,
        user=request.user
    )

    party.delete()

    messages.success(
        request,
        "Party deleted successfully."
    )

    return redirect('parties:party_list')


@login_required
def transaction_delete(request, pk):

    transaction = get_object_or_404(
        Transaction,
        pk=pk,
        party__user=request.user
    )

    party_pk = transaction.party.pk

    TransactionHistory.objects.create(
        transaction=transaction,
        action='deleted',
        transaction_type=transaction.transaction_type,
        amount=transaction.amount,
        notes=transaction.notes,
        date=transaction.date,
    )

    transaction.delete()

    messages.success(
        request,
        'Transaction deleted successfully.'
    )

    return redirect(
        'parties:party_detail',
        pk=party_pk
    )



@login_required
def transaction_history(request, pk):

    transaction = get_object_or_404(
        Transaction,
        pk=pk,
        party__user=request.user
    )

    history = transaction.history.all()

    return render(
        request,
        'parties/transaction_history.html',
        {
            'transaction': transaction,
            'history': history,
        }
    )

  