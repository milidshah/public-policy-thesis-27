from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"

POP_CSV = DATA / "ms_prison_adjusted_population" / "Mississippi_block_returning_data.csv"
ELECTION_SHP = f"zip://{DATA / 'ms_blocks_2020_election.zip'}!ms_2020_gen_2020_blocks.shp"
PRISON_SHP = DATA / "prison_boundaries" / "Prison_Boundaries.shp"
GRAPH_JSON = OUT / "ms_bg_graph.json"

BLOCK_COL = "blockid"
DISTRICT_COL = "district_h"          # 2022 enacted Mississippi House plan
TOTPOP_COL, ADJPOP_COL = "total", "adjtotal"      # counted at prison / at home
BLACK_COL, ADJBLACK_COL = "black", "adjblack"

N_DISTRICTS = 122
LEGAL_LIMIT = 0.05
EPSILON = 0.05
TOTAL_STEPS = 10000
BURN_IN = 1000
NODE_REPEATS = 2
MAJORITY = 0.5

ELECTION_VOTE_COLS = ["G20PREDBID", "G20PRERTRU", "G20USSDESP", "G20USSRHYD"]


def use_carlito():
    for f in (ROOT / "fonts").glob("*.ttf"):
        font_manager.fontManager.addfont(str(f))
    plt.rcParams["font.family"] = "Carlito"
