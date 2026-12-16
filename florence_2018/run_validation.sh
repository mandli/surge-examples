#!/bin/bash
# Run one Florence validation configuration and record what it cost.
#
#   ./run_validation.sh [NAME] [LEVEL] [CAPEFEAR]
#
# Each run gets its own directory, _validation/NAME, holding its .data files
# next to its _output.  That matters: the .data stamp is shared between the
# quick and validation configurations (validation_suite.md 3.1), so running
# them in the example directory can leave one configuration's .data in place
# while you plot the other's output.  Keeping each run self-contained removes
# the trap rather than working around it.
#
# Pairs worth running (validation_suite.md 8.4):
#   ./run_validation.sh capefear_L6 6 1    Cape Fear river boxes on
#   ./run_validation.sh base_L6     6 0    control: same gauges, boxes off
#
# Needs CLAW, DATA_PATH, the CRM files from "make topo", and preferably
# OMP_NUM_THREADS.
set -e

HERE=$(cd "$(dirname "$0")" && pwd)
NAME=${1:-capefear_L6}
export LEVEL=${2:-6}
export CAPEFEAR=${3:-1}

# OMP_FLAG in clawutil's Makefile.common is set but never used: OpenMP only
# happens if -fopenmp is in FFLAGS.  With FFLAGS empty, "make .exe" links
# without it and fails on the OpenMP symbols, and the objects it leaves in the
# GeoClaw source tree are serial.  Pin the flags here and record them with the
# timing, so a run's cost can be read with the build that produced it.
: "${FFLAGS:=-O3 -fopenmp}"
export FFLAGS

cd "$HERE"
make .exe

RUNDIR="$HERE/_validation/$NAME"
mkdir -p "$RUNDIR"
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

printf '{"name": "%s", "level": %s, "capefear": %s, "wall_s": %s, "threads": "%s", "fflags": "%s", "host": "%s", "finished": "%s"}\n' \
    "$NAME" "$LEVEL" "$CAPEFEAR" "$((end-start))" "${OMP_NUM_THREADS:-unset}" \
    "$FFLAGS" "$(hostname -s)" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee timing.json
