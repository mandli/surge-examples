#!/usr/bin/env python

"""Screen parametric wind models against an example's domain.

    screen_storm_models.py [-e EXAMPLE_DIR] [--domain=x1,x2,y1,y2]
                           [--reuse] [MODEL ...]

EXAMPLE_DIR is a surge example directory holding a setrun.py and a built
xgeoclaw; it defaults to the current directory, so running this from inside
an example needs no arguments.  With no MODELs it screens all of them.

Changing the parametric model can wreck a run, silently: the first `cle_L6`
attempt reached eta = -327 m in its first simulated hour while the Holland
1980 run of the same configuration stayed within [-0.04, 0.73] m, with no
error message - just a run that looked slow.  Screening costs a minute and a
full run costs hours, so screen first.  See dev/design/validation_suite.md 8.9.

This reports two independent things and does not assume either causes the
other.  Boundary wind matters because an open boundary cannot sustain forced
flow across it.  Blow-up is reported separately: CLE fails this screen on a
domain where its boundary wind is 0, so for CLE the two are unrelated.

For each model this runs the quick configuration at one AMR level with every
region and flagregion removed, which costs seconds, and reports:

  boundary wind   the largest wind speed on any open-boundary cell over the
                  whole track.  Holland 1980 gives 0.0 on this domain.  More
                  than QUIET_WIND means the domain is too small for the model.
  forcing radius  how far from the eye the wind stays above QUIET_WIND, which
                  is how far the domain has to reach beyond the track.
  max |eta|       a crude blow-up check at this coarse resolution.  Passing it
                  does not promise the full-resolution run is stable.

The wind field is read from the aux array GeoClaw itself computed, so this
measures the model as implemented in the Fortran rather than a reimplementation
of it here.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from clawpack.pyclaw import Solution

MODELS = ["holland80", "holland2010", "willoughby", "cle"]

# Wind below this is treated as not forcing the boundary.  0.5 m/s of wind
# stress is about 4 orders of magnitude below the peak, and the Holland 1980
# runs that are known to behave give exactly 0.0 here.
QUIET_WIND = 2.0

WIND_INDEX = 4          # aux[4], aux[5] = wind u, v (surge.data wind_index 5)


def build_data(model, run_dir, example, domain=None):
    """Write .data files for *model* into *run_dir*, one level, no regions.

    *domain* is an optional [x1, x2, y1, y2] replacing setrun.py's, at the
    same level-1 resolution.  A forcing radius measured on a domain whose
    boundary is still being forced is truncated by that boundary, so sizing
    an enlarged domain needs a deliberately oversized one to measure on.
    """
    run_dir.mkdir(parents=True, exist_ok=True)
    here = os.getcwd()
    try:
        os.chdir(run_dir)                 # setrun writes its own files to cwd
        sys.path.insert(0, str(example))
        import setrun
        rundata = setrun.setrun()
        rundata.amrdata.amr_levels_max = 1
        rundata.regiondata.regions = []
        rundata.flagregiondata.flagregions = []
        rundata.surge_data.storm_subtype = model
        if domain is not None:
            c = rundata.clawdata
            dx = (c.upper[0] - c.lower[0]) / c.num_cells[0]
            dy = (c.upper[1] - c.lower[1]) / c.num_cells[1]
            c.lower = [domain[0], domain[2]]
            c.upper = [domain[1], domain[3]]
            c.num_cells = [max(1, int(round((domain[1]-domain[0]) / dx))),
                           max(1, int(round((domain[3]-domain[2]) / dy)))]
        rundata.write()
    finally:
        os.chdir(here)


def run(run_dir, exe):
    shutil.copy(exe, run_dir / exe.name)
    out = subprocess.run([str(run_dir / exe.name)], cwd=run_dir,
                         capture_output=True, text=True)
    return out.returncode


def domain_extent(run_dir):
    """[x1, x2, y1, y2] from the run's claw.data."""
    text = (run_dir / "claw.data").read_text()
    low = re.search(r"^(.*?)\s*=:\s*lower", text, re.M).group(1).split()
    high = re.search(r"^(.*?)\s*=:\s*upper", text, re.M).group(1).split()
    return [float(low[0]), float(high[0]), float(low[1]), float(high[1])]


