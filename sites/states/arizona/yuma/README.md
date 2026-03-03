# Yuma County (Arizona) Excess Proceeds Scraper

## Overview

Scrapes 3 CSV documents from the Yuma County Treasurer's excess proceeds page and combines them into a single JSON output.

## Source Data

**URL:** https://www.yumacountyaz.gov/government/treasurer/excess-proceeds

**Documents:**

1. **Affidavit of State Deeded Property Ownership (Excess Proceeds)**
   - CSV Format: [Document structure to be determined after first run]
2. **State Deeded Sale Excess Proceeds**
   - CSV Format: [Document structure to be determined after first run]
3. **Trustee Sale Excess Proceeds**
   - CSV Format: [Document structure to be determined after first run]

## Field Mapping

The parser combines all 3 CSVs into a unified schema (6 fields):

| Schema Field       | CSV Column | Notes                                |
| ------------------ | ---------- | ------------------------------------ |
| sale_date          | TBD        | [Update after inspecting actual CSV] |
| tax_deed_number    | TBD        |                                      |
| certificate_number | TBD        |                                      |
| amount_available   | TBD        |                                      |
| previous_owner     | TBD        |                                      |
| property_id        | TBD        |                                      |

## Running the Scraper

```bash
python -m cli.main run arizona/yuma
```

Or directly:

```bash
python sites/states/arizona/yuma/run.py
```

## Output Location

JSON output: `data/arizona/yuma/YYYY-MM-DD.json`

## Known Issues

- [Document any quirks discovered during implementation]

## Testing Checklist

- [ ] Run scraper without errors
- [ ] Verify JSON output exists
- [ ] Validate against schema.json
- [ ] Spot-check 1-2 records from each CSV are in output
- [ ] Verify total item count = sum of all 3 CSVs
