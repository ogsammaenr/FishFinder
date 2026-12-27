"""Command-line interface for the balik-tahmin SDM pipeline."""

from __future__ import annotations

import argparse
import json
import logging
import sys

from balik_tahmin.config import check_credentials, load_regions
from balik_tahmin.data.clean_occurrences import run_cleaning
from balik_tahmin.data.fetch_occurrences import fetch_all_occurrences


def _configure_logging(verbose: bool = False) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="balik-tahmin",
        description="Lithognathus mormyrus (mirmir) marine SDM pipeline",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logs")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("check-env", help="Verify environment credentials and configured regions")

    p_fetch = sub.add_parser(
        "fetch-occurrences",
        help="Fetch Lithognathus mormyrus occurrences from GBIF and OBIS",
    )
    p_fetch.add_argument(
        "--regions",
        nargs="+",
        default=None,
        help="Region names from configs/aoi.yaml (default: default_fetch_regions)",
    )
    p_fetch.add_argument(
        "--sources",
        nargs="+",
        choices=["gbif", "obis"],
        default=None,
        help="Occurrence sources to query (default: gbif obis)",
    )

    sub.add_parser(
        "clean-occurrences",
        help="Clean and H3-thin merged occurrences into data/interim/",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _configure_logging(verbose=args.verbose)

    if args.command == "check-env":
        info = {
            "credentials_present": check_credentials(),
            "regions": {k: vars(v) for k, v in load_regions().items()},
        }
        print(json.dumps(info, indent=2, ensure_ascii=False))
        return 0

    if args.command == "fetch-occurrences":
        summary = fetch_all_occurrences(region_names=args.regions, sources=args.sources)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return 0

    if args.command == "clean-occurrences":
        out_path = run_cleaning()
        print(f"Cleaned occurrences written to: {out_path}")
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
