#!/usr/bin/env python3
"""
make_figures.py - Genera las figuras del paper a partir de los resultados.

Lee results/model_daily.csv, results/comparison_5pt.csv y data/experimental_real.csv
(producidos por analyze.py) y crea:

  Figura 1  results/fig1_curvas.(png|pdf)
            Curvas de desintegracion simuladas (lineas) vs experimentales
            (marcadores) para las 8 composiciones. 50/50 y TPU puro destacados.
  Figura 2  results/fig2_rmse_residuos.(png|pdf)
            (a) RMSE por composicion con RMSE global; (b) residuos (modelo-exp)
            vs desintegracion experimental, banda +-4%.
  Figura 3  results/fig3_50-50_detalle.(png|pdf)
            Detalle de la mezcla de transicion 50/50 (regimen de percolacion).

Requisitos: numpy, matplotlib.  (pip install numpy matplotlib)

Uso:
    python3 make_figures.py
"""
import os, csv, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT  = os.path.join(ROOT, "results")
EXPCSV = os.path.join(ROOT, "data", "experimental_real.csv")

COMPS  = ["100/0", "95/5", "90/10", "80/20", "70/30", "60/40", "50/50", "0/100"]
EXPCOL = {"100/0": "PHBV_100_0", "95/5": "PHBV_95_5", "90/10": "PHBV_90_10",
          "80/20": "PHBV_80_20", "70/30": "PHBV_70_30", "60/40": "PHBV_60_40",
          "50/50": "PHBV_50_50", "0/100": "PHBV_0_100"}
# paleta (crea contraste; 50/50 y 0/100 en tonos calidos para destacar)
COLOR = {"100/0": "#1f4e79", "95/5": "#2e75b6", "90/10": "#41a5c4",
         "80/20": "#4bb36b", "70/30": "#8bc34a", "60/40": "#c9a227",
         "50/50": "#e8710a", "0/100": "#c0392b"}
MARK  = {"100/0": "o", "95/5": "s", "90/10": "^", "80/20": "D",
         "70/30": "v", "60/40": "P", "50/50": "*", "0/100": "X"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11,
    "axes.linewidth": 0.8, "axes.grid": True,
    "grid.alpha": 0.25, "grid.linewidth": 0.6,
    "figure.dpi": 120, "savefig.dpi": 600, "savefig.bbox": "tight",
})

def read_model_daily():
    path = os.path.join(OUT, "model_daily.csv")
    if not os.path.exists(path):
        sys.exit(f"Falta {path}. Ejecuta antes:  python3 scripts/analyze.py")
    with open(path) as f:
        rdr = csv.reader(f); header = next(rdr)
        cols = header[1:]
        days = []; data = {c: [] for c in cols}
        for row in rdr:
            days.append(float(row[0]))
            for i, c in enumerate(cols):
                data[c].append(float(row[i + 1]))
    return np.array(days), {c: np.array(v) for c, v in data.items()}

def read_experimental():
    days = []; data = {c: [] for c in COMPS}
    with open(EXPCSV) as f:
        rdr = csv.reader(f, delimiter=";"); header = next(rdr)
        idx = {c.strip(): i for i, c in enumerate(header)}
        for row in rdr:
            if not row or not row[0].strip():
                continue
            days.append(float(row[idx["Days"]]))
            for c in COMPS:
                data[c].append(float(row[idx[EXPCOL[c]]]))
    return np.array(days), {c: np.array(v) for c, v in data.items()}

def read_comparison():
    path = os.path.join(OUT, "comparison_5pt.csv")
    rows = []
    with open(path) as f:
        for r in csv.DictReader(f):
            rows.append(r)
    return rows

def read_rmse():
    path = os.path.join(OUT, "rmse_summary.csv")
    d = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            d[r["comp"]] = float(r["rmse"])
    return d

