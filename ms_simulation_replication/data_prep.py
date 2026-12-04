"""Builds the block-group adjacency graph used by the simulations."""

import geopandas as gpd
import networkx as nx
import pandas as pd
from gerrychain import Graph

from config import (POP_CSV, ELECTION_SHP, GRAPH_JSON, OUT, BLOCK_COL,
                    TOTPOP_COL, ADJPOP_COL, BLACK_COL, ADJBLACK_COL, ELECTION_VOTE_COLS)


def load_blocks():
    df = pd.read_csv(POP_CSV)
    df[BLOCK_COL] = df[BLOCK_COL].astype(str).str.strip().str.zfill(15)
    return df


def merge_block_groups():
    """Election-block geometry dissolved to block groups, joined to both population counts."""
    blocks = load_blocks()
    blocks["BG_GEOID"] = blocks[BLOCK_COL].str[:12]

    elect = gpd.read_file(ELECTION_SHP)
    elect = elect.to_crs(elect.estimate_utm_crs())
    elect["GEOID20"] = elect["GEOID20"].astype(str).str.strip().str.zfill(15)
    elect["BG_GEOID"] = elect["GEOID20"].str[:12]

    pop_by_bg = blocks.groupby("BG_GEOID")[[TOTPOP_COL, ADJPOP_COL]].sum().reset_index()
    elect_by_bg = elect.dissolve(by="BG_GEOID",
                                 aggfunc={c: "sum" for c in ELECTION_VOTE_COLS}).reset_index()
    merged = elect_by_bg.merge(pop_by_bg, on="BG_GEOID", how="left")

    assert merged[TOTPOP_COL].sum() == blocks[TOTPOP_COL].sum()
    assert merged[[TOTPOP_COL, ADJPOP_COL]].notna().all().all()
    return merged


def build_graph():
    """Writes outputs/ms_bg_graph.json (one node per block group)."""
    OUT.mkdir(exist_ok=True)
    gpkg = OUT / "ms_bgs_merged.gpkg"
    merge_block_groups().to_file(gpkg, driver="GPKG")

    gdf = gpd.read_file(gpkg)
    gdf["BG_GEOID"] = gdf["BG_GEOID"].astype(str).str.strip()
    gdf = gdf.set_index("BG_GEOID", drop=False)
    graph = Graph.from_geodataframe(gdf, ignore_errors=True)
    assert nx.is_connected(graph)
    graph.to_json(str(GRAPH_JSON))
    print(f"Graph: {len(graph.nodes)} block groups, {len(graph.edges)} edges -> {GRAPH_JSON.name}")


def graph_with_race():
    """The saved graph plus block-group Black population under both counting rules."""
    blocks = load_blocks()
    blocks["BG_GEOID"] = blocks[BLOCK_COL].str[:12]
    by_bg = blocks.groupby("BG_GEOID")[[BLACK_COL, ADJBLACK_COL]].sum()

    graph = Graph.from_json(str(GRAPH_JSON))
    for n in graph.nodes:
        key = str(graph.nodes[n]["BG_GEOID"]).strip()
        for col in (BLACK_COL, ADJBLACK_COL):
            graph.nodes[n][col] = float(by_bg.at[key, col]) if key in by_bg.index else 0.0
    return graph
