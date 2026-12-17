"""
Step 4 - Part 3: growth changes over time in the United States.

Splits US data into pre-1990, 1990-2007 and 2008-2019 (plus finer sub-periods),
computes average growth in each, tests whether the period means differ, and
plots growth with key historical events marked.

Outputs:
  output/tables/part3_period_growth.csv
  output/tables/part3_subperiod_growth.csv
  output/tables/part3_period_tests.csv
  output/figures/fig7_us_periods.png
  output/figures/fig8_us_period_drivers.png

Run:  python src/04_country_periods.py
"""
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

import plot_style as ps
from config import (COUNTRIES, COUNTRY_COLORS, DATA_CLEAN, FIG_DIR, FOCUS_COUNTRY,
                    PERIODS, SUB_PERIODS, TAB_DIR)

ps.apply()

EVENTS = {   # year: (short label, label height)
    1974: ("1973-74 oil shock", -4.4),
    1982: ("1980-82 Volcker\nrecessions", -5.6),
    1991: ("1990-91\nrecession", -4.4),
    1998: ("IT / productivity\nboom", -5.6),
    2001: ("Dot-com bust", -3.6),
    2009: ("Global financial\ncrisis", -5.6),
}


def period_table(d: pd.DataFrame, periods: dict) -> pd.DataFrame:
    rows = []
    for name, (a, b) in periods.items():
        w = d.loc[a:b]
        rows.append({
            "period": name, "years": f"{a}-{b}", "n_years": len(w),
            "avg_gdppc_growth": w.g_gdppc.mean(),
            "median_gdppc_growth": w.g_gdppc.median(),
            "sd_gdppc_growth": w.g_gdppc.std(),
            "avg_gdp_growth": w.g_gdp.mean(),
            "avg_pop_growth": w.g_pop.mean(),
            "avg_inv_share": w.inv_share.mean(),
            "avg_hc_growth": w.g_hc.mean(),
            "avg_tfp_contrib": w.ga_tfp.mean(),
            "avg_capital_contrib": w.ga_capital.mean(),
            "avg_gdp_per_worker_growth": w.ga_y.mean(),
            "recession_years": int((w.g_gdppc < 0).sum()),
        })
    return pd.DataFrame(rows).round(2)


def tests(d: pd.DataFrame) -> pd.DataFrame:
    groups = {n: d.loc[a:b, "g_gdppc"] for n, (a, b) in PERIODS.items()}
    names = list(groups)
    rows = []
    f, p = stats.f_oneway(*groups.values())
    rows.append({"test": "ANOVA: all three period means equal", "statistic": f, "p_value": p})
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            t, p = stats.ttest_ind(groups[names[i]], groups[names[j]], equal_var=False)
            rows.append({"test": f"Welch t-test: {names[i]} vs {names[j]}",
                         "statistic": t, "p_value": p})
    return pd.DataFrame(rows).round(4)


def fig_periods(d: pd.DataFrame, pt: pd.DataFrame):
    c = COUNTRY_COLORS[FOCUS_COUNTRY]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    shades = ["#f4f4f4", "#ffffff", "#f4f4f4"]
    for (name, (a, b)), shade, (_, row) in zip(PERIODS.items(), shades, pt.iterrows()):
        ax.axvspan(a - 0.5, b + 0.5, color=shade, zorder=0)
        ax.hlines(row.avg_gdppc_growth, a - 0.5, b + 0.5, color=ps.TEXT, lw=2.2, zorder=4)
        ax.text((a + b) / 2, 7.4, f"{name}\navg {row.avg_gdppc_growth:.2f}%",
                ha="center", va="top", fontsize=8.5, fontweight="bold")
    ax.bar(d.index, d.g_gdppc, color=c, alpha=0.6, width=0.8, zorder=3,
           label="Annual GDP per capita growth")
    ax.plot([], [], color=ps.TEXT, lw=2.2, label="Period average")
    for yr, (lab, ytxt) in EVENTS.items():
        yv = d.loc[yr, "g_gdppc"]
        ax.annotate(lab, xy=(yr, min(yv, 0)), xytext=(yr, ytxt), ha="center", va="top", fontsize=7.2,
                    color=ps.TEXT_2, arrowprops=dict(arrowstyle="-", color="#bbbbbb", lw=0.8))
    ax.axhline(0, color="#999999", lw=0.8)
    ax.set_ylim(-7.4, 7.8)
    ax.set_xlim(1950, 2020)
    ax.set_ylabel("%")
    ax.set_title(f"Figure 7. {COUNTRIES[FOCUS_COUNTRY]}: GDP per capita growth by period, 1951-2019")
    ax.legend(loc="lower right", fontsize=8, ncol=2, bbox_to_anchor=(1, -0.02))
    ax.grid(axis="x", visible=False)
    ps.save(fig, FIG_DIR / "fig7_us_periods.png")


def fig_period_drivers(sub: pd.DataFrame):
    comps = [("avg_capital_contrib", "Capital deepening", "#257de0"),
             ("hc", "Human capital", "#f2a600"),
             ("avg_tfp_contrib", "TFP (residual)", "#6a4ce2")]
    sub = sub.copy()
    sub["hc"] = sub.avg_gdp_per_worker_growth - sub.avg_capital_contrib - sub.avg_tfp_contrib
    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = range(len(sub))
    bottom_pos = [0.0] * len(sub); bottom_neg = [0.0] * len(sub)
    for col, lab, c in comps:
        v = sub[col].tolist()
        bottoms = [bp if vi >= 0 else bn for vi, bp, bn in zip(v, bottom_pos, bottom_neg)]
        ax.bar(x, v, bottom=bottoms, color=c, label=lab, width=0.6, edgecolor="white", linewidth=2)
        bottom_pos = [bp + max(vi, 0) for vi, bp in zip(v, bottom_pos)]
        bottom_neg = [bn + min(vi, 0) for vi, bn in zip(v, bottom_neg)]
    ax.scatter(x, sub.avg_gdp_per_worker_growth, color=ps.TEXT, zorder=5, s=26,
               label="GDP per worker growth")
    labels = [p.replace(" (", "\n(").replace("productivity slowdown", "productivity\nslowdown")
              .replace("financial crisis", "financial\ncrisis") for p in sub.period]
    ax.set_xticks(list(x), labels, fontsize=8)
    ax.axhline(0, color="#999999", lw=0.8)
    ax.set_ylabel("Avg. annual contribution, pp")
    ax.set_title("Figure 8. United States: sources of GDP-per-worker growth by sub-period")
    ax.legend(fontsize=8, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.25))
    ax.grid(axis="x", visible=False)
    ps.save(fig, FIG_DIR / "fig8_us_period_drivers.png")


def main():
    # oecd_panel.csv keeps the full 1950-2019 history (three_countries.csv starts in 1960)
    panel = pd.read_csv(DATA_CLEAN / "oecd_panel.csv")
    d = panel[panel.isocode == FOCUS_COUNTRY].set_index("year")
    assert d.loc[1951:2019, "g_gdppc"].notna().all()

    pt = period_table(d, PERIODS); pt.to_csv(TAB_DIR / "part3_period_growth.csv", index=False)
    sub = period_table(d, SUB_PERIODS); sub.to_csv(TAB_DIR / "part3_subperiod_growth.csv", index=False)
    tt = tests(d); tt.to_csv(TAB_DIR / "part3_period_tests.csv", index=False)
    with pd.option_context("display.width", 220, "display.max_columns", 30):
        print(pt); print(sub); print(tt)
    fig_periods(d, pt)
    fig_period_drivers(sub)


if __name__ == "__main__":
    main()
