# Polk County Surplus Funds Scraper

Web scraper for the Polk County Clerk's Tax Deed Surplus Funds List.

## Data Source

**URL:** https://www.polkclerkfl.gov/280/Surplus-Funds-List

## Extracted Fields

| Field | Description |
|-------|-------------|
| `sale_date` | Date of the tax deed sale |
| `tax_deed_number` | Unique identifier for the tax deed |
| `certificate_number` | Tax certificate number |
| `amount_available` | Surplus funds amount (parsed as float) |
| `previous_owner` | Name of the former property owner |
| `property_id` | Parcel identification number |

## Usage

### Standalone Execution

```bash
cd site/states/florida/polkcountyscraper
python run.py
```

### As Module

```python
from site.states.florida.polkcountyscraper import Scraper, Parser
from core.browser import create_driver
import yaml

# Load config
with open('config.yaml', 'r') as f:
    config = yaml.safe_load(f)

# Create driver and scrape
driver = create_driver({'headless': True})
scraper = Scraper(config, driver)
html = scraper.scrape()

# Parse results
parser = Parser()
data = parser.parse(html)

driver.quit()
```

## Output Format

```json
{
  "items": [
    {
      "sale_date": "2025-01-15",
      "tax_deed_number": "2024-TD-001234",
      "certificate_number": "2023-000567",
      "amount_available": 15432.50,
      "previous_owner": "John Doe",
      "property_id": "12-34-56-789012-345678"
    }
  ]
}
```

## Notes

- Requires Selenium WebDriver and Chrome/Chromium browser
- CSS selectors in `selectors.py` may need adjustment based on website updates
- Currency values are automatically cleaned and converted to floats
