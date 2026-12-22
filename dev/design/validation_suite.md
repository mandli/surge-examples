# Validation tier for the surge examples — design

*Status: **in progress** (2026-12-17). Stage 0 done. Stage 1 underway:
Florence `setrun_validation.py` and `make validation` added; convergence study
on the 1′ topography (§8); datum, topography and gauge-position study with the
2023 Coastal Relief Model (§8.1). `sea_level` set to 0 (NAVD88). Gauges moved
to the station positions, except Hatteras and Oregon Inlet Marina, which are
moved to the nearest open water (§8.1). `get_topo.py` and `make topo` build
the CRM topography and reproduce the bed elevations §8.1 recorded (§8.2). The
lost Cape Fear setup was recovered and merged into tracked files, and the two
topographies agree (§8.4). The Cape Fear run and its control are done and
confirm the river-choking hypothesis (§8.5). Beaufort moved 77 m (§8.5).
Levels 5, 6 and 7 run (§8.7): level 7 does not resolve the harbour gauges,
refuting §8.1, and the harbour moves are necessary while Beaufort's is a
level-6 workaround. **Stage 1 is done (2026-12-18).** Florence is converged at level 6 on CRM
topography, its result and limitations are in `florence_2018/README.md`, and
`README.md` marks it *Validation (pending error measures)* — every §2.1
requirement is met except item 5, which is Stage 3. Stage 2 is next and is
unblocked; §8.3 and §8.5 are the cases that motivate its dry-gauge check. Runs now write a
tracked record (§5.4); the two §8.5 runs still need theirs backfilled on Pike. Open: error measures (§5.2), and where the broader
historical-record tools live (§5.3).*

## 1. Problem

People reading this repository will reasonably expect it to show how well
GeoClaw reproduces real storms. Today it doesn't: every example is set up to
run quickly and show a configuration. Florence (2018) is an example. At its
committed `amr_levels_max = 2`, USGS gauges 7 and 8 sit in cells that are
land (bed +3 m and +8.5 m), so they report the land elevation the whole time.
At level 4 both are wet throughout but underpredict the observed peaks by
0.75–0.8 m. The first result looks like a gauge comparison and isn't one. The
second is a model result that needs a resolution study before it means
anything.

Teaching examples belong mostly in `$CLAW/geoclaw/examples/storm-surge/`,
which needs to cover each feature once (`FEATURES.md` lists the gaps). This
repository can then be where validation lives, with hindcasts as the step in
between.

## 2. Three kinds of example

| Kind | Question it answers | Resolution | Observations | Output |
|---|---|---|---|---|
| **Demonstration** | How do I set up X? | Whatever runs in minutes | Optional | Plots |
| **Hindcast** | How is GeoClaw set up for this event? | Chosen for run time | Optional; illustrative only | Plots |
| **Validation** | How well does GeoClaw reproduce this event? | Justified by a convergence study | Required, datums documented | Error measures, stored and checked |

Promotion from Hindcast to Validation is a per-example decision. The labels in
`README.md` are the record of it.

### 2.1 What a Validation example must have

