import os
import sys
if os.environ.get("PYTHONHASHSEED") != "1":
    os.environ["PYTHONHASHSEED"] = "1"
    os.execv(sys.executable, [sys.executable] + sys.argv)
import la_sim, mt_sim, ms_sim, pop_results, vote_share_results, cvap_boxplots
import geopandas as gpd

def print_hi(name):
    # Use a breakpoint in the code line below to debug your script.
    print(f'Hi, {name}')  # Press F9 to toggle the breakpoint.

def run_sims():
    print("Montana Results:")
    merged = mt_sim.load_and_merge()
    merged.to_file("mt_bgs_merged.gpkg", driver="GPKG")
    graph = mt_sim.build_graph()
    graph.to_json("mt_bg_graph.json")
    mt_sim.adj_chain()
    mt_sim.unadj_chain()
    mt_sim.further_results()

    print("Louisiana Results:")
    merged = la_sim.load_and_merge()
    merged.to_file("la_bgs_merged.gpkg", driver="GPKG")
    graph = la_sim.build_graph()
    graph.to_json("la_bg_graph.json")
    la_sim.adj_chain()
    la_sim.unadj_chain()
    la_sim.further_results()

    print("Mississippi Results:")
    merged = ms_sim.load_and_merge()
    merged.to_file("ms_bgs_merged.gpkg", driver="GPKG")
    graph = ms_sim.build_graph()
    graph.to_json("ms_bg_graph.json")
    ms_sim.adj_chain()
    ms_sim.unadj_chain()
    ms_sim.further_results()


STATE_INFO = {
    "LA": {"n_districts": 105, "elections": ["PRES20", "USS20"]},
    "MT": {"n_districts": 100, "elections": ["PRES20", "GOV20", "SEN20"]},
    "MS": {"n_districts": 122, "elections": ["PRES20", "SEN20"]},
}


def run_seat_share_plots():
    for state, info in STATE_INFO.items():
        vote_share_results.seat_share_hist(
            f"adjusted_chain_results_{state}.pkl",
            f"unadjusted_chain_results_{state}.pkl",
            info["n_districts"],
            info["elections"],
            state=state,
        )
        vote_share_results.compare_adj_unadj_ttest(
            f"adjusted_chain_results_{state}.pkl",
            f"unadjusted_chain_results_{state}.pkl",
            info["elections"],
            state=state,
        )

def run_combined_seat_share_plot(election, candidate_name):
    """Builds the {state: {...}} dict seat_share_hist_combined() expects
    straight out of STATE_INFO, then produces one figure with a subplot
    per state (only states that actually ran this election) instead of
    separate per-state files -- e.g. run_combined_seat_share_plot("PRES20",
    "Biden") puts Louisiana/Montana/Mississippi side by side under one
    "PRES20: Districts Won by Biden" title.
    """
    states_info = {
        state: {
            "adj_chain_pkl": f"adjusted_chain_results_{state}.pkl",
            "unadj_chain_pkl": f"unadjusted_chain_results_{state}.pkl",
            "n_districts": info["n_districts"],
        }
        for state, info in STATE_INFO.items()
    }
    vote_share_results.seat_share_hist_combined(states_info, election, candidate_name=candidate_name)

def prep_mt_data():
    # data prep for MT
    gdf_rawpop = gpd.read_file("data/MT/mt_pl2020_vtd/mt_pl2020_p1_b.shp")
    gdf_rawpop["GEOID20"] = gdf_rawpop["GEOID20"].astype(str)
    gdf_adjpop = gpd.read_file("data/MT/mt_adj_vtd_2020/MT_CensusBlocks_2020PrisonerAdjusted.shp")
    gdf_adjpop["BLOCK"] = gdf_adjpop["BLOCK"].astype(str)

    adjpop_attrs = gdf_adjpop.drop(columns="geometry")
    gdf_pops = gdf_rawpop.merge(adjpop_attrs,
                                left_on = "GEOID20",
                                right_on = "BLOCK",
                                how = "inner")
    return gdf_pops

# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    print_hi('PyCharm')
    #run_sims()

    vis_states = {
        "LA": pop_results.StateConfig(
            state="LA",
            shp_file="data/LA/la_2020_gen_2020_blocks/la_2020_gen_2020_blocks.shp",
            df_districts_file="data/LA/la_adj_2020/Louisiana_block_returning_data_BALANCED copy.csv",
            adjpop_col="adjtotal",
            pop_col="total",
            shp_join_col="GEOID20",
            df_join_col="blockid",
            district_col="district_h",
            district_filetype="csv",
            prison_shp_file="data/HIFLD_Louisiana_Prison_Locations/HIFLD_Louisiana_Prison_Locations.shp",
            prison_pop_col="POPULATION",
            prison_name_col="NAME",
            prison_diff_threshold=-1000,
            prison_type_col="TYPE",  # NEW: only consider these types
            prison_allowed_types=["STATE", "FEDERAL"],
            cvap_file = "data/CVAP_2016-2020_ACS_csv_files/SLDL.csv"

        ),
        "MT": pop_results.StateConfig(
            state="MT",
            shp_file=prep_mt_data(),  # pre-built GeoDataFrame, not a path
            df_districts_file="data/MT/mt_sldl_adopted_2023/blockequiv_final_house_districts_2023.xlsx",
            adjpop_col="ADJ_POPULA",
            pop_col="P0010001",
            shp_join_col="GEOID20",
            df_join_col="Block",
            district_col="DistrictID:1",
            district_filetype="excel",
            prison_shp_file=pop_results.build_mt_prisons_df(),
            prison_pop_col="POPULATION",
            prison_diff_threshold=-100,
            cvap_file="data/CVAP_2016-2020_ACS_csv_files/SLDL.csv"
        ),
        "MS": pop_results.StateConfig(
            state="MS",
            shp_file="data/MS/ms_2020_gen_2020_blocks/ms_2020_gen_2020_blocks.shp",
            df_districts_file="data/MS/ms_adjpop_2020/Mississippi_block_returning_data copy.csv",
            adjpop_col="adjtotal",
            pop_col="total",
            shp_join_col="GEOID20",
            df_join_col="blockid",
            district_col="district_h",
            district_filetype="csv",
            prison_shp_file="data/prison-boundaries-1-shapefile (1)/Prison_Boundaries.shp",
            prison_pop_col="POPULATION",
            prison_name_col="NAME",
            prison_diff_threshold=-600,
            prison_type_col="TYPE",  # NEW: only consider these types
            prison_allowed_types=["STATE", "FEDERAL"],
            cvap_file="data/CVAP_2020-2024_ACS_csv_files/SLDLC.csv"
        ),
    }

    # Uncomment the lines below to run the simulations and visualize findings
    #pop_results.results(vis_states)
    #pop_results.plot_all_single_state_choropleths(vis_states)
    #run_seat_share_plots()
    #run_combined_seat_share_plot("PRES20", "Biden")  # new: one combined LA/MT/MS figure for PRES20
    #facility_annotations = pop_results.get_pct_change_facility_annotations(vis_states)

    facility_annotations = {
        ("LA", "18"): "LOUISIANA STATE PENITENTIARY (ANGOLA)",
        ("MT", "76"): "MONTANA STATE PRISON",
        ("MS", "105"): "SOUTH MISSISSIPPI",
        ("MS", "68"): "FLOWOOD",
        ("MS", "26"): "MISSISSIPPI STATE PENITENTIARY"
    }

    #cvap_boxplots.plot_cvap_boxplots(vis_states, facility_annotations= facility_annotations)
    #pop_results.plot_reallocated_concentration(vis_states)
    #pop_results.plot_incarceration_pct_comparison(vis_states)
    #pop_results.summarize_incarceration_concentration(vis_states)



# See PyCharm help at https://www.jetbrains.com/help/pycharm/
