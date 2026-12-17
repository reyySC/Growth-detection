"""
Step 1 - Data collection.

Downloads Penn World Table 10.01 and stores it as data/raw/pwt1001.csv.

Source order:
  1. Official GGDC Excel release (www.rug.nl/ggdc)
  2. Fallback: the same PWT 10.01 data distributed in the CRAN package `pwt10`

Run:  python src/01_collect_data.py
"""
import io
import sys
import tempfile
import urllib.request

import pandas as pd

from config import (PWT_CRAN_URL, PWT_OFFICIAL_SHEET, PWT_OFFICIAL_URL,
                    PWT_RAW_FILE)


def _download(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "growth-detective/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def from_official() -> pd.DataFrame:
    print(f"Downloading official PWT 10.01 from {PWT_OFFICIAL_URL} ...")
    raw = _download(PWT_OFFICIAL_URL)
    return pd.read_excel(io.BytesIO(raw), sheet_name=PWT_OFFICIAL_SHEET)


def from_cran() -> pd.DataFrame:
    import pyreadr  # only needed for the fallback
    print(f"Downloading PWT 10.01 (CRAN pwt10 package) from {PWT_CRAN_URL} ...")
    raw = _download(PWT_CRAN_URL)
    with tempfile.NamedTemporaryFile(suffix=".rda") as tmp:
        tmp.write(raw)
        tmp.flush()
        result = pyreadr.read_r(tmp.name)
    df = next(iter(result.values()))
    # R factors arrive as pandas categoricals -> plain strings
    for col in ("country", "isocode", "currency"):
        if col in df.columns:
            df[col] = df[col].astype(str)
    return df.reset_index(drop=True)


def main() -> None:
    if PWT_RAW_FILE.exists():
        print(f"{PWT_RAW_FILE} already exists - delete it to re-download.")
        return
    df = None
    for loader in (from_official, from_cran):
        try:
            df = loader()
            break
        except Exception as exc:  # network blocked, file moved, etc.
            print(f"  -> failed ({type(exc).__name__}: {exc})")
    if df is None:
        sys.exit("Could not download PWT 10.01 from any source.")

    df["year"] = df["year"].astype(int)
    df.to_csv(PWT_RAW_FILE, index=False)
    print(f"Saved {len(df):,} rows x {df.shape[1]} columns "
          f"({df['isocode'].nunique()} countries, {df['year'].min()}-{df['year'].max()}) "
          f"to {PWT_RAW_FILE}")


if __name__ == "__main__":
    main()