# ---------------------------------------------------------------- Figura 1
def figure1(mdays, mdata, edays, edata, rmse):
    """Cuadricula: un panel por composicion, con su curva, sus puntos y su RMSE."""
    order = [c for c in COMPS if c in mdata]
    fig, axes = plt.subplots(2, 4, figsize=(13.5, 6.4), sharex=True, sharey=True)
    for ax, c in zip(axes.flat, order):
        ax.axvspan(0, 13, color="gray", alpha=0.06, zorder=0)
        ax.plot(mdays, mdata[c], "-", color=COLOR[c], lw=2.3, zorder=2, label="simulation")
        ax.plot(edays, edata[c], MARK[c], color=COLOR[c], ms=7.5,
                markeredgecolor="white", markeredgewidth=0.7, linestyle="none",
                zorder=3, label="experimental")
        r = rmse.get(c)
        ttl = f"{c}" + (f"    RMSE {r:.2f}%" if r is not None else "")
        ax.set_title(ttl, fontsize=11.5, color=COLOR[c], fontweight="bold")
        ax.set_xlim(0, 42); ax.set_ylim(-3, 105)
        ax.xaxis.set_major_locator(MultipleLocator(10))
        ax.yaxis.set_major_locator(MultipleLocator(20))
        ax.grid(alpha=0.25)
    # ocultar paneles sobrantes si hubiera menos de 8
    for ax in axes.flat[len(order):]:
        ax.axis("off")
    for ax in axes[-1, :]:
        ax.set_xlabel("Time (days)")
    for ax in axes[:, 0]:
        ax.set_ylabel("Disintegration (%)")
    # leyenda unica (linea vs marcador) en el primer panel
    axes.flat[0].legend(fontsize=8, loc="upper left", framealpha=0.9)
    fig.suptitle("Disintegration of PHBV/TPU blends (ISO 20200, 58 °C) — line: V28 simulation; "
                 "markers: experimental (Martínez-Abad et al. 2016)", fontsize=11, y=1.005)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"fig1_curvas.{ext}"))
    plt.close(fig); print("  fig1_curvas.png / .pdf (grid by composition)")

# ---------------------------------------------------------------- Figura 2
def figure2(comp_rows, rmse):
    fig, (axb, axr) = plt.subplots(1, 2, figsize=(11.0, 4.6))
    # (a) barras RMSE por composicion
    comps = [c for c in COMPS if c in rmse]
    vals  = [rmse[c] for c in comps]
    bars = axb.bar(range(len(comps)), vals, color=[COLOR[c] for c in comps],
                   edgecolor="black", linewidth=0.5, width=0.72)
    axb.axhline(rmse.get("GLOBAL", np.nan), color="crimson", ls="--", lw=1.4,
                label=f"global RMSE = {rmse.get('GLOBAL', float('nan')):.2f}%")
    if "HONESTO" in rmse:
        axb.axhline(rmse["HONESTO"], color="seagreen", ls=":", lw=1.4,
                    label=f"honest RMSE = {rmse['HONESTO']:.2f}%")
    axb.set_xticks(range(len(comps))); axb.set_xticklabels(comps, rotation=35, ha="right", fontsize=9)
    axb.set_ylabel("RMSE (% disintegration)")
    axb.set_title("(a) RMSE by composition")
    axb.legend(fontsize=9, loc="upper center")
    for b, v in zip(bars, vals):
        axb.annotate(f"{v:.1f}", (b.get_x() + b.get_width()/2, v), ha="center",
                     va="bottom", fontsize=8)
    # (b) residuos vs experimental
    axr.axhspan(-4, 4, color="seagreen", alpha=0.12, label="±4% band")
    axr.axhline(0, color="black", lw=0.8)
    for r in comp_rows:
        c = r["comp"]; ex = float(r["exp"]); err = float(r["error"])
        noise = int(r["is_noise"])
        axr.plot(ex, err, MARK[c], color=COLOR[c], ms=8 if noise else 6,
                 markeredgecolor="red" if noise else "white",
                 markeredgewidth=1.3 if noise else 0.5,
                 linestyle="none")
    # leyenda de composiciones (marcadores)
    handles = [plt.Line2D([], [], marker=MARK[c], color=COLOR[c], linestyle="none",
                          markeredgecolor="white", ms=6, label=c) for c in COMPS]
    axr.legend(handles=handles, ncol=2, fontsize=8, loc="lower right", framealpha=0.9)
    axr.set_xlabel("Experimental disintegration (%)")
    axr.set_ylabel("Residual  model − experimental (%)")
    axr.set_title("(b) Residuals (red outline: experimental artifact)")
    axr.set_xlim(-3, 104)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"fig2_rmse_residuos.{ext}"))
    plt.close(fig); print("  fig2_rmse_residuos.png / .pdf")

