#!/usr/bin/env python3
"""
analyze.py - Analiza las simulaciones y calcula el RMSE por composicion y global.

Lee las curvas crudas de results/raw/<comp>__seed<seed>.txt (generadas por
run_all.py), promedia sobre semillas, interpola la desintegracion en los dias
experimentales (20, 28, 34, 36, 41) y la compara con data/experimental_real.csv.

Produce:
  - Tabla de resultados por consola (modelo vs experimental, error, RMSE).
  - results/model_daily.csv      -> curva simulada media (todos los dias) por comp
  - results/comparison_5pt.csv   -> comparacion en los 5 dias experimentales
  - results/rmse_summary.csv     -> RMSE por composicion + global + honesto

Uso:
    python3 analyze.py
"""
import os, glob, csv, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW  = os.path.join(ROOT, "results", "raw")
OUT  = os.path.join(ROOT, "results")
EXPCSV = os.path.join(ROOT, "data", "experimental_real.csv")

DAYS_EXP = [20, 28, 34, 36, 41]        # dias post-fase de retardo
COMPS = [1.00, 0.95, 0.90, 0.80, 0.70, 0.60, 0.50, 0.00]
LABEL = {1.00: "100/0", 0.95: "95/5", 0.90: "90/10", 0.80: "80/20",
         0.70: "70/30", 0.60: "60/40", 0.50: "50/50", 0.00: "0/100"}
FLABEL = {1.00: "100_0", 0.95: "95_5", 0.90: "90_10", 0.80: "80_20",
          0.70: "70_30", 0.60: "60_40", 0.50: "50_50", 0.00: "0_100"}
# Puntos marcados como artefacto experimental (no fiables) -> RMSE "honesto"
NOISE = {("95/5", 28), ("80/20", 20)}
# Rejilla temporal comun para promediar replicas y exportar curvas (paso 0.2 d)
GRID = np.round(np.arange(0.0, 41.0001, 0.2), 3)

def read_curve(path):
    """Devuelve (dias, degr%) de un .txt del modelo (columnas tab: MCS Dias Vox PHBV TPU Degr% ...)."""
    dias, degr = [], []
    with open(path) as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            p = line.split("\t")
            if len(p) < 6:
                continue
            try:
                dias.append(float(p[1])); degr.append(float(p[5]))
            except ValueError:
                continue
    return np.array(dias), np.array(degr)

def load_experimental():
    exp = {}
    with open(EXPCSV) as f:
        rdr = csv.reader(f, delimiter=";")
        header = next(rdr)
        cols = {c.strip(): i for i, c in enumerate(header)}
        colmap = {1.00: "PHBV_100_0", 0.95: "PHBV_95_5", 0.90: "PHBV_90_10",
                  0.80: "PHBV_80_20", 0.70: "PHBV_70_30", 0.60: "PHBV_60_40",
                  0.50: "PHBV_50_50", 0.00: "PHBV_0_100"}
        rows = [r for r in rdr if r and r[0].strip()]
    # releer para mapear por dia
    data = {c: {} for c in COMPS}
    with open(EXPCSV) as f:
        rdr = csv.reader(f, delimiter=";")
        header = next(rdr); cols = {c.strip(): i for i, c in enumerate(header)}
        for r in rdr:
            if not r or not r[0].strip():
                continue
            day = int(float(r[cols["Days"]]))
            for c in COMPS:
                data[c][day] = float(r[cols[colmap[c]]])
    for c in COMPS:
        exp[c] = [data[c][d] for d in DAYS_EXP]
    return exp

