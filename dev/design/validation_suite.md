# Validation tier for the surge examples — design

*Status: **planned** (2026-12-14). Stage 0 done: example index in `README.md`
(commit 36fe7bc), feature table in `FEATURES.md`. Run-mode mechanism decided
(§3). Staged plan in §7; next is Stage 1 (Florence framework). Open: error
measures (§5.2), and where the broader historical-record tools live (§5.3).*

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
  inundation).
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
| 1 | Florence framework: `setrun_validation.py`, `make validation`, convergence study over `amr_levels_max` 3→6 with run time per level | here | — | not started |
| 2 | Dry-gauge check; CO-OPS retry with back-off (§5.1) | GeoClaw, two small PRs | — | not started |
| 3 | Error measures: candidate set with citations, decisions in §5.2, implementation and synthetic-series tests, applied to Florence, stored results (§5.4) | design here; code location decided by then | 1 | not started |
| 4 | Ike convergence study, shared with the historical-record study; reconcile GeoClaw `ike` and `ike_2008` | here + GeoClaw | 1, 2 | not started |
| 5 | Promote Katrina, Sandy, Michael; with the measured costs, decide on CI (§3.2) | here | 3 | not started |
| 6 | Validation with gridded (data-based) wind and pressure; `isaac` gridded demonstration | here + GeoClaw | **interpolation work** | blocked |
| 7 | Historical-record (HURDAT2/IBTrACS) validation and tools (§5.3) | decide then | publication | deferred |
| — | GeoClaw demonstration examples for the gaps in `FEATURES.md` (wind-model comparison, Southern Hemisphere storm, extended `ike`) | GeoClaw | — (gridded demo: Stage 6) | not started; any time |
