# -*- coding: utf-8 -*-
"""
Wykres: Mortality-to-Incidence Ratio (M/I ratio) wg grup wiekowych
Powiat płoński vs woj. mazowieckie, 2019–2023 (dane 5-letnie łączone)

Dane wejściowe:
  - Pliki CSV z zachorowaniami i zgonami dla powiatu płońskiego (KRN 2019-2023)
  - Mazowsze: liczby bezwzględne obliczone ze współczynników cząstkowych
    (tabele 5 i 7 pracy) × osobolata / 100 000

Kolorystyka zgodna z wcześniejszymi wykresami SIR/SMR:
  #1f77b4 — Mazowsze (niebieski)
  #d62728 — Powiat Płoński (czerwony)

Uruchomienie (Windows):
  1. Umieść skrypt w tym samym folderze co pliki CSV
  2. python mi_ratio_chart.py
  Jeśli pliki CSV są w innym miejscu, skrypt otworzy okno wyboru pliku.
"""

import sys
import csv
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker

# -----------------------------------------------------------------------
# 1. Dane bazowe – Mazowsze (ze współczynników cząstkowych × osobolata)
# -----------------------------------------------------------------------
GROUPS = ["45–49", "50–54", "55–59", "60–64", "65–69",
          "70–74", "75–79", "80–84", "85+"]

# Współczynniki na 100 tys. (tabele 5 i 7 pracy magisterskiej)
R_INC_M = [10.2,  44.4, 117.7, 252.8,  473.0, 661.9, 714.9, 554.7, 318.9]
R_MOR_M = [ 0.9,   3.6,  10.8,  28.8,   59.4, 124.6, 206.1, 369.1, 602.2]

# Osobolata Mazowsze 2019–2023 (BDL GUS)
PY_M = [1_019_835, 800_283, 720_073, 780_640, 759_579,
          555_211, 304_690, 200_470, 181_322]

INC_M = [round(r * py / 100_000) for r, py in zip(R_INC_M, PY_M)]
MOR_M = [round(r * py / 100_000) for r, py in zip(R_MOR_M, PY_M)]

# -----------------------------------------------------------------------
# 2. Wczytanie danych Płońska z plików CSV
# -----------------------------------------------------------------------
def _resolve_path(filename):
    here = Path(__file__).parent if "__file__" in dir() else Path.cwd()
    for p in (Path.cwd() / filename, here / filename):
        if p.exists():
            return p
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk(); root.withdraw()
        p = filedialog.askopenfilename(
            title=f"Wskaż plik: {filename}",
            filetypes=[("CSV", "*.csv"), ("Wszystkie", "*.*")]
        )
        return Path(p) if p else None
    except Exception:
        return None

def load_csv(filename, value_col):
    path = _resolve_path(filename)
    if path is None or not path.exists():
        sys.exit(f"Nie znaleziono pliku: {filename}")
    obs = {g.replace("–", "-"): 0 for g in GROUPS}
    for enc in ("utf-8-sig", "cp1250", "utf-8", "latin-1"):
        try:
            with open(path, "r", encoding=enc) as f:
                sample = f.read(4096); f.seek(0)
                delim = ";" if sample.count(";") > sample.count(",") else ","
                reader = csv.DictReader(f, delimiter=delim)
                if reader.fieldnames:
                    reader.fieldnames = [
                        n.lstrip("\ufeff\u200b").strip() for n in reader.fieldnames
                    ]
                rows = list(reader)
            if not rows:
                continue
            keys = set(rows[0].keys())
            if "Grupa wiekowa" not in keys or value_col not in keys:
                continue
            for row in rows:
                grp = row["Grupa wiekowa"].strip().replace("–", "-")
                if grp in obs:
                    obs[grp] = int(row[value_col])
            break
        except (UnicodeDecodeError, KeyError):
            continue
    else:
        sys.exit(f"Nie udało się wczytać pliku {filename}.")
    return [obs[g.replace("–", "-")] for g in GROUPS]

INC_P = load_csv("zachorowaniaPlonsk19_23.csv", "Liczba zachorowań")
MOR_P = load_csv("zgonyPlonsk19_23.csv",        "Liczba zgonów")

# -----------------------------------------------------------------------
# 3. Obliczenie M/I ratio
# -----------------------------------------------------------------------
def mi(mort, inc):
    """M/I ratio; None gdy brak zachorowań."""
    return mort / inc if inc > 0 else None

MI_M = [mi(m, i) for m, i in zip(MOR_M, INC_M)]
MI_P = [mi(m, i) for m, i in zip(MOR_P, INC_P)]

