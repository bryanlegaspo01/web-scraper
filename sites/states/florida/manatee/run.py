import yaml
import json
import csv
from pathlib import Path
from datetime import datetime
import os
from dotenv import load_dotenv
from core.logger import get_logger
from .scraper import ManateeScraper, RealTDMEnricher, PAOEnricher
from .parser import ManateeParser
from .serializer import ManateeSerializer


def main():
    load_dotenv()
    base_path = Path(__file__).parent
    with open(base_path / "config.yaml") as f:
        config = yaml.safe_load(f)

    logger = get_logger("florida.manatee")
    logger.info("Starting Manatee County scraper")

    # ── Resolve environment variables inside config ────────────────────
    realtdm_cfg = config.get("realtdm", {})

    if realtdm_cfg.get("chrome_user_data_dir") == "${CHROME_USER_DATA_DIR}":
        realtdm_cfg["chrome_user_data_dir"] = os.getenv(
            "CHROME_USER_DATA_DIR", ""
        )

    if realtdm_cfg.get("chrome_profile") == "${CHROME_PROFILE}":
        realtdm_cfg["chrome_profile"] = os.getenv(
            "CHROME_PROFILE", "Default"
        )

    try:
        # ── Phase 1: Static scrape ────────────────────────────────────────
        logger.info("Phase 1: fetching static Manatee County page")
        scraper  = ManateeScraper(config)
        raw_html = scraper.scrape()
        parser   = ManateeParser()
        parsed   = parser.parse(raw_html)
        items    = parsed.get("items", [])
        logger.info(f"Phase 1 complete — {len(items)} records parsed")

        realtdm_enabled = config.get("realtdm", {}).get("enabled", False)
        pao_enabled     = config.get("pao",     {}).get("enabled", False)

        # One Chrome session for both Phase 2 and Phase 3
        realtdm = RealTDMEnricher(config)
        realtdm.start_driver()

        try:
            # ── Phase 2: RealTDM — collect all parcel IDs ─────────────────
            if realtdm_enabled:
                logger.info("Phase 2: scraping parcel IDs from RealTDM")
                items = realtdm.enrich_items(items)

                ok      = sum(1 for i in items if i.get("enrichment_status") == "ok")
                failed  = sum(1 for i in items if i.get("enrichment_status") == "failed")
                skipped = sum(1 for i in items if i.get("enrichment_status") == "skipped")
                logger.info(
                    f"Phase 2 complete — ok={ok}, failed={failed}, skipped={skipped}"
                )
            else:
                logger.info("Phase 2: RealTDM disabled — skipping")
                for item in items:
                    item.setdefault("parcel_id",         "")
                    item.setdefault("enrichment_status", "skipped")

            # ── Phase 3: PAO — open new tab, search each parcel ID ────────
            if pao_enabled:
                logger.info(
                    "Phase 3: opening PAO tab and scraping "
                    "situs address + sale price"
                )
                # Reuse the exact same Chrome driver — no new browser
                pao   = PAOEnricher(config, driver=realtdm.get_driver())
                items = pao.enrich_items(items)

                ok      = sum(1 for i in items if i.get("pao_status") == "ok")
                failed  = sum(1 for i in items if i.get("pao_status") == "failed")
                skipped = sum(1 for i in items if i.get("pao_status") == "skipped")
                logger.info(
                    f"Phase 3 complete — ok={ok}, failed={failed}, skipped={skipped}"
                )
            else:
                logger.info("Phase 3: PAO disabled — skipping")
                for item in items:
                    item.setdefault("situs_address", "")
                    item.setdefault("sale_price",    "")
                    item.setdefault("pao_status",    "skipped")

        finally:
            # Always quit Chrome after both phases are done
            realtdm.quit_driver()

        parsed["items"] = items

        # ── Serialize ─────────────────────────────────────────────────────
        serializer = ManateeSerializer()
        final      = serializer.serialize(parsed)
        logger.info(f"Serialized {len(final.get('items', []))} records")

        # ── Persist JSON ──────────────────────────────────────────────────
        output_dir = Path(config["output"]["data_dir"])
        output_dir.mkdir(parents=True, exist_ok=True)
        today = datetime.now().strftime("%Y-%m-%d")

        json_file = output_dir / f"{today}.json"
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(final, f, indent=2, ensure_ascii=False)
        logger.info(f"JSON saved → {json_file}")

        # ── Persist CSV ───────────────────────────────────────────────────
        csv_file = output_dir / f"{today}.csv"
        if final.get("items"):
            fieldnames = list(final["items"][0].keys())
            with open(csv_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(final["items"])
            logger.info(f"CSV  saved → {csv_file}")

        return final

    except Exception as exc:
        logger.error(f"Fatal error: {exc}")
        raise


if __name__ == "__main__":
    main()