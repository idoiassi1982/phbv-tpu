#!/usr/bin/env python3
"""
run_morphology.py - Recoge los snapshots morfologicos de cada composicion.

El modelo guarda automaticamente (sin flags) el estado de los voxeles en los dias
{0,6,13,20,28,34,36,41} como snap_dayNN.bin en su directorio de trabajo. Este script
corre las 8 composiciones (semilla 101) en directorios separados y deja los snapshots en
results/morph/<comp>/. Las composiciones que completan antes generan menos snapshots
(los dias finales corresponden a film totalmente desintegrado).

Requiere: (compila el modelo y genera la geometria si faltan).

Uso:  python3 run_morphology.py

Siguiente:  python3 scripts/make_figures.py   (genera la Figura 6, evolucion morfologica)
"""
import os, sys, subprocess, glob, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC  = os.path.join(ROOT, "src", "modelo_v28_baseline.c")
import sys as _sys
EXE  = os.path.join(ROOT, "modelo.exe" if _sys.platform == "win32" else "modelo")
GEOM = os.path.join(ROOT, "data", "film_100x100x20.csv")
MORPH = os.path.join(ROOT, "results", "morph")

COMPS = [("100_0", 1.00), ("95_5", 0.95), ("90_10", 0.90), ("80_20", 0.80),
         ("70_30", 0.70), ("60_40", 0.60), ("50_50", 0.50), ("0_100", 0.00)]

def ensure():
    if not os.path.exists(EXE):
        print("[gcc] compilando el modelo ...")
        subprocess.run(["gcc", "-O2", "-o", EXE, SRC, "-lm"], check=True)
    if not os.path.exists(GEOM):
        subprocess.run([sys.executable, os.path.join(HERE, "make_geometry.py")], check=True)

def main():
    ensure()
    os.makedirs(MORPH, exist_ok=True)
    for label, phbv in COMPS:
        d = os.path.join(MORPH, label)
        os.makedirs(d, exist_ok=True)
        # limpiar snapshots previos
        for f in glob.glob(os.path.join(d, "snap_day*.bin")):
            os.remove(f)
        subprocess.run([EXE, "-csv", GEOM, "-days", "41", "-compost",
                        "-phbv", f"{phbv:.2f}", "-seed", "101"],
                       cwd=d, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        # borrar el .txt de curva (no se necesita aqui), conservar solo los .bin
        for f in glob.glob(os.path.join(d, "Compost_V17_*.txt")):
            os.remove(f)
        n = len(glob.glob(os.path.join(d, "snap_day*.bin")))
        print(f"  {label}: {n} snapshots")
    print(f"\nGuardado en {MORPH}")
    print("Siguiente:  python3 scripts/make_figures.py  (Figura 6)")

if __name__ == "__main__":
    main()
