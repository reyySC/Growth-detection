"""
Shared settings for the Growth Detective project.

Every script imports from here so country lists, periods and paths are
defined in exactly one place.
"""
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths (data/ and output/ are git-ignored: data is NOT uploaded to GitHub)
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_CLEAN = ROOT / "data" / "clean"
FIG_DIR = ROOT / "output" / "figures"
TAB_DIR = ROOT / "output" / "tables"

for _p in (DATA_RAW, DATA_CLEAN, FIG_DIR, TAB_DIR):
    _p.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Data source: Penn World Table 10.01 (Feenstra, Inklaar & Timmer, 2015)
# ---------------------------------------------------------------------------
# 1) Official release from the Groningen Growth and Development Centre (GGDC)
PWT_OFFICIAL_URL = "https://www.rug.nl/ggdc/docs/pwt1001.xlsx"
PWT_OFFICIAL_SHEET = "Data"
# 2) Fallback: identical PWT 10.01 data shipped in the CRAN package `pwt10`
#    (read-only GitHub mirror of CRAN)
PWT_CRAN_URL = "https://raw.githubusercontent.com/cran/pwt10/master/data/pwt10.01.rda"

PWT_RAW_FILE = DATA_RAW / "pwt1001.csv"

# Variables kept from PWT (see README / report for definitions)
PWT_VARS = [
    "country", "isocode", "year",
    "rgdpna",   # real GDP at constant 2017 national prices (mil. 2017 US$) -> growth rates
    "rgdpo",    # output-side real GDP at chained PPPs (mil. 2017 US$)      -> cross-country levels
    "pop",      # population (millions)
    "emp",      # persons engaged (millions)
    "hc",       # human capital index (years of schooling + returns to education)
    "rnna",     # capital stock at constant 2017 national prices
    "rtfpna",   # TFP at constant national prices (2017 = 1)
    "labsh",    # share of labour compensation in GDP
    "csh_i",    # share of gross capital formation in GDP (investment rate)
    "csh_g",    # share of government consumption in GDP
    "csh_x",    # share of merchandise exports in GDP
    "csh_m",    # share of merchandise imports in GDP (negative by PWT convention)
]

# ---------------------------------------------------------------------------
# Part 1-3: three countries at different stages of development
# ---------------------------------------------------------------------------
COUNTRIES = {
    "USA": "United States",   # advanced economy
    "IND": "India",           # emerging economy
    "RWA": "Rwanda",          # low-income economy
}
# Categorical slots 1-3 of a colour-blind-validated palette (fixed order)
COUNTRY_COLORS = {"USA": "#257de0", "IND": "#f47230", "RWA": "#00b894"}
START_YEAR = 1960   # first year with complete data for all three countries
END_YEAR = 2019     # last year in PWT 10.01

# Part 3: country and periods
FOCUS_COUNTRY = "USA"
PERIODS = {
    "Pre-1990 (1951-1989)": (1951, 1989),
    "1990-2007": (1990, 2007),
    "2008-2019": (2008, 2019),
}
SUB_PERIODS = {   # finer split used for extra detail in the discussion
    "1951-1973 (post-war boom)": (1951, 1973),
    "1974-1989 (productivity slowdown)": (1974, 1989),
    "1990-1995": (1990, 1995),
    "1996-2004 (IT boom)": (1996, 2004),
    "2005-2007": (2005, 2007),
    "2008-2009 (financial crisis)": (2008, 2009),
    "2010-2019 (recovery)": (2010, 2019),
}

# ---------------------------------------------------------------------------
# Part 4: all 38 OECD member countries
# ---------------------------------------------------------------------------
OECD = [
    "AUS", "AUT", "BEL", "CAN", "CHL", "COL", "CRI", "CZE", "DNK", "EST",
    "FIN", "FRA", "DEU", "GRC", "HUN", "ISL", "IRL", "ISR", "ITA", "JPN",
    "KOR", "LVA", "LTU", "LUX", "MEX", "NLD", "NZL", "NOR", "POL", "PRT",
    "SVK", "SVN", "ESP", "SWE", "CHE", "TUR", "GBR", "USA",
]
# Main window: the longest window in which all 38 members have every variable
# (six transition economies enter PWT in 1990; their TFP starts in 1994)
OECD_MAIN = (1995, 2019)
# Robustness window: longer history, members with data from 1970
OECD_LONG = (1971, 2019)
