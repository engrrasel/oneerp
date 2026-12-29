from datetime import date
from decimal import Decimal

# wallets/views.py এর একদম উপরে ইম্পোর্ট সেকশনে যোগ করুন
from transactions.models import Transaction
from parties.models import Transaction as PartyTransaction  # নিউ ইম্পোর্ট

from transactions.models import Transaction
from parties.models import Transaction as PartyTransaction  # এই নতুন ইম্পোর্টটি যুক্ত করুন

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import models
from django.db.models import Sum
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)

from transactions.models import Transaction

from .models import (
    Wallet,
    WalletTransfer,
)

@login_required
def wallet_list(request):

    selected_group = request.GET.get(
        'group',
        'personal'
    )

    status = request.GET.get(
        'status',
        'active'
    )


    if status == 'archived':

        wallets = Wallet.objects.filter(
            user=request.user,
            is_active=False
        )

    else:

        wallets = Wallet.objects.filter(
            user=request.user,
            wallet_group=selected_group,
            is_active=True
        )


    active_wallets = Wallet.objects.filter(
        user=request.user,
        is_active=True
    )

    personal_wallets = Wallet.objects.filter(
        user=request.user,
        wallet_group='personal',
        is_active=True
    )

    business_wallets = Wallet.objects.filter(
        user=request.user,
        wallet_group='business',
        is_active=True
    )
    total_balance = Decimal('0.00')

    for wallet in wallets:

        total_balance += wallet.current_balance

    return render(
        request,
        'wallets/wallet_list.html',
        {
            'active_tab': 'wallets',
            'wallets': wallets,
            'active_wallets': active_wallets,
            'selected_group': selected_group,
            'status': status,
            'wallet_count': wallets.count(),
            'total_balance': total_balance,
            'personal_wallets': personal_wallets,
            'business_wallets': business_wallets,
        }
    )
@login_required
def wallet_add(request):

    if request.method == 'POST':

        Wallet.objects.create(
            user=request.user,

            name=request.POST.get(
                'name',
                ''
            ).strip(),

            wallet_group=request.POST.get(
                'wallet_group',
                'personal'
            ),

            wallet_type=request.POST.get(
                'wallet_type',
                'cash'
            ),

            opening_balance=Decimal(
                request.POST.get(
                    'opening_balance',
                    '0'
                )
            ),

            bank_name=request.POST.get(
                'bank_name',
                ''
            ).strip(),

            branch_name=request.POST.get(
                'branch_name',
                ''
            ).strip(),

            account_name=request.POST.get(
                'account_name',
                ''
            ).strip(),

            account_number=request.POST.get(
                'account_number',
                ''
            ).strip(),

            routing_number=request.POST.get(
                'routing_number',
                ''
            ).strip(),

            mobile_number=request.POST.get(
                'mobile_number',
                ''
            ).strip(),
        )

        messages.success(
            request,
            'Wallet created successfully.'
        )

        return redirect(
            'wallet_list'
        )

    return render(
        request,
        'wallets/wallet_add.html',
        {
            'active_tab': 'wallets',
        }
    )


from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .models import Wallet


