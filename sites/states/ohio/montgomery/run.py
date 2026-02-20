import sys
from pathlib import Path
import yaml

sys.path.insert(0, str(Path(__file__).parents[4]))

from sites.states.ohio.montgomery.scraper import MontgomeryScraper
from sites.states.ohio.montgomery.serializer import MontgomerySerializer


class _EdgeProfileDriver:
    # Connects to an already-running Edge session via CDP (remote debugging)

    def __init__(self, config: dict):
        from patchright.sync_api import sync_playwright

        self._config = config
        self._pw = sync_playwright().start()

        cdp_url = config.get("cdp_url", "http://localhost:9222")
        print(f"[driver] Connecting to existing Edge session at {cdp_url} ...")

        try:
            self._browser = self._pw.chromium.connect_over_cdp(cdp_url)
        except Exception:
            raise RuntimeError(
                f"\n[driver] Could not connect to Edge at {cdp_url}.\n"
                "Please make sure Edge is running with remote debugging enabled:\n"
                '  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe" --remote-debugging-port=9222\n'
            )

        contexts = self._browser.contexts
        if contexts:
            self._context = contexts[0]
            print(f"[driver] Attached to existing browser context.")
        else:
            self._context = self._browser.new_context()
            print(f"[driver] No existing context found, created a new one.")

        # Scan all open tabs and reuse matching ones for each portal
        self._page        = None  # court search tab (pro.mcohio.org)
        self._parcel_page = None  # parcel search tab (mcrealestate.org)

        for p in self._context.pages:
            try:
                url = p.url or ""
                if "pro.mcohio.org" in url and self._page is None:
                    self._page = p
                    print(f"[driver] Reusing existing court search tab: {url}")
                elif "mcrealestate.org" in url and self._parcel_page is None:
                    self._parcel_page = p
                    print(f"[driver] Reusing existing parcel search tab: {url}")
            except Exception:
                continue

        # Fall back to new tabs if not already open
        if not self._page:
            self._page = self._context.new_page()
            print("[driver] No court search tab found — opened a new tab.")

        if not self._parcel_page:
            parcel_url = config.get("parcel_search_url", "")
            self._parcel_page = self._context.new_page()
            if parcel_url:
                self._parcel_page.goto(parcel_url, wait_until="networkidle")
                print(f"[driver] No parcel tab found — navigated to: {parcel_url}")
            else:
                print("[driver] No parcel tab found and no parcel_search_url configured.")

        timeout = config.get("timeout")
        if timeout:
            self._page.set_default_timeout(timeout * 1000)
            self._parcel_page.set_default_timeout(timeout * 1000)

    @property
    def page(self):
        return self._page

    @property
    def parcel_page(self):
        return self._parcel_page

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


def main() -> None:
    config_path = Path(__file__).parent / "config.yaml"
    with config_path.open("r", encoding="utf-8") as fh:
        config = yaml.safe_load(fh)

    driver = _EdgeProfileDriver(config["browser"])
    scraper    = MontgomeryScraper(config=config, driver=driver)
    serializer = MontgomerySerializer()

    def _flush_and_exit(label: str) -> None:
        # Serialize and save whatever records have been collected so far
        partial = scraper._records
        if partial:
            print(f"\n[run] {label} — saving {len(partial)} record(s) collected so far ...")
            try:
                serial_records = serializer.serialize(partial)
                serializer.save(serial_records, config)
                print(f"[run] Partial results saved successfully.")
            except Exception as save_err:
                print(f"[run] WARNING: Could not save partial results: {save_err}")
        else:
            print(f"\n[run] {label} — no records collected yet, nothing to save.")

    try:
        raw_records    = scraper.scrape()
        serial_records = serializer.serialize(raw_records)
        serializer.save(serial_records, config)
        print(f"\n[run] Finished. {len(serial_records)} record(s) saved.")

    except KeyboardInterrupt:
        _flush_and_exit("Interrupted by user (Ctrl+C)")
        print("[run] Edge remains open.")

    except Exception as e:
        _flush_and_exit(f"Unexpected error: {e}")
        raise


if __name__ == "__main__":
    main()