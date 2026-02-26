import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

_SITE_DIR     = Path(__file__).parent
_PROJECT_ROOT = _SITE_DIR.parents[3]

_REQUIRED_FIELDS = (
    "owner_name",
    "address",
    "mailing_address",
    "surplus_fund_amount",
    "latest_sale_date",
    "latest_sale_price",
    "parcel_number",
)


class MontgomerySerializer:

    def serialize(self, raw_records: list[dict]) -> list[dict]:
        now = datetime.now(timezone.utc).isoformat()
        return [self._to_schema(r, now) for r in raw_records]

    def save(self, records: list[dict], config: dict) -> None:
        json_path    = _PROJECT_ROOT / config["output"]["json"]
        csv_path     = _PROJECT_ROOT / config["output"]["csv"]
        local_output = _SITE_DIR / "output.json"

        existing = self._load_existing(json_path)
        complete_existing   = [r for r in existing if self._is_complete(r)]
        incomplete_existing = [r for r in existing if not self._is_complete(r)]

        complete_keys = {r["case_number"] for r in complete_existing if r.get("case_number")}

        if incomplete_existing:
            print(
                f"[serializer] {len(incomplete_existing)} incomplete record(s) on disk "
                f"will be replaced by fresh scrape data."
            )

        new_records  = []
        skipped      = 0
        for r in records:
            cn = r.get("case_number")
            if not cn:
                continue
            if cn in complete_keys:
                skipped += 1
            else:
                new_records.append(r)

        if skipped:
            print(f"[serializer] Skipped {skipped} already-complete duplicate(s).")

        merged = complete_existing + new_records

        # Write all three outputs
        json_path.parent.mkdir(parents=True, exist_ok=True)
        with json_path.open("w", encoding="utf-8") as fh:
            json.dump(merged, fh, indent=2, ensure_ascii=False)
        print(
            f"[serializer] JSON saved -> {json_path}  "
            f"({len(new_records)} new/updated, {len(merged)} total)"
        )

        csv_path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(merged).to_csv(csv_path, index=False)
        print(
            f"[serializer] CSV saved  -> {csv_path}  "
            f"({len(new_records)} new/updated, {len(merged)} total)"
        )

        local_output.parent.mkdir(parents=True, exist_ok=True)
        with local_output.open("w", encoding="utf-8") as fh:
            json.dump(merged, fh, indent=2, ensure_ascii=False)
        print(f"[serializer] Local copy -> {local_output}")

    def load_complete_case_numbers(self, config: dict) -> set[str]:
        # Return the set of case numbers that are already fully scraped on disk

        json_path = _PROJECT_ROOT / config["output"]["json"]
        existing  = self._load_existing(json_path)
        complete  = {
            r["case_number"]
            for r in existing
            if r.get("case_number") and self._is_complete(r)
        }
        if complete:
            print(f"[serializer] {len(complete)} complete record(s) found on disk — will be skipped.")
        return complete

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _is_complete(record: dict) -> bool:
        """Return True only if every required data field is non-null and non-empty."""
        return all(
            record.get(field) not in (None, "", "NOT FOUND")
            for field in _REQUIRED_FIELDS
        )

    @staticmethod
    def _load_existing(json_path: Path) -> list[dict]:
        """Load records already saved to disk; returns [] if missing or corrupt."""
        if not json_path.exists():
            return []
        try:
            with json_path.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            print(
                f"[serializer] WARNING: Could not read existing output at {json_path}"
                " — starting fresh."
            )
            return []

    @staticmethod
    def _to_schema(raw: dict, scraped_at: str) -> dict:
        """Map a raw scraper dict to the 8 output columns."""
        return {
            "case_number":         raw.get("case_number"),
            "owner_name":          raw.get("defendant_name") or raw.get("owner_name"),
            "address":             raw.get("address"),
            "mailing_address":     raw.get("mailing_address"),
            "surplus_fund_amount": raw.get("surplus_fund_amount"),
            "latest_sale_date":    raw.get("latest_sale_date"),
            "latest_sale_price":   raw.get("latest_sale_price"),
            "parcel_number":       raw.get("parcel_number"),
            "scraped_at":          scraped_at,
        }