"""Load data/dog_breeds.csv into the dog_breeds table, one row per breed.

The CSV lists some breeds more than once with slightly different values, so rows
are merged per breed:
  - height / longevity ranges ("21-24") become numeric min/max columns, taking the
    lowest min and highest max across a breed's rows
  - comma-separated columns (fur colour, eye colour, traits, health problems) become
    lowercased TEXT[] arrays, combined across rows with duplicates dropped and
    first-seen order kept
  - slug ("golden_retriever") is added for joining to chunks.breed; breeds that share
    a Wikipedia article share a slug (toy/miniature/standard poodle -> "poodle")

Drops and recreates dog_breeds in a single transaction. Safe to re-run after
editing the CSV.

Run from services/rag:  python -m app.ingest.load_dog_breeds
"""
import csv
import os
import re
from decimal import Decimal
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

from app.ingest.text_utils import breed_slug

load_dotenv()

CSV_PATH = Path(__file__).resolve().parents[2] / "data" / "dog_breeds.csv"

# CSV header -> table column
CSV_COLUMNS = {
    "Breed": "breed",
    "Country of Origin": "country_of_origin",
    "Fur Color": "fur_color",
    "Height (in)": "height_in",
    "Color of Eyes": "eye_color",
    "Longevity (yrs)": "longevity_yrs",
    "Character Traits": "character_traits",
    "Common Health Problems": "health_problems",
}
LIST_COLUMNS = ["fur_color", "eye_color", "character_traits", "health_problems"]
RANGE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*$")

CREATE_SQL = """
DROP TABLE IF EXISTS dog_breeds;
CREATE TABLE dog_breeds (
  id                SERIAL PRIMARY KEY,
  breed             TEXT NOT NULL UNIQUE,
  slug              TEXT NOT NULL,  -- matches chunks.breed; shared by breeds with one article (poodle sizes)
  country_of_origin TEXT,
  fur_color         TEXT[],
  eye_color         TEXT[],
  character_traits  TEXT[],
  health_problems   TEXT[],
  height_min_in     NUMERIC,
  height_max_in     NUMERIC,
  longevity_min_yrs NUMERIC,
  longevity_max_yrs NUMERIC
);
CREATE INDEX dog_breeds_slug_idx ON dog_breeds (slug);
"""

INSERT_SQL = """
INSERT INTO dog_breeds (breed, slug, country_of_origin, fur_color, eye_color,
                        character_traits, health_problems, height_min_in, height_max_in,
                        longevity_min_yrs, longevity_max_yrs)
VALUES (%(breed)s, %(slug)s, %(country_of_origin)s, %(fur_color)s, %(eye_color)s,
        %(character_traits)s, %(health_problems)s, %(height_min_in)s, %(height_max_in)s,
        %(longevity_min_yrs)s, %(longevity_max_yrs)s)
"""


def clean_list(val):
    if not val:
        return []
    return [s.strip().lower() for s in val.split(",") if s.strip()]


def parse_range(val, field, breed):
    m = RANGE.match(val or "")
    if not m:
        raise ValueError(f"dog_breeds.csv: {breed!r} {field} must be a range like 21-24, got {val!r}")
    return Decimal(m.group(1)), Decimal(m.group(2))


def read_rows(path=CSV_PATH):
    """Read the CSV into cleaned rows (one per CSV line, duplicates not yet merged)."""
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        missing = set(CSV_COLUMNS) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"dog_breeds.csv is missing columns: {sorted(missing)}")
        rows = []
        for raw in reader:
            row = {col: (raw[header] or "").strip() for header, col in CSV_COLUMNS.items()}
            for col in LIST_COLUMNS:
                row[col] = clean_list(row[col])
            row["height_min_in"], row["height_max_in"] = parse_range(
                row.pop("height_in"), "height", row["breed"])
            row["longevity_min_yrs"], row["longevity_max_yrs"] = parse_range(
                row.pop("longevity_yrs"), "longevity", row["breed"])
            rows.append(row)
    return rows


def merge_breeds(rows):
    """Merge rows that share a breed name; keeps the order breeds first appear in."""
    merged = {}
    for row in rows:
        m = merged.get(row["breed"])
        if m is None:
            merged[row["breed"]] = {**row, **{col: list(row[col]) for col in LIST_COLUMNS}}
            continue
        for col in LIST_COLUMNS:
            m[col] += [v for v in row[col] if v not in m[col]]
        if not m["country_of_origin"]:
            m["country_of_origin"] = row["country_of_origin"]
        elif row["country_of_origin"] and row["country_of_origin"].lower() not in m["country_of_origin"].lower():
            m["country_of_origin"] += ", " + row["country_of_origin"]
        m["height_min_in"] = min(m["height_min_in"], row["height_min_in"])
        m["height_max_in"] = max(m["height_max_in"], row["height_max_in"])
        m["longevity_min_yrs"] = min(m["longevity_min_yrs"], row["longevity_min_yrs"])
        m["longevity_max_yrs"] = max(m["longevity_max_yrs"], row["longevity_max_yrs"])
    for m in merged.values():
        for col in LIST_COLUMNS:  # dedupe within a single row too ("black, black")
            m[col] = list(dict.fromkeys(m[col]))
        m["slug"] = breed_slug(m["breed"])
    return list(merged.values())


def main():
    rows = read_rows()
    breeds = merge_breeds(rows)

    conn = psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )
    try:
        with conn, conn.cursor() as cur:  # one transaction: commits on success, rolls back on error
            cur.execute(CREATE_SQL)
            cur.executemany(INSERT_SQL, breeds)
        print(f"Loaded {len(rows)} CSV rows -> {len(breeds)} breeds into dog_breeds")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
