# GeoClaw storm-surge feature coverage

Which GeoClaw storm-surge features are shown by which example, both in
`$CLAW/geoclaw/examples/storm-surge/` and in this repository. Written so it can
be lifted into the Clawpack storm-surge documentation (`doc/surgedata.rst`,
`doc/quick_surge.rst`).

**How this was built.** The table comes from a scan of every example's
`setrun.py` and `setplot.py`, skipping commented-out lines. Feature names are
the ones in `clawpack.geoclaw.data.SurgeData` and `clawpack.geoclaw.met`.
Collected 2026-12-14 against GeoClaw `clawpack/master` a419e353; the USGS row
assumes clawpack/geoclaw#805. A feature that only a test exercises
(`geoclaw/tests/`) is marked **none**: tests check the code, they don't show a
user how to use it.

Legend: **GeoClaw** = `geoclaw/examples/storm-surge/`; *italic* names = this
repository. Counts are out of the 42 examples here (40 top-level directories plus
the 2 in `synthetic/`).

## Storm input

| Feature | GeoClaw | This repository | Gap |
|---|---|---|---|
| ATCF best track fetched from the NHC archive | isaac | 34 examples; *mangkhut_2018* reads a JTWC ATCF file | — |
| Ready-made GeoClaw `.storm` file | ike | *ike_2008*, *karen_2013*, *mumbai*, *synthetic/square_basin* | — |
| Storm built in code (`Storm()` filled by hand) | — | *synthetic/boundary* | — |
| HURDAT2 (`Storm(file_format="HURDAT")`, `iter_hurdat`) | **none** | **none** | yes |
| IBTrACS (`file_format="IBTrACS"`, `iter_ibtracs`) | **none** | **none** | yes |
| JMA, TCVitals | **none** | **none** | yes |
| Emanuel synthetic tracks (`load_emmanuel_storms`) | **none** | *global* (broken: needs non-public data) | yes |
| Missing RMW / storm radius filled (`met.reconstruction`) | **none** | *hugo_1989* fills them by hand | yes |
| Gridded wind/pressure fields (OWI / NWS12, `storm_family="gridded"`) | isaac (alternative path, off by default) | **none** | partial |

## Wind and pressure models

| Feature | GeoClaw | This repository | Gap |
|---|---|---|---|
| Holland 1980 (`holland80`) | ike, isaac | all 42 | — |
| Holland 2008, Holland 2010, CLE, SLOSH, Rankine, modified Rankine, DeMaria, Willoughby | **none** | **none** | yes: 8 models with no example |
| Garratt drag (`drag_law = 1`) | ike, isaac | 39 | — |
| Powell drag (`drag_law = 2`) | **none** | *dorian_2019*, *katrina_2005*, *synthetic/square_basin* | GeoClaw only |
| No drag (`drag_law = 0`) | **none** | **none** | minor |
| Southern Hemisphere storm / `rotation_override` | **none** | **none** | yes |
| Storm-relative refinement (`wind_refine`, `R_refine`) | ike, isaac | all (every one uses the default values) | — |

## Domain, topography and refinement

| Feature | GeoClaw | This repository | Gap |
|---|---|---|---|
| Single regional topography file | ike, isaac | most | — |
| Nested topography files (coarse plus fine) | **none** | *dennis*, *frederic*, *gustav*, *ike_2008* (3 files), *isabel*, *karen*, *matthew*, *mumbai*, *sandy* | GeoClaw only |
| NetCDF topography (`topo_type = 4`) | **none** | *delta*, *gordon*, *isabel* (Chesapeake), *mumbai* | GeoClaw only |
| Topography fetched remotely (`topotools.fetch_remote_topo`) | **none** | *matthew* (NOAA CRM); 17 examples fall back to an ETOPO 2022 crop | GeoClaw only |
| Rectangular refinement regions | ike, isaac | all | — |
| Ruled-rectangle flag regions (`flagregions`) | **none** | *auto_workflow*, *elsa*, *florence*, *grace*, *harvey*, *ida*, *matthew*, *nicholas*, *nicole*, *sally*, *wilma*, *zeta* | GeoClaw only |
| Cartesian (metres) coordinates | **none** | *synthetic/boundary* | GeoClaw only |
| User-supplied boundary conditions (Fortran `bc2amr`) | **none** | *synthetic/boundary* | GeoClaw only |
| Non-zero initial sea level (`sea_level`) | **none** | *florence*, *ike_2008*, *wilma* (0.28 m), *karen* (0.27), *katrina* (0.125), *mumbai* (2.0) | GeoClaw only |
| Tidal forcing at boundaries | **none** | **none** | not supported |