1. **Observations with datums.** For each gauge: source, station id, the
   vertical datum of the record, and any conversion applied, with the
   evidence for it. `florence_2018/README.md` ("Vertical datums, and shifting
   gauge 7 to NAVD88") is the pattern to follow. Say whether the comparison is
   total water level or surge residual (observed minus predicted tide).
   GeoClaw has no tidal forcing, so the residual is usually the right
   comparison.
2. **Initial sea level justified.** `sea_level` for the event (seasonal or
   steric anomaly, datum offset), with its source.
3. **Every gauge wet at the run resolution.** Check this on every run, not
   once by eye, because a dry gauge reports the bed elevation and doesn't look
   obviously wrong. Report the model bed elevation at each gauge next to the
   station's real depth. Document any gauge moved to the nearest wet cell.
4. **A convergence study.** Take peak surge at each gauge against
   `amr_levels_max` (or finest cell size), and run until the change between
   levels is below a stated tolerance. Without this, discretization error and
   model error can't be told apart.
5. **Error measures, defined once.** At least: peak error, peak timing error,
   and RMSE over a stated window around landfall. Computed by shared code
   (§5), not per-example copies.
6. **A recorded result.** The numbers go in the example's README and in a
   small machine-readable file. A validation run is checked against that file
   with a tolerance, and the "last verified against" Clawpack version or
   commit is recorded.
7. **Limitations stated.** For the current setups: parametric wind
   (Holland 1980), no tides, no waves, no river discharge.

## 3. Two run modes

Each Validation example has two configurations:

- **Quick** ("does this run"): `setrun.py`, the whole event at coarse
  resolution, a few minutes on a laptop. This is what `make .plots` does, and
  what a new user gets.
- **Validation**: the settings that produce the recorded numbers, which may
  take hours.

### 3.1 Mechanism — **decided 2026-12-14: separate file**

`setrun_validation.py` imports `setrun.setrun()` and changes only what
differs (levels, times, gauges, output), with the justification for each
change in comments. A `make validation` target in the example's Makefile runs
`.plots` with `SETRUN_FILE=setrun_validation.py OUTDIR=_output_validation
PLOTDIR=_plots_validation`, so the two modes' outputs never overwrite each
other.

`.data` is a timestamp file that depends only on the setrun file's
modification time. If you switch modes without rebuilding it, the previous
mode's `*.data` stays in place, and you can plot a quick run believing it is
the validation one. So the `validation` target must force `.data` to rebuild
(`make -B .data` or remove it first), and the quick target likewise when
switching back.

Only Validation examples get the second file. Demonstrations and Hindcasts
keep one `setrun.py`, which should run in quick time. Several currently ask
for 6–8 AMR levels; whether to lower those is a per-example call, because it
changes results.

### 3.2 CI

Not yet, for either mode. Validation runs are not a CI target until their
cost is measured (Stages 1, 4 and 5 record it) and the error measures are
settled (§5.2). Quick-mode smoke runs (`tfinal` cut to about an hour, as
the smoke harness used in the 5.15 migration did) are cheap and could come
first, but that waits until the linting workflow is fixed (§6).

## 4. First candidates

All use parametric wind, so none depends on the wind/pressure field
interpolation work (§7, Stage 6).

| Candidate | Why |
|---|---|
| `florence_2018` | NOAA and USGS gauges; datum handling already documented; the Florence result in §1 is the first convergence data point |
| `ike_2008` (and GeoClaw's `ike`) | Well-studied event; GeoClaw already has an Ike example to keep consistent with; a convergence study is also needed by a separate historical-record study (§5.3) |
| `katrina_2005` | Large surge; NOAA gauges already fetched |
| `sandy_2012` | Atlantic, non-classic storm structure; fgmax output already set up |
| `michael_2018` | Recent, well-observed Gulf landfall; gauge setup fixed in b2688cb |

## 5. Shared comparison code

### 5.1 Decided for GeoClaw (2026-12-14)

- **Dry-gauge check.** Given gauge output, report each gauge that is dry for
  all or part of its record, and the bed elevation there. Warn rather than
  fail, because a dry gauge is sometimes expected (overland gauges before
  inundation). *Implemented as `clawpack.geoclaw.gauge_tools.check_gauges_wet`
  (2026-12-22).* The bed is reported **per AMR level**, which is the part that
  diagnoses rather than just flags: a gauge is usually dry for only part of
  its record because it sat on a coarse level, and that level identifies the
  region or flagregion responsible. `dry_tolerance` is read from the run's
  `geoclaw.data` rather than assumed — Florence uses 0.01, not the 1e-3
  default, so assuming would have given the wrong answer.
- **Retry with back-off in `fetch_noaa_tide_data`.** CO-OPS rate-limits with
  HTTP 403 (not 429) under sustained use, so retry 403, 429 and 5xx responses
  with increasing delays before giving up.

Already there: `fetch_noaa_tide_data` (6-minute and hourly products) and, in
clawpack/geoclaw#805, `fetch_usgs_gauge_data`.

**Left out:** moving gauges automatically to the nearest wet cell. Moving a
gauge is a modelling choice. If it is ever added, it must report the move,
and examples should document any relocation by hand (§2.1 item 3).

### 5.2 Error measures — to be defined

Comparing maximum surge alone is the common practice. It hides timing,
duration and shape errors, and a model can get the peak right for the wrong
reason. The aim is a documented set, including measures not commonly used,
from which each Validation example reports a fixed subset.

Candidates, grouped by what they detect:

| Group | Measures |
|---|---|
| Peak | peak error (absolute, relative); peak timing error |
| Whole series | bias; RMSE; centred (bias-removed) RMSE; correlation; Willmott's index of agreement; Nash–Sutcliffe efficiency or a skill score against a reference |
| Phase | lag that maximizes cross-correlation; error after removing that lag |
| Threshold | duration above a threshold; time of first exceedance; integrated exceedance (area above the threshold, m·h); exceedance hit/miss across gauges |
| Spatial | peak against high-water marks (fgmax), fraction within a tolerance |

Decisions needed before implementing:

- residual (observed minus predicted tide) or total water level;
- the comparison window (for example a fixed span around landfall, or
  wherever the observed surge exceeds a level);
- how to handle gaps in the observations and differing sample rates;
- how results are aggregated across gauges, storms and eras;
- observation uncertainty, including datum conversions.

Every adopted measure cites its defining paper; none come from recalled
code. Verification for the implementation uses synthetic series with known
answers:
- a constant offset gives bias = RMSE = the offset and a centred RMSE of 0;
- a time-shifted pulse recovers the shift as lag and as peak timing error;
- identical series give an efficiency of 1.

Where the code lives (GeoClaw or here) is decided once the set is agreed.

### 5.3 Tools from the historical-record study

A separate study of the observed North Atlantic record has built tools that
would interest a broader audience, including:
- track-archive download with provenance and checksums;
- observation-availability audits;
- coastline and landfall utilities;
- a historical-storm validation driver.

Its HURDAT2/IBTrACS validation could move here, or be reproduced here, after
that work is published. Until then nothing moves; revisit at Stage 7. Where
the same tools are needed here first (for example the error measures), they
are designed so both can share them.

### 5.4 Per-example driver and stored results

Specific to this repository. Each Validation example stores its error measures
in a small CSV next to the README, plus the Clawpack version or commit it was
last verified against.

**Run records (decided 2026-12-16).** Every validation run writes a small
tracked record, and results reach other machines through git, not by copying
files. The §8.1 setup was lost because it lived in git-ignored `.plans/` and
had to be copied to Pike by hand (§8.4); this closes that path. Three tiers:

1. **Configuration is tracked**: setrun, run script, and a script that builds
   derived inputs (`get_topo.py`). Input data under `$DATA_PATH` is not
   modified; derived files are added beside it and are reproducible from the
   tracked script.
2. **Each run writes a record**, `<example>/validation/runs/<date>_<host>_<name>.json`,
   a few kB, committed from the machine that ran it. Florence:
   `run_validation.sh` → `validation_record.py`. It holds the surge-examples
   commit, the geoclaw/amrclaw/riemann/clawutil/pyclaw commits with dirty
   flags and diff hashes (taken before the build), switches, host, threads,
   build flags, wall time, the output path on that machine, and per gauge the
   peak η, its time, and the dry fraction and span. No error measures yet
   (§5.2). The run refuses to start if surge-examples has uncommitted changes
   to tracked files, unless `ALLOW_DIRTY=1`, which is recorded with the diffs
   saved beside the output. Records are never overwritten. Numbers quoted in
   this document should cite a record.
3. **Output stays where it ran** (`$OUTPUT_PATH`, scratch on a cluster), and
   is copied to `$SHARED_RUNS_PATH` only when it is needed elsewhere.

Machine setup is not in the repository. `run_validation.sh` lists the
variables it expects (`CLAW`, `DATA_PATH`, optional `OUTPUT_PATH`,
`OMP_NUM_THREADS`, `FFLAGS`, `LFLAGS`) and each machine sets them its own way.
Work in progress that has to cross machines goes on a pushed branch, not in
`.plans/`, which is local to one machine.

## 6. Repository housekeeping found while surveying

- `.github/workflows/linting.yml` triggers on `master`, but the default
  branch is `main`, so CI never runs. It also only lints, and the README badge
  points to `testing.yml`, which doesn't exist.
- `iota_2022/` runs Iota (2020), `bal312020.dat`.

## 7. Stages

Stages 1–5 use parametric storms only, so they can go ahead while the
wind/pressure field interpolation work is under way.

| Stage | Work | Where | Depends on | State |
|---|---|---|---|---|
| 0 | Feature table, example index, this plan | here | — | **done** 2026-12-14 |
| 1 | Florence framework: `setrun_validation.py`, `make validation`, convergence study over `amr_levels_max` 3→6 with run time per level | here | — | **done** 2026-12-18: study on 1′ topography (§8); CRM, datum and gauge positions (§8.1); gauge positions done; topography step done (§8.2); Cape Fear setup merged and run (§8.4, §8.5); run records (§5.4); levels 5-7 run (§8.7); harbour gauges diagnosed and set aside (§8.8, §8.9); result written into the example README |
| 2 | Dry-gauge check; CO-OPS retry with back-off (§5.1) | GeoClaw, two small PRs | — | **in progress**: dry-gauge check written with tests, verified against the Florence runs, and called by `run_validation.sh`; CO-OPS retry next |
| 3 | Error measures: candidate set with citations, decisions in §5.2, implementation and synthetic-series tests, applied to Florence, stored results (§5.4) | design here; code location decided by then | 1 | not started |
| 4 | Ike convergence study, shared with the historical-record study; reconcile GeoClaw `ike` and `ike_2008` | here + GeoClaw | 1, 2 | not started |
| 5 | Promote Katrina, Sandy, Michael; with the measured costs, decide on CI (§3.2) | here | 3 | not started |
| 6 | Validation with gridded (data-based) wind and pressure; `isaac` gridded demonstration | here + GeoClaw | **interpolation work** | blocked |
| 7 | Historical-record (HURDAT2/IBTrACS) validation and tools (§5.3) | decide then | publication | deferred |
| — | GeoClaw demonstration examples for the gaps in `FEATURES.md` (wind-model comparison, Southern Hemisphere storm, extended `ike`) | GeoClaw | — (gridded demo: Stage 6) | not started; any time |

## 8. Stage 1 results: Florence convergence (2026-12-14)

`amr_levels_max` 3 → 6 from `setrun_validation.py`, 1′ topography
(`atlantic_1min.tt3`), 10 OpenMP threads, `-O3`. Peak η at each gauge (model,
including the 0.28 m initial `sea_level`); the observed column is for context
only, because its basis is mixed (NOAA tide residuals, USGS total water level;
see §5.2).

| Gauge | L3 | L4 | L5 | L6 | Observed |
|---|---|---|---|---|---|
| 1 Springmaid Pier | 0.55 | 0.50 | 0.49 | 0.49 | 0.59 |
| 2 Wilmington | 0.41 | 0.61 | 1.17 | 1.15 | 1.51 |
| 3 Wrightsville Beach | 0.99 | 1.00 | 1.01 | 1.04 | 1.21 |
| 4 Beaufort | 1.47 | 1.43 | 1.32 | 1.30 | 1.68 |
| 5 Hatteras | 0.54 | 0.48 | 0.51 | 0.50 | 0.49 |
| 6 Oregon Inlet Marina | 0.41 | 0.42 | 0.47 | 0.47 | 0.59 |
| 7 Pamlico River | dry | 1.55 | 3.00 | 3.07 | 2.30 |
| 8 Trent River | 2.48 | 2.38 | 2.87 | 2.95 | 3.17 |
| **Wall time** | 24 s | 41 s | 458 s | 68 min | |

L5 and L6 include the open-ocean cap below. Without it, L5 took 716 s with peaks
within 0.05 m of the capped run.

Findings:

- **Open-coast gauges (1, 3–6) are converged by level 4; river and estuary
  gauges (2, 7, 8) by level 5.** From L5 to L6 every peak moves by ≤ 0.08 m;
  from L4 to L5 the river gauges moved by 0.5–1.5 m. Level 5 is therefore the
  validation level *on this topography*. Level 5 cells (0.31′) are already
  finer than the 1′ topography, so this is convergence of the numerics on a
  fixed coastline, not of the geography. A 3″ source (NCEI Coastal Relief
  Model vol. 2 covers 85–68°W, 31–40°N, so every Florence gauge) would make
  level 6 resolve real river geometry; the study should be repeated with it.
- **Peak timing is not a robust measure on its own.** Wilmington's peak moved
  from +30.7 h to +24.4 h between L5 and L6 while its height changed by
  0.02 m: the maximum is broad. Supports §5.2's case for more than peak
  height and time.
- **Open-ocean refinement was the dominant cost, and it did not affect the
  gauges.** `wave_tolerance = 0.5` m is below the inverse-barometer rise under
  the eye, and outside every region a cell may refine to `amr_levels_max`, so
  the eye was carried at the finest level across 5.5 km of water from the
  first hour. At L6 that was ~800,000 cells and a ~0.3 s time step for every
  level-6 grid; the uncapped L6 run had simulated 6 of 84 hours after 3.9 h
  and was stopped. A domain-wide region capping refinement at level 4 (the
  open-coast converged level) fixes it. This is likely in other examples with
  low `wave_tolerance` and high `amr_levels_max`.
- Further savings not yet tested (each changes results, so each needs the
  same check): the Wilmington and Pamlico boxes force levels 5–6 from 48 h
  before landfall; the Outer Banks flag region allows level 7, finer than the
  topography; 84 full-domain output frames where a validation run may need
  only gauges and fgmax.

### 8.1 Datum, topography and gauge positions (2026-12-15)

**Datums.** All comparisons are now in NAVD88.

- NOAA gauges are compared as residuals (observed − predicted), so they don't depend on a datum.
  USGS Pamlico (02084472) is gage height on a gage datum of −1 ft NAVD88
  (USGS site record), the −0.3048 m shift already applied; USGS Trent
  (02092576) is reported in NAVD88.
- Mean water level 12 Aug – 10 Sep 2018 at the six NOAA gauges was −0.07 to
  +0.19 m NAVD88 (mean residual −0.01 to +0.16 m), and tidal MSL (1983–2001
  epoch) is 0.02–0.18 m below NAVD88 (CO-OPS datums, VDatum). So
  `sea_level = 0` is right to about 0.1 m. The previous 0.28 m was a Gulf
  summer value and has been removed from `setrun.py`. Peaks fall by about
  0.28 m at every gauge, as expected (L5, 1′: column `1′ L5` below against
  §8).
- `atlantic_1min.tt3` has no stated vertical datum; treated as nominal MSL.
- The 2023 CRM (vol. 2, 1″, 83–68°W, 32–39°N) is on **EGM2008**. EGM2008 zero
  is 0.19–0.26 m above NAVD88 at the eight gauges (VDatum), so used unshifted
  it acts like `sea_level ≈ +0.2` m. The study shifts it by +0.23 m.
- Tides: half-range 0.6–0.9 m at Springmaid, Wilmington, Wrightsville and
  Beaufort, 0.06–0.14 m at Hatteras and Oregon Inlet, small at the estuary
  gauges. Wilmington's peak residual (1.51 m) fell at low tide; a tide-free
  model compared with residuals has a known bias there from tide–surge
  interaction.

**Gauge positions.** Every gauge in `setrun.py` is 2.6–10.7 km from its
station (Springmaid 6.9 km; Trent 10.7 km, in the Neuse rather than at the US
70 bridge in New Bern). The study records both positions: setrun (1–8) and
station (11–18). **Done 2026-12-15:** `setrun.py` now uses the station
positions (CO-OPS metadata for 1–6, USGS site records for 7–8).

**Runs.** `setrun_validation.py` plus `sea_level = 0`; CRM 2023 cropped to
79.2–75.3°W, 33.4–36.2°N, block-averaged to 3″, plus 1″ patches 0.1° square
around each station; level forced to `amr_levels_max` in a 0.02° box at each
station from −1 day. Peak η (m, NAVD88), with the gauge's median bed
elevation where it matters:

| Gauge | 1′ L5 | CRM L5 | CRM L6 | Observed |
|---|---|---|---|---|
| 1 Springmaid, setrun / station | 0.26 / 0.25 | 0.26 / 0.24 | 0.24 / 0.27 | 0.59 (+35.8 h, window end) |
| 2 Wilmington | 0.94 / 0.88 | 0.08 / 0.79 (B −0.3) | 0.27 / 0.33 | 1.51 |
| 3 Wrightsville Beach | 0.78 / 0.87 | 0.76 / 0.82 | 0.88 / 0.98 | 1.21 |
| 4 Beaufort | 1.05 / 1.17 | 0.98 / 0.70 | 0.91 / 1.01 | 1.68 |
| 5 Hatteras | 0.20 / 0.26 | 0.04 / 0.04 | 0.03 / dry (B +0.6) | 0.49 |
| 6 Oregon Inlet Marina | 0.21 / 0.08 | dry / dry | 0.03 / dry (B +0.1) | 0.59 |
| 7 Pamlico River | 2.67 / 2.78 | 1.99 / 2.01 | 2.03 / 2.04 | 2.30 |
| 8 Trent River | 2.51 / 3.03 | 2.17 / 2.37 | 2.16 / 2.43 | 3.17 |
| **Wall time** | 451 s | 428 s | 84 min | |

Findings:

- **The estuary gauges are not the problem.** Pamlico and Trent change by
  ≤ 0.06 m from CRM L5 to L6 at both positions. Pamlico at Washington sits
  in the estuary (~3 m deep), not in a narrow river; the Trent channel
  (~2.3 m deep at the bridge) shows at 1″ and averages to land at 3″, hence
  the 1″ patches. Pamlico is within 0.3 m of the observation; Trent is
  0.7 m low, and its observed peak (−3.2 h) may carry river discharge.
- **Wilmington is not converged on CRM.** 0.08 → 0.27 m (setrun position) and
  0.79 → 0.33 m (station) from L5 to L6, against 1.51 m observed with
  the timing about right (+14 h vs +16.6 h). On the 1′ grid the Cape Fear is
  a coarse, wide channel and gave 0.9 m. Likely cause, not yet tested: only
  the 0.02° box at the gauge is forced to the finest level, and the river
  between the mouth and Wilmington (300–500 m wide near the city) refines
  only where flagged, so it may be choked at level 5 (0.31′ ≈ 570 m). Next
  run (2026-12-15, on Pike): level 6 forced along the river from −12 h, in
  two boxes: 78.03–77.90°W, 33.84–34.06°N and 77.99–77.92°W,
  34.06–34.25°N.
- **Hatteras and Oregon Inlet Marina are harbour gauges.** At their station
  positions they are on land at L6 on 3″/1″ topography, and the setrun
  positions sit in water bodies that barely respond (peak ≤ 0.04 m). They
  need cells finer than ~70 m, or must be replaced by a nearby open-water
  point. From the 1″ CRM, the nearest water connected to the sound is
  48 m (Hatteras) and 50 m (Oregon Inlet) away. Water at least 200 m wide,
  about 3 level-6 cells, is 150 m and 830 m away. Level 7 (≈ 6–7 m
  cells, four times finer than the 1″ data) in a ~1 km box at each, from
  −12 h to +36 h, is estimated at 2–3 × 10¹⁰ cell updates. That is about
  +40–60 min on the 84-min level-6 run, at the level-6 rate of
  8.8 × 10⁶ updates/s.
  **Decided 2026-12-15: move both, and keep level 6.** Hatteras moves 150 m, to
  (−75.7049, 35.2099), bed −1.7 m. Oregon Inlet Marina moves 830 m east, to
  (−75.5393, 35.7976), bed −1.8 m. It goes to open water rather than level 7
  because its signal is small (0.6 m observed). Both moves are recorded in
  `setrun.py`. They are manual and documented, not automatic snapping (§5.1).
- **The NOAA gauges are low by 0.2–0.7 m where resolved (1, 3, 4).** The
  pre-storm residual offset (≤ 0.07 m at these three) and the datum (≤ 0.1 m)
  explain little of it. Remaining candidates: tides (no tide forcing), waves
  (no setup), and the parametric wind and pressure fields. The data-driven
  fields wait on the interpolation work (Stage 6). No conclusion yet.
- `setrun_validation.py` still uses the 1′ topography at level 5 (§8). Moving
  it to CRM needed a way to get the topography first; that now exists (§8.2).

### 8.2 Topography step, and the loss of the CRM setup (2026-12-15)

**The §8.1 setup was never committed, and is gone.** `setrun_validation.py`
has only ever had its one committed form (1′, level 5, ocean cap): the CRM
crop, the 1″ patches, the gauge boxes and the proposed Cape Fear river boxes
lived only in a working directory on another machine, and only their
*parameters* survive, in §8.1 above. A `make validation` on Pike on
2026-12-15 therefore ran the committed 1′ level-5 configuration, reproducing
§8's "1′ L5" column at the station positions (Springmaid 0.20, Wilmington
0.88, Wrightsville 0.86, Beaufort 1.17, Hatteras 0.26, Oregon Inlet 0.08,
Pamlico 2.79, Trent 3.04 m), which confirms only that the Hatteras and Oregon
Inlet moves are sub-cell on a 1.85 km grid and so change nothing there.

This is the argument for §5.4 covering the **setup** and not only the numbers:
a recorded result whose configuration is not in the repository cannot be
reproduced or trusted later, however carefully the numbers were written down.

**`florence_2018/get_topo.py`, run by `make topo`**, rebuilds the topography
from §8.1's parameters: fetch CRM volume 2 (1.6 GB, NCEI THREDDS) if absent,
crop to 79.2–75.3°W, 33.4–36.2°N, block-average 1″ → 3″, and cut a 0.1°
square 1″ patch at each gauge, with the gauge positions parsed from
`setrun.py` so the patches cannot drift from the gauges. It writes a
provenance file beside the output recording the source, extents and datum.

Points worth keeping:

- **Block averages, not `coarsen`.** GeoClaw's `coarsen` topofile attribute
  subsamples (`topo_module.f90`), which aliases 1″ bathymetry; the coarsening
  has to happen offline. A block mean is exact for any field linear across
  the block, which is the self-test's main check.
- **The files stay on EGM2008**, as published, and `setrun` applies
  `z_shift = 0.23` (§8.1). Keeping the shift in `setrun` leaves the datum
  choice where its justification is written, and the file as distributed.
- **The CRM has a NoData hole** at 79.2–79.0°W, 36.0–36.2°N — its land
  coverage stops beyond the coastal flood zone. It is 182 km from the nearest
  gauge and ringed by ground 90–224 m up, and cropping it out would discard
  real coastline either south of Springmaid or in upper Albemarle Sound, so
  it is filled with dry land (159.6 m, the median of its border). The fill
  refuses to run unless the hole is under 1% of the window and every cell
  bordering it is above 10 m.
- **Verification.** The rebuilt topography reproduces every bed elevation
  §8.1 recorded, to within 0.04 m: Hatteras station +1.96 m against +2.0
  (land), the moved Hatteras −1.71 against −1.7, Oregon Inlet station +0.38
  against +0.4 (land), the moved Oregon Inlet −1.76 against −1.8, Pamlico
  −3.10 against ~3 m deep, Trent −2.34 against ~2.3 m. These were recorded in
  NAVD88, so they check the datum shift too. The 3″ file gives +0.25 m at the
  Trent bridge against −2.34 m at 1″, confirming §8.1's reason for the
  patches. `make check-topo` runs the analytic checks (block mean of a linear
  field, mean conservation, mask handling, cell-registered indexing, gap-fill
  guards, file round trip) without needing the CRM.
- A cell-registration bug this caught: a crop boundary sits on a cell *edge*,
  where the two neighbouring centres are equidistant, so rounding to the
  nearest centre picked between them on floating-point noise
  ((−75.3 + 83) × 3600 = 27719.999999999985) and left the window one cell
  short of tiling into 3″ blocks.

Still to do before Stage 1 closes: put the CRM files and `z_shift` into
`setrun_validation.py`, rebuild the Cape Fear river boxes (level 6 from −12 h
over 78.03–77.90°W, 33.84–34.06°N and 77.99–77.92°W, 34.06–34.25°N) and run
it.

### 8.3 Dry gauges in the committed configuration (2026-12-15)

From the gauge records of the 1′ level-5 run above, not previously noted:

- **Gauge 1 is dry for its first 24 h.** From −47.9 to −24.0 h it sits at
  level 2, where the bed is +3.52 m, and reports land. `Region_Coast_SC`
  starts at −24 h while `Region_Coast_NC` starts at −48 h.
- **Gauge 7** has a bed of +0.61 m on the 1′ topography and is dry for 49% of
  the record, wetting only during the surge.
- **Gauge 8** is dry 85% of the time whenever it is at level 4 (bed +0.10 m);
  it is wet only where level 5 covers it, −14.3 to +24.0 h.

All three are §2.1 item 3 in the current configuration, and all three are
what the Stage 2 dry-gauge check (§5.1) is meant to surface automatically.

### 8.4 The recovered setup, and what is now tracked (2026-12-15)

The §8.1 bundle turned up on the laptop Desktop, complete: `make_topo.py`,
`setrun_capefear.py`, `run.sh`, a README and the built topography. It had
lived in `.plans/florence_capefear/`, which is git-ignored and ephemeral by
design, and its README's `rsync` step was never run — Pike got a fresh clone
instead, and a fresh clone cannot contain `.plans/` by construction. That is
the whole mechanism of the loss, and the argument for §5.4 covering the
configuration and not only the numbers.

**The two topographies agree**, which is a stronger check than §8.2's
comparison against recorded bed elevations: same 4680 × 3360 lattice and
`xlower`, a median difference of 2 mm (`%.2f` against `%.3f` rounding), and
the only cells differing by more than 2 cm are the 0.366% in the NoData
corner, where the two fills differ by construction. All eight 1″ patches agree
to 0.005 m. Two independent implementations of §8.1's parameters give the same
field.

Merged into tracked files, keeping the better of each:

- `setrun_validation.py` now carries the whole study behind two environment
  switches, `LEVEL` (default 6) and `CAPEFEAR` (default 1), rather than a
  separate scratch setrun: the CRM topography, a forced 0.02° box at each
  gauge from −1 d, and the two Cape Fear river boxes from −12 h.
- `run_validation.sh` gives each run its own directory holding its `.data`
  files beside its `_output`, which removes the §3.1 stamp-sharing trap
  instead of working around it, and writes a `timing.json` (wall seconds,
  threads, host). Stage 5's CI decision needs measured costs.
- Adopted from the bundle: `%.2f` in the topography files (1 cm is already
  below CRM accuracy; 97 MB rather than 140 MB).
- Kept from ours: the guarded constant gap fill, which refuses to fill a hole
  over water, rather than interpolating the 1′ grid. The bundle's fill also
  assigned 1′ values after the +0.23 m shift, so its filled cells sat on a
  different datum than the rest of its file — harmless 180 km inland at 150 m
  elevation, but the kind of thing a guard is for.
- Kept from ours: the CRM files stay on EGM2008 with `z_shift = 0.23` applied
  in setrun, rather than baked into the file.

**Method, adopted from the bundle's README: every Cape Fear result is paired
with a control.** `CAPEFEAR=0` at the same level with the same gauges
separates the river refinement's effect from the gauge moves, which otherwise
change at the same time. A single run would not be interpretable.

Still open after this: the validation level on CRM (§8.1 showed Wilmington
unconverged from 5 to 6, so a sweep is needed, not a single level), and the
datum step of up to about 0.2 m where the CRM window meets the 1′ base grid —
over 100 km from every gauge, but worth revisiting if the validation domain is
ever shrunk to the CRM window.

### 8.5 Cape Fear result and its control (2026-12-16)

`run_validation.sh capefear_L6 6 1` and `run_validation.sh base_L6 6 0`, on
Pike, 8 threads, `-O3 -fopenmp`: 9397 s and 8294 s, so the river boxes cost
13% more wall time. Peak η (m, NAVD88):

| Gauge | §8.1 CRM L6 | base_L6 | capefear_L6 | Observed |
|---|---|---|---|---|
| 1 Springmaid | 0.27 | 0.27 | 0.28 | 0.59 |
| 2 Wilmington | 0.33 | 0.33 | **0.95** | 1.51 |
| 3 Wrightsville | 0.98 | 0.98 | 0.97 | 1.21 |
| 4 Beaufort | 1.01 | 1.01 | 1.01 | 1.68 |
| 5 Hatteras (moved) | dry | 0.03 | 0.03 | 0.49 |
| 6 Oregon Inlet (moved) | dry | 0.08 | 0.08 | 0.59 |
| 7 Pamlico | 2.04 | 2.03 | 2.04 | 2.30 |
| 8 Trent | 2.43 | 2.42 | 2.43 | 3.17 |

- **The river-choking hypothesis (§8.1) holds.** Wilmington's peak triples,
  and its time above 0.5 m goes from 0 h to 26.5 h: the surge now reaches the
  city at all, rather than arriving as a small rise. Peak timing is +14.7 h
  against +16.6 h observed.
- **The control did its job.** Every other gauge moves by ≤ 0.01 m between the
  two runs, so the change is the river refinement and not the gauge moves,
  which happened at the same time. A single run would not have separated them.
  This is why §8.4 makes the control part of the method.
- **`base_L6` reproduces §8.1's CRM L6 column exactly**, which is the first
  end-to-end check that the merged tracked configuration reproduces the lost
  study, topography and run settings together.
- **Beaufort (4) is dry for 24% of its record at level 6 with its box
  active**, from −24.0 to −9.3 h, during the run-up to landfall. The other
  gauges are dry only before −24 h, when the forced box has not started, which
  does not affect the surge window. The station is in water in the 1″ CRM
  (−1.86 m), but it sits on a channel edge: the level-6 cell holding it
  averages to −0.25 m and its eight neighbours reach +2.73 m.
  **Decided 2026-12-16: moved 77 m, to (−76.6699, 34.7174)**, the nearest
  water connected to open water and at least 200 m wide (3 level-6 cells),
  where the level-6 cell averages −3.23 m and all eight neighbours are below
  −3.2 m. Same criterion as gauges 5 and 6, and like them manual and recorded,
  not automatic snapping (§5.1). Note that gauge 4 peaks from before this date
  are at the station and are not directly comparable; gauge 14 below carries
  the station position forward.
- **Moving the harbour gauges fixed dryness but not the signal.** Hatteras and
  Oregon Inlet are wet throughout at their moved positions, but peak at 0.03
  and 0.08 m against 0.49 and 0.59 m observed. Open water was necessary and
  not sufficient; §8.1's estimate that they need level 7 stands.
- **The model is low at every gauge, by 0.26–0.74 m**, Wilmington included
  after the fix. That is the §8.1 finding again, now on a converging river:
  the remaining candidates are tides, wave setup and the parametric wind and
  pressure fields, none of them resolution.

Records: not yet; these two runs predate §5.4's run records. Backfill on
Pike with `validation_record.py --backfill --commit 2bce053
florence_2018/_validation/capefear_L6` (and `base_L6`), if `2bce053` is the commit they ran
from.

### 8.6 Shadow gauges, selective refinement, and the level-7 check (2026-12-16)

Two mechanisms added to `setrun_validation.py` for this:

- **Shadow gauges.** 14, 15 and 16 sit at the pre-move stations of 4, 5 and 6.
  Moving a gauge is a modelling choice (§5.1), and until now the thing it was
  traded against — what the station itself would have done at the same
  resolution — was not measured in the same run. The shadows measure it.
  Gauges force no refinement by themselves, so they are nearly free.
- **`FINE_GAUGES`.** The shared gauge-box level stops at 6 even when `LEVEL`
  is higher, and only the listed gauges are forced to `LEVEL`. Level 7 cells
  are 0.23″, finer than the 1″ topography, so for a gauge already resolved at
  level 6 they buy interpolation rather than data. The Cape Fear boxes are
  capped the same way: the channel is 400–600 m wide and level 6 already spans
  it with about 7 cells, and those boxes cover roughly 290 km², which at level
  7 would dominate the run.

**`harbours_L7`** — `LEVEL=7 CAPEFEAR=1 FINE_GAUGES=4,5,6,14,15,16`. It asks
two questions at once: does level 7 produce a real signal at the harbour
gauges, where level 6 gave 0.03 and 0.08 m against 0.49 and 0.59 m observed;
and would level 7 at the *station* positions have made the three moves
unnecessary. If the shadows match their moved counterparts, the moves cost
nothing and the limitation is elsewhere; if the shadows stay dry or flat, the
moves were doing real work.

A first attempt was started and abandoned: `FINE_GAUGES` capped the gauge
boxes and the Cape Fear boxes but not the **flagregions**, and `setrun.py`
declares `Islands_NC` with maxlevel 7, so `amr_levels_max = 7` let the whole
Outer Banks ruled rectangle refine to level 7 wherever the wave criterion
flagged. Measured at that rate the run needed 7.5 h rather than the intended
~2 h, and it was not the targeted test it was documented as. Capping every
flagregion at the shared box level is now part of `setrun_validation.py`. §8
had already listed this flagregion as an untested cost; raising
`amr_levels_max` is what made it bite.

The same oversight in the record: `FINE_GAUGES` was not written to
`timing.json`, so two runs differing only in which gauges were refined would
have produced identical records. It is recorded now. A backfilled record from
before the field existed has `fine_gauges: null`, which is distinguishable
from `""` (ran with none).



**Not established: convergence.** This is one level with the river boxes on.
Without them, §8.1 went 0.79 m at level 5 to 0.33 m at level 6 — non-monotonic,
which is what under-resolution looks like. The sweep has to be repeated with
`CAPEFEAR=1` before 0.95 m means anything, and Wilmington may need level 7.

### 8.7 Level 5 and level 7 results (2026-12-17)

`capefear_L5` (`LEVEL=5 CAPEFEAR=1`, 676 s) and `harbours_L7` (`LEVEL=7
CAPEFEAR=1 FINE_GAUGES=4,5,6,14,15,16`, 35607 s = 9.9 h), both on Pike,
8 threads, from commit 8e5949b. Records in `florence_2018/validation/runs/`.
Peak η (m, NAVD88):

| Gauge | L5 | L6 | L7 | Observed |
|---|---|---|---|---|
| 1 Springmaid | 0.23 | 0.28 | 0.27 | 0.59 |
| 2 Wilmington | 0.79 | 0.95 | 0.95\* | 1.51 |
| 3 Wrightsville | 0.83 | 0.97 | 0.98 | 1.21 |
| 4 Beaufort, moved | 0.68 | — | **0.98** | 1.68 |
| 14 Beaufort, station | 0.69 | 1.01, dry 23% | **0.98** | 1.68 |
| 5 Hatteras, moved | 0.04 | 0.03 | 0.03 | 0.49 |
| 15 Hatteras, station | 0.04 | — | dry 99% | 0.49 |
| 6 Oregon Inlet, moved | 0.07 | 0.08 | 0.10 | 0.59 |
| 16 Oregon Inlet, station | dry | — | dry 99% | 0.59 |
| 7 Pamlico | 2.01 | 2.04 | 2.04 | 2.30 |
| 8 Trent | 2.36 | 2.43 | 2.43 | 3.17 |

\* Not an independent point; see the last item.

- **Level 7 does not resolve the harbour gauges. §8.1's estimate that it
  would is refuted.** At 0.23″ cells (about 7 m, four times finer than the 1″
  topography) Hatteras and Oregon Inlet still peak at 0.03 and 0.10 m against
  0.49 and 0.59 m observed. §8.1 declined level 7 on cost while assuming it
  would work; it does not, and 9.9 h has bought the right to stop assuming it.
  Whatever these two gauges are missing, it is not grid resolution.
- **The harbour moves were necessary, not a convenience.** Both station
  positions are dry for the whole −24 to +36 h window even at level 7; their
  0.02 m figures are pre-window artifacts at coarse level.
- **Beaufort is the opposite case: resolution, not position.** At level 7 the
  station and the moved point agree exactly, 0.98 m at −1.1 h, neither dry.
  The 77 m move (§8.5) is a level-6 workaround for a cell-averaging problem
  that level 7 does not have. It stays justified at the resolution the study
  can afford, and costs nothing: 0.98 against 1.01.
- **Wilmington is still unconverged, and the level-7 column does not help.**
  `FINE_GAUGES` did not list gauge 2, so its box and the Cape Fear boxes were
  both held at level 6 and `harbours_L7` reproduced `capefear_L6` there by
  construction. The two real points remain 0.79 m at level 5 and 0.95 m at
  level 6, a 0.16 m gap. Choosing `FINE_GAUGES` for the harbour question threw
  away the convergence question in the same run; they needed separating.
- **The model is low at every gauge at every level**, by 0.26–0.74 m. Three
  resolutions now agree that resolution is not the explanation, which points
  at the §8.1 candidates: no tides, no wave setup, parametric wind and
  pressure.
- **Run-time estimates from an early-phase rate are worthless here.** 9.9 h
  against 4.1 h projected, because the rate falls sharply once the surge
  arrives and more cells flag wet. The earlier 7.5 h figure for the uncapped
  attempt (§8.6) came from the same kind of sample and should not be trusted
  either, so how much the flagregion cap actually saved is unmeasured. Cost
  figures in this document are wall times of finished runs, not projections.

Open after this: a genuine level-7 point for Wilmington (`FINE_GAUGES=2`,
which forces only its gauge box and leaves the river at level 6, so it tests
whether the gauge cell itself is under-resolved); Beaufort at its moved
position at level 6, which no run has yet; and whether the harbour gauges
belong in the validation set at all, now that no affordable resolution
reproduces them (§8.8, to be decided).

### 8.8 Why the harbour gauges fail: far-field wind, not resolution (2026-12-17)

§8.7 established that level 7 does not help Hatteras or Oregon Inlet. This is
what the output fields say is actually happening, from `harbours_L7`.

**Pamlico Sound responds strongly, and in the right direction.** At −6 h, with
a 20.9 m/s easterly over the sound (u = −18.7 m/s), model η is **+0.75 m at
the south-west end**, −0.21 m mid-sound and **−0.17 m at the north-east end**:
a tilt of about 0.9 m across the basin. Water piles against the south-west
end, which is why gauges 7 and 8 are large and roughly right (2.04 against
2.30, 2.43 against 3.17). Hatteras and Oregon Inlet are at the **setdown**
end. Nothing is blocking water from reaching them; the model is pushing it
away, correctly.

**The observations show the same structure.** Residuals at the two NOAA
stations draw down during peak wind and peak about 34 h later, on the rebound:

| | model min | model max | observed min | observed max |
|---|---|---|---|---|
| Hatteras (8654467) | −0.34 @ −1.8 h | +0.03 @ **+35.2 h** | −0.60 @ −5.5 h | +0.51 @ **+34.4 h** |
| Oregon Inlet (8652587) | −0.03 @ +15.5 h | +0.10 @ −5.5 h | −0.28 @ −12.3 h | +0.61 @ +33.5 h |
| Beaufort (8656483) | — | +0.98 @ −1.1 h | — | +1.68 @ −3.9 h |

**The model knows when the rebound happens and not how big it is.** At
Hatteras it puts the maximum within an hour of the observed one and at 6% of
its amplitude. Timing right with amplitude wrong is a forcing problem, not a
hydrodynamics or resolution problem.

**The proposed cause.** At +28.8 h the parametric storm is at (−79.5°, 33.6°)
with vmax 28.3 m/s and rmax 99 km, which puts Hatteras 390 km away, about four
radii out, where a single-vortex Holland 1980 profile has decayed to the
~5 m/s the model carries over the sound. Wind setup scales as U², so a
far-field wind low by a factor of 2–3 gives a water level low by 4–9. That is
the size of the gap. The capture rates fit: signals near the storm and near
landfall come in at **57–60%** (Hatteras setdown −0.34 against −0.60, Beaufort
peak 0.98 against 1.68), the far-field rebound at **6%**.

This is a consistent account, not a proof, and one thing it does not explain:
Oregon Inlet's model extremes are at the *wrong times* (max at −5.5 h, min at
+15.5 h), not merely too small, so something further is going on there,
plausibly exchange through the inlet itself.

