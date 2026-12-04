"""The two thesis figures for Mississippi."""

import re

import geopandas as gpd
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns
from adjustText import adjust_text
from matplotlib.colors import PowerNorm

from config import (OUT, POP_CSV, ELECTION_SHP, PRISON_SHP, BLOCK_COL, DISTRICT_COL,
                    TOTPOP_COL, ADJPOP_COL, BLACK_COL, MAJORITY, EPSILON, use_carlito)
from simulation import load_results

PRISON_DIFF_THRESHOLD = -600            # label prisons in districts that lose >= 600 people
PRISON_TYPES = {"STATE", "FEDERAL"}
PRISON_SUFFIX = re.compile(r"\s*\bcorrectional\s+(facility|institute|institution|center)\b\s*",
                           re.IGNORECASE)
PRISON_NAME_OVERRIDES = {
    "FLOWOOD RESTITUTION/TECHNICAL VIOLATION/COMMUNITY WORK CENTER": "FLOWOOD",
}


# ---------------------------------------------------------------- incarceration vs. reallocation map
def districts_gdf():
    shapes = gpd.read_file(ELECTION_SHP)
    shapes["GEOID20"] = shapes["GEOID20"].astype(str).str.strip()
    blocks = pd.read_csv(POP_CSV)
    blocks[BLOCK_COL] = blocks[BLOCK_COL].astype(str).str.strip()

    d = (shapes.merge(blocks, left_on="GEOID20", right_on=BLOCK_COL, how="inner")
               .dissolve(by=DISTRICT_COL, aggfunc={TOTPOP_COL: "sum", ADJPOP_COL: "sum"})
               .reset_index())
    d["pop_diff"] = d[ADJPOP_COL] - d[TOTPOP_COL]
    incarcerated = (-d["pop_diff"]).clip(lower=0)
    reallocated = d["pop_diff"].clip(lower=0)
    d["incarc_pct_unadj"] = np.where(d[TOTPOP_COL] > 0, incarcerated / d[TOTPOP_COL] * 100, np.nan)
    d["reallocated_pct_adj"] = np.where(d[ADJPOP_COL] > 0, reallocated / d[ADJPOP_COL] * 100, np.nan)
    return d


def load_prisons(districts):
    p = gpd.read_file(PRISON_SHP)
    p = p[p["STATE"].astype(str).str.strip().str.upper() == "MS"]
    p = p[p["TYPE"].astype(str).str.strip().str.upper().isin(PRISON_TYPES)]
    p = p[(p["POPULATION"] != -999) & p.geometry.notna() & ~p.geometry.is_empty].copy()
    p["geometry"] = p.geometry.apply(lambda g: g if g.geom_type == "Point" else g.centroid)
    p["NAME"] = (p["NAME"].astype(str)
                 .str.replace(PRISON_SUFFIX, " ", regex=True)
                 .str.replace(r"\s+", " ", regex=True).str.strip()
                 .replace(PRISON_NAME_OVERRIDES))

    joined = gpd.sjoin(p.to_crs(districts.crs), districts[["pop_diff", "geometry"]],
                       how="inner", predicate="within")
    joined = joined[joined["pop_diff"] <= PRISON_DIFF_THRESHOLD]
    joined = (joined.groupby("index_right", group_keys=False)
                    .apply(lambda g: g.nlargest(1, "POPULATION")))
    return p.loc[p.index.isin(joined.index)].reset_index(drop=True).to_crs(districts.crs)


def plot_prisons(ax, prisons, districts):
    prisons.plot(ax=ax, color="black", marker="o", markersize=70, edgecolor="white",
                 linewidth=2.5, zorder=5)
    hd = gpd.sjoin(prisons, districts[[DISTRICT_COL, "geometry"]], how="left",
                   predicate="within")[DISTRICT_COL].to_dict()
    texts = []
    for i, row in enumerate(prisons.itertuples(index=False)):
        label = f"{row.NAME} (HD {hd.get(i)})" if pd.notna(hd.get(i)) else str(row.NAME)
        t = ax.text(float(row.geometry.x), float(row.geometry.y), label, fontsize=8,
                    fontweight="bold", color="black", zorder=6)
        t.set_path_effects([pe.withStroke(linewidth=3, foreground="white")])
        texts.append(t)
    if texts:
        adjust_text(texts, ax=ax, arrowprops=dict(arrowstyle="-", color="black", lw=2.0),
                    min_arrow_len=0, expand=(1.4, 1.6), force_text=(0.5, 0.8))


