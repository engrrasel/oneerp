from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import PartyForm, TransactionForm
from .models import Party
from .utils import normalize_bd_phone, phone_lookup_candidates
from transactions.models import (
    AuditLog,
    Transaction,
    TransactionHistory,
)


def calculate_party_summary(party):
    """Calculate party receivable/payable balance and active transactions."""
    transactions = (
        Transaction.objects
        .filter(
            party=party,
            is_deleted=False,
        )
        .order_by(
            '-transaction_date',
            '-id',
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
        balance = party.opening_balance + total_pay - total_receive
    else:
        balance = total_receive - total_pay - party.opening_balance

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
    """Display party details, history, and add a new transaction."""
    party = get_object_or_404(Party, pk=pk, user=request.user)

    if request.method == 'POST':
        transaction_form = TransactionForm(request.POST, user=request.user)

        if transaction_form.is_valid():
            transaction_obj = transaction_form.save(commit=False)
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
                description=f'Created transaction #{transaction_obj.id}',
            )

            messages.success(request, 'Transaction added successfully.')
            return redirect('parties:party_detail', pk=party.pk)
    else:
        transaction_form = TransactionForm(user=request.user)

    summary = calculate_party_summary(party)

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

    return render(request, 'parties/party_detail.html', context)


@login_required
@transaction.atomic
def transaction_update(request, pk):
    """Update an existing transaction and log history + audit trail."""
    transaction_obj = get_object_or_404(
        Transaction.objects.select_related('party', 'category', 'wallet'),
        pk=pk,
        party__user=request.user,
    )

    party = transaction_obj.party

    if request.method == 'POST':
        form = TransactionForm(request.POST, instance=transaction_obj, user=request.user)

        if form.is_valid():
            updated_transaction = form.save(commit=False)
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
                description=f'Updated transaction #{updated_transaction.id}',
            )

            messages.success(request, 'Transaction updated successfully.')
            return redirect('parties:party_detail', pk=party.pk)
    else:
        form = TransactionForm(instance=transaction_obj, user=request.user)

    summary = calculate_party_summary(party)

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

    return render(request, 'parties/party_detail.html', context)


@login_required
@transaction.atomic
def transaction_delete(request, pk):
    """Safely soft-delete a transaction without triggering full_clean() balance errors."""
    transaction_obj = get_object_or_404(
        Transaction.objects.select_related('party', 'category', 'wallet'),
        pk=pk,
        party__user=request.user,
    )

    party_pk = transaction_obj.party.pk

    update_fields = {
        'is_deleted': True,
        'deleted_at': timezone.now(),
    }
    if any(field.name == 'deleted_by' for field in Transaction._meta.get_fields()):
        update_fields['deleted_by'] = request.user

    updated_count = Transaction.objects.filter(
        pk=transaction_obj.pk,
        is_deleted=False,
    ).update(**update_fields)

    if updated_count:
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
            description=f'Deleted transaction #{transaction_obj.id}',
        )

        messages.success(request, 'Transaction deleted successfully.')
    else:
        messages.info(request, 'Transaction was already deleted.')

    return redirect('parties:party_detail', pk=party_pk)


@login_required
def party_list(request):
    """List parties with optional search filtering."""
    parties = Party.objects.filter(user=request.user).order_by('name')

    search_query = request.GET.get('search')
    if search_query:
        parties = parties.filter(name__icontains=search_query)

    return render(request, 'parties/party_list.html', {'parties': parties})


@login_required
def party_create(request):
    """Create a new party."""
    if request.method == 'POST':
        form = PartyForm(request.POST, user=request.user)
        if form.is_valid():
            party = form.save(commit=False)
            party.user = request.user
            try:
                with transaction.atomic():
                    party.save()
            except IntegrityError:
                form.add_error('phone', 'এই ফোন নম্বর দিয়ে ইতিমধ্যে একটি Party রয়েছে।')
            else:
                messages.success(request, 'Party created successfully.')
                return redirect('parties:party_list')
    else:
        form = PartyForm(user=request.user)

    return render(request, 'parties/party_add.html', {'form': form, 'action': 'Create'})


