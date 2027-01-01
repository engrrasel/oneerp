from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render

from parties.models import Transaction as PartyTransaction
from transactions.models import Transaction

from .currencies import get_currency_context, get_currency_symbol
from .models import Wallet, WalletTransfer


def _parse_non_negative_decimal(raw_value, label):
    try:
        value = Decimal((raw_value or '0').strip() or '0')
        if value < 0:
            raise InvalidOperation
        return value, None
    except (InvalidOperation, ValueError, TypeError):
        return None, f'{label} must be a valid non-negative number.'


def _resolve_currency_choice(post_data, prefix, valid_codes, default_code='BDT'):
    raw_choice = (post_data.get(f'{prefix}_currency') or default_code).strip().upper()

    if raw_choice == 'CUSTOM':
        custom_code = (
            post_data.get(f'custom_{prefix}_currency_code')
            or post_data.get('custom_currency_code')
            or ''
        ).strip().upper()
        custom_symbol = (
            post_data.get(f'custom_{prefix}_currency_symbol')
            or post_data.get('custom_currency_symbol')
            or ''
        ).strip()

        if not (len(custom_code) == 3 and custom_code.isalpha()):
            label = 'Primary' if prefix == 'primary' else 'Secondary'
            return None, None, f'{label} custom currency code must be a 3-letter ISO code (e.g. JPY, MYR).'

        return custom_code, (custom_symbol or custom_code), None

    if raw_choice not in valid_codes:
        label = 'Primary' if prefix == 'primary' else 'Secondary'
        return None, None, f'Please select a valid {label.lower()} currency.'

    return raw_choice, '', None


def _build_wallet_form_data(post_data, valid_codes):
    raw_primary = (post_data.get('primary_currency') or 'BDT').strip().upper()
    raw_secondary = (post_data.get('secondary_currency') or 'USD').strip().upper()
    is_dual_currency = post_data.get('is_dual_currency') == '1'

    return {
        'name': post_data.get('name', '').strip(),
        'wallet_group': post_data.get('wallet_group', 'personal'),
        'wallet_type': post_data.get('wallet_type', 'bank'),
        'primary_currency': raw_primary if (raw_primary in valid_codes or raw_primary == 'CUSTOM') else 'BDT',
        'custom_currency_code': (post_data.get('custom_currency_code') or '').strip().upper(),
        'custom_currency_symbol': (post_data.get('custom_currency_symbol') or '').strip(),
        'primary_opening_balance': (
            post_data.get('primary_opening_balance')
            or post_data.get('opening_balance')
            or '0.00'
        ),
        'is_dual_currency': is_dual_currency,
        'secondary_currency': raw_secondary if (raw_secondary in valid_codes or raw_secondary == 'CUSTOM') else 'USD',
        'custom_secondary_currency_code': (post_data.get('custom_secondary_currency_code') or '').strip().upper(),
        'custom_secondary_currency_symbol': (post_data.get('custom_secondary_currency_symbol') or '').strip(),
        'secondary_opening_balance': post_data.get('secondary_opening_balance') or '0.00',
        'exchange_rate': post_data.get('exchange_rate', '').strip(),
        'bank_name': post_data.get('bank_name', '').strip(),
        'district': post_data.get('district', '').strip(),
        'branch_name': post_data.get('branch_name', '').strip(),
        'account_name': post_data.get('account_name', '').strip(),
        'account_number': post_data.get('account_number', '').strip(),
        'routing_number': post_data.get('routing_number', '').strip(),
        'mobile_number': post_data.get('mobile_number', '').strip(),
    }


def _serialize_wallets(queryset):
    return [
        {
            'id': str(w.id),
            'name': w.name,
            'account_number': w.account_number or '',
            'primary_currency': getattr(w, 'primary_currency', 'BDT') or 'BDT',
            'primary_currency_symbol': getattr(w, 'primary_currency_symbol', '') or '',
            'secondary_currency': getattr(w, 'secondary_currency', None),
            'secondary_currency_symbol': getattr(w, 'secondary_currency_symbol', '') or '',
            'balance': str(w.current_balance),
            'secondary_balance': str(w.secondary_current_balance),
        }
        for w in queryset
    ]


