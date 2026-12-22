#!/bin/bash
# Run one Florence validation configuration and record it.
#
#   ./run_validation.sh [NAME] [LEVEL] [CAPEFEAR]
#
# Pairs worth running (validation_suite.md 8.4):
#   ./run_validation.sh capefear_L6 6 1    Cape Fear river boxes on
#   ./run_validation.sh base_L6     6 0    control: same gauges, boxes off
#
# Environment.  Nothing machine-specific lives in this repository; set these
# however your machine does it (shell profile, dotfiles manager, modules):
#
#   CLAW             Clawpack checkout.  Required.  Its geoclaw, amrclaw,
#                    riemann and clawutil commits go into the run record.
#   DATA_PATH        Input data, read only except for the derived files
#                    "make topo" adds under topography/.  Required.
#   OUTPUT_PATH      Where run directories go: $OUTPUT_PATH/surge-examples/
#                    florence_2018/NAME.  Optional; without it, runs go to
#                    _validation/NAME here (git-ignored).  Use fast, local
#                    storage (scratch on a cluster): output is large and is
#                    not what gets shared.
#   STORM_MODEL      Parametric wind model, e.g. "cle", overriding
#                    setrun.py's holland80 (see setrun_validation.py).
#                    Recorded.
#   FINE_GAUGES      Gauges to force to LEVEL rather than the shared box
#                    level, e.g. "4,5,6,14,15,16" (see setrun_validation.py).
#                    Recorded: without it two runs differing only in which
#                    gauges were refined would have identical records.
#   OMP_NUM_THREADS  Threads.  Recorded.
#   FFLAGS           Fortran flags.  Default "-O3 -fopenmp".  Recorded.
#   LFLAGS           Link flags.  Default: FFLAGS (as in Makefile.common).
#                    Recorded.  If the GeoClaw objects in $CLAW were built
#                    with -DNETCDF, linking fails on nf90_* symbols; add
#                    "-DNETCDF $(nf-config --fflags)" to FFLAGS and
#                    "$(nf-config --flibs) $(nc-config --libs)" to LFLAGS,
#                    or rebuild them without.
#   ALLOW_DIRTY      Set to 1 to run with uncommitted changes to tracked
#                    files in surge-examples (see below).
#
# What gets shared is the record, not the output: when the run finishes,
# validation_record.py writes validation/runs/<date>_<host>_NAME.json, a few
# kB holding the commits, switches, cost, output location and per-gauge
# peaks.  Commit that file; git carries it to the other machines.
#
# Clean tree.  The record names the surge-examples commit the run was made
# from, which only identifies the configuration if the tracked files match
# that commit.  So the run refuses to start if they don't.  ALLOW_DIRTY=1
# overrides this, marks the record dirty and saves the diff beside the
# output.  The Clawpack repositories are not required to be clean (local
# GeoClaw work is normal); their commits, dirty flags and diffs are recorded
# the same way.
#
# Each run gets its own directory holding its .data files next to its
# _output.  That matters: the .data stamp is shared between the quick and
# validation configurations (validation_suite.md 3.1), so running them in the
# example directory can leave one configuration's .data in place while you
# plot the other's output.
# The body is one brace group ending in "exit", so bash parses all of it
# before running any of it.  Otherwise a "git pull" that changes this file
# during a multi-hour run breaks the run when bash reads the next line.
{
set -e

: "${CLAW:?CLAW is not set}"
: "${DATA_PATH:?DATA_PATH is not set}"

HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(git -C "$HERE" rev-parse --show-toplevel)
NAME=${1:-capefear_L6}
export LEVEL=${2:-6}
export CAPEFEAR=${3:-1}
export FINE_GAUGES=${FINE_GAUGES:-}
export STORM_MODEL=${STORM_MODEL:-}

# OMP_FLAG in clawutil's Makefile.common is set but never used: OpenMP only
# happens if -fopenmp is in FFLAGS.  With FFLAGS empty, "make .exe" links
# without it and fails on the OpenMP symbols, and the objects it leaves in the
# GeoClaw source tree are serial.  Pin the flags here and record them.
: "${FFLAGS:=-O3 -fopenmp}"
: "${LFLAGS:=$FFLAGS}"
export FFLAGS LFLAGS

if [ -n "${OUTPUT_PATH:-}" ]; then
    RUNDIR="$OUTPUT_PATH/surge-examples/$(basename "$HERE")/$NAME"
else
    RUNDIR="$HERE/_validation/$NAME"
fi
if [ -e "$RUNDIR/_output" ]; then
    echo "$RUNDIR/_output exists; choose another NAME or remove it." >&2
    exit 1
fi

if ! git -C "$REPO" diff --quiet HEAD; then
    if [ "${ALLOW_DIRTY:-0}" != 1 ]; then
        echo "surge-examples has uncommitted changes to tracked files:" >&2
        git -C "$REPO" status --short --untracked-files=no >&2
        echo "Commit them, or set ALLOW_DIRTY=1 to run anyway (recorded)." >&2
        exit 1
    fi
fi

mkdir -p "$RUNDIR"
# The source state is taken before the build, so it describes what this run
# was built and set up from even if the trees change while it runs.
python "$HERE/validation_record.py" --source-state > "$RUNDIR/source_state.json"
git -C "$REPO" diff HEAD > "$RUNDIR/surge_examples.diff"
for r in geoclaw amrclaw riemann clawutil pyclaw; do
    git -C "$CLAW/$r" diff HEAD > "$RUNDIR/$r.diff" 2>/dev/null || true
done
find "$RUNDIR" -name '*.diff' -empty -delete

cd "$HERE"
make .exe
cp xgeoclaw "$RUNDIR/"
cd "$RUNDIR"

# setrun_validation.py writes its own RuledRectangle_*.data here, so the run
# directory is a complete record of what was run.
python "$HERE/setrun_validation.py" > setrun.log 2>&1
echo "$NAME: $(grep amr_levels_max amr.data | tr -s ' '), $(grep num_regions regions.data | tr -s ' ')"

start=$(date +%s)
python "$CLAW/clawutil/src/python/clawutil/runclaw.py" xgeoclaw _output True \
    > run.log 2>&1
end=$(date +%s)

printf '{"name": "%s", "level": %s, "capefear": %s, "fine_gauges": "%s", "storm_model": "%s", "wall_s": %s, "threads": "%s", "fflags": "%s", "lflags": "%s", "host": "%s", "finished": "%s"}\n' \
    "$NAME" "$LEVEL" "$CAPEFEAR" "$FINE_GAUGES" "$STORM_MODEL" "$((end-start))" "${OMP_NUM_THREADS:-unset}" \
    "$FFLAGS" "$LFLAGS" "$(hostname -s)" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee timing.json

python "$HERE/validation_record.py" "$RUNDIR"

# Dry-gauge check.  The run record stores a dry fraction per gauge; this adds
# the part that says *why*: which AMR level the gauge was dry on, and the bed
# elevation there, which points at the region or flagregion responsible.  A
# dry gauge records the bed rather than a water level, so it reads as a flat
# stretch of record rather than an error (validation_suite.md 2.1 item 3).
python - <<'PY' || true
try:
    from clawpack.geoclaw.gauge_tools import check_gauges_wet
except ImportError:
    print("Dry-gauge check skipped: this GeoClaw has no "
          "clawpack.geoclaw.gauge_tools.")
else:
    check_gauges_wet("_output")
PY

echo "Commit the record above to share this run."
exit
}
