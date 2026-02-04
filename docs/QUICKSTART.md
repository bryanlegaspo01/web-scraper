# Quick Start Guide

## Initial Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
# Edit .env with your credentials
```

## Running Scrapers

### Individual County
```bash
# Method 1: Direct module execution
<<<<<<< Updated upstream
python -m site.states.california.los_angeles.run
=======
python -m sites.states.california.los_angeles.run
>>>>>>> Stashed changes

# Method 2: Via CLI
python -m cli.main run california/los_angeles

# Other examples
<<<<<<< Updated upstream
python -m site.states.ohio.example_county.run
python -m site.states.florida.miami_dade.run
=======
python -m sites.states.ohio.example_county.run
python -m sites.states.florida.miami_dade.run
>>>>>>> Stashed changes
```

### Multiple Sites
```bash
# Run all sites via script
./scheduler/scripts/run_all.sh
```

## Adding a New County

### 1. Create Directory Structure
```bash
<<<<<<< Updated upstream
mkdir -p site/states/new_state/new_county
cd site/states/new_state/new_county
```

### 2. Copy Template Files
Use `states/california/los_angeles/` as template:
```bash
cp -r states/california/los_angeles/* states/new_state/new_county/
```

### 3. Update Configuration
Edit `site/states/new_state/new_county/config.yaml`:
=======
mkdir -p sites/states/new_state/new_county
cd sites/states/new_state/new_county
```

### 2. Copy Template Files
Use `sites/states/california/los_angeles/` as template:
```bash
cp -r sites/states/california/los_angeles/* sites/new_state/new_county/
```

### 3. Update Configuration
Edit `sites/states/new_state/new_county/config.yaml`:
>>>>>>> Stashed changes
```yaml
site:
  name: New County
  state: new_state
  county: new_county
  url: https://newcounty.gov/surplus
  enabled: true
```

### 4. Implement Components

**selectors.py** - Define CSS/XPath selectors:
```python
class Selectors:
    ITEM_LIST = "div.surplus-item"
    ITEM_TITLE = "h3.title"
    ITEM_PRICE = "span.price"
```

**scraper.py** - Implement navigation logic:
```python
from core.base.scraper import BaseScraper
from .selectors import Selectors

class NewCountyScraper(BaseScraper):
    def scrape(self):
        self.driver.get(self.config['site']['url'])
        # Your scraping logic here
        return raw_data
```

**parser.py** - Extract and normalize data:
```python
from core.base.parser import BaseParser

class NewCountyParser(BaseParser):
    def parse(self, html):
        # Parse HTML to normalized format
        return {'items': [...]}
```

**serializer.py** - Format for backend:
```python
class NewCountySerializer:
    def serialize(self, data):
        # Transform to backend schema
        return formatted_data
```

### 5. Test
```bash
<<<<<<< Updated upstream
python -m states.new_state.new_county.run
=======
python -m sites.states.new_state.new_county.run
>>>>>>> Stashed changes
```

## Project Organization

### By Feature
- **Core Framework**: `core/` - Shared utilities (browser, logging, exceptions)
- **Base Classes**: `core/base/` - Abstract classes to extend
<<<<<<< Updated upstream
- **Scrapers**: `site/states/{state}/{county}/` - County surplus sites
- **Enrichment**: `site/enrichment/{site_name}/` - OSINT and data enrichment sites
=======
- **Scrapers**: `sites/states/{state}/{county}/` - County surplus sites
- **Enrichment**: `sites/enrichment/{site_name}/` - OSINT and data enrichment sites
>>>>>>> Stashed changes
- **CLI**: `cli/main.py` - Command-line interface
- **Scheduling**: `scheduler/` - Cron jobs and automation

### By State/County
Each scraper is self-contained with:
- Configuration (`config.yaml`)
- Selectors (`selectors.py`)
- Scraping logic (`scraper.py`)
- Parser (`parser.py`)
- Backend serializer (`serializer.py`)
- Data schema (`schema.json`)
- Standalone runner (`run.py`)
- Documentation (`README.md`)

## Data Flow

```
URL → scraper.py → raw HTML
    → parser.py → normalized dict
    → serializer.py → backend format
    → backend API
```

## Configuration Inheritance

```
Global (config/)
    ↓
<<<<<<< Updated upstream
State (site/states/{state}/config.yaml)
    ↓
County (site/states/{state}/{county}/config.yaml)
=======
State (sites/states/{state}/config.yaml)
    ↓
County (sites/states/{state}/{county}/config.yaml)
>>>>>>> Stashed changes
```

## Output Structure

Data and logs mirror the state/county hierarchy:
```
data/
  california/
    los_angeles/
      2026-02-03.json
  ohio/
    example_county/
      2026-02-03.json

logs/
  california/
    los_angeles/
      2026-02-03.log
```

## Best Practices

1. **Keep scrapers independent** - Each should run standalone
2. **Use base classes** - Extend `BaseScraper` and `BaseParser`
3. **Centralize selectors** - Keep all selectors in `selectors.py`
4. **Document changes** - Update README.md for each county
5. **Test independently** - Each scraper should have its own tests
6. **Config over code** - Use YAML for site-specific settings
