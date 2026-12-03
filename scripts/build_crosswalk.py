"""Rebuild the two public CSVs from the archived geography fields."""

import argparse
import io
import subprocess
from pathlib import Path

import pandas as pd

REVISION = "042db84142de786501103ebdcfa29903d2746b0c"
CROSSWALK = "input/crosswalk_villages_md_census.dta"
HOUSEHOLDS = "input/mahadalit_census_district_wise_csv"
KEY = ["district", "block", "panchayat_nagar", "vill_ward"]
SOURCE_KEY = ["district_md", "block_md", "grampanchayatname_md", "village_md"]
CODE = "census_village_code_2011"
DATA = Path(__file__).resolve().parents[1] / "data"


def build(repository, output):
    def git(*args):
        return subprocess.check_output(["git", "-C", repository, *args])

    def read(path):
        return io.BytesIO(git("show", f"{REVISION}:{path}"))

    concordance = pd.read_stata(
        read(CROSSWALK), columns=SOURCE_KEY + ["vcode_2011"]
    )
    concordance.columns = KEY + [CODE]
    paths = (
        git("ls-tree", "-r", "--name-only", REVISION, HOUSEHOLDS)
        .decode()
        .splitlines()
    )
    counts = []
    for path in paths:
        district = pd.read_csv(
            read(path), usecols=KEY, dtype=str, keep_default_na=False
        )
        for column in KEY:
            district[column] = district[column].str.strip().str.lower()
        counts.append(district[KEY].value_counts().rename("household_rows"))

    observed = pd.concat(counts).groupby(level=KEY).sum().reset_index()
    joined = observed.merge(
        concordance, on=KEY, how="left", validate="one_to_one"
    )
    matched = joined[CODE].notna()
    released = joined.loc[matched, KEY + [CODE]].copy()
    released[CODE] = released[CODE].astype(int)
    if not released[CODE].is_unique:
        raise ValueError(
            "Multiple source keys point to one released Census code"
        )

    joined["matched_keys"] = matched.astype(int)
    joined["matched_household_rows"] = joined["household_rows"].where(
        matched, 0
    )
    coverage = joined.groupby("district", as_index=False).agg(
        source_keys=("district", "size"),
        matched_keys=("matched_keys", "sum"),
        household_rows=("household_rows", "sum"),
        matched_household_rows=("matched_household_rows", "sum"),
    )
    totals = tuple(coverage.iloc[:, 1:].sum())
    if (
        len(paths) != 38
        or len(concordance) != 14976
        or totals != (28602, 10372, 2981233, 1189189)
    ):
        raise ValueError(f"Unexpected source coverage: {totals}")

    output.mkdir(parents=True, exist_ok=True)
    released.sort_values(KEY).to_csv(
        output / "village_crosswalk.csv", index=False
    )
    coverage.to_csv(output / "district_coverage.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("--output", type=Path, default=DATA)
    args = parser.parse_args()
    build(args.repository, args.output)
