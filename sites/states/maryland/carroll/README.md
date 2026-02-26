# Carroll County, MD Scraper

Scraper for the Carroll County surplus funds list.

## Target URL
[https://www.carrollcountymd.gov/government/directory/comptroller/collectionstaxes/surplus-funds-list/](https://www.carrollcountymd.gov/government/directory/comptroller/collectionstaxes/surplus-funds-list/)

## Scraped Attributes

| Attribute | Description |
|-----------|-------------|
| `property_id` | Unique identifier for the property |
| `first_name` | First name associated with the record |
| `last_name` | Last name associated with the record |
| `date_sold` | Date the property was sold |
| `date_transferred` | Date the property was transferred |
| `bid` | Bid amount |
| `deposit` | Deposit amount paid |
| `balance_owed` | Remaining balance owed |
| `premise` | Address or location of the property |
| `legal_description` | Legal description of the property |
| `current_owner` | Current owner of the property |
| `comment` | Additional notes or comments from the county |

## Running the Scraper

To run this scraper independently:

```bash
python -m sites.states.maryland.carroll.run
```

Or via the central CLI:

```bash
python -m cli.main run maryland/carroll
```

## Output Structure

The scraper saves a JSON file named by the current date in the following directory:
`data/maryland/carroll/YYYY-MM-DD.json`
