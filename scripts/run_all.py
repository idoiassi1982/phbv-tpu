#!/usr/bin/env python3
"""
run_all.py - Compila el modelo y ejecuta TODAS las simulaciones.

Corre las 8 composiciones PHBV/TPU x N semillas (por defecto 20) del ensayo
ISO 20200 (58 C, 41 dias), sobre la malla 100x100x20. Cada corrida se ejecuta
en su propio directorio (para no pisar los ficheros de salida) y su curva de
desintegracion se copia a results/raw/<comp>__seed<seed>.txt

Requisitos: gcc, python3. El modelo corre SIN flags (defaults = calibracion V28).

Uso:
    python3 run_all.py                 # 8 comps x 20 semillas (160 corridas)
    python3 run_all.py --seeds 101 202 # subconjunto de semillas
    python3 run_all.py --comps 1.0 0.5 # subconjunto de composiciones
    python3 run_all.py --jobs 4        # paralelo (si hay varios nucleos)
"""
import argparse, os, sys, subprocess, shutil, glob, time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC  = os.path.join(ROOT, "src", "modelo_v28_baseline.c")
import sys as _sys
EXE  = os.path.join(ROOT, "modelo.exe" if _sys.platform == "win32" else "modelo")  # .exe en Windows
GEOM = os.path.join(ROOT, "data", "film_100x100x20.csv")
RAW  = os.path.join(ROOT, "results", "raw")

# Composiciones: fraccion de PHBV -> etiqueta
COMPS = {1.00: "100_0", 0.95: "95_5", 0.90: "90_10", 0.80: "80_20",
         0.70: "70_30", 0.60: "60_40", 0.50: "50_50", 0.00: "0_100"}
# Veinte semillas independientes (Tabla 3 del manuscrito). Cada semilla gobierna
# tanto la morfologia RSA como los ensayos de aceptacion Monte Carlo, de modo que
# la variabilidad medida combina estocasticidad morfologica y cinetica.
# Las cinco primeras (101..505) son las de la calibracion original V28.
SEEDS_DEFAULT = [101 * i for i in range(1, 21)]   # 101, 202, ..., 2020

def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)

def ensure_geometry():
    if not os.path.exists(GEOM):
        print("[geom] generando geometria 100x100x20 ...")
        sh([sys.executable, os.path.join(HERE, "make_geometry.py"),
            "--nx", "100", "--ny", "100", "--nz", "20", "--out", GEOM])
    else:
        print(f"[geom] usando {GEOM}")

def compile_model():
    print("[gcc]  compilando el modelo (-O2) ...")
    sh(["gcc", "-O2", "-o", EXE, SRC, "-lm"])
    if not os.path.exists(EXE):
        sys.exit("ERROR: no se genero el binario")
    print(f"[gcc]  OK -> {EXE}")

def run_one(phbv, seed, days):
    label = COMPS[phbv]
    workdir = os.path.join(RAW, f"_run_{label}_s{seed}")
    os.makedirs(workdir, exist_ok=True)
    cmd = [EXE, "-csv", GEOM, "-days", str(days), "-compost",
           "-phbv", f"{phbv:.4f}", "-seed", str(seed)]
    t0 = time.time()
    subprocess.run(cmd, cwd=workdir, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, timeout=1200)
    # localizar la curva de desintegracion (Compost_V17_*.txt)
    cands = glob.glob(os.path.join(workdir, "Compost_V17_*.txt"))
    if not cands:
        raise FileNotFoundError(f"sin salida para phbv={phbv} seed={seed}")
    dst = os.path.join(RAW, f"{label}__seed{seed}.txt")
    shutil.copyfile(cands[0], dst)
    shutil.rmtree(workdir, ignore_errors=True)
    return label, seed, time.time() - t0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=SEEDS_DEFAULT)
    ap.add_argument("--comps", type=float, nargs="+", default=list(COMPS.keys()))
    ap.add_argument("--days", type=int, default=41)
    ap.add_argument("--jobs", type=int, default=1, help="corridas en paralelo (nucleos)")
    ap.add_argument("--skip-compile", action="store_true")
    args = ap.parse_args()

    os.makedirs(RAW, exist_ok=True)
    ensure_geometry()
    if not args.skip_compile:
        compile_model()

    tasks = [(c, s) for c in args.comps for s in args.seeds]
    print(f"[run]  {len(tasks)} corridas ({len(args.comps)} comps x {len(args.seeds)} semillas), "
          f"jobs={args.jobs}")
    t0 = time.time(); done = 0
    if args.jobs <= 1:
        for c, s in tasks:
            label, seed, dt = run_one(c, s, args.days)
            done += 1
            print(f"  [{done:>2}/{len(tasks)}] {label:6s} seed {seed}  ({dt:4.1f}s)")
    else:
        with ThreadPoolExecutor(max_workers=args.jobs) as ex:
            futs = {ex.submit(run_one, c, s, args.days): (c, s) for c, s in tasks}
            for fut in as_completed(futs):
                label, seed, dt = fut.result()
                done += 1
                print(f"  [{done:>2}/{len(tasks)}] {label:6s} seed {seed}  ({dt:4.1f}s)")
    print(f"[done] {done} corridas en {time.time()-t0:.0f}s -> {RAW}")
    print("Siguiente paso:  python3 scripts/analyze.py")

if __name__ == "__main__":
    main()
