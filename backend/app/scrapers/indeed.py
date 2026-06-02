"""Indeed scraper (Playwright).

Indeed (indeed.com / in.indeed.com) is heavily protected by Cloudflare and
shows captchas to datacenter IPs. This Playwright implementation parses the
result cards when reachable and fails soft otherwise. For reliable Indeed
access in production, route through a residential proxy or the official
Indeed Publisher API / the Indeed MCP connector.
"""
from __future__ import annotations

from urllib.parse import urlencode

from app.core.logging import logger
from app.schemas.job import ScrapedJob
from app.scrapers.base import BaseScraper

_BASE = "https://in.indeed.com/jobs"
_FROMAGE = {24: 1, 72: 3, 168: 7}


class IndeedScraper(BaseScraper):
    source = "indeed"
    requires_login = False

    async def search(
        self, query: str, locations: list[str], max_age_hours: int = 72
    ) -> list[ScrapedJob]:
        out: list[ScrapedJob] = []
        fromage = _FROMAGE.get(max_age_hours, 3)
        async with self.browser_context() as ctx:
            page = await ctx.new_page()
            for loc in locations:
                qs = urlencode({"q": query, "l": loc, "fromage": fromage, "sort": "date"})
                await page.goto(f"{_BASE}?{qs}", wait_until="domcontentloaded")
                await self.human_delay()
                if await self.detect_captcha(page):
                    break
                cards = await page.query_selector_all("div.job_seen_beacon")
                for card in cards:
                    job = await self._parse_card(card, loc)
                    if job:
                        out.append(job)
        return out

    async def _parse_card(self, card, location: str) -> ScrapedJob | None:
        try:
            title_el = await card.query_selector("h2.jobTitle a")
            if not title_el:
                return None
            jk = await title_el.get_attribute("data-jk") or await title_el.get_attribute("id")
            title = (await title_el.inner_text()).strip()
            company_el = await card.query_selector('[data-testid="company-name"]')
            company = (await company_el.inner_text()).strip() if company_el else ""
            snippet_el = await card.query_selector("div.job-snippet")
            snippet = (await snippet_el.inner_text()).strip() if snippet_el else ""
            return ScrapedJob(
                source=self.source,  # type: ignore[arg-type]
                external_id=jk or title,
                url=f"https://in.indeed.com/viewjob?jk={jk}" if jk else _BASE,
                title=title,
                company=company,
                location=location,
                description=snippet,
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("[indeed] card parse error: {}", exc)
            return None
