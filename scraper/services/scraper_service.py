# -*- coding: utf-8 -*-
"""Low-level page interaction: navigation, element location, and clicking.

All public methods return safely — no raw Selenium exceptions leak to the
caller.  Use this service to insulate higher-level services (parsers, etc.)
from WebDriver mechanics.
"""

from __future__ import annotations

import logging

from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from ..config import ScrapingConfig

__all__ = ["ScraperService"]

_logger = logging.getLogger(__name__)


class ScraperService:
    """Safe wrapper around a Selenium WebDriver for the Dol.go.th scraper.

    Parameters
    ----------
    driver:
        A live ``WebDriver`` instance (typically from :class:`BrowserService`).
    config:
        Scraping configuration (used for timeouts).
    """

    def __init__(self, driver: WebDriver, config: ScrapingConfig) -> None:
        self._driver = driver
        self._config = config

    # ── Navigation ──────────────────────────────────────────────────────────

    def get(self, url: str) -> None:
        """Navigate the browser to *url*.

        (Does **not** sleep — the caller is responsible for pacing.)
        """
        _logger.debug("Navigating to %s", url)
        self._driver.get(url)

    # ── Finding elements ────────────────────────────────────────────────────

    def find_one(
        self,
        xpath: str,
        timeout: int | None = None,
    ) -> WebElement | None:
        """Return the first element matching *xpath*, or ``None`` on timeout.

        Parameters
        ----------
        xpath:
            XPath expression to evaluate.
        timeout:
            Seconds to wait for the element to be present.  Falls back to
            ``config.wait_timeout`` if ``None``.
        """
        timeout = timeout if timeout is not None else self._config.wait_timeout
        try:
            wait = WebDriverWait(self._driver, timeout)
            return wait.until(EC.presence_of_element_located((By.XPATH, xpath)))
        except (TimeoutException, NoSuchElementException):
            _logger.debug("find_one: element not found (xpath=%s)", xpath)
            return None

    def find_many(self, xpath: str) -> list[WebElement]:
        """Return **all** elements matching *xpath* (may be empty).

        Parameters
        ----------
        xpath:
            XPath expression to evaluate.
        """
        try:
            return self._driver.find_elements(By.XPATH, xpath)
        except NoSuchElementException:
            _logger.debug("find_many: no elements found (xpath=%s)", xpath)
            return []

    # ── Waiting ─────────────────────────────────────────────────────────────

    def wait_for_clickable(
        self,
        xpath: str,
        timeout: int | None = None,
    ) -> WebElement | None:
        """Wait until the element at *xpath* is visible and enabled.

        Returns ``None`` on timeout.
        """
        timeout = timeout if timeout is not None else self._config.wait_timeout
        try:
            wait = WebDriverWait(self._driver, timeout)
            return wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
        except (TimeoutException, NoSuchElementException):
            _logger.debug(
                "wait_for_clickable: timeout (xpath=%s)", xpath
            )
            return None

    def wait_for_present(
        self,
        xpath: str,
        timeout: int | None = None,
    ) -> WebElement | None:
        """Wait until an element matching *xpath* exists in the DOM.

        Returns ``None`` on timeout.
        """
        timeout = timeout if timeout is not None else self._config.wait_timeout
        try:
            wait = WebDriverWait(self._driver, timeout)
            return wait.until(EC.presence_of_element_located((By.XPATH, xpath)))
        except (TimeoutException, NoSuchElementException):
            _logger.debug(
                "wait_for_present: timeout (xpath=%s)", xpath
            )
            return None

    # ── Clicking ────────────────────────────────────────────────────────────

    def click_element(self, element: WebElement) -> None:
        """Safely click *element* via JavaScript.

        This uses ``arguments[0].click()`` — the **correct** form (the
        reconstructed original had the buggy ``arguments.click()`` which
        omitted the element argument).

        Parameters
        ----------
        element:
            The WebElement to click.
        """
        try:
            self._driver.execute_script(
                "arguments[0].click();", element
            )
        except Exception:
            _logger.exception("click_element failed")

    # ── Attribute extraction ────────────────────────────────────────────────

    def get_attr(self, element: WebElement, attr: str) -> str | None:
        """Return the value of *attr* on *element*, or ``None`` on failure."""
        try:
            return element.get_attribute(attr)
        except (StaleElementReferenceException, NoSuchElementException):
            _logger.debug("get_attr: could not read '%s'", attr)
            return None