**Decided: keep both gauges, recorded but not scored**, with this diagnosis
written down, until the wind field is capable of them. Their value is exactly
that they are sensitive to the far-field wind rather than to GeoClaw's
hydrodynamics, which makes them the natural acceptance test for Stage 6
(gridded wind and pressure). Scoring them now would report a wind-model
limitation as a GeoClaw error. §2.1 item 7 covers this: the limitation is
stated rather than hidden in a number.

**Cheap discriminator, queued.** GeoClaw implements nine parametric models
(`forcing_subtype_registry` in `clawpack.geoclaw.data`), several with broader
outer wind fields than Holland 1980; CLE (Chavas–Lin–Emanuel) is built for the
outer field. `setrun_validation.py` now takes `STORM_MODEL`, and a level-6 run
with `STORM_MODEL=cle` tests this directly at the cost of one ordinary run. If
the rebound amplitude at Hatteras rises substantially while the near-field
gauges stay put, the far-field explanation is confirmed without waiting for
Stage 6. If it does not, the explanation is wrong and the next suspect is
inlet exchange.

Note that `STORM_MODEL` changes the forcing over the whole domain, so a run
using it is a different experiment and not comparable to the Holland 1980
series gauge by gauge, except in the direction and relative size of changes.

### 8.9 The CLE test, and why it did not happen (2026-12-18)