def main():
    if not os.path.isdir(RAW) or not glob.glob(os.path.join(RAW, "*.txt")):
        sys.exit(f"No hay resultados en {RAW}. Ejecuta antes:  python3 scripts/run_all.py")

    exp = load_experimental()
    model_daily = {}       # comp -> (dias_ref, degr_media)
    model_5pt   = {}       # comp -> array(5) interpolado
    per_comp    = {}       # comp -> (rmse, model5, exp5)
    all_sq = []; hon_sq = []

    for c in COMPS:
        files = sorted(glob.glob(os.path.join(RAW, f"{FLABEL[c]}__seed*.txt")))
        if not files:
            print(f"  AVISO: sin ficheros para {LABEL[c]} (se omite)")
            continue
        curves = [read_curve(fp) for fp in files]
        # Rejilla comun FIJA de 0 a 41 dias. No se toma la del primer fichero: las
        # corridas que alcanzan el 100% terminan antes, y usar la rejilla de una
        # replica arbitraria truncaba la curva promedio de TODAS las demas, dejando
        # los dias finales congelados en el ultimo valor comun (sesgo a la baja en
        # las composiciones que completan, p.ej. 80/20 y 70/30).
        # Cada replica se rellena por la derecha con SU propio valor final.
        stacked = [np.interp(GRID, d, g, left=0.0, right=g[-1]) for d, g in curves]
        mean_curve = np.mean(stacked, axis=0)
        model_daily[c] = (GRID, mean_curve)
        # interpolacion en los 5 dias experimentales
        m5 = np.interp(DAYS_EXP, GRID, mean_curve)
        model_5pt[c] = m5
        e5 = np.array(exp[c], dtype=float)
        sq = (m5 - e5) ** 2
        rmse = float(np.sqrt(np.mean(sq)))
        per_comp[c] = (rmse, m5, e5)
        all_sq.extend(sq.tolist())
        for idx, day in enumerate(DAYS_EXP):
            if (LABEL[c], day) not in NOISE:
                hon_sq.append(sq[idx])

    all_sq = [float(x) for x in all_sq]
    hon_sq = [float(x) for x in hon_sq]
    g = (sum(all_sq) / len(all_sq)) ** 0.5 if all_sq else float("nan")
    ghon = (sum(hon_sq) / len(hon_sq)) ** 0.5 if hon_sq else float("nan")

    # ---- tabla por consola ----
    print("\n" + "=" * 78)
    print("  RESULTADOS: modelo (media de semillas) vs experimental  [% desintegracion]")
    print("=" * 78)
    hdr = f"  {'Comp.':6s} " + " ".join(f"{'d'+str(d):>6s}" for d in DAYS_EXP) + f"  {'RMSE':>6s}"
    print(hdr); print("  " + "-" * (len(hdr) - 2))
    for c in COMPS:
        if c not in per_comp:
            continue
        rmse, m5, e5 = per_comp[c]
        vals = " ".join(f"{v:6.1f}" for v in m5)
        print(f"  {LABEL[c]:6s} {vals}  {rmse:6.2f}")
    print("  " + "-" * (len(hdr) - 2))
    print(f"  RMSE GLOBAL           = {g:.3f}  ({len(all_sq)} puntos)")
    print(f"  RMSE HONESTO          = {ghon:.3f}  (sin 95/5 d28 y 80/20 d20)")
    print("=" * 78 + "\n")

    # ---- CSV: curvas diarias medias (para las figuras) ----
    os.makedirs(OUT, exist_ok=True)
    # Las curvas ya estan en la rejilla comun GRID; no hace falta resamplear.
    grid = GRID
    resampled = {c: model_daily[c][1] for c in COMPS if c in model_daily}
    with open(os.path.join(OUT, "model_daily.csv"), "w", newline="") as f:
        w = csv.writer(f)
        cols = [c for c in COMPS if c in resampled]
        w.writerow(["day"] + [LABEL[c] for c in cols])
        for i, day in enumerate(grid):
            w.writerow([f"{day:.2f}"] + [f"{resampled[c][i]:.3f}" for c in cols])
    # ---- CSV: comparacion 5 puntos ----
    with open(os.path.join(OUT, "comparison_5pt.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["comp", "day", "model", "exp", "error", "is_noise"])
        for c in COMPS:
            if c not in per_comp:
                continue
            _, m5, e5 = per_comp[c]
            for idx, day in enumerate(DAYS_EXP):
                w.writerow([LABEL[c], day, f"{m5[idx]:.2f}", f"{e5[idx]:.1f}",
                            f"{m5[idx]-e5[idx]:.2f}",
                            int((LABEL[c], day) in NOISE)])
    # ---- CSV: resumen RMSE ----
    with open(os.path.join(OUT, "rmse_summary.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["comp", "rmse"])
        for c in COMPS:
            if c in per_comp:
                w.writerow([LABEL[c], f"{float(per_comp[c][0]):.3f}"])
        w.writerow(["GLOBAL", f"{float(g):.3f}"])
        w.writerow(["HONESTO", f"{float(ghon):.3f}"])

    print(f"Guardado: {OUT}/model_daily.csv, comparison_5pt.csv, rmse_summary.csv")
    print("Siguiente paso:  python3 scripts/make_figures.py")

if __name__ == "__main__":
    main()
