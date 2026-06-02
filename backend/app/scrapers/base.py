"""Base scraper with Playwright lifecycle and human-like behavior helpers.

Design notes
------------
* Each portal subclass implements `search(query, locations, max_age_hours)` and
  yields normalized `ScrapedJob` objects.
* Anti-ban hygiene: randomized delays, realistic user-agent, optional stored
  login session via credentials. Scrapers fail soft — a portal that errors out
  logs and returns an empty list rather than crashing the whole discovery run.
* These selectors WILL drift as portals change their markup; treat each
  subclass's selectors as the primary maintenance surface.
"""
from __future__ import annotations

import asyncio
import random
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.logging import logger
from app.schemas.job import ScrapedJob

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


class BaseScraper(ABC):
    #: Portal key, e.g. "naukri".
    source: str = "base"
    #: Whether the portal requires a logged-in session to list jobs.
    requires_login: bool = False

    def __init__(self, credentials: dict | None = None):
        self.credentials = credentials or {}

    # -- human-like behavior ---------------------------------------------------

    async def human_delay(self) -> None:
        ms = random.randint(settings.HUMAN_DELAY_MIN_MS, settings.HUMAN_DELAY_MAX_MS)
        await asyncio.sleep(ms / 1000)

    async def human_type(self, locator, text: str) -> None:
        for ch in text:
            await locator.type(ch, delay=random.randint(40, 140))

    # -- playwright lifecycle --------------------------------------------------

    @asynccontextmanager
    async def browser_context(self):
        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=settings.PLAYWRIGHT_HEADLESS)
            context = await browser.new_context(
                user_agent=USER_AGENT,
                viewport={"width": 1366, "height": 768},
                locale="en-IN",
            )
            # Light stealth: hide webdriver flag.
            await context.add_init_script(
                "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"
            )
            try:
                yield context
            finally:
                await context.close()
                await browser.close()

    async def detect_captcha(self, page) -> bool:
        """Heuristic captcha detection; subclasses may override."""
        content = (await page.content()).lower()
        markers = ["captcha", "verify you are human", "recaptcha", "unusual traffic"]
        if any(m in content for m in markers):
            logger.warning("[{}] captcha/anti-bot detected", self.source)
            return True
        return False

    # -- contract --------------------------------------------------------------

    @abstractmethod
    async def search(
        self,
        query: str,
        locations: list[str],
        max_age_hours: int = 72,
    ) -> list[ScrapedJob]:
        """Return normalized jobs matching the query/locations within max_age_hours."""
        raise NotImplementedError

    async def safe_search(
        self, query: str, locations: list[str], max_age_hours: int = 72
    ) -> list[ScrapedJob]:
        """Wrapper that never raises; logs and returns [] on failure."""
        try:
            jobs = await self.search(query, locations, max_age_hours)
            logger.info("[{}] '{}' -> {} jobs", self.source, query, len(jobs))
            return jobs
        except Exception as exc:  # noqa: BLE001 - fail soft per portal
            logger.exception("[{}] search failed: {}", self.source, exc)
            return []
