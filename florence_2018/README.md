# Example of Storm Surge from Hurricane Florence

This example provides the data and Python code to run a simulation of Hurricane Florence along the coast of North and South Carolina. Florence made landfall near Wrightsville Beach, NC on Sept. 14, 2018 as a Category 1 storm. 

Executing `$ make all` will compile the Fortran code, run the simulation, and plot the results. 

## Topography

The quick run uses `atlantic_1min.tt3`, read from
`$DATA_PATH/topography/`. It covers the Atlantic seaboard, LL = (-89, 14),
UR = (-54, 46), at 1 arcminute. It is available at
https://www.dropbox.com/s/jkww7jm78azswk5/atlantic_1min.tt3.tar.bz2?dl=0

The validation run also needs the 2023 NCEI Coastal Relief Model, which
`make topo` fetches and prepares (`get_topo.py`): volume 2 cropped to the
North Carolina coast and block-averaged to 3", plus a 1" patch at each
gauge. At 1' the Cape Fear is a wide coarse channel, the Trent averages to
land, and the Hatteras and Oregon Inlet harbours do not exist, so the
gauges cannot be resolved however many AMR levels are used. `make
check-topo` runs the checks that do not need the 1.6 GB download.

Note that the `topo` targets in several other examples point at
`../bathy/get_bathy.py`, which does not exist; `scripts/get_bathy.py` is a
stub that fetches nothing.

## Storm Data

Storm data file automatically downloads from https://ftp.nhc.noaa.gov/atcf/archive/ to `$CLAW/geoclaw/scratch`.

## Gauges

