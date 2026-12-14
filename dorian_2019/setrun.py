# encoding: utf-8
"""
Module to set up run time parameters for Clawpack.
The values set in the function setrun are then written out to data files
that will be read in by the Fortran code.
"""

from __future__ import print_function
from __future__ import absolute_import

import os
import sys
import datetime
import gzip

import numpy as np

from clawpack.geoclaw.met.storm import Storm
import clawpack.clawutil as clawutil
from clawpack.geoclaw import topotools
import tarfile
import time
from pathlib import Path

# Time Conversions
def days2seconds(days):
    return days * 60.0**2 * 24.0

# Scratch directory for storing topo and dtopo files:
scratch_dir = os.path.join(os.environ["CLAW"], 'geoclaw', 'scratch')

def get_topography(name, topo_type, extent, coarsen=2, crop=False):
    r"""Return a TopoFile for topography *name*.

    Uses ``$DATA_PATH/topography/<name>`` when it exists (or
    ``<name>.tar.bz2``, unpacked into the GeoClaw scratch directory), cropped
    to *extent* if *crop* is set.  Otherwise, since *name* is not available
    publicly, builds a stand-in from NOAA's ETOPO 2022 (30 arc-second,
    coarsened by *coarsen*) over *extent* = [west, east, south, north] and
    caches it in the scratch directory.
    """
    scratch = Path(os.environ["CLAW"]) / "geoclaw" / "scratch"
    if "DATA_PATH" in os.environ:
        local = Path(os.environ["DATA_PATH"]) / "topography" / name
        archive = local.with_name(local.name + ".tar.bz2")
        if not local.exists() and archive.exists():
            local = scratch / local.name
            if not local.exists():
                with tarfile.open(archive) as tar:
                    tar.extractall(scratch, filter="data")
        if local.exists():
            print(f"Using topography {local}")
            return topotools.TopoFile(local, topo_type,
                                      crop_extent=extent if crop else None)

    west, east, south, north = extent
    path = scratch / f"etopo22_{west}_{east}_{south}_{north}_c{coarsen}.tt3"
    print(f"{name} not found under $DATA_PATH/topography; using ETOPO 2022 "
          f"over {extent} ({path.name})")
    if not path.exists():
        # NOAA's OPeNDAP server sometimes refuses a request; retry a few times
        for attempt in range(3):
            try:
                etopo = topotools.fetch_remote_topo("etopo22_30sec",
                                                    crop_extent=extent,
                                                    coarsen=coarsen)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(15)
        scratch.mkdir(parents=True, exist_ok=True)
        etopo.write(path, topo_type=3)
    return topotools.TopoFile(path, 3)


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

    #------------------------------------------------------------------
    # Problem-specific parameters to be written to setprob.data:
    #------------------------------------------------------------------

    #probdata = rundata.new_UserData(name='probdata',fname='setprob.data')

    #------------------------------------------------------------------
    # Standard Clawpack parameters to be written to claw.data:
    #   (or to amr2ez.data for AMR)
    #------------------------------------------------------------------

    clawdata = rundata.clawdata  # initialized when rundata instantiated


    # Set single grid parameters first.
    # See below for AMR parameters.


    # ---------------
    # Spatial domain:
    # ---------------

    # Number of space dimensions:
    clawdata.num_dim = num_dim

    # Lower and upper edge of computational domain:
    clawdata.lower[0] = -86.0      # west longitude
    clawdata.upper[0] = -62.0       # east longitude

    clawdata.lower[1] = 18.0       # south latitude
    clawdata.upper[1] = 46.0       # north latitude


    # Number of grid cells:
    degree_factor = 4 # (0.25º,0.25º) ~ (25237.5 m, 27693.2 m) resolution
    clawdata.num_cells[0] = int(clawdata.upper[0] - clawdata.lower[0]) * degree_factor
    clawdata.num_cells[1] = int(clawdata.upper[1] - clawdata.lower[1]) * degree_factor


    # ---------------
    # Size of system:
    # ---------------

    # Number of equations in the system:
    clawdata.num_eqn = 3

    # Number of auxiliary variables in the aux array (initialized in setaux)
    clawdata.num_aux = 4 + 3

    # Index of aux array corresponding to capacity function, if there is one:
    clawdata.capa_index = 2



    # -------------
    # Initial time:
    # -------------

    # Dorian
    clawdata.t0 = -days2seconds(2) # START TIME

    # -------------
    # Output times:
    #--------------

    # Specify at what times the results should be written to fort.q files.
    # Note that the time integration stops after the final output time.
    # The solution at initial time t0 is always written in addition.

    clawdata.output_style = 1

    if clawdata.output_style == 1:
        # Output nout frames at equally spaced times up to tfinal:
        #                 day     s/hour  hours/day
        # Dorian 2019090412
        clawdata.tfinal = days2seconds(3) # END TIME

        # Output files per day requested
        recurrence = 4 # revert to 4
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
        
    clawdata.output_format = 'ascii'      # 'ascii' or 'netcdf'
    clawdata.output_q_components = 'all'   # could be list such as [True,True]
    clawdata.output_aux_components = 'all' # could be list
    clawdata.output_aux_onlyonce = False    # output aux arrays only at t0



    # ---------------------------------------------------
    # Verbosity of messages to screen during integration:
    # ---------------------------------------------------

    # The current t, dt, and cfl will be printed every time step
    # at AMR levels <= verbosity.  Set verbosity = 0 for no printing.
    #   (E.g. verbosity == 2 means print only on levels 1 and 2.)
    clawdata.verbosity = 1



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
    clawdata.steps_max = 2**16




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
    #   src_split == 0 or 'none'    ==> no source term (src routine never called)
    #   src_split == 1 or 'godunov' ==> Godunov (1st order) splitting used, 
    #   src_split == 2 or 'strang'  ==> Strang (2nd order) splitting used,  not recommended.
    clawdata.source_split = 'godunov'
    # clawdata.source_split = 'strang'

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

    elif clawdata.checkpt_style == 1:
        # Checkpoint only at tfinal.
        pass

    elif clawdata.checkpt_style == 2:
        # Specify a list of checkpoint times.  
        clawdata.checkpt_times = [0.1, 0.15]

    elif clawdata.checkpt_style == 3:
        # Checkpoint every checkpt_interval timesteps (on Level 1)
        # and at the final time.
        clawdata.checkpt_interval = 5


    # ---------------
    # AMR parameters:
    # ---------------
    amrdata = rundata.amrdata


    # max number of refinement levels:
    amrdata.amr_levels_max = 3

    # List of refinement ratios at each level
    amrdata.refinement_ratios_x = [2, 4, 16]
    amrdata.refinement_ratios_y = [2, 4, 16]
    amrdata.refinement_ratios_t = [2, 4, 16]


    # Specify type of each aux variable in amrdata.auxtype.
    # This must be a list of length maux, each element of which is one of:
    #   'center',  'capacity', 'xleft', or 'yleft'  (see documentation).

    amrdata.aux_type = ['center', 'capacity', 'yleft', 'center', 'center',
                        'center', 'center', 'center', 'center']

    # Flag using refinement routine flag2refine rather than richardson error
    amrdata.flag_richardson = False    # use Richardson?
    amrdata.flag2refine = True

    # steps to take on each level L between regriddings of level L+1:
    amrdata.regrid_interval = 3

    # width of buffer zone around flagged points:
    # (typically the same as regrid_interval so waves don't escape):
    amrdata.regrid_buffer_width  = 2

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
    #regions.append([2,3,rundata.clawdata.t0, rundata.clawdata.tfinal, -86, -62, 18, 46]) # Full Domain
    regions.append([4,12,rundata.clawdata.t0, rundata.clawdata.tfinal, -80.65, -80.55, 28.35, 28.45]) # Gauge 1
    regions.append([4,12,rundata.clawdata.t0, rundata.clawdata.tfinal, -80.05, -79.95, 26.55, 26.65]) # Gauge 2
    regions.append([4,12,rundata.clawdata.t0, rundata.clawdata.tfinal, -81.45, -81.35, 30.35, 28.45]) # Gauge 3
    regions.append([4,12,rundata.clawdata.t0, rundata.clawdata.tfinal, -81.55, -81.45, 30.65, 30.75]) # Gauge 4
    regions.append([4,12,rundata.clawdata.t0, rundata.clawdata.tfinal, -80.95, -80.85, 31.95, 32.05]) # Gauge 5
    regions.append([4,12,rundata.clawdata.t0, rundata.clawdata.tfinal, -79.95, -79.85, 32.75, 32.85]) # Gauge 6
    regions.append([4,12,rundata.clawdata.t0, rundata.clawdata.tfinal, -78.95, -78.85, 33.65, 33.75]) # Gauge 7
    regions.append([4,12,rundata.clawdata.t0, rundata.clawdata.tfinal, -76.75, -76.65, 34.65, 34.75]) # Gauge 8

    # == setgauges.data values ==
    gauges = rundata.gaugedata.gauges

    ########### FLORIDA ############

    # Trident Pier, Port Canaveral, FL (Station ID: 8721604)
    gauges.append([1, -80.594988, 28.416156, rundata.clawdata.t0, rundata.clawdata.tfinal])

    # Lake Worth Pier, Atlantic Ocean, FL (Station ID: 8722670)
    gauges.append([2, -80.035, 26.613333, rundata.clawdata.t0, rundata.clawdata.tfinal])

    # Mayport (Bar Pilots Dock), FL (Station ID: 8720218)
    gauges.append([3, -81.428904, 30.399503, rundata.clawdata.t0, rundata.clawdata.tfinal])

    # Fernandina Beach, FL (Station ID: 8720030)
    gauges.append([4, -81.468446, 30.672354, rundata.clawdata.t0, rundata.clawdata.tfinal])

    ########## GEORGIA ###########

    # Fort Pulaski, GA (Station ID: 8670870)
    gauges.append([5, -80.901667, 32.036667, rundata.clawdata.t0, rundata.clawdata.tfinal])

    ########## SOUTH CAROLINA ###########

    # Charleston, Cooper River Entrance, SC (Station ID: 8665530)
    gauges.append([6, -79.923333, 32.78, rundata.clawdata.t0, rundata.clawdata.tfinal])

    # Springmaid Pier, SC (Station ID: 8661070)
    gauges.append([7, -78.918333, 33.655, rundata.clawdata.t0, rundata.clawdata.tfinal])

    ########## NORTH CAROLINA ###########

    # Beaufort, Duke Marine Lab, NC (Station ID: 8656483)
    gauges.append([8, -76.67, 34.72, rundata.clawdata.t0, rundata.clawdata.tfinal])

    # Force the gauges to also record the wind and pressure fields
    rundata.gaugedata.aux_out_fields = [4, 5, 6]

    # ------------------------------------------------------------------
    # GeoClaw specific parameters:
    # ------------------------------------------------------------------
    rundata = setgeo(rundata)
    
    # Set storm
    set_storm(rundata)

    # Set variable friction
    set_friction(rundata)

    return rundata
    # end of function setrun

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
    geo_data.manning_coefficient = 0.025 # Overridden below
    geo_data.friction_depth = 1e10

    # == Algorithm and Initial Conditions ==
    geo_data.sea_level = 0.0  # Due to seasonal swelling of gulf
    geo_data.dry_tolerance = 1.e-2

    # Refinement Criteria
    refine_data = rundata.refinement_data
    refine_data.wave_tolerance = 1.0
    refine_data.speed_tolerance = [1.0,2.0,3.0,4.0]
    refine_data.deep_depth = 300
    refine_data.max_level_deep = 4
    refine_data.variable_dt_refinement_ratios = True

    # == settopo.data values ==
    topo_data = rundata.topo_data
    # for topography, append lines of the form
    #   [topotype, minlevel, maxlevel, t1, t2, fname]

    topo_data.topofiles.append(get_topography(
        "etopo_sample_1min.tt3", 3, [-87.0, -61.0, 17.0, 47.0]))

    # == setqinit.data values ==
    rundata.qinit_data.qinit_type = 0
    rundata.qinit_data.qinitfiles = []
    # for qinit perturbations, append lines of the form: (<= 1 allowed for now!)
    #   [minlev, maxlev, fname]
    # geodata.qinitfiles.append([1, 5, 'hump.xyz'])

    # geodata.fixedgrids.append([1e3,3.24e4,10,-90,-80,-30,-15,100,100,0,1])

    return rundata
    # end of function setgeo
    # ----------------------


