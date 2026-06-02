"""Naukri scraper.

Naukri exposes a JSON search API used by its SPA. It requires a couple of
app-id headers but no login for listing. Endpoints/headers drift periodically —
this is the main maintenance surface.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx

from app.core.logging import logger
from app.schemas.job import ScrapedJob
from app.scrapers.base import USER_AGENT, BaseScraper

_API = "https://www.naukri.com/jobapi/v3/search"
_HEADERS = {
    "appid": "109",
    "systemid": "Naukri",
    "User-Agent": USER_AGENT,
    "Accept": "application/json",
}


class NaukriScraper(BaseScraper):
    source = "naukri"
    requires_login = False

    async def search(
        self, query: str, locations: list[str], max_age_hours: int = 72
    ) -> list[ScrapedJob]:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
        params = {
            "noOfResults": "50",
            "urlType": "search_by_keyword",
            "searchType": "adv",
            "keyword": query,
            "location": ",".join(locations),
            "experience": "5",
            "sort": "f",  # freshness
        }
        out: list[ScrapedJob] = []
        async with httpx.AsyncClient(timeout=25, headers=_HEADERS) as client:
            resp = await client.get(_API, params=params)
            if resp.status_code != 200:
                logger.warning("[naukri] HTTP {}", resp.status_code)
                return out
            data = resp.json()
        for jd in data.get("jobDetails", []):
            posted = _parse_posted(jd.get("footerPlaceholderLabel") or jd.get("createdDate"))
            if posted and posted < cutoff:
                continue
            placeholders = {p.get("type"): p.get("label") for p in jd.get("placeholders", [])}
            out.append(
                ScrapedJob(
                    source=self.source,  # type: ignore[arg-type]
                    external_id=str(jd.get("jobId")),
                    url="https://www.naukri.com" + jd.get("jdURL", ""),
                    title=jd.get("title", ""),
                    company=jd.get("companyName", ""),
                    location=placeholders.get("location"),
                    description=jd.get("jobDescription") or "",
                    skills=[t.get("title") for t in jd.get("tagsAndSkills", "").split(",") if t]
                    if isinstance(jd.get("tagsAndSkills"), str)
                    else [],
                    posted_at=posted,
                )
            )
        return out


def _parse_posted(label: str | None) -> datetime | None:
    if not label:
        return None
    label = label.lower()
    now = datetime.now(timezone.utc)
    if "just now" in label or "today" in label or "few hours" in label:
        return now
    if "day" in label:
        try:
            days = int("".join(filter(str.isdigit, label)) or 0)
            return now - timedelta(days=days)
        except ValueError:
            return now
    return None
