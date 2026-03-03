"""Main CLI entry point"""

import sys
import importlib
from pathlib import Path


def run_site(site_path):
    """Run a specific site scraper

    Args:
        site_path: e.g., 'nevada/clark'
    """
    # Fix: Point directly to sites.{state}.{county}.run
    module_path = f"sites.states.{site_path.replace('/', '.')}.run"
    try:
        module = importlib.import_module(module_path)
        module.main()
    except ImportError as e:
        print(f"Error: Could not find site '{site_path}'")
        print(f"Details: {e}")
        sys.exit(1)


def list_sites():
    """List all available sites"""
    # Fix: Path is now projects_root/sites/
    base_path = Path(__file__).resolve().parent.parent / "sites" / "states"
    if not base_path.exists():
        print("No sites found.")
        return

    print("Available sites:")
    for state in sorted(base_path.iterdir()):
        # Ignore the core folder and hidden files
        if state.is_dir() and not state.name.startswith("__") and state.name != "core":
            for county in sorted(state.iterdir()):
                if county.is_dir() and not county.name.startswith("__"):
                    print(f"  {state.name}/{county.name}")


def main():
    """CLI entry point"""
    if len(sys.argv) < 2:
        print("Usage: python -m cli.main <command> [args]")
        print("Commands: run, list")
        sys.exit(1)

    command = sys.argv[1]

    if command == "run" and len(sys.argv) == 3:
        run_site(sys.argv[2])
    elif command == "list":
        list_sites()
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
