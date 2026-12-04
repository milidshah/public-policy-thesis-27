"""Enacted 2022 House plan: districts outside +/-5% once prisoners are counted at home."""

import pandas as pd

from config import OUT, DISTRICT_COL, TOTPOP_COL, ADJPOP_COL, LEGAL_LIMIT
from data_prep import load_blocks


def district_deviations():
    d = load_blocks().groupby(DISTRICT_COL)[[TOTPOP_COL, ADJPOP_COL]].sum().reset_index()
    for col, tag in [(TOTPOP_COL, "unadj"), (ADJPOP_COL, "adj")]:
        ideal = d[col].sum() / len(d)
        d[f"dev_{tag}"] = (d[col] - ideal) / ideal
        d[f"out_{tag}"] = d[f"dev_{tag}"].abs() > LEGAL_LIMIT
    d["pop_change"] = d[ADJPOP_COL] - d[TOTPOP_COL]
    d["pushed_out"] = d["out_adj"] & ~d["out_unadj"]
    d["pulled_in"] = ~d["out_adj"] & d["out_unadj"]
    return d


def _row(r):
    return (f"    HD {r[DISTRICT_COL]}: {r['dev_unadj']:+.1%} -> {r['dev_adj']:+.1%} "
            f"(pop change {r['pop_change']:+,.0f})")


def report():
    d = district_deviations()
    out = d[d["pushed_out"]].sort_values("dev_adj")
    under = out[out["dev_adj"] < -LEGAL_LIMIT]
    over = out[out["dev_adj"] > LEGAL_LIMIT]

    lines = ["2022 enacted Mississippi House plan (district_h)",
             f"  Districts outside +/-{LEGAL_LIMIT:.0%}:  counted at prison = {d['out_unadj'].sum()}, "
             f"counted at home = {d['out_adj'].sum()}",
             f"  Pushed outside the limit by reassignment: {d['pushed_out'].sum()}",
             f"  Brought back inside the limit:             {d['pulled_in'].sum()}"]
    for tag, name in [("unadj", "prison"), ("adj", "home")]:
        dev = d[f"dev_{tag}"]
        lines.append(f"  Counted at {name}: max deviation {dev.max():+.1%}, min {dev.min():+.1%}, "
                     f"total range {dev.max() - dev.min():.1%}")
    lines.append("  Largest deviations when counted at home:")
    worst = d.reindex(d["dev_adj"].abs().sort_values(ascending=False).index).head(10)
    lines += [_row(r) for _, r in worst.iterrows()]

    lines += ["", f"Districts pushed outside +/-{LEGAL_LIMIT:.0%} when counted at home: {len(out)}",
              f"  Under the limit (too few people): {len(under)}"]
    lines += [_row(r) for _, r in under.iterrows()]
    lines.append(f"  Over the limit (too many people): {len(over)}")
    lines += [_row(r) for _, r in over.iterrows()]
    if len(under):
        lines.append(f"  Under-limit districts lose {-under['pop_change'].max():,.0f} to "
                     f"{-under['pop_change'].min():,.0f} people each")
    if len(over):
        lines.append(f"  Over-limit districts gain at most {over['pop_change'].max():,.0f} people; "
                     f"under prison counts they were already at {over['dev_unadj'].min():+.1%} "
                     f"to {over['dev_unadj'].max():+.1%}")

    text = "\n".join(lines)
    print("\n" + text)
    (OUT / "districts_outside_limit.txt").write_text(text + "\n")

    table = pd.concat([under.assign(group="Below the limit (too few residents)"),
                       over.assign(group="Above the limit (too many residents)")])
    pd.DataFrame({
        "group": table["group"],
        "district": "HD " + table[DISTRICT_COL].astype(str),
        "deviation_from_ideal_pct": (table["dev_adj"] * 100).round(2),
        "population_change": table["pop_change"].round().astype(int),
    }).to_csv(OUT / "districts_outside_limit.csv", index=False)
    d.to_csv(OUT / "enacted_district_deviations.csv", index=False)
    print("Saved districts_outside_limit.txt, districts_outside_limit.csv, "
          "enacted_district_deviations.csv")