# Agregaty
mi_m_total = sum(MOR_M) / sum(INC_M)
mi_p_total = sum(MOR_P) / sum(INC_P) if sum(INC_P) > 0 else None

print("Mazowsze M/I łącznie:      {:.3f}".format(mi_m_total))
print("Powiat Płoński M/I łącznie:{:.3f}".format(mi_p_total or float("nan")))
print()
print(f"{'Grupa':<8} {'M/I Mazowsze':>13} {'M/I Płońsk':>12}")
for g, mm, mp in zip(GROUPS, MI_M, MI_P):
    mp_str = f"{mp:.3f}" if mp is not None else "  n/d"
    print(f"{g:<8} {mm:>13.3f} {mp_str:>12}")

# -----------------------------------------------------------------------
# 4. Wykres
# -----------------------------------------------------------------------
C_MAZ  = "#1f77b4"   # niebieski – Mazowsze
C_PLON = "#d62728"   # czerwony  – Powiat Płoński

plt.rcParams.update({
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

n  = len(GROUPS)
x  = np.arange(n)
w  = 0.38                    # szerokość słupka

fig, ax = plt.subplots(figsize=(11, 6.5))

# Słupki
bars_m = ax.bar(x - w/2, MI_M, w, color=C_MAZ,  alpha=0.85, label="Mazowsze")
bars_p = []
for xi, val in enumerate(MI_P):
    if val is not None:
        b = ax.bar(xi + w/2, val, w, color=C_PLON, alpha=0.95)
        bars_p.append(b)
    else:
        # brak zachorowań — pionowa adnotacja
        ax.text(xi + w/2, 0.02, "nd.", ha="center", va="bottom",
                fontsize=8, color=C_PLON, rotation=90)

# Etykiety wartości nad słupkami
for xi, val in enumerate(MI_M):
    ax.text(xi - w/2, val + 0.018, f"{val:.3f}",
            ha="center", va="bottom", fontsize=7.5, color=C_MAZ)

for xi, val in enumerate(MI_P):
    if val is not None and val > 0:
        ax.text(xi + w/2, val + 0.018, f"{val:.3f}",
                ha="center", va="bottom", fontsize=7.5,
                color=C_PLON, fontweight="bold")
    elif val == 0:
        ax.text(xi + w/2, 0.018, "0",
                ha="center", va="bottom", fontsize=7.5,
                color=C_PLON, fontweight="bold")

# Linie referencyjne (poziomy agregat)
ax.axhline(mi_m_total,  color=C_MAZ,  linestyle="--", linewidth=1.2, alpha=0.7)
ax.axhline(mi_p_total,  color=C_PLON, linestyle="--", linewidth=1.2, alpha=0.7)

# Etykiety linii referencyjnych
ymax = ax.get_ylim()[1]
ax.text(n - 0.05, mi_m_total + 0.015,
        f"M/I Mazowsze = {mi_m_total:.3f}",
        ha="right", va="bottom", fontsize=8, color=C_MAZ,
        bbox=dict(facecolor="white", edgecolor="none", alpha=0.7, pad=1))
ax.text(n - 0.05, mi_p_total + 0.015,
        f"M/I Płońsk = {mi_p_total:.3f}",
        ha="right", va="bottom", fontsize=8, color=C_PLON,
        bbox=dict(facecolor="white", edgecolor="none", alpha=0.7, pad=1))

# Osie i tytuł
ax.set_xticks(x)
ax.set_xticklabels(GROUPS)
ax.set_xlabel("Grupa wiekowa")
ax.set_ylabel("M/I ratio (zgony / zachorowania)")
ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.2f"))

ax.set_title(
    "Mortality-to-Incidence Ratio (M/I ratio) wg grup wiekowych\n"
    "Powiat Płoński vs Mazowsze (2019–2023, dane 5-letnie łącznie)",
    fontsize=12
)

# Legenda
patch_m = mpatches.Patch(color=C_MAZ,  alpha=0.85, label="Mazowsze")
patch_p = mpatches.Patch(color=C_PLON, alpha=0.95, label="Powiat Płoński")
ax.legend(handles=[patch_m, patch_p], loc="upper left", frameon=False)

# Adnotacja metodyczna
plt.tight_layout()

fig.text(0.01, -0.03,
         "",
         fontsize=8, color="gray", ha="left", va="top")

out = Path.cwd() / "wykres_MI_ratio_plonsk_2019_2023.png"
fig.savefig(out, dpi=200, bbox_inches="tight")
print(f"\nZapisano: {out}")
plt.show()
