#!/usr/bin/env python
"""
Write the tracked record of one validation run.

    python validation_record.py RUNDIR [--backfill] [--commit SHA]

RUNDIR is a run directory made by ``run_validation.sh`` (its ``.data`` files,
``_output`` and ``timing.json``).  The record is one small JSON file in
``validation/runs/`` next to this script, named
``<date>_<host>_<name>.json``.  It is meant to be committed: it is how a
result computed on one machine reaches the others, and what the numbers in
``dev/design/validation_suite.md`` cite (§5.4).

What it holds:

- what was run: surge-examples commit and whether the tree was clean, the
  commits of the Clawpack repositories the build and setrun read, the run's
  switches (LEVEL, CAPEFEAR, FINE_GAUGES), host, threads, FFLAGS and
  LFLAGS;
- what it cost: wall time;
- where the full output is, on the machine that ran it;
- per gauge: peak eta and its time, and the fraction of the record (and the
  time span) in which the gauge cell was dry.

It does not compute error measures against observations: which measures to
use is still open (§5.2).

``--backfill`` writes a record for a run made before this script existed.
The commits are then unknown, since the tree may have moved on; pass
``--commit`` if you know which surge-examples commit the run was made from,
and it is stored as asserted, not observed.
"""

import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RECORD_DIR = HERE / "validation" / "runs"

# Repositories whose state determines a run: the Fortran sources the
# executable is built from (geoclaw, amrclaw, riemann, clawutil) and the
# Python that writes the .data files (geoclaw, clawutil, pyclaw).
CLAW_REPOS = ["geoclaw", "amrclaw", "riemann", "clawutil", "pyclaw"]

SCHEMA = 1


def git_state(repo):
    """Commit, clean/dirty and a hash of the diff for one repository."""
    def git(*args):
        return subprocess.run(["git", "-C", str(repo), *args],
                              capture_output=True, text=True, check=True
                              ).stdout
    try:
        commit = git("rev-parse", "HEAD").strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return {"path": str(repo), "commit": None}
    diff = git("diff", "HEAD")
    return {"path": str(repo),
            "commit": commit,
            "dirty": bool(diff),
            "diff_sha256": (hashlib.sha256(diff.encode()).hexdigest()
                            if diff else None)}


def read_gauges(output_dir, dry_tolerance):
    """Peak eta, its time and dryness for every gauge in output_dir."""
    from clawpack.pyclaw.gauges import GaugeSolution

    ids = sorted(int(p.stem[5:]) for p in output_dir.glob("gauge*.txt"))
    gauges = {}
    for gid in ids:
        g = GaugeSolution(gid, path=str(output_dir))
        t = g.t / 3600.0                      # hours relative to landfall
        h, eta = g.q[0, :], g.q[-1, :]
        wet = h > dry_tolerance
        rec = {"x": float(g.location[0]), "y": float(g.location[1]),
               "n_samples": int(t.size),
               "t_start_h": round(float(t[0]), 3),
               "t_end_h": round(float(t[-1]), 3),
               "dry_fraction": round(float(1.0 - wet.mean()), 4)}
        if wet.any():
            i = int(np.argmax(np.where(wet, eta, -np.inf)))
            rec["peak_eta_m"] = round(float(eta[i]), 4)
            rec["peak_t_h"] = round(float(t[i]), 3)
        else:
            rec["peak_eta_m"] = None
            rec["peak_t_h"] = None
        if not wet.all():
            rec["dry_t_first_h"] = round(float(t[~wet][0]), 3)
            rec["dry_t_last_h"] = round(float(t[~wet][-1]), 3)
        gauges[str(gid)] = rec
    return gauges


def dry_tolerance(run_dir):
    """geo_data.dry_tolerance from the run's geoclaw.data."""
    for line in (run_dir / "geoclaw.data").read_text().splitlines():
        if "dry_tolerance" in line:
            return float(line.split()[0])
    raise RuntimeError("no dry_tolerance in %s" % (run_dir / "geoclaw.data"))


def build_record(run_dir, backfill=False, commit=None):
    run_dir = run_dir.resolve()
    timing = json.loads((run_dir / "timing.json").read_text())

    record = {"schema": SCHEMA,
              "example": HERE.name,
              "name": timing["name"],
              "level": timing["level"],
              "capefear": timing["capefear"],
              # Which gauges were forced to `level`; "" means none, and a
              # backfilled record from before this field existed has null.
              "fine_gauges": timing.get("fine_gauges"),
              # Parametric wind model; "" or null means setrun.py's default.
              "storm_model": timing.get("storm_model"),
              "host": timing["host"],
              "threads": timing["threads"],
              "fflags": timing.get("fflags"),
              "lflags": timing.get("lflags"),
              "wall_s": timing["wall_s"],
              "finished": timing.get("finished"),
              "output_path": str(run_dir / "_output")}

    if backfill:
        record["backfilled"] = True
        record["surge_examples"] = {"commit": commit,
                                    "commit_is": ("asserted" if commit
                                                  else "unknown")}
        record["clawpack"] = None
    else:
        # run_validation.sh captured these before the run started, so they
        # describe the build and setrun that produced the output, not the
        # tree as it is now.
        state = json.loads((run_dir / "source_state.json").read_text())
        record["surge_examples"] = state["surge_examples"]
        record["clawpack"] = state["clawpack"]

    record["gauges"] = read_gauges(run_dir / "_output",
                                   dry_tolerance(run_dir))
    return record


def source_state():
    """State of surge-examples and the Clawpack repositories, now."""
    claw = Path(os.environ["CLAW"])
    return {"surge_examples": git_state(HERE.parent),
            "clawpack": {name: git_state(claw / name)
                         for name in CLAW_REPOS}}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    parser.add_argument("run_dir", nargs="?", type=Path)
    parser.add_argument("--source-state", action="store_true",
                        help="print the source state as JSON and exit "
                             "(run_validation.sh calls this before a run)")
    parser.add_argument("--backfill", action="store_true")
    parser.add_argument("--commit", default=None)
    args = parser.parse_args()

    if args.source_state:
        json.dump(source_state(), sys.stdout, indent=2)
        print()
        return
    if args.run_dir is None:
        parser.error("RUNDIR is required")
    if args.commit and not args.backfill:
        parser.error("--commit is only for --backfill")

    record = build_record(args.run_dir, args.backfill, args.commit)
    date = (record["finished"] or
            datetime.datetime.now(datetime.timezone.utc).isoformat())[:10]
    RECORD_DIR.mkdir(parents=True, exist_ok=True)
    path = RECORD_DIR / ("%s_%s_%s.json" % (date, record["host"],
                                            record["name"]))
    if path.exists():
        sys.exit("%s exists; not overwriting a record" % path)
    path.write_text(json.dumps(record, indent=2) + "\n")
    print(path)


if __name__ == "__main__":
    main()
