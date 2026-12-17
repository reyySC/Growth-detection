"""
Step 3 - Part 2: comparing growth across the United States, India and Rwanda.

Outputs:
  output/tables/part2_growth_summary.csv
  output/tables/part2_drivers_summary.csv
  output/tables/part2_growth_accounting.csv
  output/tables/part2_growth_by_decade.csv
  output/figures/fig1_gdppc_levels.png
  output/figures/fig2_annual_growth.png
  output/figures/fig3_rolling_growth.png
  output/figures/fig4_growth_distribution.png
  output/figures/fig5_drivers.png
  output/figures/fig6_growth_accounting.png

Run:  python src/03_growth_comparison.py
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

import plot_style as ps
from config import (COUNTRIES, COUNTRY_COLORS, DATA_CLEAN, END_YEAR, FIG_DIR,
                    START_YEAR, TAB_DIR)

ps.apply()
ORDER = list(COUNTRIES)          # USA, IND, RWA
G0 = START_YEAR + 1              # first year with a growth rate (1961)


def growth_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for iso in ORDER:
        d = df[(df.isocode == iso) & (df.year >= G0)].set_index("year")
        g = d["g_gdppc"]
        first, last = df[(df.isocode == iso) & (df.year == START_YEAR)].iloc[0], d.loc[END_YEAR]
        n = END_YEAR - START_YEAR
        cagr = ((last.gdppc / first.gdppc) ** (1 / n) - 1) * 100
        g_ex = g.drop(index=[1994, 1995], errors="ignore") if iso == "RWA" else g
        rows.append({
            "country": COUNTRIES[iso],
            "mean_growth": g.mean(),
            "median_growth": g.median(),
            "cagr": cagr,
            "sd_growth": g.std(),
            "sd_growth_excl_outliers": g_ex.std(),
            "coef_variation": g.std() / g.mean(),
            "min_growth": g.min(), "min_year": int(g.idxmin()),
            "max_growth": g.max(), "max_year": int(g.idxmax()),
            "share_negative_years": (g < 0).mean() * 100,
            "gdppc_ppp_1960": first.gdppc_ppp,
            "gdppc_ppp_2019": last.gdppc_ppp,
            "gdppc_multiple_1960_2019": last.gdppc / first.gdppc,
            "mean_growth_1990_2019": g.loc[1990:].mean(),
            "sd_growth_1990_2019": g.loc[1990:].std(),
        })
    return pd.DataFrame(rows).round(2)


def _trend(s: pd.Series) -> float:
    s = s.dropna()
    return 100 * (np.log(s.iloc[-1]) - np.log(s.iloc[0])) / (s.index[-1] - s.index[0])


def drivers_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for iso in ORDER:
        d = df[(df.isocode == iso)].set_index("year")
        rows.append({
            "country": COUNTRIES[iso],
            "avg_pop_growth": d.loc[G0:, "g_pop"].mean(),
            "avg_inv_share": d.loc[G0:, "inv_share"].mean(),
            "avg_inv_share_1990_2019": d.loc[1990:, "inv_share"].mean(),
            "hc_1960": d.loc[START_YEAR, "hc"],
            "hc_2019": d.loc[END_YEAR, "hc"],
            "avg_hc_growth": d.loc[G0:, "g_hc"].mean(),
            # TFP trend growth: log change between first and last available year
            # (robust to the huge 1994/95 swings that distort an arithmetic mean)
            "tfp_trend_growth": _trend(d["rtfpna"]),
            "avg_openness": d.loc[G0:, "openness"].mean(),
            "avg_gov_share": d.loc[G0:, "gov_share"].mean(),
            "corr_growth_inv": d.loc[G0:, ["g_gdppc", "inv_share"]].corr().iloc[0, 1],
            "corr_growth_tfp": d.loc[G0:, ["g_gdppc", "g_tfp"]].corr().iloc[0, 1],
        })
    return pd.DataFrame(rows).round(2)


def growth_accounting(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    windows = {"1961-2019": (G0, END_YEAR), "1961-1989": (G0, 1989),
               "1990-2019": (1990, END_YEAR)}
    for iso in ORDER:
        d = df[df.isocode == iso].set_index("year")
        for label, (a, b) in windows.items():
            w = d.loc[a:b, ["ga_y", "ga_capital", "ga_human", "ga_tfp"]].mean()
            rows.append({"country": COUNTRIES[iso], "window": label,
                         "gdp_per_worker_growth": w.ga_y,
                         "capital_deepening": w.ga_capital,
                         "human_capital": w.ga_human,
                         "tfp": w.ga_tfp,
                         "tfp_share_pct": 100 * w.ga_tfp / w.ga_y})
    return pd.DataFrame(rows).round(2)


def by_decade(df: pd.DataFrame) -> pd.DataFrame:
    d = df[df.year >= G0].copy()
    d["decade"] = (d.year // 10 * 10).astype(str) + "s"
    d.loc[d.year == 2019, "decade"] = "2010s"
    out = d.pivot_table(index="decade", columns="country", values="g_gdppc", aggfunc="mean")
    return out[[COUNTRIES[i] for i in ORDER]].round(2)


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def label_line_end(ax, x, y, text, color):
    ax.annotate(text, xy=(x, y), xytext=(6, 0), textcoords="offset points",
                va="center", fontsize=9, color=ps.TEXT, fontweight="bold")
    ax.plot([x], [y], "o", color=color, ms=4)


def fig_levels(df):
    fig, ax = plt.subplots(figsize=(8, 4.3))
    for iso in ORDER:
        d = df[df.isocode == iso]
        ax.plot(d.year, d.gdppc_ppp, color=COUNTRY_COLORS[iso], label=COUNTRIES[iso])
        label_line_end(ax, d.year.iloc[-1], d.gdppc_ppp.iloc[-1], COUNTRIES[iso], COUNTRY_COLORS[iso])
    ax.set_yscale("log")
    ax.set_yticks([500, 1000, 2000, 5000, 10000, 20000, 50000])
    ax.get_yaxis().set_major_formatter(plt.FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax.set_ylabel("Real GDP per capita, 2017 US$ at PPP (log scale)")
    ax.set_xlim(START_YEAR, END_YEAR + 9)
    ax.set_title("Figure 1. Real GDP per capita, 1960-2019")
    ps.save(fig, FIG_DIR / "fig1_gdppc_levels.png")


def fig_annual(df):
    fig, axes = plt.subplots(3, 1, figsize=(8, 7.5), sharex=True)
    for ax, iso in zip(axes, ORDER):
        d = df[(df.isocode == iso) & (df.year >= G0)]
        c = COUNTRY_COLORS[iso]
        ax.bar(d.year, d.g_gdppc, color=c, alpha=0.55, width=0.8, label="Annual growth")
        roll = d.set_index("year").g_gdppc.rolling(10, min_periods=10).mean()
        ax.plot(roll.index, roll.values, color=ps.TEXT, lw=1.6, label="10-year moving average")
        ax.axhline(0, color="#999999", lw=0.8)
        ax.set_title(f"{COUNTRIES[iso]}  (mean {d.g_gdppc.mean():.1f}%, SD {d.g_gdppc.std():.1f} pp)",
                     fontsize=10)
        ax.set_ylabel("%")
    axes[0].legend(loc="lower left", ncol=2, fontsize=8)
    rwa = df[(df.isocode == "RWA")].set_index("year").g_gdppc
    axes[2].annotate(f"1994 genocide: {rwa[1994]:.0f}%", xy=(1994, rwa[1994]),
                     xytext=(2001, rwa[1994] + 5), fontsize=8,
                     arrowprops=dict(arrowstyle="-", color=ps.TEXT_2))
    fig.suptitle("Figure 2. Annual growth of real GDP per capita, 1961-2019",
                 x=0.01, ha="left", fontweight="bold", fontsize=11)
    fig.tight_layout()
    ps.save(fig, FIG_DIR / "fig2_annual_growth.png")


def fig_rolling(df):
    fig, ax = plt.subplots(figsize=(8, 4))
    for iso in ORDER:
        s = df[df.isocode == iso].set_index("year").g_gdppc.rolling(10, min_periods=10).mean().dropna()
        ax.plot(s.index, s.values, color=COUNTRY_COLORS[iso], label=COUNTRIES[iso])
        label_line_end(ax, s.index[-1], s.values[-1], COUNTRIES[iso], COUNTRY_COLORS[iso])
    ax.axhline(0, color="#999999", lw=0.8)
    ax.set_xlim(1969, END_YEAR + 8)
    ax.set_ylabel("Trailing 10-year average growth, %")
    ax.set_title("Figure 3. Smoothed growth trajectories (10-year moving average)")
    ps.save(fig, FIG_DIR / "fig3_rolling_growth.png")


def fig_distribution(df):
    fig, ax = plt.subplots(figsize=(7, 3.8))
    data = [df[(df.isocode == i) & (df.year >= G0)].g_gdppc.values for i in ORDER]
    bp = ax.boxplot(data, orientation="horizontal", patch_artist=True, widths=0.5,
                    tick_labels=[COUNTRIES[i] for i in ORDER],
                    medianprops=dict(color=ps.TEXT), flierprops=dict(marker="o", ms=4))
    for patch, iso in zip(bp["boxes"], ORDER):
        patch.set_facecolor(COUNTRY_COLORS[iso]); patch.set_alpha(0.6)
    ax.invert_yaxis()
    ax.axvline(0, color="#999999", lw=0.8)
    ax.set_xlabel("Annual GDP per capita growth, % (1961-2019)")
    ax.set_title("Figure 4. Distribution of annual growth rates (volatility)")
    ps.save(fig, FIG_DIR / "fig4_growth_distribution.png")


def fig_drivers(df):
    panels = [("inv_share", "Investment share of GDP (%)"),
              ("hc", "Human capital index"),
              ("g_pop", "Population growth (%)"),
              ("rtfpna", "TFP (national prices, 2017 = 1)")]
    fig, axes = plt.subplots(2, 2, figsize=(9, 6.2))
    for ax, (var, title) in zip(axes.flat, panels):
        for iso in ORDER:
            d = df[df.isocode == iso]
            ax.plot(d.year, d[var], color=COUNTRY_COLORS[iso], label=COUNTRIES[iso], lw=1.8)
        ax.set_title(title, fontsize=10)
    axes[0, 0].legend(fontsize=8, loc="upper left")
    fig.suptitle("Figure 5. Growth determinants in the three countries, 1960-2019",
                 x=0.01, ha="left", fontweight="bold", fontsize=11)
    fig.tight_layout()
    ps.save(fig, FIG_DIR / "fig5_drivers.png")


def fig_accounting(ga):
    d = ga[ga.window.isin(["1961-1989", "1990-2019"])].copy()
    d["label"] = d.country + "  " + d.window
    d = d.set_index("label")
    comps = [("capital_deepening", "Capital deepening", "#257de0"),
             ("human_capital", "Human capital", "#f2a600"),
             ("tfp", "TFP (residual)", "#6a4ce2")]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    y = np.array([0, 1, 2.6, 3.6, 5.2, 6.2])      # gaps between countries
    left_pos = np.zeros(len(d)); left_neg = np.zeros(len(d))
    for col, lab, c in comps:
        v = d[col].values
        left = np.where(v >= 0, left_pos, left_neg)
        ax.barh(y, v, left=left, color=c, label=lab, height=0.75, edgecolor="white", linewidth=2)
        left_pos += np.where(v >= 0, v, 0); left_neg += np.where(v < 0, v, 0)
    ax.scatter(d.gdp_per_worker_growth, y, color=ps.TEXT, zorder=5, s=28,
               label="GDP per worker growth (total)")
    for yi, v, right in zip(y, d.gdp_per_worker_growth, left_pos):
        ax.annotate(f"{v:.2f}", (max(v, right), yi), xytext=(8, 0), textcoords="offset points",
                    va="center", fontsize=8.5, fontweight="bold")
    ax.set_yticks(y, d.index); ax.invert_yaxis()
    ax.axvline(0, color="#999999", lw=0.8)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Average annual contribution, percentage points")
    ax.set_title("Figure 6. Growth accounting: sources of GDP-per-worker growth")
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.14), ncol=4, fontsize=8)
    ps.save(fig, FIG_DIR / "fig6_growth_accounting.png")


def main():
    df = pd.read_csv(DATA_CLEAN / "three_countries.csv")
    summary = growth_summary(df); summary.to_csv(TAB_DIR / "part2_growth_summary.csv", index=False)
    drivers = drivers_summary(df); drivers.to_csv(TAB_DIR / "part2_drivers_summary.csv", index=False)
    ga = growth_accounting(df); ga.to_csv(TAB_DIR / "part2_growth_accounting.csv", index=False)
    dec = by_decade(df); dec.to_csv(TAB_DIR / "part2_growth_by_decade.csv")
    with pd.option_context("display.width", 200, "display.max_columns", 30):
        print(summary.T); print(drivers.T); print(ga); print(dec)
    fig_levels(df); fig_annual(df); fig_rolling(df); fig_distribution(df)
    fig_drivers(df); fig_accounting(ga)


if __name__ == "__main__":
    main()
