"""
Validation configuration for Hurricane Florence (2018).

Run with ``make validation``, or with ``run_validation.sh`` to record timing
and keep each run's data files with its output.  This starts from the quick
configuration in ``setrun.py`` and changes only what the validation needs;
each change gives its reason.  See ``dev/design/validation_suite.md`` at the
top of the repository for what a validation example requires.

Two switches, both read from the environment so that one tracked file covers
the whole study (``validation_suite.md`` §8.4):

  LEVEL=6      amr_levels_max.  The convergence study on the 1' topography
               (§8) settled on 5, but on CRM topography Wilmington was not
               converged from 5 to 6 (§8.1), so the level is still open and
               has to be swept.
  CAPEFEAR=1   Force the Cape Fear from its mouth to Wilmington to LEVEL.
               Run with 0 for the control: same gauges, same level, no river
               boxes, so the river refinement's effect is not confounded with
               the gauge moves (§8.4).
"""

import os
import sys

from clawpack.geoclaw import topotools

from setrun import setrun as quick_setrun

# EGM2008 -> NAVD88 at the eight Florence gauges (VDatum: 0.19-0.26 m).  The
# CRM files are left on EGM2008 as published and shifted here, so the datum
# conversion stays visible next to the reasoning for it (§8.1, §8.2).
EGM2008_TO_NAVD88 = 0.23


def crm_topo_files():
    """The CRM files built by ``get_topo.py`` (``make topo``)."""
    data_path = os.environ.get("DATA_PATH")
    if data_path is None:
        raise RuntimeError("DATA_PATH is not set; setrun.py needs it too.")
    topo_dir = os.path.join(data_path, "topography")
    paths = [os.path.join(topo_dir, "florence_crm_3sec.tt3")]
    paths += [os.path.join(topo_dir, "florence_crm_1sec_g%d.tt3" % n)
              for n in range(1, 9)]
    missing = [p for p in paths if not os.path.exists(p)]
    if missing:
        raise RuntimeError("missing %d CRM topography file(s), starting with "
                           "%s.  Run 'make topo' first."
                           % (len(missing), missing[0]))
    return paths


def setrun(claw_pkg='geoclaw'):

    rundata = quick_setrun(claw_pkg)
    clawdata = rundata.clawdata

    level = int(os.environ.get("LEVEL", 6))
    cape_fear = os.environ.get("CAPEFEAR", "1") == "1"

    # Resolution.  At the quick setting (2 levels, finest cell 7.5') the USGS
    # gauges in the Pamlico (7) and Trent (8) rivers sit in cells that are
    # land, so they record the bed elevation for the whole run.  On the 1'
    # topography every gauge peak changed by <= 0.08 m from level 5 to level 6
    # (§8), but level 5 there is already finer than the topography, so that
    # was convergence of the numerics on a fixed coastline.  On CRM
    # topography the river gauges moved again (§8.1), so this is swept rather
    # than fixed.
    rundata.amrdata.amr_levels_max = level

    # Topography.  The 1' file from setrun.py stays as the base: the domain
    # (85-65W, 25-40N) is far larger than the CRM window (79.2-75.3W,
    # 33.4-36.2N), so something has to cover the rest.  The two sources do not
    # share a datum - the 1' file has none stated and is treated as nominal
    # MSL, the CRM is EGM2008 shifted to NAVD88 - which leaves a step of up to
    # about 0.2 m at the CRM boundary.  That boundary is over 100 km from
    # every gauge and in deep water on the ocean side; revisit if the
    # validation domain is ever shrunk to the CRM window.
    for path in crm_topo_files():
        rundata.topo_data.topofiles.append(
            topotools.TopoFile(path, 3, z_shift=EGM2008_TO_NAVD88))

    # Keep the open ocean at level 4 or coarser.  setrun.py's wave_tolerance
    # (0.5 m) is smaller than the inverse-barometer rise under the eye
    # (~0.6-0.7 m), and outside every region a cell may refine to
    # amr_levels_max, so the eye was carried at the finest level across deep
    # water.  At level 6 that put ~800,000 cells in 5.5 km of water two days
    # before landfall, forcing a ~0.3 s time step on every level-6 grid.  With
    # this cap, levels 5+ appear only in the coastal flag regions and the
    # boxes below.  Checked at level 5: wall time 716 s -> 458 s, gauge peaks
    # unchanged to within 0.05 m.  Level 4 is where the open-coast gauges
    # (1, 3-6) have already converged.
    #
    # A region's effect is the max over all regions covering a cell, of their
    # minlevels and of their maxlevels (amrclaw flagregions2.f90), so this
    # domain-wide entry caps only where no other region asks for more: the
    # boxes below still reach `level`.
    regions = rundata.regiondata.regions
    regions.append([1, 4, clawdata.t0, clawdata.tfinal,
                    clawdata.lower[0], clawdata.upper[0],
                    clawdata.lower[1], clawdata.upper[1]])

    # Force the finest level in a 0.02 deg box at each gauge from one day
    # before landfall.  Without this a gauge sits at whatever level the
    # flagging happens to give it, which is how gauge 1 came to report land
    # for the first 24 h of the 1' run (§8.3).  Same boxes as the 2026-12-15
    # study so the peaks are comparable with §8.1.
    for gauge in rundata.gaugedata.gauges:
        x, y = gauge[1], gauge[2]
        regions.append([level, level, -86400.0, clawdata.tfinal,
                        x - 0.01, x + 0.01, y - 0.01, y + 0.01])

    # The Cape Fear, from the mouth to Wilmington, from 12 h before landfall.
    # Wilmington (gauge 2) was not converged on CRM topography: 0.79 m at
    # level 5 against 0.33 m at level 6, both far below the 1.51 m observed at
    # +16.6 h (§8.1).  The suspicion is that the river, 400-600 m wide near
    # the city, is choked at level 5 (0.31' is about 570 m) because only the
    # gauge box above is forced.  Boxes traced from the CRM channel: the lower
    # estuary is water between about 78.03W and 77.90W over 33.84-34.06N, and
    # above that the channel (z < -3 m) runs between 77.99W and 77.92W up to
    # Wilmington.
    if cape_fear:
        regions.append([level, level, -43200.0, clawdata.tfinal,
                        -78.03, -77.90, 33.84, 34.06])
        regions.append([level, level, -43200.0, clawdata.tfinal,
                        -77.99, -77.92, 34.06, 34.25])

    return rundata


if __name__ == '__main__':
    rundata = setrun(*sys.argv[1:2])
    rundata.write()
