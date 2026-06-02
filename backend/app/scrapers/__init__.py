"""Job portal scrapers."""
from app.scrapers.base import BaseScraper
from app.scrapers.hirist import HiristScraper
from app.scrapers.indeed import IndeedScraper
from app.scrapers.instahyre import InstahyreScraper
from app.scrapers.linkedin import LinkedInScraper
from app.scrapers.naukri import NaukriScraper
from app.scrapers.wellfound import WellfoundScraper

SCRAPERS: dict[str, type[BaseScraper]] = {
    "naukri": NaukriScraper,
    "linkedin": LinkedInScraper,
    "indeed": IndeedScraper,
    "instahyre": InstahyreScraper,
    "hirist": HiristScraper,
    "wellfound": WellfoundScraper,
}

__all__ = ["BaseScraper", "SCRAPERS"]
