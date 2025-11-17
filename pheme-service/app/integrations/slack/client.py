"""
Slack client singleton
"""
from slack_sdk import WebClient
from app.core.config import settings


_slack_client = None


def get_slack_client() -> WebClient:
    """Get or create Slack client singleton"""
    global _slack_client
    if _slack_client is None:
        _slack_client = WebClient(token=settings.SLACK_BOT_TOKEN)
    return _slack_client