# encoding: utf-8
"""
Module to set up run time parameters for Clawpack.

The values set in the function setrun are then written out to data files
that will be read in by the Fortran code.

"""

import os
import datetime
import gzip
from pathlib import Path

import numpy as np

from clawpack.geoclaw.met.storm import Storm
from clawpack.geoclaw import fgmax_tools
import clawpack.clawutil as clawutil
import clawpack.geoclaw.topotools as topotools

# Time Conversions
def days2seconds(days):
    return days * 60.0**2 * 24.0


# Scratch directory for storing topo and storm files:
scratch_dir = os.path.join(os.environ["CLAW"], 'geoclaw', 'scratch')


# ------------------------------
def setrun(claw_pkg='geoclaw'):

    """
    Define the parameters used for running Clawpack.

    INPUT:
        claw_pkg expected to be "geoclaw" for this setrun.

    OUTPUT:
        rundata - object of class ClawRunData

    """

    from clawpack.clawutil import data

    assert claw_pkg.lower() == 'geoclaw',  "Expected claw_pkg = 'geoclaw'"

    num_dim = 2
    rundata = data.ClawRunData(claw_pkg, num_dim)

    # ------------------------------------------------------------------
    # Standard Clawpack parameters to be written to claw.data:
    #   (or to amr2ez.data for AMR)
    # ------------------------------------------------------------------
    clawdata = rundata.clawdata  # initialized when rundata instantiated

    # Set single grid parameters first.
    # See below for AMR parameters.

    # ---------------
    # Spatial domain:
    # ---------------

    # Number of space dimensions:
    clawdata.num_dim = num_dim

    # Lower and upper edge of computational domain:
    clawdata.lower[0] = -88.0      # west longitude
    clawdata.upper[0] = -55.0      # east longitude

    clawdata.lower[1] = 15.0       # south latitude
    clawdata.upper[1] = 45.0      # north latitude

    # Number of grid cells:
    degree_factor = 4  # (0.25º,0.25º) ~ (25237.5 m, 27693.2 m) resolution
    clawdata.num_cells[0] = int(clawdata.upper[0] - clawdata.lower[0]) \
        * degree_factor
    clawdata.num_cells[1] = int(clawdata.upper[1] - clawdata.lower[1]) \
        * degree_factor

    # ---------------
    # Size of system:
    # ---------------

    # Number of equations in the system:
    clawdata.num_eqn = 3

    # Number of auxiliary variables in the aux array (initialized in setaux)
    # First three are from shallow GeoClaw, fourth is friction and last 3 are
    # storm fields
    clawdata.num_aux = 3 + 1 + 3

    # Index of aux array corresponding to capacity function, if there is one:
    clawdata.capa_index = 2

    # -------------
    # Initial time:
    # -------------
    clawdata.t0 =  days2seconds(-1.0)

    # Restart from checkpoint file of a previous run?
    # If restarting, t0 above should be from original run, and the
    # restart_file 'fort.chkNNNNN' specified below should be in
    # the OUTDIR indicated in Makefile.

    clawdata.restart = False               # True to restart from prior results
    clawdata.restart_file = 'fort.chk00006'  # File to use for restart data

    # -------------
    # Output times:
    # --------------

    # Specify at what times the results should be written to fort.q files.
    # Note that the time integration stops after the final output time.
    # The solution at initial time t0 is always written in addition.

    clawdata.output_style = 1

    if clawdata.output_style == 1:
        # Output nout frames at equally spaced times up to tfinal:
        clawdata.tfinal = days2seconds(1.0)
        recurrence = 4
        clawdata.num_output_times = int((clawdata.tfinal - clawdata.t0) *
                                        recurrence / (60**2 * 24))

        clawdata.output_t0 = True  # output at initial (or restart) time?

    elif clawdata.output_style == 2:
        # Specify a list of output times.
        clawdata.output_times = [0.5, 1.0]

    elif clawdata.output_style == 3:
        # Output every iout timesteps with a total of ntot time steps:
        clawdata.output_step_interval = 1
        clawdata.total_steps = 1
        clawdata.output_t0 = True

    clawdata.output_format = 'ascii'      # 'ascii' or 'binary'
    clawdata.output_q_components = 'all'   # could be list such as [True,True]
    clawdata.output_aux_components = 'all'
    clawdata.output_aux_onlyonce = False    # output aux arrays only at t0

    # ---------------------------------------------------
    # Verbosity of messages to screen during integration:
    # ---------------------------------------------------

    # The current t, dt, and cfl will be printed every time step
    # at AMR levels <= verbosity.  Set verbosity = 0 for no printing.
    #   (E.g. verbosity == 2 means print only on levels 1 and 2.)
    clawdata.verbosity = 2

    # --------------
    # Time stepping:
    # --------------

    # if dt_variable==1: variable time steps used based on cfl_desired,
    # if dt_variable==0: fixed time steps dt = dt_initial will always be used.
    clawdata.dt_variable = True

    # Initial time step for variable dt.
    # If dt_variable==0 then dt=dt_initial for all steps:
    clawdata.dt_initial = 0.016

    # Max time step to be allowed if variable dt used:
    clawdata.dt_max = 1e+99

    # Desired Courant number if variable dt used, and max to allow without
    # retaking step with a smaller dt:
    clawdata.cfl_desired = 0.75
    clawdata.cfl_max = 1.0

    # Maximum number of time steps to allow between output times:
    clawdata.steps_max = 10000 # 50000

    # ------------------
    # Method to be used:
    # ------------------

    # Order of accuracy:  1 => Godunov,  2 => Lax-Wendroff plus limiters
    clawdata.order = 2

    # Use dimensional splitting? (not yet available for AMR)
    clawdata.dimensional_split = 'unsplit'

    # For unsplit method, transverse_waves can be
    #  0 or 'none'      ==> donor cell (only normal solver used)
    #  1 or 'increment' ==> corner transport of waves
    #  2 or 'all'       ==> corner transport of 2nd order corrections too
    clawdata.transverse_waves = 2

    # Number of waves in the Riemann solution:
    clawdata.num_waves = 3

    # List of limiters to use for each wave family:
    # Required:  len(limiter) == num_waves
    # Some options:
    #   0 or 'none'     ==> no limiter (Lax-Wendroff)
    #   1 or 'minmod'   ==> minmod
    #   2 or 'superbee' ==> superbee
    #   3 or 'mc'       ==> MC limiter
    #   4 or 'vanleer'  ==> van Leer
    clawdata.limiter = ['mc', 'mc', 'mc']

    clawdata.use_fwaves = True    # True ==> use f-wave version of algorithms

    # Source terms splitting:
    #   src_split == 0 or 'none'
    #      ==> no source term (src routine never called)
    #   src_split == 1 or 'godunov'
    #      ==> Godunov (1st order) splitting used,
    #   src_split == 2 or 'strang'
    #      ==> Strang (2nd order) splitting used,  not recommended.
    clawdata.source_split = 'godunov'

    # --------------------
    # Boundary conditions:
    # --------------------

    # Number of ghost cells (usually 2)
    clawdata.num_ghost = 2

    # Choice of BCs at xlower and xupper:
    #   0 => user specified (must modify bcN.f to use this option)
    #   1 => extrapolation (non-reflecting outflow)
    #   2 => periodic (must specify this at both boundaries)
    #   3 => solid wall for systems where q(2) is normal velocity

    clawdata.bc_lower[0] = 'extrap'
    clawdata.bc_upper[0] = 'extrap'

    clawdata.bc_lower[1] = 'extrap'
    clawdata.bc_upper[1] = 'extrap'

    # Specify when checkpoint files should be created that can be
    # used to restart a computation.

    clawdata.checkpt_style = 0

    if clawdata.checkpt_style == 0:
        # Do not checkpoint at all
        pass

    elif np.abs(clawdata.checkpt_style) == 1:
        # Checkpoint only at tfinal.
        pass

    elif np.abs(clawdata.checkpt_style) == 2:
        # Specify a list of checkpoint times.
        clawdata.checkpt_times = [0.1, 0.15]

    elif np.abs(clawdata.checkpt_style) == 3:
        # Checkpoint every checkpt_interval timesteps (on Level 1)
        # and at the final time.
        clawdata.checkpt_interval = 5

    # ---------------
    # AMR parameters:
    # ---------------
    amrdata = rundata.amrdata

    # max number of refinement levels:
    amrdata.amr_levels_max = 8

    # new test
