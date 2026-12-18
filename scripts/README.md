# scripts

Shared tools for the surge examples. Each is runnable on its own; nothing
here is imported by an example's `setrun.py`.

## `screen_storm_models.py`

Check which parametric wind models an example's domain can actually run,
before spending hours finding out.

```
cd florence_2018 && make .exe
python ../scripts/screen_storm_models.py              # all models
python ../scripts/screen_storm_models.py cle          # just one
python ../scripts/screen_storm_models.py -e florence_2018   # from the repo root
```

It runs the example's quick configuration at one AMR level with every region
and flagregion removed — seconds per model — and reports three things:

| column | meaning |
|---|---|
| boundary wind | largest wind on any *domain*-boundary cell over the whole track. An open boundary cannot sustain forced flow across it. |
| forcing radius | how far from the eye the wind stays above `QUIET_WIND`, i.e. how far the domain must reach beyond the track. Printed as `>=` when the boundary is still forced, because the domain then truncates the measurement. |
| max \|eta\| | blow-up check. |

The first model screened is the reference the others are judged against, so
list a model known to behave (`holland80`) first, or accept the default
order.

Why it exists: swapping `storm_subtype` can destroy a run with no error
message — just a run that looks slow. A Florence `cle` run reached
eta = −327 m in its first simulated hour where Holland 1980 stayed within
[−0.04, 0.73] m. See `dev/design/validation_suite.md` §8.9.

Known limits, worth stating because the screen is a filter and not a proof:

- Passing at one AMR level does not promise stability at level 6 or 7.
- The three reported quantities are independent. A model can fail on
  boundary wind without that being what breaks it: CLE blows up on a domain
  where its boundary wind is zero.
- For a divergent run the verdict is reproducible but `max |eta|` is not —
  it varies between runs, as a diverging solution should.
- Wind comes from the aux array GeoClaw computed, so this measures the model
  as implemented in the Fortran, not a reimplementation here. That is
  deliberate: a parametric wind profile belongs to GeoClaw.

`--domain=x1,x2,y1,y2` screens against a different domain at the same level-1
resolution, which is how to size an enlarged one. `--reuse` re-reads runs
already in the scratch directory instead of repeating them.

## Older utilities

`gauge_comparison.py`, `get_bathy.py`, `make_movies.py`, `plot_num_grids.py`
and `thredds.py` predate this file and are not documented here. Note that
`get_bathy.py` is a stub: it prints what it would fetch and fetches nothing,
so the `topo` target that several Makefiles point at it does nothing.