@login_required
def wallet_edit(request, pk):
    wallet = get_object_or_404(
        Wallet,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        if not name:
            messages.error(request, 'Wallet name is required.')
            return render(
                request,
                'wallets/wallet_edit.html',
                {
                    'active_tab': 'wallets',
                    'wallet': wallet,
                },
            )

        raw_opening = request.POST.get('opening_balance', '0').strip()
        try:
            opening_balance = Decimal(raw_opening)
            if opening_balance < 0:
                raise InvalidOperation
        except (InvalidOperation, ValueError):
            messages.error(
                request,
                'Opening balance must be a valid non-negative number.',
            )
            return render(
                request,
                'wallets/wallet_edit.html',
                {
                    'active_tab': 'wallets',
                    'wallet': wallet,
                },
            )

        wallet_group = request.POST.get('wallet_group', wallet.wallet_group)
        if wallet_group not in dict(Wallet.WALLET_GROUPS):
            wallet_group = 'personal'

        wallet_type = request.POST.get('wallet_type', wallet.wallet_type)
        if wallet_type not in dict(Wallet.WALLET_TYPES):
            wallet_type = 'cash'

        wallet.name = name
        wallet.wallet_group = wallet_group
        wallet.wallet_type = wallet_type
        wallet.opening_balance = opening_balance

        wallet.bank_name = request.POST.get('bank_name', '').strip()
        wallet.district = request.POST.get('district', '').strip()
        wallet.branch_name = request.POST.get('branch_name', '').strip()
        wallet.account_name = request.POST.get('account_name', '').strip()
        wallet.account_number = request.POST.get('account_number', '').strip()
        wallet.routing_number = request.POST.get('routing_number', '').strip()
        wallet.mobile_number = request.POST.get('mobile_number', '').strip()
        wallet.is_active = request.POST.get('is_active') == 'on'

        wallet.save()

        messages.success(request, 'Wallet updated successfully.')
        return redirect('wallet_list')

    return render(
        request,
        'wallets/wallet_edit.html',
        {
            'active_tab': 'wallets',
            'wallet': wallet,
        },
    )

@login_required
def wallet_delete(request, pk):

    wallet = get_object_or_404(
        Wallet,
        pk=pk,
        user=request.user
    )

    wallet.is_active = False
    wallet.save()

    messages.success(
        request,
        'Wallet archived successfully.'
    )

    next_url = request.POST.get('next')

    if next_url:
        return redirect(next_url)

    return redirect('wallet_list')

@login_required
def wallet_restore(request, pk):

    wallet = get_object_or_404(
        Wallet,
        pk=pk,
        user=request.user
    )

    wallet.is_active = True
    wallet.save()

    messages.success(
        request,
        'Wallet restored successfully.'
    )

    next_url = request.GET.get('next')

    if next_url:
        return redirect(next_url)

    return redirect('wallet_list')



# ... বাকি কোড ...

@login_required
def wallet_detail(request, pk):

    wallet = get_object_or_404(
        Wallet,
        pk=pk,
        user=request.user
    )

    # ১. সাধারণ লেনদেনগুলো নিয়ে আসা
    normal_transactions = (
        Transaction.objects
        .filter(wallet=wallet, is_deleted=False)
        .select_related('category')
    )

    # ২. পার্টি অ্যাপের লেনদেনগুলো নিয়ে আসা (যদি এক্সিস্ট করে)
    try:
        party_transactions = PartyTransaction.objects.filter(wallet=wallet, is_deleted=False).select_related('party')
    except:
        party_transactions = PartyTransaction.objects.none()

    # দুটি কোয়েরিসেটকে পাইথনের লিস্টে কনভার্ট করে কম্বাইন বা মার্জ করা
    combined_list = list(normal_transactions) + list(party_transactions)

    # 🎯 ভিউ লেভেলেই ডাইনামিক ফিল্ড ইউনিফর্ম করা (যাতে টেমপ্লেট কোনো Missing Key এরর না দেয়)
    for tx in combined_list:
        if hasattr(tx, 'transaction_date'):
            # সাধারণ ট্রানজেকশনের জন্য
            tx.display_date = tx.transaction_date
            tx.party_name = None
            tx.invoice_no = getattr(tx, 'invoice_number', '-')
            tx.display_note = getattr(tx, 'note', '') or ''
        else:
            # পার্টি ট্রানজেকশনের জন্য
            tx.display_date = tx.date
            tx.party_name = tx.party.name if hasattr(tx, 'party') and tx.party else None
            tx.invoice_no = tx.invoice_number if tx.invoice_number else '-'
            tx.display_note = getattr(tx, 'notes', '') or ''

    # তারিখ ফিল্টারিং (start_date & end_date)
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    transaction_type = request.GET.get('type')
    search = request.GET.get('search')

    if start_date:
        combined_list = [tx for tx in combined_list if str(tx.display_date) >= start_date]

    if end_date:
        combined_list = [tx for tx in combined_list if str(tx.display_date) <= end_date]

    if transaction_type:
        combined_list = [tx for tx in combined_list if tx.transaction_type == transaction_type]

    if search:
        search = search.lower()
        filtered_list = []
        for tx in combined_list:
            note_text = tx.display_note
            invoice_text = str(tx.invoice_no)
            p_name = tx.party_name or ''
            if search in note_text.lower() or search in invoice_text.lower() or search in p_name.lower():
                filtered_list.append(tx)
        combined_list = filtered_list

    # তারিখ এবং আইডি অনুযায়ী সর্টিং (নতুন লেনদেনগুলো সবসময় উপরে থাকবে)
    combined_list.sort(key=lambda x: (x.display_date, x.id), reverse=True)

    # এগ্রিগেশন বা সামারি হিসাব (সাধারণ + পার্টি উভয় ট্রানজেকশন যোগ করা হলো)
    total_income = (
        normal_transactions.filter(transaction_type='income').aggregate(total=Sum('amount'))['total'] or 0
    ) + (
        party_transactions.filter(transaction_type='income').aggregate(total=Sum('amount'))['total'] or 0
    )

    total_expense = (
        normal_transactions.filter(transaction_type='expense').aggregate(total=Sum('amount'))['total'] or 0
    ) + (
        party_transactions.filter(transaction_type='expense').aggregate(total=Sum('amount'))['total'] or 0
    )

    incoming_transfer = (
        WalletTransfer.objects.filter(to_wallet=wallet)
        .aggregate(total=Sum('amount'))['total'] or 0
    )

    outgoing_transfer = (
        WalletTransfer.objects.filter(from_wallet=wallet)
        .aggregate(total=Sum('amount'))['total'] or 0
    )
    
    current_balance = wallet.current_balance

    transfers_out = (
        WalletTransfer.objects
        .filter(from_wallet=wallet)
        .select_related('to_wallet')
        .order_by('-transfer_date', '-id')
    )

    transfers_in = (
        WalletTransfer.objects
        .filter(to_wallet=wallet)
        .select_related('from_wallet')
        .order_by('-transfer_date', '-id')
    )

    return render(
        request,
        'wallets/wallet_detail.html',
        {
            'active_tab': 'wallets',
            'wallet': wallet,
            'transactions': combined_list,  # ডাইনামিক্যালি প্রসেস করা নিরাপদ লিস্ট
            'total_income': total_income,
            'total_expense': total_expense,
            'incoming_transfer': incoming_transfer,
            'outgoing_transfer': outgoing_transfer,
            'current_balance': current_balance,
            'transfers_out': transfers_out,
            'transfers_in': transfers_in,
        }
    )



@login_required
def transfer_add(request):
    wallets = Wallet.objects.filter(user=request.user)

    if request.method == 'POST':
        send_from = Wallet.objects.get(id=request.POST.get('send_from'), user=request.user)
        send_to = Wallet.objects.get(id=request.POST.get('send_to'), user=request.user)
        amount = Decimal(request.POST.get('amount'))

        if send_from == send_to:
            messages.error(request, 'Source and destination wallet cannot be same.')
            return redirect('wallet_list')

        # ভ্যালিডেশনের জন্য প্রোপার্টি থেকে নিখুঁত কারেন্ট ব্যালেন্স সরাসরি নেওয়া হচ্ছে
        current_balance = send_from.current_balance

        if amount > current_balance:
            messages.error(request, 'Insufficient balance.')
            return redirect('wallet_list')

        WalletTransfer.objects.create(
            user=request.user,
            from_wallet=send_from,
            to_wallet=send_to,
            amount=amount,
            note=request.POST.get('note', ''),
            transfer_date=date.today()
        )
        
        messages.success(request, 'Transfer completed successfully.')
        return redirect('wallet_list')

    return redirect('wallet_list')