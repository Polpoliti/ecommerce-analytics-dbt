"""Download the raw datasets and verify they are the published originals.

* Olist Brazilian E-Commerce (CC BY-NC-SA 4.0), 9 CSV files, from a Hugging Face
  mirror pinned to one revision. Integrity is checked against the row counts
  published with the original Kaggle dataset.
* Cookie Cats A/B test, pinned to one Git commit and checked by SHA-256.

Files are cached in ``data/raw`` and only downloaded once.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import logging
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"

OLIST_URL = (
    "https://huggingface.co/datasets/bulutttt/olist-raw-data/resolve/"
    "5acf1f37d7197d4979e714721a1ec13a7c3da728/{name}.csv"
)
# Data rows per file in the original Kaggle release (olistbr/brazilian-ecommerce).
OLIST_ROWS = {
    "olist_customers_dataset": 99_441,
    "olist_geolocation_dataset": 1_000_163,
    "olist_order_items_dataset": 112_650,
    "olist_order_payments_dataset": 103_886,
    "olist_order_reviews_dataset": 99_224,
    "olist_orders_dataset": 99_441,
    "olist_products_dataset": 32_951,
    "olist_sellers_dataset": 3_095,
    "product_category_name_translation": 71,
}

COOKIE_CATS_URL = (
    "https://raw.githubusercontent.com/ryanschaub/Mobile-Games-A-B-Testing-with-Cookie-Cats/"
    "ad75e91cd0d5a6e6ca2197e4d8f2ed65a2994e54/cookie_cats.csv"
)
COOKIE_CATS_SHA256 = "5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd"


def count_rows(path: Path) -> int:
    """Count CSV records (not lines: review texts contain newlines)."""
    with path.open(newline="", encoding="utf-8") as fh:
        return sum(1 for _ in csv.reader(fh)) - 1


def sha256(path: Path) -> str:
    """Return the hex SHA-256 of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download(client: httpx.Client, url: str, dest: Path) -> None:
    """Stream ``url`` to ``dest`` atomically."""
    tmp = dest.with_suffix(".part")
    with client.stream("GET", url, follow_redirects=True) as resp:
        resp.raise_for_status()
        with tmp.open("wb") as fh:
            for chunk in resp.iter_bytes():
                fh.write(chunk)
    tmp.replace(dest)


def ingest(raw_dir: Path = RAW_DIR) -> None:
    """Download any missing file and verify every file."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=300) as client:
        for name, expected in OLIST_ROWS.items():
            dest = raw_dir / f"{name}.csv"
            if not dest.exists():
                logger.info("downloading %s", name)
                download(client, OLIST_URL.format(name=name), dest)
            rows = count_rows(dest)
            if rows != expected:
                raise ValueError(f"{name}: {rows} rows, expected {expected}")
            logger.info("ok %-36s %9d rows", name, rows)

        dest = raw_dir / "cookie_cats.csv"
        if not dest.exists():
            download(client, COOKIE_CATS_URL, dest)
        if sha256(dest) != COOKIE_CATS_SHA256:
            raise ValueError("cookie_cats.csv does not match the expected checksum")
        logger.info("ok %-36s %9d rows", "cookie_cats", count_rows(dest))


def main() -> None:
    """CLI entry point: ``python -m ecommerce.ingest``."""
    argparse.ArgumentParser(description=__doc__).parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    ingest()


if __name__ == "__main__":
    main()
