import os
import sys

# GerryChain's results depend on Python's hash seed; fix it so the chains reproduce exactly.
if os.environ.get("PYTHONHASHSEED") != "1":
    os.environ["PYTHONHASHSEED"] = "1"
    os.execv(sys.executable, [sys.executable] + sys.argv)

import data_prep
import figures
import population_deviation
import simulation
from config import OUT, GRAPH_JSON

RERUN_CHAINS = True   # False reuses the saved ensembles in outputs/

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)

    # 1. Districts outside the legal population limit after reassignment
    population_deviation.report()

    # 2. Side-by-side map: where people are incarcerated vs. where they are from
    figures.incarceration_vs_reallocation()

    # 3. Majority-Black districts across simulated plans
    if not GRAPH_JSON.exists():
        data_prep.build_graph()
    if RERUN_CHAINS or not all(simulation.pkl_path(r).exists() for r in simulation.RULES):
        simulation.run_all()
    figures.majority_black_density()
