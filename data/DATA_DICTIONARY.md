# Data dictionary — `experimental_real.csv`

## File description

Reference experimental disintegration data for eight PHBV/TPU blend compositions
tested under ISO 20200 laboratory-scale composting conditions. These values are
the calibration and validation target of the Monte Carlo model.

| Property | Value |
|---|---|
| Format | Delimited text (CSV) |
| Delimiter | Semicolon (`;`) |
| Decimal separator | Point (`.`) |
| Line terminator | CRLF |
| Encoding | UTF-8 |
| Header row | Yes (row 1) |
| Rows of data | 8 |
| Columns | 9 |
| Missing values | None |

## Variables

| Column | Name | Type | Units | Description |
|---|---|---|---|---|
| 1 | `Days` | integer | d | Time elapsed since the start of the composting test |
| 2 | `PHBV_100_0` | integer | % | Disintegration degree, neat PHBV |
| 3 | `PHBV_95_5` | integer | % | Disintegration degree, 95/5 PHBV/TPU blend |
| 4 | `PHBV_90_10` | integer | % | Disintegration degree, 90/10 PHBV/TPU blend |
| 5 | `PHBV_80_20` | integer | % | Disintegration degree, 80/20 PHBV/TPU blend |
| 6 | `PHBV_70_30` | integer | % | Disintegration degree, 70/30 PHBV/TPU blend |
| 7 | `PHBV_60_40` | integer | % | Disintegration degree, 60/40 PHBV/TPU blend |
| 8 | `PHBV_50_50` | integer | % | Disintegration degree, 50/50 PHBV/TPU blend |
| 9 | `PHBV_0_100` | integer | % | Disintegration degree, neat TPU |

Composition labels follow the convention `PHBV_<PHBV wt%>_<TPU wt%>`.

**Disintegration degree** is defined per ISO 20200 as the percentage of the
initial dry mass of test specimen that no longer passes the sieve retention
criterion (fragments below 2 mm are counted as disintegrated). Values are bounded
in [0, 100]; 100 denotes complete disintegration.

## Sampling schedule

Specimens were retrieved at days 0, 6, 13, 20, 28, 34, 36 and 41. These eight
days define the comparison points used for all RMSE calculations
(8 days × 8 compositions = 64 nominal points; the manuscript reports 40 points
after excluding the days at which every composition reads exactly zero or
saturates identically — see `docs/reproduction_guide.md`).

## Test conditions

| Parameter | Value |
|---|---|
| Standard | ISO 20200 (laboratory-scale simulated composting) |
| Temperature | 58 °C |
| Duration | 41 days |
| Specimen geometry | 10 × 10 × 0.2 mm film |
| Matrix | Synthetic solid waste per ISO 20200 |

`[VERIFICAR]` Confirm the moisture content, aeration regime, inoculum source and
number of experimental replicates from the source publication and record them
here — reviewers and reusers will look for them.

## Provenance

These values were **digitised from a published figure**; they are not original
measurements produced by the authors of this deposit.

**Source publication**

> Martínez-Abad, A.; González-Ausejo, J.; Lagarón, J.M.; Cabedo, L.
> *Biodegradable Poly(3-hydroxybutyrate-co-3-hydroxyvalerate)/Thermoplastic
> Polyurethane Blends with Improved Mechanical and Barrier Performance.*
> Polymer Degradation and Stability **2016**, 132, 52–61.
> doi:[10.1016/j.polymdegradstab.2016.03.039](https://doi.org/10.1016/j.polymdegradstab.2016.03.039)

| Item | Value |
|---|---|
| Source figure | `[VERIFICAR — figure number and panel]` |
| Digitisation tool | `[VERIFICAR — e.g. WebPlotDigitizer 4.6]` |
| Digitisation date | `[VERIFICAR]` |

**Uncertainty introduced by digitisation.** Values are reported as integers.
Reading error is estimated at `[VERIFICAR — e.g. ±1–2 percentage points]`,
which is small relative to the model's global RMSE of 3.92 % but should be
considered when interpreting individual point-wise errors.

**Copyright and redistribution.** Copyright in the source publication and its
figures remains with Elsevier. Only the digitised numerical values are
redistributed in this deposit; the source figure image is deliberately **not**
included. Anyone reusing these data must cite the original publication in
addition to this deposit.

## Known irregularities

Two experimental points deviate from the trend of their neighbouring
compositions and are flagged in the analysis scripts (`OUTLIERS` in
`code/analyze_rmse.py`):

| Composition | Day | Note |
|---|---|---|
| `PHBV_95_5` | 28 | Reads below both the 100/0 and 90/10 neighbours |
| `PHBV_80_20` | 20 | Reads above the trend of adjacent compositions |

Both are retained in the published table for transparency and excluded only from
the secondary "honest" RMSE (2.50 % versus 3.92 % global).