@login_required
def party_update(request, pk):
    """Update an existing party profile."""
    party = get_object_or_404(Party, pk=pk, user=request.user)
    if request.method == 'POST':
        form = PartyForm(request.POST, instance=party, user=request.user)
        if form.is_valid():
            try:
                with transaction.atomic():
                    form.save()
            except IntegrityError:
                form.add_error('phone', 'এই ফোন নম্বর দিয়ে ইতিমধ্যে একটি Party রয়েছে।')
            else:
                messages.success(request, 'Party updated successfully.')
                return redirect('parties:party_detail', pk=party.pk)
    else:
        form = PartyForm(instance=party, user=request.user)

    return render(request, 'parties/party_add.html', {'form': form, 'party': party, 'action': 'Update'})


@login_required
@transaction.atomic
def party_delete_view(request, pk):
    """Delete a party and its associated transactions."""
    party = get_object_or_404(Party, pk=pk, user=request.user)

    for transaction_obj in party.transactions.all():
        transaction_obj.delete()

    party.delete()
    messages.success(request, 'Party and all associated transactions deleted successfully.')
    return redirect('parties:party_list')


@login_required
def transaction_history(request, pk):
    """Display change history for a specific transaction."""
    transaction_obj = get_object_or_404(
        Transaction.objects.select_related('party'),
        pk=pk,
        party__user=request.user,
    )

    histories = (
        TransactionHistory.objects
        .filter(transaction=transaction_obj)
        .select_related('changed_by')
        .order_by('-changed_at')
    )

    context = {
        'transaction': transaction_obj,
        'party': transaction_obj.party,
        'histories': histories,
    }

    return render(request, 'parties/transaction_history.html', context)


@login_required
def party_lookup_by_phone(request):
    """AJAX lookup to check if a party already exists for the current user by phone."""
    raw_phone = (request.GET.get('phone') or '').strip()
    exclude_pk = request.GET.get('exclude_pk')

    candidates = phone_lookup_candidates(raw_phone)
    if not candidates:
        return JsonResponse({'found': False})

    qs = Party.objects.filter(user=request.user, phone__in=candidates)
    if exclude_pk and exclude_pk.isdigit():
        qs = qs.exclude(pk=int(exclude_pk))

    party = qs.first()
    if not party:
        return JsonResponse({'found': False})

    summary = calculate_party_summary(party)

    return JsonResponse({
        'found': True,
        'id': party.id,
        'name': party.name,
        'role': party.get_role_display(),
        'phone': party.phone,
        'email': party.email,
        'status': summary['status'],
        'status_amount': str(summary['status_amount']),
        'detail_url': reverse('parties:party_detail', args=[party.pk]),
    })


@login_required
@require_POST
def quick_party_create(request):
    name = ' '.join((request.POST.get('name') or '').split())
    raw_phone = (request.POST.get('phone') or '').strip()
    phone = normalize_bd_phone(raw_phone)
    party_type = (request.POST.get('party_type') or 'customer').strip()

    if not name:
        return JsonResponse({'ok': False, 'error': 'Name is required.'}, status=400)

    candidates = phone_lookup_candidates(raw_phone)
    if candidates and Party.objects.filter(user=request.user, phone__in=candidates).exists():
        return JsonResponse(
            {'ok': False, 'error': 'এই ফোন নম্বর দিয়ে ইতিমধ্যে একটি Party রয়েছে।'},
            status=400,
        )

    party_kwargs = {
        'user': request.user,
        'name': name,
    }
    model_fields = {f.name for f in Party._meta.fields}
    if 'phone' in model_fields:
        party_kwargs['phone'] = phone
    if 'party_type' in model_fields:
        party_kwargs['party_type'] = party_type
    if 'is_active' in model_fields:
        party_kwargs['is_active'] = True

    try:
        with transaction.atomic():
            party = Party.objects.create(**party_kwargs)
    except IntegrityError:
        return JsonResponse(
            {'ok': False, 'error': 'এই ফোন নম্বর দিয়ে ইতিমধ্যে একটি Party রয়েছে।'},
            status=400,
        )

    return JsonResponse({'ok': True, 'id': party.id, 'name': party.name})