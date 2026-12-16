#!/usr/bin/env python

"""Build the Florence validation topography from the NCEI 2023 Coastal Relief
Model.

The quick configuration in ``setrun.py`` runs on ``atlantic_1min.tt3``.  At 1'
(about 1.85 km) the Cape Fear is a wide, coarse channel, the Trent averages to
land, and the Hatteras and Oregon Inlet harbours do not exist, so a validation
run cannot resolve the gauges no matter how many AMR levels it is given.  See
``dev/design/validation_suite.md`` section 8.1.

This writes, from volume 2 of the 2023 CRM (1", seamless, covering 83-68W and
32-39N):

  florence_crm_3sec.tt3        79.2-75.3W, 33.4-36.2N, 3" block averages
  florence_crm_1sec_g<N>.tt3   0.1 deg square at each gauge, native 1"
  florence_crm.provenance.txt  source, URL, checksum, extents, datum

Block averages, not subsampling: GeoClaw's own ``coarsen`` topofile attribute
keeps every third point (topo_module.f90), which aliases 1" bathymetry.  A
block mean is the right coarsening for a cell-registered DEM and is exact for
any field linear over the block.

**Vertical datum.** The CRM is on EGM2008 and these files keep it.  EGM2008
zero is 0.19-0.26 m above NAVD88 at the eight Florence gauges (VDatum), so
each of these files needs ``z_shift = 0.23`` in setrun to be read as NAVD88,
which is the datum the gauge comparisons use.  The shift is left to setrun
rather than baked in here so that the files stay as published and the datum
choice stays visible where its justification is written down.

Run with ``make topo``; ``--self-test`` checks the coarsening and the file
round trip without needing the CRM.
"""

import argparse
import ast
import hashlib
import os
import re
import sys
import textwrap
from pathlib import Path

import numpy as np

# Volume 2 of the 2023 CRM, from the NCEI THREDDS server.  1.6 GB.  The
# catalog is at
# https://www.ngdc.noaa.gov/thredds/catalog/crm/cudem/catalog.xml and the
# collection's metadata at
# https://www.ngdc.noaa.gov/mgg/coastal/crm.html
CRM_FILE = "crm_vol2_2023.nc"
CRM_URL = "https://www.ngdc.noaa.gov/thredds/fileServer/crm/cudem/" + CRM_FILE

# Working extent, from validation_suite.md 8.1: the North Carolina coast from
# below Cape Fear to above Oregon Inlet, covering all eight gauges with room
# for the surge to propagate up the Pamlico and Neuse.  Chosen on the CRM's 1"
# lattice so that 3" blocks tile it exactly (checked below).
EXTENT = (-79.2, -75.3, 33.4, 36.2)

# 1" -> 3".  Level 6 cells are 2.3", so 3" is the coarsest source that level 6
# can still resolve; the 1" patches cover the channels where it cannot.
COARSEN = 3

# Side of the native-resolution patch cut around each gauge, in degrees.  0.1
# deg is about 9 km, wide enough to carry the channel the gauge sits on.
PATCH_SIZE = 0.1

# EGM2008 -> NAVD88 at these gauges (VDatum).  Documented here, applied in
# setrun.py; see the module docstring.
Z_SHIFT = 0.23

# Bathymetry is good to decimetres at best, so 1 cm in the file is already
# below the data.  Keeps the 3" file near 97 MB instead of 250 MB.
Z_FORMAT = "%.2f"

NO_DATA = -99999.0

# The CRM is seamless offshore but its land coverage stops beyond the coastal
# flood zone, so a window reaching far inland can contain NoData.  For this
# extent that is one 0.2 deg tile in the far north-west corner (79.2-79.0W,
# 36.0-36.2N), 182 km from the nearest gauge and ringed by ground 90-224 m
# above the datum, which no surge can reach.  GeoClaw wants a complete
# rectangle, and both ways of cropping that corner out would discard real
# coastline (a west edge at 79.0W clips the coast south of Springmaid near
# Winyah Bay; a north edge at 36.0N truncates upper Albemarle Sound), so such
# a hole is filled with dry land instead.  The guards below keep that
# defensible: a hole may be filled only if it is small and every cell
# bordering it is well above the datum.  Anything else is a hole somewhere
# that matters, and the extent should be changed instead.
MAX_FILL_FRACTION = 0.01   # of the window
MIN_FILL_ELEVATION = 10.0  # m; a hole touching lower ground is not filled


