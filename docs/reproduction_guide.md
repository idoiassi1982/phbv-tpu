# Reproduction guide

Step-by-step instructions to regenerate the quantitative results and figures of the
manuscript from this deposit.

---

## 0. Environment

Published results were produced with:

| Component | Version |
|---|---|
| Operating system | Windows 11, build 22631 (23H2) |
| Compiler | TDM-GCC 10.3.0 (tdm64-1), flags `-O2 -lm` |
| Python | 3.13.13 (Anaconda) |
| numpy | 2.4.5 |
| matplotlib | 3.10.9 |
| SALib | `[VERIFICAR]` — install and record the resolved version |

```bash
pip install -r requirements.txt
```

The scripts compile the model automatically on first use; no manual build step is needed.
On Windows the binary is `modelo.exe` at the repository root, elsewhere `modelo`.

---

## 1. Geometry

```bash
python scripts/make_geometry.py
```

Writes `data/film_100x100x20.csv`: a solid block of 200 000 occupied voxels representing the
10 × 10 × 0.2 mm specimen. Voxels are anisotropic — roughly 100 µm laterally and 10 µm through
the thickness, an aspect ratio of 5:1. The internal PHBV/TPU morphology is **not** in this
file; the model generates it at run time by RSA from the `-phbv` fraction.

The reduced 50 × 50 × 10 lattice used by the sensitivity analysis is generated automatically
by `run_morris.py`.

Geometry files are regenerated deterministically and are therefore not shipped in the deposit.

---

## 2. Main simulation campaign

```bash
python scripts/run_all.py --jobs 4
```

Runs 8 compositions × 20 seeds (101, 202, …, 2020) = **160 simulations**, 41 simulated days
each, on the full lattice, with all parameters at their reference calibration. The first five
seeds (101–505) are those of the original V28 calibration, so earlier runs remain valid. Each run
executes in its own directory; the disintegration curve is copied to
`results/raw/<comp>__seed<seed>.txt` and the working directory is removed.

Useful options: `--seeds` and `--comps` for subsets, `--jobs` for parallelism,
`--skip-compile` to reuse an existing binary.

`[VERIFICAR]` Record the measured wall-clock time and the hardware used.

---

## 3. Validation tables

```bash
python scripts/analyze.py
```

Averages the curves across seeds, interpolates at the five comparison days (20, 28, 34, 36,
41) and compares against `data/experimental_real.csv`.

Prints a per-composition table and writes:

- `results/model_daily.csv` — seed-averaged curves resampled onto a common 0.2 d grid
- `results/comparison_5pt.csv` — model, experiment, error and noise flag per point
- `results/rmse_summary.csv` — RMSE per composition, plus global and "honest"

The global RMSE is computed over 40 points. The "honest" RMSE excludes 95/5 at day 28 and
80/20 at day 20, both flagged as experimental artefacts.

`analyze.py` reports the RMSE **of the seed-averaged curve** — the quantity in Table 2.

---

## 3b. Replicate statistics (Table 3)

```bash
python scripts/replicate_stats.py
```

Computes the RMSE of **each replicate separately** against the experimental reference and
reports the mean, standard deviation, coefficient of variation and range, per composition and
globally. The global per-replicate RMSE pools the 40 points of a single seed, so each global
replicate is a complete, independent realisation of the virtual experiment.

The two quantities are distinct and need not coincide: the RMSE of the average curve
(Table 2) is generally lower than the mean of the per-replicate RMSEs (Table 3), and their
proximity is itself the evidence that the averaged curve is stable.

Writes `results/replicate_stats.csv` and `results/replicate_rmse.csv`.

Expected qualitative pattern: variability is lowest for neat TPU and the PHBV-rich blends, and
highest for the intermediate-TPU blends (70/30 and 60/40), where the outcome depends most
strongly on whether a given RSA realisation happens to produce a connected TPU network.

---

