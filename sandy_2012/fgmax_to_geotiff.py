#!/usr/bin/env python
"""Convert a GeoClaw fgmax grid (point_style 2) to GeoTIFF.

Run from the example directory after ``make output``::

    python fgmax_to_geotiff.py                       # one multi-band file
    python fgmax_to_geotiff.py --separate            # one file per band
    python fgmax_to_geotiff.py --vertical-datum NAVD88
    python fgmax_to_geotiff.py --initially-dry       # mask to land, for maps

The raster is north-up in EPSG:4326 (lon/lat), one pixel per fgmax point.
fgmax points are cell centers, so pixel edges are half a spacing outside the
outermost points (GeoTIFF "area" pixels).  Values are float32 with NaN as
nodata.

Bands (``--separate`` writes each to ``<stem>_<name>.tif``):

- ``h_max``             maximum water depth (m); 0 where never wet
- ``eta_max``           maximum water surface, h_max + B (m); NaN where never
                        wet
- ``depth_max_initially_dry`` h_max where B > sea_level, i.e. points that
                        were dry at the start of the run (m); NaN elsewhere
                        or where never wet.  What counts as initially dry
                        depends on sea_level and the topography's datum, and
                        includes structures such as piers that are in the
                        topography
- ``speed_max``         maximum speed (m/s); NaN where never wet.  Only when
                        the run saved speed (num_fgmax_val >= 2)
- ``time_h_max``        time of h_max (hours from t = 0); NaN where never wet
- ``arrival_time``      first time eta - sea_level > arrival_tol (hours)
- ``B``                 topography the maxima were computed on (m)
- ``level``             AMR level each value came from

With ``--initially-dry`` every band is NaN where B <= sea_level, so only
points that were dry at the start of the run (by the same definition as
``depth_max_initially_dry``) carry values; open water is transparent when
the raster is laid over a map.

NaN everywhere for a point the run never monitored (it was never covered at
min_level_check or finer).  eta_max uses the B column, which is the
topography on the level that set the value; it is valid because this run
has no moving topography (dtopo).
"""

import argparse
import datetime
import os
from pathlib import Path

import numpy as np

from clawpack.geoclaw import fgmax_tools
from clawpack.geoclaw.data import GeoClawData


def read_t0_reference(storm_file):
    """The date of simulation t = 0 from a GeoClaw-format storm file.

    Its second line is the time offset (landfall for this example).  Returns
    an ISO string, or None if the file is missing or the line is not a date.
    """
    try:
        with open(storm_file) as f:
            f.readline()
            line = f.readline().strip()
        return datetime.datetime.fromisoformat(line).isoformat()
    except (OSError, ValueError):
        return None


def grid_axes(fg):
    """1D cell-center axes and spacing from the fgmax grid definition.

    Taken from fgmax_grids.data (x1, x2, nx, ...) rather than the point
    coordinates in the output, then checked against those coordinates.
    """
    x = np.linspace(fg.x1, fg.x2, fg.nx)
    y = np.linspace(fg.y1, fg.y2, fg.ny)
    dx = (fg.x2 - fg.x1) / (fg.nx - 1)
    dy = (fg.y2 - fg.y1) / (fg.ny - 1)
    # fg.X/fg.Y come from the output file ('xy' indexing: [j, i]).
    if not (np.allclose(fg.X[0, :], x, atol=1e-3 * dx, rtol=0)
            and np.allclose(fg.Y[:, 0], y, atol=1e-3 * dy, rtol=0)):
        raise ValueError(
            "fgmax output points do not match the grid in fgmax_grids.data; "
            "was the output produced with a different setrun.py?")
    return x, y, dx, dy


def build_bands(fg, sea_level, dry_tolerance, initially_dry_only=False):
    """Return a list of (name, array[j, i], units, description).

    With *initially_dry_only*, every band is NaN where B <= sea_level (and
    where B is unset).
    """
    def filled(a):
        return np.ma.filled(np.ma.asarray(a, dtype=float), np.nan)

    h = filled(fg.h)
    B = filled(fg.B)
    wet = h > dry_tolerance          # NaN compares False, so unset is dry
    hours = 1.0 / 3600.0

    bands = [
        ("h_max", h, "m", "maximum water depth"),
        ("eta_max", np.where(wet, h + B, np.nan), "m",
         "maximum water surface elevation (h_max + B)"),
        ("depth_max_initially_dry",
         np.where(wet & (B > sea_level), h, np.nan), "m",
         "maximum water depth where B > sea_level (dry at the start)"),
    ]
    if fg.s is not None:
        bands.append(("speed_max", np.where(wet, filled(fg.s), np.nan),
                      "m/s", "maximum speed"))
    bands += [
        ("time_h_max", np.where(wet, filled(fg.h_time) * hours, np.nan),
         "hours", "time of h_max, hours from simulation t = 0"),
        ("arrival_time", filled(fg.arrival_time) * hours, "hours",
         "first time eta - sea_level > arrival_tol, hours from t = 0"),
        ("B", B, "m", "topography on the level that set the maxima"),
        ("level", np.where(np.isnan(h), np.nan,
                           np.asarray(fg.level, dtype=float)),
         "1", "AMR level the values came from"),
    ]
    if initially_dry_only:
        keep = B > sea_level         # NaN compares False
        bands = [(name, np.where(keep, data, np.nan), units,
                  description + "; only where B > sea_level")
                 for name, data, units, description in bands]
    return bands


