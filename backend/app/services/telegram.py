"""Telegram notification service for high-match job alerts."""
from __future__ import annotations

import httpx

from app.core.config import settings
from app.core.logging import logger


def _enabled() -> bool:
    return bool(settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID)


def send_message(text: str, *, reply_markup: dict | None = None) -> bool:
    if not _enabled():
        logger.warning("Telegram not configured; skipping notification")
        return False
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload: dict = {
        "chat_id": settings.TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        resp = httpx.post(url, json=payload, timeout=15)
        resp.raise_for_status()
        return True
    except httpx.HTTPError as exc:
        logger.error("Telegram send failed: {}", exc)
        return False


def notify_job_match(job, apply_url: str) -> bool:
    """Send a formatted high-match job alert with a one-click apply button."""
    score = job.match_score or 0
    skills = ", ".join((job.skills or [])[:8])
    text = (
        f"🚀 <b>New {score:.0f}% match</b>\n\n"
        f"<b>{job.title}</b>\n"
        f"🏢 {job.company}\n"
        f"📍 {job.location or 'N/A'}\n"
        f"🔗 <a href=\"{job.url}\">View posting</a>\n"
        f"🧩 {skills}\n\n"
        f"👉 <a href=\"{apply_url}\">One-click apply in P_App</a>"
    )
    markup = {
        "inline_keyboard": [
            [
                {"text": "🔗 View Job", "url": job.url},
                {"text": "✅ Apply", "url": apply_url},
            ]
        ]
    }
    return send_message(text, reply_markup=markup)
