# Model parameters

Complete parameter set of the PHBV/TPU biodisintegration model at its reference
calibration, corresponding to Table S1 of the manuscript. Dimensionless
quantities are marked `(-)`.

**All values below are compiled in as defaults.** The 13 parameters screened by
`scripts/run_morris.py` are marked with the flag names it passes; their exact bounds are
tabulated in `docs/reproduction_guide.md` §4.

**All values below are compiled in as defaults.** The published results are
obtained without passing any of these flags; only `-csv`, `-days`, `-compost`,
`-phbv` and `-seed` are required. The flags are exposed for sensitivity analysis
and for exploratory work.

---

## Monod kinetics — PHBV phase

| Parameter | Symbol | Value | Units | CLI flag | Description |
|---|---|---|---|---|---|
| Maximum specific growth rate | µ<sub>max,PHBV</sub> | 1.55 | d⁻¹ | `-mu_phbv` | Monod maximum growth rate on PHBV |
| Half-saturation constant | K<sub>S,PHBV</sub> | 0.35 | (-) | `-ks_phbv` | Substrate concentration at half µ<sub>max</sub> |
| Biomass yield coefficient | Y<sub>PHBV</sub> | 0.25 | g/g | — | Biomass produced per unit substrate consumed |

## Monod kinetics — TPU phase

| Parameter | Symbol | Value | Units | CLI flag | Description |
|---|---|---|---|---|---|
| Maximum specific growth rate | µ<sub>max,TPU</sub> | 0.35 | d⁻¹ | `-mu_tpu` | Monod maximum growth rate on TPU |
| Half-saturation constant | K<sub>S,TPU</sub> | 0.80 | (-) | — | Substrate concentration at half µ<sub>max</sub> |
| Biomass yield coefficient | Y<sub>TPU</sub> | 0.005 | g/g | — | Two orders of magnitude below PHBV |

## Microbial dynamics

| Parameter | Symbol | Value | Units | CLI flag | Description |
|---|---|---|---|---|---|
| Basal death rate | k<sub>d</sub> | 0.0003 | (-) | — | Endogenous decay per step |
| Initial inoculum | X<sub>0</sub> | 8 × 10⁻¹⁰ | (-) | `-biom_ini` | Biomass seeded on the specimen surface |
| Carrying-capacity slope | κ | 4.0 | (-) | — | Steepness of the sigmoidal capacity term (Eq. 3) |
| Carrying-capacity midpoint | θ | 0.85 | (-) | — | Midpoint of the sigmoidal capacity term |
| Carrying capacity | K | 1.0 | (-) | `-K` | Maximum local biomass per voxel |

## Substrate collapse and base erosion

| Parameter | Symbol | Value | Units | CLI flag | Description |
|---|---|---|---|---|---|
| PHBV collapse rate | r<sub>collapse,PHBV</sub> | 0.95 | (-) | `-s_collapse_rate` | Voxel removal on substrate depletion (Eq. 18) |
| TPU collapse rate | r<sub>collapse,TPU</sub> | 0.28 | (-) | `-tpu_collapse_rate` | Voxel removal on substrate depletion (Eq. 18) |
| Collapse threshold | — | 0.50 | (-) | `-s_collapse_thr` | Substrate level below which collapse activates |
| Minimum biomass for collapse | — | 0.01 | (-) | `-s_collapse_bio` | Biomass floor gating the collapse event |

## TPU degradation

| Parameter | Symbol | Value | Units | CLI flag | Description |
|---|---|---|---|---|---|
| Abiotic hydrolysis probability | P<sub>hyd</sub> | 0.012 | MCS⁻¹ | `-prob_tpu` | Temperature-independent hydrolytic removal |
| Co-degradation constant | r<sub>codeg</sub> | 1.2 | (-) | `-codeg_rate` | Enzymatic co-degradation rate (Eq. 14) |
| Front-advance exponent | p<sub>codeg</sub> | 2.0 | (-) | `-codeg_pow` | Activation exponent on front advance (Eq. 14) |
| Co-degradation gate | — | 0.85 | (-) | `-codeg_gate` | Hard p<sub>cf</sub> threshold; co-degradation is exactly zero below it |
| Local co-metabolisation | cometab | 0.20 | (-) | `-cometab` | Loss of TPU released by erosion of the neighbouring PHBV matrix |
| Enzyme retention | λ<sub>E</sub> | 0.95 | MCS⁻¹ | `-enzyme_decay` | Enzyme decay per Monte Carlo step |
| PHBV/TPU ratio cap | — | 3.0 | (-) | — | Saturation of the composition ratio (Eq. 15) |
| Accessibility reference | — | 0.35 | (-) | — | Reference accessibility (Eq. 16) |
| Late TPU boost | — | 0.06 | (-) | `-tpu_late_boost` | Additional removal once p<sub>cf</sub> ≥ 0.85 |
| Late onset | — | 0.85 | (-) | `-late_onset` | p<sub>cf</sub> at which the late boost activates |

## Percolation regime *(contribution of this work)*