def _clear_transfer_draft(request):
    request.session.pop('transfer_draft', None)


@login_required
def wallet_list(request):
    selected_group = request.GET.get('group', 'personal')
    if selected_group not in {'personal', 'business'}:
        selected_group = 'personal'

    status = request.GET.get('status', 'active')

    base_qs = Wallet.objects.filter(user=request.user)

    if status == 'archived':
        wallets_qs = base_qs.filter(is_active=False)
    else:
        status = 'active'
        wallets_qs = base_qs.filter(wallet_group=selected_group, is_active=True)

    wallets = list(wallets_qs)

    active_wallets_qs = base_qs.filter(is_active=True)
    personal_wallets = list(active_wallets_qs.filter(wallet_group='personal'))
    business_wallets = list(active_wallets_qs.filter(wallet_group='business'))
    all_active_wallets = personal_wallets + business_wallets

    totals_by_currency = defaultdict(lambda: Decimal('0.00'))
    total_balance = Decimal('0.00')

    for wallet in wallets:
        primary_curr = (getattr(wallet, 'primary_currency', None) or 'BDT').strip().upper()
        totals_by_currency[primary_curr] += wallet.current_balance

        if getattr(wallet, 'is_dual_currency', False) and getattr(wallet, 'secondary_currency', None):
            sec_curr = wallet.secondary_currency.strip().upper()
            sec_bal = getattr(wallet, 'secondary_current_balance', Decimal('0.00')) or Decimal('0.00')
            totals_by_currency[sec_curr] += sec_bal

        total_balance += wallet.current_balance

    transfer_draft = request.session.pop('transfer_draft', None)

    return render(
        request,
        'wallets/wallet_list.html',
        {
            'active_tab': 'wallets',
            'wallets': wallets,
            'active_wallets': all_active_wallets,
            'selected_group': selected_group,
            'status': status,
            'wallet_count': len(wallets),
            'total_balance': total_balance,
            'totals_by_currency': dict(totals_by_currency),
            'personal_wallets': personal_wallets,
            'business_wallets': business_wallets,
            'personal_wallets_json': _serialize_wallets(personal_wallets),
            'business_wallets_json': _serialize_wallets(business_wallets),
            'transfer_draft': transfer_draft,
        },
    )


