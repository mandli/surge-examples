"""
Validation configuration for Hurricane Florence (2018).

Run with ``make validation``. This starts from the quick configuration in
``setrun.py`` and changes only what the validation needs; each change gives
its reason. See ``dev/design/validation_suite.md`` at the top of the
repository for what a validation example requires.
"""

import sys

from setrun import setrun as quick_setrun


def setrun(claw_pkg='geoclaw'):

    rundata = quick_setrun(claw_pkg)

    # Resolution. At the quick setting (2 levels, finest cell 7.5') the USGS
    # gauges in the Pamlico (7) and Trent (8) rivers sit in cells that are
    # land, so they record the bed elevation for the whole run. Convergence
    # study (validation_suite.md, Stage 1; 2026-12-14, 10 threads, ocean cap
    # below): peak at every gauge changes by <= 0.08 m from level 5 (finest
    # cell 0.31', 458 s) to level 6 (2.3", 68 min), against up to 1.5 m from
    # level 4 to 5. Level 5 is already finer than the 1' topography, so this
    # is convergence on that topography only.
    rundata.amrdata.amr_levels_max = 5

    # Keep the open ocean at level 4 or coarser. setrun.py's wave_tolerance
    # (0.5 m) is smaller than the inverse-barometer rise under the eye
    # (~0.6-0.7 m), and outside every region a cell may refine to
    # amr_levels_max, so the eye was carried at the finest level across deep
    # water. At level 6 that put ~800,000 cells in 5.5 km of water two days
    # before landfall, forcing a ~0.3 s time step on every level-6 grid. With
    # this cap, levels 5+ appear only in the coastal flag regions and gauge
    # boxes. Checked at level 5: wall time 716 s -> 458 s, gauge peaks
    # unchanged to within 0.05 m. Level 4 is where the open-coast gauges
    # (1, 3-6) have already converged.
    clawdata = rundata.clawdata
    rundata.regiondata.regions.append([1, 4, clawdata.t0, clawdata.tfinal,
                                       clawdata.lower[0], clawdata.upper[0],
                                       clawdata.lower[1], clawdata.upper[1]])

    return rundata


if __name__ == '__main__':
    rundata = setrun(*sys.argv[1:2])
    rundata.write()
