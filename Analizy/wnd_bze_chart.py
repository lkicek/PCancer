# -*- coding: utf-8 -*-
"""
Wykres: Wskaźnik Nasycenia Diagnostycznego (WND) i
        Badania na Zachorowanie Oczekiwane (BZE)
Powiat płoński, 2022–2025

Lewy panel  – słupki USG i MRI z wartościami WND i Σ nad każdą parą
Prawy panel – dwa podpanele stacked:
              górny: linia WND (wartości bezwzględne)
              dolny: linia BZE (wartości bezwzględne)
              + indeks zmiany 2022=100 jako wspólny kontekst

Wzory:
  WND = (badania / mężczyźni 45+) × 1000
  BZE = badania / E_roczne  (E_roczne = 47,66 z analizy SIR)

Źródło: SPZZOZ Płońsk, Multi-Med, BDL GUS, obliczenia własne.
"""

from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.lines import Line2D

# -----------------------------------------------------------------------
# 1. Dane
# -----------------------------------------------------------------------
YEARS    = [2022, 2023, 2024, 2025]
USG      = [590,  496,  390,  430]
MRI      = [ 50,  198,  274,  474]
TOTAL    = [u + m for u, m in zip(USG, MRI)]
M45      = [17_904, 18_161, 18_250, 18_350]
E_ROCZNE = 47.66

WND = [round(t / m * 1000, 1) for t, m in zip(TOTAL, M45)]
BZE = [round(t / E_ROCZNE,  1) for t in TOTAL]

# Indeksy 2022 = 100
WND_idx = [round(v / WND[0] * 100, 1) for v in WND]
BZE_idx = [round(v / BZE[0] * 100, 1) for v in BZE]

# -----------------------------------------------------------------------
# 2. Kolory
# -----------------------------------------------------------------------
C_USG = "#1f77b4"
C_MRI = "#d62728"
C_WND = "#1f77b4"
C_BZE = "#d62728"

plt.rcParams.update({"font.size": 10, "axes.spines.top": False})

# -----------------------------------------------------------------------
# 3. Figura: 2 kolumny, prawa podzielona na 2 wiersze
# -----------------------------------------------------------------------
fig = plt.figure(figsize=(13, 7.0))

# Zewnętrzny GridSpec: lewa kolumna | prawa kolumna
outer = gridspec.GridSpec(1, 2, width_ratios=[1.2, 1], wspace=0.38,
                          left=0.07, right=0.96, top=0.82, bottom=0.13)

ax_l = fig.add_subplot(outer[0])

# Prawa kolumna: dwa wiersze, mały odstęp
inner = gridspec.GridSpecFromSubplotSpec(
    2, 1, subplot_spec=outer[1], hspace=0.55)
ax_wnd = fig.add_subplot(inner[0])
ax_bze = fig.add_subplot(inner[1])

fig.suptitle(
    "Wskaźnik Nasycenia Diagnostycznego (WND) i\n"
    "Badania na Zachorowanie Oczekiwane (BZE) — powiat płoński, 2022–2025",
    fontsize=12, y=0.98)

# -----------------------------------------------------------------------
# LEWY PANEL – słupki USG / MRI
# -----------------------------------------------------------------------
x = np.arange(len(YEARS))
w = 0.35

ax_l.bar(x - w/2, USG, w, color=C_USG, alpha=0.85, label="USG")
ax_l.bar(x + w/2, MRI, w, color=C_MRI, alpha=0.95, label="MRI")

for xi in range(len(YEARS)):
    ax_l.text(xi - w/2, USG[xi] + 8, str(USG[xi]),
              ha="center", fontsize=8.5, color=C_USG, fontweight="bold")
    ax_l.text(xi + w/2, MRI[xi] + 8, str(MRI[xi]),
              ha="center", fontsize=8.5, color=C_MRI, fontweight="bold")

for xi in range(len(YEARS)):
    top_y = max(USG[xi], MRI[xi]) + 55
    ax_l.text(xi, top_y,
              f"Σ = {TOTAL[xi]}\nWND = {WND[xi]}",
              ha="center", fontsize=8.5,
              bbox=dict(boxstyle="round,pad=0.35", facecolor="lightyellow",
                        edgecolor="#aaaaaa", alpha=0.92))

ax_l.set_title("Liczba badań USG i MRI prostaty\n"
               "z wartościami WND [liczba badań / 1000 mężczyzn 45+]", fontsize=10)
ax_l.set_xlabel("Rok")
ax_l.set_ylabel("Liczba badań")
ax_l.set_xticks(x); ax_l.set_xticklabels(YEARS)
ax_l.set_ylim(0, max(max(USG), max(MRI)) * 1.75)
ax_l.legend(loc="upper right", frameon=False)
ax_l.spines["right"].set_visible(False)

# -----------------------------------------------------------------------
# PRAWY GÓRNY – WND (wartości bezwzgl. + indeks)
# -----------------------------------------------------------------------
ax_wnd2 = ax_wnd.twinx()

# Wartości bezwzględne (lewa oś)
ax_wnd.plot(YEARS, WND, color=C_WND, marker="o",
            linewidth=2.2, markersize=8, zorder=3)
