# Broward County, FL Scraper

Scraper for the Broward County deed auction results.

## Target URL
[https://broward.deedauction.net/reports/total_sales](https://broward.deedauction.net/reports/total_sales)

## Scraped Attributes

| Attribute | Description |
|-----------|-------------|
| `tax_deed_number` | Unique tax deed identifier |
| `parcel_id` | Parcel identification number |
| `homestead` | Homestead status (Yes/No) |
| `sale_date` | Date the property was sold |
| `opening_bid` | Starting bid amount |
| `winning_bid` | Final winning bid amount (null if no bid) |
| `surplus_funds` | Calculated surplus (Winning Bid - Opening Bid) |
| `notes` | Additional notes (e.g., "No Bids", "Reneged") |

## Running the Scraper

To run this scraper independently:

```bash
python -m sites.states.florida.broward.run
```

Or via the central CLI:

```bash
python -m cli.main run florida/broward
```

## Output Structure

The scraper saves a JSON file named by the current date in the following directory:
`data/florida/broward/YYYY-MM-DD.json`