def write_geotiff(path, bands, x, y, dx, dy, tags):
    """Write *bands* (arrays indexed [j, i], y increasing) north-up."""
    import rasterio
    from rasterio.transform import from_origin

    transform = from_origin(x[0] - dx / 2, y[-1] + dy / 2, dx, dy)
    profile = dict(driver="GTiff", width=x.size, height=y.size,
                   count=len(bands), dtype="float32", crs="EPSG:4326",
                   transform=transform, nodata=np.nan, compress="deflate",
                   predictor=3)
    with rasterio.open(path, "w", **profile) as dst:
        dst.update_tags(**tags)
        for k, (name, data, units, description) in enumerate(bands, 1):
            # Row 0 of a GeoTIFF is the north edge; fgmax rows go south to
            # north.
            dst.write(np.flipud(data).astype("float32"), k)
            dst.set_band_description(k, name)
            dst.update_tags(k, units=units, description=description)
    print(f"Wrote {path}  ({len(bands)} band(s): "
          f"{', '.join(b[0] for b in bands)})")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--outdir", default="_output",
                        help="GeoClaw output directory (default: _output)")
    parser.add_argument("--fgno", type=int, default=1,
                        help="fgmax grid number (default: 1)")
    parser.add_argument("--output", default=None,
                        help="output file (default: <outdir>/fgmax####.tif)")
    parser.add_argument("--separate", action="store_true",
                        help="write one single-band file per variable")
    parser.add_argument("--vertical-datum", default="unknown",
                        help="vertical datum of the topography, recorded in "
                             "the file's tags (e.g. NAVD88)")
    parser.add_argument("--storm-file", default="sandy.storm",
                        help="GeoClaw storm file giving the date of t = 0")
    parser.add_argument("--initially-dry", action="store_true",
                        help="set every band to NaN where B <= sea_level, "
                             "keeping only points dry at the start")
    args = parser.parse_args(argv)

    outdir = Path(args.outdir)
    fg = fgmax_tools.FGmaxGrid()
    fg.read_fgmax_grids_data(args.fgno,
                             data_file=str(outdir / "fgmax_grids.data"))
    if fg.point_style != 2:
        raise SystemExit(f"fgmax grid {args.fgno} has point_style "
                         f"{fg.point_style}; only 2 (uniform grid) maps to a "
                         f"raster")
    fg.read_output(outdir=str(outdir), indexing="xy")

    geo = GeoClawData()
    geo.read(str(outdir / "geoclaw.data"), force=True)

    x, y, dx, dy = grid_axes(fg)
    bands = build_bands(fg, geo.sea_level, geo.dry_tolerance,
                        initially_dry_only=args.initially_dry)

    t0 = read_t0_reference(args.storm_file)
    tags = {
        "source": f"GeoClaw fgmax grid {args.fgno} from "
                  f"{os.path.abspath(outdir)}",
        "vertical_datum": args.vertical_datum,
        "sea_level_m": repr(geo.sea_level),
        "dry_tolerance_m": repr(geo.dry_tolerance),
        "time_zero": t0 if t0 is not None else "unknown",
        "tstart_max_s": repr(fg.tstart_max),
        "tend_max_s": repr(fg.tend_max),
        "min_level_check": repr(fg.min_level_check),
        "arrival_tol_m": repr(fg.arrival_tol),
        "mask": "B > sea_level" if args.initially_dry else "none",
        "pixel_registration": "fgmax points are pixel centers",
        "created": datetime.datetime.now(datetime.timezone.utc)
                   .isoformat(timespec="seconds"),
    }

    output = Path(args.output) if args.output else \
        outdir / f"fgmax{args.fgno:04d}.tif"
    if args.separate:
        for band in bands:
            write_geotiff(output.with_name(f"{output.stem}_{band[0]}.tif"),
                          [band], x, y, dx, dy, tags)
    else:
        write_geotiff(output, bands, x, y, dx, dy, tags)


if __name__ == "__main__":
    main()