def gauge_positions(setrun_path):
    """Return {gaugeno: (x, y)} parsed out of setrun.py.

    Parsed rather than imported because ``setrun.setrun()`` reads the 1'
    topography and builds the ruled-rectangle flagregions, which takes about a
    minute and needs a file this script may be run before fetching.  Parsed
    rather than copied so that the patches cannot drift away from the gauges
    they are cut for.
    """
    tree = ast.parse(Path(setrun_path).read_text())
    gauges = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        # rundata.gaugedata.gauges.append([gaugeno, x, y, t1, t2])
        if not (isinstance(func, ast.Attribute) and func.attr == "append"
                and isinstance(func.value, ast.Attribute)
                and func.value.attr == "gauges"):
            continue
        if len(node.args) != 1 or not isinstance(node.args[0], ast.List):
            continue
        entry = node.args[0].elts
        try:
            number = ast.literal_eval(entry[0])
            x = ast.literal_eval(entry[1])
            y = ast.literal_eval(entry[2])
        except ValueError:
            # t1/t2 are expressions, but the first three must be literals
            continue
        gauges[number] = (x, y)
    if not gauges:
        raise RuntimeError("found no gauges in %s; has the "
                           "rundata.gaugedata.gauges.append form changed?"
                           % setrun_path)
    return dict(sorted(gauges.items()))


