# Lucas County (OH) PDF Scraper

## Overview

This folder contains a PDF-based scraper for Lucas County (Ohio).

## Running

```bash
# Direct
python -m sites.states.ohio.lucas.run

# Via CLI
python -m cli.main run ohio/lucas
```

## Configuration
Edit `config.yaml` for site-specific settings (page or direct PDF link).

## Notes
- `run.py` downloads a PDF, extracts text, and uses `parser.py` to split
	the document into blocks for downstream processing.
```