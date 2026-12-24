# Raw downloads (not distributed)

Pipelines 01 and 02 rebuild the supply and trade tables from the original downloads. Without them, `run_all.py` uses the
processed tables in `data/inputs/` (`macro_seaweed_production_long.csv`, `macro_comtrade_long.csv`).

| Folder | Source | What to put there |
|---|---|---|
| `fao_fishstat/gp/` | FAO FishStat, Global production by production source 1950–2024, release 2026.1 (https://www.fao.org/fishery/en/statistics/software/fishstatj) | Unzip `GlobalProduction_2026.1.0.zip`: `CL_FI_SPECIES_GROUPS.csv`, `CL_FI_COUNTRY_GROUPS.csv`, `Global_production_quantity.csv`, … |
| `faostat/` | FAOSTAT Food Balances (2010–), item 2775 Aquatic Plants (https://www.fao.org/faostat/) | `fbs_aquatic_plants.csv` (bulk download filtered to item 2775) |
| `comtrade/` | UN Comtrade Plus API (https://comtradeplus.un.org) | `Reporters.json` (reference list) and `ct_X_<year>.json` / `ct_M_<year>_<hs>.json` for HS 121221, 121229, 130231, 130239, 391310 |

The trade files are the JSON responses of the `get/C/A/HS` endpoint (annual, by reporter, partner World).
