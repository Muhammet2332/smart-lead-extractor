"""
geo_filter.py
-------------
Region detection based on phone area code / mentioned city, and category
detection based on keywords in the listing text. Used for filtering and
paginated output of leads in reports / Google Sheets.
"""

# US phone area code -> region (simplified map for demo purposes)
PHONE_CODE_TO_REGION = {
    "212": "New York", "646": "New York", "332": "New York",
    "323": "Los Angeles", "213": "Los Angeles", "310": "Los Angeles",
    "312": "Chicago", "773": "Chicago",
    "512": "Austin",
    "305": "Miami", "786": "Miami",
}

CITY_KEYWORDS = {
    "New York": ["new york", "manhattan", "broadway"],
    "Los Angeles": ["los angeles", "sunset boulevard", "hollywood"],
    "Chicago": ["chicago", "oak avenue"],
    "Austin": ["austin", "congress avenue"],
    "Miami": ["miami"],
}

CATEGORY_KEYWORDS = {
    "Home Services": ["renovation", "remodeling", "cleaning", "tutor", "contractor"],
    "Real Estate": ["condo", "house", "rent", "for sale", "property", "backyard"],
    "Automotive": ["car", "vehicle", "mileage", "auto"],
}


def detect_region(phone_e164: str | None, text_block: str) -> str:
    """Detects region first by phone area code, then by keywords in the text."""
    if phone_e164:
        digits = phone_e164.lstrip("+")
        if digits.startswith("1") and len(digits) == 11:
            area_code = digits[1:4]
            if area_code in PHONE_CODE_TO_REGION:
                return PHONE_CODE_TO_REGION[area_code]

    lower_text = text_block.lower()
    for city, keywords in CITY_KEYWORDS.items():
        if any(kw in lower_text for kw in keywords):
            return city
    return "Unknown"


def detect_category(text_block: str) -> str:
    """Detects listing category based on keywords."""
    lower_text = text_block.lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in lower_text for kw in keywords):
            return category
    return "Other"


def filter_leads(leads: list[dict], region: str | None = None,
                  category: str | None = None) -> list[dict]:
    """Filters the lead list by region and/or category (geo-pagination)."""
    result = leads
    if region:
        result = [l for l in result if l.get("region") == region]
    if category:
        result = [l for l in result if l.get("category") == category]
    return result


def paginate(leads: list[dict], page: int = 1, page_size: int = 3) -> list[dict]:
    """Simple pagination over the filtered lead list."""
    start = (page - 1) * page_size
    return leads[start:start + page_size]