def block_average(Z, factor):
    """Mean over non-overlapping factor x factor blocks.

    *Z* is a masked array whose dimensions are both divisible by *factor*.  A
    block is masked only where every point in it is.
    """
    ny, nx = Z.shape
    if ny % factor or nx % factor:
        raise ValueError("shape %s is not divisible by %d" % ((ny, nx), factor))
    blocks = Z.reshape(ny // factor, factor, nx // factor, factor)
    return blocks.mean(axis=(1, 3))


def edge_index(coord, origin):
    """Index of the 1" cell *edge* at *coord*, counting from *origin*.

    Used for the crop window.  A crop boundary falls on a cell edge, where the
    two neighbouring centres are equidistant, so rounding to the nearest
    centre picks between them on floating-point noise: (-75.3 + 83) * 3600 is
    27719.999999999985, which rounds down and leaves the window one cell short
    of tiling into 3" blocks.  Rounding the edge is exact for any boundary on
    the lattice.
    """
    return int(np.rint((coord - origin) * 3600.0))


def fill_dry_gaps(Z, label):
    """Fill NoData with dry land, or raise if the hole is not safely inland.

    Returns ``(Z, report)``; *report* is None when there was nothing to fill.
    """
    mask = np.ma.getmaskarray(Z)
    if not mask.any():
        return Z, None

    fraction = mask.sum() / mask.size
    if fraction > MAX_FILL_FRACTION:
        raise ValueError("%s: %.2f%% of the window has no data, more than the "
                         "%.2f%% this will fill.  Change EXTENT to stay "
                         "inside the volume's coverage."
                         % (label, 100 * fraction, 100 * MAX_FILL_FRACTION))

    # Valid cells orthogonally adjacent to a hole.
    adjacent = np.zeros_like(mask)
    adjacent[1:, :] |= mask[:-1, :]
    adjacent[:-1, :] |= mask[1:, :]
    adjacent[:, 1:] |= mask[:, :-1]
    adjacent[:, :-1] |= mask[:, 1:]
    border = np.asarray(Z)[adjacent & ~mask]
    if border.size == 0:
        raise ValueError("%s: the whole window has no data" % label)
    if border.min() < MIN_FILL_ELEVATION:
        raise ValueError("%s: a hole borders ground at %.1f m, below the "
                         "%.1f m needed to call it dry land.  It may touch "
                         "water, so it is not filled; change EXTENT instead."
                         % (label, border.min(), MIN_FILL_ELEVATION))

    value = float(np.median(border))
    report = ("filled %d of %d cells (%.3f%%) with %.1f m, the median of the "
              "%d cells bordering them (%.1f to %.1f m)"
              % (mask.sum(), mask.size, 100 * fraction, value, border.size,
                 border.min(), border.max()))
    print("  %s: %s" % (label, report))
    return np.ma.masked_array(np.where(mask, value, np.asarray(Z)),
                              mask=False), report


def cell_index(coord, origin, count=None):
    """Index of the 1" cell whose *centre* is nearest *coord*.

    The CRM is cell registered (node_offset = 1): the value with index i sits
    at origin + (i + 1/2)/3600.
    """
    index = int(np.rint((coord - origin) * 3600.0 - 0.5))
    if count is not None:
        index = min(max(index, 0), count - 1)
    return index


def centres(origin, start, n):
    """Cell centres of *n* 1" cells starting at index *start*."""
    return origin + (start + np.arange(n) + 0.5) / 3600.0


def write_topo(path, x, y, Z, verbose=True):
    """Write a topo_type 3 file and read it back to check it."""
    from clawpack.geoclaw import topotools

    topo = topotools.Topography()
    topo.set_xyZ(x, y, Z)
    topo.write(str(path), topo_type=3, Z_format=Z_FORMAT,
               no_data_value=NO_DATA, fill_value=NO_DATA)

    check = topotools.Topography(path=str(path), topo_type=3)
    check.read()
    if check.Z.shape != Z.shape:
        raise RuntimeError("%s: wrote %s, read back %s"
                           % (path, Z.shape, check.Z.shape))
    worst = np.nanmax(np.abs(np.ma.filled(check.Z, np.nan)
                             - np.ma.filled(Z, np.nan)))
    # Rounding to N decimals can move a value by half of the last digit, and
    # a value landing exactly on that bound comes back a fraction of an ulp
    # over it, so allow a hair more than half.
    digits = int(re.search(r"%\.(\d+)f", Z_FORMAT).group(1))
    tolerance = 0.5 * 10 ** -digits * (1.0 + 1e-6)
    if not worst <= tolerance:
        raise RuntimeError("%s: round trip differs by %g m, more than the "
                           "%g m the %s format allows"
                           % (path, worst, tolerance, Z_FORMAT))
    if verbose:
        print("  %s  %d x %d  %.4f-%.4f E  %.4f-%.4f N  "
              "z %.1f to %.1f m (EGM2008)"
              % (Path(path).name, Z.shape[1], Z.shape[0], x[0], x[-1],
                 y[0], y[-1], Z.min(), Z.max()))
    return worst


def fetch(path, force=False):
    """Download the CRM volume if it is not already here."""
    import clawpack.clawutil.data as clawdata

    if path.exists() and not force:
        print("Using existing %s (%.1f GB)"
              % (path, path.stat().st_size / 1024 ** 3))
        return
    print("Fetching %s\n     ->  %s\n  (1.6 GB; this takes a while)"
          % (CRM_URL, path))
    path.parent.mkdir(parents=True, exist_ok=True)
    clawdata.get_remote_file(CRM_URL, output_dir=str(path.parent),
                             file_name=path.name, force=force, verbose=True)


def checksum(path, blocks=64, block_size=1 << 20):
    """SHA-256 over evenly spaced blocks, enough to tell volumes apart.

    Hashing 1.6 GB in full costs minutes for a provenance line; this samples
    *blocks* megabyte-sized pieces plus the file size.
    """
    size = path.stat().st_size
    digest = hashlib.sha256(str(size).encode())
    with open(path, "rb") as file:
        for offset in np.linspace(0, max(size - block_size, 0), blocks):
            file.seek(int(offset))
            digest.update(file.read(block_size))
    return digest.hexdigest()


def build(crm_path, output_dir, setrun_path, chunk_rows=3000, verbose=True):
    """Crop, coarsen and cut the patches."""
    import netCDF4

    gauges = gauge_positions(setrun_path)
    print("Gauges from %s: %s" % (setrun_path, ", ".join(str(g) for g in gauges)))

    dataset = netCDF4.Dataset(str(crm_path))
    lon, lat = dataset["lon"], dataset["lat"]
    x_origin = float(np.rint((lon[0] - 0.5 / 3600.0) * 3600.0)) / 3600.0
    y_origin = float(np.rint((lat[0] - 0.5 / 3600.0) * 3600.0)) / 3600.0
    print("CRM %s: %d x %d at 1\", %.1f-%.1f E, %.1f-%.1f N, %s"
          % (crm_path.name, lon.size, lat.size, x_origin,
             x_origin + lon.size / 3600.0, y_origin,
             y_origin + lat.size / 3600.0,
             getattr(dataset["z"], "vert_crs_name", "datum not stated")))

    x1, x2, y1, y2 = EXTENT
    i0, i1 = edge_index(x1, x_origin), edge_index(x2, x_origin)
    j0, j1 = edge_index(y1, y_origin), edge_index(y2, y_origin)
    if not (0 <= i0 < i1 <= lon.size and 0 <= j0 < j1 <= lat.size):
        raise ValueError("extent %s is not inside the CRM volume" % (EXTENT,))
    # The block means are only the means of whole 3" cells of the published
    # grid if the window starts on a multiple of COARSEN and tiles exactly.
    for name, start, count in (("x", i0, i1 - i0), ("y", j0, j1 - j0)):
        if start % COARSEN or count % COARSEN:
            raise ValueError("%s window [%d, %d) does not tile into %d\" "
                             "blocks aligned with the file"
                             % (name, start, start + count, COARSEN))

    nx, ny = (i1 - i0) // COARSEN, (j1 - j0) // COARSEN
    print("Cropping to %.2f-%.2f E, %.2f-%.2f N and averaging 1\" -> %d\": "
          "%d x %d -> %d x %d" % (x1, x2, y1, y2, COARSEN, i1 - i0, j1 - j0,
                                  nx, ny))

    chunk_rows -= chunk_rows % COARSEN
    coarse = np.ma.masked_all((ny, nx), dtype=np.float64)
    for start in range(j0, j1, chunk_rows):
        stop = min(start + chunk_rows, j1)
        chunk = dataset["z"][start:stop, i0:i1]
        coarse[(start - j0) // COARSEN:(stop - j0) // COARSEN, :] = \
            block_average(np.ma.masked_invalid(chunk), COARSEN)
        if verbose:
            print("  rows %d-%d of %d" % (stop - j0, j1 - j0, j1 - j0),
                  end="\r", flush=True)
    if verbose:
        print(" " * 40, end="\r")

    # Centre of each 3" block, which is the centre of its middle 1" cell.
    x = x_origin + (i0 + COARSEN * (np.arange(nx) + 0.5)) / 3600.0
    y = y_origin + (j0 + COARSEN * (np.arange(ny) + 0.5)) / 3600.0

    coarse, fill_report = fill_dry_gaps(coarse, "florence_crm_3sec.tt3")

    output_dir.mkdir(parents=True, exist_ok=True)
    written = [("florence_crm_3sec.tt3", (x[0], x[-1], y[0], y[-1]),
                (nx, ny), COARSEN)]
    write_topo(output_dir / written[0][0], x, y, coarse)

    half = int(np.rint(PATCH_SIZE * 3600.0)) // 2
    for number, (gx, gy) in gauges.items():
        ci = cell_index(gx, x_origin, lon.size)
        cj = cell_index(gy, y_origin, lat.size)
        pi0, pi1 = max(ci - half, 0), min(ci + half + 1, lon.size)
        pj0, pj1 = max(cj - half, 0), min(cj + half + 1, lat.size)
        patch = np.ma.masked_invalid(dataset["z"][pj0:pj1, pi0:pi1])
        if np.ma.getmaskarray(patch).any():
            raise ValueError("gauge %d: %d of %d cells in its 1\" patch have "
                             "no data; the CRM does not cover it"
                             % (number, np.ma.getmaskarray(patch).sum(),
                                patch.size))
        px = centres(x_origin, pi0, pi1 - pi0)
        py = centres(y_origin, pj0, pj1 - pj0)
        name = "florence_crm_1sec_g%d.tt3" % number
        write_topo(output_dir / name, px, py, patch)
        written.append((name, (px[0], px[-1], py[0], py[-1]),
                        (pi1 - pi0, pj1 - pj0), 1))
        bed = patch[cj - pj0, ci - pi0]
        print("    gauge %d at %.4f, %.4f: bed %.2f m EGM2008, "
              "%.2f m NAVD88" % (number, gx, gy, bed, bed + Z_SHIFT))

    dataset.close()
    write_provenance(output_dir, crm_path, written, gauges, fill_report)
    return written


def write_provenance(output_dir, crm_path, written, gauges, fill_report=None):
    """Record where these files came from, since the files are not tracked."""
    path = output_dir / "florence_crm.provenance.txt"
    lines = [
        "Florence validation topography, built by surge-examples/"
        "florence_2018/get_topo.py",
        "",
        "Source:    %s" % CRM_URL,
        "Local:     %s" % crm_path,
        "Size:      %d bytes" % crm_path.stat().st_size,
        "Sampled SHA-256 (see get_topo.checksum): %s" % checksum(crm_path),
        "",
        "Vertical datum: EGM2008, as published.  setrun must apply",
        "z_shift = %.2f to read these as NAVD88 (VDatum, at these gauges)."
        % Z_SHIFT,
        "Horizontal: WGS84, cell registered; the values below are cell centres.",
        "",
        "Files:",
    ]
    for name, extent, shape, step in written:
        lines.append("  %-28s %5d x %-5d %d\"  %.4f-%.4f E  %.4f-%.4f N"
                     % (name, shape[0], shape[1], step, extent[0], extent[1],
                        extent[2], extent[3]))
    if fill_report:
        lines += ["", "NoData: " + fill_report, "  (see fill_dry_gaps in "
                  "get_topo.py for why this is safe here)"]
    lines += ["", "Gauge positions used for the patches (from setrun.py):"]
    for number, (gx, gy) in gauges.items():
        lines.append("  %d  %9.4f  %8.4f" % (number, gx, gy))
    path.write_text("\n".join(lines) + "\n")
    print("Wrote %s" % path)


def self_test():
    """Analytic checks on the coarsening, indexing and file round trip."""
    import tempfile

    failures = []

    def check(name, condition, detail=""):
        print("  %-52s %s" % (name, "ok" if condition else "FAILED " + detail))
        if not condition:
            failures.append(name)

    # A block mean of a field linear in x and y equals the field at the block
    # centre, exactly.  This is the property that makes block averaging the
    # right coarsening here, and it catches an off-by-one in the centres.
    n = 36
    i = np.arange(n)
    Z = np.ma.masked_array(3.0 * i[None, :] - 2.0 * i[:, None] + 7.0)
    coarse = block_average(Z, 3)
    centre = np.arange(n // 3) * 3 + 1.0
    exact = 3.0 * centre[None, :] - 2.0 * centre[:, None] + 7.0
    check("block mean of a linear field is its centre value",
          np.allclose(coarse, exact), "max %g" % np.abs(coarse - exact).max())

    # Coarsening conserves the mean when nothing is masked.
    check("block mean conserves the field mean",
          np.isclose(coarse.mean(), Z.mean()),
          "%g vs %g" % (coarse.mean(), Z.mean()))

    # A block is masked only when all of it is.
    Z2 = np.ma.masked_array(np.ones((6, 6)), mask=np.zeros((6, 6), bool))
    Z2[0, 0] = np.ma.masked                      # one corner of block (0,0)
    Z2[3:6, 3:6] = np.ma.masked                  # all of block (1,1)
    out = block_average(Z2, 3)
    check("partly masked block keeps the mean of the rest",
          out[0, 0] is not np.ma.masked and np.isclose(out[0, 0], 1.0))
    check("fully masked block stays masked", out.mask[1, 1])

    # Cell-registered indexing: the CRM's first value sits half a cell inside
    # the stated corner, so asking for the corner must give index 0.
    check("cell index of the grid corner is 0", cell_index(-83.0, -83.0) == 0)
    check("cell index of a centre is exact",
          cell_index(-83.0 + 1.5 / 3600.0, -83.0) == 1)
    check("edge index is exact on a lattice boundary",
          edge_index(-75.3, -83.0) == 27720 and edge_index(36.2, 32.0) == 15120)
    check("EXTENT tiles into %d\" blocks" % COARSEN,
          all(edge_index(c, o) % COARSEN == 0
              for c, o in zip(EXTENT, (-83.0, -83.0, 32.0, 32.0))))

    # Writing and reading must not move the grid or change the values by more
    # than the output format allows.
    x = -79.2 + (np.arange(8) + 0.5) * 3 / 3600.0
    y = 33.4 + (np.arange(5) + 0.5) * 3 / 3600.0
    Z3 = np.ma.masked_array(np.outer(np.sin(y * 10), np.cos(x * 10)) * 100.0)
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "round_trip.tt3"
        worst = write_topo(path, x, y, Z3, verbose=False)
        from clawpack.geoclaw import topotools
        back = topotools.Topography(path=str(path), topo_type=3)
        back.read()
        allowed = 0.5 * 10 ** -int(re.search(r"%\.(\d+)f", Z_FORMAT).group(1))
        check("round trip keeps the values", worst <= allowed * (1 + 1e-6),
              "%g m, over the %g m %s allows" % (worst, allowed, Z_FORMAT))
        check("round trip keeps the grid",
              np.allclose(back.x, x) and np.allclose(back.y, y))

    # Gap filling must fill an inland hole and refuse everything else.
    Z4 = np.ma.masked_array(np.full((100, 100), 150.0))
    Z4[0:5, 0:5] = np.ma.masked
    filled, report = fill_dry_gaps(Z4, "inland hole")
    check("inland hole is filled with the border value",
          not np.ma.getmaskarray(filled).any()
          and np.allclose(filled[0:5, 0:5], 150.0))
    check("nothing to fill reports nothing",
          fill_dry_gaps(np.ma.masked_array(np.ones((4, 4))), "none")[1] is None)

    Z5 = np.ma.masked_array(np.full((100, 100), 150.0))
    Z5[0:5, 0:5] = np.ma.masked
    Z5[5, 5] = -3.0                      # water touching the hole diagonally
    Z5[5, 0:5] = -3.0                    # and orthogonally
    try:
        fill_dry_gaps(Z5, "hole on water")
        check("hole bordering water is refused", False, "it was filled")
    except ValueError:
        check("hole bordering water is refused", True)

    Z6 = np.ma.masked_array(np.full((100, 100), 150.0))
    Z6[0:50, 0:50] = np.ma.masked        # 25% of the window
    try:
        fill_dry_gaps(Z6, "big hole")
        check("hole larger than the limit is refused", False, "it was filled")
    except ValueError:
        check("hole larger than the limit is refused", True)

    # The gauge parser must find every gauge in the real setrun.py.
    setrun_path = Path(__file__).parent / "setrun.py"
    if setrun_path.exists():
        gauges = gauge_positions(setrun_path)
        check("setrun.py parses to 8 gauges", len(gauges) == 8,
              "got %d" % len(gauges))
        check("gauges lie inside EXTENT",
              all(EXTENT[0] < gx < EXTENT[1] and EXTENT[2] < gy < EXTENT[3]
                  for gx, gy in gauges.values()))

    print("\n%s" % ("All checks passed."
                    if not failures else
                    "%d FAILED: %s" % (len(failures), ", ".join(failures))))
    return len(failures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-o", "--output-dir", default=None,
                        help="where to write the .tt3 files "
                             "(default $DATA_PATH/topography)")
    parser.add_argument("-c", "--crm", default=None,
                        help="path to %s (default "
                             "$DATA_PATH/topography/coastal_relief_model_2023)"
                             % CRM_FILE)
    parser.add_argument("-f", "--force", action="store_true",
                        help="download again even if the volume is here")
    parser.add_argument("--self-test", action="store_true",
                        help="check the coarsening and file round trip, "
                             "then exit; does not need the CRM")
    args = parser.parse_args()

    if args.self_test:
        sys.exit(min(self_test(), 1))

    data_path = os.environ.get("DATA_PATH")
    if data_path is None and (args.output_dir is None or args.crm is None):
        sys.exit("DATA_PATH is not set; give --crm and --output-dir, or set it "
                 "as setrun.py expects.")
    topo_dir = Path(data_path) / "topography" if data_path else None
    crm_path = (Path(args.crm) if args.crm
                else topo_dir / "coastal_relief_model_2023" / CRM_FILE)
    output_dir = Path(args.output_dir) if args.output_dir else topo_dir

    fetch(crm_path, force=args.force)
    build(crm_path, output_dir, Path(__file__).parent / "setrun.py")
    print(textwrap.fill(
        "Done.  These files are on EGM2008; setrun must apply z_shift = %.2f "
        "to each to read them as NAVD88." % Z_SHIFT, 79))
