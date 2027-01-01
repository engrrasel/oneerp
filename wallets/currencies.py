from functools import lru_cache
import json
from pathlib import Path

POPULAR_CODES = ['BDT', 'USD', 'EUR', 'GBP', 'SAR', 'AED', 'INR', 'CAD', 'AUD', 'SGD']

FALLBACK_CURRENCIES = [
    {'code': 'BDT', 'name': 'Bangladeshi Taka', 'symbol': '৳'},
    {'code': 'USD', 'name': 'US Dollar', 'symbol': '$'},
    {'code': 'EUR', 'name': 'Euro', 'symbol': '€'},
    {'code': 'GBP', 'name': 'British Pound Sterling', 'symbol': '£'},
    {'code': 'SAR', 'name': 'Saudi Riyal', 'symbol': '﷼'},
    {'code': 'AED', 'name': 'UAE Dirham', 'symbol': 'AED'},
    {'code': 'INR', 'name': 'Indian Rupee', 'symbol': '₹'},
    {'code': 'CAD', 'name': 'Canadian Dollar', 'symbol': 'C$'},
    {'code': 'AUD', 'name': 'Australian Dollar', 'symbol': 'A$'},
    {'code': 'SGD', 'name': 'Singapore Dollar', 'symbol': 'S$'},
]

DATA_FILE = Path(__file__).resolve().parent / 'data' / 'iso4217_currencies.json'


@lru_cache(maxsize=1)
def get_world_currencies():
    raw = json.loads(DATA_FILE.read_text(encoding='utf-8')) if DATA_FILE.exists() else FALLBACK_CURRENCIES
    cleaned = []
    seen = set()
    for item in raw:
        code = (item.get('code') or '').strip().upper()
        if len(code) != 3 or not code.isalpha() or code in seen:
            continue
        seen.add(code)
        cleaned.append({
            'code': code,
            'name': (item.get('name') or code).strip(),
            'symbol': (item.get('symbol') or code).strip(),
        })
    return sorted(cleaned, key=lambda x: x['code'])


def get_currency_context():
    all_currencies = get_world_currencies()
    by_code = {c['code']: c for c in all_currencies}

    popular = [by_code[code] for code in POPULAR_CODES if code in by_code]
    others = [c for c in all_currencies if c['code'] not in POPULAR_CODES]

    return {
        'popular_currencies': popular,
        'other_currencies': others,
        'valid_currency_codes': set(by_code.keys()),
    }

def get_currency_symbol(code, custom_symbol=''):
    custom = (custom_symbol or '').strip()
    if custom:
        return custom
    normalized = (code or '').strip().upper()
    if not normalized:
        return ''
    for item in get_world_currencies():
        if item['code'] == normalized:
            return item['symbol']
    return normalized