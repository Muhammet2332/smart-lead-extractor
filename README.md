# Smart Lead Extractor

An automated pipeline that extracts and cleans leads from unstructured text
(listings, business cards, posts copied from anywhere), delivering the
result into Google Sheets and Telegram in real time.

## What this project demonstrates

| Requirement | Implementation |
|---|---|
| **Unstructured data extraction** | `extractor/patterns.py` - regex extraction of phone numbers/emails/addresses, including obfuscated variants: look-alike letters instead of digits (`5S5` -> `555`), separators like `*`/`.`, `[at]`/`(at)`/`[dot]`, phone numbers spelled out in words |
| **REST API integration** | `integrations/sheets_client.py` (Google Sheets API) and `integrations/telegram_bot.py` (Telegram Bot API) - new leads land in the spreadsheet and the chat in real time |
| **Geo-pagination / filtering** | `extractor/geo_filter.py` - region detection from phone area code and from text, category tagging by keyword, filtering and paginated output |
| **Data hygiene / validation** | `extractor/validator.py` - phone number validity checks (Google `phonenumbers`, NANP fallback), email validation, address normalization, duplicate-lead removal |

## Quick start (demo mode, no real API keys needed)

By default the project runs in **DEMO_MODE** - the integrations print to
the console what they *would* have sent to a real Google Sheet / Telegram
chat. This lets you run and showcase the whole pipeline without handing
out sensitive API keys.

```bash
pip install -r requirements.txt   # optional: enables precise validation via phonenumbers
python main.py
```

Filtering by region / category (geo-pagination):

```bash
python main.py --region "Austin"
python main.py --category "Real Estate"
```

> If the `phonenumbers` library isn't installed, the script automatically
> falls back to a built-in NANP (US/Canada) validator - the project runs
> either way.

A 1-second pause is inserted after each pipeline stage (parsing, dedup,
validation, each lead being pushed, final report) - this is meant to give
you breathing room to add captions or voice-over when recording a demo
video. It's controlled by the `STEP_DELAY` constant at the top of
`main.py` and can be set to `0` for instant, non-demo runs.

## Connecting the real APIs (for a production version)

**Google Sheets:**
1. Create a service account in Google Cloud Console, enable the Sheets API.
2. Download `credentials.json`.
3. Share the target spreadsheet with the service account's email.
4. In `integrations/sheets_client.py`, set `DEMO_MODE = False`.

**Telegram:**
1. Create a bot via `@BotFather`, get a `BOT_TOKEN`.
2. Get a `chat_id` (message the bot, then call `getUpdates`).
3. In `integrations/telegram_bot.py`, set `DEMO_MODE = False`.

## Project structure

```
smart-lead-extractor/
├── input/raw_texts.txt          # sample "messy" listings for the demo
├── extractor/
│   ├── patterns.py              # regex + contact de-obfuscation
│   ├── validator.py             # phone/email validation, deduplication
│   └── geo_filter.py            # region, category, filtering, pagination
├── integrations/
│   ├── sheets_client.py         # Google Sheets API (with demo mode)
│   └── telegram_bot.py          # Telegram Bot API (with demo mode)
├── main.py                      # pipeline orchestration
├── requirements.txt
└── README.md
```

## Demo video script (1-2 minutes)

1. **(0:00-0:10)** Open `input/raw_texts.txt` - point out 2-3 obfuscated
   contacts: `(2I2) 5S5-0I98`, `mike.contractor [at] gmail [dot] com`,
   a phone number spelled out in words.
2. **(0:10-0:30)** Run `python main.py` - the terminal walks through each
   stage with a short pause after every one: listings parsed, contacts
   extracted, duplicates removed, `4 Valid / 2 Needs review` after
   validation.
3. **(0:30-0:55)** Watch the push log - each lead lands in Google Sheets
   and triggers a Telegram notification, one at a time (thanks to the
   built-in 1-second delay).
4. **(0:55-1:15)** Show the final table: Phone / Email / Address / Region /
   Category / Status columns - point out that flagged rows are marked
   "Needs review" instead of silently being added as valid data.
5. **(1:15-1:30)** Run `python main.py --region "Austin"` - show the
   filter instantly narrowing down the results.
6. **(1:30-1:45)** Closing line: "A fully automated pipeline from raw,
   messy text to a clean, ready-to-use CRM sheet - no manual steps."

## Possible extensions for a real client project

- Connect directly to a data source (scraping a marketplace/website via
  `requests`/`BeautifulSoup`/`Selenium`) instead of a static text file.
- A web UI (Flask/FastAPI) for uploading text and viewing stats.
- A broader area-code/city dictionary for geo-detection.
- A task queue (Celery/RQ) for processing large volumes in the background.