def incarceration_vs_reallocation():
    use_carlito()
    d = districts_gdf()
    cmap = "YlOrRd"
    max_pct = max(d["incarc_pct_unadj"].max(), d["reallocated_pct_adj"].max())
    norm = PowerNorm(gamma=0.35, vmin=0, vmax=float(np.ceil(max_pct * 10) / 10))
    outline = d.dissolve()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 6))
    for ax, col, title in [(ax1, "incarc_pct_unadj", "Where People Are Incarcerated"),
                           (ax2, "reallocated_pct_adj", "Where Incarcerated People Are From")]:
        d.plot(column=col, ax=ax, cmap=cmap, norm=norm, edgecolor="lightgray", linewidth=0.5)
        outline.boundary.plot(ax=ax, color="black", linewidth=2.2, zorder=4)
        ax.set_title(title, fontsize=18, fontweight="bold")
        ax.axis("off")
    plot_prisons(ax1, load_prisons(d), d)

    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=[ax1, ax2], orientation="horizontal", fraction=0.045,
                        pad=0.08, shrink=0.75)
    cbar.set_ticks([0, 0.1, 0.25, 0.5, 1, 2, 5, 10])
    cbar.ax.xaxis.set_major_formatter(mticker.FormatStrFormatter("%g"))
    cbar.set_label("Percentage of District Population Incarcerated", fontsize=11)
    cbar.ax.tick_params(labelsize=9)

    fig.suptitle("Mississippi: Incarceration and Population Reallocation", fontsize=25,
                 fontweight="bold")
    fig.subplots_adjust(left=0.03, right=0.97, top=0.85, bottom=0.18, wspace=0.12)
    out = OUT / "MS_incarceration_vs_reallocation.png"
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {out.name}")


# ---------------------------------------------------------------- majority-Black districts
def enacted_majority_black():
    blocks = pd.read_csv(POP_CSV)
    d = blocks.groupby(DISTRICT_COL)[[TOTPOP_COL, BLACK_COL]].sum()
    return int((d[BLACK_COL] / d[TOTPOP_COL] > MAJORITY).sum())


def majority_black_density():
    use_carlito()
    res = load_results()
    nmb = {r: (res[r]["black_share"] > MAJORITY).sum(axis=1) for r in res}
    enacted = enacted_majority_black()

    fig, ax = plt.subplots(figsize=(10, 7.5))
    for rule, color, name in [("unadj", "gray", "Unadjusted"), ("adj", "blue", "Adjusted")]:
        sns.kdeplot(x=nmb[rule], fill=True, bw_adjust=2.0, gridsize=500, alpha=0.3,
                    color=color, linewidth=2.5,
                    label=f"{name} (Median: {np.median(nmb[rule]):.1f} districts)", ax=ax)
    ax.axvline(enacted, color="black", linestyle="--", linewidth=2,
               label=f"Enacted 2022 Plan ({enacted} districts)")
    ax.set_xlim(right=enacted + 1.5)

    ax.set_xlabel("Majority-Black Districts", fontsize=20, fontweight="bold")
    ax.set_ylabel("Probability Density", fontsize=20, fontweight="bold")
    ax.set_title("Distribution of Majority-Black Districts", fontsize=25, fontweight="bold", pad=35)
    ax.text(0.5, 1.02,
            f"(Using Black Share of Total Population, ±{EPSILON:.0%} Population Tolerance)",
            transform=ax.transAxes, ha="center", va="bottom", fontsize=20, fontweight="bold")
    ax.tick_params(axis="both", labelsize=14)
    ax.legend(fontsize=14, loc="upper left")

    plt.tight_layout()
    out = OUT / "majority_black_density_eps05.png"
    plt.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {out.name}")
