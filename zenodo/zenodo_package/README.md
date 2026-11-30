# Dataset and Simulation Code — PHBV/TPU Biodegradation Study

## Contents

- `experimental_real.csv` — Experimental biodegradation data (compostability assay,
  ISO 20200, 58 °C) for PHBV/TPU blend films at compositions ranging from 100:0 to
  0:100 (PHBV:TPU), measured over 41 days. Columns are percentage mass loss (0–100)
  for each blend; rows are the sampling day.

- `modelo_v28_baseline.c` — C source code of the voxel-based simulation model used
  to reproduce and predict the biodegradation kinetics of the PHBV/TPU blends. The
  model implements surface erosion, TPU local release, late-stage co-degradation,
  mechanical fragmentation, and a percolation gate, calibrated against
  `experimental_real.csv` (RMSE = 6.37 across 5 seeds / 40 points). Compile with:

  ```
  gcc -O2 -o modelo.c -lm
  ```

  Run with:
  ```
  ./modelo -csv experimental_real.csv -days 41 -compost -phbv F -seed S
  ```
  (see header comments in the source file for the full parameter list and defaults)

## Sample description

Films simulated/tested: 10 × 10 × 0.2 mm, compost conditions, ISO 20200, 58 °C,
41-day assay. Simulation mesh: 100 × 100 × 20 voxels.

## Relation to publication

This dataset and code accompany the manuscript:

> [AUTORES]. [TÍTULO DEL MANUSCRITO]. *Polymers* [AÑO], [VOLUMEN], [PÁGINAS].
> https://doi.org/[DOI cuando esté disponible]

## License

- Data (`experimental_real.csv`): CC-BY 4.0 (recommended)
- Code (`modelo.c`): [elegir licencia, p.ej. MIT o GPL-3.0]

## Contact

[Nombre del investigador correspondiente] — [email]
