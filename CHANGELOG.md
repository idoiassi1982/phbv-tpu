# Changelog

## v1.0.0 — deposit release

Version prepared for deposition alongside the manuscript. Three changes were made to the
analysis pipeline so that the code performs what the manuscript describes. **All three change
the numerical results**: the affected tables and figures must be regenerated and the values in
the manuscript updated accordingly.

### Replicate count raised from 5 to 20

`scripts/run_all.py` now defaults to 20 seeds (101, 202, …, 2020) instead of 5, matching the
twenty independent replicates per composition reported in the manuscript. The first five seeds
are those of the original calibration, so previous runs remain a subset. The campaign grows
from 40 to 160 simulations.

*Affects:* Tables 2 and 3, Figures 1–3.

### Per-replicate statistics added

`scripts/replicate_stats.py` is new. The previous pipeline averaged the replicate curves and
then computed a single RMSE per composition (Table 2); it never computed the RMSE of each
replicate separately, which is what Table 3 reports. The new script computes the mean,
standard deviation, coefficient of variation and range of the per-replicate RMSE, per
composition and globally.

*Affects:* Table 3, which could not previously be reproduced from this pipeline.

### Morris screening aligned with its description

Two changes in `scripts/run_morris.py`:

1. **Parameter ranges.** Bounds are now ±50 % of the calibrated value, computed programmatically
   from the base value, replacing the previous halve-to-double convention. Four bounded
   magnitudes are capped at 1.0, since exceeding it is not physically meaningful:
   `r_colapso_PHBV`, `lambda_E`, `perc_sat` and `codeg_gate`.
2. **Trajectory optimisation.** The sampler now uses `optimal_trajectories=10` from a pool of
   50 with local optimisation, implementing the spatial optimisation of Campolongo et al.
   (2007) that the manuscript describes. Previously trajectories were not optimised.

*Affects:* Figure 4 and the sensitivity hierarchy reported in the text.

### Unchanged

The simulation model (`src/modelo_v28_baseline.c`) is untouched — no calibration parameter,
mechanism or default was modified. `analyze.py`, `run_thermal.py`, `run_morphology.py` and
`make_figures.py` are unchanged apart from `make_figures.py` being renamed from
`make_figures_fixed.py`, which is the name the other scripts already referenced.
