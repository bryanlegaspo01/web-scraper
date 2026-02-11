import re


class MontgomeryParser:
    """
    Parses rows like:
    2019 CV 05230 MIDFIRST BANK vs CHRISTOPHER C CARTER  $18,905.28
    """

    ROW_PATTERN = re.compile(
        r'^(\d{4}\s+CV\s+\d{5})\s+(.*?)\s+\$(\d{1,3}(?:,\d{3})*\.\d{2})$'
    )

    def parse(self, pdf_text):
        lines = [l.strip() for l in pdf_text.split("\n") if l.strip()]
        items = []

        buffer = ""

        for line in lines:
            # Join wrapped lines
            if re.match(r'^\d{4}\s+CV', line):
                buffer = line
            else:
                buffer += " " + line

            match = self.ROW_PATTERN.match(buffer)
            if match:
                case_number = match.group(1)
                caption = match.group(2)
                amount = match.group(3)

                items.append({
                    "case_number": case_number,
                    "caption": caption,
                    "excess_funds": f"${amount}"
                })
                buffer = ""

        return {
            "items": items,
            "metadata": {
                "source": "Montgomery County Clerk of Courts",
                "county": "montgomery",
                "state": "ohio",
                "total_records": len(items)
            }
        }