The functions `fetch_noaa_tide_data()` and `fetch_usgs_gauge_data()` from `clawpack.geoclaw.util` fetch data for gauges 1-6 from NOAA CO-OPS (https://tidesandcurrents.noaa.gov/map/) and for gauges 7-8 from the USGS Water Data API (https://api.waterdata.usgs.gov/), respectively. Gauge data will download to `$CLAW/geoclaw/scratch`. All data points lie between the time period 9/12/2018 - 9/16/2018. 

`fetch_usgs_gauge_data()` was added to GeoClaw after v5.15.0 (clawpack/geoclaw#805). With an older GeoClaw the example still plots, but gauges 7 and 8 show the model only.

### Vertical datums, and shifting gauge 7 to NAVD88

Observations and model must be compared on the same vertical datum. NOAA data (gauges 1-6) are requested relative to NAVD88, and gauge 8 (Trent River, USGS parameter 62620, "water surface elevation above NAVD 1988") is already relative to NAVD88.

Gauge 7 (Pamlico River, USGS parameter 00065) is different: it reports *gage height*, measured above the gage's own local datum. Plotted as is, it would sit about 0.3 m too high. `fetch_usgs_gauge_data()` does not shift values. It warns when a series is not on the requested datum (`datum='NAVD88'` by default) and quotes the gage altitude from the USGS site record, here -1.0 ft NAVD88, surveyed by levelling to 0.1 ft.

`setplot.py` applies that shift explicitly:

    NAVD88 elevation = gage height + (-1.0 ft) = gage height - 0.3048 m

It records the shift in `gage_datum_to_navd88`, suppresses the warning only for the station it has shifted, and prints a line saying so.

As a check, on the calm day before the storm (2018-09-12) the mean level at Pamlico is 0.643 m as gage height and 0.338 m after the shift, against 0.328 m NAVD88 at the neighbouring Trent River gauge. This agreement supports the shift but does not prove it.

To treat another gage-height station the same way, take the altitude from the warning (or from `https://api.waterdata.usgs.gov/ogcapi/v0/collections/monitoring-locations/items/USGS-<site>`), check that its `vertical_datum` is NAVD88, and add the station to `gage_datum_to_navd88` in metres.

*Note:* Tide levels are subtracted from NOAA gauge water levels before plotting, but no tide data is available for USGS gauges. The area surrounding gauge 7 and 8 has very little tidal influence, so the observed water levels should be only minimally disturbed by tides.   

## Two run modes

| | command | what it is for |
|---|---|---|
| Quick | `make .plots` | the whole event at coarse resolution, minutes on a laptop. What a new user gets. |
| Validation | `./run_validation.sh NAME LEVEL CAPEFEAR` | the settings that produce the numbers below. Hours. |

`setrun_validation.py` imports `setrun.setrun()` and changes only what the
validation needs, each change with its reason in a comment. Switches:
`LEVEL` (default 6), `CAPEFEAR` (river refinement, default on),
`FINE_GAUGES` (gauges to push past the shared box level) and `STORM_MODEL`.

Each run gets its own directory holding its `.data` files beside its
`_output`, and writes a small record to `validation/runs/` naming the
commit it was run from, the Clawpack commits, the switches, the cost and
the per-gauge peaks. Those records are committed; the output is not.

Each run also prints a dry-gauge check
(`clawpack.geoclaw.gauge_tools.check_gauges_wet`): which gauges were dry,
over what span, and on which AMR level, with the bed elevation there. A
gauge in a dry cell records the bed rather than a water level, so it reads
as a flat stretch of record rather than an error. It warns rather than
failing, because an overland gauge before the water arrives is correctly
dry. On a GeoClaw without `gauge_tools` the step is skipped. Three of the
findings in this example's history came from exactly this check being done
by hand first.

## Validation result

Level 6 (finest cell 2.3"), CRM topography, `sea_level = 0` (NAVD88),
parametric Holland 1980 wind. 2.6 h on 8 threads. Peak water level, m
NAVD88:

| Gauge | model | observed | |
|---|---|---|---|
| 1 Springmaid Pier | 0.28 | 0.59 | scored |
| 2 Wilmington | 0.95 | 1.51 | scored |
| 3 Wrightsville Beach | 0.97 | 1.21 | scored |
| 4 Beaufort | 1.03 | 1.68 | scored |
| 5 Hatteras | 0.03 | 0.49 | recorded, not scored |
| 6 Oregon Inlet Marina | 0.08 | 0.59 | recorded, not scored |
| 7 Pamlico River | 2.04 | 2.30 | scored |
| 8 Trent River | 2.43 | 3.17 | scored |

Gauges 1-3 and 5-8 are from run record `2026-12-16_pike_capefear_L6`;
gauge 4 is from `2026-12-17_pike_wilmington_L7`, where its box is also at
level 6, because it was moved after the first run.

**Converged at level 6 on this topography.** Every gauge changes by less
than 0.03 m from level 6 to level 7, against up to 0.16 m from level 5 to
6. Wilmington needs the Cape Fear forced to level 6 from the mouth to the
city: without it the river is choked at level 5 cells and the peak is
0.33 m rather than 0.95 m, with the surge never reaching the city at all
(0 hours above 0.5 m, against 26.5 with it).

**Two gauges are recorded but not scored.** Hatteras and Oregon Inlet sit
at the north-east end of Pamlico Sound, which is the *setdown* end while
the wind blows: the model reproduces that, and reproduces the timing of
the rebound that follows at Hatteras to within an hour, but only 6% of its
amplitude. Level 7 does not help. The far field of a single-vortex
parametric wind is too weak 390 km from the centre, and testing that needs
gridded wind and pressure rather than more resolution. Scoring them now
would report a wind-model limitation as a GeoClaw error.

**Three gauges were moved to open water**, by hand and recorded, never by
automatic snapping: Hatteras 150 m and Oregon Inlet Marina 830 m, because
the stations are dry at every resolution tried including level 7; and
Beaufort 77 m, because its level-6 cell averages to -0.25 m with
neighbours at +2.73 m and dried for 24% of the run. At level 7 the
Beaufort station and the moved point agree exactly, so that move is a
level-6 workaround rather than a correction.

**Limitations.** Parametric wind (Holland 1980), no tides, no waves, no
river discharge. The model is low at every gauge by 0.26-0.74 m at every
resolution tried, which resolution does not explain; tides, wave setup and
the wind field remain the candidates. The NOAA comparisons are residuals
(observed minus predicted tide) so they do not depend on a datum; the USGS
gauges are total water level. Error measures are not yet defined, so these
are peak comparisons only.

The reasoning behind every choice here, and the studies that produced it,
are in [`dev/design/validation_suite.md`](../dev/design/validation_suite.md).

## AMR Flagregions

This example specifies three ruled rectangle flagregions, covering the: South Carolina coast, North Carolina coast, and North Carolina barrier islands (Ocracoke and Hatteras Islands). 

`$ make data` creates flagregion data files in the current directory.  


Contact Mirah Shi (ms5638@barnard.edu) for questions. 
