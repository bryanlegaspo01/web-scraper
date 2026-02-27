import os
import subprocess
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parents[4]))

from sites.states.ohio.montgomery.scraper import MontgomeryScraper, _click_agree_button
from sites.states.ohio.montgomery.serializer import MontgomerySerializer


def _kill_edge() -> None:
    """Force-kill every running Edge process so we can claim the profile lock."""
    print("[driver] Killing any running Edge instances ...")
    subprocess.run(
        ["taskkill", "/F", "/IM", "msedge.exe"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    # Give the OS a moment to fully release the profile lock file
    time.sleep(2)
    print("[driver] Edge processes terminated.")


def _launch_edge(config: dict) -> subprocess.Popen:
    """Launch Edge with the user's real profile and CDP enabled."""
    edge_path = config.get(
        "edge_path",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    )
    user_data_dir = config.get("user_data_dir", "")
    # Expand environment variables like %LOCALAPPDATA%
    user_data_dir = (
        os.path.expandvars(user_data_dir)
        if user_data_dir
        else os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\User Data")
    )
    cdp_port = config.get("cdp_url", "http://localhost:9222").split(":")[-1]

    cmd = [
        edge_path,
        f"--remote-debugging-port={cdp_port}",
        f"--user-data-dir={user_data_dir}",
    ]

    print("[driver] Launching Edge with your profile ...")
    print(f"[driver]   executable : {edge_path}")
    print(f"[driver]   profile    : {user_data_dir}")
    print(f"[driver]   CDP port   : {cdp_port}")

    proc = subprocess.Popen(cmd)

    # Wait for Edge to fully start before attempting CDP connection
    time.sleep(4)
    print("[driver] Edge launched.")
    return proc


def _connect_to_edge(config: dict):
    """Connect to Edge via CDP and return the browser context (no tabs opened yet)."""
    from patchright.sync_api import sync_playwright

    pw = sync_playwright().start()

    cdp_url = config.get("cdp_url", "http://localhost:9222")
    print(f"[driver] Connecting to Edge at {cdp_url} ...")

    # Retry connection a few times — Edge may still be booting
    last_err = None
    for attempt in range(1, 6):
        try:
            browser = pw.chromium.connect_over_cdp(cdp_url)
            break
        except Exception as e:
            last_err = e
            print(f"[driver] Connection attempt {attempt}/5 failed, retrying in 2s ...")
            time.sleep(2)
    else:
        raise RuntimeError(
            f"\n[driver] Could not connect to Edge at {cdp_url} after 5 attempts.\n"
            f"Last error: {last_err}\n"
        )

    contexts = browser.contexts
    if contexts:
        context = contexts[0]
        print("[driver] Attached to existing browser context.")
    else:
        context = browser.new_context()
        print("[driver] No existing context found, created a new one.")

    return pw, browser, context


def _open_portal_tabs(context, config):
    """Open the court and parcel search tabs (call this AFTER VPN is enabled)."""
    court_url = config.get("court_search_url", "https://pro.mcohio.org/")
    parcel_url = config.get("parcel_search_url", "")

    page = None  # court search tab
    parcel_page = None  # parcel search tab

    # Check if any existing tabs already have the portals open
    for p in context.pages:
        try:
            url = p.url or ""
            if "pro.mcohio.org" in url and page is None:
                page = p
                print(f"[driver] Reusing existing court search tab: {url}")
            elif "mcrealestate.org" in url and parcel_page is None:
                parcel_page = p
                print(f"[driver] Reusing existing parcel search tab: {url}")
        except Exception:
            continue

    # Open tabs that aren't already open
    if not page:
        page = context.new_page()
        print(f"[driver] Opening court search: {court_url}")
        page.goto(court_url, wait_until="networkidle")
        # Click "I Agree" button if disclaimer appears on first load
        _click_agree_button(page)

    if not parcel_page:
        parcel_page = context.new_page()
        if parcel_url:
            print(f"[driver] Opening parcel search: {parcel_url}")
            parcel_page.goto(parcel_url, wait_until="networkidle")
            # Click "I Agree" button if disclaimer appears
            _click_agree_button(parcel_page)
        else:
            print("[driver] No parcel_search_url configured — opened blank tab.")

    timeout = config.get("timeout")
    if timeout:
        page.set_default_timeout(timeout * 1000)
        parcel_page.set_default_timeout(timeout * 1000)

    print("[driver] Both tabs ready.")
    return page, parcel_page


class _EdgeProfileDriver:
    """Connects to the user's real Edge session via CDP (remote debugging)."""

    def __init__(self, config: dict, pw, browser, context):
        self._config = config
        self._pw = pw
        self._browser = browser
        self._context = context

    @property
    def page(self):
        return self._page

    @property
    def parcel_page(self):
        return self._parcel_page

    def set_pages(self, page, parcel_page):
        """Set the page references after tabs are opened."""
        self._page = page
        self._parcel_page = parcel_page

    def get(self, url: str) -> None:
        wait_until = self._config.get("wait_until", "load")
        self._page.goto(url, wait_until=wait_until)

    @property
    def page_source(self) -> str:
        return self._page.content()

    def execute_script(self, script: str):
        return self._page.evaluate(script)

    def quit(self) -> None:
        try:
            print("[driver] Done. Your Edge tabs and session are untouched.")
        finally:
            if self._pw:
                self._pw.stop()


def _wait_for_vpn() -> None:
    """Pause and let the user enable their VPN extension before scraping."""
    print()
    print("=" * 60)
    print("  Edge is open with your extensions (including VPN/Decodo).")
    print("  Please enable your VPN or Decodo extension now.")
    print()
    print("  When your VPN or Decodo is connected, press ENTER to continue ...")
    print("  The websites will be loaded AFTER you enable the VPN or Decodo.")
    print("=" * 60)
    input()
    print("[run] VPN/Decodo confirmed — opening portals with VPN/Decodo enabled.\n")


def main() -> None:
    config_path = Path(__file__).parent / "config.yaml"
    with config_path.open("r", encoding="utf-8") as fh:
        config = yaml.safe_load(fh)

    browser_cfg = config["browser"]

    # 1. Kill existing Edge instances so we can use the real profile
    _kill_edge()

    # 2. Launch Edge with the user's profile + CDP
    _ = _launch_edge(browser_cfg)

    try:
        # 3. Connect via CDP (but DON'T open tabs yet)
        pw, browser, context = _connect_to_edge(browser_cfg)

        # 4. Pause for user to enable VPN BEFORE loading websites
        _wait_for_vpn()

        # 5. NOW open the tabs (VPN is already on)
        page, parcel_page = _open_portal_tabs(context, browser_cfg)

        # 6. Create the driver with page references
        driver = _EdgeProfileDriver(browser_cfg, pw, browser, context)
        driver.set_pages(page, parcel_page)

        scraper = MontgomeryScraper(config=config, driver=driver)
        serializer = MontgomerySerializer()

        def _flush_and_exit(label: str) -> None:
            partial = scraper._records
            if partial:
                print(
                    f"\n[run] {label} — saving {len(partial)} record(s) collected so far ..."
                )
                try:
                    serial_records = serializer.serialize(partial)
                    serializer.save(serial_records, config)
                    print("[run] Partial results saved successfully.")
                except Exception as save_err:
                    print(f"[run] WARNING: Could not save partial results: {save_err}")
            else:
                print(f"\n[run] {label} — no records collected yet, nothing to save.")

        try:
            raw_records = scraper.scrape()
            serial_records = serializer.serialize(raw_records)
            serializer.save(serial_records, config)
            print(f"\n[run] Finished. {len(serial_records)} saved.")

        except KeyboardInterrupt:
            _flush_and_exit("Interrupted by user (Ctrl+C)")
            print("[run] Edge remains open.")

        except Exception as e:
            _flush_and_exit(f"Unexpected error: {e}")
            raise

    except Exception:
        # If the driver/setup itself fails, still let the error propagate
        raise


if __name__ == "__main__":
    main()
