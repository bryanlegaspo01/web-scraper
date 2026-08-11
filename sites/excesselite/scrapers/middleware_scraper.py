import argparse
import csv
import io
import importlib.util
import json
import logging
import os
import socket
import re
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import unquote, urljoin
from memory_profiler import profile

from playwright.sync_api import sync_playwright
import yaml

try:
    from core.backend.client import BackendClient
    from sites.excesselite.mappers.surplus_api_mapper import (
        build_dedupe_key,
        map_excesselite_row_to_create_lead_dto,
    )
except ModuleNotFoundError:
    REPO_ROOT = Path(__file__).resolve().parents[3]
    if str(REPO_ROOT) not in sys.path:
        sys.path.append(str(REPO_ROOT))

    backend_client_module = importlib.import_module("core.backend.client")
    mapper_module = importlib.import_module(
        "sites.excesselite.mappers.surplus_api_mapper"
    )
    BackendClient = backend_client_module.BackendClient
    build_dedupe_key = mapper_module.build_dedupe_key
    map_excesselite_row_to_create_lead_dto = (
        mapper_module.map_excesselite_row_to_create_lead_dto
    )

REPO_ROOT = Path(__file__).resolve().parents[3]

try:
    from config import (
        BASE_URL,
        DEFAULT_TIMEOUT,
        EMAIL,
        LOGIN_URL,
        LOGS_DIR,
        OUTPUT_DIR,
        PASSWORD,
        SLOW_MO,
    )
