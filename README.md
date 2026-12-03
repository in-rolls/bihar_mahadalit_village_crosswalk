# Bihar Mahadalit census village crosswalk

Use this table to attach a 2011 Census of India village code to a locality in the archived Bihar Mahadalit household files. Each row links one combination of district, block, panchayat or urban body, and village or ward to one six-digit Census code. The extract contains **10,372 links in 37 districts**. The source files cover 38 districts.

| File | Contents |
| --- | --- |
| [Village crosswalk](data/village_crosswalk.csv) | 10,372 rows of source place names and Census village codes. UTF-8 CSV with a header. |
| [District coverage](data/district_coverage.csv) | 38 rows showing how many source locations and household records match in each district. |
| [Metadata and schemas](datapackage.json) | Field descriptions, types, primary keys, source references, row counts, and SHA-256 checksums for both CSVs in Frictionless Data Package format. |

## Reading a row

| district | block | panchayat_nagar | vill_ward | census_village_code_2011 |
| --- | --- | --- | --- | --- |
| araria | araria | bansbari | bansbari | 221827 |
| araria | araria | baturbari | baturbari | 221822 |

The first row says that the household files' locality `bansbari` in the panchayat of the same name, Araria block, Araria district, maps to Census village 221827. The four text fields preserve the source naming convention, including underscores and punctuation. Read the Census code as a string. The table contains geographic identifiers only.

## Joining your records

For the archived household files, strip leading and trailing whitespace and lowercase each of the four source names, then match all four fields. Both the four-field key and the Census code are unique in the crosswalk. Household rows can repeat a key. A left join keeps those rows and gives unmatched localities a missing code. Store the normalized key separately if you need to retain the original spelling.

```python
import pandas as pd

key = ["district", "block", "panchayat_nagar", "vill_ward"]
links = pd.read_csv("data/village_crosswalk.csv", dtype="string", keep_default_na=False)
households = pd.read_csv("households.csv", dtype={k: "string" for k in key})
for k in key:
    households[k] = households[k].str.strip().str.lower()
linked = households.merge(links, on=key, how="left", validate="many_to_one")
assert len(linked) == len(households)
```

## Coverage and interpretation

The 38 archived files contain **2,981,233 household rows** with **28,602 distinct four-field place keys**. The project concordance contains 14,976 rows. We kept the 10,372 keys that appear in both, linking **1,189,189 household rows (39.89%)**. The other 1,792,044 household rows remain unmatched. These are counts of records in the archived files. They cannot establish coverage of Bihar's population.

Coverage varies by district. In Araria, 165 of 418 place keys match, covering 28,673 of 60,075 household rows. In Arwal, none of the 242 keys or 19,331 household rows match. A missing link means the archived inputs did not yield an exact match. It says nothing about whether the place existed or which households lived there. Check district coverage before drawing comparisons across locations.

## Sources and validation

Aaditya Dar contributed the village concordance to the source project in December 2021. The build uses `input/crosswalk_villages_md_census.dta` and the four place fields from the 38 Mahadalit district CSVs at archived revision `042db84142de786501103ebdcfa29903d2746b0c`. The source files require separate access. The target geography is the **2011 Census**. The date of the household enumeration is unverified. [Source revision](https://github.com/appeler/caste/tree/042db84142de786501103ebdcfa29903d2746b0c)

We checked every released code against the Office of the Registrar General & Census Commissioner's `PC11_TV_DIR.xlsx` location directory. Each code occurs in Bihar and the expected district. All 10,372 village names agree after case and whitespace normalization. The district comparison uses explicit aliases for East Champaran, West Champaran, and Kaimur (Bhabua). The directory check verifies the target code and place name. It does not independently resolve same-named villages within a district or verify the source panchayat boundaries. [Official 2011 Location Code Directory](https://censusindia.gov.in/nada/index.php/catalog/42648)

## Checking and rebuilding

Run `python3 scripts/verify.py` from a checkout to check file integrity, headers, row counts, and agreement between the two tables. This uses the Python standard library. To repeat the external check, download the [official workbook](https://censusindia.mha.gov.in/nada/index.php/catalog/42648/download/46323/PC11_TV_DIR.xlsx), install openpyxl, and run `python3 scripts/verify.py --directory /path/to/PC11_TV_DIR.xlsx`. The script checks the workbook's SHA-256 digest before reading it.

With access to the archived source repository, run `python3 scripts/build_crosswalk.py /path/to/caste --output /path/to/empty-directory`. The script uses Git and pandas, reads only geographic fields, and recreates both CSVs. The release was built with pandas 2.3.3 and the directory was read with openpyxl 3.1.5.

When citing the data, include the title *Bihar Mahadalit census village crosswalk to the 2011 Census of India*, the version in `datapackage.json`, and the repository revision. Cite the Census directory when using its identifiers.

## Access and reuse

The geographic extract is publicly downloadable. Redistribution and adaptation terms have not yet been specified. For reuse permissions, contact the maintainers through the repository.