#    amrdata.refinement_ratios_x = [2, 2, 2, 3, 3, 4, 4, 2]
#    amrdata.refinement_ratios_y = [2, 2, 2, 3, 3, 4, 4, 2]
#    amrdata.refinement_ratios_t = [2, 2, 2, 3, 3, 4, 4, 2]
    
    # most recent working
    amrdata.refinement_ratios_x = [2, 2, 2, 3, 3, 3, 4, 4]
    amrdata.refinement_ratios_y = [2, 2, 2, 3, 3, 3, 4, 4]
    amrdata.refinement_ratios_t = [2, 2, 2, 3, 3, 3, 4, 4]

    
    # Specify type of each aux variable in amrdata.auxtype.
    # This must be a list of length maux, each element of which is one of:
    #   'center',  'capacity', 'xleft', or 'yleft'  (see documentation).

    amrdata.aux_type = ['center', 'capacity', 'yleft', 'center', 'center',
                        'center', 'center']

    # Flag using refinement routine flag2refine rather than richardson error
    amrdata.flag_richardson = False    # use Richardson?
    amrdata.flag2refine = True

    # steps to take on each level L between regriddings of level L+1:
    amrdata.regrid_interval = 3 #3

    # width of buffer zone around flagged points:
    # (typically the same as regrid_interval so waves don't escape):
    amrdata.regrid_buffer_width = 2

    # clustering alg. cutoff for (# flagged pts) / (total # of cells refined)
    # (closer to 1.0 => more small grids may be needed to cover flagged cells)
    amrdata.clustering_cutoff = 0.700000

    # print info about each regridding up to this level:
    amrdata.verbosity_regrid = 0

    #  ----- For developers -----
    # Toggle debugging print statements:
    amrdata.dprint = False      # print domain flags
    amrdata.eprint = False      # print err est flags
    amrdata.edebug = False      # even more err est flags
    amrdata.gprint = False      # grid bisection/clustering
    amrdata.nprint = False      # proper nesting output
    amrdata.pprint = False      # proj. of tagged points
    amrdata.rprint = False      # print regridding summary
    amrdata.sprint = False      # space/memory output
    amrdata.tprint = False      # time step reporting each level
    amrdata.uprint = False      # update/upbnd reporting

    # More AMR parameters can be set -- see the defaults in pyclaw/data.py

    # == setregions.data values ==
    regions = rundata.regiondata.regions
    # to specify regions of refinement append lines of the form
    #  [minlevel,maxlevel,t1,t2,x1,x2,y1,y2]
    regions.append([1,2,clawdata.t0,clawdata.tfinal,-90,-55,15,45]) # full domain
    regions.append([5,6,clawdata.t0,clawdata.tfinal,-74.25,-73.5,40.5,41]) # refine gauge 1,2,3
    regions.append([5,6,clawdata.t0,clawdata.tfinal,-73.25,-72.75,41,41.5]) # refine gauge 4,5
    regions.append([6,7,clawdata.t0,clawdata.tfinal,-72.25,-72,41,41.5]) # refine gauge 6

    # == fgmax: maximum values over Manhattan ==
    # Monitored on a uniform grid at fgmax_level, with the points placed on
    # that level's cell centers so each point samples exactly one cell.  A
    # region forces fgmax_level over the grid (plus a margin) from
    # fgmax_t_start on, so every point is monitored at that resolution.
    # fgmax_to_geotiff.py turns the result into a GeoTIFF.
    fgmax_extent = [-74.04, -73.90, 40.69, 40.89]  # Manhattan and the Battery
    fgmax_level = 7               # 0.25 deg / 216 ~ 4.2" (~100-130 m)
    fgmax_t_start = -days2seconds(0.5)   # 12 h before landfall
    fgmax_margin = 0.02           # degrees of forced refinement around it

    dx_level = [(clawdata.upper[0] - clawdata.lower[0]) / clawdata.num_cells[0],
                (clawdata.upper[1] - clawdata.lower[1]) / clawdata.num_cells[1]]
    for ratio_x, ratio_y in zip(amrdata.refinement_ratios_x[:fgmax_level - 1],
                                amrdata.refinement_ratios_y[:fgmax_level - 1]):
        dx_level = [dx_level[0] / ratio_x, dx_level[1] / ratio_y]

    def _center(value, lower, dx, rounding):
        """Cell center of the fgmax_level lattice nearest *value*, inward."""
        return lower + (rounding((value - lower) / dx - 0.5) + 0.5) * dx

    regions.append([fgmax_level, fgmax_level, fgmax_t_start, clawdata.tfinal,
                    fgmax_extent[0] - fgmax_margin,
                    fgmax_extent[1] + fgmax_margin,
                    fgmax_extent[2] - fgmax_margin,
                    fgmax_extent[3] + fgmax_margin])

    # num_fgmax_val: 1 = depth only, 2 = also speed, 5 = also hs, hss, hmin
    rundata.fgmax_data.num_fgmax_val = 2
    fg = fgmax_tools.FGmaxGrid()
    fg.point_style = 2            # uniform rectangular grid
    fg.x1 = _center(fgmax_extent[0], clawdata.lower[0], dx_level[0], np.ceil)
    fg.x2 = _center(fgmax_extent[1], clawdata.lower[0], dx_level[0], np.floor)
    fg.y1 = _center(fgmax_extent[2], clawdata.lower[1], dx_level[1], np.ceil)
    fg.y2 = _center(fgmax_extent[3], clawdata.lower[1], dx_level[1], np.floor)
    fg.dx = dx_level[0]
    fg.dy = dx_level[1]
    fg.tstart_max = fgmax_t_start  # when to start monitoring max values
    fg.tend_max = 1.e10           # monitor to the end of the run
    fg.dt_check = 60.0            # seconds between updates of the maxima
    fg.min_level_check = fgmax_level  # only record at the forced level
    fg.arrival_tol = 1.e-2        # eta - sea_level that counts as arrival
    fg.interp_method = 0          # piecewise constant in cells (recommended)
    rundata.fgmax_data.fgmax_grids.append(fg)


    # =============================================================================================================== #

    # 8518750 Battery gauge
    rundata.gaugedata.gauges.append([1,-74.013,40.7,clawdata.t0,clawdata.tfinal])
    # 8516945 Kings point gauge
    rundata.gaugedata.gauges.append([2,-73.77,40.81,clawdata.t0,clawdata.tfinal])
    # 8510560 Montauk, NY
    rundata.gaugedata.gauges.append([3,-71.96,41.04833,clawdata.t0,clawdata.tfinal])
    # 8467150 Bridgeport, CT
    rundata.gaugedata.gauges.append([4,-73.1816666667,41.1733333333,clawdata.t0,clawdata.tfinal])
    # 8465705 New Haven, CT
    rundata.gaugedata.gauges.append([5,-72.915152,41.2235,clawdata.t0,clawdata.tfinal])
    # 8461490 New London, CT
    rundata.gaugedata.gauges.append([6,-72.09,41.3716666667,clawdata.t0,clawdata.tfinal])
    
    # Force the gauges to also record the wind and pressure fields
    # rundata.gaugedata.aux_out_fields = [4, 5, 6]

    # ------------------------------------------------------------------
    # GeoClaw specific parameters:
    # ------------------------------------------------------------------
    rundata = setgeo(rundata)

    return rundata
    # end of function setrun
    # ----------------------


