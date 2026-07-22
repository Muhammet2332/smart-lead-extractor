"""
patterns.py
-----------
Extracts "raw" contact candidates (phone / email / address) from
unstructured text, including obfuscated (masked) variants.

Obfuscation tricks handled here:
  - look-alike letters instead of digits: O/o -> 0, I/l/i -> 1, Z -> 2,
    S -> 5, B -> 8
  - "spread out" phone numbers with * . - and spaces in random places
  - email written as [at] / (at) / " at " and [dot] / (dot) / " dot "
  - phone numbers spelled out in words ("two one two five five five...")
"""

import re

# --- Look-alike letter -> digit map ----------------------------------------
LETTER_TO_DIGIT = {
    "O": "0", "o": "0",
    "I": "1", "l": "1", "i": "1",
    "Z": "2", "z": "2",
    "S": "5", "s": "5",
    "B": "8",
}

# --- Spelled-out digits (people read phone numbers digit by digit) --------
WORD_TO_DIGIT = {
    "zero": "0", "oh": "0",
    "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9",
}

# Characters that might be used to hide @ and .
AT_ALIASES = [r"\[at\]", r"\(at\)", r"\s+at\s+", r"@"]
DOT_ALIASES = [r"\[dot\]", r"\(dot\)", r"\s+dot\s+", r"\."]

AT_PATTERN = "(?:" + "|".join(AT_ALIASES) + ")"
DOT_PATTERN = "(?:" + "|".join(DOT_ALIASES) + ")"

# Phone candidate: a run of digits/look-alike letters/brackets/dashes,
# at least 7 significant characters long.
PHONE_CANDIDATE_RE = re.compile(
    r"(?:\+?\d[\dOoIlZzSsB\s().\-*]{6,}\d)"
)

EMAIL_OBFUSCATED_RE = re.compile(
    r"[a-zA-Z0-9_.+-]+" + AT_PATTERN + r"[a-zA-Z0-9-]+" + DOT_PATTERN + r"[a-zA-Z0-9-]+"
)

# US-style street address: house number + street name + suffix,
# optionally followed by city and/or state abbreviation.
STREET_SUFFIX = (
    r"(?:St(?:reet)?|Ave(?:nue)?|Blvd|Boulevard|Rd|Road|Dr(?:ive)?|"
    r"Ln|Lane|Way|Ct|Court)"
)
US_STATE = r"[A-Z]{2}"

ADDRESS_RE = re.compile(
    rf"(?P<house>\d{{1,6}})\s+(?P<street>[A-Za-z][A-Za-z\s]{{2,30}}?\s+{STREET_SUFFIX})\.?"
    rf"(?:,?\s*(?P<city>[A-Za-z][A-Za-z\s]{{2,25}}?))?"
    rf"(?:,?\s*(?P<state>{US_STATE}))?"
    r"(?=[,.\n]|$)",
)

WORD_NUMBER_RE = re.compile(
    r"\b(?:" + "|".join(sorted(WORD_TO_DIGIT, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)


def deobfuscate_digits(raw: str) -> str:
    """Replaces look-alike letters with digits inside a phone-candidate string."""
    return "".join(LETTER_TO_DIGIT.get(ch, ch) for ch in raw)


def words_to_phone(text_line: str) -> str | None:
    """
    Tries to assemble a phone number from text spelled out in words,
    e.g. "three one two five five five zero one seven three".
    Returns a digit string, or None if there aren't enough number-words
    to form a phone number (fewer than 10 digits after concatenation).
    """
    matches = WORD_NUMBER_RE.findall(text_line.lower())
    if len(matches) < 7:
        return None
    digits = "".join(WORD_TO_DIGIT[m] for m in matches)
    return digits if len(digits) >= 10 else None


def extract_phone_candidates(text: str) -> list[str]:
    """Returns a list of 'raw' phone candidates (before validation)."""
    candidates = []

    # 1. Explicit digit runs (including look-alike-letter obfuscation)
    for match in PHONE_CANDIDATE_RE.finditer(text):
        cleaned = deobfuscate_digits(match.group())
        digits_only = re.sub(r"\D", "", cleaned)
        if len(digits_only) >= 10:
            candidates.append(digits_only)

    # 2. Phone numbers spelled out in words - checked line by line
    for line in text.splitlines():
        word_phone = words_to_phone(line)
        if word_phone:
            candidates.append(word_phone)

    return candidates


def extract_email_candidates(text: str) -> list[str]:
    """Returns a list of email candidates, including obfuscated variants."""
    found = []
    for match in EMAIL_OBFUSCATED_RE.finditer(text):
        raw = match.group()
        clean = re.sub(AT_PATTERN, "@", raw)
        clean = re.sub(DOT_PATTERN, ".", clean)
        clean = clean.replace(" ", "")
        found.append(clean)
    return found


def extract_address_candidates(text: str) -> list[str]:
    """Returns a list of found addresses, normalized to 'House Street, City, ST'."""
    results = []
    for match in ADDRESS_RE.finditer(text):
        house = match.group("house").strip()
        street = re.sub(r"\s+", " ", match.group("street")).strip().title()
        city = (match.group("city") or "").strip().title()
        state = (match.group("state") or "").strip().upper()
        parts = [f"{house} {street}"]
        if city:
            parts.append(city)
        if state:
            parts.append(state)
        results.append(", ".join(parts))
    return results
