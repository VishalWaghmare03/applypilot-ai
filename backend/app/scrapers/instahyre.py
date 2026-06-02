"""Instahyre scraper (Playwright, login-gated).

Instahyre requires an authenticated session to view opportunities. Provide
credentials via the PortalCredential store. Selectors are best-effort and the
primary maintenance surface.
"""
from __future__ import annotations

from app.core.logging import logger
from app.schemas.job import ScrapedJob
from app.scrapers.base import BaseScraper

_LOGIN = "https://www.instahyre.com/login/"
_SEARCH = "https://www.instahyre.com/search-jobs/"


class InstahyreScraper(BaseScraper):
    source = "instahyre"
    requires_login = True

    async def search(
        self, query: str, locations: list[str], max_age_hours: int = 72
    ) -> list[ScrapedJob]:
        if not self.credentials.get("username"):
            logger.info("[instahyre] no credentials configured; skipping")
            return []
        out: list[ScrapedJob] = []
        async with self.browser_context() as ctx:
            page = await ctx.new_page()
            if not await self._login(page):
                return []
            await page.goto(f"{_SEARCH}?q={query}", wait_until="domcontentloaded")
            await self.human_delay()
            cards = await page.query_selector_all("div.opportunity, div.job-card")
            for card in cards:
                job = await self._parse_card(card)
                if job:
                    out.append(job)
        return out

    async def _login(self, page) -> bool:
        await page.goto(_LOGIN, wait_until="domcontentloaded")
        try:
            await self.human_type(page.locator('input[name="email"]'), self.credentials["username"])
            await self.human_type(page.locator('input[name="password"]'), self.credentials["password"])
            await self.human_delay()
            await page.locator('button[type="submit"]').click()
            await page.wait_for_load_state("networkidle")
            if await self.detect_captcha(page):
                return False
            return "login" not in page.url
        except Exception as exc:  # noqa: BLE001
            logger.warning("[instahyre] login failed: {}", exc)
            return False

    async def _parse_card(self, card) -> ScrapedJob | None:
        try:
            title_el = await card.query_selector("a.job-title, h3 a")
            if not title_el:
                return None
            title = (await title_el.inner_text()).strip()
            url = await title_el.get_attribute("href") or ""
            company_el = await card.query_selector(".company-name, .employer")
            company = (await company_el.inner_text()).strip() if company_el else ""
            return ScrapedJob(
                source=self.source,  # type: ignore[arg-type]
                external_id=url.rstrip("/").split("/")[-1] or title,
                url="https://www.instahyre.com" + url if url.startswith("/") else url,
                title=title,
                company=company,
            )
        except Exception:  # noqa: BLE001
            return None
