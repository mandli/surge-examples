# Validation tier for the surge examples — design

*Status: **proposed** (2026-12-14). Example index with the
Demonstration / Hindcast / Validation labels added to `README.md`, and the
feature table in `FEATURES.md`; nothing has been promoted to Validation yet.
Open decisions: §3.1 (run-mode mechanism), §5 (where comparison code lives).*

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

Each Validation example needs two configurations:

- **Quick** ("does this run"): the whole event at coarse resolution, a few
  minutes on a laptop. This is what `make .plots` does, and what a new user
  gets.
- **Validation**: the settings that produce the recorded numbers, which may
  take hours.

CI checks only that the quick mode runs. It uses the quick setup with
`tfinal` cut to about an hour after `t0`, which is what the smoke harness used
for the 5.15 migration does.

### 3.1 Mechanism (decision needed)

| Option | How | For | Against |
|---|---|---|---|
| **A. Separate file** (recommended) | `setrun_validation.py` imports `setrun.setrun()` and changes only levels, times, gauges and output. A `make validation` target in the example's Makefile runs `.plots` with `SETRUN_FILE=setrun_validation.py OUTDIR=_output_validation PLOTDIR=_plots_validation` | Uses existing Makefile variables; the validation settings are a short, reviewable file that can carry their justification in comments; the two modes' outputs don't overwrite each other | One more file and Makefile target per Validation example; the target must force `.data` to rebuild (below) |
| B. Environment variable | `setrun.py` reads `SURGE_RUN_MODE` | One file | Settings hidden in branches of `setrun.py`; same `.data` problem |
| C. `setrun.py` argument | `python setrun.py geoclaw validation` | Explicit | Needs a Makefile change in every example |

In every option, `.data` is a timestamp file that depends only on the setrun
file's modification time. Switching modes without forcing it to rebuild
leaves the previous mode's `*.data` in place, so you can plot a quick run
believing it is the validation one. The `validation` target must remove
`.data` first (or run `make -B .data`), and the quick target likewise when
switching back.

Only Validation examples need the second file. Demonstrations and Hindcasts
keep one `setrun.py`, which should run in quick time. Several currently ask
for 6–8 AMR levels; whether to lower those is a per-example call, because it
changes results.

## 4. First candidates

Choose by how good the observations are and whether the event tests
something different:

| Candidate | Why |
|---|---|
| `florence_2018` | NOAA and USGS gauges; datum handling already documented; the Florence result above is the first convergence data point |
| `ike_2008` (and GeoClaw's `ike`) | Well-studied event; GeoClaw already has an Ike example to keep consistent with |
| `katrina_2005` | Large surge; NOAA gauges already fetched |
| `sandy_2012` | Atlantic, non-classic storm structure; fgmax output already set up |
| `michael_2018` | Recent, well-observed Gulf landfall; gauge setup fixed in b2688cb |

## 5. Shared comparison code (under discussion)

Pieces several examples (and other projects) would need, with where each
might live still to be decided:

- **Fetching observations**: GeoClaw already has `fetch_noaa_tide_data`
  (6-minute and hourly products) and, in clawpack/geoclaw#805,
  `fetch_usgs_gauge_data`.
- **Dry-gauge check**: given gauge output, report gauges dry for all or part
  of the record. Cheap, generic, needed by every run that compares to
  observations. Likely GeoClaw.
- **Error measures** (§2.1 item 5): small and generic, but the definitions
  (residual vs total, window, handling of gaps) need agreeing first.
- **Per-example validation driver and stored results**: specific to this
  repository.

## 6. Repository housekeeping found while surveying

- `.github/workflows/linting.yml` triggers on `master`, but the default
  branch is `main`, so CI never runs. It also only lints, and the README badge
  points to `testing.yml`, which doesn't exist.
- `iota_2022/` runs Iota (2020), `bal312020.dat`.

## 7. Status / progress

| Step | Work | State |
|---|---|---|
| 1 | Feature table (`FEATURES.md`) | **done** 2026-12-14 |
| 2 | Example index with Kind column (`README.md`) | **done** 2026-12-14 |
| 3 | Run-mode mechanism (§3.1) | awaiting decision |
| 4 | Shared comparison code (§5) | under discussion |
| 5 | First Validation example (Florence) with convergence study | not started |
| 6 | CI quick-mode smoke runs | not started |
| 7 | GeoClaw demonstration examples for the gaps in `FEATURES.md` | not started |
