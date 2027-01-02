import re


def normalize_bd_phone(raw_phone: str) -> str:
    """Normalize BD phone numbers to canonical 11-digit 01XXXXXXXXX format."""
    if not raw_phone:
        return ''

    digits = re.sub(r'\D+', '', str(raw_phone))
    if not digits:
        return ''

    if digits.startswith('880') and len(digits) == 13:
        return '0' + digits[3:]
    if len(digits) == 10 and digits.startswith('1'):
        return '0' + digits
    return digits


def phone_lookup_candidates(raw_phone: str) -> list[str]:
    """Return possible stored representations for backward-compatible lookup."""
    stripped = (raw_phone or '').strip()
    norm = normalize_bd_phone(stripped)
    if not norm:
        return []

    candidates = {stripped, norm}
    if norm.startswith('0') and len(norm) == 11:
        rest = norm[1:]
        candidates.update({
            f'+880{rest}',
            f'880{rest}',
        })
    return [c for c in candidates if c]