"""Hirist scraper (Playwright).

Hirist focuses on tech roles. Listing is mostly public; selectors below are the
primary maintenance surface.
"""
from __future__ import annotations

from app.core.logging import logger
from app.schemas.job import ScrapedJob
from app.scrapers.base import BaseScraper

_SEARCH = "https://www.hirist.tech/search/"


class HiristScraper(BaseScraper):
    source = "hirist"
    requires_login = False

    async def search(
        self, query: str, locations: list[str], max_age_hours: int = 72
    ) -> list[ScrapedJob]:
        out: list[ScrapedJob] = []
        async with self.browser_context() as ctx:
            page = await ctx.new_page()
            slug = query.lower().replace(" ", "-")
            await page.goto(f"{_SEARCH}{slug}-jobs", wait_until="domcontentloaded")
            await self.human_delay()
            cards = await page.query_selector_all("div.job-listing, div.srp-listing")
            for card in cards:
                job = await self._parse_card(card)
                if job:
                    out.append(job)
        return out

    async def _parse_card(self, card) -> ScrapedJob | None:
        try:
            title_el = await card.query_selector("a.job-title, h2 a, h3 a")
            if not title_el:
                return None
            title = (await title_el.inner_text()).strip()
            url = await title_el.get_attribute("href") or ""
            company_el = await card.query_selector(".company, .recruiter-name")
            company = (await company_el.inner_text()).strip() if company_el else ""
            loc_el = await card.query_selector(".location, .loc")
            location = (await loc_el.inner_text()).strip() if loc_el else None
            return ScrapedJob(
                source=self.source,  # type: ignore[arg-type]
                external_id=url.rstrip("/").split("/")[-1] or title,
                url="https://www.hirist.tech" + url if url.startswith("/") else url,
                title=title,
                company=company,
                location=location,
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("[hirist] parse error: {}", exc)
            return None
