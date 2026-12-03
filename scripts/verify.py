"""Verify the packaged files and check links against the Census workbook."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKBOOK_SHA256 = (
    "e5670123e836148cd4a869805333b519f45ce837d1145c8b5cece3a01dbf7dd0"
)
DISTRICT_ALIASES = {
    "east_champaran": "purba champaran",
    "west_champaran": "pashchim champaran",
    "kaimur_bhabua": "kaimur (bhabua)",
}


def normalized(value):
    return " ".join(value.casefold().split())


def check_files():
    package = json.loads((ROOT / "datapackage.json").read_text())
    for resource in package["resources"]:
        path = ROOT / resource["path"]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if resource["hash"] != "sha256:" + digest:
            raise ValueError(f"Checksum mismatch: {path.name}")
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            fields = resource["schema"]["fields"]
            if reader.fieldnames != [f["name"] for f in fields]:
                raise ValueError(f"Unexpected CSV header: {path.name}")
            rows = list(reader)
        if len(rows) != resource["rows"]:
            raise ValueError(f"Unexpected row count: {path.name}")
        print(f"{path.name}: {len(rows):,} rows")
        yield rows


def check_directory(links, workbook):
    from openpyxl import load_workbook

    if hashlib.sha256(workbook.read_bytes()).hexdigest() != WORKBOOK_SHA256:
        raise ValueError("Expected the pinned ORGI PC11_TV_DIR.xlsx workbook")
    codes = {row["census_village_code_2011"] for row in links}
    districts, villages = {}, {}
    book = load_workbook(workbook, read_only=True, data_only=True)
    try:
        for state, district, subdistrict, code, name in book.active.values:
            if state != "10":
                continue
            if subdistrict == "00000" and code == "000000":
                districts[district] = normalized(name)
            if code in codes:
                if code in villages:
                    raise ValueError(f"Duplicate directory entry: {code}")
                villages[code] = district, normalized(name)
    finally:
        book.close()
    for row in links:
        code = row["census_village_code_2011"]
        district, name = villages[code]
        source = row["district"]
        if districts[district] != DISTRICT_ALIASES.get(source, source):
            raise ValueError(f"District differs for {code}")
        if name != normalized(row["vill_ward"]):
            raise ValueError(f"Village name differs for {code}")
    print(f"Confirmed state, district and village for {len(links):,} codes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--directory", type=Path, help="Official PC11_TV_DIR.xlsx"
    )
    args = parser.parse_args()
    links, coverage = check_files()
    observed = Counter(row["district"] for row in links)
    for row in coverage:
        if observed.pop(row["district"], 0) != int(row["matched_keys"]):
            raise ValueError(f"District totals differ: {row['district']}")
    if observed:
        raise ValueError("Coverage file omits districts")
    if args.directory:
        check_directory(links, args.directory)


if __name__ == "__main__":
    main()
