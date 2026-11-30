#!/usr/bin/env python3
"""
run_thermal.py - Experimentos virtuales de temperatura (CTMI) sobre el modelo V28.

Corre el modelo a varias temperaturas (opcion -temp) SIN reajustar ningun otro parametro y mide:
  - t50 del PHBV puro (100/0): dia en que alcanza el 50 % de desintegracion.
  - desintegracion del TPU puro (0/100) a dia 41.
Verifica el escalado biotico t50 x f(T) = cte (t50 escala como 1/f(T)) y la independencia
termica de la hidrolisis abiotica del TPU. Usa la malla 100x100x20.

DURACION AUTOMATICA
-------------------
La duracion de cada corrida ya no se fija a mano. Se estima a partir de la propia relacion
que se quiere verificar:

    dias(T) = max(DIAS_MIN, ceil(MARGEN * T50_REF / f(T) / 5) * 5)

Es solo una cota superior para no cortar la corrida antes de alcanzar el 50 %; no condiciona
el resultado, que se mide sobre la curva simulada. Si a alguna temperatura no se alcanza t50,
el script lo avisa y basta con subir --margen. A 15 C la estimacion pide unos 730 dias: es la
corrida larga del barrido.

Requiere: numpy.  Compila el modelo si no existe.

Uso:
    python3 run_thermal.py
    python3 run_thermal.py --temps 37 45 58        # subconjunto
    python3 run_thermal.py --margen 1.8            # mas holgura si falta algun t50
    python3 run_thermal.py --seed 202

Salida: results/thermal_v28.csv  (T, fT, dias, t50_100_0, t50_x_fT, tpu_d41)
"""
import os, sys, math, subprocess, glob, tempfile, shutil, csv, argparse
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC  = os.path.join(ROOT, "src", "modelo_v28_baseline.c")
import sys as _sys
EXE  = os.path.join(ROOT, "modelo.exe" if _sys.platform == "win32" else "modelo")  # .exe en Windows
GEOM = os.path.join(ROOT, "data", "film_100x100x20.csv")
OUT  = os.path.join(ROOT, "results", "thermal_v28.csv")

# Diez temperaturas que cubren todo el rango cardinal, de la region fria (donde el
# escalado 1/f(T) es mas exigente) al descenso post-optimo.
TEMPS_DEFAULT = [15, 20, 25, 30, 37, 45, 52, 58, 64, 68]

# Temperaturas cardinales: deben coincidir con los #define del modelo (src/*.c)
T_MIN, T_OPT, T_MAX = 5.0, 58.0, 70.0

T50_REF  = 28.6   # invariante t50 x f(T), en dias, a la calibracion de referencia
MARGEN   = 1.4    # holgura sobre la estimacion de duracion
DIAS_MIN = 45     # nunca menos de esto (hace falta pasar de d41 para el TPU puro)
DIA_TPU  = 41     # dia al que se mide la desintegracion del TPU puro


def fT(T):
    """Factor CTMI (Rosso et al. 1993). Identico a calcular_factor_temperatura() del modelo."""
    if T <= T_MIN or T >= T_MAX:
        return 0.0
    num = (T - T_MAX) * (T - T_MIN) ** 2
    den = (T_OPT - T_MIN) * ((T_OPT - T_MIN) * (T - T_OPT) - (T_OPT - T_MAX) * (T_OPT + T_MIN - 2 * T))
    if den == 0:
        return 0.0
    f = num / den
    return min(max(f, 0.0), 1.0)


def dias_para(T, margen=MARGEN):
    """Duracion estimada para alcanzar t50 a la temperatura T, redondeada a 5 dias."""
    f = fT(T)
    if f <= 0:
        return None
    return max(DIAS_MIN, int(math.ceil(margen * T50_REF / f / 5.0) * 5))


def ensure():
    if not os.path.exists(EXE):
        print("[gcc] compilando el modelo ...")
        subprocess.run(["gcc", "-O2", "-o", EXE, SRC, "-lm"], check=True)
    if not os.path.exists(GEOM):
        # sys.executable, no "python3": en Windows ese comando no existe
        subprocess.run([_sys.executable, os.path.join(HERE, "make_geometry.py")], check=True)


