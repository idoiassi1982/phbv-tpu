#!/usr/bin/env python3
"""
replicate_stats.py - Variabilidad estocastica entre replicas (Tabla 3 del manuscrito).

A diferencia de analyze.py, que PROMEDIA las curvas de las semillas y luego calcula
un unico RMSE por composicion, este script calcula el RMSE de CADA replica por
separado frente al experimental y reporta sus estadisticos:

    media, desviacion tipica, coeficiente de variacion (CV) y rango

por composicion y de forma global. La distincion importa: el RMSE de la curva media
y la media de los RMSE por replica no son la misma magnitud, y el manuscrito reporta
ambas (la primera en la Tabla 2, la segunda en la Tabla 3).

El RMSE global por replica se calcula agrupando los 40 puntos (8 composiciones x 5
dias) de esa misma semilla, de modo que cada replica global es una realizacion
completa e independiente del experimento virtual.

Lee results/raw/<comp>__seed<seed>.txt (generados por run_all.py).

Uso:
    python3 replicate_stats.py

Salida:
  - Tabla por consola (Tabla 3)
  - results/replicate_stats.csv   -> estadisticos por composicion + global
  - results/replicate_rmse.csv    -> RMSE individual de cada replica (dato crudo)
"""
import os, re, glob, csv, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW  = os.path.join(ROOT, "results", "raw")
OUT  = os.path.join(ROOT, "results")
EXPCSV = os.path.join(ROOT, "data", "experimental_real.csv")

DAYS_EXP = [20, 28, 34, 36, 41]
COMPS = [1.00, 0.95, 0.90, 0.80, 0.70, 0.60, 0.50, 0.00]
LABEL = {1.00: "100/0", 0.95: "95/5", 0.90: "90/10", 0.80: "80/20",
         0.70: "70/30", 0.60: "60/40", 0.50: "50/50", 0.00: "0/100"}
FLABEL = {1.00: "100_0", 0.95: "95_5", 0.90: "90_10", 0.80: "80_20",
          0.70: "70_30", 0.60: "60_40", 0.50: "50_50", 0.00: "0_100"}
EXPCOL = {c: "PHBV_" + FLABEL[c] for c in COMPS}


def read_curve(path):
    """Devuelve (dias, degr%) de un .txt del modelo."""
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
    """Devuelve {comp: array(5)} con los valores experimentales en DAYS_EXP."""
    data = {c: {} for c in COMPS}
    with open(EXPCSV) as f:
        rdr = csv.reader(f, delimiter=";")
        header = next(rdr)
        cols = {c.strip(): i for i, c in enumerate(header)}
        for r in rdr:
            if not r or not r[0].strip():
                continue
            day = int(float(r[cols["Days"]]))
            for c in COMPS:
                data[c][day] = float(r[cols[EXPCOL[c]]])
    return {c: np.array([data[c][d] for d in DAYS_EXP], dtype=float) for c in COMPS}


def sample_curve(path):
    """Interpola la curva de una replica en los 5 dias de comparacion."""
    dias, degr = read_curve(path)
    if len(dias) == 0:
        return None
    # Las corridas que alcanzan el 100% terminan antes: se mantiene el valor final.
    return np.interp(DAYS_EXP, dias, degr, left=0.0, right=degr[-1])


def rmse(sim, exp):
    return float(np.sqrt(np.mean((np.asarray(sim) - np.asarray(exp)) ** 2)))


def stats(vals):
    """media, sd (n-1), CV%, min, max."""
    v = np.asarray(vals, dtype=float)
    mean = float(v.mean())
    sd = float(v.std(ddof=1)) if v.size > 1 else 0.0
    cv = 100.0 * sd / mean if mean else float("nan")
    return mean, sd, cv, float(v.min()), float(v.max())


