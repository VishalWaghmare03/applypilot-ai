"""Wellfound (AngelList Talent) scraper (Playwright).

Wellfound is a React SPA behind Cloudflare and often requires login for full
listings. This implementation parses public role cards where reachable and
fails soft otherwise.
"""
from __future__ import annotations

from app.core.logging import logger
from app.schemas.job import ScrapedJob
from app.scrapers.base import BaseScraper

_SEARCH = "https://wellfound.com/role/r/{slug}"


class WellfoundScraper(BaseScraper):
    source = "wellfound"
    requires_login = False

    async def search(
        self, query: str, locations: list[str], max_age_hours: int = 72
    ) -> list[ScrapedJob]:
        out: list[ScrapedJob] = []
        slug = query.lower().replace(" ", "-")
        async with self.browser_context() as ctx:
            page = await ctx.new_page()
            await page.goto(_SEARCH.format(slug=slug), wait_until="domcontentloaded")
            await self.human_delay()
            if await self.detect_captcha(page):
                return out
            cards = await page.query_selector_all('div[data-test="JobSearchResults"] div[data-test="StartupResult"]')
            for card in cards:
                job = await self._parse_card(card)
                if job:
                    out.append(job)
        return out

    async def _parse_card(self, card) -> ScrapedJob | None:
        try:
            company_el = await card.query_selector('h2, [data-test="startup-link"]')
            company = (await company_el.inner_text()).strip() if company_el else ""
            role_el = await card.query_selector('a[href*="/jobs/"]')
            if not role_el:
                return None
            title = (await role_el.inner_text()).strip()
            url = await role_el.get_attribute("href") or ""
            return ScrapedJob(
                source=self.source,  # type: ignore[arg-type]
                external_id=url.rstrip("/").split("/")[-1] or title,
                url="https://wellfound.com" + url if url.startswith("/") else url,
                title=title,
                company=company,
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("[wellfound] parse error: {}", exc)
            return None