## 4. Morris sensitivity analysis

```bash
python scripts/run_morris.py                 # all four compositions
python scripts/run_morris.py --comp 50/50    # a single composition
python scripts/run_morris.py --traj 12       # more trajectories
python scripts/run_morris.py --pool 80       # larger optimisation pool
```

Design as implemented:

| Setting | Value |
|---|---|
| Parameters | 13, spanning all model components |
| Trajectories (r) | 10, selected from a pool of 50 by spatial optimisation |
| Levels (p) | 6 |
| Evaluations per composition | (13 + 1) × 10 = 140 |
| Compositions | 100/0, 80/20, 50/50, 0/100 |
| Lattice | 50 × 50 × 10 |
| Simulated duration | 41 d |
| Response metric | Disintegration percentage at day 28 |
| Parameter ranges | ±50 % of the calibrated value, capped at physical limits |
| Sampling seed | 12345 (SALib design) |
| Model seed | 101, held fixed across all evaluations |

Holding the model seed fixed is deliberate: it isolates parameter effects from Monte Carlo
noise, so that elementary effects reflect the parameters rather than the stochasticity.

Writes `results/morris_v28.csv` with µ* and σ per parameter and composition.

Expected qualitative outcome — the structural validation of the model:

| Composition | Dominant parameters |
|---|---|
| 100/0 | Monod kinetics of the PHBV phase |
| 80/20 | Emergence of enzymatic co-degradation |
| 50/50 | Percolation saturation (`perc_sat`) and the co-degradation gate |
| 0/100 | Abiotic hydrolysis alone, without interactions |

### Parameter ranges

Each of the 13 parameters is screened over ±50 % of its calibrated value. Four of them are
bounded magnitudes whose upper limit is capped at 1.0, because exceeding it is not physically
meaningful:

| Parameter | Base | Range | Capped |
|---|---|---|---|
| `mu_PHBV` | 1.55 | 0.775 – 2.325 | |
| `KS_PHBV` | 0.35 | 0.175 – 0.525 | |
| `P_hyd` | 0.012 | 0.006 – 0.018 | |
| `r_colapso_TPU` | 0.28 | 0.140 – 0.420 | |
| `r_codeg` | 1.2 | 0.600 – 1.800 | |
| `r_colapso_PHBV` | 0.95 | 0.475 – 1.000 | ✓ probability-like rate |
| `acel_colapso` | 32 | 16.0 – 48.0 | |
| `cometab` | 0.20 | 0.100 – 0.300 | |
| `lambda_E` | 0.95 | 0.475 – 1.000 | ✓ retention per MCS; >1 would grow without bound |
| `k_retard` | 4.0 | 2.000 – 6.000 | |
| `alpha_MC` | 20 | 10.00 – 30.00 | |
| `perc_sat` | 0.85 | 0.425 – 1.000 | ✓ reachable fraction |
| `codeg_gate` | 0.85 | 0.425 – 1.000 | ✓ threshold on pcf, which the model clips to [0, 1] |

The −50 % bound is physically valid for all thirteen, so no lower cap is applied.

`[VERIFICAR]` If the manuscript states a plain "±50 %", add the qualifier — for example
"±50 % of the calibrated value, capped at physical limits for the four bounded parameters" —
so that the text matches the implementation.

### Trajectory optimisation

Trajectories are spatially optimised following Campolongo et al. (2007): a pool of 50
trajectories is sampled and the 10 most dispersed are retained
(`optimal_trajectories=10, local_optimization=True`).

`[VERIFICAR]` **Citation.** Reference [48] in the manuscript is the SALib software paper
(Iwanaga et al., 2022), which is the correct citation for the *tool*. The *method* should
additionally cite Morris (1991), which does not currently appear in the reference list.
Campolongo et al. [49] correctly supports the trajectory optimisation now implemented.

---

## 5. Virtual temperature experiments

```bash
python scripts/run_thermal.py
```

