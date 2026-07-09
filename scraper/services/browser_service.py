# -*- coding: utf-8 -*-
"""Chrome lifecycle management — open, configure, and cleanly quit the browser.

Usage::

    with BrowserService(headless=False) as browser:
        driver = browser.driver
        # ... scrape ...

The context manager guarantees ``driver.quit()`` even if an exception occurs.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from types import TracebackType

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from ..config import ScrapingConfig

__all__ = ["BrowserService"]

_logger = logging.getLogger(__name__)


class BrowserService:
    """Manages a single Chrome WebDriver session with anti-detection flags.

    Parameters
    ----------
    headless:
        If ``True``, Chrome runs in headless mode (no visible window).
    config:
        A :class:`ScrapingConfig` instance.  Falls back to defaults if not
        provided.
    """

    def __init__(
        self,
        headless: bool = False,
        config: ScrapingConfig | None = None,
    ) -> None:
        self._headless = headless
        self._config = config or ScrapingConfig()
        self._driver: webdriver.Chrome | None = None

    # ── Context manager ─────────────────────────────────────────────────────

    def __enter__(self) -> BrowserService:
        self._start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self.quit()

    # ── Public API ──────────────────────────────────────────────────────────

    @property
    def driver(self) -> webdriver.Chrome:
        """Expose the underlying WebDriver instance.

        Raises
        ------
        RuntimeError
            If the driver was not started (did you use the context manager?).
        """
        if self._driver is None:
            raise RuntimeError(
                "BrowserService has not been started. Use the context manager."
            )
        return self._driver

    def quit(self) -> None:
        """Quit the browser session and release resources.

        Safe to call multiple times — subsequent calls are no-ops.
        """
        if self._driver is not None:
            try:
                self._driver.quit()
            except Exception:
                _logger.exception("Error while quitting Chrome driver")
            finally:
                self._driver = None

    # ── Internals ───────────────────────────────────────────────────────────

    def _start(self) -> None:
        """Configure and launch Chrome.

        Uses a **dedicated profile directory** (``.chrome-profile`` next to the
        script) instead of the user's real Chrome profile. The real profile is
        too heavy (years of cache/extensions/history) and crashes Chrome on
        startup with ``DevToolsActivePort file doesn't exist``. A fresh profile
        boots in ~1s and is isolated from the user's browsing session.

        Trade-off: no saved cookies → the first page may show a CAPTCHA that
        must be solved manually once.
        """
        options = webdriver.ChromeOptions()

        # Dedicated profile directory (created if missing)
        profile_dir = Path.cwd() / ".chrome-profile"
        profile_dir.mkdir(parents=True, exist_ok=True)
        options.add_argument(f"--user-data-dir={profile_dir}")
        options.add_argument("--profile-directory=Scraper")

        # Stability flags — these prevent the DevToolsActivePort crash
        options.add_argument("--start-maximized")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-first-run")
        options.add_argument("--no-default-browser-check")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-background-networking")
        options.add_argument("--remote-debugging-port=9222")

        # Anti-detection (kept from original — the site uses Radware bot defense)
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

        if self._headless:
            options.add_argument("--headless=new")

        _logger.info(
            "Starting Chrome with dedicated profile: %s", profile_dir
        )
        service = Service(ChromeDriverManager().install())
        self._driver = webdriver.Chrome(service=service, options=options)