| Parameter | Symbol | Value | Units | CLI flag | Description |
|---|---|---|---|---|---|
| Percolation thresholds | — | 0.45–0.55 | (-) | `-codeg_thr_lo`, `-codeg_thr` | Linear ramp of the percolation degree; the 50/50 blend maps to perc = 0.5 |
| Saturation | s | 0.85 | (-) | `-perc_sat` | Maximum fraction of TPU treated as reachable in the partial regime |
| Trapped-collapse scale | — | 0.0 | (-) | `-trap_collapse_scale` | Non-percolating TPU is subject to base hydrolysis only, producing the plateau |
| Co-degradation cutoff | — | 0.94 | (-) | `-partial_codeg_hicut` | p<sub>cf</sub> above which reachable-TPU co-degradation ceases |

This block produces the transition between complete and incomplete
disintegration. The saturation parameter `perc_sat` is the parameter that the
Morris screening identifies as distinctively influential for the 50/50 blend.

## Composition-selective collapse kinetics *(contribution of this work)*

| Parameter | Symbol | Value | Units | CLI flag | Description |
|---|---|---|---|---|---|
| Collapse acceleration | — | 32 | (-) | `-collapse_accel` | Global intensity of the late acceleration |
| Base acceleration threshold | ac<sub>thr</sub> | 0.35 | (-) | `-accel_thr` | Degradation fraction above which acceleration begins |
| Threshold ramp intercept | HI | 0.50 | (-) | `-accel_thr_hi` | Intercept of ac<sub>thr</sub>(w<sub>TPU</sub>) in the full regime |
| Threshold ramp slope | — | 0.375 | (-) | `-accel_thr_slope` | Slope of ac<sub>thr</sub>(w<sub>TPU</sub>) |
| Neat-PHBV base scale | — | 0.737 | (-) | `-pure_collapse_scale` | Reduces base erosion for the 100/0 composition only |
| Neat-PHBV acceleration scale | — | 0.25 | (-) | `-pure_accel_scale` | Re-tunes acceleration for the 100/0 composition only |

Decoupling base erosion from late acceleration is what resolves the
start-up/completion tension inherent to surface-erosion models.

## Surface erosion and fragmentation

| Parameter | Value | Units | CLI flag | Description |
|---|---|---|---|---|
| Surface-only mode | 1 (on) | (-) | `-surface_only` | Restricts degradation to the advancing front |
| Surface retardation strength | 4 | (-) | `-surf_retard` | Retardation of the collapse rate with TPU fraction |
| Surface retardation exponent | 1.5 | (-) | `-surf_exp` | Exponent on w<sub>TPU</sub> in the retardation term |
| Surface retardation threshold | 0.45 | (-) | `-surf_thr` | Retardation applies only below this TPU fraction |
| Fragmentation rate | see source | (-) | `-frag_rate` | Mechanical break-up into fragments below 2 mm |
| Fragmentation threshold | see source | (-) | `-frag_thr` | Integrity level at which fragmentation activates |

## Morphology generation

| Parameter | Value | Units | CLI flag | Description |
|---|---|---|---|---|
| RSA mean domain radius | see source | voxels | `-rsa_rmean` | Mean radius of the dispersed TPU domains |
| RSA radius dispersion | see source | voxels | `-rsa_sigma` | Standard deviation of the domain radius distribution |
| Co-continuous mode | off | — | `-cocontinuous` | Alternative to sea-island RSA morphology |
| Morphology exponent | 1.2 | (-) | `-exp_morf` | Exponent on the morphological accessibility term |

RSA parameters were calibrated against SEM micrographs of the blends. After
generation, connectivity of the PHBV phase is audited by a breadth-first search
over 6-connected PHBV voxels seeded on the z = 0 face.

## Numerical settings

| Parameter | Value | Description |
|---|---|---|
| Time step | 0.16 d | One Monte Carlo step |
| Reference lattice | 100 × 100 × 20 voxels | 10 × 10 × 0.2 mm specimen |
| Sensitivity lattice | 50 × 50 × 10 voxels | Reduced lattice for Morris screening |
| Monte Carlo amplification | 20.0 | `-mc_amp`; scales acceptance probabilities |
| Moisture diffusion probability | 0.98 | Jacobi diffusion acceptance, moisture |
| Biomass diffusion probability | 0.90 | Jacobi diffusion acceptance, biomass |
| Transfer fraction | 0.12 | Fraction transferred per accepted diffusion event |
| RNG | ran3 (Numerical Recipes) | Seeded by `-seed`; governs morphology and acceptance trials |

## Environment

| Parameter | Value | CLI flag | Description |
|---|---|---|---|
| Composting | 58 °C, pH 7.0 | `-compost` | ISO 20200 conditions |
| Temperature override | — | `-temp <T>` | Virtual temperature experiments |
| Air | variable RH | `-aire <RH>` | Alternative environment (not used in the manuscript) |
| Water | — | `-agua` | Alternative environment (not used in the manuscript) |

Temperature enters through the cardinal temperature model with inflection
(CTMI, Rosso et al. 1993), which scales the biotic pathway only. Abiotic TPU
hydrolysis is deliberately kept temperature-independent; the virtual temperature
experiments exploit this to validate the biotic/abiotic mechanistic separation.