Runs the model at 37, 45, 50, 55, 58 and 68 °C with **no other parameter readjusted**, on the
full lattice with seed 101. Longer durations are allowed at low temperature so that t₅₀ is
reached (90 d at 37 °C, 120 d at 68 °C).

Measures:

- **t₅₀ of neat PHBV** — the day at which 50 % disintegration is reached
- **Neat TPU disintegration at day 41**

Cardinal temperatures, matching the values compiled into the model:
T<sub>min</sub> = 5 °C, T<sub>opt</sub> = 58 °C, T<sub>max</sub> = 70 °C.

Expected outcome: the product t₅₀ × f(T) is approximately constant, confirming that biotic
kinetics scale as 1/f(T); and neat TPU reaches the same terminal disintegration at every
temperature, confirming that abiotic hydrolysis is temperature-independent. Together these
validate the biotic/abiotic mechanistic separation.

Writes `results/thermal_v28.csv`.

---

## 6. Morphology snapshots

```bash
python scripts/run_morphology.py
```

Runs the eight compositions with seed 101 in separate directories under `results/morph/` and
keeps only the `snap_dayNN.bin` files. Compositions that disintegrate completely before day 41
produce fewer snapshots — the missing days correspond to a fully disintegrated film.

---

## 7. Figures

```bash
python scripts/make_figures.py
```

| Figure | File | Contents |
|---|---|---|
| 1 | `fig1_curvas` | Simulated vs experimental kinetics, eight compositions |
| 2 | `fig2_rmse_residuos` | RMSE per composition; residuals vs experimental disintegration |
| 3 | `fig3_50-50_detalle` | Detail of the 50/50 transition blend (percolation regime) |
| 4 | `fig4_morris` | Morris µ* vs σ diagrams |
| 5 | `fig5_termica` | Virtual temperature experiments |
| 6 | `fig6_morfologia` | Morphological evolution, top view |

Each is written as both PNG and PDF at 600 dpi, satisfying MDPI's resolution requirement.
Figures 4, 5 and 6 are skipped with a notice if their input campaigns have not been run.

`[VERIFICAR]` Confirm the mapping between these figure numbers and those of the submitted
manuscript, which refers to figures up to number 9.

---

## 8. Total computational cost

| Campaign | Simulations | Lattice |
|---|---|---|
| Main campaign | 160 | 100 × 100 × 20 |
| Morris screening | 560 | 50 × 50 × 10 |
| Temperature sweep | 12 | 100 × 100 × 20 |
| Morphology | 8 | 100 × 100 × 20 |

`[VERIFICAR]` Insert measured wall-clock times and the hardware used.

---

## 9. Notes on reproducibility

Seeds are fixed throughout, so a given binary on a given platform reproduces its output
exactly. Across compilers or platforms, floating-point ordering may shift individual
trajectories slightly; aggregate statistics are stable, but byte-identical output should not
be expected.

`run_thermal.py` invokes `python3` when regenerating a missing geometry file, which fails on
Windows where the interpreter is `python`. Generate the geometry first with
`scripts/make_geometry.py` — as the pipeline order already does — and the path is never taken.

---

## 10. Troubleshooting

| Symptom | Cause | Remedy |
|---|---|---|
| `ERROR: -csv requerido` | Geometry not passed | Run `make_geometry.py` first |
| `Falta SALib` | SALib not in the active environment | `pip install SALib`, or activate the environment where it is installed |
| `No hay resultados en results/raw` | `run_all.py` not run yet | Run it before `analyze.py` |
| `Falta results/model_daily.csv` | `analyze.py` not run yet | Run it before `make_figures.py` |
| Figures 4–6 skipped | Their campaigns have not been run | Run `run_morris.py`, `run_thermal.py`, `run_morphology.py` |
| Very large `results/` directory | BMP renderings and snapshots | Delete `*.bmp` if only the curves are needed |