def set_storm(rundata):

    data = rundata.met_data

    # Source term controls
    data.wind_forcing = True
    data.pressure_forcing = True
    data.drag_law = 2

    data.display_landfall_time = True

    # AMR parameters - m/s for wind refinement and (m) for radius
    data.wind_refine = [20.0, 40.0, 60.0]
    data.R_refine = [60.0e3, 40e3, 20e3]

    # Storm parameters - Storm Type 1 is Holland parameterized
    data.storm_family = "parametric"
    data.storm_subtype = "holland80"  # Holland 1980
    data.storm_file = os.path.expandvars(os.path.join(os.getcwd(),
                                         'dorian.storm'))
    
    # Convert ATCF data to GeoClaw format
    clawutil.data.get_remote_file(
                   'http://ftp.nhc.noaa.gov/atcf/archive/2019/bal052019.dat.gz')
    atcf_path = os.path.join(scratch_dir, "bal052019.dat")
    # Note that the get_remote_file function does not support gzip files which
    # are not also tar files.  The following code handles this
    with gzip.open(".".join((atcf_path, 'gz')), 'rb') as atcf_file,    \
            open(atcf_path, 'w') as atcf_unzipped_file:
        atcf_unzipped_file.write(atcf_file.read().decode('ascii'))


    # Read in the newly downloaded and decompressed file
    dorian = Storm(path=atcf_path, file_format="ATCF")

    # Calculate landfall time
    dorian.time_offset = datetime.datetime(2019, 9, 4, 12, 0) ###########################

    # Write out the storm data into the GeoClaw format
    dorian.write(data.storm_file, file_format='geoclaw')

    return data


def set_friction(rundata):

    data = rundata.friction_data

    # Variable friction
    data.variable_friction = True

    # Region based friction
    # Entire domain
    data.friction_regions.append([rundata.clawdata.lower,
                                  rundata.clawdata.upper,
                                  [np.inf, 0.0, -np.inf],
                                  [0.030, 0.022]])

    # La-Tex Shelf
    data.friction_regions.append([(-98, 25.25), (-90, 30),
                                  [np.inf, -10.0, -200.0, -np.inf],
                                  [0.030, 0.012, 0.022]])

    return rundata
    # end of function setrun
    # ----------------------


if __name__ == '__main__':
    # Set up run-time parameters and write all data files.
    if len(sys.argv) == 2:
        rundata = setrun(sys.argv[1])
    else:
        rundata = setrun()

    rundata.write()