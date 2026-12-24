# Data

## `macroalgae_food_design_v0.5.sqlite`
Read-only SQLite database (open with `seaweedopt.paths.connect()`). Every record carries a source identifier
(DOI, URL or legal citation) and a quality grade: Q1 official standard or national dataset; Q2 peer-reviewed full
text; Q3 abstract or secondary source; Q4 missing unit or basis.

| Table | Content |
|---|---|
| `study_index`, `formulation`, `process`, `measurement`, `sensory` | Formulations extracted from 150 studies, with measurements and hedonic scores |
| `regulations`, `standards_comparison`, `gb2760_gsfa_crosswalk` | Regulatory provisions (China, EU, USA, ANZ, Korea, Japan, Codex) with official sources |
| `species_composition_fcdb` | 3,697 seaweed records from 12 national food composition tables (below) |
| `contaminants_monitoring`, `iodine_ceiling_scenarios` | Iodine, Cd, Pb, inorganic As monitoring and processing losses |
| `inclusion_seaweed`, `inclusion_hydrocolloids`, `hydrocolloid_function`, `ingredient_specs` | Reported use levels and functions |
| `market_cost`, `china_yearbook_production` | Prices and production statistics |

### National food composition tables in `species_composition_fcdb`
China (China CDC NINH), Japan (MEXT STFCJ 2020, 2023 supplement), Korea (NIFS standard seafood table, data.go.kr 15100065),
USA (USDA FoodData Central SR Legacy 2018 and FNDDS 2021–2023), UK (CoFID 2021), France (ANSES-CIQUAL 2020),
Netherlands (NEVO 2025/9.0), Denmark (Frida 6.1), Norway (Matvaretabellen 2026), Australia (AFCD Release 3),
New Zealand (Concise NZ FCT, 14th edn). Source URLs are stored per record.

**Licences:** redistribution terms of each composition table and of UN Comtrade data have not been checked
record by record. Check them before publishing the database.

## `inputs/`
| File | Used by | Origin |
|---|---|---|
| `salt_surrogate_data.csv`, `salt_surrogate_coefs.csv` | 31 | Meat-product training data and the earlier (v3) surrogate, built from the database |
| `demo_b_results.csv` | 31–33 | Sodium content of seaweed ingredients after pretreatment |
| `lit_dysB_measurements.csv` | 50 | Texture measurements of agar gels (dysphagia literature batch) |
| `molgastro/sphere_params.csv`, `gel_params.csv` | 34 | Alginate-bead CCD runs (Jeong et al. 2020) and κ-carrageenan melting data (Tecante & Núñez Santiago 2012) |
| `macro_seaweed_production_long.csv`, `macro_comtrade_long.csv` | 52 | Processed FAO FishStat and UN Comtrade tables (used when `data/raw` is empty) |
