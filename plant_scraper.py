from __future__ import annotations

import argparse
import logging
import time
from pathlib import Path

from scraper_utils import (
    BASE_URL,
    ScraperConfig,
    build_session,
    configure_logging,
    fetch_html,
    parse_herb_detail,
    parse_herb_index,
    within_letter_range,
    write_csv,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Scrape Planet Ayurveda herb data into CSV files. "
            "Use index mode for names/URLs or detailed mode for full herb records."
        )
    )
    parser.add_argument(
        "--mode",
        choices=["index", "detailed"],
        default="detailed",
        help="Scrape only the herb index or scrape detailed herb pages.",
    )
    parser.add_argument("--start-letter", default="A", help="First letter to include in detailed mode.")
    parser.add_argument("--end-letter", default="Z", help="Last letter to include in detailed mode.")
    parser.add_argument("--limit", type=int, default=0, help="Optional maximum number of herbs to scrape in detailed mode.")
    parser.add_argument(
        "--output",
        default="",
        help="Path to the output CSV. If omitted, a mode-specific default path is used.",
    )
    parser.add_argument("--timeout", type=int, default=20, help="Per-request timeout in seconds.")
    parser.add_argument("--retries", type=int, default=3, help="How many times to retry failed requests.")
    parser.add_argument(
        "--pause-seconds",
        type=float,
        default=1.0,
        help="Pause between detail-page requests in detailed mode.",
    )
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging.")
    return parser.parse_args()


def resolve_output_path(mode: str, output: str) -> Path:
    if output:
        return Path(output)
    if mode == "index":
        return Path("outputs/herbs_index.csv")
    return Path("outputs/herbs_detailed.csv")


def scrape_index(config: ScraperConfig, output_path: Path) -> int:
    with build_session() as session:
        logging.info("Fetching herb index from %s", BASE_URL)
        html = fetch_html(session, BASE_URL, config)
        herbs = parse_herb_index(html)

    if not herbs:
        logging.warning("No herbs were found. Check the site structure before re-running.")
        return 0

    write_csv(herbs, ["Name", "URL"], output_path)
    logging.info("Saved %s herb entries to %s", len(herbs), output_path.resolve())
    return len(herbs)


def scrape_detailed(
    config: ScraperConfig,
    output_path: Path,
    start_letter: str,
    end_letter: str,
    limit: int,
) -> int:
    with build_session() as session:
        logging.info("Fetching herb index from %s", BASE_URL)
        html = fetch_html(session, BASE_URL, config)
        herb_index = parse_herb_index(html)

        selected_herbs = [
            herb
            for herb in herb_index
            if within_letter_range(herb["Name"], start_letter, end_letter)
        ]

        if limit > 0:
            selected_herbs = selected_herbs[:limit]

        logging.info(
            "Preparing to scrape %s herbs from %s to %s",
            len(selected_herbs),
            start_letter.upper(),
            end_letter.upper(),
        )

        detailed_rows: list[dict[str, str]] = []
        for position, herb in enumerate(selected_herbs, start=1):
            logging.info("[%s/%s] Scraping %s", position, len(selected_herbs), herb["Name"])
            try:
                detail_html = fetch_html(session, herb["URL"], config)
                detail_row = parse_herb_detail(detail_html)
                detail_row["Name"] = herb["Name"]
                detail_row["URL"] = herb["URL"]
                detailed_rows.append(detail_row)
            except Exception as exc:  # pragma: no cover - CLI resilience path
                logging.error("Failed to scrape %s (%s): %s", herb["Name"], herb["URL"], exc)

            if position < len(selected_herbs) and config.request_pause_seconds > 0:
                time.sleep(config.request_pause_seconds)

    if not detailed_rows:
        logging.warning("No detailed records were collected.")
        return 0

    write_csv(
        detailed_rows,
        ["Name", "URL", "Description", "Benefits", "Uses"],
        output_path,
    )
    logging.info("Saved %s detailed herb entries to %s", len(detailed_rows), output_path.resolve())
    return len(detailed_rows)


def main() -> None:
    args = parse_args()
    configure_logging(verbose=args.verbose)

    config = ScraperConfig(
        timeout=args.timeout,
        retries=args.retries,
        request_pause_seconds=args.pause_seconds,
    )
    output_path = resolve_output_path(args.mode, args.output)

    if args.mode == "index":
        scrape_index(config, output_path)
        return

    scrape_detailed(
        config=config,
        output_path=output_path,
        start_letter=args.start_letter,
        end_letter=args.end_letter,
        limit=args.limit,
    )


if __name__ == "__main__":
    main()
