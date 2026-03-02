"""Standalone runner for Polk County scraper"""

import json
import sys
from pathlib import Path

import yaml

# Add project root to path (4 levels up: polkcountyscraper -> florida -> states -> site -> root)
project_root = Path(__file__).parent.parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from core.browser import create_driver  # noqa: E402
from sites.states.florida.polkcountyscraper.parser import Parser  # noqa: E402
from sites.states.florida.polkcountyscraper.scraper import Scraper  # noqa: E402
from sites.states.florida.polkcountyscraper.serializer import Serializer  # noqa: E402


def main():
    """Run the Polk County scraper"""
    print(f"Running {Path(__file__).parent.name} scraper...")

    # Load configuration
    config_path = Path(__file__).parent / "config.yaml"
    with open(config_path) as f:
        config = yaml.safe_load(f)

    # Create browser driver
    driver = None
    try:
        browser_cfg = {"headless": True, **config.get("browser", {})}
        driver = create_driver(browser_cfg)

        # Run scraper
        scraper = Scraper(config, driver)
        html = scraper.scrape()
        # Parse HTML
        parser = Parser()
        data = parser.parse(html)

        # Serialize output
        serializer = Serializer()
        output = serializer.serialize(data)

        # Print results
        print(f"\nExtracted {len(output['items'])} surplus fund records:")
        print(json.dumps(output, indent=2))

        # Save to file
        output_path = Path(__file__).parent / "output.json"
        with open(output_path, "w") as f:
            json.dump(output, f, indent=2)
        print(f"\nSaved to: {output_path}")

    except Exception as e:
        print(f"Error: {e}")
        import traceback

        traceback.print_exc()
    finally:
        if driver:
            driver.quit()


if __name__ == "__main__":
    main()
