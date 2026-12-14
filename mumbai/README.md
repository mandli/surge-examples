# Mumbai Storm Surge

> **Topography:** `setrun.py` uses `indian_ocean.nc` (or `indian_ocean.nc.tar.bz2`) from `$DATA_PATH/topography` when it exists. For the city it uses `mumbai_DEM.asc` (3.6 arc-second), since the original `mumbai.tt3` is not available. If these are not there, it builds stand-ins from NOAA's ETOPO 2022 (1 arc-minute for the ocean, 30 arc-second for the city) the first time it runs, and caches them in `$CLAW/geoclaw/scratch`. The city stand-in is much coarser than the DEM, so expect less detail in the surge near Mumbai.
