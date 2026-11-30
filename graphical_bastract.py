import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

# Contenido HTML embebido del Graphical Abstract
HTML_CONTENT = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
  @page {
    size: 297mm 210mm;
    margin: 6mm 8mm;
    background-color: #f1f5f9;
  }
  *, *::before, *::after {
    box-sizing: border-box;
  }
  html, body {
    height: 100%;
    margin: 0;
    padding: 0;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    color: #0f172a;
    background-color: #f1f5f9;
  }

  .container {
    display: flex;
    flex-direction: column;
    height: 100%;
    justify-content: space-between;
  }

  .header {
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 55%, #0f766e 100%);
    color: white;
    padding: 10px 18px;
    border-radius: 10px;
    box-shadow: 0 4px 10px -2px rgba(0, 0, 0, 0.2);
    display: table;
    width: 100%;
    margin-bottom: 7px;
  }
  .header-left {
    display: table-cell;
    vertical-align: middle;
    width: 78%;
  }
  .header-right {
    display: table-cell;
    vertical-align: middle;
    width: 22%;
    text-align: right;
  }
  .paper-title {
    font-size: 14.5pt;
    font-weight: 800;
    line-height: 1.28;
    color: #ffffff;
    margin: 0;
    letter-spacing: -0.2px;
  }
  .badge-container {
    background: rgba(255, 255, 255, 0.16);
    border: 1.5px solid rgba(255, 255, 255, 0.35);
    border-radius: 8px;
    padding: 8px 14px;
    display: inline-block;
    text-align: center;
  }
  .badge-title {
    font-size: 8.5pt;
    color: #93c5fd;
    text-transform: uppercase;
    font-weight: 800;
    letter-spacing: 0.5px;
  }
  .badge-val {
    font-size: 15pt;
    font-weight: 900;
    color: #34d399;
    margin: 2px 0;
  }
  .badge-sub {
    font-size: 7.5pt;
    color: #cbd5e1;
    font-weight: 600;
  }

  .main-table {
    display: table;
    width: 100%;
    table-layout: fixed;
    border-spacing: 10px 0;
    flex-grow: 1;
    margin-bottom: 7px;
  }
  .col-card {
    display: table-cell;
    background: #ffffff;
    border-radius: 10px;
    border: 1.5px solid #cbd5e1;
    box-shadow: 0 3px 8px rgba(0, 0, 0, 0.06);
    vertical-align: top;
    padding: 8px 10px;
  }

  .col-title-bar {
    padding-bottom: 8px;
    margin-bottom: 7px;
    border-bottom: 2.5px solid;
    display: table;
    width: 100%;
  }
  .col-num {
    display: table-cell;
    width: 28px;
    height: 28px;
    color: white;
    font-size: 10pt;
    font-weight: 900;
    text-align: center;
    vertical-align: middle;
    border-radius: 50%;
  }
  .col-heading {
    display: table-cell;
    vertical-align: middle;
    padding-left: 10px;
    font-size: 12pt;
    font-weight: 900;
    text-transform: uppercase;
    letter-spacing: 0.6px;
  }

  .c1-bar { border-color: #0284c7; }
  .c1-bar .col-num { background: #0284c7; }
  .c1-bar .col-heading { color: #0369a1; }

  .c2-bar { border-color: #d97706; }
  .c2-bar .col-num { background: #d97706; }
  .c2-bar .col-heading { color: #b45309; }

  .c3-bar { border-color: #059669; }
  .c3-bar .col-num { background: #059669; }
  .c3-bar .col-heading { color: #047857; }

  .sub-box {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 6px 8px;
    margin-bottom: 7px;
  }
  .sub-box-title {
    font-size: 9.5pt;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: #1e293b;
    margin-bottom: 6px;
    display: block;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 3px;
  }

  .mech-item {
    display: table;
    width: 100%;
    margin-bottom: 8px;
    background: #f8fafc;
    border-radius: 7px;
    padding: 7px 10px;
    border: 1px solid #e2e8f0;
  }
  .mech-icon {
    display: table-cell;
    width: 32px;
    vertical-align: middle;
    text-align: center;
  }
  .mech-desc {
    display: table-cell;
    vertical-align: middle;
    padding-left: 10px;
    font-size: 8.4pt;
    line-height: 1.35;
    color: #334155;
  }
  .mech-name {
    font-weight: 800;
    color: #0f172a;
    display: block;
    font-size: 9pt;
    margin-bottom: 1px;
  }

  .stat-grid {
    display: table;
    width: 100%;
    margin-top: 8px;
  }
  .stat-cell {
    display: table-cell;
    width: 50%;
    text-align: center;
    padding: 8px 6px;
    background: #f8fafc;
    border-radius: 6px;
    border: 1px solid #e2e8f0;
  }
  .stat-cell:first-child {
    border-right: 2px solid #e2e8f0;
  }
  .stat-label {
    font-size: 7.8pt;
    color: #64748b;
    font-weight: 800;
    text-transform: uppercase;
  }
  .stat-val {
    font-size: 10pt;
    font-weight: 900;
    color: #0f172a;
    margin: 2px 0;
  }

  .footer-bar {
    background: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-left: 6px solid #2563eb;
    border-radius: 8px;
    padding: 7px 12px;
    display: table;
    width: 100%;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);
  }
  .footer-cell {
    display: table-cell;
    vertical-align: middle;
  }
  .footer-title {
    font-size: 10pt;
    font-weight: 900;
    text-transform: uppercase;
    color: #1e3a8a;
    width: 14%;
    letter-spacing: 0.5px;
  }
  .footer-bullets {
    font-size: 8pt;
    color: #1e293b;
    line-height: 1.45;
    width: 86%;
    padding-left: 12px;
  }
  .bullet-tag {
    display: inline-block;
    background: #e0f2fe;
    color: #0369a1;
    font-weight: 800;
    padding: 2px 6px;
    border-radius: 4px;
    margin-right: 5px;
  }
</style>
</head>
<body>

  <div class="header">
    <div class="header-left">
      <h1 class="paper-title">3D Monte Carlo Simulation of PHBV/TPU Blend Biodisintegration under Composting: Percolation Regime &amp; Composition-Selective Collapse Kinetics</h1>
    </div>
    <div class="header-right">
      <div class="badge-container">
        <div class="badge-title">Global Accuracy</div>
        <div class="badge-val">RMSE = 3.88%</div>
        <div class="badge-sub">2.45% excl. 2 outliers &bull; 8 blends</div>
      </div>
    </div>
  </div>

  <div class="main-table">

    <!-- COLUMNA 1 -->
    <div class="col-card" style="width: 33%;">
      <div class="col-title-bar c1-bar">
        <div class="col-num">1</div>
        <div class="col-heading">3D Stochastic Lattice Model</div>
      </div>

      <div class="sub-box">
        <span class="sub-box-title">Multiscale RVE &amp; SEM-Calibrated Morphology</span>
        <div style="text-align: center; margin: 6px 0;">
          <svg width="310" height="135" viewBox="0 0 310 135">
            <g transform="translate(10, 10)">
              <polygon points="45,8 135,8 175,34 85,34" fill="#ecfccb" stroke="#65a30d" stroke-width="1.6"/>
              <polygon points="45,8 85,34 85,92 45,66" fill="#d9f99d" stroke="#65a30d" stroke-width="1.6"/>
              <polygon points="85,34 175,34 175,92 85,92" fill="#bef264" stroke="#65a30d" stroke-width="1.6"/>

              <ellipse cx="65" cy="32" rx="6" ry="7.5" fill="#0284c7" stroke="#0369a1" stroke-width="1"/>
              <ellipse cx="62" cy="58" rx="6.5" ry="8" fill="#0284c7" stroke="#0369a1" stroke-width="1"/>
              <ellipse cx="75" cy="76" rx="4.5" ry="6" fill="#0284c7" stroke="#0369a1" stroke-width="1"/>

              <ellipse cx="106" cy="54" rx="8" ry="8" fill="#0284c7" stroke="#0369a1" stroke-width="1"/>
              <ellipse cx="145" cy="50" rx="9" ry="9" fill="#0284c7" stroke="#0369a1" stroke-width="1"/>
              <ellipse cx="156" cy="74" rx="6.5" ry="6.5" fill="#0284c7" stroke="#0369a1" stroke-width="1"/>
              <ellipse cx="102" cy="79" rx="6" ry="6" fill="#0284c7" stroke="#0369a1" stroke-width="1"/>

              <ellipse cx="90" cy="20" rx="8" ry="4" fill="#0369a1" opacity="0.85"/>
              <ellipse cx="130" cy="23" rx="10" ry="5.5" fill="#0369a1" opacity="0.85"/>
              <ellipse cx="118" cy="13" rx="6.5" ry="3.5" fill="#0369a1" opacity="0.85"/>

              <text x="110" y="104" font-size="8.5" font-weight="bold" fill="#0f172a" text-anchor="middle">100 &times; 100 &times; 20 voxels</text>
              <text x="110" y="114" font-size="7.5" fill="#475569" text-anchor="middle">200k voxels &bull; ~0.2–0.4 µm/edge</text>

              <line x1="14" y1="36" x2="38" y2="36" stroke="#2563eb" stroke-width="2.4"/>
              <polygon points="38,36 31,32 31,40" fill="#2563eb"/>
              <text x="22" y="28" font-size="7.5" font-weight="bold" fill="#2563eb" text-anchor="middle">Inoculum</text>
            </g>

            <g transform="translate(195, 8)">
              <rect x="0" y="0" width="112" height="118" rx="6" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.2"/>
              <rect x="0" y="0" width="112" height="22" rx="6" fill="#f1f5f9"/>
              <text x="56" y="15" font-size="8" font-weight="bold" fill="#0369a1" text-anchor="middle">Voxel State (6-Var)</text>
              
              <text x="8" y="36" font-size="7.5" font-weight="bold" fill="#0f172a">&phi; &isin; {0, 1}</text>
              <text x="50" y="36" font-size="7.2" fill="#475569">Occupancy</text>

              <text x="8" y="52" font-size="7.5" font-weight="bold" fill="#0f172a">M</text>
              <text x="50" y="52" font-size="7.2" fill="#475569">{PHBV, TPU}</text>

              <text x="8" y="68" font-size="7.5" font-weight="bold" fill="#0f172a">&psi; &isin; [0, 255]</text>
              <text x="50" y="68" font-size="7.2" fill="#475569">Structural integ.</text>

              <text x="8" y="84" font-size="7.5" font-weight="bold" fill="#0f172a">X &isin; [0, K]</text>
              <text x="50" y="84" font-size="7.2" fill="#475569">Local biomass</text>

              <text x="8" y="100" font-size="7.5" font-weight="bold" fill="#0f172a">S &isin; [0, 1]</text>
              <text x="50" y="100" font-size="7.2" fill="#475569">Polymer substr.</text>

              <text x="8" y="114" font-size="7.5" font-weight="bold" fill="#0f172a">h &isin; [0, 1]</text>
              <text x="50" y="114" font-size="7.2" fill="#475569">Moisture (gating)</text>
            </g>
          </svg>
        </div>
        <div style="font-size: 8.2pt; color: #475569; text-align: justify; line-height: 1.35; margin-top: 4px;">
          <strong>RSA Generator:</strong> Discrete log-normal spheres calibrated to SEM data for droplet-in-matrix blends (&le;40% TPU), and 3D sinusoidal waves for co-continuous morphologies (&ge;50% TPU).
        </div>
      </div>

      <div class="sub-box" style="margin-bottom: 0;">
        <span class="sub-box-title">Kinetic &amp; Transport Governing Equations</span>
        <div style="font-size: 8.4pt; color: #1e293b; line-height: 1.45;">
          <div style="margin-bottom: 6px;">
            <strong style="color: #0284c7;">&bull; Monod Kinetics:</strong> &mu; = &mu;<sub>max</sub> &middot; [S / (K<sub>S</sub> + S)] &middot; f(T). Asymmetric parameters:
            <span style="background: #e2e8f0; font-weight: 800; padding: 2px 5px; border-radius: 3px;">&mu;<sub>max,PHBV</sub> = 1.55 d⁻¹</span> vs <span style="background: #e2e8f0; font-weight: 800; padding: 2px 5px; border-radius: 3px;">&mu;<sub>max,TPU</sub> = 0.35 d⁻¹</span>.
          </div>
          <div style="margin-bottom: 6px;">
            <strong style="color: #0284c7;">&bull; CTMI Model:</strong> Cardinal temperatures (T<sub>min</sub> = 5&deg;C, T<sub>opt</sub> = 58&deg;C, T<sub>max</sub> = 70&deg;C) reproduce non-Arrhenius composting response.
          </div>
          <div>
            <strong style="color: #0284c7;">&bull; Coupled Transport:</strong> Stochastic Jacobi diffusion of moisture gates biomass entry into the interior (h &gt; 0.2 required).
          </div>
        </div>
      </div>

    </div>

    <!-- COLUMNA 2 -->
    <div class="col-card" style="width: 34%;">
      <div class="col-title-bar c2-bar">
        <div class="col-num">2</div>
        <div class="col-heading">Mechanisms &amp; Percolation</div>
      </div>

      <div class="mech-item">
        <div class="mech-icon">
          <svg width="28" height="28" viewBox="0 0 28 28">
            <circle cx="14" cy="14" r="12" fill="#fee2e2" stroke="#ef4444" stroke-width="1.5"/>
            <path d="M8,14 Q14,8 20,14 Q14,20 8,14" fill="none" stroke="#b91c1c" stroke-width="1.8"/>
            <text x="14" y="17.5" font-size="7" font-weight="bold" fill="#b91c1c" text-anchor="middle">H₂O</text>
          </svg>
        </div>
        <div class="mech-desc">
          <span class="mech-name" style="color: #b91c1c;">(i) Abiotic Hydrolysis (Soft Segment)</span>
          Intrinsic ester cleavage of TPU soft segments. Slow, athermal, and independent of f(T) (~10% mass loss at 41 days in neat TPU).
        </div>
      </div>

      <div class="mech-item">
        <div class="mech-icon">
          <svg width="28" height="28" viewBox="0 0 28 28">
            <circle cx="14" cy="14" r="12" fill="#fef3c7" stroke="#f59e0b" stroke-width="1.5"/>
            <polygon points="14,6 21,20 7,20" fill="#d97706"/>
          </svg>
        </div>
        <div class="mech-desc">
          <span class="mech-name" style="color: #d97706;">(ii) Mechanical Collapse by Matrix Depletion</span>
          Loss of physical matrix support as surrounding PHBV erodes; accelerates with film fragmentation (active when S &lt; S<sub>c</sub>, day 20–28).
        </div>
      </div>

      <div class="mech-item">
        <div class="mech-icon">
          <svg width="28" height="28" viewBox="0 0 28 28">
            <circle cx="14" cy="14" r="12" fill="#ede9fe" stroke="#8b5cf6" stroke-width="1.5"/>
            <circle cx="10" cy="11" r="3.5" fill="#7c3aed"/>
            <circle cx="18" cy="17" r="4.5" fill="#6d28d9"/>
          </svg>
        </div>
        <div class="mech-desc">
          <span class="mech-name" style="color: #6d28d9;">(iii) Enzymatic Co-Degradation</span>
          Extracellular esterases and lipases induced by PHBV consumption cross-react with ester bonds in accessible TPU domains.
        </div>
      </div>

      <div class="sub-box" style="margin-top: 8px; margin-bottom: 0;">
        <span class="sub-box-title" style="color: #b45309;">The 40–50 wt% Percolation Boundary</span>
        <div style="text-align: center; margin: 4px 0;">
          <svg width="315" height="122" viewBox="0 0 315 122">
            <rect x="15" y="12" width="285" height="18" rx="5" fill="#e2e8f0"/>
            <rect x="15" y="12" width="114" height="18" rx="4" fill="#86efac"/>
            <rect x="129" y="12" width="28" height="18" fill="#fde047"/>
            <rect x="157" y="12" width="143" height="18" rx="4" fill="#cbd5e1"/>

            <line x1="15" y1="10" x2="15" y2="32" stroke="#0f172a" stroke-width="1.5"/>
            <text x="15" y="8" font-size="7.5" font-weight="bold" fill="#0f172a" text-anchor="middle">0%</text>

            <line x1="129" y1="10" x2="129" y2="32" stroke="#15803d" stroke-width="2"/>
            <text x="126" y="8" font-size="8" font-weight="bold" fill="#15803d" text-anchor="middle">40%</text>

            <line x1="157" y1="10" x2="157" y2="32" stroke="#b45309" stroke-width="2"/>
            <text x="160" y="8" font-size="8" font-weight="bold" fill="#b45309" text-anchor="middle">50%</text>

            <line x1="300" y1="10" x2="300" y2="32" stroke="#0f172a" stroke-width="1.5"/>
            <text x="300" y="8" font-size="7.5" font-weight="bold" fill="#0f172a" text-anchor="middle">100% TPU</text>

            <text x="72" y="24.5" font-size="7.8" font-weight="bold" fill="#065f46" text-anchor="middle">COMPLETE (perc = 1)</text>
            <text x="143" y="24.5" font-size="7" font-weight="bold" fill="#854d0e" text-anchor="middle">50/50</text>
            <text x="228" y="24.5" font-size="7.8" font-weight="bold" fill="#334155" text-anchor="middle">INCOMPLETE (perc &lt; 0.5)</text>

            <g transform="translate(15, 38)">
              <rect x="0" y="0" width="138" height="78" rx="5" fill="#f0fdf4" stroke="#86efac" stroke-width="1.2"/>
              <text x="69" y="14" font-size="8" font-weight="bold" fill="#166534" text-anchor="middle">TPU &le; 40 wt% (Full Regime)</text>
              <circle cx="32" cy="32" r="7" fill="#0284c7" stroke="#0369a1" stroke-width="1"/>
              <circle cx="70" cy="30" r="8" fill="#0284c7" stroke="#0369a1" stroke-width="1"/>
              <circle cx="108" cy="34" r="6.5" fill="#0284c7" stroke="#0369a1" stroke-width="1"/>
              <text x="69" y="52" font-size="7.2" fill="#166534" text-anchor="middle">TPU 100% Reachable</text>
              <text x="69" y="62" font-size="6.8" fill="#475569" text-anchor="middle">Co-deg. + Collapse fully active</text>
              <text x="69" y="72" font-size="8" font-weight="bold" fill="#15803d" text-anchor="middle">100% by Day 36 &check;</text>
            </g>

            <g transform="translate(162, 38)">
              <rect x="0" y="0" width="138" height="78" rx="5" fill="#fffbeb" stroke="#fcd34d" stroke-width="1.2"/>
              <text x="69" y="14" font-size="8" font-weight="bold" fill="#92400e" text-anchor="middle">50/50 Blend (Partial Regime)</text>
              <path d="M 18,28 Q 50,20 80,30 Q 110,20 125,30 Q 105,42 75,35 Q 38,44 18,28 Z" fill="#94a3b8" stroke="#475569" stroke-width="1"/>
              <circle cx="44" cy="28" r="4" fill="#0284c7"/>
              <text x="69" y="51" font-size="6.8" font-weight="bold" fill="#92400e" text-anchor="middle">Trapped TPU: 1 &minus; perc&middot;s = 57.5%</text>
              <text x="69" y="60" font-size="6.4" fill="#475569" text-anchor="middle">(1 &minus; 0.5 &times; 0.85 = 0.575; base hydr. only)</text>
              <text x="69" y="71" font-size="7.8" font-weight="bold" fill="#b45309" text-anchor="middle">Plateaus at ~75.5% (Exp: 68%)</text>
            </g>
          </svg>
        </div>
        <div style="font-size: 8.2pt; color: #475569; text-align: justify; line-height: 1.35;">
          <strong>Percolation partitioning:</strong> Non-percolating TPU is partitioned into reachable (reach = perc &middot; s) vs trapped fractions. Trapped TPU persists via slow abiotic hydrolysis alone.
        </div>
      </div>

    </div>

    <!-- COLUMNA 3 -->
    <div class="col-card" style="width: 33%;">
      <div class="col-title-bar c3-bar">
        <div class="col-num">3</div>
        <div class="col-heading">Validation &amp; Insights</div>
      </div>

      <div class="sub-box">
        <span class="sub-box-title">Kinetics: 4 Representative of 8 Series (ISO 20200, 58&deg;C)</span>
        <div style="text-align: center; margin: 4px 0;">
          <svg width="305" height="130" viewBox="0 0 305 130">
            <text transform="rotate(-90)" x="-56" y="12" font-size="7.5" font-weight="bold" fill="#475569" text-anchor="middle">Disintegration (%)</text>

            <rect x="42" y="14" width="250" height="82" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>

            <line x1="42" y1="14" x2="292" y2="14" stroke="#f1f5f9" stroke-width="1"/>
            <text x="37" y="17" font-size="6.8" fill="#64748b" text-anchor="end">100</text>

            <line x1="42" y1="34.5" x2="292" y2="34.5" stroke="#f1f5f9" stroke-width="1" stroke-dasharray="2,2"/>
            <text x="37" y="37.5" font-size="6.8" fill="#64748b" text-anchor="end">75</text>

            <line x1="42" y1="55" x2="292" y2="55" stroke="#f1f5f9" stroke-width="1" stroke-dasharray="2,2"/>
            <text x="37" y="58" font-size="6.8" fill="#64748b" text-anchor="end">50</text>

            <line x1="42" y1="75.5" x2="292" y2="75.5" stroke="#f1f5f9" stroke-width="1" stroke-dasharray="2,2"/>
            <text x="37" y="78.5" font-size="6.8" fill="#64748b" text-anchor="end">25</text>

            <text x="37" y="99" font-size="6.8" fill="#64748b" text-anchor="end">0</text>

            <rect x="42" y="14" width="75" height="82" fill="#f8fafc" opacity="0.85"/>
            <text x="79" y="22" font-size="6" fill="#94a3b8" text-anchor="middle">Lag Phase (0–13 d)</text>

            <path d="M 42,96 L 117,95 Q 170,90 215,50 T 265,14 L 292,14" fill="none" stroke="#94a3b8" stroke-width="0.9" stroke-dasharray="2,2" opacity="0.6"/>
            <path d="M 42,96 L 117,95 Q 170,91 215,53 T 265,14 L 292,14" fill="none" stroke="#94a3b8" stroke-width="0.9" stroke-dasharray="2,2" opacity="0.6"/>
            <path d="M 42,96 L 117,95 Q 170,93 215,57 T 265,14 L 292,14" fill="none" stroke="#94a3b8" stroke-width="0.9" stroke-dasharray="2,2" opacity="0.6"/>
            <path d="M 42,96 L 117,95 Q 170,94 215,60 T 265,14 L 292,14" fill="none" stroke="#94a3b8" stroke-width="0.9" stroke-dasharray="2,2" opacity="0.6"/>

            <path d="M 42,96 L 117,96 Q 170,92 215,64 T 265,14 L 292,14" fill="none" stroke="#1e3a8a" stroke-width="2.2"/>
            <circle cx="265" cy="14" r="2.2" fill="#1e3a8a"/>
            <circle cx="292" cy="14" r="2.2" fill="#1e3a8a"/>

            <path d="M 42,96 L 117,95 Q 170,91 215,55 T 260,14 L 292,14" fill="none" stroke="#059669" stroke-width="1.8" stroke-dasharray="3,1"/>

            <path d="M 42,96 L 117,92 Q 170,87 215,68 Q 265,42 292,34" fill="none" stroke="#d97706" stroke-width="2.2"/>
            <polygon points="215,69 218,74 212,74" fill="#d97706"/>
            <polygon points="265,44 268,49 262,49" fill="#d97706"/>
            <polygon points="292,39 295,44 289,44" fill="#d97706"/>

            <path d="M 42,96 L 117,96 L 292,87.5" fill="none" stroke="#dc2626" stroke-width="1.8"/>
            <circle cx="292" cy="87.5" r="2.2" fill="#dc2626"/>

            <text x="42" y="108" font-size="6.8" fill="#64748b" text-anchor="middle">0</text>
            <text x="117" y="108" font-size="6.8" fill="#64748b" text-anchor="middle">13</text>
            <text x="168" y="108" font-size="6.8" fill="#64748b" text-anchor="middle">20</text>
            <text x="215" y="108" font-size="6.8" fill="#64748b" text-anchor="middle">28</text>
            <text x="265" y="108" font-size="6.8" fill="#64748b" text-anchor="middle">36</text>
            <text x="292" y="108" font-size="6.8" fill="#64748b" text-anchor="middle">41 d</text>
            <text x="167" y="120" font-size="7.5" font-weight="bold" fill="#475569" text-anchor="middle">Composting time (days)</text>

            <g transform="translate(48, 26)">
              <rect x="0" y="0" width="108" height="42" rx="4" fill="#ffffff" opacity="0.94" stroke="#cbd5e1" stroke-width="0.8"/>
              <line x1="5" y1="8" x2="18" y2="8" stroke="#1e3a8a" stroke-width="2.2"/>
              <text x="22" y="10.5" font-size="6.2" font-weight="bold" fill="#1e3a8a">100/0 (RMSE 0.89%)</text>

              <line x1="5" y1="17" x2="18" y2="17" stroke="#059669" stroke-width="1.8" stroke-dasharray="2,1"/>
              <text x="22" y="19.5" font-size="6.2" font-weight="bold" fill="#047857">80/20 (RMSE 5.02%)</text>

              <line x1="5" y1="26" x2="18" y2="26" stroke="#d97706" stroke-width="2.2"/>
              <text x="22" y="28.5" font-size="6.2" font-weight="bold" fill="#b45309">50/50 (RMSE 4.43%)</text>

              <line x1="5" y1="35" x2="18" y2="35" stroke="#dc2626" stroke-width="1.8"/>
              <text x="22" y="37.5" font-size="6.2" font-weight="bold" fill="#dc2626">0/100 (RMSE 1.09%)</text>
            </g>
          </svg>
        </div>
        <div style="font-size: 7.8pt; color: #475569; text-align: center; margin-top: 2px;">
          <strong>All 8 blends calibrated</strong> &bull; Global RMSE = <strong>3.88%</strong> (2.45% honest) &bull; Replicates CV = 4.2%.
        </div>
      </div>

      <div class="stat-grid">
        <div class="stat-cell">
          <div class="stat-label">Morris Screening</div>
          <div class="stat-val" style="font-size: 9.5pt; color: #0284c7;">Regime-Specific</div>
          <div style="font-size: 7.2pt; color: #475569; margin-top: 3px; line-height: 1.35;">
            &bull; <strong>100/0:</strong> &mu;<sub>max</sub> (&mu;*=136) &amp; K<sub>S</sub><br/>
            &bull; <strong>50/50:</strong> <i>perc</i><sub style="font-size: 75%; line-height: 0; vertical-align: sub;">sat</sub> &amp; codeg gate<br/>
            &bull; <strong>0/100:</strong> pure linear P<sub>hyd</sub> (&sigma;&asymp;0)
          </div>
        </div>
        <div class="stat-cell">
          <div class="stat-label">Thermal Scaling</div>
          <div class="stat-val" style="font-size: 9.5pt; color: #059669;">t₅₀ &prop; 1/f(T)</div>
          <div style="font-size: 7.2pt; color: #475569; margin-top: 3px; line-height: 1.35;">
            &bull; <strong>R&sup2; = 0.9997</strong> (15–68&deg;C)<br/>
            &bull; t₅₀&middot;f(T) = 28.59&plusmn;0.72 d (const.)<br/>
            &bull; TPU d41 invariant at ~10.4%
          </div>
        </div>
      </div>

    </div>

  </div>

  <div class="footer-bar">
    <div class="footer-cell footer-title">
      Key Findings
    </div>
    <div class="footer-cell footer-bullets">
      <div>
        <span class="bullet-tag">Percolation Boundary:</span> TPU &le; 40 wt% &rarr; 100% disintegration by day 36 via synergistic enzymatic co-degradation and mechanical collapse. Boundary lies at <strong>40&ndash;50 wt% TPU</strong>.
      </div>
      <div style="margin-top: 4px;">
        <span class="bullet-tag">Selective Decoupling:</span> Links collapse-acceleration thresholds to TPU content, resolving the inherent start-up/completion tension of surface-erosion lattice models.
      </div>
      <div style="margin-top: 4px;">
        <span class="bullet-tag">Virtual Screening:</span> Rigorous separation of biotic (CTMI-scaled) and abiotic (hydrolysis) pathways enables predictive formulation design under <strong>diverse composting scenarios</strong>.
      </div>
    </div>
  </div>

</body>
</html>
'''

async def main():
    html_path = Path("Graphical_Abstract_PHBV_TPU.html").resolve()
    png_output = Path("Graphical_Abstract_600dpi.png").resolve()
    pdf_output = Path("Graphical_Abstract.pdf").resolve()

    # 1. Generar automáticamente el archivo HTML
    print("1. Creando archivo HTML...")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(HTML_CONTENT)
    print(f"   -> Guardado: {html_path.name}")

    # 2. Renderizar con Playwright a 600 DPI
    print("2. Iniciando Chromium con Playwright...")
    base_w, base_h = 1170, 827
    scale_factor = 6  # 600 DPI aproximado

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(
            viewport={"width": base_w, "height": base_h},
            device_scale_factor=scale_factor
        )

        print(f"3. Cargando {html_path.name}...")
        await page.goto(html_path.as_uri(), wait_until="networkidle")

        print("4. Generando imagen PNG a 600 DPI (~7020 x 4962 px)...")
        await page.screenshot(
            path=str(png_output),
            full_page=True,
            type="png"
        )
        print(f"   ✓ Creado: {png_output.name} (600 DPI)")

        print("5. Generando PDF vectorial...")
        await page.pdf(
            path=str(pdf_output),
            width="297mm",
            height="210mm",
            print_background=True,
            margin={"top": "0", "right": "0", "bottom": "0", "left": "0"}
        )
        print(f"   ✓ Creado: {pdf_output.name} (PDF)")

        await browser.close()
    print("\n¡Proceso finalizado con éxito!")

if __name__ == "__main__":
    asyncio.run(main())