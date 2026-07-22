"""
sheets_client.py
----------------
Pushes processed leads into Google Sheets in real time.

Works in two modes:
  - DEMO_MODE = True  -> doesn't send anything anywhere, just prints to the
                         console as if a row had been added to the sheet.
                         Used for presenting the project without handing
                         out real Google credentials.
  - DEMO_MODE = False -> real integration via gspread.
                         Requires credentials.json (service account) and
                         SPREADSHEET_ID, passed to the constructor.

To connect the real thing:
    pip install gspread google-auth
    1) Create a service account in Google Cloud Console, enable Sheets API
    2) Download credentials.json
    3) Share the target spreadsheet with the service account's email
"""

from datetime import datetime

DEMO_MODE = True

if not DEMO_MODE:
    import gspread
    from google.oauth2.service_account import Credentials


class SheetsClient:
    HEADERS = ["Timestamp", "Phone", "Email", "Address", "Region", "Category", "Status"]

    def __init__(self, credentials_path: str = "credentials.json",
                 spreadsheet_id: str = "", worksheet_name: str = "Leads"):
        self.demo_mode = DEMO_MODE
        if not self.demo_mode:
            scopes = ["https://www.googleapis.com/auth/spreadsheets"]
            creds = Credentials.from_service_account_file(credentials_path, scopes=scopes)
            client = gspread.authorize(creds)
            self.sheet = client.open_by_key(spreadsheet_id).worksheet(worksheet_name)
            existing = self.sheet.get_all_values()
            if not existing:
                self.sheet.append_row(self.HEADERS)
        else:
            self._demo_rows = [self.HEADERS]

    def append_lead(self, lead: dict):
        row = [
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            lead.get("phone_formatted") or "",
            lead.get("email") or "",
            lead.get("address") or "",
            lead.get("region") or "",
            lead.get("category") or "",
            "Valid" if lead.get("is_valid") else "Needs review",
        ]
        if self.demo_mode:
            self._demo_rows.append(row)
            print(f"[Google Sheets DEMO] Row added: {row}")
        else:
            self.sheet.append_row(row)

    def print_demo_table(self):
        """Prints the whole 'sheet' - handy for a screenshot / video."""
        widths = [max(len(str(r[i])) for r in self._demo_rows) for i in range(len(self.HEADERS))]
        for row in self._demo_rows:
            line = " | ".join(str(cell).ljust(widths[i]) for i, cell in enumerate(row))
            print(line)
