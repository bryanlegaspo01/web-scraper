# Ruff Linting Guide

**Always run Ruff before pushing code.** This project uses [Ruff](https://docs.astral.sh/ruff/) for linting and formatting.

## Before Pushing

Run these commands from the project root:

```bash
ruff check . --fix    # Fix linting issues
ruff format .         # Format code
```

## Installation

```bash
pip install -r requirements.txt
```

## Checking Without Auto-Fix

```bash
ruff check .              # Check for linting issues
ruff format --check .     # Check formatting without changes
```

## Common Issues

- **Import sorting**: Automatically handled by Ruff
- **Line length**: Default 88 characters
- **Unused imports**: Remove or comment out

## CI/CD

Ruff runs automatically on all PRs. Failing checks will block merging.
