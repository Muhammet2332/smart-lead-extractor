"""
validator.py
------------
Data hygiene: normalizing phone numbers to a standard format (E.164)
with validity checks via the `phonenumbers` library (Google libphonenumber),
basic email validation, and lead deduplication.
"""

import re

try:
    # Recommended for production: pip install phonenumbers
    # (Google libphonenumber) - validates numbers for ANY country using
    # real carrier ranges, not just "is it 10-11 digits".
    import phonenumbers
    from phonenumbers import NumberParseException
    _HAS_PHONENUMBERS = True
except ImportError:
    _HAS_PHONENUMBERS = False


def _validate_phone_fallback(raw_digits: str) -> dict:
    """
    Lightweight validator with no external dependencies - used when the
    `phonenumbers` library isn't installed. Covers US/Canada numbers
    (NANP - North American Numbering Plan):
      - 10 national digits: [area code][exchange code][subscriber number]
      - area code's first digit can't be 0 or 1
      - exchange code's first digit can't be 0 or 1
    """
    digits = re.sub(r"\D", "", raw_digits)

    if digits.startswith("1") and len(digits) == 11:
        national = digits[1:]
    elif len(digits) == 10:
        national = digits
        digits = "1" + digits
    else:
        return {"input": raw_digits, "formatted": None, "is_valid": False, "region": None}

    is_valid = (
        len(national) == 10
        and national[0] not in "01"
        and national[3] not in "01"
    )
    formatted = f"+{digits}" if is_valid else None
    return {
        "input": raw_digits,
        "formatted": formatted,
        "is_valid": is_valid,
        "region": "US" if is_valid else None,
    }


def validate_phone(raw_digits: str, default_region: str = "US") -> dict:
    """
    Attempts to parse and validate a phone number.
    Returns a dict:
        {
          "input": original digit string,
          "formatted": number in +1XXXXXXXXXX format, or None,
          "is_valid": bool,
          "region": detected region code, or None,
        }

    If the `phonenumbers` library is installed, it's used (works for any
    country). Otherwise, a built-in NANP (US/Canada) fallback is used.
    """
    if not _HAS_PHONENUMBERS:
        return _validate_phone_fallback(raw_digits)

    candidate = raw_digits
    if not candidate.startswith("+"):
        if candidate.startswith("1") and len(candidate) == 11:
            candidate = "+" + candidate
        else:
            candidate = "+1" + candidate

    try:
        parsed = phonenumbers.parse(candidate, default_region)
        is_valid = phonenumbers.is_valid_number(parsed)
        formatted = phonenumbers.format_number(
            parsed, phonenumbers.PhoneNumberFormat.E164
        ) if is_valid else None
        region = phonenumbers.region_code_for_number(parsed) if is_valid else None
        return {
            "input": raw_digits,
            "formatted": formatted,
            "is_valid": is_valid,
            "region": region,
        }
    except NumberParseException:
        return {
            "input": raw_digits,
            "formatted": None,
            "is_valid": False,
            "region": None,
        }


EMAIL_STRICT_RE = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9.-]+$")


def validate_email(email: str) -> dict:
    """Simple but strict email format check after de-obfuscation."""
    is_valid = bool(EMAIL_STRICT_RE.match(email))
    return {"input": email, "is_valid": is_valid}


def dedupe_leads(leads: list[dict]) -> list[dict]:
    """
    Removes duplicate leads by normalized phone number (priority),
    or by email if no phone number is present.
    """
    seen = set()
    unique = []
    for lead in leads:
        key = lead.get("phone_formatted") or lead.get("email") or id(lead)
        if key in seen:
            continue
        seen.add(key)
        unique.append(lead)
    return unique
