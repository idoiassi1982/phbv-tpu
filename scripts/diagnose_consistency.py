#!/usr/bin/env python3
"""
diagnose_consistency.py - Localiza discrepancias entre analyze.py (Tabla 2) y
replicate_stats.py (Tabla 3).

Por construccion matematica (desigualdad de Jensen), el RMSE de la curva promedio
no puede superar la media cuadratica de los RMSE por replica. Si lo hace, los dos
scripts estan leyendo datos distintos o promediando de forma inconsistente.

Este script recalcula ambas magnitudes desde cero, por composicion, e imprime:
  - cuantos ficheros encuentra y su ultimo dia simulado
  - los valores de cada replica en los 5 dias de comparacion
  - la media por las dos rutas (directa y via rejilla)
  - el RMSE por las dos rutas y la cota de Jensen

Uso:
    python diagnose_consistency.py              # todas las composiciones
    python diagnose_consistency.py --comp 80/20 # solo una, con detalle por replica
"""
import argparse, csv, glob, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, "results", "raw")
EXPCSV = os.path.join(ROOT, "data", "experimental_real.csv")

DAYS_EXP = [20, 28, 34, 36, 41]
COMPS = [1.00, 0.95, 0.90, 0.80, 0.70, 0.60, 0.50, 0.00]
LABEL = {1.00: "100/0", 0.95: "95/5", 0.90: "90/10", 0.80: "80/20",
         0.70: "70/30", 0.60: "60/40", 0.50: "50/50", 0.00: "0/100"}
FLABEL = {1.00: "100_0", 0.95: "95_5", 0.90: "90_10", 0.80: "80_20",
          0.70: "70_30", 0.60: "60_40", 0.50: "50_50", 0.00: "0_100"}
GRID = np.round(np.arange(0.0, 41.0001, 0.2), 3)


def read_curve(path):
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
    data = {c: {} for c in COMPS}
    with open(EXPCSV) as f:
        rdr = csv.reader(f, delimiter=";")
        cols = {c.strip(): i for i, c in enumerate(next(rdr))}
        for r in rdr:
            if not r or not r[0].strip():
                continue
            day = int(float(r[cols["Days"]]))
            for c in COMPS:
                data[c][day] = float(r[cols["PHBV_" + FLABEL[c]]])
    return {c: np.array([data[c][d] for d in DAYS_EXP]) for c in COMPS}


def rmse(a, b):
    return float(np.sqrt(np.mean((np.asarray(a) - np.asarray(b)) ** 2)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--comp", default=None, help="p.ej. 80/20")
    args = ap.parse_args()

    if not os.path.isdir(RAW):
        sys.exit(f"No existe {RAW}")
    exp = load_experimental()

    print(f"\nDirectorio: {RAW}")
    print(f"Ficheros .txt totales: {len(glob.glob(os.path.join(RAW, '*.txt')))}\n")

    hdr = (f"{'Comp.':7s}{'n':>4s}{'T2 directa':>11s}{'T2 rejilla':>11s}"
           f"{'T3 media':>10s}{'Jensen':>9s}  estado")
    print(hdr); print("-" * len(hdr))

    for c in COMPS:
        label = LABEL[c]
        if args.comp and label != args.comp:
            continue
        files = sorted(glob.glob(os.path.join(RAW, f"{FLABEL[c]}__seed*.txt")))
        if not files:
            print(f"{label:7s}  sin ficheros")
            continue

        curves, seeds, ends = [], [], []
        for fp in files:
            d, g = read_curve(fp)
            if len(d) == 0:
                print(f"  AVISO: {os.path.basename(fp)} vacio")
                continue
            m = re.search(r"__seed(\d+)\.txt$", os.path.basename(fp))
            seeds.append(int(m.group(1)) if m else -1)
            curves.append((d, g)); ends.append(d[-1])

        # Ruta A: interpolar cada replica directamente en los 5 dias, luego promediar
        per_rep = np.array([np.interp(DAYS_EXP, d, g, left=0.0, right=g[-1])
                            for d, g in curves])
        m5_dir = per_rep.mean(axis=0)
        # Ruta B: interpolar en la rejilla, promediar, luego evaluar en los 5 dias
        stacked = np.array([np.interp(GRID, d, g, left=0.0, right=g[-1])
                            for d, g in curves])
        m5_grid = np.interp(DAYS_EXP, GRID, stacked.mean(axis=0))

        e5 = exp[c]
        r_dir, r_grid = rmse(m5_dir, e5), rmse(m5_grid, e5)
        per_rep_rmse = np.array([rmse(row, e5) for row in per_rep])
        t3_mean = float(per_rep_rmse.mean())
        bound = float(np.sqrt(np.mean(per_rep_rmse ** 2)))
        ok = "OK" if max(r_dir, r_grid) <= bound + 1e-6 else "INCONSISTENTE"

        print(f"{label:7s}{len(curves):4d}{r_dir:11.3f}{r_grid:11.3f}"
              f"{t3_mean:10.3f}{bound:9.3f}  {ok}")

        if args.comp:
            print(f"\n  Ultimo dia simulado: min={min(ends):.2f}  max={max(ends):.2f}")
            print(f"  Dias de comparacion: {DAYS_EXP}")
            print(f"  Experimental:        {e5}")
            print(f"\n  {'semilla':>8s} " +
                  " ".join(f"{'d'+str(d):>8s}" for d in DAYS_EXP) +
                  f" {'RMSE':>8s} {'fin':>7s}")
            for s, row, rr, en in zip(seeds, per_rep, per_rep_rmse, ends):
                print(f"  {s:8d} " + " ".join(f"{v:8.3f}" for v in row) +
                      f" {rr:8.3f} {en:7.2f}")
            print(f"\n  {'media dir':>8s} " + " ".join(f"{v:8.3f}" for v in m5_dir))
            print(f"  {'media rej':>8s} " + " ".join(f"{v:8.3f}" for v in m5_grid))
            print(f"  {'delta':>8s} " +
                  " ".join(f"{a-b:8.3f}" for a, b in zip(m5_dir, m5_grid)))
            print(f"\n  RMSE ruta directa = {r_dir:.4f}")
            print(f"  RMSE ruta rejilla = {r_grid:.4f}")
            print(f"  Cota de Jensen    = {bound:.4f}")
            if max(r_dir, r_grid) > bound + 1e-6:
                j = int(np.argmax((m5_dir - e5) ** 2))
                print(f"\n  El dia que mas pesa es d{DAYS_EXP[j]}: "
                      f"modelo {m5_dir[j]:.3f} vs exp {e5[j]:.1f} "
                      f"(residuo {m5_dir[j]-e5[j]:+.3f})")
                print("  Compara ese valor con la columna correspondiente arriba: si la "
                      "media no cae\n  dentro del rango de las replicas, el promediado "
                      "esta mezclando datos distintos.")

    print()


if __name__ == "__main__":
    main()