# ---------------------------------------------------------------- Figura 3
def figure3(mdays, mdata, edays, edata, rmse):
    if "50/50" not in mdata:
        return
    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    ax.plot(mdays, mdata["50/50"], "-", color=COLOR["50/50"], lw=2.4,
            label="50/50 simulated")
    ax.plot(edays, edata["50/50"], MARK["50/50"], color=COLOR["50/50"], ms=11,
            markeredgecolor="white", markeredgewidth=0.8, linestyle="none",
            label="50/50 experimental")
    # referencia: una mezcla que SI completa (60/40) para contraste
    if "60/40" in mdata:
        ax.plot(mdays, mdata["60/40"], "--", color=COLOR["60/40"], lw=1.6, alpha=0.9,
                label="60/40 simulated (complete)")
        ax.plot(edays, edata["60/40"], MARK["60/40"], color=COLOR["60/40"], ms=6,
                markeredgecolor="white", markeredgewidth=0.5, linestyle="none", alpha=0.9)
    ax.axhline(68, color="gray", ls=":", lw=1.0)
    ax.annotate("incomplete plateau ~68% (no plateau)", xy=(28, 70), ha="right",
                fontsize=9, color="gray")
    ax.annotate("percolation regime:\ntrapped TPU (non-percolating)\nbase hydrolysis only",
                xy=(37, 76), xytext=(8, 55), fontsize=8.5, color="#7a3d00",
                arrowprops=dict(arrowstyle="->", color="#7a3d00", lw=1.0))
    ax.set_xlabel("Composting time (days)")
    ax.set_ylabel("Disintegration (%)")
    if "50/50" in rmse:
        ax.text(0.98, 0.04, f"RMSE {rmse['50/50']:.2f}%", transform=ax.transAxes,
                ha="right", va="bottom", fontsize=9.5, color=COLOR["50/50"],
                fontweight="bold")
    ax.set_xlim(0, 42); ax.set_ylim(-2, 104)
    ax.xaxis.set_major_locator(MultipleLocator(5))
    ax.yaxis.set_major_locator(MultipleLocator(10))
    ax.legend(fontsize=9, loc="upper left")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"fig3_50-50_detalle.{ext}"))
    plt.close(fig); print("  fig3_50-50_detalle.png / .pdf")

# ---------------------------------------------------------------- Figura 4 (Morris)
def figure4_morris():
    path = os.path.join(OUT, "morris_v28.csv")
    if not os.path.exists(path):
        print("  (fig4 omitida: falta morris_v28.csv -> corre run_morris.py)")
        return
    rows = list(csv.DictReader(open(path)))
    order = ["100/0", "80/20", "50/50", "0/100"]
    titles = {"100/0": "(a) Neat PHBV (100/0)", "80/20": "(b) 80/20 blend",
              "50/50": "(c) 50/50 transition", "0/100": "(d) Neat TPU (0/100)"}
    # Parametros citados explicitamente en el texto (Seccion 3.5) para cada composicion:
    # deben etiquetarse siempre, con independencia del umbral relativo al maximo del panel.
    force_label = {
        "100/0": {"mu_PHBV", "KS_PHBV", "acel_colapso"},
        "80/20": {"mu_PHBV", "KS_PHBV", "codeg_gate", "r_colapso_PHBV", "r_codeg", "cometab"},
        "50/50": {"mu_PHBV", "KS_PHBV", "codeg_gate", "perc_sat"},
        "0/100": {"P_hyd"},
    }
    data = {c: {} for c in order}
    for r in rows:
        if r["comp"] in data:
            data[r["comp"]][r["param"]] = (float(r["mu_star"]), float(r["sigma"]))
    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    for ax, c in zip(axes.flat, order):
        if not data[c]:
            continue
        mxx = max([m for m, _ in data[c].values()] + [1])
        placed = []
        for p, (mu, sg) in sorted(data[c].items(), key=lambda kv: -kv[1][0]):
            ax.scatter(mu, sg, s=28, color="#2e75b6", zorder=3)
            must_label = p in force_label.get(c, set())
            if must_label or mu > 0.05 * mxx:
                dx, dy = 5, 3
                for pmu, psg in placed:
                    if abs(mu - pmu) < 0.03 * mxx and abs(sg - psg) < 0.03 * max(mxx, 1):
                        dy += 9
                ax.annotate(p, (mu, sg), fontsize=7, xytext=(dx, dy), textcoords="offset points")
                placed.append((mu, sg))
        ax.plot([0, mxx], [0, mxx], "--", color="gray", lw=0.8, alpha=0.6)
        ax.set_title(titles[c], fontsize=10)
        ax.set_xlabel("µ* (overall influence)"); ax.set_ylabel("σ (interactions / non-linearity)")
    fig.suptitle("Morris sensitivity analysis (V28 model) — metric: disintegration at day 28",
                 fontsize=11, y=1.00)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"fig4_morris.{ext}"))
    plt.close(fig); print("  fig4_morris.png / .pdf")

