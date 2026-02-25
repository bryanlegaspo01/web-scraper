# Decodo Proxy Test Scraper

This is a sample scraper designed to test Playwright integration with Decodo proxies.

## Configuration

The scraper is configured via `config.yaml`.

```yaml
browser:
  engine: playwright
  browser: chromium
  headless: false

proxy:
  provider: decodo
  host: us.decodo.com
  port: 10001
  username: YOUR_USERNAME
  password: YOUR_PASSWORD
```

## Running

```bash
python -m sites.enrichment.true_people_search.run
```

## Structure

- `run.py`: Entry point. Initializes the proxy configuration and launches the scraper.
- `scraper.py`: Contains the `DecodoTestScraper` class which uses the core browser factory.
- `config.yaml`: Configuration settings.

## Integration

The proxy logic uses `core.proxy.decodo.DecodoProxy` to format credentials into a Playwright-compatible dictionary.
