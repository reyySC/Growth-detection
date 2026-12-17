"""
Step 5 - Part 4: determinants of growth across all 38 OECD members.

Design choices (justified in the report):
  * Main specification = long-run AVERAGES over 1995-2019 (one observation per
    country). Averaging removes business-cycle noise, which dominates annual
    changes, and matches the steady-state logic of the Solow/MRW framework.
    1995-2019 is the longest window in which all 38 members have every variable.
  * Robustness: (a) 1971-2019 window for the 32 members with long histories,
    (b) dropping Ireland and Luxembourg (GDP distorted by multinational profit
    shifting / cross-border commuters), (c) 5-year panel averages with period
    fixed effects, (d) annual pooled correlations for comparison.

Outputs:
  output/tables/part4_country_averages_1995_2019.csv
  output/tables/part4_correlations.csv
  output/tables/part4_regressions.csv
  output/tables/part4_aggregation_comparison.csv
  output/tables/part4_oecd_growth_accounting.csv
  output/figures/fig10_oecd_scatter.png
  output/figures/fig11_oecd_corr_matrix.png
  output/figures/fig9_aggregation_comparison.png
  output/figures/fig12_oecd_growth_accounting.png

Run:  python src/05_determinants_oecd.py
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.formula.api as smf

import plot_style as ps
from config import DATA_CLEAN, FIG_DIR, OECD_LONG, OECD_MAIN, TAB_DIR

ps.apply()

LABELS = {
    "growth": "GDP per capita growth (%)",
    "ln_y0": "Initial GDP per capita (log)",
    "inv": "Investment share (% GDP)",
    "popg": "Population growth (%)",
    "hc0": "Initial human capital index",
    "hcg": "Human capital growth (%)",
    "tfp": "TFP contribution (pp)",
    "gov": "Government consumption (% GDP)",
    "open": "Trade openness (% GDP)",
}
HIGHLIGHT = {"USA", "IRL", "LUX", "KOR", "GRC", "ITA", "LTU", "POL", "MEX"}


def country_averages(p: pd.DataFrame, window: tuple) -> pd.DataFrame:
    a, b = window
    w = p[p.year.between(a, b)]
    base = p[p.year == a - 1].set_index("isocode")
    out = w.groupby("isocode").agg(
        country=("country", "first"),
        growth=("g_gdppc", "mean"),
        popg=("g_pop", "mean"),
        inv=("inv_share", "mean"),
        hcg=("g_hc", "mean"),
        tfp=("ga_tfp", "mean"),
        cap=("ga_capital", "mean"),
        hum=("ga_human", "mean"),
        ypw=("ga_y", "mean"),
        gov=("gov_share", "mean"),
        open=("openness", "mean"),
        n_years=("g_gdppc", "count"),
    )
    out["ln_y0"] = np.log(base["gdppc_ppp"])
    out["y0"] = base["gdppc_ppp"]
    out["hc0"] = base["hc"]
    out = out.dropna(subset=["growth", "ln_y0", "inv", "popg", "hc0"])
    return out


def run_regressions(cs, cs_long, p) -> pd.DataFrame:
    specs = {
        "(1) Solow/MRW core": ("growth ~ ln_y0 + inv + popg + hc0", cs),
        "(2) + human capital growth": ("growth ~ ln_y0 + inv + popg + hc0 + hcg", cs),
        "(3) + gov. & openness": ("growth ~ ln_y0 + inv + popg + hc0 + hcg + gov + open", cs),
        "(4) excl. IRL & LUX": ("growth ~ ln_y0 + inv + popg + hc0 + hcg",
                                cs.drop(index=["IRL", "LUX"])),
        "(5) 1971-2019 window": ("growth ~ ln_y0 + inv + popg + hc0 + hcg", cs_long),
    }
    rows = []
    for name, (f, data) in specs.items():
        m = smf.ols(f, data=data).fit(cov_type="HC1")
        for var in m.params.index:
            rows.append({"model": name, "variable": var, "coef": m.params[var],
                         "se": m.bse[var], "p_value": m.pvalues[var],
                         "n": int(m.nobs), "r2": m.rsquared, "adj_r2": m.rsquared_adj})
    # (6) 5-year panel averages with period fixed effects, SE clustered by country
    pan = five_year_panel(p)
    m = smf.ols("growth ~ ln_y0 + inv + popg + hc0 + hcg + C(period)", data=pan).fit(
        cov_type="cluster", cov_kwds={"groups": pan["iso_code"]})
    for var in m.params.index:
        if var.startswith("C(period)"):
            continue
        rows.append({"model": "(6) 5-yr panel, period FE", "variable": var,
                     "coef": m.params[var], "se": m.bse[var], "p_value": m.pvalues[var],
                     "n": int(m.nobs), "r2": m.rsquared, "adj_r2": m.rsquared_adj})
    return pd.DataFrame(rows)


def standardized_betas(cs) -> pd.Series:
    cols = ["ln_y0", "inv", "popg", "hc0", "hcg"]
    z = (cs[cols + ["growth"]] - cs[cols + ["growth"]].mean()) / cs[cols + ["growth"]].std()
    m = smf.ols("growth ~ " + " + ".join(cols), data=z).fit(cov_type="HC1")
    return m.params.drop("Intercept")


def five_year_panel(p: pd.DataFrame) -> pd.DataFrame:
    a, b = OECD_MAIN
    w = p[p.year.between(a, b)].copy()
    w["period"] = ((w.year - a) // 5) * 5 + a
    agg = w.groupby(["isocode", "period"]).agg(
        growth=("g_gdppc", "mean"), inv=("inv_share", "mean"),
        popg=("g_pop", "mean"), hcg=("g_hc", "mean"), tfp=("ga_tfp", "mean"),
        gov=("gov_share", "mean"), open=("openness", "mean")).reset_index()
    base = p[["isocode", "year", "gdppc_ppp", "hc"]].copy()
    base["period"] = base["year"] + 1
    agg = agg.merge(base[["isocode", "period", "gdppc_ppp", "hc"]], on=["isocode", "period"])
    agg["ln_y0"] = np.log(agg.pop("gdppc_ppp"))
    agg["hc0"] = agg.pop("hc")
    return agg.rename(columns={"isocode": "iso_code"})


def aggregation_comparison(cs, p) -> pd.DataFrame:
    """Correlation of growth with each variable under three aggregation choices."""
    a, b = OECD_MAIN
    annual = p[p.year.between(a, b)].rename(columns={
        "g_gdppc": "growth", "inv_share": "inv", "g_pop": "popg", "g_hc": "hcg",
        "ga_tfp": "tfp", "gov_share": "gov", "openness": "open"})
    pan = five_year_panel(p)
    rows = []
    for v in ["inv", "popg", "hcg", "tfp", "gov", "open"]:
        rows.append({"variable": v,
                     "annual_pooled": annual[["growth", v]].corr().iloc[0, 1],
                     "five_year_pooled": pan[["growth", v]].corr().iloc[0, 1],
                     "long_run_average": cs[["growth", v]].corr().iloc[0, 1]})
    # within-country annual correlation: mean over countries of corr(growth_t, x_t)
    within = annual.groupby("isocode").apply(
        lambda g: g[["growth", "inv", "popg", "hcg", "tfp", "gov", "open"]].corr().iloc[0, 1:],
        include_groups=False).mean()
    out = pd.DataFrame(rows).set_index("variable")
    out["annual_within_country_avg"] = within
    return out.round(3)


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def fig_scatter(cs):
    vars_ = ["ln_y0", "inv", "popg", "hc0", "hcg", "tfp"]
    fig, axes = plt.subplots(2, 3, figsize=(11, 7))
    for ax, v in zip(axes.flat, vars_):
        x, y = cs[v], cs["growth"]
        ax.scatter(x, y, s=34, color="#257de0", alpha=0.85, edgecolor="white", linewidth=1.2, zorder=3)
        b, a0 = np.polyfit(x, y, 1)
        xs = np.linspace(x.min(), x.max(), 50)
        ax.plot(xs, a0 + b * xs, color=ps.TEXT, lw=1.4, zorder=4)
        r = np.corrcoef(x, y)[0, 1]
        ax.text(0.03, 0.95, f"r = {r:.2f}\nslope = {b:.2f}", transform=ax.transAxes,
                va="top", fontsize=8.5, fontweight="bold",
                bbox=dict(fc="white", ec="none", alpha=0.8))
        for iso in cs.index.intersection(list(HIGHLIGHT)):
            ax.annotate(iso, (x[iso], y[iso]), xytext=(4, 3), textcoords="offset points",
                        fontsize=7, color=ps.TEXT_2)
        ax.set_xlabel(LABELS[v], fontsize=9)
        ax.set_ylim(0, 6)
        ax.set_ylabel("Avg. GDP pc growth (%)", fontsize=9)
    fig.suptitle("Figure 10. OECD (38 members): average GDP per capita growth vs. determinants, 1995-2019",
                 x=0.01, ha="left", fontweight="bold", fontsize=11)
    fig.tight_layout()
    ps.save(fig, FIG_DIR / "fig10_oecd_scatter.png")


def fig_corr(cs):
    cols = ["growth", "ln_y0", "inv", "popg", "hc0", "hcg", "tfp", "gov", "open"]
    c = cs[cols].corr()
    fig, ax = plt.subplots(figsize=(8, 6.6))
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("div", ["#c2410c", "#f2f2f2", "#1d5fb0"])
    im = ax.imshow(c.values, cmap=cmap, vmin=-1, vmax=1)
    short = [LABELS[k].split(" (")[0] for k in cols]
    ax.set_xticks(range(len(cols)), short, rotation=40, ha="right", fontsize=8.5)
    ax.set_yticks(range(len(cols)), short, fontsize=8.5)
    for i in range(len(cols)):
        for j in range(len(cols)):
            v = c.values[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7.5,
                    color="white" if abs(v) > 0.6 else ps.TEXT)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.colorbar(im, ax=ax, shrink=0.75, label="Pearson correlation")
    ax.set_title("Figure 11. Correlation matrix, OECD long-run averages 1995-2019 (n = 38)")
    ps.save(fig, FIG_DIR / "fig11_oecd_corr_matrix.png")
    return c


def fig_aggregation(agg):
    order = ["inv", "popg", "hcg", "tfp", "gov", "open"]
    cols = [("annual_pooled", "Annual, pooled", "#f47230"),
            ("five_year_pooled", "5-year averages, pooled", "#f2a600"),
            ("long_run_average", "25-year averages (cross-section)", "#257de0")]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = np.arange(len(order)); wdt = 0.26
    for k, (col, lab, c) in enumerate(cols):
        ax.bar(x + (k - 1) * wdt, agg.loc[order, col], width=wdt - 0.03, color=c, label=lab)
    ax.axhline(0, color="#999999", lw=0.8)
    ax.set_xticks(x, [LABELS[v].split(" (")[0].replace(" ", "\n", 1) for v in order], fontsize=8.5)
    ax.set_ylabel("Correlation with GDP pc growth")
    ax.set_ylim(-1, 1)
    ax.grid(axis="x", visible=False)
    ax.legend(fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    ax.set_title("Figure 9. The same relationship looks different at different frequencies")
    ps.save(fig, FIG_DIR / "fig9_aggregation_comparison.png")


def fig_oecd_accounting(cs):
    d = cs.sort_values("ypw")
    comps = [("cap", "Capital deepening", "#257de0"),
             ("hum", "Human capital", "#f2a600"),
             ("tfp", "TFP (residual)", "#6a4ce2")]
    fig, ax = plt.subplots(figsize=(8, 9.5))
    y = np.arange(len(d))
    lp = np.zeros(len(d)); ln = np.zeros(len(d))
    for col, lab, c in comps:
        v = d[col].values
        left = np.where(v >= 0, lp, ln)
        ax.barh(y, v, left=left, color=c, label=lab, height=0.72, edgecolor="white", linewidth=1)
        lp += np.where(v >= 0, v, 0); ln += np.where(v < 0, v, 0)
    ax.scatter(d.ypw, y, color=ps.TEXT, s=14, zorder=5, label="GDP per worker growth")
    short = {"United States of America": "United States", "Republic of Korea": "Korea",
             "Czech Republic": "Czechia"}
    ax.set_yticks(y, [short.get(c, c) for c in d.country], fontsize=8)
    ax.axvline(0, color="#999999", lw=0.8)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Average annual contribution, pp (1995-2019)")
    ax.set_title("Figure 12. Sources of GDP-per-worker growth, OECD members 1995-2019")
    ax.legend(fontsize=8, ncol=2, loc="lower right")
    ps.save(fig, FIG_DIR / "fig12_oecd_growth_accounting.png")


def main():
    p = pd.read_csv(DATA_CLEAN / "oecd_panel.csv")
    cs = country_averages(p, OECD_MAIN)
    cs_long = country_averages(p, OECD_LONG)
    cs_long = cs_long[cs_long.n_years == OECD_LONG[1] - OECD_LONG[0] + 1]
    print(f"Main cross-section: {len(cs)} countries; long window: {len(cs_long)} countries")
    print("Excluded from long window:", sorted(set(cs.index) - set(cs_long.index)))

    cs.round(3).to_csv(TAB_DIR / "part4_country_averages_1995_2019.csv")
    acc = cs[["country", "ypw", "cap", "hum", "tfp"]].copy()
    acc["main_source"] = acc[["cap", "hum", "tfp"]].idxmax(axis=1).map(
        {"cap": "Capital deepening", "hum": "Human capital", "tfp": "TFP"})
    acc.sort_values("ypw", ascending=False).round(2).to_csv(
        TAB_DIR / "part4_oecd_growth_accounting.csv")
    print(acc.main_source.value_counts())

    reg = run_regressions(cs, cs_long, p)
    reg.round(4).to_csv(TAB_DIR / "part4_regressions.csv", index=False)
    betas = standardized_betas(cs)
    betas.round(3).to_csv(TAB_DIR / "part4_standardized_betas.csv", header=["beta"])
    agg = aggregation_comparison(cs, p)
    agg.to_csv(TAB_DIR / "part4_aggregation_comparison.csv")

    corr = fig_corr(cs)
    corr.round(3).to_csv(TAB_DIR / "part4_correlations.csv")
    fig_scatter(cs)
    fig_aggregation(agg)
    fig_oecd_accounting(cs)

    with pd.option_context("display.width", 200, "display.max_rows", 200):
        print(corr["growth"].round(2))
        print(reg.pivot_table(index="variable", columns="model", values="coef").round(3))
        print(reg.pivot_table(index="variable", columns="model", values="p_value").round(3))
        print(reg.groupby("model")[["n", "r2", "adj_r2"]].first().round(3))
        print(betas.round(3)); print(agg)
        print(cs[["growth", "ln_y0", "inv", "popg", "hc0", "hcg"]].describe().round(2))


if __name__ == "__main__":
    main()