for yr, val, idx in zip(YEARS, WND, WND_idx):
    ax_wnd.text(yr, val + 1.4, f"{val:.1f}",
                ha="center", fontsize=8.5, color=C_WND, fontweight="bold")

# Indeks (prawa oś, szary)
ax_wnd2.plot(YEARS, WND_idx, color="#999999", marker="^",
             linewidth=1.4, markersize=6, linestyle=":", zorder=2)
for yr, idx in zip(YEARS, WND_idx):
    label_y = 88 if idx <= 115 else idx - 16
    ax_wnd2.text(yr, label_y, f"({idx:.0f})",
                 ha="center", fontsize=7.5, color="#777777")

ax_wnd2.axhline(100, color="#bbbbbb", linestyle="--", linewidth=1.0)
ax_wnd2.set_ylabel("Indeks 2022=100", color="#999999", fontsize=8)
ax_wnd2.tick_params(axis="y", labelcolor="#999999", labelsize=8)

ax_wnd.set_title("WND [liczba badań / 1000 mężczyzn 45+]", fontsize=9.5, color=C_WND)
ax_wnd.set_ylabel("Liczba badań", color=C_WND, fontsize=9)
ax_wnd.tick_params(axis="y", labelcolor=C_WND)
ax_wnd.set_xticks(YEARS); ax_wnd.set_xticklabels([])   # bez etykiet osi X
ax_wnd.set_ylim(0, max(WND) * 1.45)
ax_wnd2.set_ylim(0, max(WND_idx) * 1.45)
ax_wnd.spines["top"].set_visible(False)

# -----------------------------------------------------------------------
# PRAWY DOLNY – BZE (wartości bezwzgl. + indeks)
# -----------------------------------------------------------------------
ax_bze2 = ax_bze.twinx()

ax_bze.plot(YEARS, BZE, color=C_BZE, marker="s",
            linewidth=2.2, markersize=8, linestyle="--", zorder=3)
for yr, val in zip(YEARS, BZE):
    ax_bze.text(yr, val + 0.6, f"{val:.1f}",
                ha="center", fontsize=8.5, color=C_BZE, fontweight="bold")

ax_bze2.plot(YEARS, BZE_idx, color="#999999", marker="^",
             linewidth=1.4, markersize=6, linestyle=":", zorder=2)
for yr, idx in zip(YEARS, BZE_idx):
    label_y = 88 if idx <= 115 else idx - 16
    ax_bze2.text(yr, label_y, f"({idx:.0f})",
                 ha="center", fontsize=7.5, color="#777777")

ax_bze2.axhline(100, color="#bbbbbb", linestyle="--", linewidth=1.0)
ax_bze2.set_ylabel("Indeks 2022=100", color="#999999", fontsize=8)
ax_bze2.tick_params(axis="y", labelcolor="#999999", labelsize=8)

# Linia referencyjna BZE = 1
ax_bze.axhline(1.0, color="#555555", linestyle=":", linewidth=1.2, alpha=0.7)
ax_bze.text(YEARS[-1] + 0.07, 1.8, "BZE = 1",
            fontsize=8, color="#555555", ha="left")

ax_bze.set_title(f"BZE [liczba badań / E_roczne = {E_ROCZNE}]",
                 fontsize=9.5, color=C_BZE)
ax_bze.set_ylabel("Liczba badań", color=C_BZE, fontsize=9)
ax_bze.tick_params(axis="y", labelcolor=C_BZE)
ax_bze.set_xlabel("Rok")
ax_bze.set_xticks(YEARS)
ax_bze.set_ylim(0, max(BZE) * 1.45)
ax_bze2.set_ylim(0, max(BZE_idx) * 1.45)
ax_bze.spines["top"].set_visible(False)

# Wspólna legenda prawych paneli
legend_handles = [
    Line2D([0],[0], color=C_WND, marker="o",  linewidth=2,
           label="WND (wartość bezwzgl., lewa oś)"),
    Line2D([0],[0], color=C_BZE, marker="s",  linewidth=2, linestyle="--",
           label="BZE (wartość bezwzgl., lewa oś)"),
    Line2D([0],[0], color="#999999", marker="^", linewidth=1.4, linestyle=":",
           label="Indeks 2022=100 (prawa oś)"),
]
ax_wnd.legend(handles=legend_handles[:1] + legend_handles[2:], loc="upper left",
              frameon=False, fontsize=8)
ax_bze.legend(handles=legend_handles[1:], loc="upper left",
              frameon=False, fontsize=8)


# -----------------------------------------------------------------------
# Zapis
# -----------------------------------------------------------------------
out = Path.cwd() / "wykres_WND_BZE_plonsk_2022_2025.png"
fig.savefig(out, dpi=200, bbox_inches="tight")
print(f"Zapisano: {out}")

print(f"\n{'Rok':<6} {'WND':>6} {'WND_i':>7} {'BZE':>6} {'BZE_i':>7}")
for i, yr in enumerate(YEARS):
    print(f"{yr:<6} {WND[i]:>6.1f} {WND_idx[i]:>7.1f} "
          f"{BZE[i]:>6.1f} {BZE_idx[i]:>7.1f}")

plt.show()