## Friction

| Feature | GeoClaw | This repository | Gap |
|---|---|---|---|
| Friction by region and depth (`friction_regions`) | ike, isaac | all except *mangkhut* and *synthetic/boundary* | — |
| Friction from a file (land cover / Manning's n raster) | **none** | **none** | yes; see `geoclaw/dev/design/friction-file-plan.md` |
| Friction field plot in `setplot` | ike, isaac | all | — |

## Gauges, observations and output

| Feature | GeoClaw | This repository | Gap |
|---|---|---|---|
| Gauges listed in `setrun` | ike, isaac | all except *isabel* | — |
| Gauges read from a CSV | **none** | *sally*, *zeta* | GeoClaw only |
| Gauges placed automatically | **none** | *auto_workflow*, *World_Simulation* (broken) | GeoClaw only |
| NOAA CO-OPS observed and predicted tide (`fetch_noaa_tide_data`) | isaac | 26 examples | — |
| NOAA CO-OPS hourly heights, before ~1996 (`product="hourly_height"`) | **none** | **none** | yes; *hugo*, *frederic*, *lili* could use it |
| USGS water levels with a datum check (`fetch_usgs_gauge_data`) | **none** | *florence_2018* | GeoClaw only; needs #805 |
| Dry-gauge marking in plots (`surgeplot.gauge_dry_regions`) | **none** | **none** | yes |
| fgmax (maximum-surge) grids | **none** (tsunami examples only) | *sandy_2012* | yes |
| fgout (fixed-grid output) | **none** (tsunami examples only) | **none** | yes |
| Binary output | **none** | 12 examples | minor |
| KML / Google Earth plots | ike, isaac | **none** | — |
| KML used as *input* (polygon → refinement) | **none** | *matthew_2016* (`kml2slu.py`) | GeoClaw only |

## Workflows

| Feature | GeoClaw | This repository | Gap |
|---|---|---|---|
| Many storms run as a batch | **none** | *auto_workflow*, *global*, *mumbai* (2 tracks) | yes |
| Pre-scripted gauge/model comparison | **none** | *noel* (`comparison_gauge_data.py`), `scripts/gauge_comparison.py` (ADCIRC vs GeoClaw) | yes |

## What this says

1. **Every example uses the same model setup**: Holland 1980 wind, almost all
   Garratt drag, and the same storm-relative refinement values. The other eight
   parametric models and the gridded-forcing path are shown nowhere except
   as isaac's disabled alternative.
2. **The two GeoClaw storm-surge examples cover few features.** About half the
   rows are shown only in this repository, often only in a storm-specific
   example that is expensive to run. Users who learn from GeoClaw alone miss
   nested or NetCDF topography, flag regions, fgmax, non-zero sea level and
   Cartesian coordinates.
3. **Several new GeoClaw features have no example anywhere.** These are the
   HURDAT2/IBTrACS readers, `met.reconstruction`, hourly CO-OPS heights,
   friction files, fgout and Southern Hemisphere storms.

Suggested GeoClaw demonstrations, each small enough to run in minutes:

| Proposed GeoClaw example | Covers |
|---|---|
| Extend `ike`: nested topography, flag regions, non-zero `sea_level`, fgmax | the most-used features found only here |
| A wind-model comparison: one track, several `storm_subtype` values, one setup | the 8 models without an example |
| A historical storm read from IBTrACS or HURDAT2, with `met.reconstruction` | the new readers and RMW filling |
| A Southern Hemisphere storm | `rotation_override`, hemisphere handling |
| `isaac` with gridded forcing turned on, plus fgout | gridded path, fgout |
| A friction-file example | once `friction-file-plan.md` lands |
