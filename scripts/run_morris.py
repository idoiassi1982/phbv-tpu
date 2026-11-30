#!/usr/bin/env python3
"""
run_morris.py - Analisis de sensibilidad de Morris (efectos elementales) sobre el modelo V28.

Varia 13 parametros (que abarcan todos los componentes del modelo) en +-50% en torno a su
valor calibrado (recortado en el tope fisico para las cuatro magnitudes acotadas en 1.0) y calcula, para cuatro composiciones representativas (100/0, 80/20, 50/50,
0/100), los estadisticos de Morris mu* (influencia global) y sigma (interacciones/no linealidad).
Metrica: % de desintegracion a dia 28 (region sensible de la curva).
Dominio reducido 50x50x10 voxeles (se genera aqui si no existe) para acelerar (~0.7 s/run).

Requiere: numpy, SALib  (pip install numpy SALib).  Compila el modelo si no existe.

Uso:
    python3 run_morris.py                 # 4 comps (~7 min, ~560 simulaciones)
    python3 run_morris.py --comp 50/50    # solo una composicion
    python3 run_morris.py --traj 12       # mas trayectorias (mas robusto, mas lento)
    python3 run_morris.py --pool 80       # pool mayor para la optimizacion espacial

Salida: results/morris_v28.csv  (comp, param, mu_star, sigma)
"""
import os, sys, subprocess, glob, tempfile, shutil, csv, argparse
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC  = os.path.join(ROOT, "src", "modelo_v28_baseline.c")
import sys as _sys
EXE  = os.path.join(ROOT, "modelo.exe" if _sys.platform == "win32" else "modelo")  # .exe en Windows
GEOM = os.path.join(ROOT, "data", "film_50x50x10.csv")
OUT  = os.path.join(ROOT, "results", "morris_v28.csv")
METRIC_DAY = 28

# 13 parametros: (nombre, flag, valor_base, tope_fisico)
# Los limites del cribado son +-50% del valor calibrado, recortados por arriba en el
# tope fisico cuando la magnitud esta acotada (fracciones y factores de retencion en 1.0).
# El tope se aplica a cuatro parametros: r_colapso_PHBV, lambda_E, perc_sat y codeg_gate.
# Ninguno requiere tope inferior: el -50% es fisicamente valido en los trece.
PARAMS = [
    ("mu_PHBV",        "-mu_phbv",            1.55,  None),  # cinetica Monod PHBV
    ("KS_PHBV",        "-ks_phbv",            0.35,  None),
    ("P_hyd",          "-prob_tpu",           0.012, None),  # hidrolisis abiotica TPU
    ("r_colapso_TPU",  "-tpu_collapse_rate",  0.28,  None),
    ("r_codeg",        "-codeg_rate",         1.2,   None),  # co-degradacion enzimatica
    ("r_colapso_PHBV", "-s_collapse_rate",    0.95,  1.0),   # tasa tipo probabilidad
    ("acel_colapso",   "-collapse_accel",    32.0,   None),  # aceleracion V28
    ("cometab",        "-cometab",            0.20,  None),
    ("lambda_E",       "-enzyme_decay",       0.95,  1.0),   # retencion por MCS
    ("k_retard",       "-surf_retard",        4.0,   None),
    ("alpha_MC",       "-mc_amp",            20.0,   None),
    ("perc_sat",       "-perc_sat",           0.85,  1.0),   # fraccion alcanzable
    ("codeg_gate",     "-codeg_gate",         0.85,  1.0),   # umbral sobre pcf en [0,1]
]
VARIACION = 0.50   # +-50% en torno al valor calibrado

def bounds_of(base, cap):
    """Limites +-50% del valor base, recortados por arriba en el tope fisico."""
    lo = base * (1.0 - VARIACION)
    hi = base * (1.0 + VARIACION)
    if cap is not None:
        hi = min(hi, cap)
    return [lo, hi]

NAMES  = [p[0] for p in PARAMS]
BOUNDS = [bounds_of(p[2], p[3]) for p in PARAMS]
COMPS = [(1.00, "100/0"), (0.80, "80/20"), (0.50, "50/50"), (0.00, "0/100")]