except (ModuleNotFoundError, ImportError):
    config_path = Path(__file__).resolve().parent.parent / "config.py"
    spec = importlib.util.spec_from_file_location(
        "excesselite_local_config", config_path
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load config module at {config_path}")
    local_config = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(local_config)
    BASE_URL = local_config.BASE_URL
    DEFAULT_TIMEOUT = local_config.DEFAULT_TIMEOUT
    EMAIL = local_config.EMAIL
    LOGIN_URL = local_   g.LOGIN_URL
    LOGS_DIR = local_config.LOGS_DIR
    OUTPUT_DIR = local_config.OUTPUT_DIR
    PASSWORD = local_config.PASSWORD
    SLOW_MO = local_config.SLOW_MO

DEFAULT_OUTPUT_DIR = OUTPUT_DIR
DEFAULT_STORAGE_STATE = os.path.join(
    DEFAULT_OUTPUT_DIR, "excesselite_storage_state.json"
)
TARGETS_CSV = "excesselite_intersection_targets.csv"
AUDIT_JSON = "excesselite_audit.json"
AUDIT_CSV = "excesselite_audit.csv"
LEADS_CSV = "excesselite_leads.csv"
SUBMITTED_JSON = "submitted.json"
FAILED_JSON = "failed.json"
DEFAULT_LOCK_FILE = os.path.join(LOGS_DIR, "excesselite_hourly.lock")
DEFAULT_LOCK_TIMEOUT_SECONDS = int(
    os.getenv("EXCESSELITE_LOCK_TIMEOUT_SECONDS", "7200")
)


def _require_credentials() -> Tuple[str, str]:
    if not EMAIL or not PASSWORD:
        raise ValueError(
            "Missing SCRAPER_EMAIL or SCRAPER_PASSWORD environment variables."
        )
    return EMAIL, PASSWORD


class ExcessEliteParser:
    @staticmethod
    def normalize_state_name(value: str) -> str:
        cleaned = re.sub(r"\(\d+\)", "", value or "").strip()
        cleaned = re.sub(r"[^a-zA-Z\s-]", " ", cleaned).strip()
        cleaned = " ".join(cleaned.split())
        return cleaned.title()

    def resolve_requested_states(
        self, requested_states: Optional[List[str]], available_states: List[str]
    ) -> Dict:
        available_sorted = sorted(dict.fromkeys(available_states))
        available_map = {
            self.normalize_state_name(state).casefold(): state
            for state in available_sorted
            if state
        }

        if not requested_states:
            return {
                "requested": [],
                "matched": available_sorted,
                "skipped": [],
                "available": available_sorted,
            }

        requested_clean: List[str] = []
        matched: List[str] = []
        skipped: List[str] = []
        seen_matched: Set[str] = set()
        for item in requested_states:
            normalized = self.normalize_state_name(item)
            if not normalized:
                continue
            requested_clean.append(normalized)
            canonical = available_map.get(normalized.casefold())
            if canonical:
                if canonical.casefold() not in seen_matched:
                    matched.append(canonical)
                    seen_matched.add(canonical.casefold())
            else:
                skipped.append(normalized)
        return {
            "requested": requested_clean,
            "matched": matched,
            "skipped": skipped,
            "available": available_sorted,
        }


class ExcessEliteSessionManager:
    def __init__(
        self,
        logger,
        headless: bool,
        storage_state_path: Optional[str],
    ) -> None:
        self.logger = logger
        self.headless = headless
        self.storage_state_path = storage_state_path

    def run_with_authenticated_page(self):
        email, password = _require_credentials()
        context_options: Dict = {}
        session_mode = "fresh_login"
        if self.storage_state_path and os.path.exists(self.storage_state_path):
            context_options["storage_state"] = self.storage_state_path
            session_mode = "storage_state"

        playwright = sync_playwright().start()
        browser = playwright.chromium.launch(headless=self.headless, slow_mo=SLOW_MO)
        context = browser.new_context(**context_options)
        page = context.new_page()
        page.set_default_timeout(DEFAULT_TIMEOUT if DEFAULT_TIMEOUT else 60000)

        page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_load_state("networkidle")
        if "login" in page.url.lower():
            page.fill("input[name='user[email]'], input[type='email']", email)
            page.fill("input[name='user[password]'], input[type='password']", password)
            page.click("input[type='submit'][value='Log in'], input[type='submit']")
            page.wait_for_load_state("networkidle")
            if "login" in page.url.lower():
                raise RuntimeError("Login failed in middleware scraper.")
            session_mode = "credentials"
        else:
            self.logger.info("Reused existing authenticated session.")

        return playwright, browser, context, page, session_mode


def _normalize_value(value: str) -> str:
    return " ".join((value or "").strip().casefold().split())


def _normalize_county_value(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", (value or "").casefold())
    cleaned = re.sub(
        r"\b(county|parish|borough|census area|municipality|city and borough)\b",
        "",
        cleaned,
    )
    return " ".join(cleaned.split())


def _record_key(state: str, county: str) -> Tuple[str, str]:
    return _normalize_value(state), _normalize_county_value(county)


def _normalize_records_by_lead_type(
    records: List[Dict], target_lead_type: str
) -> Dict[Tuple[str, str], Dict]:
    normalized: Dict[Tuple[str, str], Dict] = {}
    for record in records:
        lead_type_raw = (
            (record.get("lead_type") or record.get("source") or "").strip().lower()
        )
        if "tax" in lead_type_raw:
            lead_type = "tax"
        elif "mortgage" in lead_type_raw:
            lead_type = "mortgage"
        else:
            lead_type = lead_type_raw
        if lead_type != target_lead_type:
            continue
        state = (record.get("state") or "").strip()
        county = (record.get("county") or "").strip()
        if not state or not county:
            continue
        key = _record_key(state, county)
        normalized[key] = {
            "state": state,
            "county": county,
            "source": target_lead_type,
            # This scraper identifies available lists rather than exact counts.
            "lead_count": 1,
            "lead_link": record.get("lead_link", ""),
        }
    return normalized


def _write_csv(path: str, rows: List[Dict], fieldnames: List[str]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _build_intersection(
    tax_map: Dict[Tuple[str, str], Dict], mortgage_map: Dict[Tuple[str, str], Dict]
) -> Dict[str, List[Dict]]:
    tax_keys = set(tax_map.keys())
    mortgage_keys = set(mortgage_map.keys())

    intersection_keys = sorted(tax_keys & mortgage_keys)
    tax_only_keys = sorted(tax_keys - mortgage_keys)
    mortgage_only_keys = sorted(mortgage_keys - tax_keys)

    intersection_targets: List[Dict] = []
    for key in intersection_keys:
        tax_record = tax_map[key]
        mortgage_record = mortgage_map[key]
        intersection_targets.append(
            {
                "state": tax_record["state"],
                "county": tax_record["county"],
                "source": "intersection",
                "tax_lead_count": tax_record.get("lead_count"),
                "tax_lead_link": tax_record.get("lead_link", ""),
                "mortgage_lead_count": mortgage_record.get("lead_count"),
                "mortgage_lead_link": mortgage_record.get("lead_link", ""),
            }
        )

    tax_only = [tax_map[key] for key in tax_only_keys]
    mortgage_only = [mortgage_map[key] for key in mortgage_only_keys]
    return {
        "intersection_targets": intersection_targets,
        "tax_only": tax_only,
        "mortgage_only": mortgage_only,
    }


def _dispatch_targets(targets: List[Dict]) -> None:
    # Placeholder for downstream pipeline dispatch.
    print(f"[middleware] dispatching {len(targets)} intersection targets")


def _load_collectors():
    try:
        from scrapers.mortgageLeadScraper import collect_mortgage_records
        from scrapers.taxdatascraper import collect_tax_records
    except ModuleNotFoundError:
        from sites.excesselite.scrapers.mortgageLeadScraper import (
            collect_mortgage_records,
        )
        from sites.excesselite.scrapers.taxdatascraper import collect_tax_records
    return collect_mortgage_records, collect_tax_records


def _resolve_env_tokens(value):
    if isinstance(value, dict):
        return {key: _resolve_env_tokens(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_resolve_env_tokens(item) for item in value]
    if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
        return os.getenv(value[2:-1], "")
    return value


def _load_backend_config() -> Dict:
    config_path = REPO_ROOT / "config" / "backend.yaml"
    with open(config_path, "r", encoding="utf-8") as config_file:
        raw = yaml.safe_load(config_file) or {}
    return _resolve_env_tokens(raw)


def _chunked(items: List[Dict], size: int) -> List[List[Dict]]:
    chunk_size = max(int(size), 1)
    return [
        items[index : index + chunk_size] for index in range(0, len(items), chunk_size)
    ]


class MiddlewareRunLock:
    def __init__(self, lock_file_path: str, timeout_seconds: int, logger) -> None:
        self.lock_file_path = lock_file_path
        self.timeout_seconds = max(int(timeout_seconds or 0), 1)
        self.logger = logger
        self.owner = {
            "pid": os.getpid(),
            "hostname": socket.gethostname(),
            "started_at_epoch": int(time.time()),
            "started_at": datetime.now(timezone.utc).isoformat(),
        }
        self.acquired = False

    def acquire(self) -> Tuple[bool, Optional[Dict]]:
        os.makedirs(os.path.dirname(self.lock_file_path), exist_ok=True)
        try:
            with open(self.lock_file_path, "x", encoding="utf-8") as lock_handle:
                json.dump(self.owner, lock_handle)
            self.acquired = True
            return True, None
        except FileExistsError:
            holder = self._read_holder()
            if self._is_stale(holder):
                self.logger.warning(
                    "Found stale middleware lock (path=%s holder=%s). Replacing.",
                    self.lock_file_path,
                    holder,
                )
                try:
                    os.remove(self.lock_file_path)
                except FileNotFoundError:
                    pass
                except OSError:
                    return False, holder
                return self.acquire()
            return False, holder

    def release(self) -> None:
        if not self.acquired:
            return
        try:
            holder = self._read_holder()
            if holder and holder.get("pid") != self.owner.get("pid"):
                self.logger.warning(
                    "Skipping lock release due to owner mismatch (expected pid=%s, actual holder=%s)",
                    self.owner.get("pid"),
                    holder,
                )
                return
            if os.path.exists(self.lock_file_path):
                os.remove(self.lock_file_path)
        except OSError as exc:
            self.logger.warning(
                "Failed to release middleware lock %s: %s", self.lock_file_path, exc
            )
        finally:
            self.acquired = False

    def _read_holder(self) -> Optional[Dict]:
        try:
            with open(self.lock_file_path, "r", encoding="utf-8") as lock_handle:
                payload = json.load(lock_handle)
                return payload if isinstance(payload, dict) else None
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return None

    def _is_stale(self, holder: Optional[Dict]) -> bool:
        if not holder:
            return True
        started_at_epoch = holder.get("started_at_epoch")
        if not isinstance(started_at_epoch, int):
            return True
        age = int(time.time()) - started_at_epoch
        return age >= self.timeout_seconds


class ExcessEliteScraper:
    """Scrapes counties with lead lists by lead type (mortgage/tax)."""

    LEAD_TYPES = ("mortgage", "tax")
    LEADING_NOISE_TOKENS = ("for", "fore", "the")

    def __init__(
        self,
        config: Dict,
        logger,
        headless: bool,
        storage_state_path: Optional[str],
        save_storage_state: bool,
    ) -> None:
        self.config = config
        self.logger = logger
        self.site = config.get("site", {})
        self.runtime = config.get("runtime", {})
        self.timeout_ms = int(self.runtime.get("timeout_ms", 30000))
        self.retry_delay_ms = int(self.runtime.get("retry_delay_ms", 1200))
        self.interaction_retries = int(self.runtime.get("interaction_retries", 3))
        self.save_storage_state = save_storage_state
        self.storage_state_path = storage_state_path
        self.session_manager = ExcessEliteSessionManager(
            logger=logger,
            headless=headless,
            storage_state_path=storage_state_path,
        )
        self.parser = ExcessEliteParser()
        self.state_targets: Dict[str, str] = {}

    def scrape(self, requested_states: Optional[List[str]] = None) -> Dict:
        collect_mortgage_records, collect_tax_records = _load_collectors()
        playwright, browser, context, page, session_mode = (
            self.session_manager.run_with_authenticated_page()
        )
        try:
            selected_states = [
                state.strip()
                for state in (requested_states or [])
                if state and state.strip()
            ]
            requested_for_collectors = selected_states or None

            self.logger.info(
                "Collecting county candidates from mortgageLeadScraper and taxdatascraper. Requested states: %s",
                selected_states or "(none provided)",
            )
            mortgage_records = self._with_retries(
                lambda: collect_mortgage_records(
                    page, selected_states=requested_for_collectors
                )
            )
            tax_records = self._with_retries(
                lambda: collect_tax_records(
                    page, selected_states=requested_for_collectors
                )
            )
            self.logger.info(
                "Collector results: mortgage=%s tax=%s",
                len(mortgage_records),
                len(tax_records),
            )

            records_map: Dict[Tuple[str, str, str], Dict] = {}
            for item in mortgage_records:
                state = (item.get("state") or "").strip()
                county = (item.get("county") or "").strip()
                if not state or not county:
                    continue
                key = (state, county, "mortgage")
                records_map[key] = {
                    "state": state,
                    "county": county,
                    "lead_type": "mortgage",
                    "lead_count": item.get("lead_count", 1),
                    "lead_link": item.get("lead_link", ""),
                }
            for item in tax_records:
                state = (item.get("state") or "").strip()
                county = (item.get("county") or "").strip()
                if not state or not county:
                    continue
                key = (state, county, "tax")
                records_map[key] = {
                    "state": state,
                    "county": county,
                    "lead_type": "tax",
                    "lead_count": item.get("lead_count", 1),
                    "lead_link": item.get("lead_link", ""),
                }

            records = sorted(
                records_map.values(),
                key=lambda item: (
                    item.get("state", ""),
                    item.get("county", ""),
                    item.get("lead_type", ""),
                ),
            )
            discovered_states = sorted(
                {
                    (item.get("state") or "").strip()
                    for item in records
                    if item.get("state")
                }
            )
            discovered_state_lookup = {state.casefold() for state in discovered_states}
            skipped_states = [
                state
                for state in selected_states
                if self.parser.normalize_state_name(state).casefold()
                not in discovered_state_lookup
            ]

            return {
                "metadata": {
                    "run_timestamp": datetime.now(timezone.utc).isoformat(),
                    "source_url": self.site.get(
                        "source_url", "https://excesselite.com/"
                    ),
                    "leads_url": self.site.get("leads_url", ""),
                    "requested_states": selected_states,
                    "matched_states": discovered_states,
                    "skipped_states": skipped_states,
                    "available_states": discovered_states,
                    "lead_types": list(self.LEAD_TYPES),
                    "session_mode": session_mode,
                    "county_collectors": ["mortgageLeadScraper", "taxdatascraper"],
                },
                "records": records,
            }
        finally:
            if self.storage_state_path and self.save_storage_state:
                context.storage_state(path=self.storage_state_path)
            context.close()
            browser.close()
            playwright.stop()

    def _go_to_leads_page(self, page) -> None:
        page.goto(
            self.site.get("leads_url", self.site.get("app_url", "")),
            wait_until="domcontentloaded",
        )
        page.wait_for_timeout(1200)

    def _fetch_available_states(self, page) -> List[str]:
        state_targets: Dict[str, str] = {}
        source_url = self.site.get("source_url", "https://excesselite.com/")
        for selector in ("a[href*='/board_data/']", "svg [data-state-name]"):
            try:
                locator = page.locator(selector)
                if locator.count() == 0:
                    continue
            except Exception:
                continue
            if selector.startswith("a["):
                links = page.locator(selector)
                total = links.count()
                for idx in range(total):
                    href = (links.nth(idx).get_attribute("href") or "").strip()
                    if "/board_data/" not in href:
                        continue
                    try:
                        label = (links.nth(idx).text_content(timeout=600) or "").strip()
                    except Exception:
                        label = ""
                    # Prefer canonical state from URL path; UI text can include totals.
                    state_from_href = self._extract_state_from_board_href(href)
                    state = self.parser.normalize_state_name(
                        state_from_href or self._clean_state_text(label)
                    )
                    if state:
                        state_targets[state] = urljoin(source_url, href)
            else:
                nodes = page.locator(selector)
                total = nodes.count()
                for idx in range(total):
                    raw_state = nodes.nth(idx).get_attribute("data-state-name") or ""
                    state = self.parser.normalize_state_name(raw_state)
                    href = f"/board_data/{raw_state.replace(' ', '%20')}"
                    if state:
                        state_targets.setdefault(state, urljoin(source_url, href))
        self.state_targets = state_targets
        return sorted(state_targets.keys())

    def _load_state_board_urls(self, page, state_url: str) -> Dict[str, str]:
        source_url = self.site.get("source_url", "https://excesselite.com/")
        page.goto(state_url, wait_until="domcontentloaded", timeout=self.timeout_ms)
        page.wait_for_timeout(1000)

        board_urls: Dict[str, str] = {}
        links = page.locator("a[href*='/boards/']")
        total = links.count()
        for idx in range(total):
            try:
                node = links.nth(idx)
                href = (node.get_attribute("href") or "").strip()
                if not href:
                    continue
                try:
                    text = (node.text_content(timeout=600) or "").lower()
                except Exception:
                    text = ""
                if "mortgage" in text and "mortgage" not in board_urls:
                    board_urls["mortgage"] = urljoin(source_url, href)
                elif "tax" in text and "tax" not in board_urls:
                    board_urls["tax"] = urljoin(source_url, href)
                elif "mortgage" in href.lower() and "mortgage" not in board_urls:
                    board_urls["mortgage"] = urljoin(source_url, href)
                elif "tax" in href.lower() and "tax" not in board_urls:
                    board_urls["tax"] = urljoin(source_url, href)
            except Exception:
                continue
        if len(board_urls) == len(self.LEAD_TYPES):
            return board_urls

        # Fallback to heading-aware lookup when link inner text is short.
        cards = page.locator("a[href*='/boards/']")
        total_cards = cards.count()
        for idx in range(total_cards):
            try:
                card = cards.nth(idx)
                href = (card.get_attribute("href") or "").strip()
                if not href:
                    continue
                context_text = (
                    card.locator("xpath=ancestor::*[self::div][1]").inner_text(
                        timeout=600
                    )
                    or ""
                ).lower()
                if "mortgage" in context_text and "mortgage" not in board_urls:
                    board_urls["mortgage"] = urljoin(source_url, href)
                elif "tax" in context_text and "tax" not in board_urls:
                    board_urls["tax"] = urljoin(source_url, href)
            except Exception:
                continue
        return board_urls

    def _load_counties_with_leads(self, page, board_url: str, state: str) -> List[Dict]:
        page.goto(board_url, wait_until="domcontentloaded", timeout=self.timeout_ms)
        page.wait_for_timeout(1000)
        counties: Dict[str, Dict] = {}
        cards = page.locator(
            "div[data-target='search.item'], div[data-item-name], div.county-card"
        )
        total = cards.count()
        for idx in range(total):
            try:
                card = cards.nth(idx)
                card_text = (card.inner_text(timeout=800) or "").strip()
                if not self._text_indicates_leads(card_text):
                    continue
                raw_county = (card.get_attribute("data-item-name") or "").strip()
                if not raw_county:
                    raw_county = (
                        card.locator("h3").first.inner_text(timeout=700) or ""
                    ).strip()
                county = self._derive_county_from_text(raw_county, state)
                if not county or county.lower() == state.lower():
                    continue
                lead_link = self._extract_lead_link_from_card(card)
                existing = counties.get(county)
                if existing and existing.get("lead_link"):
                    continue
                counties[county] = {
                    "county": county,
                    "lead_count": 1,
                    "lead_link": lead_link,
                }
            except Exception:
                continue
        return sorted(counties.values(), key=lambda item: item.get("county", ""))

    def _extract_lead_link_from_card(self, card) -> str:
        source_url = self.site.get("source_url", "https://excesselite.com/")
        for selector in ("a[href*='/pins/']", "a[href*='/boards/']", "a[href]"):
            try:
                link_node = card.locator(selector).first
                href = (link_node.get_attribute("href") or "").strip()
                if not href:
                    continue
                return urljoin(source_url, href)
            except Exception:
                continue
        return ""

    @staticmethod
    def _extract_state_from_board_href(href: str) -> str:
        if "/board_data/" not in href:
            return ""
        state = href.split("/board_data/", 1)[1].split("?", 1)[0]
        return unquote(state).strip()

    @staticmethod
    def _clean_state_text(value: str) -> str:
        cleaned = re.sub(r"\(\d+\)", "", value or "").strip()
        cleaned = re.sub(r"[^a-zA-Z\s-]", "", cleaned).strip()
        return cleaned

    def _derive_county_from_text(self, text: str, state: str) -> str:
        line = (text or "").splitlines()[0].strip()
        if not line:
            return ""

        line = re.sub(r"\(\d+\)", "", line)
        line = re.sub(r"\b\d+\s*leads?\b", "", line, flags=re.IGNORECASE)
        line = re.sub(r"\blead\s*list\b", "", line, flags=re.IGNORECASE)
        line = re.sub(r"\bdownload\b", "", line, flags=re.IGNORECASE)

        line = re.sub(r"[\t|]+", "|", line)
        parts = [part.strip() for part in line.split("|") if part and part.strip()]
        if parts:
            line = parts[-1]

        line = re.sub(r"[^a-zA-Z\s-]", " ", line).strip()
        line = " ".join(line.split())
        if not line:
            return ""

        state_prefix = (state or "").strip().lower()
        lowered = line.lower()
        if state_prefix and lowered.startswith(f"{state_prefix} "):
            line = line[len(state_prefix) :].strip()
            lowered = line.lower()

        for token in self.LEADING_NOISE_TOKENS:
            if lowered.startswith(f"{token} "):
                line = line[len(token) :].strip()
                lowered = line.lower()
                break

        if not line:
            return ""
        return line.title()

    @staticmethod
    def _text_indicates_leads(text: str) -> bool:
        if not text:
            return False
        lowered = text.lower()
        if "lead list" in lowered:
            return True
        if "download" in lowered and "list" in lowered:
            return True
        if re.search(r"\b\d+\s+leads?\b", lowered):
            return True
        if re.search(r"\b\d+\s+lead\s+lists?\b", lowered):
            return True
        if re.search(r"\(\s*[1-9]\d*\s*\)", lowered):
            return True
        return False

    def _with_retries(self, func):
        last_error = None
        for _ in range(self.interaction_retries):
            try:
                return func()
            except Exception as exc:
                last_error = exc
                time.sleep(self.retry_delay_ms / 1000)
        raise RuntimeError(str(last_error))


class ExcessEliteMiddlewareScraper:
    def __init__(
        self,
        selected_states: Optional[List[str]] = None,
        dry_run: bool = False,
        headless: bool = True,
        output_dir: str = DEFAULT_OUTPUT_DIR,
        storage_state_path: Optional[str] = DEFAULT_STORAGE_STATE,
        save_storage_state: bool = True,
        lock_file_path: str = DEFAULT_LOCK_FILE,
        lock_timeout_seconds: int = DEFAULT_LOCK_TIMEOUT_SECONDS,
    ):
        self.selected_states = selected_states
        self.dry_run = dry_run
        self.headless = headless
        self.output_dir = output_dir
        self.storage_state_path = storage_state_path
        self.save_storage_state = save_storage_state
        self.lock_file_path = lock_file_path
        self.lock_timeout_seconds = max(int(lock_timeout_seconds or 0), 1)
        os.makedirs(LOGS_DIR, exist_ok=True)
        logging.basicConfig(
            filename=os.path.join(LOGS_DIR, "excesselite_middleware.log"),
            level=logging.INFO,
            format="%(asctime)s | %(levelname)s | %(message)s",
        )
        self.logger = logging.getLogger("excesselite_middleware")

    def run(self) -> Dict:
        lock = MiddlewareRunLock(
            lock_file_path=self.lock_file_path,
            timeout_seconds=self.lock_timeout_seconds,
            logger=self.logger,
        )
        acquired, holder = lock.acquire()
        if not acquired:
            message = (
                f"[middleware] skipped: overlapping run detected "
                f"(lock={self.lock_file_path}, holder={holder})"
            )
            self.logger.warning(message)
            print(message)
            return {
                "skipped": True,
                "reason": "lock-held",
                "lock_file": self.lock_file_path,
                "lock_holder": holder,
            }

        try:
            self.logger.info(
                "Middleware run started (states=%s, dry_run=%s, lock=%s)",
                self.selected_states or "ALL",
                self.dry_run,
                self.lock_file_path,
            )

            os.makedirs(self.output_dir, exist_ok=True)
            targets_path = os.path.join(self.output_dir, TARGETS_CSV)
            audit_json_path = os.path.join(self.output_dir, AUDIT_JSON)
            audit_csv_path = os.path.join(self.output_dir, AUDIT_CSV)
            leads_csv_path = os.path.join(self.output_dir, LEADS_CSV)
            submitted_json_path = os.path.join(self.output_dir, SUBMITTED_JSON)
            failed_json_path = os.path.join(self.output_dir, FAILED_JSON)

            scraper_config = {
                "site": {
                    "source_url": f"{BASE_URL.rstrip('/')}/",
                    "leads_url": BASE_URL,
                    "app_url": BASE_URL,
                },
                "runtime": {
                    "timeout_ms": DEFAULT_TIMEOUT or 30000,
                    "retry_delay_ms": 1200,
                    "interaction_retries": 3,
                },
            }
            scraper = ExcessEliteScraper(
                config=scraper_config,
                logger=self.logger,
                headless=self.headless,
                storage_state_path=self.storage_state_path,
                save_storage_state=self.save_storage_state,
            )
            scraped = scraper.scrape(requested_states=self.selected_states)
            records = scraped.get("records", [])
            metadata = scraped.get("metadata", {})

            tax_map = _normalize_records_by_lead_type(records, "tax")
            mortgage_map = _normalize_records_by_lead_type(records, "mortgage")
            results = _build_intersection(tax_map=tax_map, mortgage_map=mortgage_map)

            _write_csv(
                targets_path,
                results["intersection_targets"],
                [
                    "state",
                    "county",
                    "source",
                    "tax_lead_count",
                    "tax_lead_link",
                    "mortgage_lead_count",
                    "mortgage_lead_link",
                ],
            )

            lead_scraper = ExcessEliteLeadDetailScraper(
                logger=self.logger,
                headless=self.headless,
                storage_state_path=self.storage_state_path,
                timeout_ms=int(DEFAULT_TIMEOUT or 60000),
            )
            lead_rows = lead_scraper.scrape(results["intersection_targets"])
            _write_csv(
                leads_csv_path,
                lead_rows,
                ExcessEliteLeadDetailScraper.output_fieldnames(),
            )

            backend_config = _load_backend_config()
            client = BackendClient(backend_config)
            use_batch = bool(backend_config.get("use_batch", True))
            batch_size = int(backend_config.get("batch_size", 100))
            dedupe_enabled = bool(backend_config.get("dedupe_enabled", True))

            raw_rows_count = len(lead_rows)
            mapped_entries: List[Dict] = []
            autofilled_rows_count = 0
            for row in lead_rows:
                dto = map_excesselite_row_to_create_lead_dto(row)
                autofilled_fields = (dto.get("_meta") or {}).get(
                    "autofilled_fields", []
                )
                if autofilled_fields:
                    autofilled_rows_count += 1
                mapped_entries.append(
                    {
                        "fingerprint": build_dedupe_key(dto),
                        "dto": dto,
                    }
                )

            if dedupe_enabled:
                seen_fingerprints: Set[str] = set()
                deduped_entries: List[Dict] = []
                for item in mapped_entries:
                    fingerprint = item["fingerprint"]
                    if fingerprint in seen_fingerprints:
                        continue
                    seen_fingerprints.add(fingerprint)
                    deduped_entries.append(item)
            else:
                deduped_entries = mapped_entries

            submitted_records: List[Dict] = []
            failed_records: List[Dict] = []

            if not self.dry_run and deduped_entries:
                preflight = client._request("GET", "/leads")
                if not preflight["ok"] and (
                    preflight["transport_error"] or preflight["auth_error"]
                ):
                    raise RuntimeError(
                        f"Backend preflight failed status={preflight['status_code']} error={preflight['error']}"
                    )

                def _submit_one(entry: Dict, reason: str = "") -> None:
                    payload = {
                        key: value
                        for key, value in entry["dto"].items()
                        if key != "_meta"
                    }
                    result = client.send_one(payload)
                    if result["ok"]:
                        submitted_records.append(
                            {
                                "fingerprint": entry["fingerprint"],
                                "mode": "single",
                                "status_code": result["status_code"],
                            }
                        )
                    else:
                        if result["transport_error"] or result["auth_error"]:
                            raise RuntimeError(
                                f"Backend single submit failed status={result['status_code']} error={result['error']}"
                            )
                        failed_records.append(
                            {
                                "fingerprint": entry["fingerprint"],
                                "payload": payload,
                                "error": result["error"],
                                "status_code": result["status_code"],
                                "mode": "single",
                                "reason": reason,
                            }
                        )

                if use_batch:
                    for batch in _chunked(deduped_entries, batch_size):
                        payloads = [
                            {
                                key: value
                                for key, value in item["dto"].items()
                                if key != "_meta"
                            }
                            for item in batch
                        ]
                        batch_result = client.send_batch(payloads)
                        if batch_result["ok"]:
                            for item in batch:
                                submitted_records.append(
                                    {
                                        "fingerprint": item["fingerprint"],
                                        "mode": "batch",
                                        "status_code": batch_result["status_code"],
                                    }
                                )
                            continue

                        if (
                            batch_result["transport_error"]
                            or batch_result["auth_error"]
                        ):
                            raise RuntimeError(
                                f"Backend batch submit failed status={batch_result['status_code']} error={batch_result['error']}"
                            )

                        for item in batch:
                            _submit_one(item, reason="batch_failed_fallback_single")
                else:
                    for item in deduped_entries:
                        _submit_one(item)

            with open(submitted_json_path, "w", encoding="utf-8") as submitted_file:
                json.dump(
                    {
                        "submitted": submitted_records,
                        "count": len(submitted_records),
                    },
                    submitted_file,
                    indent=2,
                )
            with open(failed_json_path, "w", encoding="utf-8") as failed_file:
                json.dump(
                    {
                        "failed": failed_records,
                        "count": len(failed_records),
                    },
                    failed_file,
                    indent=2,
                )

            audit_rows: List[Dict] = []
            for item in results["tax_only"]:
                audit_rows.append(
                    {
                        "bucket": "tax_only",
                        "state": item.get("state", ""),
                        "county": item.get("county", ""),
                        "source": "tax",
                        "lead_count": item.get("lead_count", ""),
                        "lead_link": "",
                    }
                )
            for item in results["mortgage_only"]:
                audit_rows.append(
                    {
                        "bucket": "mortgage_only",
                        "state": item.get("state", ""),
                        "county": item.get("county", ""),
                        "source": "mortgage",
                        "lead_count": item.get("lead_count", ""),
                        "lead_link": item.get("lead_link", ""),
                    }
                )
            for item in results["intersection_targets"]:
                audit_rows.append(
                    {
                        "bucket": "intersection",
                        "state": item.get("state", ""),
                        "county": item.get("county", ""),
                        "source": "intersection",
                        "lead_count": item.get("mortgage_lead_count", ""),
                        "lead_link": item.get("mortgage_lead_link", "")
                        or item.get("tax_lead_link", ""),
                    }
                )

            _write_csv(
                audit_csv_path,
                audit_rows,
                ["bucket", "state", "county", "source", "lead_count", "lead_link"],
            )

            with open(audit_json_path, "w", encoding="utf-8") as json_file:
                json.dump(
                    {
                        "metadata": metadata,
                        "tax_only": results["tax_only"],
                        "mortgage_only": results["mortgage_only"],
                        "intersection_targets": results["intersection_targets"],
                        "selected_states": self.selected_states or [],
                        "dry_run": self.dry_run,
                        "counts": {
                            "tax": len(tax_map),
                            "mortgage": len(mortgage_map),
                            "tax_only": len(results["tax_only"]),
                            "mortgage_only": len(results["mortgage_only"]),
                            "intersection": len(results["intersection_targets"]),
                            "lead_rows": len(lead_rows),
                            "raw_rows": raw_rows_count,
                            "mapped_rows": len(mapped_entries),
                            "autofilled_rows": autofilled_rows_count,
                            "deduped_rows": len(deduped_entries),
                            "submitted": len(submitted_records),
                            "failed": len(failed_records),
                        },
                    },
                    json_file,
                    indent=2,
                )

            intersection_by_state: Dict[str, int] = {}
            for row in results["intersection_targets"]:
                state_name = (row.get("state") or "").strip()
                if not state_name:
                    continue
                intersection_by_state[state_name] = (
                    intersection_by_state.get(state_name, 0) + 1
                )

            lead_rows_by_state: Dict[str, int] = {}
            for row in lead_rows:
                state_name = (row.get("state") or "").strip()
                if not state_name:
                    continue
                lead_rows_by_state[state_name] = (
                    lead_rows_by_state.get(state_name, 0) + 1
                )

            matched_states = metadata.get("matched_states", []) or []
            skipped_states = metadata.get("skipped_states", []) or []
            for state_name in sorted(matched_states):
                self.logger.info(
                    "STATE_RESULT state=%s status=success intersection=%s lead_rows=%s",
                    state_name,
                    intersection_by_state.get(state_name, 0),
                    lead_rows_by_state.get(state_name, 0),
                )
            for state_name in sorted(skipped_states):
                self.logger.warning(
                    "STATE_RESULT state=%s status=failure reason=no_records_discovered",
                    state_name,
                )

            if self.dry_run:
                print("[middleware] dry-run enabled, skipping dispatch")
            else:
                _dispatch_targets(results["intersection_targets"])

            print(
                "[middleware] completed "
                f"(tax={len(tax_map)}, mortgage={len(mortgage_map)}, "
                f"intersection={len(results['intersection_targets'])}, lead_rows={len(lead_rows)}, "
                f"raw_rows={raw_rows_count}, mapped_rows={len(mapped_entries)}, "
                f"autofilled_rows={autofilled_rows_count}, deduped_rows={len(deduped_entries)}, "
                f"submitted={len(submitted_records)}, failed={len(failed_records)})"
            )
            self.logger.info(
                "run_summary=%s",
                json.dumps(
                    {
                        "raw_rows": raw_rows_count,
                        "mapped_rows": len(mapped_entries),
                        "autofilled_rows": autofilled_rows_count,
                        "deduped_rows": len(deduped_entries),
                        "submitted": len(submitted_records),
                        "failed": len(failed_records),
                    },
                    sort_keys=True,
                ),
            )
            return {
                "targets_csv": targets_path,
                "audit_json": audit_json_path,
                "audit_csv": audit_csv_path,
                "leads_csv": leads_csv_path,
                "submitted_json": submitted_json_path,
                "failed_json": failed_json_path,
                "counts": {
                    "tax": len(tax_map),
                    "mortgage": len(mortgage_map),
                    "intersection": len(results["intersection_targets"]),
                    "lead_rows": len(lead_rows),
                    "raw_rows": raw_rows_count,
                    "mapped_rows": len(mapped_entries),
                    "autofilled_rows": autofilled_rows_count,
                    "deduped_rows": len(deduped_entries),
                    "submitted": len(submitted_records),
                    "failed": len(failed_records),
                },
                "lock_file": self.lock_file_path,
            }
        finally:
            lock.release()


class ExcessEliteLeadDetailScraper:
    BASE_LEAD_COLUMNS = [
        "Surplus Amount",
        "Closing Bid",
        "Opening Bid",
        "Date Sold",
        "Case Number",
        "Parcel Number",
        "Type of foreclosure",
        "First Name",
        "Last Name",
        "Mailing Street",
        "Mailing City",
        "Mailing State",
        "Mailing Zip Code",
        "Property Street",
        "Property City",
        "Property State",
        "Property ZIP Code",
        "County",
        "Source",
        "Age",
        "Deceased",
        "Phone 1",
        "Phone 1: Type",
        "DNC/Litigator",
        "Phone 2",
        "Phone 2: Type",
        "Phone 2 DNC/Litigator",
        "Phone 3",
        "Phone 3: Type",
        "Phone 3 DNC/Litigator",
        "Phone 4",
        "Phone 4: Type",
        "Phone 4 DNC/Litigator",
        "Phone 5",
        "Phone 5: Type",
        "Phone 5 DNC/Litigator",
        "Email 1",
        "Email 2",
        "Email 3",
        "Email 4",
        "Email 5",
    ]
    RELATIVE_FIELD_SUFFIXES = [
        "First Name",
        "Last Name",
        "Possible Type",
        "Age",
        "Phone 1",
        "Phone 1: Type",
        "Phone 1 DNC/Litigator",
        "Phone 2",
        "Phone 2: Type",
        "Phone 2 DNC/Litigator",
        "Phone 3",
        "Phone 3: Type",
        "Phone 3 DNC/Litigator",
        "Phone 4",
        "Phone 4: Type",
        "Phone 4 DNC/Litigator",
        "Phone 5",
        "Phone 5: Type",
        "Phone 5 DNC/Litigator",
        "Email 1",
        "Email 2",
        "Email 3",
        "Email 4",
        "Email 5",
    ]
    STREET_SUFFIX_PATTERN = re.compile(
        r"\b(st|street|ave|avenue|rd|road|dr|drive|ln|lane|blvd|boulevard|ct|court|way|cir|circle|pl|place|trl|trail|ter|terrace)\b",
        re.IGNORECASE,
    )
    PHONE_PATTERN = re.compile(
        r"\(\d{3}\)\s*\d{3}-\d{4}|\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b"
    )
    EMAIL_PATTERN = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.IGNORECASE)
    MONEY_PATTERN = re.compile(r"\$\s*\d[\d,]*(?:\.\d{2})?")
    GENERIC_OWNER_VALUES = {
        "mortgage foreclosure",
        "foreclosure",
        "tax foreclosure",
        "tax sale",
        "tax overage",
        "overage",
        "unknown",
        "n/a",
        "na",
    }
    CONTACT_LABEL_VALUES = {
        "landline",
        "mobile",
        "wireless",
        "residential",
        "other phone",
        "phone",
        "email",
        "voip",
        "contact",
        "contact info",
        "contact information",
        "yes",
        "no",
        "y",
        "n",
    }
    ADDRESS_ALIASES = (
        "property address",
        "situs address",
        "site address",
        "parcel address",
        "address",
    )
    OWNER_ALIASES = (
        "owner name",
        "old owner",
        "prior owner",
        "owner",
        "defendant",
        "name",
    )
    SURPLUS_ALIASES = (
        "surplus amount",
        "surplus fund",
        "surplus",
        "excess proceeds",
        "overage",
        "amount owed",
        "amount due",
        "owed",
    )
    SALE_ALIASES = (
        "sale amount",
        "sale price",
        "auction amount",
        "winning bid",
        "bid amount",
        "sale",
    )
    CONTACT_ALIASES = (
        "contact information",
        "contact info",
        "contact",
        "phone",
        "email",
        "mailing address",
        "mailing",
    )
    CSV_DOWNLOAD_SELECTORS = (
        "a[href$='.csv']",
        "a[href*='.csv?']",
        "a:has-text('Download CSV')",
        "button:has-text('Download CSV')",
        "a:has-text('CSV')",
        "button:has-text('CSV')",
        "a:has-text('Download')",
        "button:has-text('Download')",
    )

    def __init__(
        self, logger, headless: bool, storage_state_path: Optional[str], timeout_ms: int
    ) -> None:
        self.logger = logger
        self.timeout_ms = timeout_ms
        self.session_manager = ExcessEliteSessionManager(
            logger=logger,
            headless=headless,
            storage_state_path=storage_state_path,
        )

    def scrape(self, targets: List[Dict]) -> List[Dict]:
        if not targets:
            return []

        playwright, browser, context, page, _ = (
            self.session_manager.run_with_authenticated_page()
        )
        try:
            all_rows: List[Dict] = []
            for item in targets:
                state = item.get("state", "")
                county = item.get("county", "")
                lead_links: List[str] = []
                for key in ("tax_lead_link", "mortgage_lead_link"):
                    value = (item.get(key) or "").strip()
                    if value and value not in lead_links:
                        lead_links.append(value)

                if not lead_links:
                    self.logger.info(
                        "Skipping lead page for %s/%s (missing lead_link)",
                        state,
                        county,
                    )
                    continue

                for lead_link in lead_links:
                    try:
                        rows = self._scrape_lead_page(
                            page, state=state, county=county, lead_link=lead_link
                        )
                        all_rows.extend(rows)
                    except Exception as exc:
                        self.logger.warning(
                            "Lead detail scrape failed for %s/%s (%s): %s",
                            state,
                            county,
                            lead_link,
                            exc,
                        )
            return all_rows
        finally:
            context.close()
            browser.close()
            playwright.stop()

    @classmethod
    def output_fieldnames(cls) -> List[str]:
        columns = ["state", "county"] + list(cls.BASE_LEAD_COLUMNS)
        for index in range(1, 6):
            columns.extend(
                [
                    f"RELATIVE {index}: {suffix}"
                    for suffix in cls.RELATIVE_FIELD_SUFFIXES
                ]
            )
        return columns

    def _scrape_lead_page(
        self, page, state: str, county: str, lead_link: str
    ) -> List[Dict]:
        page.goto(lead_link, wait_until="domcontentloaded", timeout=self.timeout_ms)
        page.wait_for_timeout(800)
        parsed_rows: List[Dict] = []
        table_count = page.locator("table").count()
        if table_count > 0:
            table = page.locator("table").first
            headers = self._get_table_headers(table)
            if headers:
                rows = self._get_table_rows(table, len(headers))
                for row_values in rows:
                    row_data = dict(zip(headers, row_values))
                    parsed_rows.append(
                        self._build_wide_output_row(row_data, state, county, lead_link)
                    )
        if parsed_rows:
            return parsed_rows

        # Fallback path: some boards expose lead rows as downloadable CSV only.
        csv_text = self._download_csv_text(page)
        if not csv_text:
            return []
        csv_rows = self._parse_csv_text(csv_text)
        fallback_rows: List[Dict] = []
        for row_data in csv_rows:
            fallback_rows.append(
                self._build_wide_output_row(row_data, state, county, lead_link)
            )
        return fallback_rows

    @staticmethod
    def _normalize_header(value: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()

    def _get_table_headers(self, table) -> List[str]:
        header_cells = table.locator("thead th")
        headers: List[str] = []
        if header_cells.count() > 0:
            for idx in range(header_cells.count()):
                text = (header_cells.nth(idx).inner_text(timeout=500) or "").strip()
                if text:
                    headers.append(self._normalize_header(text))
            if headers:
                return headers

        first_row_cells = table.locator("tr").first.locator("th, td")
        for idx in range(first_row_cells.count()):
            text = (first_row_cells.nth(idx).inner_text(timeout=500) or "").strip()
            if text:
                headers.append(self._normalize_header(text))
        return headers

    def _get_table_rows(self, table, header_count: int) -> List[List[str]]:
        rows: List[List[str]] = []
        body_rows = table.locator("tbody tr")
        if body_rows.count() == 0:
            body_rows = table.locator("tr")
            start_idx = 1 if body_rows.count() > 1 else 0
        else:
            start_idx = 0

        for row_idx in range(start_idx, body_rows.count()):
            row = body_rows.nth(row_idx)
            cells = row.locator("td, th")
            if cells.count() == 0:
                continue
            values: List[str] = []
            for cell_idx in range(cells.count()):
                values.append(
                    (cells.nth(cell_idx).inner_text(timeout=500) or "").strip()
                )
            # Some grids include a leading blank control column that is not part
            # of the named headers. Drop leading empties until widths align.
            while (
                len(values) > header_count and values and not (values[0] or "").strip()
            ):
                values.pop(0)
            if len(values) < header_count:
                values.extend([""] * (header_count - len(values)))
            rows.append(values[:header_count])
        return rows

    def _pick_value(self, row_data: Dict[str, str], aliases: Tuple[str, ...]) -> str:
        normalized_items = [
            (self._normalize_header(key), value) for key, value in row_data.items()
        ]
        for alias in aliases:
            normalized_alias = self._normalize_header(alias)
            for key, value in normalized_items:
                if normalized_alias in key and value:
                    return value
        return ""

    def _collect_values(
        self, row_data: Dict[str, str], aliases: Tuple[str, ...]
    ) -> List[str]:
        values: List[str] = []
        normalized_items = [
            (self._normalize_header(key), value) for key, value in row_data.items()
        ]
        for alias in aliases:
            normalized_alias = self._normalize_header(alias)
            for key, value in normalized_items:
                if normalized_alias in key and value:
                    cleaned = value.strip()
                    if cleaned and cleaned not in values:
                        values.append(cleaned)
        return values

    def _build_wide_output_row(
        self, row_data: Dict[str, str], state: str, county: str, lead_link: str
    ) -> Dict[str, str]:
        normalized_map: Dict[str, str] = {}
        for key, value in row_data.items():
            normalized_map[self._normalize_header(key)] = (value or "").strip()

        result: Dict[str, str] = {}
        for column in self.output_fieldnames():
            result[column] = normalized_map.get(self._normalize_header(column), "")

        if not result.get("state"):
            result["state"] = state
        if not result.get("county"):
            result["county"] = county
        if not result.get("County"):
            result["County"] = county
        if not result.get("Source"):
            result["Source"] = lead_link
        return result

    def _map_row_to_output_fields(
        self, row_data: Dict[str, str]
    ) -> Optional[Dict[str, str]]:
        all_values = [
            value.strip() for value in row_data.values() if (value or "").strip()
        ]
        address = self._pick_value(row_data, self.ADDRESS_ALIASES)
        owner_name = self._pick_value(row_data, self.OWNER_ALIASES)
        surplus_fund = self._pick_value(row_data, self.SURPLUS_ALIASES)
        sale_amount = self._pick_value(row_data, self.SALE_ALIASES)

        contact_bits = self._collect_values(row_data, self.CONTACT_ALIASES)

        if not address:
            address = self._infer_address_from_values(all_values)
        owner_name = self._clean_text(owner_name)
        if not self._looks_like_person_name(owner_name):
            owner_name = ""
        if not owner_name:
            inferred_owner = self._infer_owner_from_values(all_values)
            owner_name = inferred_owner or ""
        if not surplus_fund:
            surplus_fund = self._extract_amount_with_keywords(
                row_data,
                ("surplus", "excess", "overage", "owed", "amount owed"),
            )
        if not sale_amount:
            sale_amount = self._extract_amount_with_keywords(
                row_data,
                ("sale", "auction", "winning bid", "bid amount", "sold"),
            )
        fallback_amount = self._extract_first_money(all_values)
        # Many pages expose only one monetary column (often "Surplus Amount").
        # Prefer filling surplus first, then sale as a secondary fallback.
        if not surplus_fund and fallback_amount:
            surplus_fund = fallback_amount
        if not sale_amount and fallback_amount:
            sale_amount = fallback_amount

        contact_information = self._build_contact_information(contact_bits)

        if not any(
            [address, owner_name, surplus_fund, sale_amount, contact_information]
        ):
            return None
        return {
            "address": address,
            "owner_name": owner_name,
            "surplus_fund": surplus_fund,
            "sale_amount": sale_amount,
            "contact_information": contact_information,
        }

    @staticmethod
    def _clean_text(value: str) -> str:
        return " ".join((value or "").strip().split())

    def _is_generic_owner(self, value: str) -> bool:
        cleaned = self._clean_text(value).casefold()
        return cleaned in self.GENERIC_OWNER_VALUES

    def _is_contact_label_owner(self, value: str) -> bool:
        cleaned = self._clean_text(value).casefold()
        return cleaned in self.CONTACT_LABEL_VALUES

    def _looks_like_person_name(self, value: str) -> bool:
        cleaned = self._clean_text(value)
        lowered = cleaned.casefold()
        if not cleaned:
            return False
        if self._is_generic_owner(cleaned) or self._is_contact_label_owner(cleaned):
            return False
        if self.PHONE_PATTERN.search(cleaned) or self.EMAIL_PATTERN.search(cleaned):
            return False
        if self.STREET_SUFFIX_PATTERN.search(cleaned):
            return False
        if "http://" in lowered or "https://" in lowered or ".com" in lowered:
            return False
        if any(char.isdigit() for char in cleaned):
            return False
        if len(cleaned) < 3:
            return False
        words = cleaned.split()
        if len(words) > 5:
            return False
        return True

    def _infer_owner_from_values(self, values: List[str]) -> str:
        candidates: List[str] = []
        for raw in values:
            value = self._clean_text(raw)
            if not self._looks_like_person_name(value):
                continue
            if value not in candidates:
                candidates.append(value)
        if not candidates:
            return ""
        # These exports often place surname-like owner value near the end.
        return candidates[-1]

    def _infer_address_from_values(self, values: List[str]) -> str:
        for raw in values:
            value = self._clean_text(raw)
            if not value:
                continue
            if self.PHONE_PATTERN.search(value) or self.EMAIL_PATTERN.search(value):
                continue
            if re.match(r"^\d+\s+", value) and self.STREET_SUFFIX_PATTERN.search(value):
                return value
        return ""

    def _extract_amount_with_keywords(
        self, row_data: Dict[str, str], keywords: Tuple[str, ...]
    ) -> str:
        for key, value in row_data.items():
            normalized_key = self._normalize_header(key)
            if not any(token in normalized_key for token in keywords):
                continue
            if not value:
                continue
            amount = self._extract_first_money([value])
            if amount:
                return amount
        return ""

    def _extract_first_money(self, values: List[str]) -> str:
        for raw in values:
            match = self.MONEY_PATTERN.search(raw or "")
            if match:
                return match.group(0).replace(" ", "")
        return ""

    def _build_contact_information(self, contact_bits: List[str]) -> str:
        filtered: List[str] = []
        for item in contact_bits:
            value = self._clean_text(item)
            if not value:
                continue
            if self._is_generic_owner(value):
                continue
            if value not in filtered:
                filtered.append(value)
        return " | ".join(filtered)

    def _parse_csv_text(self, csv_text: str) -> List[Dict[str, str]]:
        payload = (csv_text or "").strip()
        if not payload:
            return []

        sample = payload[:2048]
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except Exception:
            dialect = csv.excel

        reader = csv.DictReader(io.StringIO(payload), dialect=dialect)
        rows: List[Dict[str, str]] = []
        for raw_row in reader:
            if not raw_row:
                continue
            normalized_row: Dict[str, str] = {}
            for key, value in raw_row.items():
                normalized_key = self._normalize_header(key or "")
                if not normalized_key:
                    continue
                normalized_row[normalized_key] = (value or "").strip()
            if normalized_row:
                rows.append(normalized_row)
        return rows

    def _download_csv_text(self, page) -> str:
        for selector in self.CSV_DOWNLOAD_SELECTORS:
            locator = page.locator(selector)
            count = min(locator.count(), 3)
            for idx in range(count):
                try:
                    with page.expect_download(timeout=5000) as download_info:
                        locator.nth(idx).click(force=True)
                    download = download_info.value
                except Exception:
                    continue

                target_path = os.path.join(
                    tempfile.gettempdir(),
                    f"excesselite_{int(time.time() * 1000)}_{idx}.csv",
                )
                try:
                    download.save_as(target_path)
                    with open(target_path, "r", encoding="utf-8-sig") as file_handle:
                        return file_handle.read()
                except UnicodeDecodeError:
                    try:
                        with open(target_path, "r", encoding="latin-1") as file_handle:
                            return file_handle.read()
                    except Exception:
                        continue
                except Exception:
                    continue
                finally:
                    try:
                        if os.path.exists(target_path):
                            os.remove(target_path)
                    except Exception:
                        pass
        return ""


def parse_args():
    parser = argparse.ArgumentParser(description="ExcessElite middleware scraper")
    parser.add_argument(
        "--state",
        nargs="*",
        help="Optional list of states to scrape (example: --state ohio georgia)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Build targets and write artifacts without downstream dispatch.",
    )
    parser.add_argument(
        "--headless",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Run browser headless (use --no-headless for visible mode).",
    )
    parser.add_argument(
        "--output-dir",
        default=DEFAULT_OUTPUT_DIR,
        help="Output directory override for middleware artifacts.",
    )
    parser.add_argument(
        "--storage-state",
        default=DEFAULT_STORAGE_STATE,
        help="Optional storage state path for session reuse.",
    )
    parser.add_argument(
        "--lock-file",
        default=DEFAULT_LOCK_FILE,
        help="File path used to prevent overlapping middleware cron runs.",
    )
    parser.add_argument(
        "--lock-timeout-seconds",
        type=int,
        default=DEFAULT_LOCK_TIMEOUT_SECONDS,
        help="Treat lock files older than this timeout as stale and replace them.",
    )
    return parser.parse_args()

@profile
def main():
    args = parse_args()
    scraper = ExcessEliteMiddlewareScraper(
        selected_states=args.state,
        dry_run=args.dry_run,
        headless=args.headless,
        output_dir=args.output_dir,
        storage_state_path=args.storage_state,
        save_storage_state=True,
        lock_file_path=args.lock_file,
        lock_timeout_seconds=args.lock_timeout_seconds,
    )
    scraper.run()


if __name__ == "__main__":
    main()
