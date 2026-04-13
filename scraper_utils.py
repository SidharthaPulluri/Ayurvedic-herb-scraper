from __future__ import annotations

import csv
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import requests
from bs4 import BeautifulSoup, Tag
from requests import Response, Session
from requests.exceptions import RequestException

BASE_URL = "https://www.planetayurveda.com/herbs-a-to-z/"
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    )
}
DEFAULT_TIMEOUT = 20
DEFAULT_RETRIES = 3
DEFAULT_BACKOFF_SECONDS = 1.5


@dataclass(slots=True)
class ScraperConfig:
    timeout: int = DEFAULT_TIMEOUT
    retries: int = DEFAULT_RETRIES
    backoff_seconds: float = DEFAULT_BACKOFF_SECONDS
    request_pause_seconds: float = 1.0


def configure_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )


def build_session() -> Session:
    session = requests.Session()
    session.headers.update(DEFAULT_HEADERS)
    return session


def fetch_html(session: Session, url: str, config: ScraperConfig) -> str:
    last_error: Exception | None = None

    for attempt in range(1, config.retries + 1):
        try:
            response: Response = session.get(url, timeout=config.timeout)
            response.raise_for_status()
            return response.text
        except RequestException as exc:
            last_error = exc
            logging.warning(
                "Request %s/%s failed for %s: %s",
                attempt,
                config.retries,
                url,
                exc,
            )
            if attempt < config.retries:
                time.sleep(config.backoff_seconds * attempt)

    raise RuntimeError(f"Unable to fetch {url}") from last_error


def parse_herb_index(html: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    herbs: list[dict[str, str]] = []

    for block in soup.find_all("div", class_="wpg-list-block"):
        herb_list = block.find("ul", class_="wpg-list-items")
        if not herb_list:
            continue

        for herb in herb_list.find_all("li"):
            link = herb.find("a")
            if not link or not link.get("href"):
                continue

            herbs.append(
                {
                    "Name": herb.get_text(strip=True),
                    "URL": link["href"].strip(),
                }
            )

    return herbs


def within_letter_range(name: str, start_letter: str, end_letter: str) -> bool:
    if not name:
        return False
    first_letter = name[0].upper()
    return start_letter.upper() <= first_letter <= end_letter.upper()


def extract_section_items(soup: BeautifulSoup, heading_text: str) -> list[str]:
    heading = soup.find(["h2", "h3"], string=lambda text: text and text.strip().lower() == heading_text.lower())
    if not heading:
        return []

    next_list = heading.find_next(["ul", "ol"])
    if not next_list:
        return []

    return [item.get_text(" ", strip=True) for item in next_list.find_all("li")]


def extract_description(soup: BeautifulSoup) -> str:
    content = soup.find("div", class_="entry-content")
    if not content:
        return ""

    paragraphs: list[str] = []
    for child in content.children:
        if isinstance(child, Tag) and child.name in {"h2", "h3"}:
            break
        if isinstance(child, Tag) and child.name == "p":
            text = child.get_text(" ", strip=True)
            if text:
                paragraphs.append(text)

    if paragraphs:
        return " ".join(paragraphs)

    return content.get_text(" ", strip=True)


def parse_herb_detail(html: str) -> dict[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    description = extract_description(soup) or "No description available"
    benefits = extract_section_items(soup, "Benefits") or ["No benefits listed"]
    uses = extract_section_items(soup, "Uses") or ["No uses listed"]

    return {
        "Description": description,
        "Benefits": "; ".join(benefits),
        "Uses": "; ".join(uses),
    }


def write_csv(rows: Iterable[dict[str, str]], fieldnames: list[str], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
