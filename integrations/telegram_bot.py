"""
telegram_bot.py
---------------
Real-time new-lead notifications via the Telegram Bot API.

DEMO_MODE = True  -> prints the notification to the console instead of
                     actually sending it
DEMO_MODE = False -> real delivery via the Bot API (plain requests, no SDK)

To connect the real thing:
    1) Create a bot via @BotFather, get a BOT_TOKEN
    2) Get a chat_id (message the bot, then call getUpdates)
    3) pip install requests
"""

DEMO_MODE = True

if not DEMO_MODE:
    import requests


class TelegramNotifier:
    def __init__(self, bot_token: str = "", chat_id: str = ""):
        self.demo_mode = DEMO_MODE
        self.bot_token = bot_token
        self.chat_id = chat_id

    def _build_message(self, lead: dict) -> str:
        status = "Valid" if lead.get("is_valid") else "Needs review"
        return (
            "New lead found!\n"
            f"Phone: {lead.get('phone_formatted') or '-'}\n"
            f"Email: {lead.get('email') or '-'}\n"
            f"Address: {lead.get('address') or '-'}\n"
            f"Region: {lead.get('region') or '-'}\n"
            f"Category: {lead.get('category') or '-'}\n"
            f"Status: {status}"
        )

    def send_lead_notification(self, lead: dict):
        message = self._build_message(lead)
        if self.demo_mode:
            print(f"[Telegram DEMO] Message sent to bot:\n{message}\n{'-' * 40}")
        else:
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            requests.post(url, data={"chat_id": self.chat_id, "text": message})
