# Tropical Storm Karen (2013)

> **Topography:** `gulf_caribbean.tt3` is downloaded from the Clawpack site, and `NewOrleans_3s.tt3` (3 arc-second) is used from `$DATA_PATH/topography` when it exists. If it is not there, `setrun.py` builds a stand-in from NOAA's ETOPO 2022 (30 arc-second) the first time it runs, and caches it in `$CLAW/geoclaw/scratch`. The stand-in is ten times coarser than the 3 arc-second grid, so expect less detail in the surge near New Orleans.
