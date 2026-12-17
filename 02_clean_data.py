"""
Step 2 - Data cleaning and variable construction.

Outputs (git-ignored):
  data/clean/three_countries.csv   USA, India, Rwanda, 1960-2019
  data/clean/oecd_panel.csv        38 OECD members, all available years
  output/tables/missing_values_report.csv

Missing-value rules
  * Interior gaps (a missing year between two observed years) are filled by
    linear interpolation, i.e. the average of the neighbouring years for a
    one-year gap. A flag column records every filled cell.
  * Leading/trailing gaps (series that start late, e.g. transition economies
    entering PWT in 1990) are NOT extrapolated. They are handled by the choice
    of sample window in the analysis scripts and explained in the report.

Run:  python src/02_clean_data.py
"""
import numpy as np
import pandas as pd

from config import (COUNTRIES, DATA_CLEAN, END_YEAR, OECD, PWT_RAW_FILE,
                    PWT_VARS, START_YEAR, TAB_DIR)

NUMERIC = [v for v in PWT_VARS if v not in ("country", "isocode", "year")]


def interpolate_interior(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Linear interpolation of interior gaps only, country by country."""
    df = df.sort_values(["isocode", "year"]).copy()
    records = []
    for var in NUMERIC:
        before = df[var].isna()
        df[var] = df.groupby("isocode")[var].transform(
            lambda s: s.interpolate(method="linear", limit_area="inside"))
        filled = before & df[var].notna()
        df[f"{var}_interp"] = filled
        for iso, grp in df.groupby("isocode"):
            n_missing = int(grp[var].isna().sum())
            n_filled = int(grp[f"{var}_interp"].sum())
            if n_missing or n_filled:
                obs = grp.loc[grp[var].notna(), "year"]
                records.append({
                    "isocode": iso, "variable": var,
                    "interior_filled": n_filled,
                    "still_missing": n_missing,
                    "first_year": int(obs.min()) if len(obs) else None,
                    "last_year": int(obs.max()) if len(obs) else None,
                })
    return df, pd.DataFrame(records)


def add_derived(df: pd.DataFrame) -> pd.DataFrame:
    """Construct analysis variables."""
    df = df.sort_values(["isocode", "year"]).copy()
    g = df.groupby("isocode")

    # GDP per capita (2017 US$). National-accounts series for growth rates,
    # PPP output-side series for comparing *levels* across countries.
    df["gdppc"] = df["rgdpna"] / df["pop"]
    df["gdppc_ppp"] = df["rgdpo"] / df["pop"]
    df["gdp_pw"] = df["rgdpna"] / df["emp"]          # GDP per worker
    df["k_pw"] = df["rnna"] / df["emp"]              # capital per worker

    def pct(col):
        return g[col].pct_change(fill_method=None) * 100

    def dlog(col):
        return g[col].transform(lambda s: np.log(s).diff()) * 100

    df["g_gdppc"] = pct("gdppc")          # annual GDP per capita growth, %
    df["g_gdp"] = pct("rgdpna")           # annual total GDP growth, %
    df["g_pop"] = pct("pop")              # population growth, %
    df["g_hc"] = pct("hc")                # human capital growth, %
    df["g_tfp"] = pct("rtfpna")           # TFP growth, %

    # Ratios expressed in percent of GDP
    df["inv_share"] = df["csh_i"] * 100
    df["gov_share"] = df["csh_g"] * 100
    df["openness"] = (df["csh_x"] - df["csh_m"]) * 100   # csh_m < 0 in PWT

    # Growth-accounting components (log points, per worker):
    #   dln(Y/L) = (1-s) dln(K/L) + s dln(h) + dln(A),  s = labour share
    s = g["labsh"].transform(lambda x: (x + x.shift(1)) / 2)
    df["ga_y"] = dlog("gdp_pw")
    df["ga_capital"] = (1 - s) * dlog("k_pw")
    df["ga_human"] = s * dlog("hc")
    df["ga_tfp"] = df["ga_y"] - df["ga_capital"] - df["ga_human"]
    return df


def main() -> None:
    raw = pd.read_csv(PWT_RAW_FILE)
    keep = sorted(set(COUNTRIES) | set(OECD))
    df = raw.loc[raw["isocode"].isin(keep), PWT_VARS].copy()

    df, report = interpolate_interior(df)
    report.to_csv(TAB_DIR / "missing_values_report.csv", index=False)
    n_filled = int(report["interior_filled"].sum()) if len(report) else 0
    print(f"Interior gaps filled by interpolation: {n_filled}")
    print(f"Leading/trailing gaps left as missing: "
          f"{int(report['still_missing'].sum()) if len(report) else 0} cells "
          f"(details in {TAB_DIR / 'missing_values_report.csv'})")

    df = add_derived(df)

    three = df[df["isocode"].isin(COUNTRIES)
               & df["year"].between(START_YEAR, END_YEAR)].copy()
    three["country"] = three["isocode"].map(COUNTRIES)
    three.to_csv(DATA_CLEAN / "three_countries.csv", index=False)

    oecd = df[df["isocode"].isin(OECD)].copy()
    oecd.to_csv(DATA_CLEAN / "oecd_panel.csv", index=False)

    print(f"three_countries.csv: {len(three)} rows; oecd_panel.csv: {len(oecd)} rows "
          f"({oecd['isocode'].nunique()} countries)")
    # Sanity check: every chosen country must have a complete core series
    core = ["gdppc", "pop", "inv_share", "hc"]
    assert three[core].notna().all().all(), "unexpected missing core data"


if __name__ == "__main__":
    main()
