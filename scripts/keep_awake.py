"""Open each Streamlit app and wake it if Streamlit Community Cloud put it to sleep.

Community Cloud hibernates an app after a period without visitors, so the first visitor
sees a "wake up" page instead of the dashboard. A scheduled CI job runs this script so the
public links stay instant.

Usage: python scripts/keep_awake.py URL [URL ...]
"""

from __future__ import annotations

import logging
import os
import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.sync_api import Page

logger = logging.getLogger("keep_awake")

WAKE_BUTTON = "Yes, get this app back up!"
LOAD_TIMEOUT_MS = 300_000


def app_loaded(page: Page) -> bool:
    """Return True once the Streamlit app inside the page has rendered content."""
    return any(
        frame.locator('[data-testid="stAppViewContainer"]').count() > 0 for frame in page.frames
    )


def visit(page: Page, url: str) -> bool:
    """Open ``url``, press the wake-up button if shown, and wait for the app to render.

    A page that fails to open counts as not loaded, so the remaining apps are still visited.
    """
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=90_000)
    except Exception as error:  # any navigation failure means "not loaded"
        logger.error("%s could not be opened: %s", url, error)
        return False
    page.wait_for_timeout(5_000)
    button = page.get_by_role("button", name=WAKE_BUTTON)
    if button.count():
        logger.info("%s was asleep, waking it", url)
        button.click()
    waited = 0
    while waited < LOAD_TIMEOUT_MS:
        if app_loaded(page):
            logger.info("%s is up", url)
            return True
        page.wait_for_timeout(5_000)
        waited += 5_000
    logger.error("%s did not load within %d s", url, LOAD_TIMEOUT_MS // 1000)
    return False


def main(urls: list[str]) -> int:
    """Visit every URL; exit non-zero if any app failed to load."""
    from playwright.sync_api import sync_playwright

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    executable = os.environ.get("CHROMIUM_PATH")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=executable)
        results = []
        for url in urls:
            page = browser.new_page()
            results.append(visit(page, url))
            page.close()
        browser.close()
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