@login_required
def wallet_add(request):
    curr_ctx = get_currency_context()
    valid_codes = curr_ctx['valid_currency_codes']

    default_form_data = {
        'name': '',
        'wallet_group': 'personal',
        'wallet_type': 'bank',
        'primary_currency': 'BDT',
        'custom_currency_code': '',
        'custom_currency_symbol': '',
        'primary_opening_balance': '0.00',
        'is_dual_currency': False,
        'secondary_currency': 'USD',
        'custom_secondary_currency_code': '',
        'custom_secondary_currency_symbol': '',
        'secondary_opening_balance': '0.00',
        'exchange_rate': '',
        'bank_name': '',
        'district': '',
        'branch_name': '',
        'account_name': '',
        'account_number': '',
        'routing_number': '',
        'mobile_number': '',
    }

    if request.method == 'POST':
        form_data = _build_wallet_form_data(request.POST, valid_codes)

        if not form_data['name']:
            messages.error(request, 'Wallet name is required.')
            return render(
                request,
                'wallets/wallet_add.html',
                {'active_tab': 'wallets', 'form_data': form_data, **curr_ctx},
            )

        primary_currency, primary_symbol, err = _resolve_currency_choice(
            request.POST, 'primary', valid_codes, default_code='BDT'
        )
        if err:
            messages.error(request, err)
            return render(
                request,
                'wallets/wallet_add.html',
                {'active_tab': 'wallets', 'form_data': form_data, **curr_ctx},
            )

        opening_balance, err = _parse_non_negative_decimal(
            form_data['primary_opening_balance'],
            'Opening balance',
        )
        if err:
            messages.error(request, err)
            return render(
                request,
                'wallets/wallet_add.html',
                {'active_tab': 'wallets', 'form_data': form_data, **curr_ctx},
            )

        secondary_currency = None
        secondary_symbol = ''
        secondary_opening = Decimal('0.00')

        if form_data['is_dual_currency']:
            secondary_currency, secondary_symbol, err = _resolve_currency_choice(
                request.POST, 'secondary', valid_codes, default_code='USD'
            )
            if err:
                messages.error(request, err)
                return render(
                    request,
                    'wallets/wallet_add.html',
                    {'active_tab': 'wallets', 'form_data': form_data, **curr_ctx},
                )

            if secondary_currency == primary_currency:
                messages.error(request, 'Primary and secondary currency cannot be the same.')
                return render(
                    request,
                    'wallets/wallet_add.html',
                    {'active_tab': 'wallets', 'form_data': form_data, **curr_ctx},
                )

            secondary_opening, err = _parse_non_negative_decimal(
                form_data['secondary_opening_balance'],
                'Secondary opening balance',
            )
            if err:
                messages.error(request, err)
                return render(
                    request,
                    'wallets/wallet_add.html',
                    {'active_tab': 'wallets', 'form_data': form_data, **curr_ctx},
                )

        exchange_rate = None
        if form_data['exchange_rate']:
            try:
                exchange_rate = Decimal(form_data['exchange_rate'])
                if exchange_rate <= 0:
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                messages.error(request, 'Exchange rate must be greater than zero.')
                return render(
                    request,
                    'wallets/wallet_add.html',
                    {'active_tab': 'wallets', 'form_data': form_data, **curr_ctx},
                )

        wallet_group = form_data['wallet_group']
        if wallet_group not in dict(Wallet.WALLET_GROUPS):
            wallet_group = 'personal'

        wallet_type = form_data['wallet_type']
        if wallet_type not in dict(Wallet.WALLET_TYPES):
            wallet_type = 'cash'

        create_kwargs = {
            'user': request.user,
            'name': form_data['name'],
            'wallet_group': wallet_group,
            'wallet_type': wallet_type,
            'opening_balance': opening_balance,
            'bank_name': form_data['bank_name'],
            'branch_name': form_data['branch_name'],
            'account_name': form_data['account_name'],
            'account_number': form_data['account_number'],
            'routing_number': form_data['routing_number'],
            'mobile_number': form_data['mobile_number'],
        }

        if hasattr(Wallet, 'district'):
            create_kwargs['district'] = form_data['district']
        if hasattr(Wallet, 'primary_currency'):
            create_kwargs['primary_currency'] = primary_currency
        if hasattr(Wallet, 'primary_currency_symbol'):
            create_kwargs['primary_currency_symbol'] = primary_symbol
        if hasattr(Wallet, 'is_dual_currency'):
            create_kwargs['is_dual_currency'] = form_data['is_dual_currency']
        if hasattr(Wallet, 'secondary_currency'):
            create_kwargs['secondary_currency'] = secondary_currency
        if hasattr(Wallet, 'secondary_currency_symbol'):
            create_kwargs['secondary_currency_symbol'] = secondary_symbol
        if hasattr(Wallet, 'secondary_opening_balance'):
            create_kwargs['secondary_opening_balance'] = secondary_opening
        if hasattr(Wallet, 'exchange_rate'):
            create_kwargs['exchange_rate'] = exchange_rate

        Wallet.objects.create(**create_kwargs)

        messages.success(request, 'Wallet created successfully.')
        return redirect('wallet_list')

    return render(
        request,
        'wallets/wallet_add.html',
        {
            'active_tab': 'wallets',
            'form_data': default_form_data,
            **curr_ctx,
        },
    )


