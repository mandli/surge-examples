# Storm Surge Examples for GeoClaw

[![Storm surge examples testing](https://github.com/mandli/surge-examples/actions/workflows/testing.yml/badge.svg)](https://github.com/mandli/surge-examples/actions/workflows/testing.yml)

Storm surge simulation examples for GeoClaw.  Most examples need topography
files that unfortunately cannot all be hosted easily currently.  Please contact
Kyle Mandli (owner of the repository) if you would like the topography and any
other data associated with these simulations.

## Examples

Each example is one of three kinds:

- **Demonstration**: shows how to set up a feature or workflow. Not a
  real event, or not meant to reproduce one.
- **Hindcast**: a real storm, run to show how GeoClaw is set up for that event.
  Gauge comparisons, where there are any, are illustrations: resolution
  and run length are chosen so the example runs quickly, not so it agrees
  with the observations.
- **Validation**: a hindcast whose resolution, observations (with datums) and
  error measures are documented and checked against a recorded result.
  `florence_2018` meets all of that except the error measures, which are
  still being defined, so it is marked *pending error measures*; its result
  and limitations are in its README. See
  [`dev/design/validation_suite.md`](dev/design/validation_suite.md).

"Observations" lists the water-level data an example fetches for comparison.
[`FEATURES.md`](FEATURES.md) lists which GeoClaw features each example shows.

| Example | Event | Region | Kind | Observations | Notes |
|---|---|---|---|---|---|
| [`auto_workflow`](auto_workflow/) | Automatic gauge placement and analysis for one storm (Elsa 2021) | Gulf of Mexico | Demonstration | NOAA |  |
| [`barry_2019`](barry_2019/) | Barry (2019) | Gulf of Mexico | Hindcast | NOAA |  |
| [`delta_2020`](delta_2020/) | Delta (2020) | Gulf of Mexico | Hindcast | NOAA |  |
| [`dennis_2005`](dennis_2005/) | Dennis (2005) | Gulf of Mexico | Hindcast | NOAA |  |
| [`dorian_2019`](dorian_2019/) | Dorian (2019) | Bahamas, US Atlantic | Hindcast | NOAA |  |
| [`elsa_2021`](elsa_2021/) | Elsa (2021) | Gulf of Mexico | Hindcast | NOAA |  |
| [`florence_2018`](florence_2018/) | Florence (2018) | US Atlantic | Validation (pending error measures) | NOAA, USGS | Converged at level 6; 2 of 8 gauges recorded, not scored. USGS gauges need clawpack/geoclaw#805 |
| [`frederic_1979`](frederic_1979/) | Frederic (1979) | Gulf of Mexico | Hindcast | — |  |
| [`global`](global/) | Ensemble of synthetic storms | Global | Demonstration | — | Does not run (see README) |
| [`gordon_2018`](gordon_2018/) | Gordon (2018) | Gulf of Mexico | Hindcast | NOAA |  |
| [`grace_2021`](grace_2021/) | Grace (2021) | Gulf of Mexico | Hindcast | NOAA |  |
| [`gustav_2008`](gustav_2008/) | Gustav (2008) | Gulf of Mexico | Hindcast | NOAA |  |
| [`harvey_2017`](harvey_2017/) | Harvey (2017) | Gulf of Mexico | Hindcast | NOAA |  |
| [`hugo_1989`](hugo_1989/) | Hugo (1989) | US Atlantic | Hindcast | — |  |
| [`ida_2021`](ida_2021/) | Ida (2021) | Gulf of Mexico | Hindcast | NOAA |  |
| [`ike_2008`](ike_2008/) | Ike (2008) | Gulf of Mexico | Hindcast | — |  |
| [`iota_2022`](iota_2022/) | Iota (2020) | Caribbean | Hindcast | — | Runs Iota (2020); the directory name has the wrong year |
| [`irene_2011`](irene_2011/) | Irene (2011) | US Atlantic | Hindcast | — |  |
| [`irma_2017`](irma_2017/) | Irma (2017) | Caribbean, Florida | Hindcast | NOAA |  |
| [`isabel_2003`](isabel_2003/) | Isabel (2003) | US Atlantic | Hindcast | NOAA |  |
| [`isaias_2020`](isaias_2020/) | Isaias (2020) | US Atlantic | Hindcast | NOAA |  |
| [`joaquin_2015`](joaquin_2015/) | Joaquin (2015) | Bahamas | Hindcast | NOAA |  |
| [`karen_2013`](karen_2013/) | Karen (2013) | Gulf of Mexico | Hindcast | — |  |
| [`katrina_2005`](katrina_2005/) | Katrina (2005) | Gulf of Mexico | Hindcast | NOAA |  |
| [`laura_2020`](laura_2020/) | Laura (2020) | Gulf of Mexico | Hindcast | NOAA |  |
| [`lili_2002`](lili_2002/) | Lili (2002) | Gulf of Mexico | Hindcast | — |  |
| [`mangkhut_2018`](mangkhut_2018/) | Mangkhut (2018) | Western Pacific | Hindcast | — | Does not run (see README) |
| [`maria_2017`](maria_2017/) | Maria (2017) | Caribbean | Hindcast | — |  |
| [`matthew_2016`](matthew_2016/) | Matthew (2016) | US Atlantic | Hindcast | NOAA |  |
| [`michael_2018`](michael_2018/) | Michael (2018) | Gulf of Mexico | Hindcast | NOAA |  |
| [`mumbai`](mumbai/) | Idealized tracks toward Mumbai | Arabian Sea | Demonstration | — |  |
| [`nicholas_2021`](nicholas_2021/) | Nicholas (2021) | Gulf of Mexico | Hindcast | NOAA |  |
| [`nicole_2022`](nicole_2022/) | Nicole (2022) | US Atlantic | Hindcast | NOAA |  |
| [`noel_2007`](noel_2007/) | Noel (2007) | Caribbean | Hindcast | — |  |
| [`ophelia_2017`](ophelia_2017/) | Ophelia (2017) | NE Atlantic (Ireland) | Hindcast | — |  |
| [`sally_2020`](sally_2020/) | Sally (2020) | Gulf of Mexico | Hindcast | NOAA |  |
| [`sandy_2012`](sandy_2012/) | Sandy (2012) | US Atlantic | Hindcast | NOAA | fgmax grids |
| [`wilma_2005`](wilma_2005/) | Wilma (2005) | Gulf of Mexico | Hindcast | NOAA |  |
| [`World_Simulation`](World_Simulation/) | One storm on global topography | Global | Demonstration | — | Does not run (see README) |
| [`zeta_2020`](zeta_2020/) | Zeta (2020) | Gulf of Mexico | Hindcast | NOAA |  |
| [`synthetic/boundary`](synthetic/boundary/) | Storm crossing an open boundary, Cartesian coordinates | Idealized | Demonstration | — | User boundary conditions |
| [`synthetic/square_basin`](synthetic/square_basin/) | Storm over a square basin | Idealized | Demonstration | — | |

## Bathymetry/Topography

Many of the examples have topography that can be found 

### auto_workflow
### barry_2019
### delta_2020
### dennis_2005
### dorian_2019
### elsa_2021
### florence_2018
atlantic_1min.tt3 - Covers Atlantic Seaboard
    LL = (-89.0,14.0), UR = (-54.0,46.0)

The validation run additionally uses the 2023 NCEI Coastal Relief Model,
prepared by `make topo` in the example.

### frederic_1979
### global
Global strip of bathymetry for longitudes and latitudes [-180, 180]  x [-45, 45]
broken up in 15 degree horizontal strips.  Files are enumerated starting with
latitude -45.

strip_0.nc - [-45, -30]
strip_1.nc - [-30, -15]
strip_2.nc - [-15,   0]
strip_3.nc - [  0,  15]
strip_4.nc - [ 15,  30]
strip_5.nc - [ 30,  45]

### gordon_2018
### grace_2021
### gustav_2008
### harvey_2017
### hugo_1989
### ida_2021
### ike_2008
### iota_2022
### irene_2011
atlantic_2min.tt3 - Covers Atlantic Seaboard
    LL = (-92.0,13.0), UR = (-45.0,45.0)

newyork_s3.tt3 - New York and Long Island area
    LL = (74.5 W, 40 N), UR = (71 W, 41.5 N)

### irma_2017
### isabel_2003
atlantic_2min.tt3 - Covers Atlantic Seaboard
    LL = (-92.0,13.0), UR = (-45.0,45.0)

chesapeake.nc - Chesapeake bay
    LL = , UR = 

### isaias_2020
### joaquin_2015
### karen_2013
### katrina_2005
### laura_2020
### lili_2002
### mangkhut_2018
### maria_2017
### matthew_2016
### michael_2018
 - gulf_carribean.tt3 - Bathymetry covering larger region including Carribean
   and part of the Atlantic sea-board.  Lower left corner = (99W,8N), upper
   right corner = (50W,17N)
 - gulf_coarse_bathy.tt3 - Bathymetry covering entire gulf at 2 minute
   resolution Lower left corner = (99W,17N), upper right corner = (80W,17N)
 - NOAA_Galveston_Houston.tt3 - New larger bathymetry coveraged for Galveston
   and Houston area with 3 second resolution. (from NOAA Design-a-grid)
 - NewOrleans_3s.nc - Bathymetry from NOAA at 3 second resolution.

### mumbai
 - Indian Ocean: india.nc (47 W, 100 E, 31 N, -10 S) - ETOPO1 data fetched from
   https://maps.ngdc.noaa.gov/ on  Dec 15, 2016.
 - Mumbai area:  Conributed by Haider Hasan <haiderhasan@hotmail.co.uk> as part
   of a tsunami study.  Please contact him if you are interested in the
   bathymetry.  It is based on digitization of soundings and contours from
   nautical charts of the area, GEBCO data in the deeper water and SRTM data on
   land.

 Tsunami simulations for Karachi and Bombay: Sensitivity to source parameters of
 the 1945 Makran earthquake, by H. Hasan, H. A. Lodhi, and R. J. LeVeque: poster
 presented at Regional Conference on “Reducing Tsunami Risk in the Western
 Indian Ocean” in Muscat, Oman Jointly organised by the Intergovernmental
 Oceanographic Commission of UNESCO and Oman's Directorate General of
 Meteorology, Public Authority for Civil Aviation 22-23 March 2015.

### nicholas_2021
### nicole_2022
### noel_2007
### ophelia_2017
### sally_2020
### sandy_2012
atlantic_2min.tt3 - Covers Atlantic Seaboard
    LL = (-92.0,13.0), UR = (-45.0,45.0)

newyork_s3.tt3 - New York and Long Island area
    LL = (74.5 W, 40 N), UR = (71 W, 41.5 N)

### scripts
### storm_setup
### synthetic
### wilma_2005
### zeta_2020
