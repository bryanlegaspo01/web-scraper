"""Browser driver factory supporting Selenium and Playwright."""
from __future__ import annotations

from typing import Any


def create_driver(config: dict) -> Any:
    """Create a configured browser driver instance.

    Defaults to Selenium unless config["engine"] is set to "playwright".
    """
    engine = (config or {}).get("engine", "selenium").lower()
    if engine == "playwright":
        return _create_playwright_driver(config or {})
    return _create_selenium_driver(config or {})


def _create_selenium_driver(config: dict):
    from selenium import webdriver

    options = webdriver.ChromeOptions()
    if config.get("headless"):
        options.add_argument("--headless")
    if config.get("disable_gpu"):
        options.add_argument("--disable-gpu")
    if config.get("no_sandbox"):
        options.add_argument("--no-sandbox")

    return webdriver.Chrome(options=options)


def _create_playwright_driver(config: dict):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "Playwright is not installed. Run `pip install playwright` and `playwright install`."
        ) from exc

    return PlaywrightDriver(config=config, sync_playwright=sync_playwright)


class PlaywrightElement:
    def __init__(self, locator):
        self._locator = locator

    @property
    def text(self) -> str:
        text = self._locator.inner_text() if self._locator else ""
        return text.strip() if text else ""

    def get_attribute(self, name: str) -> str | None:
        return self._locator.get_attribute(name)

    def click(self) -> None:
        self._locator.click()

    def is_displayed(self) -> bool:
        return self._locator.is_visible()

    def is_enabled(self) -> bool:
        return self._locator.is_enabled()

    def find_element(self, by: str, value: str):
        from selenium.common.exceptions import NoSuchElementException

        locator = self._locator.locator(_to_playwright_selector(by, value))
        if locator.count() == 0:
            raise NoSuchElementException(f"Element not found: {by}={value}")
        return PlaywrightElement(locator.first)

    def find_elements(self, by: str, value: str) -> list["PlaywrightElement"]:
        locator = self._locator.locator(_to_playwright_selector(by, value))
        count = locator.count()
        return [PlaywrightElement(locator.nth(i)) for i in range(count)]


class PlaywrightDriver:
    """Minimal Selenium WebDriver-compatible wrapper for Playwright."""

    def __init__(self, config: dict, sync_playwright):
        self._config = config
        self._sync_playwright = sync_playwright
        self._pw = self._sync_playwright().start()

        browser_name = config.get("browser", "chromium")
        headless = config.get("headless", True)
        slow_mo = config.get("slow_mo")
        launch_args = {}
        if slow_mo is not None:
            launch_args["slow_mo"] = slow_mo

        # Add proxy configuration if present
        if config.get("proxy"):
            launch_args["proxy"] = config["proxy"]

        if browser_name == "firefox":
            self._browser = self._pw.firefox.launch(headless=headless, **launch_args)
        elif browser_name == "webkit":
            self._browser = self._pw.webkit.launch(headless=headless, **launch_args)
        else:
            self._browser = self._pw.chromium.launch(headless=headless, **launch_args)

        context_args = {}
        if config.get("viewport"):
            context_args["viewport"] = config["viewport"]
        self._context = self._browser.new_context(**context_args)
        self._page = self._context.new_page()

        default_timeout = config.get("timeout")
        if default_timeout is not None:
            self._page.set_default_timeout(default_timeout * 1000)

    def get(self, url: str) -> None:
        wait_until = self._config.get("wait_until", "load")
        self._page.goto(url, wait_until=wait_until)

    @property
    def page_source(self) -> str:
        return self._page.content()

    def execute_script(self, script: str) -> Any:
        return self._page.evaluate(script)

    def find_element(self, by: str, value: str) -> PlaywrightElement:
        from selenium.common.exceptions import NoSuchElementException

        locator = self._page.locator(_to_playwright_selector(by, value))
        if locator.count() == 0:
            raise NoSuchElementException(f"Element not found: {by}={value}")
        return PlaywrightElement(locator.first)

    def find_elements(self, by: str, value: str) -> list[PlaywrightElement]:
        locator = self._page.locator(_to_playwright_selector(by, value))
        count = locator.count()
        return [PlaywrightElement(locator.nth(i)) for i in range(count)]

    def quit(self) -> None:
        try:
            if self._page:
                self._page.close()
            if self._context:
                self._context.close()
            if self._browser:
                self._browser.close()
        finally:
            if self._pw:
                self._pw.stop()
            


def _to_playwright_selector(by: str, value: str) -> str:
    by_lower = (by or "").lower()
    if by_lower == "css selector":
        return value
    if by_lower == "tag name":
        return value
    if by_lower == "id":
        return f"#{value}"
    if by_lower == "class name":
        return "." + ".".join(value.split())
    if by_lower == "name":
        return f"[name=\"{value}\"]"
    if by_lower == "xpath":
        return f"xpath={value}"
    if by_lower == "link text":
        return f"text=\"{value}\""
    if by_lower == "partial link text":
        return f"text={value}"
    return value