# -------------------
def setgeo(rundata):
    """
    Set GeoClaw specific runtime parameters.
    For documentation see ....
    """

    geo_data = rundata.geo_data

    # == Physics ==
    geo_data.gravity = 9.81
    geo_data.coordinate_system = 2
    geo_data.earth_radius = 6367.5e3
    geo_data.rho = 1025.0
    geo_data.rho_air = 1.15
    geo_data.ambient_pressure = 101.3e3

    # == Forcing Options
    geo_data.coriolis_forcing = True
    geo_data.friction_forcing = True
    geo_data.friction_depth = 1e10

    # == Algorithm and Initial Conditions ==
    # Note that in the original paper due to gulf summer swelling this was set
    # to 0.28
    geo_data.sea_level = 0.0
    geo_data.dry_tolerance = 1.e-2

    # Refinement Criteria
    refine_data = rundata.refinement_data
    refine_data.wave_tolerance = 1.0
    refine_data.speed_tolerance = [1.0, 2.0, 3.0, 4.0]
    refine_data.variable_dt_refinement_ratios = True

    # == settopo.data values ==
    topo_data = rundata.topo_data
    topo_data.topofiles = []
    # for topography, append lines of the form
    #   [topotype, fname]
    # See regions for control over these regions, need better bathy data for
    # the smaller domains

    # Change these paths to where you keep topography.  Here we are using an
    # ASCII file for the larger domain and a finer netCDF file as input
    topo_dir = Path(os.environ["DATA_PATH"]) / "topography"
    topo_atlantic = topo_dir /  "atlantic_1min.tt3"
    topo_ny = topo_dir / "atlantic" / "sandy_bathy" / "ny_area.nc"
    topo_data.topofiles.append([3, topo_atlantic])
    # The netCDF file in this case did not have vertical units specified, but we
    # know they are meters.  Telling the TopoFile to assume these units avoids a
    # warning about the missing units (it would otherwise just complain and
    # assume meters)
    topo_data.topofiles.append(topotools.TopoFile(topo_ny, assume_units='m'))

    # ================
    #  Set Surge Data
    # ================
    data = rundata.met_data

    # Source term controls
    data.wind_forcing = True
    data.drag_law = 1
    data.pressure_forcing = True

    data.display_landfall_time = True

    # AMR parameters, m/s and m respectively
    data.wind_refine = [20.0, 40.0, 60.0]
    data.R_refine = [60.0e3, 40e3, 20e3]

    # Storm parameters - Parameterized storm (Holland 1980)
    data.storm_family = "parametric"
    data.storm_subtype = "holland80"  # Holland 1980
    data.storm_file = os.path.expandvars(os.path.join(os.getcwd(),
                                         'sandy.storm'))

    # Convert ATCF data to GeoClaw format
    clawutil.data.get_remote_file("http://ftp.nhc.noaa.gov/atcf/archive/2012/bal182012.dat.gz")
    atcf_path = os.path.join(scratch_dir, "bal182012.dat")
    # Note that the get_remote_file function does not support gzip files which
    # are not also tar files.  The following code handles this
    with gzip.open(".".join((atcf_path, 'gz')), 'rb') as atcf_file,    \
            open(atcf_path, 'w') as atcf_unzipped_file:
        atcf_unzipped_file.write(atcf_file.read().decode('ascii'))

    sandy = Storm(path=atcf_path, file_format="ATCF")

    # Calculate landfall time - Need to specify as the file above does not
    sandy.time_offset = datetime.datetime(2012, 10, 29, 23, 30)

    sandy.write(data.storm_file, file_format='geoclaw')

    # =======================
    #  Set Variable Friction
    # =======================
    data = rundata.friction_data

    # Variable friction
    data.variable_friction = True

    # Region based friction
    # Entire domain
    data.friction_regions.append([rundata.clawdata.lower,
                                  rundata.clawdata.upper,
                                  [np.inf, 0.0, -np.inf],
                                  [0.050, 0.025]])

    # La-Tex Shelf
#    data.friction_regions.append([(-98, 25.25), (-90, 30),
#                                  [np.inf, -10.0, -200.0, -np.inf],
#                                  [0.030, 0.012, 0.022]])

    return rundata
    # end of function setgeo
    # ----------------------


if __name__ == '__main__':
    # Set up run-time parameters and write all data files.
    import sys
    if len(sys.argv) == 2:
        rundata = setrun(sys.argv[1])
    else:
        rundata = setrun()

    rundata.write()
