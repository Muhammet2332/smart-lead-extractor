"""
main.py
-------
Smart Lead Extractor - the full pipeline:

  1. Reads unstructured raw text (listings, business cards, posts).
  2. Extracts phone numbers/emails/addresses, including obfuscated ones (regex).
  3. Validates and normalizes the data (phone validation, address formatting).
  4. Detects region and category, removes duplicates.
  5. Pushes the result to Google Sheets and Telegram in real time.

Usage:
    python main.py
    python main.py --region "Austin"
    python main.py --category "Real Estate"

A short pause (STEP_DELAY) is inserted after each pipeline stage so the
console output is easier to narrate over when recording a demo video.
"""

import argparse
import re
import time

from extractor.patterns import (
    extract_phone_candidates,
    extract_email_candidates,
    extract_address_candidates,
)
from extractor.validator import validate_phone, validate_email, dedupe_leads
from extractor.geo_filter import detect_region, detect_category, filter_leads, paginate
from integrations.sheets_client import SheetsClient
from integrations.telegram_bot import TelegramNotifier

RAW_FILE = "input/raw_texts.txt"

# Pause (in seconds) after each pipeline stage - gives you room to add
# captions/narration when editing a demo video. Set to 0 to run instantly.
STEP_DELAY = 1


def pause():
    time.sleep(STEP_DELAY)


def split_into_blocks(full_text: str) -> list[str]:
    """Splits the file into individual listings on the '###' separator."""
    blocks = re.split(r"#{3,}.*?#{3,}", full_text)
    return [b.strip() for b in blocks if b.strip()]


def process_block(block: str) -> list[dict]:
    """Extracts and validates all leads found in a single text block."""
    leads = []

    phone_candidates = extract_phone_candidates(block)
    email_candidates = extract_email_candidates(block)
    address_candidates = extract_address_candidates(block)

    address = address_candidates[0] if address_candidates else None

    # Each phone number found in the block becomes its own lead
    # (email/address are shared across the block).
    for raw_phone in phone_candidates:
        phone_result = validate_phone(raw_phone)
        email = email_candidates[0] if email_candidates else None
        email_result = validate_email(email) if email else {"is_valid": False}

        region = detect_region(phone_result["formatted"], block)
        category = detect_category(block)

        leads.append({
            "phone_raw": raw_phone,
            "phone_formatted": phone_result["formatted"],
            "phone_valid": phone_result["is_valid"],
            "email": email,
            "email_valid": email_result["is_valid"],
            "address": address,
            "region": region,
            "category": category,
            "is_valid": phone_result["is_valid"] or email_result["is_valid"],
        })

    # If no phone was found in the block but there's an email, that's a lead too
    if not phone_candidates and email_candidates:
        email = email_candidates[0]
        email_result = validate_email(email)
        leads.append({
            "phone_raw": None,
            "phone_formatted": None,
            "phone_valid": False,
            "email": email,
            "email_valid": email_result["is_valid"],
            "address": address,
            "region": detect_region(None, block),
            "category": detect_category(block),
            "is_valid": email_result["is_valid"],
        })

    return leads


def run_pipeline(region_filter: str = None, category_filter: str = None):
    print("STEP 1/5 - Reading and parsing raw, unstructured listings...")
    with open(RAW_FILE, "r", encoding="utf-8") as f:
        full_text = f.read()

    blocks = split_into_blocks(full_text)

    all_leads = []
    for block in blocks:
        all_leads.extend(process_block(block))

    print(f"  Listings found: {len(blocks)}")
    print(f"  Raw contacts extracted (incl. obfuscated ones): {len(all_leads)}")
    pause()

    print("\nSTEP 2/5 - Deduplicating leads...")
    unique_leads = dedupe_leads(all_leads)
    print(f"  Unique leads after dedup: {len(unique_leads)}")
    pause()

    print("\nSTEP 3/5 - Validating phone numbers and emails (data hygiene)...")
    valid_leads = [l for l in unique_leads if l["is_valid"]]
    invalid_leads = [l for l in unique_leads if not l["is_valid"]]
    print(f"  Valid: {len(valid_leads)}   Flagged / needs review: {len(invalid_leads)}")
    pause()

    filtered = filter_leads(unique_leads, region=region_filter, category=category_filter)
    if region_filter or category_filter:
        print(f"  Applied filter (region={region_filter}, category={category_filter}): "
              f"{len(filtered)} matching leads")
        pause()

    print("\nSTEP 4/5 - Pushing leads to Google Sheets and Telegram in real time...\n")
    sheets = SheetsClient()
    telegram = TelegramNotifier()

    for lead in unique_leads:
        sheets.append_lead(lead)
        if lead["is_valid"]:
            telegram.send_lead_notification(lead)
        pause()

    print("\nSTEP 5/5 - Final report\n")
    print("--- Full leads table ---\n")
    sheets.print_demo_table()
    pause()

    print("\n--- Paginated view (page 1, 3 per page), filter applied ---\n")
    for lead in paginate(filtered, page=1, page_size=3):
        print(f"  {lead['region']:<15} | {lead['category']:<14} | "
              f"{lead['phone_formatted'] or lead['email']}")
    pause()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Smart Lead Extractor")
    parser.add_argument("--region", default=None, help="Filter by region, e.g. 'Austin'")
    parser.add_argument("--category", default=None, help="Filter by category, e.g. 'Real Estate'")
    args = parser.parse_args()

    run_pipeline(region_filter=args.region, category_filter=args.category)