§8.8 queued a `STORM_MODEL=cle` run to test whether the far-field wind is what
the harbour gauges are missing. It failed, and the parametric route to that
test is closed.

**What happened.** `cle_L6` reached eta = −327 m in its first simulated hour
while `capefear_L6`, the same configuration under Holland 1980, stayed within
[−0.04, 0.73] m. There was no error: the run simply looked slow, which is a
bad failure mode and the reason for the screen below.

**`scripts/screen_storm_models.py`** runs the quick configuration at one AMR level
with every region removed — seconds per model — and reports the largest wind
on any open-boundary cell, how far the forcing reaches, and max \|eta\| as a
blow-up check. The wind comes from the aux array GeoClaw itself computed, so
it measures the model as implemented rather than a reimplementation here.

| model | boundary wind | forcing radius | max \|eta\| | |
|---|---|---|---|---|
| holland80 | 2.1 m/s | 622 km | 1.2 m | usable (reference) |
| holland2010 | 2.8 m/s | 668 km | 1.9 m | usable |
| willoughby | 2.7 m/s | 574 km | 1.4 m | usable |
| cle | 12.8 m/s | ≥ 1296 km | 1146 m | **blew up** |

**The first diagnosis was wrong, and is recorded here because it was acted
on.** CLE forces the boundary where Holland 1980 does not, so the failure was
read as the domain being too small for a broad wind model, and enlarging it
as the fix. Re-screening on the largest domain the topography supports
(−89…−54 E, 14…46 N, against the working −85…−65, 25…40) refutes that: CLE
still blew up there. The blow-up is at (−73.12, 31.88) in 5299 m of open
ocean near the eye, about 1500 km from any boundary; the solution is healthy
at −31 h (max \|eta\| 0.50 m) and at 450 m by −30 h; and the forcing is smooth
and finite across the transition (peak wind 48.5 → 48.1 m/s, central pressure
955–962 hPa, no non-finite aux values). CLE's field also decays smoothly to
ambient by about 900 km with no discontinuity at its cutoff, so that
hypothesis fails too. **It is an instability in the CLE forcing as
implemented, not a domain-size problem**, and the boundary wind — real
enough — was incidental to it.

**The parametric route is closed either way.** At the 2 m/s contour
`willoughby` (574 km) and `holland2010` (668 km) are no broader than
`holland80` (622 km): they differ in the core, not the far field, so neither
can test §8.8's hypothesis even though both are usable. CLE is the only
genuinely broader model and it does not run. **The far-field test therefore
waits for gridded wind and pressure (Stage 6)**, which is where §8.8 expected
it to land; the harbour gauges stay recorded-but-not-scored until then.

**Reported upstream as clawpack/geoclaw#809.** The CLE instability has a
cheap, silent, and reproducible reproducer: one AMR level, no regions, a few minutes, with clean
forcing fields and a solution that diverges in deep water. GeoClaw's
`forcing_subtype_registry` offers CLE as a supported option with nothing to
suggest it is less exercised than Holland 1980. Until that is resolved, CLE
is unusable here; revisit at Stage 6, when gridded fields make the far-field
test possible anyway.
