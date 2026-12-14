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

NOAA data are requested relative to NAVD88. Gauge 8 (Trent River, parameter 62620) is also relative to NAVD88, but gauge 7 (Pamlico River, parameter 00065) is gage height, measured above the gage's local datum. The USGS site record gives the altitude of the gage as -1.0 ft NAVD88, which is normally its gage datum, so gauge 7's observations would plot about 0.3 m higher than the same levels relative to NAVD88. The values are plotted unadjusted, and `fetch_usgs_gauge_data()` warns about the mismatch.

*Note:* Tide levels are subtracted from NOAA gauge water levels before plotting, but no tide data is available for USGS gauges. The area surrounding gauge 7 and 8 has very little tidal influence, so the observed water levels should be only minimally disturbed by tides.   

## AMR Flagregions

This example specifies three ruled rectangle flagregions, covering the: South Carolina coast, North Carolina coast, and North Carolina barrier islands (Ocracoke and Hatteras Islands). 

`$ make data` creates flagregion data files in the current directory.  


Contact Mirah Shi (ms5638@barnard.edu) for questions. 
