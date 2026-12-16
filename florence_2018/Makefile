
# Makefile for Clawpack code in this directory.
# This version only sets the local files and frequently changed
# options, and then includes the standard makefile pointed to by CLAWMAKE.
CLAWMAKE = $(CLAW)/clawutil/src/Makefile.common

# See the above file for details and a list of make options, or type
#   make .help
# at the unix prompt.

# Adjust these variables if desired:
# ----------------------------------

CLAW_PKG = geoclaw                  # Clawpack package to use
EXE = xgeoclaw                 # Executable to create
SETRUN_FILE = setrun.py        # File containing function to make data
OUTDIR = _output               # Directory for output
SETPLOT_FILE = setplot.py      # File containing function to set plots
PLOTDIR = _plots               # Directory for plots
PYTHON ?= python3              # Python used by the topo targets

# Environment variable FC should be set to fortran compiler, e.g. gfortran

# ---------------------------------
# package sources for this program:
# ---------------------------------

GEOLIB = $(CLAW)/geoclaw/src/2d/shallow
include $(GEOLIB)/Makefile.geoclaw

# ---------------------------------------
# package sources specifically to exclude
# (i.e. if a custom replacement source 
#  under a different name is provided)
# ---------------------------------------

EXCLUDE_MODULES = \

EXCLUDE_SOURCES = \
# ----------------------------------------
# List of custom sources for this program:
# ----------------------------------------

RIEMANN = $(CLAW)/riemann/src

MODULES = \

SOURCES =   $(RIEMANN)/rpn2_geoclaw.f   $(RIEMANN)/rpt2_geoclaw.f   $(RIEMANN)/geoclaw_riemann_utils.f 
#-------------------------------------------------------------------
# Include Makefile containing standard definitions and make options:
include $(CLAWMAKE)

.PHONY: topo check-topo all validation

# Validation run: setrun_validation.py, written to its own output and plot
# directories.  The .data/.output/.plots stamps are shared with the quick
# run, so this uses the unconditional data/output/plots rules and then
# removes the stamps; the next "make .plots" then rebuilds the quick run's
# data files instead of reusing the validation ones.
validation: $(EXE)
	$(MAKE) data output plots SETRUN_FILE=setrun_validation.py \
	    OUTDIR=_output_validation PLOTDIR=_plots_validation
	rm -f .data .output .plots

# Build the validation topography from the NCEI 2023 Coastal Relief Model:
# fetches volume 2 if it is not already under $DATA_PATH, then crops, block
# averages to 3" and cuts a 1" patch at each gauge.  See get_topo.py.  The
# quick run in setrun.py does not need this; it uses atlantic_1min.tt3.
topo:
	$(PYTHON) get_topo.py

# Checks in get_topo.py that do not need the CRM: the coarsening, the
# cell-registered indexing, the gap filling and the file round trip.
check-topo:
	$(PYTHON) get_topo.py --self-test

-all: 
	$(MAKE) topo
	$(MAKE) .plots

### DO NOT remove this line - make depends on it ###