def main():
    if not os.path.isdir(RAW) or not glob.glob(os.path.join(RAW, "*.txt")):
        sys.exit(f"No hay resultados en {RAW}. Ejecuta antes:  python3 scripts/run_all.py")

    exp = load_experimental()

    # per_seed[comp][seed] = RMSE de esa replica
    per_seed = {c: {} for c in COMPS}
    curves = {c: {} for c in COMPS}     # para el global agrupado

    for c in COMPS:
        for path in sorted(glob.glob(os.path.join(RAW, f"{FLABEL[c]}__seed*.txt"))):
            m = re.search(r"__seed(\d+)\.txt$", os.path.basename(path))
            if not m:
                continue
            seed = int(m.group(1))
            s5 = sample_curve(path)
            if s5 is None:
                print(f"  AVISO: curva vacia en {os.path.basename(path)} (se omite)")
                continue
            curves[c][seed] = s5
            per_seed[c][seed] = rmse(s5, exp[c])

    present = [c for c in COMPS if per_seed[c]]
    if not present:
        sys.exit("No se pudo leer ninguna replica.")

    # ---- RMSE global por replica: 40 puntos de la misma semilla ----
    seeds_all = sorted(set.intersection(*[set(curves[c]) for c in present]))
    global_rmse = {}
    for s in seeds_all:
        sim = np.concatenate([curves[c][s] for c in present])
        ref = np.concatenate([exp[c] for c in present])
        global_rmse[s] = rmse(sim, ref)

    # ---- tabla por consola ----
    print("\n" + "=" * 78)
    print("  TABLA 3 - Variabilidad estocastica entre replicas independientes")
    print("=" * 78)
    print(f"  {'Comp.':7s} {'n':>3s} {'RMSE med':>9s} {'SD':>7s} {'CV%':>7s} "
          f"{'min':>7s} {'max':>7s}")
    print("  " + "-" * 60)
    rows = []
    for c in present:
        vals = list(per_seed[c].values())
        mean, sd, cv, lo, hi = stats(vals)
        rows.append([LABEL[c], len(vals), mean, sd, cv, lo, hi])
        print(f"  {LABEL[c]:7s} {len(vals):3d} {mean:9.2f} {sd:7.2f} {cv:7.1f} "
              f"{lo:7.2f} {hi:7.2f}")
    print("  " + "-" * 60)
    if len(seeds_all) > 1:
        mean, sd, cv, lo, hi = stats(list(global_rmse.values()))
        rows.append(["GLOBAL", len(seeds_all), mean, sd, cv, lo, hi])
        print(f"  {'GLOBAL':7s} {len(seeds_all):3d} {mean:9.2f} {sd:7.2f} {cv:7.1f} "
              f"{lo:7.2f} {hi:7.2f}")
    print("=" * 78)
    print("  RMSE medio de las replicas (arriba) frente al RMSE de la curva promedio")
    print("  (Tabla 2, analyze.py): son magnitudes distintas y no tienen por que")
    print("  coincidir; su proximidad indica que la curva promedio es estable.\n")

    # ---- CSV ----
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "replicate_stats.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["comp", "n_replicas", "rmse_mean", "rmse_sd", "cv_pct",
                    "rmse_min", "rmse_max"])
        for r in rows:
            w.writerow([r[0], r[1], f"{r[2]:.3f}", f"{r[3]:.3f}",
                        f"{r[4]:.1f}", f"{r[5]:.3f}", f"{r[6]:.3f}"])

    with open(os.path.join(OUT, "replicate_rmse.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["comp", "seed", "rmse"])
        for c in present:
            for s in sorted(per_seed[c]):
                w.writerow([LABEL[c], s, f"{per_seed[c][s]:.3f}"])
        for s in seeds_all:
            w.writerow(["GLOBAL", s, f"{global_rmse[s]:.3f}"])

    print(f"Guardado: {OUT}/replicate_stats.csv, replicate_rmse.csv")
    print("Siguiente paso:  python3 scripts/make_figures.py")


if __name__ == "__main__":
    main()