@login_required
def wallet_edit(request, pk):
    wallet = get_object_or_404(
        Wallet,
        pk=pk,
        user=request.user,
    )
    curr_ctx = get_currency_context()
    valid_codes = curr_ctx['valid_currency_codes']

    initial_form_data = {
        'name': wallet.name,
        'wallet_group': wallet.wallet_group,
        'wallet_type': wallet.wallet_type,
        'primary_currency': getattr(wallet, 'primary_currency', 'BDT') or 'BDT',
        'custom_currency_code': '',
        'custom_currency_symbol': getattr(wallet, 'primary_currency_symbol', '') or '',
        'primary_opening_balance': str(wallet.opening_balance),
        'is_dual_currency': bool(getattr(wallet, 'is_dual_currency', False)),
        'secondary_currency': getattr(wallet, 'secondary_currency', 'USD') or 'USD',
        'custom_secondary_currency_code': '',
        'custom_secondary_currency_symbol': getattr(wallet, 'secondary_currency_symbol', '') or '',
        'secondary_opening_balance': str(getattr(wallet, 'secondary_opening_balance', Decimal('0.00'))),
        'exchange_rate': str(wallet.exchange_rate) if getattr(wallet, 'exchange_rate', None) is not None else '',
        'bank_name': wallet.bank_name or '',
        'district': getattr(wallet, 'district', '') or '',
        'branch_name': wallet.branch_name or '',
        'account_name': wallet.account_name or '',
        'account_number': wallet.account_number or '',
        'routing_number': wallet.routing_number or '',
        'mobile_number': wallet.mobile_number or '',
    }

    if request.method == 'POST':
        form_data = _build_wallet_form_data(request.POST, valid_codes)

        if not form_data['name']:
            messages.error(request, 'Wallet name is required.')
            return render(
                request,
                'wallets/wallet_edit.html',
                {
                    'active_tab': 'wallets',
                    'wallet': wallet,
                    'form_data': form_data,
                    **curr_ctx,
                },
            )

        primary_currency, primary_symbol, err = _resolve_currency_choice(
            request.POST, 'primary', valid_codes, default_code='BDT'
        )
        if err:
            messages.error(request, err)
            return render(
                request,
                'wallets/wallet_edit.html',
                {
                    'active_tab': 'wallets',
                    'wallet': wallet,
                    'form_data': form_data,
                    **curr_ctx,
                },
            )

        opening_balance, err = _parse_non_negative_decimal(
            form_data['primary_opening_balance'],
            'Opening balance',
        )
        if err:
            messages.error(request, err)
            return render(
                request,
                'wallets/wallet_edit.html',
                {
                    'active_tab': 'wallets',
                    'wallet': wallet,
                    'form_data': form_data,
                    **curr_ctx,
                },
            )

        secondary_currency = None
        secondary_symbol = ''
        secondary_opening = Decimal('0.00')

        if form_data['is_dual_currency']:
            secondary_currency, secondary_symbol, err = _resolve_currency_choice(
                request.POST, 'secondary', valid_codes, default_code='USD'
            )
            if err:
                messages.error(request, err)
                return render(
                    request,
                    'wallets/wallet_edit.html',
                    {
                        'active_tab': 'wallets',
                        'wallet': wallet,
                        'form_data': form_data,
                        **curr_ctx,
                    },
                )

            if secondary_currency == primary_currency:
                messages.error(request, 'Primary and secondary currency cannot be the same.')
                return render(
                    request,
                    'wallets/wallet_edit.html',
                    {
                        'active_tab': 'wallets',
                        'wallet': wallet,
                        'form_data': form_data,
                        **curr_ctx,
                    },
                )

            secondary_opening, err = _parse_non_negative_decimal(
                form_data['secondary_opening_balance'],
                'Secondary opening balance',
            )
            if err:
                messages.error(request, err)
                return render(
                    request,
                    'wallets/wallet_edit.html',
                    {
                        'active_tab': 'wallets',
                        'wallet': wallet,
                        'form_data': form_data,
                        **curr_ctx,
                    },
                )

        exchange_rate = None
        if form_data['exchange_rate']:
            try:
                exchange_rate = Decimal(form_data['exchange_rate'])
                if exchange_rate <= 0:
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                messages.error(request, 'Exchange rate must be greater than zero.')
                return render(
                    request,
                    'wallets/wallet_edit.html',
                    {
                        'active_tab': 'wallets',
                        'wallet': wallet,
                        'form_data': form_data,
                        **curr_ctx,
                    },
                )

        wallet_group = form_data['wallet_group']
        if wallet_group not in dict(Wallet.WALLET_GROUPS):
            wallet_group = 'personal'

        wallet_type = form_data['wallet_type']
        if wallet_type not in dict(Wallet.WALLET_TYPES):
            wallet_type = 'cash'

        wallet.name = form_data['name']
        wallet.wallet_group = wallet_group
        wallet.wallet_type = wallet_type
        wallet.opening_balance = opening_balance

        if hasattr(wallet, 'primary_currency'):
            wallet.primary_currency = primary_currency
        if hasattr(wallet, 'primary_currency_symbol'):
            wallet.primary_currency_symbol = primary_symbol
        if hasattr(wallet, 'is_dual_currency'):
            wallet.is_dual_currency = form_data['is_dual_currency']
        if hasattr(wallet, 'secondary_currency'):
            wallet.secondary_currency = secondary_currency
        if hasattr(wallet, 'secondary_currency_symbol'):
            wallet.secondary_currency_symbol = secondary_symbol
        if hasattr(wallet, 'secondary_opening_balance'):
            wallet.secondary_opening_balance = secondary_opening
        if hasattr(wallet, 'exchange_rate'):
            wallet.exchange_rate = exchange_rate

        wallet.bank_name = form_data['bank_name']
        if hasattr(wallet, 'district'):
            wallet.district = form_data['district']
        wallet.branch_name = form_data['branch_name']
        wallet.account_name = form_data['account_name']
        wallet.account_number = form_data['account_number']
        wallet.routing_number = form_data['routing_number']
        wallet.mobile_number = form_data['mobile_number']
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
            'form_data': initial_form_data,
            **curr_ctx,
        },
    )


