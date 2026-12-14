# Example of Storm Surge from Hurricane Florence

This example provides the data and Python code to run a simulation of Hurricane Florence along the coast of North and South Carolina. Florence made landfall near Wrightsville Beach, NC on Sept. 14, 2018 as a Category 1 storm. 

Executing `$ make all` will compile the Fortran code, run the simulation, and plot the results. 

## Topography

atlantic_2min.tt3 - Covers Atlantic Seaboard LL = (-92.0,13.0), UR = (-45.0,45.0)

Topography file is hosted in ../bathy/get_bathy.py. Alternatively, download the topography file at https://www.dropbox.com/s/jkww7jm78azswk5/atlantic_1min.tt3.tar.bz2?dl=0 

## Storm Data

Storm data file automatically downloads from https://ftp.nhc.noaa.gov/atcf/archive/ to `$CLAW/geoclaw/scratch`.

## Gauges

The functions `fetch_noaa_tide_data()` and `fetch_usgs_gauge_data()` from `clawpack.geoclaw.util` fetch data for gauges 1-6 from NOAA CO-OPS (https://tidesandcurrents.noaa.gov/map/) and for gauges 7-8 from the USGS Water Data API (https://api.waterdata.usgs.gov/), respectively. Gauge data will download to `$CLAW/geoclaw/scratch`. All data points lie between the time period 9/12/2018 - 9/16/2018. 

`fetch_usgs_gauge_data()` was added to GeoClaw after v5.15.0 (clawpack/geoclaw#805). With an older GeoClaw the example still plots, but gauges 7 and 8 show the model only.

### Vertical datums, and shifting gauge 7 to NAVD88

Observations and model must be compared on the same vertical datum. NOAA data (gauges 1-6) are requested relative to NAVD88, and gauge 8 (Trent River, USGS parameter 62620, "water surface elevation above NAVD 1988") is already relative to NAVD88.

Gauge 7 (Pamlico River, USGS parameter 00065) is different: it reports *gage height*, measured above the gage's own local datum. Plotted as is, it would sit about 0.3 m too high. `fetch_usgs_gauge_data()` does not shift values. It warns when a series is not on the requested datum (`datum='NAVD88'` by default) and quotes the gage altitude from the USGS site record, here -1.0 ft NAVD88, surveyed by levelling to 0.1 ft.

`setplot.py` applies that shift explicitly:

    NAVD88 elevation = gage height + (-1.0 ft) = gage height - 0.3048 m

It records the shift in `gage_datum_to_navd88`, suppresses the warning only for the station it has shifted, and prints a line saying so.

As a check, on the calm day before the storm (2018-09-12) the mean level at Pamlico is 0.643 m as gage height and 0.338 m after the shift, against 0.328 m NAVD88 at the neighbouring Trent River gauge. This agreement supports the shift but does not prove it.

To treat another gage-height station the same way, take the altitude from the warning (or from `https://api.waterdata.usgs.gov/ogcapi/v0/collections/monitoring-locations/items/USGS-<site>`), check that its `vertical_datum` is NAVD88, and add the station to `gage_datum_to_navd88` in metres.

*Note:* Tide levels are subtracted from NOAA gauge water levels before plotting, but no tide data is available for USGS gauges. The area surrounding gauge 7 and 8 has very little tidal influence, so the observed water levels should be only minimally disturbed by tides.   

## AMR Flagregions

This example specifies three ruled rectangle flagregions, covering the: South Carolina coast, North Carolina coast, and North Carolina barrier islands (Ocracoke and Hatteras Islands). 

`$ make data` creates flagregion data files in the current directory.  


Contact Mirah Shi (ms5638@barnard.edu) for questions. 
