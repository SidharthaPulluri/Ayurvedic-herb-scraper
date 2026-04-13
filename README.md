# Ayurvedic Herb Scraper

A small Python scraping project that collects medicinal herb data from the Planet Ayurveda herbs A-Z directory and exports it into CSV files.

## What this project includes

- `plant_scraper.py`
  Unified CLI for both the herb index and the detailed herb dataset.
- `scraper_utils.py`
  Shared request handling, retry logic, parsing helpers, and CSV export utilities.
- `plant_scraper_detailed.py`
  Compatibility wrapper that forwards to `plant_scraper.py --mode detailed`.

## Why this is useful

This scraper is useful for building a structured herb dataset that can support:

- exploratory data analysis
- search and filtering tools
- downstream labeling workflows
- medicinal plant or Ayurveda-related ML experiments

## Output schema

### Index mode

Produces a CSV with:

- `Name`
- `URL`

### Detailed mode

Produces a CSV with:

- `Name`
- `URL`
- `Description`
- `Benefits`
- `Uses`

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

### 1. Scrape the herb index

```bash
python plant_scraper.py --mode index
```

### 2. Scrape detailed herb records

```bash
python plant_scraper.py --mode detailed
```

Examples:

```bash
python plant_scraper.py --mode index --output outputs/herbs_index.csv --timeout 20 --retries 3 --verbose
python plant_scraper.py --mode detailed --start-letter A --end-letter C
python plant_scraper.py --mode detailed --limit 10 --pause-seconds 1.5
python plant_scraper.py --mode detailed --output outputs/herbs_detailed.csv --verbose
```

## Notes on scraping responsibly

- This project adds retries and a pause between detail-page requests.
- Do not hammer the target website with aggressive concurrency.
- Review the site's robots.txt and terms before using the scraper at scale.

## Repo-ready improvements made

Compared with the original scripts, this version adds:

- one clean CLI entry point instead of two disconnected scripts
- reusable parsing helpers
- retries and request timeouts
- configurable CLI arguments
- safer CSV export paths
- clearer logging and scrape progress output

## Repository

https://github.com/SidharthaPulluri/Ayurvedic-herb-scraper
