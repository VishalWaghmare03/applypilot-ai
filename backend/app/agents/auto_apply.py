"""Auto-apply agent (Playwright).

IMPORTANT — by product decision this platform does NOT auto-apply on a
schedule. Applications are user-initiated via one-click apply. This agent is
only invoked when an apply request explicitly sets `auto_submit=True`, and it
applies human-like pacing, retries, and captcha detection. If a captcha or an
unknown form is encountered it aborts and hands back to the human.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.core.logging import logger
from app.scrapers.base import BaseScraper


@dataclass
class ApplyResult:
    submitted: bool
    reason: str
    needs_human: bool = False


class AutoApplyAgent(BaseScraper):
    """Reuses BaseScraper browser/human-delay/captcha utilities."""

    source = "auto_apply"

    async def apply(
        self,
        *,
        job_url: str,
        resume_path: str,
        cover_letter: str,
        screening_answers: dict[str, str] | None = None,
    ) -> ApplyResult:
        screening_answers = screening_answers or {}
        async with self.browser_context() as ctx:
            page = await ctx.new_page()
            try:
                await page.goto(job_url, wait_until="domcontentloaded")
                await self.human_delay()

                if await self.detect_captcha(page):
                    return ApplyResult(False, "captcha encountered", needs_human=True)

                # Click an "Apply" / "Easy Apply" entry point if present.
                apply_btn = await page.query_selector(
                    'button:has-text("Apply"), a:has-text("Apply"), '
                    'button:has-text("Easy Apply")'
                )
                if not apply_btn:
                    return ApplyResult(False, "no apply button found", needs_human=True)
                await apply_btn.click()
                await self.human_delay()

                # Upload resume into any file input.
                file_input = await page.query_selector('input[type="file"]')
                if file_input:
                    await file_input.set_input_files(resume_path)
                    await self.human_delay()

                # Fill a cover-letter textarea if one exists.
                cl = await page.query_selector('textarea')
                if cl:
                    await cl.fill(cover_letter)

                # Best-effort screening question answers by label match.
                await self._answer_screening(page, screening_answers)

                if await self.detect_captcha(page):
                    return ApplyResult(False, "captcha on submit", needs_human=True)

                submit = await page.query_selector(
                    'button:has-text("Submit"), button:has-text("Send application")'
                )
                if not submit:
                    return ApplyResult(False, "no submit button; multi-step form", needs_human=True)
                await submit.click()
                await page.wait_for_load_state("networkidle")
                logger.info("[auto_apply] submitted application at {}", job_url)
                return ApplyResult(True, "submitted")
            except Exception as exc:  # noqa: BLE001
                logger.exception("[auto_apply] error: {}", exc)
                return ApplyResult(False, f"error: {exc}", needs_human=True)

    async def _answer_screening(self, page, answers: dict[str, str]) -> None:
        for label, value in answers.items():
            try:
                field = page.get_by_label(label)
                await field.fill(value)
                await self.human_delay()
            except Exception:  # noqa: BLE001
                continue

    async def search(self, *_args, **_kwargs):  # not used by this agent
        return []
