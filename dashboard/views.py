import json
from collections import defaultdict
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import render
from django.urls import NoReverseMatch, reverse
from django.utils.formats import date_format

from transactions.models import Transaction

# Wallet model থাকলে নিরাপদে ইমপোর্ট (না থাকলে dashboard ভাঙবে না)
try:
    from wallets.models import Wallet
except Exception:
    Wallet = None


def _safe_reverse(name):
    try:
        return reverse(name)
    except NoReverseMatch:
        return None


def get_erp_modules(user):
    """
    ভবিষ্যতের Module Store / Entitlement registry-এর প্রাথমিক হেল্পার।
    Core (Finance/Wallet) সবসময় enabled; বাকিগুলো DB/org entitlement এলে অন হবে।
    """
    return [
        {
            'slug': 'finance',
            'name': 'Finance & Wallet',
            'description': 'Active ledger, wallets, categories, and audit history.',
            'enabled': True,
            'badge': 'Core',
            'url': None,
        },
        {
            'slug': 'sales',
            'name': 'Sales & Inventory',
            'description': 'Invoices, stock movements, and party receivables.',
            'enabled': False,
            'badge': 'Store',
            'url': None,
        },
        {
            'slug': 'hr_attendance',
            'name': 'HR & Attendance',
            'description': 'Employees, shifts, leave requests, and attendance logs.',
            'enabled': False,
            'badge': 'Store',
            'url': None,
        },
        {
            'slug': 'payroll',
            'name': 'Payroll',
            'description': 'Salary sheets, approvals, and wallet disbursements.',
            'enabled': False,
            'badge': 'Store',
            'url': None,
        },
    ]


@login_required
def dashboard_view(request):
    base_qs = (
        Transaction.objects
        .filter(user=request.user, is_deleted=False)
        .select_related('party', 'category', 'wallet')
        .order_by('-transaction_date', '-id')
    )

    income_total = (
        base_qs
        .filter(transaction_type='income')
        .aggregate(total=Sum('amount'))
        .get('total')
        or Decimal('0.00')
    )

    expense_total = (
        base_qs
        .filter(transaction_type='expense')
        .aggregate(total=Sum('amount'))
        .get('total')
        or Decimal('0.00')
    )

    balance = income_total - expense_total
    transaction_count = base_qs.count()
    recent_transactions = base_qs[:10]

    # মাসভিত্তিক Cashflow Chart Data (সর্বশেষ ৬টি মাস) — select_related ছাড়া values()
    monthly_buckets = defaultdict(lambda: {'income': 0.0, 'expense': 0.0})
    chart_rows = (
        Transaction.objects
        .filter(user=request.user, is_deleted=False)
        .values('transaction_date', 'transaction_type', 'amount')
    )
    for row in chart_rows:
        tx_date = row.get('transaction_date')
        if not tx_date:
            continue
        key = tx_date.strftime('%Y-%m')
        label = date_format(tx_date, 'M Y')
        monthly_buckets[key]['label'] = label
        amt = float(row.get('amount') or 0)
        if row.get('transaction_type') == 'income':
            monthly_buckets[key]['income'] += amt
        elif row.get('transaction_type') == 'expense':
            monthly_buckets[key]['expense'] += amt

    sorted_keys = sorted(monthly_buckets.keys())[-6:]
    chart_data = {
        'labels': [monthly_buckets[k].get('label', k) for k in sorted_keys],
        'income': [round(monthly_buckets[k]['income'], 2) for k in sorted_keys],
        'expense': [round(monthly_buckets[k]['expense'], 2) for k in sorted_keys],
    }

    # Wallets
# Wallets (শুধু active wallets ড্যাশবোর্ডে দেখানো ও যোগ করা হবে)
    wallets = []
    active_wallets_count = 0
    wallet_total_balance = Decimal('0.00')
    if Wallet is not None:
        wallets = list(
            Wallet.objects
            .filter(user=request.user, is_active=True)
            .order_by('name')
        )
        active_wallets_count = len(wallets)
        wallet_total_balance = sum(
            (Decimal(str(w.current_balance or 0)) for w in wallets),
            Decimal('0.00'),
        )

    context = {
        'active_tab': 'dashboard',
        'income_total': income_total,
        'expense_total': expense_total,
        'balance': balance,
        'wallet_total_balance': wallet_total_balance,
        'wallets': wallets,
        'active_wallets_count': active_wallets_count,
        'wallet_add_url': _safe_reverse('wallet_add'),
        'recent_transactions': recent_transactions,
        'transaction_count': transaction_count,
        'chart_data_json': json.dumps(chart_data),
        'modules': get_erp_modules(request.user),
    }

    return render(
        request,
        'dashboard/dashboard_home.html',
        context,
    )