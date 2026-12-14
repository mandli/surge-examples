# Hurricane Isabel (2003)

> **Topography:** `setrun.py` uses `atlantic_1min.tt3` and the 3 arc-second `chesapeake.nc` from `$DATA_PATH/topography` when they exist. If they are not there, it builds stand-ins from NOAA's ETOPO 2022 (1 arc-minute for the Atlantic, 30 arc-second for the Chesapeake) the first time it runs, and caches them in `$CLAW/geoclaw/scratch`. The Chesapeake stand-in is ten times coarser than the original, so expect less detail in the surge inside the bay.
