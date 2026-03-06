import argparse
from .key_store import generate_api_key, revoke_api_key
from core.logger import get_logger

logger = get_logger(__name__, log_file="logs/keys.log")


def main():
    parser = argparse.ArgumentParser(description="Manage API keys")
    subparsers = parser.add_subparsers(dest="command")

    # Create
    create_parser = subparsers.add_parser("create")
    create_parser.add_argument("--name", required=True)
    create_parser.add_argument("--owner", required=True)

    # Revoke
    revoke_parser = subparsers.add_parser("revoke")
    revoke_parser.add_argument("--key", required=True)

    args = parser.parse_args()

    if args.command == "create":
        key = generate_api_key(args.name, args.owner)
        logger.info(f"API key created: {args.name} / {args.owner}")
        print("\n✅ API Key Generated (store this safely):\n")
        print(key)

    elif args.command == "revoke":
        success = revoke_api_key(args.key)
        if success:
            print("✅ Key revoked.")
            logger.info(f"API key revoked: {args.key} - success: {success}")
        else:
            print("❌ Key not found.")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