def ensure_model():
    if not os.path.exists(EXE):
        print("[gcc] compilando el modelo ...")
        subprocess.run(["gcc", "-O2", "-o", EXE, SRC, "-lm"], check=True)

def ensure_geometry():
    if os.path.exists(GEOM):
        return
    print("[geom] generando geometria reducida 50x50x10 ...")
    with open(GEOM, "w") as f:
        buf = []
        for x in range(50):
            for y in range(50):
                for z in range(10):
                    buf.append(f"{x},{y},{z},1")
        f.write("\n".join(buf) + "\n")

def run(phbv, vals, seed=101):
    d = tempfile.mkdtemp(prefix="mor_")
    try:
        cmd = [EXE, "-csv", GEOM, "-days", "41", "-compost",
               "-phbv", f"{phbv:.4f}", "-seed", str(seed)]
        for (_, flag, _, _), v in zip(PARAMS, vals):
            cmd += [flag, f"{v:.5f}"]
        subprocess.run(cmd, cwd=d, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=120)
        cands = glob.glob(os.path.join(d, "Compost_V17_*.txt"))
        if not cands:
            return 0.0
        dias, degr = [], []
        for line in open(cands[0]):
            if line.startswith("#") or not line.strip():
                continue
            p = line.split("\t")
            if len(p) < 6:
                continue
            dias.append(float(p[1])); degr.append(float(p[5]))
        return float(np.interp(METRIC_DAY, dias, degr, right=degr[-1]))
    finally:
        shutil.rmtree(d, ignore_errors=True)

def main():
    try:
        from SALib.sample.morris import sample as morris_sample
        from SALib.analyze import morris as morris_analyze
    except ImportError:
        sys.exit("Falta SALib. Instala con:  pip install SALib")

    ap = argparse.ArgumentParser()
    ap.add_argument("--traj", type=int, default=10,
                    help="trayectorias optimizadas retenidas (default 10)")
    ap.add_argument("--pool", type=int, default=50,
                    help="pool de trayectorias del que se seleccionan (default 50)")
    ap.add_argument("--comp", default=None, help="solo una composicion, p.ej. 50/50")
    args = ap.parse_args()

    ensure_model(); ensure_geometry()
    problem = {"num_vars": len(PARAMS), "names": NAMES, "bounds": BOUNDS}
    # Trayectorias optimizadas espacialmente (Campolongo et al. 2007): se muestrea un
    # pool de N_POOL trayectorias y se seleccionan las args.traj mas dispersas.
    X = morris_sample(problem, N=args.pool, num_levels=6,
                      optimal_trajectories=args.traj, local_optimization=True,
                      seed=12345)
    comps = [c for c in COMPS if (args.comp is None or c[1] == args.comp)]
    print(f"Morris: {len(PARAMS)} params, {args.traj} trayectorias optimizadas "
          f"(pool {args.pool}) -> {X.shape[0]} sims/comp; {len(comps)} comps")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    new_file = not os.path.exists(OUT)
    mode = "w" if (args.comp is None) else "a"
    with open(OUT, mode, newline="") as f:
        w = csv.writer(f)
        if mode == "w" or new_file:
            w.writerow(["comp", "param", "mu_star", "sigma"])
        for phbv, label in comps:
            print(f"  corriendo {label} ({X.shape[0]} sims) ...", flush=True)
            Y = np.array([run(phbv, row) for row in X])
            Si = morris_analyze.analyze(problem, X, Y, num_levels=6, print_to_console=False)
            order = np.argsort(Si["mu_star"])[::-1]
            print(f"  === {label} (metrica d{METRIC_DAY}) ===")
            for i in order[:6]:
                print(f"      {NAMES[i]:16s} mu*={Si['mu_star'][i]:7.2f}  sigma={Si['sigma'][i]:6.2f}")
            for i in range(len(NAMES)):
                w.writerow([label, NAMES[i], f"{Si['mu_star'][i]:.3f}", f"{Si['sigma'][i]:.3f}"])
    print(f"\nGuardado {OUT}")
    print("Siguiente:  python3 scripts/make_figures.py  (genera la Figura 4)")

if __name__ == "__main__":
    main()
