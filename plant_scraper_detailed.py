from __future__ import annotations

import warnings

from plant_scraper import main

warnings.warn(
    "plant_scraper_detailed.py is kept only as a compatibility wrapper. "
    "Use `python plant_scraper.py --mode detailed` instead.",
    DeprecationWarning,
    stacklevel=2,
)

if __name__ == "__main__":
    main()