# ---------------------------------------------------------------- Figura 5 (térmica)
def figure5_thermal():
    path = os.path.join(OUT, "thermal_v28.csv")
    if not os.path.exists(path):
        print("  (fig5 omitida: falta thermal_v28.csv -> corre run_thermal.py)")
        return
    T, fT, t50, tpu = [], [], [], []
    for r in csv.DictReader(open(path)):
        if not r["t50_100_0"]:
            continue
        T.append(float(r["T"])); fT.append(float(r["fT"]))
        t50.append(float(r["t50_100_0"])); tpu.append(float(r["tpu_d41"]))
    T, fT, t50, tpu = map(np.array, (T, fT, t50, tpu))
    prod = t50 * fT; k = float(np.mean(prod))
    def ftv(t):
        out = []
        for x in t:
            if x <= 5 or x >= 70:
                out.append(np.nan); continue
            num = (x - 70) * (x - 5) ** 2
            den = (58 - 5) * ((58 - 5) * (x - 58) - (58 - 70) * (58 + 5 - 2 * x))
            out.append(num / den)
        return np.array(out)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4))
    ax1.scatter(T, t50, s=55, color="#c0392b", zorder=3, label="t₅₀ simulated (100/0)")
    Tg = np.linspace(min(T) - 2, max(T) + 1, 200)
    ax1.plot(Tg, k / ftv(Tg), "-", color="#2e75b6", lw=1.8, label=f"{k:.1f}/f(T) (CTMI)")
    ax1.set_xlabel("Temperature (°C)"); ax1.set_ylabel("t₅₀ — time to 50% disint. (days)")
    ax1.set_title("(a) Thermal scaling of the half-life"); ax1.legend(fontsize=9)
    ax1.set_ylim(0, max(t50) * 1.2)
    ax2.axhline(k, color="#2e75b6", ls="--", lw=1.2, label=f"mean = {k:.1f}")
    ax2.scatter(T, prod, s=55, color="#2e75b6", zorder=3, label="t₅₀ × f(T)")
    ax2b = ax2.twinx()
    ax2b.scatter(T, tpu, s=55, color="#e8710a", marker="s", zorder=3, label="neat TPU d41")
    ax2b.set_ylabel("Neat TPU disintegration at d41 (%)", color="#e8710a")
    ax2b.set_ylim(0, 20); ax2b.tick_params(axis='y', colors="#e8710a")
    ax2.set_xlabel("Temperature (°C)"); ax2.set_ylabel("t₅₀ × f(T) (days)", color="#2e75b6")
    ax2.set_ylim(0, k * 1.4); ax2.set_title("(b) Invariance of the product and abiotic TPU")
    ax2.tick_params(axis='y', colors="#2e75b6")
    l1, la1 = ax2.get_legend_handles_labels(); l2, la2 = ax2b.get_legend_handles_labels()
    ax2.legend(l1 + l2, la1 + la2, fontsize=8, loc="lower center")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"fig5_termica.{ext}"))
    plt.close(fig); print("  fig5_termica.png / .pdf")

