cd sites/states/arizona/yuma && python run.py# Scraping Server

Modular web scraping infrastructure organized by state and county.

## Running a Site

Each site is independently runnable:

```bash
# Run specific county
python -m states.california.los_angeles.run

# Or via CLI
python -m cli.main run california/los_angeles

# Run entire state
python -m cli.main run-state california

# List all sites
python -m cli.main list
```

## Adding a New Site

1. Create folder: `site/states/{state}/{county}/`
2. Copy template files from existing county
3. Implement scraper.py, selectors.py, parser.py
4. Configure config.yaml and schema.json
5. Test with `python -m states.{state}.{county}.run`
