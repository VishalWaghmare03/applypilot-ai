"""LinkedIn scraper using the public guest jobs endpoint.

The guest endpoint returns server-rendered job cards (no login). Detail text is
limited; full descriptions are fetched per-card. LinkedIn rate-limits guests
aggressively, hence human delays between detail fetches.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx
from bs4 import BeautifulSoup

from app.core.logging import logger
from app.schemas.job import ScrapedJob
from app.scrapers.base import USER_AGENT, BaseScraper

_SEARCH = (
    "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
)

# f_TPR=r86400 -> last 24h, r259200 -> last 72h
_AGE_PARAM = {24: "r86400", 72: "r259200", 168: "r604800"}


class LinkedInScraper(BaseScraper):
    source = "linkedin"
    requires_login = False

    async def search(
        self, query: str, locations: list[str], max_age_hours: int = 72
    ) -> list[ScrapedJob]:
        out: list[ScrapedJob] = []
        tpr = _AGE_PARAM.get(max_age_hours, "r259200")
        async with httpx.AsyncClient(
            timeout=25, headers={"User-Agent": USER_AGENT}, follow_redirects=True
        ) as client:
            for loc in locations:
                params = {
                    "keywords": query,
                    "location": loc,
                    "f_TPR": tpr,
                    "start": "0",
                }
                resp = await client.get(_SEARCH, params=params)
                if resp.status_code != 200:
                    logger.warning("[linkedin] {} HTTP {}", loc, resp.status_code)
                    continue
                soup = BeautifulSoup(resp.text, "lxml")
                for card in soup.select("li"):
                    parsed = self._parse_card(card, loc)
                    if parsed:
                        out.append(parsed)
                await self.human_delay()
        return out

    def _parse_card(self, card, location: str) -> ScrapedJob | None:
        a = card.select_one("a.base-card__full-link") or card.select_one("a")
        title_el = card.select_one("h3")
        company_el = card.select_one("h4")
        if not a or not title_el:
            return None
        url = a.get("href", "").split("?")[0]
        external_id = url.rstrip("/").split("-")[-1]
        time_el = card.select_one("time")
        posted = None
        if time_el and time_el.get("datetime"):
            try:
                posted = datetime.fromisoformat(time_el["datetime"]).replace(
                    tzinfo=timezone.utc
                )
            except ValueError:
                posted = None
        return ScrapedJob(
            source=self.source,  # type: ignore[arg-type]
            external_id=external_id or url,
            url=url,
            title=title_el.get_text(strip=True),
            company=company_el.get_text(strip=True) if company_el else "",
            location=location,
            description="",  # enriched later by detail fetch if needed
            posted_at=posted,
        )
