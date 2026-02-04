"""Main CLI entry point"""
import sys
import importlib

def run_site(site_path):
    """Run a specific site scraper

    Args:
        site_path: e.g., 'california/los_angeles'
    """
    # Adjusted to match your folder structure: 'sites', not 'site'
    module_path = f"sites.states.{site_path.replace('/', '.')}.run"
    try:
        module = importlib.import_module(module_path)
        module.main()
    except ImportError as e:
        print(f"Error: Could not find site '{site_path}'")
        print(f"Details: {e}")
        sys.exit(1)

def main():
    """CLI entry point"""
    if len(sys.argv) < 2:
        print("Usage: python -m cli.main <command> [args]")
        print("Commands: run, list")
        sys.exit(1)

    command = sys.argv[1]

    if command == 'run' and len(sys.argv) == 3:
        run_site(sys.argv[2])
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)

if __name__ == '__main__':
    main()
