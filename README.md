# Mili Shah (T '27)

# Duke Public Policy Honors Thesis

Code to replicate the analysis and findings from my public policy honors thesis, **"Who Counts? Evaluating the Representational Implications of Prison Gerrymandering Reform across the United States."**

The thesis has two parts, each with its own folder:

| Part | Folder | What it produces |
|------------------------|------------------------|------------------------|
| 1\. Effect of prison gerrymandering reform on U.S. House elections | [`regression_replication/`](regression_replication/) | Staggered difference-in-differences (Callaway & Sant'Anna) estimates, event study, heterogeneity by incarceration level |
| 2\. Mississippi state House simulation | [`ms_simulation_replication/`](ms_simulation_replication/) | Districts pushed outside the ±5% population limit, incarceration/reallocation map, majority-Black district ensembles |

> **The Mississippi counterfactual population data is confidential and is not included in this repository.** This block-level file that reassigns incarcerated people in Mississippi back to their home (sentencing/booking) address was provided to me by Kramer, Remster, and Wilson of Villanova University and cannot be shared. Every step of the Mississippi simulation depends on it, so Part 2 cannot be run without obtaining the file directly from the authors. Part 1 (the regressions) uses only public data and can be fully replicated.

------------------------------------------------------------------------

## Repository structure

```         
.
├── regression_replication/
│   ├── EDA-regressions.qmd            # all R code for Part 1 (renders to PDF)
│   ├── reproduce-thesis-findings.Rproj
│   └── data/
│       ├── 1976-2024-house.tab                    # MIT Election Lab U.S. House returns
│       └── PRISONPOP_US_GQ_block10_4_21_11.zip    # PPI 2010 Advance Group Quarters block file
└── ms_simulation_replication/
    ├── main.py                  # runs the whole Mississippi pipeline
    ├── config.py                # file paths, column names, chain settings
    ├── data_prep.py             # builds the block group adjacency graph
    ├── population_deviation.py  # enacted plan deviations after reassignment
    ├── simulation.py            # GerryChain ReCom ensembles
    ├── figures.py               # map and majority-Black density plot
    ├── requirements.txt
    ├── fonts/                   
    └── data/
        ├── ms_blocks_2020_election.zip   # RDH/VEST 2020 MS election results on 2020 blocks
        ├── prison_boundaries/            # HIFLD Prison Boundaries shapefile
        └── ms_prison_adjusted_population/   # NOT INCLUDED (confidential)
```

------------------------------------------------------------------------

## Part 1: Regression findings

All code is in [`regression_replication/EDA-regressions.qmd`](regression_replication/EDA-regressions.qmd). It does the following:

1.  **Cleans U.S. House general election returns** (MIT Election Data and Science Lab, 1976–2024), restricting to **2000–2024** and dropping D.C.
2.  **Builds the two party Democratic vote share outcome variable**: Races won by a third party are dropped. Placeholder "candidates" from ranked-choice reporting (write-ins, blanks, over/under votes, etc.) are removed. Uncontested races are imputed with the 75/25 rule.
3.  **Defines treatment by the first election after each state ended prison gerrymandering:**
    - Maryland: 2012
    - California, Colorado, New Jersey, Virginia, Washington: 2022
    - Controls are not-yet-treated states.
4.  **Estimates the main model with the Callaway & Sant'Anna (2021) staggered DiD estimator**:
5.  **Descriptive prison/population analysis**:
    - prisons per congressional district vs. district population
    - share of residents vs. prisons by urban/rural county type.
6.  **Heterogeneity analysis** using the Prison Policy Initiative's cleaned 2010 Census Advance Group Quarters block file:

### Before running the code:

- Install the relevant R packages that are loaded in the `.qmd` file but not in your own environment.
- Get a free Census API key to replicate the descriptive prison-vs-population plot. Request one at <https://api.census.gov/data/key_signup.html>, then set it as an environment variable before running.

### Steps

1.  Clone the repository and open `regression_replication/reproduce-thesis-findings.Rproj` in RStudio

2.  Unzip the PPI group quarters file in place so that the folder `data/PRISONPOP_US_GQ_block10_4_21_11/` exists:

3.  Set your Census API key.

4.  Render the document

### Outputs

- Before/after histograms of Democratic vote share for each treated state
- Group-time ATT table with pooled ATT
- Event study plots (pooled and by adoption cohort)
- Prison/population descriptive plots
- Printed summaries of the simple and dynamic ATTs for the high- and low-incarceration panels

------------------------------------------------------------------------

## Part 2: Mississippi simulation findings (Python)

> This part requires the confidential file `data/ms_prison_adjusted_population/Mississippi_block_returning_data.csv`, which is not in this repository.

Run through [`ms_simulation_replication/main.py`](ms_simulation_replication/main.py), which calls the other modules in order:

1.  **Districts outside the legal population limit** ([`population_deviation.py`](ms_simulation_replication/population_deviation.py)).
    - Holding the enacted 2022 Mississippi House plan (122 districts) fixed, it compares each district's deviation from the ideal population when incarcerated people are counted at the prison (unadjusted) versus at home (adjusted).
2.  **Incarceration vs. reallocation map** ([`figures.py`](ms_simulation_replication/figures.py)).
    - side-by-side map of the share of each district's population that is incarcerated there versus the share reallocated to it when people are counted at home.
3.  **Redistricting ensembles** ([`data_prep.py`](ms_simulation_replication/data_prep.py), [`simulation.py`](ms_simulation_replication/simulation.py)).
    - Builds a block-group adjacency graph from 2020 census blocks, joined to both unadjusted and adjusted population counts.
    - Runs two GerryChain ReCom Markov chains, one balanced on the unadjusted count and one on the adjusted count.
4.  **Majority-Black density plot** ([`figures.py`](ms_simulation_replication/figures.py)).
    - The distribution of the number of majority-Black districts across the ensembles.

All settings (number of districts, tolerance, steps, burn-in, column names, file paths) are in [`config.py`](ms_simulation_replication/config.py).

### Requirements

- use package versions in [`requirements.txt`](ms_simulation_replication/requirements.txt)

### Steps {#steps-1}

1.  Set up an environment and install the packages:

    ``` bash
    cd ms_simulation_replication
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    ```

2.  Put the confidential counterfactual file at:

    ```         
    ms_simulation_replication/data/ms_prison_adjusted_population/Mississippi_block_returning_data.csv
    ```

3.  Do not unzip `data/ms_blocks_2020_election.zip`; the code reads the shapefile directly from the zip.

4.  Run:

    ``` bash
    python main.py
    ```

## Data sources

**Included in this repository:**

- MIT Election Data and Science Lab. (2017). U.S. House 1976–2024 (Version 15) [Data set]. Harvard Dataverse. <https://doi.org/10.7910/DVN/IG0UN2>
- Prison Policy Initiative. (2011). \_US_GQ_block10 [Data set]. <https://prisonersofthecensus.org/data/2010/groupquartersshapefile.html>
- Redistricting Data Hub. (2022). Mississippi 2020 General Election Results Disaggregated to the 2020 Block [Data set]. <https://redistrictingdatahub.org/state/mississippi/>
- Oak Ridge National Laboratory, & Department of Homeland Security. (2025). HIFLD OPEN prison boundaries [Data set]. Inter-university Consortium for Political and Social Research. <https://doi.org/10.3886/E240534V1>)

**Accessed through code (not in this repo, don't need to download for replication):**

- U.S. Census Bureau. (2011). 2010 Census Summary File 1: Table P1, Total population [Data set]. <https://api.census.gov/data/2010/dec/sf1>

  U.S. Census Bureau. (2012). 2010 Census urban and rural classification: Percent urban and rural by county [Data set]. <https://www2.census.gov/geo/docs/reference/ua/PctUrbanRural_County.xls>

**Confidential, not included:**

- Counterfactual Mississippi census block population counts with incarcerated people reassigned to sentencing area developed by Dr. Kramer, Dr. Remster, and Denise Wilson of Villanova University.
  - Remster, B., & Kramer, R. (2018). SHIFTING POWER: The Impact of Incarceration on Political Representation. Du Bois Review: Social Science Research on Race, 15(2), 417–439. <doi:10.1017/S1742058X18000206>

**Regression Model:**

- Callaway, B., & Sant’Anna, P. H. C. (2021). Difference-in-differences with multiple time periods. Journal of Econometrics, 225(2), 200–230. <https://doi.org/10.1016/j.jeconom.2020.12.001>
