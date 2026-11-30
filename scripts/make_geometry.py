#!/usr/bin/env python3
"""
make_geometry.py - Genera el fichero de geometria del film para el modelo.

Dimension CORRECTA (probeta experimental de Martinez-Abad et al. 2016):
    film 10 x 10 x 0.2 mm  ->  malla 100 x 100 x 20 voxeles
    (voxel anisotropo: ~100 um lateral x 10 um espesor; ratio de aspecto 5:1)

El film se representa como un bloque solido de voxeles ocupados (valor 1).
La morfologia interna PHBV/TPU la genera el propio modelo por RSA en tiempo
de ejecucion a partir de la fraccion de PHBV (-phbv), por lo que aqui solo se
escribe el volumen ocupado.

Formato de salida (una linea por voxel):   x,y,z,1

Uso:
    python3 make_geometry.py                      # -> data/film_100x100x20.csv
    python3 make_geometry.py --nx 100 --ny 100 --nz 20 --out data/film.csv
"""
import argparse, os, sys

def main():
    ap = argparse.ArgumentParser(description="Genera la geometria del film (bloque solido de voxeles).")
    ap.add_argument("--nx", type=int, default=100, help="voxeles en X (default 100)")
    ap.add_argument("--ny", type=int, default=100, help="voxeles en Y (default 100)")
    ap.add_argument("--nz", type=int, default=20,  help="voxeles en Z / espesor (default 20)")
    ap.add_argument("--out", default=None, help="ruta de salida (default data/film_<nx>x<ny>x<nz>.csv)")
    args = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    out = args.out or os.path.join(root, "data", f"film_{args.nx}x{args.ny}x{args.nz}.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)

    n = args.nx * args.ny * args.nz
    print(f"Generando geometria {args.nx}x{args.ny}x{args.nz} = {n} voxeles -> {out}")
    # Orden x,y,z (el modelo infiere la dimension del maximo indice de cada eje).
    with open(out, "w", newline="") as f:
        buf = []
        for x in range(args.nx):
            for y in range(args.ny):
                for z in range(args.nz):
                    buf.append(f"{x},{y},{z},1")
            if len(buf) > 200000:
                f.write("\n".join(buf) + "\n"); buf = []
        if buf:
            f.write("\n".join(buf) + "\n")
    print("OK")

if __name__ == "__main__":
    main()
