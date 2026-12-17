# Growth Detective – Project 1

Python code for **Project 1: Growth Detective** (individual project). The project compares long-run
economic growth in an advanced economy (United States), an emerging economy (India)
and a low-income economy (Rwanda). It then looks at how US growth changed over time
and what drives growth across all 38 OECD member countries.

> Following the assignment rules, this repository holds **scripts only**. Data files
> and the report are not committed (see `.gitignore`). The report goes on Canvas.

## Project structure

```
growth-detective/
├── README.md
├── requirements.txt
├── run_all.py                     # runs the whole pipeline in order
├── .gitignore                     # keeps data/, output/ and the report out of git
└── src/
    ├── config.py                  # countries, periods, windows, paths (single source of truth)
    ├── plot_style.py              # shared matplotlib styling
    ├── 01_collect_data.py         # download Penn World Table 10.01
    ├── 02_clean_data.py           # subset, handle missing values, build variables
    ├── 03_growth_comparison.py    # Part 2: growth rates, volatility, growth accounting, Figs 1-6
    ├── 04_country_periods.py      # Part 3: US growth by period + tests, Figs 7-8
    └── 05_determinants_oecd.py    # Part 4: OECD cross-section, regressions, Figs 9-12
```

When you run the scripts, they create these folders (both are git-ignored):

```
data/raw/      pwt1001.csv                  (raw download)
data/clean/    three_countries.csv, oecd_panel.csv
output/figures fig1 … fig12 (.png)
output/tables  all summary / regression tables (.csv)
```

## Data sources

| Source | What is used | Coverage |
|---|---|---|
| **Penn World Table 10.01** (Feenstra, Inklaar & Timmer, 2015, *AER* 105(10)); Groningen Growth and Development Centre, www.ggdc.net/pwt | GDP, population, employment, capital stock, human capital, TFP, labour share, expenditure shares | 183 countries, 1950–2019 |

The script first tries the official GGDC Excel file
(`https://www.rug.nl/ggdc/docs/pwt1001.xlsx`). If that fails, it uses the identical
PWT 10.01 dataset that ships in the CRAN package `pwt10`.

PWT is used for every part of the project, so all variables share the same
definitions and price base (2017 US$).

### Variables

| Variable (code) | PWT source | Why it matters for growth |
|---|---|---|
| GDP per capita growth (`g_gdppc`) | `rgdpna / pop` | The outcome: living standards over time |
| GDP per capita level, PPP (`gdppc_ppp`) | `rgdpo / pop` | Cross-country level comparisons; initial income for convergence |
| Population growth (`g_pop`) | `pop` | Solow model: dilutes capital per person |
| Investment share (`inv_share`) | `csh_i` | Solow model: physical capital accumulation |
| Human capital index (`hc`, `g_hc`) | `hc` (schooling + returns to education) | Augmented Solow (Mankiw-Romer-Weil) |
| TFP (`rtfpna`, `ga_tfp`) | `rtfpna`; growth-accounting residual | Technology/efficiency; main source of long-run growth |
| Government consumption share (`gov_share`) | `csh_g` | Fiscal size; crowding-out vs. public goods |
| Trade openness (`openness`) | `csh_x − csh_m` | Technology diffusion, market size |
| Capital per worker, labour share | `rnna / emp`, `labsh` | Inputs to growth accounting |

## Preprocessing steps (`02_clean_data.py`)

1. Keep the 3 study countries and the 38 OECD members, and only the variables listed above.
2. **Missing values**
   - *Interior gaps* (a missing year between two observed years) are filled by linear
     interpolation. For a one-year gap this is the average of the two neighbouring years.
     A flag column (`<var>_interp`) marks every filled value. PWT 10.01 has no interior
     gaps for these countries and variables, so no values were actually filled.
   - *Leading gaps* are **not** extrapolated. Six transition economies (CZE, EST, LVA,
     LTU, SVK, SVN) enter PWT in 1990, and their TFP data starts in 1994. I handle
     this through the choice of sample window (Part 4 uses 1995–2019, so all 38 countries
     are included). `output/tables/missing_values_report.csv` documents every gap.
3. Build the derived variables: GDP per capita and per worker, growth rates (%),
   shares in % of GDP, openness, and growth-accounting components:

   `Δln(Y/L) = (1−s)·Δln(K/L) + s·Δln(h) + Δln(A)`, where `s` = labour share (`labsh`).

## How to replicate

Requires Python 3.10 or later.

```bash
git clone https://github.com/<your-username>/growth-detective.git
cd growth-detective
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run_all.py
```

You can also run the steps one at a time from inside `src/`:

```bash
cd src
python 01_collect_data.py
python 02_clean_data.py
python 03_growth_comparison.py
python 04_country_periods.py
python 05_determinants_oecd.py
```

To use different countries, periods or windows, edit `src/config.py`. The rest of
the pipeline will follow those settings.

## Methods summary

- **Part 2:** annual GDP per capita growth, means, CAGR, standard deviation
  (volatility), 10-year moving averages, and growth accounting for 1961–1989 and 1990–2019.
- **Part 3:** US average growth for pre-1990, 1990–2007 and 2008–2019 (plus finer
  sub-periods), compared with ANOVA and Welch t-tests.
- **Part 4:** a cross-section of 25-year averages (1995–2019, n = 38) with
  scatterplots, a correlation matrix and OLS growth regressions (HC1 robust standard
  errors). Robustness checks: dropping IRL and LUX, a 1971–2019 window (n = 32),
  5-year panel averages with period fixed effects (country-clustered standard errors),
  and a comparison of annual vs. averaged correlations.