@login_required
def wallet_delete(request, pk):
    wallet = get_object_or_404(
        Wallet,
        pk=pk,
        user=request.user,
    )

    wallet.is_active = False
    wallet.save()

    messages.success(request, 'Wallet archived successfully.')

    next_url = request.POST.get('next')
    if next_url:
        return redirect(next_url)

    return redirect('wallet_list')


@login_required
def wallet_restore(request, pk):
    wallet = get_object_or_404(
        Wallet,
        pk=pk,
        user=request.user,
    )

    wallet.is_active = True
    wallet.save()

    messages.success(request, 'Wallet restored successfully.')

    next_url = request.GET.get('next')
    if next_url:
        return redirect(next_url)

    return redirect('wallet_list')


@login_required
def wallet_detail(request, pk):
    wallet = get_object_or_404(
        Wallet,
        pk=pk,
        user=request.user,
    )

    normal_transactions = (
        Transaction.objects
        .filter(wallet=wallet, is_deleted=False)
        .select_related('category')
    )

    try:
        party_transactions = (
            PartyTransaction.objects
            .filter(wallet=wallet, is_deleted=False)
            .select_related('party')
        )
    except Exception:
        party_transactions = PartyTransaction.objects.none()

    combined_list = list(normal_transactions) + list(party_transactions)

    for tx in combined_list:
        if hasattr(tx, 'transaction_date'):
            tx.display_date = tx.transaction_date
            tx.party_name = None
            tx.invoice_no = getattr(tx, 'invoice_number', '-')
            tx.display_note = getattr(tx, 'note', '') or ''
        else:
            tx.display_date = tx.date
            tx.party_name = tx.party.name if hasattr(tx, 'party') and tx.party else None
            tx.invoice_no = tx.invoice_number if tx.invoice_number else '-'
            tx.display_note = getattr(tx, 'notes', '') or ''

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
        search_lower = search.lower()
        combined_list = [
            tx for tx in combined_list
            if search_lower in (tx.display_note or '').lower()
            or search_lower in str(tx.invoice_no).lower()
            or search_lower in (tx.party_name or '').lower()
        ]

    combined_list.sort(key=lambda x: (x.display_date, x.id), reverse=True)

    primary_code = (wallet.primary_currency or 'BDT').strip().upper()
    secondary_code = (wallet.secondary_currency or '').strip().upper() if wallet.is_dual_currency else ''

    primary_symbol = get_currency_symbol(primary_code, wallet.primary_currency_symbol)
    secondary_symbol = (
        get_currency_symbol(secondary_code, wallet.secondary_currency_symbol)
        if secondary_code else ''
    )

    total_income = (
        normal_transactions.filter(transaction_type='income').aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    ) + (
        party_transactions.filter(transaction_type='income').aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    )

    total_expense = (
        normal_transactions.filter(transaction_type='expense').aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    ) + (
        party_transactions.filter(transaction_type='expense').aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    )

    current_balance = wallet.current_balance

    transfers_out = list(
        WalletTransfer.objects
        .filter(from_wallet=wallet)
        .select_related('to_wallet')
        .order_by('-transfer_date', '-id')
    )

    transfers_in = list(
        WalletTransfer.objects
        .filter(to_wallet=wallet)
        .select_related('from_wallet')
        .order_by('-transfer_date', '-id')
    )

    secondary_income = (
        normal_transactions.filter(transaction_type='income', currency__iexact=secondary_code)
        .aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
        if secondary_code else Decimal('0.00')
    )
    secondary_expense = (
        normal_transactions.filter(transaction_type='expense', currency__iexact=secondary_code)
        .aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
        if secondary_code else Decimal('0.00')
    )

    def _sum_incoming_transfers(items, currency_code, is_primary):
        total = Decimal('0.00')
        for tr in items:
            tr_curr = (tr.currency or primary_code).strip().upper()
            if tr_curr == currency_code:
                total += tr.amount or Decimal('0.00')
            elif (
                is_primary
                and tr.converted_amount is not None
                and tr.from_wallet_id != wallet.id
                and tr_curr != primary_code
            ):
                total += tr.converted_amount
        return total

    def _sum_outgoing_transfers(items, currency_code):
        total = Decimal('0.00')
        for tr in items:
            tr_curr = (tr.currency or primary_code).strip().upper()
            if tr_curr == currency_code:
                total += tr.amount or Decimal('0.00')
        return total

    primary_transfer_in = _sum_incoming_transfers(transfers_in, primary_code, True)
    primary_transfer_out = _sum_outgoing_transfers(transfers_out, primary_code)
    secondary_transfer_in = (
        _sum_incoming_transfers(transfers_in, secondary_code, False)
        if secondary_code else Decimal('0.00')
    )
    secondary_transfer_out = (
        _sum_outgoing_transfers(transfers_out, secondary_code)
        if secondary_code else Decimal('0.00')
    )

    incoming_transfer = primary_transfer_in
    outgoing_transfer = primary_transfer_out

    def _created_ts(obj):
        dt = getattr(obj, 'created_at', None)
        return dt.timestamp() if dt else 0.0

    statement_entries = []

    for tx in combined_list:
        is_income = tx.transaction_type == 'income'
        tx_currency = (getattr(tx, 'currency', None) or primary_code).upper()
        statement_entries.append({
            'kind': 'income' if is_income else 'expense',
            'direction': 'in' if is_income else 'out',
            'sort_date': tx.display_date,
            'sort_ts': _created_ts(tx),
            'sort_id': tx.id,
            'date': tx.display_date,
            'title': (
                tx.party_name
                if tx.party_name
                else (tx.category.name if getattr(tx, 'category', None) else 'Internal Entry')
            ),
            'party_obj': tx.party if getattr(tx, 'party', None) else None,
            'invoice_no': tx.invoice_no,
            'badge_label': 'Receive (In)' if is_income else 'Paid (Out)',
            'direction_label': '',
            'badge_class': 'badge-income' if is_income else 'badge-expense',
            'currency': tx_currency,
            'symbol': get_currency_symbol(tx_currency),
            'rate': None,
            'converted_amount': None,
            'note': tx.display_note,
            'sign': '+' if is_income else '-',
            'amount': tx.amount,
            'amount_class': 'text-amount-in' if is_income else 'text-amount-out',
            'counterparty_wallet': None,
        })

    for tr in transfers_out:
        tr_currency = (tr.currency or primary_code).upper()
        statement_entries.append({
            'kind': 'transfer',
            'direction': 'out',
            'sort_date': tr.transfer_date,
            'sort_ts': _created_ts(tr),
            'sort_id': tr.id,
            'date': tr.transfer_date,
            'title': f'Transfer → {tr.to_wallet.name}',
            'party_obj': None,
            'invoice_no': f'TRF-{tr.id}',
            'badge_label': 'Transfer',
            'direction_label': 'Out (Sent)',
            'badge_class': 'badge-transfer',
            'currency': tr_currency,
            'symbol': get_currency_symbol(tr_currency),
            'rate': tr.exchange_rate_used,
            'converted_amount': tr.converted_amount,
            'note': tr.note or '',
            'sign': '-',
            'amount': tr.amount,
            'amount_class': 'text-amount-out',
            'counterparty_wallet': tr.to_wallet,
        })

    for tr in transfers_in:
        tr_currency = (tr.currency or primary_code).upper()
        statement_entries.append({
            'kind': 'transfer',
            'direction': 'in',
            'sort_date': tr.transfer_date,
            'sort_ts': _created_ts(tr),
            'sort_id': tr.id,
            'date': tr.transfer_date,
            'title': f'Transfer ← {tr.from_wallet.name}',
            'party_obj': None,
            'invoice_no': f'TRF-{tr.id}',
            'badge_label': 'Transfer',
            'direction_label': 'In (Received)',
            'badge_class': 'badge-transfer',
            'currency': tr_currency,
            'symbol': get_currency_symbol(tr_currency),
            'rate': tr.exchange_rate_used,
            'converted_amount': tr.converted_amount,
            'note': tr.note or '',
            'sign': '+',
            'amount': tr.amount,
            'amount_class': 'text-amount-in',
            'counterparty_wallet': tr.from_wallet,
        })

    entry_filter = (request.GET.get('entry_type') or 'all').strip().lower()
    currency_filter = (request.GET.get('currency') or '').strip().upper()
    search_q = (request.GET.get('q') or '').strip()

    if entry_filter in {'income', 'expense', 'transfer'}:
        statement_entries = [e for e in statement_entries if e['kind'] == entry_filter]
    else:
        entry_filter = 'all'

    if currency_filter:
        statement_entries = [e for e in statement_entries if e['currency'] == currency_filter]

    if search_q:
        q_lower = search_q.lower()
        statement_entries = [
            e for e in statement_entries
            if q_lower in (e['title'] or '').lower()
            or q_lower in (e['note'] or '').lower()
            or q_lower in str(e['invoice_no']).lower()
            or q_lower in (e['currency'] or '').lower()
        ]

    statement_entries.sort(
        key=lambda e: (e['sort_date'], e['sort_ts'], e['sort_id']),
        reverse=True,
    )

    return render(
        request,
        'wallets/wallet_detail.html',
        {
            'active_tab': 'wallets',
            'wallet': wallet,
            'transactions': combined_list,
            'statement_entries': statement_entries,
            'entry_filter': entry_filter,
            'currency_filter': currency_filter,
            'search_q': search_q,
            'total_income': total_income,
            'total_expense': total_expense,
            'incoming_transfer': incoming_transfer,
            'outgoing_transfer': outgoing_transfer,
            'primary_transfer_in': primary_transfer_in,
            'primary_transfer_out': primary_transfer_out,
            'secondary_transfer_in': secondary_transfer_in,
            'secondary_transfer_out': secondary_transfer_out,
            'current_balance': current_balance,
            'transfers_out': transfers_out,
            'transfers_in': transfers_in,
            'primary_code': primary_code,
            'secondary_code': secondary_code,
            'primary_symbol': primary_symbol,
            'secondary_symbol': secondary_symbol,
            'secondary_income': secondary_income,
            'secondary_expense': secondary_expense,
        },
    )


