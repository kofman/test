#!/usr/bin/env python3
"""
Prospecting agent CLI — find software vendors that need data migration tools.

Usage:
    python main.py prospect                          # run with default prompt
    python main.py prospect "find 5 healthcare SaaS companies"
    python main.py list
    python main.py stats
"""
import argparse
import os
import sys

from dotenv import load_dotenv

import agent
import db


# ── commands ──────────────────────────────────────────────────────────────────

def cmd_prospect(args: argparse.Namespace) -> None:
    db.init_db()
    instructions = " ".join(args.query) if args.query else None
    if instructions and not args.quiet:
        print(f"Instructions: {instructions}\n")
    if not args.quiet:
        print("Starting prospecting session…\n")

    new_companies = agent.run(instructions=instructions, verbose=not args.quiet)

    print(f"\n{'─' * 50}")
    print(f"Session complete — {len(new_companies)} new prospect(s) registered.")
    for name in new_companies:
        print(f"  + {name}")


def cmd_list(args: argparse.Namespace) -> None:
    db.init_db()
    companies = db.list_companies(limit=args.limit)
    total = db.get_count()
    if not companies:
        print("Registry is empty.")
        return
    print(f"Prospects ({total} total)\n")
    for c in companies:
        print(f"  {c['name']}")
        if c.get("industry"):
            print(f"    Industry : {c['industry']}")
        if c.get("website"):
            print(f"    Website  : {c['website']}")
        if c.get("size_estimate"):
            print(f"    Size     : {c['size_estimate']}")
        if c.get("why_prospect"):
            print(f"    Why      : {c['why_prospect']}")
        print()


def cmd_stats(_args: argparse.Namespace) -> None:
    db.init_db()
    print(f"Total prospects in registry: {db.get_count()}")


# ── entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    load_dotenv()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY is not set.", file=sys.stderr)
        print("Copy .env.example to .env and add your key.", file=sys.stderr)
        sys.exit(1)

    parser = argparse.ArgumentParser(
        description="Prospecting agent — find software vendors that need data migration tools"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # prospect
    p = sub.add_parser("prospect", help="Run a prospecting session")
    p.add_argument(
        "query",
        nargs="*",
        help="Optional search instructions (e.g. 'find healthcare SaaS companies')",
    )
    p.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress agent output (only show final summary)",
    )

    # list
    p = sub.add_parser("list", help="List registered prospects")
    p.add_argument(
        "-n", "--limit",
        type=int,
        default=50,
        help="Maximum number of entries to show (default 50)",
    )

    # stats
    sub.add_parser("stats", help="Show registry statistics")

    args = parser.parse_args()
    {"prospect": cmd_prospect, "list": cmd_list, "stats": cmd_stats}[args.command](args)


if __name__ == "__main__":
    main()
