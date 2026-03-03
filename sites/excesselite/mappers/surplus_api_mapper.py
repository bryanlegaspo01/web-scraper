"""Map ExcessElite lead rows into Surplus CreateLeadDto payloads."""

import hashlib
import json
import re
from typing import Any, Dict, List, Tuple


_MONEY_CHARS = re.compile(r"[^0-9.\-]")


def _pick(row: Dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = row.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def _coerce_amount(value: str) -> float:
    if not value:
        return 0.0
    cleaned = _MONEY_CHARS.sub("", value)
    try:
        return float(cleaned)
    except (TypeError, ValueError):
        return 0.0


def _derive_foreclosure_type(row: Dict[str, Any]) -> str:
    raw = _pick(row, "Type of foreclosure", "lead_type", "source").lower()
    if "tax" in raw:
        return "tax"
    if "mortgage" in raw:
        return "mortgage"
    return "unknown"


def _split_name(value: str) -> Tuple[str, str]:
    parts = [item for item in (value or "").strip().split(" ") if item]
    if not parts:
        return "Unknown", ""
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], " ".join(parts[1:])


def map_excesselite_row_to_create_lead_dto(row: Dict[str, Any]) -> Dict[str, Any]:
    """Build a CreateLeadDto payload from a lead row with required sections."""
    autofilled: List[str] = []

    property_address = _pick(row, "Property Street", "address", "property_address")
    if not property_address:
        property_address = "UNKNOWN ADDRESS"
        autofilled.append("property.address")

    source_url = _pick(row, "Source", "source_url", "lead_link")
    case_number = _pick(row, "Case Number", "case_number")
    if not case_number:
        case_number = "UNKNOWN_CASE"
        autofilled.append("case.case_number")

    first_name = _pick(row, "First Name")
    last_name = _pick(row, "Last Name")
    if not first_name:
        owner_name = _pick(row, "owner_name")
        inferred_first, inferred_last = _split_name(owner_name)
        first_name = inferred_first
        if not last_name:
            last_name = inferred_last
    if not first_name:
        first_name = "Unknown"
        autofilled.append("contacts[0].first_name")

    surplus_amount = _coerce_amount(
        _pick(row, "Surplus Amount", "surplus_fund", "amount_available")
    )
    if surplus_amount == 0.0 and _pick(
        row, "Surplus Amount", "surplus_fund", "amount_available"
    ):
        autofilled.append("auction.surplus[0].amount")

    dto = {
        "lead": {
            "source": "excesselite",
            "status": "new",
            "foreclosure_type": _derive_foreclosure_type(row),
        },
        "case": {
            "case_number": case_number,
        },
        "property": {
            "address": property_address,
            "city": _pick(row, "Property City"),
            "state": _pick(row, "Property State", "state"),
            "zip": _pick(row, "Property ZIP Code", "zip"),
            "county": _pick(row, "County", "county"),
        },
        "auction": {
            "date_sold": _pick(row, "Date Sold", "sale_date"),
            "sale_amount": _coerce_amount(_pick(row, "Closing Bid", "sale_amount")),
            "surplus": [
                {
                    "amount": surplus_amount,
                }
            ],
        },
        "contacts": [
            {
                "first_name": first_name,
                "last_name": last_name,
                "phone": _pick(row, "Phone 1"),
                "email": _pick(row, "Email 1"),
            }
        ],
        "resources": [
            {
                "type": "source_url",
                "url": source_url,
            }
        ]
        if source_url
        else [],
        "_meta": {
            "autofilled_fields": autofilled,
        },
    }
    return dto


def build_dedupe_key(dto: Dict[str, Any]) -> str:
    """Build a stable per-run dedupe key from canonical DTO identity fields."""
    lead = dto.get("lead", {}) or {}
    case = dto.get("case", {}) or {}
    prop = dto.get("property", {}) or {}
    resources = dto.get("resources", []) or []

    first_resource = (
        resources[0] if resources and isinstance(resources[0], dict) else {}
    )
    canonical = {
        "source": (lead.get("source") or "").strip().lower(),
        "case_number": (case.get("case_number") or "").strip().lower(),
        "address": (prop.get("address") or "").strip().lower(),
        "state": (prop.get("state") or "").strip().lower(),
        "county": (prop.get("county") or "").strip().lower(),
        "resource_url": (first_resource.get("url") or "").strip().lower(),
    }
    serialized = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
