# Global Storm Ensemble

> **Known issue (clawpack 5.15):** Unless `storm_0040.storm` already exists, `setrun.py` calls `clawpack.geoclaw.met.storm.load_emmanuel_storms`, which does not exist. The reader of that name lives in `run_storms.py`, but it never sets the storm times (`storm.t = 0.0`) and `run_storms.py` needs an external `batch` package. The reader needs to be rewritten for the 5.15 `Storm` (datetime64 times) before this example can run.