@login_required
def transfer_add(request):
    if request.method == 'POST':
        draft = {
            'transfer_type': (request.POST.get('transfer_type') or 'pp').strip(),
            'send_from': (request.POST.get('send_from') or '').strip(),
            'send_to': (request.POST.get('send_to') or '').strip(),
            'transfer_currency': (request.POST.get('transfer_currency') or '').strip().upper(),
            'exchange_rate': (request.POST.get('exchange_rate') or '').strip(),
            'amount': (request.POST.get('amount') or '').strip(),
            'note': (request.POST.get('note') or '').strip(),
        }

        def fail(msg):
            request.session['transfer_draft'] = draft
            messages.error(request, msg)
            return redirect('wallet_list')

        send_from = get_object_or_404(Wallet, id=draft['send_from'], user=request.user)
        send_to = get_object_or_404(Wallet, id=draft['send_to'], user=request.user)

        try:
            amount = Decimal(draft['amount'] or '0')
        except (InvalidOperation, ValueError, TypeError):
            return fail('Invalid transfer amount.')

        if amount <= 0:
            return fail('Amount must be greater than zero.')

        if send_from == send_to:
            return fail('Source and destination wallet cannot be same.')

        primary_code = (send_from.primary_currency or 'BDT').strip().upper()
        secondary_code = (
            (send_from.secondary_currency or '').strip().upper()
            if send_from.is_dual_currency
            else ''
        )

        requested_currency = draft['transfer_currency'] or primary_code
        allowed_currencies = {primary_code}
        if secondary_code:
            allowed_currencies.add(secondary_code)

        if requested_currency not in allowed_currencies:
            return fail('Selected currency is not enabled for the source wallet.')

        available_balance = send_from.balance_for_currency(requested_currency)
        if amount > available_balance:
            return fail(f'Insufficient {requested_currency} balance.')

        raw_rate = draft['exchange_rate']
        rate_used = None
        converted_amount = None

        if raw_rate:
            try:
                rate_used = Decimal(raw_rate)
                if rate_used <= 0:
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                return fail('Exchange rate must be greater than zero.')

        if rate_used is not None:
            converted_amount = (amount * rate_used).quantize(Decimal('0.01'))

        WalletTransfer.objects.create(
            user=request.user,
            from_wallet=send_from,
            to_wallet=send_to,
            currency=requested_currency,
            amount=amount,
            converted_amount=converted_amount,
            exchange_rate_used=rate_used,
            note=draft['note'],
            transfer_date=date.today(),
        )

        _clear_transfer_draft(request)
        messages.success(request, f'Transfer ({requested_currency}) completed successfully.')
        return redirect('wallet_list')

    return redirect('wallet_list')