def figure6_morfologia():
    """Evolucion morfologica (vista cenital) leyendo results/morph/<comp>/snap_dayNN.bin."""
    import struct
    MORPH = os.path.join(OUT, "morph")
    if not os.path.isdir(MORPH):
        print("  (fig6 omitida: falta results/morph -> corre run_morphology.py)")
        return
    days = [0, 6, 13, 20, 28, 34, 36, 41]
    comps = [("100_0", "100/0"), ("95_5", "95/5"), ("90_10", "90/10"), ("80_20", "80/20"),
             ("70_30", "70/30"), ("60_40", "60/40"), ("50_50", "50/50"), ("0_100", "0/100")]
    CREAM = np.array([0.96, 0.91, 0.73]); BROWN = np.array([0.42, 0.26, 0.13])
    TPUC = np.array([0.74, 0.78, 0.24]); W = np.array([1.0, 1.0, 1.0])
    def load(p):
        with open(p, "rb") as f:
            sx, sy, sz = struct.unpack("3i", f.read(12))
            return np.frombuffer(f.read(), dtype=np.uint8).reshape(sx, sy, sz, 3)
    def project(d):
        v = d[..., 0]; m = d[..., 1]; s = d[..., 2].astype(float)
        sx, sy, sz = v.shape
        occ = v > 0; is_p = occ & (m == 1); is_t = occ & (m == 2)
        pn = is_p.sum(2); tn = is_t.sum(2); on = occ.sum(2)
        vf = 1.0 - on / sz
        pst = np.where(pn > 0, np.where(is_p, s, 0).sum(2) / np.maximum(pn, 1), 255)
        t = np.clip(pst / 255.0, 0, 1)[..., None]
        pcol = CREAM * t + BROWN * (1 - t)
        matc = np.where(((tn >= pn) & (tn > 0))[..., None], TPUC, pcol)
        vfb = np.clip(vf * 0.85, 0, 1)[..., None]
        img = matc * (1 - vfb) + W * vfb
        img = np.where((on == 0)[..., None], W, img)
        dis = 100.0 * (1.0 - occ.sum() / (sx * sy * sz))
        return np.clip(img, 0, 1), dis
    nrow, ncol = len(comps), len(days)
    fig, axes = plt.subplots(nrow, ncol, figsize=(ncol * 1.5, nrow * 1.55))
    for r, (label, disp) in enumerate(comps):
        for cix, day in enumerate(days):
            ax = axes[r, cix]
            p = os.path.join(MORPH, label, f"snap_day{day:02d}.bin")
            if os.path.exists(p):
                img, dis = project(load(p))
                ax.imshow(img, interpolation="nearest")
                ax.text(0.5, -0.08, f"{dis:.0f}%", transform=ax.transAxes, ha="center",
                        va="top", fontsize=7, color="#333")
            else:
                ax.imshow(np.ones((10, 10, 3)))
                ax.text(0.5, 0.5, "~100%", transform=ax.transAxes, ha="center",
                        va="center", fontsize=8, color="#999")
            ax.set_xticks([]); ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_edgecolor("#cccccc")
            if r == 0:
                ax.set_title(f"day {day}", fontsize=9)
            if cix == 0:
                ax.set_ylabel(disp, fontsize=10, rotation=0, ha="right", va="center", labelpad=18)
    fig.suptitle("Morphological evolution of degradation (top view) — PHBV/TPU under ISO 20200 (58 °C)\n"
                 "PHBV: cream (intact) → brown (degraded)   ·   TPU: yellow-green   ·   void: white   ·   % = disintegration",
                 fontsize=11, y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"fig6_morfologia.{ext}"), dpi=600)
    plt.close(fig); print("  fig6_morfologia.png / .pdf")

def main():
    mdays, mdata = read_model_daily()
    edays, edata = read_experimental()
    comp_rows = read_comparison()
    rmse = read_rmse()
    print("Generando figuras ->", OUT)
    figure1(mdays, mdata, edays, edata, rmse)
    figure2(comp_rows, rmse)
    figure3(mdays, mdata, edays, edata, rmse)
    figure4_morris()
    figure5_thermal()
    figure6_morfologia()
    print("Listo.")

if __name__ == "__main__":
    main()
