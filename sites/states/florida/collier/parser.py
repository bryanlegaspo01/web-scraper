from core.base.parser import BaseParser
import io
import re
import pdfplumber


class CollierParser(BaseParser):
    STRICT_DATE_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")
    DATE_RE = re.compile(r"^\d{1,2}/\d{1,2}/\d{4}$")
    MONEY_RE = re.compile(r"\$\s*[\d,]+\.\d{2}")
    PROP_RE = re.compile(r"^\d{10,11}$")
    ADDR_START_RE = re.compile(r"^(?:\d{1,6}|P\.?O\.?)$", re.IGNORECASE)
    ZIP_RE = re.compile(r"^\d{5}(?:-\d{4})?$")

    _US_STATES = {
        "AL",
        "AK",
        "AZ",
        "AR",
        "CA",
        "CO",
        "CT",
        "DE",
        "FL",
        "GA",
        "HI",
        "ID",
        "IL",
        "IN",
        "IA",
        "KS",
        "KY",
        "LA",
        "ME",
        "MD",
        "MA",
        "MI",
        "MN",
        "MS",
        "MO",
        "MT",
        "NE",
        "NV",
        "NH",
        "NJ",
        "NM",
        "NY",
        "NC",
        "ND",
        "OH",
        "OK",
        "OR",
        "PA",
        "RI",
        "SC",
        "SD",
        "TN",
        "TX",
        "UT",
        "VT",
        "VA",
        "WA",
        "WV",
        "WI",
        "WY",
        "DC",
    }

    def _is_us_state(self, tok: str) -> bool:
        return tok.upper() in self._US_STATES

    def _extract_page_text(self, page) -> str:
        return page.extract_text(x_tolerance=2, y_tolerance=3) or ""

    def _split_into_records(self, text: str) -> list:
        text = re.sub(r"[^\S\n]+", " ", text)
        records = []
        current = []

        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            first = line.split()[0]
            if self.STRICT_DATE_RE.match(first):
                if current:
                    records.append(" ".join(current))
                current = [line]
            elif current:
                current.append(line)

        if current:
            records.append(" ".join(current))
        return records

    def _parse_record(self, record: str):
        tokens = record.split()
        if not tokens:
            return None

        sale_date = tokens[0]
        if not self.STRICT_DATE_RE.match(sale_date):
            return None

        property_id = ""
        prop_idx = None
        for i in range(len(tokens) - 1, -1, -1):
            if self.PROP_RE.match(tokens[i]):
                property_id = tokens[i]
                prop_idx = i
                break

        unclaimed_surplus = ""
        surplus_end_idx = None
        full_text = " ".join(tokens)
        m = self.MONEY_RE.search(full_text)
        if m:
            unclaimed_surplus = re.sub(r"\$\s+", "$", m.group(0))
            pos = 0
            for i, tok in enumerate(tokens):
                tok_start = full_text.index(tok, pos)
                tok_end = tok_start + len(tok)
                if tok_end >= m.end():
                    surplus_end_idx = i
                    break
                pos = tok_end

        start_idx = (surplus_end_idx + 1) if surplus_end_idx is not None else 2
        end_idx = prop_idx if prop_idx is not None else len(tokens)
        window = tokens[start_idx:end_idx]

        titleholder_tokens = []
        addr_seen = False
        i = 0

        while i < len(window):
            tok = window[i]

            if self.DATE_RE.match(tok):
                i += 1
                continue

            if re.match(r"^\d{1,2}(?:st|nd|rd|th)$", tok, re.IGNORECASE):
                if i + 1 < len(window) and re.match(r"^[Cc]laim$", window[i + 1]):
                    i += 2
                    while i < len(window):
                        w = window[i]
                        if (
                            w.isupper()
                            and len(w) > 1
                            and not self.ADDR_START_RE.match(w)
                        ):
                            break
                        if self.ADDR_START_RE.match(w):
                            break
                        i += 1
                    continue

            # FIX: if address-start appears, mark addr_seen then stop
            if titleholder_tokens and self.ADDR_START_RE.match(tok):
                addr_seen = True
                break

            # Stop when we hit STATE + ZIP after address has started (usually end of address)
            if (
                titleholder_tokens
                and addr_seen
                and re.match(r"^[A-Z]{2}$", tok)
                and self._is_us_state(tok)
            ):
                next_tok = window[i + 1] if i + 1 < len(window) else ""
                if self.ZIP_RE.match(next_tok):
                    break

            titleholder_tokens.append(tok)
            i += 1

        legal_titleholder = " ".join(titleholder_tokens).strip()
        if not legal_titleholder or not re.search(r"[A-Za-z]", legal_titleholder):
            legal_titleholder = ""

        return {
            "sale_date": sale_date,
            "unclaimed_surplus": unclaimed_surplus,
            "legal_titleholder": legal_titleholder,
            "property_id": property_id,
        }

    def parse(self, pdf_bytes: bytes) -> dict:
        items = []

        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages:
                text = self._extract_page_text(page)
                if not text:
                    continue

                for record in self._split_into_records(text):
                    parsed = self._parse_record(record)
                    if parsed and parsed["sale_date"]:
                        items.append(parsed)

        return {
            "items": items,
            "metadata": {
                "source": "Collier County Clerk",
                "county": "collier",
                "state": "florida",
                "total_records": len(items),
            },
        }
