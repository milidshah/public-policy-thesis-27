"""ReCom ensembles of Mississippi House plans under each population count."""

import pickle
import random
from functools import partial

import numpy as np
from gerrychain import Partition, MarkovChain
from gerrychain.accept import always_accept
from gerrychain.constraints import within_percent_of_ideal_population
from gerrychain.proposals import recom
from gerrychain.tree import recursive_tree_part, bipartition_tree
from gerrychain.updaters import Tally, cut_edges

from config import (OUT, N_DISTRICTS, EPSILON, TOTAL_STEPS, BURN_IN, NODE_REPEATS,
                    TOTPOP_COL, ADJPOP_COL, BLACK_COL, ADJBLACK_COL)
from data_prep import graph_with_race

# population balanced, Black count that goes with it, (starting-plan seed, chain seed)
RULES = {
    "adj":   {"pop": ADJPOP_COL, "black": ADJBLACK_COL, "seeds": (0, 1)},
    "unadj": {"pop": TOTPOP_COL, "black": BLACK_COL, "seeds": (0, 0)},
}


def pkl_path(rule):
    return OUT / f"ms_ensemble_{rule}_eps{int(round(EPSILON * 100)):02d}.pkl"


def _starting_plan(graph, pop_col, ideal, seed):
    random.seed(seed)
    np.random.seed(seed)
    try:
        return recursive_tree_part(graph, parts=range(N_DISTRICTS), pop_target=ideal,
                                   pop_col=pop_col, epsilon=EPSILON)
    except RuntimeError:
        for retry in range(1, 21):
            random.seed(seed + 100 * retry)
            np.random.seed(seed + 100 * retry)
            try:
                plan = recursive_tree_part(
                    graph, parts=range(N_DISTRICTS), pop_target=ideal, pop_col=pop_col,
                    epsilon=EPSILON, method=partial(bipartition_tree, max_attempts=3000))
                print(f"  starting plan found on retry {retry} (seed {seed + 100 * retry})")
                return plan
            except RuntimeError:
                continue
    raise RuntimeError(f"No starting plan within +/-{EPSILON:.0%} after 20 retries")


def run_chain(graph, rule):
    cfg = RULES[rule]
    pop_col = cfg["pop"]
    updaters = {
        "population": Tally(pop_col, alias="population"),
        "black": Tally(cfg["black"], alias="black"),
        "cut_edges": cut_edges,
    }
    ideal = sum(graph.nodes[n][pop_col] for n in graph.nodes) / N_DISTRICTS
    init_seed, chain_seed = cfg["seeds"]

    initial = Partition(graph, assignment=_starting_plan(graph, pop_col, ideal, init_seed),
                        updaters=updaters)
    proposal = partial(recom, pop_col=pop_col, pop_target=ideal, epsilon=EPSILON,
                       node_repeats=NODE_REPEATS,
                       method=partial(bipartition_tree, max_attempts=100,
                                      allow_pair_reselection=True))
    random.seed(chain_seed)
    np.random.seed(chain_seed)
    chain = MarkovChain(proposal=proposal,
                        constraints=[within_percent_of_ideal_population(initial, EPSILON)],
                        accept=always_accept, initial_state=initial, total_steps=TOTAL_STEPS)

    black_share = []
    for i, part in enumerate(chain):
        if i % 1000 == 0:
            print(f"  [{rule}] step {i}/{TOTAL_STEPS}")
        if i < BURN_IN:
            continue
        dists = list(part.parts)
        pop = np.array([part["population"][d] for d in dists])
        blk = np.array([part["black"][d] for d in dists])
        black_share.append(np.sort(blk / pop))
    return {"black_share": np.array(black_share)}


def run_all():
    graph = graph_with_race()
    for rule in RULES:
        print(f"\nRunning {rule} chain at +/-{EPSILON:.0%}")
        res = run_chain(graph, rule)
        with open(pkl_path(rule), "wb") as f:
            pickle.dump(res, f)
        print(f"Saved {pkl_path(rule).name}")


def load_results():
    out = {}
    for rule in RULES:
        with open(pkl_path(rule), "rb") as f:
            out[rule] = pickle.load(f)
    return out