def sim(phbv, T, days, seed):
    """Corre el modelo y devuelve (t50, desintegracion a DIA_TPU, ultimo dia simulado)."""
    d = tempfile.mkdtemp(prefix="thm_")
    try:
        subprocess.run([EXE, "-csv", GEOM, "-days", str(days), "-compost",
                        "-phbv", f"{phbv:.2f}", "-seed", str(seed), "-temp", str(T)],
                       cwd=d, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=7200)
        cands = glob.glob(os.path.join(d, "Compost_V17_*.txt"))
        if not cands:
            return None, None, None
        dias, degr = [], []
        for line in open(cands[0]):
            if line.startswith("#") or not line.strip():
                continue
            p = line.split("\t")
            if len(p) < 6:
                continue
            try:
                dias.append(float(p[1])); degr.append(float(p[5]))
            except ValueError:
                continue
        if not dias:
            return None, None, None
        dias, degr = np.array(dias), np.array(degr)
        idx = np.where(degr >= 50)[0]
        # Interpolacion lineal en el cruce del 50 %, en vez de tomar el primer punto
        # por encima: a baja temperatura el intervalo entre muestras impresas es grande
        # en dias y quedarse con el primer punto sesgaba t50 al alza.
        if len(idx) == 0:
            t50 = None
        elif idx[0] == 0:
            t50 = float(dias[0])
        else:
            i = idx[0]
            y0, y1 = degr[i - 1], degr[i]
            t50 = (float(dias[i]) if y1 == y0 else
                   float(dias[i - 1] + (50.0 - y0) * (dias[i] - dias[i - 1]) / (y1 - y0)))
        d41 = float(np.interp(DIA_TPU, dias, degr, right=degr[-1]))
        return t50, d41, float(dias[-1])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--temps", type=float, nargs="+", default=TEMPS_DEFAULT,
                    help=f"temperaturas en C (default: {TEMPS_DEFAULT})")
    ap.add_argument("--margen", type=float, default=MARGEN,
                    help=f"holgura sobre la duracion estimada (default {MARGEN})")
    ap.add_argument("--seed", type=int, default=101, help="semilla (default 101)")
    args = ap.parse_args()

    ensure()

    print(f"Barrido termico: {len(args.temps)} temperaturas, semilla {args.seed}")
    print(f"Cardinales del modelo: Tmin={T_MIN} Topt={T_OPT} Tmax={T_MAX} C\n")
    print(f"{'T':>5s} {'f(T)':>7s} {'dias':>6s} {'t50':>8s} {'t50*f(T)':>9s} {'TPU d41':>8s}")
    print("-" * 48)

    rows, faltan = [], []
    for T in args.temps:
        days = dias_para(T, args.margen)
        if days is None:
            print(f"{T:5.0f}  fuera del rango cardinal, se omite")
            continue
        t50, _, fin = sim(1.00, T, days, args.seed)
        _, tpu, _ = sim(0.00, T, max(DIAS_MIN, DIA_TPU), args.seed)
        f = fT(T)
        prod = t50 * f if t50 else None
        ts = f"{t50:8.1f}" if t50 else "       -"
        ps = f"{prod:9.2f}" if prod else "        -"
        print(f"{T:5.0f} {f:7.4f} {days:6d} {ts} {ps} {tpu:8.1f}", flush=True)
        if t50 is None:
            faltan.append((T, days, fin))
        rows.append((T, round(f, 4), days, t50, round(prod, 3) if prod else None,
                     round(tpu, 2)))

    prods = [r[4] for r in rows if r[4]]
    if prods:
        m, s = float(np.mean(prods)), float(np.std(prods))
        print("-" * 48)
        print(f"\n  t50 x f(T) = {m:.2f} +- {s:.2f} dias  (CV {100*s/m:.1f}%, n={len(prods)})")
    tpus = sorted({r[5] for r in rows})
    if tpus:
        print(f"  TPU puro d{DIA_TPU}: {tpus[0]:.1f}"
              + (f" a {tpus[-1]:.1f} %" if len(tpus) > 1 else " % en todas las T")
              + "  -> hidrolisis abiotica, independiente de T")

    if faltan:
        print("\n  AVISO: no se alcanzo el 50 % a estas temperaturas:")
        for T, days, fin in faltan:
            fs = f"{fin:.1f}" if fin else "?"
            print(f"    T={T:.0f} C  (simulados {days} d, la curva llega a d{fs})")
        print(f"  Relanza con --margen {args.margen + 0.4:.1f}")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["T", "fT", "dias", "t50_100_0", "t50_x_fT", "tpu_d41"])
        for r in rows:
            w.writerow(r)
    print(f"\nGuardado {OUT}")
    print("Siguiente:  python3 scripts/make_figures.py  (genera la figura termica)")


if __name__ == "__main__":
    main()