def measure(run_dir):
    """Boundary wind, forcing radius and max |eta| over all frames.

    The executable is run directly rather than through runclaw.py, so it
    writes fort.* into its working directory and there is no _output below it.

    "Boundary" means the *domain* edge.  Even at one AMR level the domain is
    split into several grids, so a patch edge is usually an interior grid
    edge, which may sit right under the eye: taking patch edges reported
    45 m/s for Holland 1980, whose real boundary wind is 0.0.
    """
    x1, x2, y1, y2 = domain_extent(run_dir)
    frames = sorted(int(p.name[6:]) for p in run_dir.glob("fort.q*"))
    bwind = 0.0; emax = 0.0; radius = 0.0
    for fr in frames:
        sol = Solution(fr, path=str(run_dir), file_format='binary')
        cells = []                       # (x, y, speed) for the whole frame
        for st in sol.states:
            p = st.patch
            dx, dy = p.delta
            x = p.lower_global[0] + (np.arange(p.num_cells_global[0]) + .5) * dx
            y = p.lower_global[1] + (np.arange(p.num_cells_global[1]) + .5) * dy
            speed = np.hypot(st.aux[WIND_INDEX], st.aux[WIND_INDEX + 1])
            X, Y = np.meshgrid(x, y, indexing='ij')
            on_edge = ((X < x1 + dx) | (X > x2 - dx) |
                       (Y < y1 + dy) | (Y > y2 - dy))
            if on_edge.any():
                bwind = max(bwind, float(speed[on_edge].max()))
            cells.append((X, Y, speed))
            h = st.q[0]; wet = h > 1e-3
            if wet.any():
                emax = max(emax, float(np.abs(st.q[3][wet]).max()))
        # forcing radius: farthest cell above QUIET_WIND from the frame's eye
        peak = max(cells, key=lambda c: c[2].max())
        k = np.unravel_index(np.argmax(peak[2]), peak[2].shape)
        ex, ey = peak[0][k], peak[1][k]
        for X, Y, speed in cells:
            loud = speed > QUIET_WIND
            if loud.any():
                d = np.hypot((X - ex) * np.cos(np.radians(Y)), Y - ey) * 111.0
                radius = max(radius, float(d[loud].max()))
    return bwind, radius, emax, len(frames)


if __name__ == "__main__":
    skip = set()
    for i, a in enumerate(sys.argv):
        if a in ("-e", "--example"):
            skip.update({i, i + 1})
    args = [a for i, a in enumerate(sys.argv)
            if i > 0 and i not in skip and not a.startswith("-")]
    reuse = "--reuse" in sys.argv       # measure runs already in the scratch
    domain = None
    for a in sys.argv[1:]:
        if a.startswith("--domain="):
            domain = [float(v) for v in a.split("=", 1)[1].split(",")]
    tag = "" if domain is None else "_%g_%g_%g_%g" % tuple(domain)
    models = args or MODELS
    example = Path(os.environ.get("EXAMPLE_DIR", ".")).resolve()
    for i, a in enumerate(sys.argv):
        if a in ("-e", "--example"):
            example = Path(sys.argv[i + 1]).resolve()
        elif a.startswith("--example="):
            example = Path(a.split("=", 1)[1]).resolve()
    if not (example / "setrun.py").exists():
        sys.exit("No setrun.py in %s; give -e EXAMPLE_DIR." % example)
    exe = example / "xgeoclaw"
    if not exe.exists():
        sys.exit("No xgeoclaw in %s; run 'make .exe' there first." % example)
    scratch = (Path(os.environ.get("TMPDIR", "/tmp")) / "screen_storm_models"
               / example.name)

    import clawpack.geoclaw.data as gcdata
    known = set(gcdata.forcing_subtype_registry)

    print("%s: domain from setrun.py%s, one AMR level, no regions.  "
          "QUIET_WIND = %.1f m/s\n"
          % (example.name, "" if domain is None else " overridden", QUIET_WIND))
    reference = None
    print("%-14s %14s %14s %12s %s" % ("model", "boundary wind",
                                       "forcing radius", "max |eta|", "verdict"))
    for model in models:
        if model not in known:
            print("%-14s %s" % (model, "not a known subtype")); continue
        run_dir = scratch / (model + tag)
        if not (reuse and any(run_dir.glob("fort.q*"))):
            shutil.rmtree(run_dir, ignore_errors=True)
            build_data(model, run_dir, example, domain)
            rc = run(run_dir, exe)
            if rc != 0:
                print("%-14s %s" % (model, "xgeoclaw exited %d" % rc)); continue
        bwind, radius, emax, nframes = measure(run_dir)
        if reference is None:
            reference = bwind          # holland80: the model known to behave
        blew_up = emax > 10.0
        forced = bwind > max(2.0 * reference, QUIET_WIND)
        # A radius measured on a domain whose boundary is still being forced
        # is cut off by that boundary, so it is only a lower bound.
        mark = ">=" if forced else "  "
        print("%-14s %11.1f m/s %8s%5.0f km %9.1f m   %s"
              % (model, bwind, mark, radius, emax,
                 "BLEW UP" if blew_up else
                 "boundary forced" if forced else "usable on this domain"))
