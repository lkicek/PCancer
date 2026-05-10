# -*- coding: utf-8 -*-
"""
Wykresy: Standaryzacja posrednia raka gruczolu krokowego (C61),
powiat plonski, 2019-2023.

Skrypt generuje DWA niezalezne rysunki (po jednym pliku PNG):
  1) wykres_SIR_zachorowania_plonsk_2019_2023.png
  2) wykres_SMR_zgony_plonsk_2019_2023.png

Dane wejsciowe:
  - Liczby zaobserwowane (O_i): pliki CSV (KRN, powiat plonski, 2019-2023)
  - Liczby oczekiwane (E_i):    Tabele 5 i 7 pracy (standaryzacja posrednia
                                wzgl. populacji woj. mazowieckiego)

SIR/SMR z 95% CI metoda Byara (Breslow & Day, IARC 1987).

Uruchomienie lokalne (Windows): zapisz CSV-y w tym samym katalogu co skrypt
(lub uzyj okna dialogowego); wyniki zapisuja sie jako PNG obok skryptu.
"""

import sys
import csv
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

# -----------------------------------------------------------------------------
# 1. Wartosci oczekiwane E_i (z tabel 5 i 7 pracy)
# -----------------------------------------------------------------------------
GROUPS = ["45-49", "50-54", "55-59", "60-64", "65-69",
          "70-74", "75-79", "80-84", "85+"]

E_INC = np.array([1.58, 6.02, 15.58, 36.44, 61.83, 60.44, 32.72, 16.25, 7.42])
E_MOR = np.array([0.14, 0.49,  1.43,  4.16,  7.76, 11.38,  9.43, 10.81, 14.00])

# -----------------------------------------------------------------------------
# 2. Wczytanie liczb zaobserwowanych O_i z CSV
# -----------------------------------------------------------------------------
def _resolve_path(filename):
    """Szuka pliku w CWD i obok skryptu; w razie niepowodzenia – tkinter."""
    here = Path(__file__).parent if "__file__" in globals() else Path.cwd()
    for p in (Path.cwd() / filename, here / filename):
        if p.exists():
            return p
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk(); root.withdraw()
        p = filedialog.askopenfilename(
            title=f"Wskaż plik {filename}",
            filetypes=[("CSV", "*.csv"), ("Wszystkie", "*.*")]
        )
        return Path(p) if p else None
    except Exception:
        return None

def load_observed(filename, value_column):
    path = _resolve_path(filename)
    if path is None or not path.exists():
        sys.exit(f"Nie znaleziono pliku: {filename}")
    obs = {g: 0 for g in GROUPS}

    # Probuj kolejne kodowania typowe dla Windows PL
    for enc in ("utf-8-sig", "cp1250", "utf-8", "latin-1"):
        try:
            with open(path, "r", encoding=enc) as f:
                sample = f.read(4096)
                f.seek(0)
                # Wykryj separator: srednik (polskie locale) lub przecinek
                delim = ";" if sample.count(";") > sample.count(",") else ","
                reader = csv.DictReader(f, delimiter=delim)
                # Usun BOM i biale znaki z nazw kolumn
                if reader.fieldnames:
                    reader.fieldnames = [
                        n.lstrip("\ufeff\u200b").strip() for n in reader.fieldnames
                    ]
                rows = list(reader)

            # Weryfikacja: czy wymagane kolumny istnieja?
            if not rows:
                continue
            first_keys = set(rows[0].keys())
            if "Grupa wiekowa" not in first_keys or value_column not in first_keys:
                # Diagnostyka w razie dalszych problemow
                print(f"  [{enc}] Kolumny w pliku: {list(first_keys)}")
                continue

            for row in rows:
                grp = row["Grupa wiekowa"].strip()
                if grp in obs:
                    obs[grp] = int(row[value_column])
            break  # sukces – przerywamy petle

        except (UnicodeDecodeError, KeyError):
            continue
    else:
        sys.exit(
            f"Nie udalo sie wczytac pliku {filename}.\n"
            "Upewnij sie, ze plik CSV ma naglowki 'Grupa wiekowa' "
            f"i '{value_column}'."
        )

    return np.array([obs[g] for g in GROUPS])

O_INC = load_observed("zachorowaniaPlonsk19_23.csv", "Liczba zachorowań")
O_MOR = load_observed("zgonyPlonsk19_23.csv",        "Liczba zgonów")

# -----------------------------------------------------------------------------
# 3. SIR / SMR + 95% CI metoda Byara
# -----------------------------------------------------------------------------
def byar_ci(O, E):
    """Zwraca (ratio, lower, upper) dla SIR/SMR wg Byara (Breslow & Day 1987)."""
    if E == 0:
        return (np.nan, np.nan, np.nan)
    ratio = O / E
    if O == 0:
        # gorna granica dla O=0:  3.0 / E (Poisson exact)
        return (0.0, 0.0, 3.0 / E)
    lower = (O / E) * (1 - 1.0 / (9 * O) - 1.96 / (3 * np.sqrt(O))) ** 3
    upper = ((O + 1) / E) * (1 - 1.0 / (9 * (O + 1))
                              + 1.96 / (3 * np.sqrt(O + 1))) ** 3
    return (ratio, lower, upper)

SIR, SIR_lo, SIR_hi = byar_ci(O_INC.sum(), E_INC.sum())
SMR, SMR_lo, SMR_hi = byar_ci(O_MOR.sum(), E_MOR.sum())

print(f"Zachorowania:  O={O_INC.sum()}  E={E_INC.sum():.2f}  "
      f"SIR={SIR:.3f}  95% CI [{SIR_lo:.3f}; {SIR_hi:.3f}]")
print(f"Zgony:         O={O_MOR.sum()}  E={E_MOR.sum():.2f}  "
      f"SMR={SMR:.3f}  95% CI [{SMR_lo:.3f}; {SMR_hi:.3f}]")

# -----------------------------------------------------------------------------
# 4. Generowanie rysunkow
# -----------------------------------------------------------------------------
plt.rcParams.update({
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

C_E = "#1f77b4"   # oczekiwane
C_O = "#d62728"   # zaobserwowane
BAR_W = 0.38

def make_figure(observed, expected,
                ratio, ratio_lo, ratio_hi, ratio_label,
                title, ylabel, sum_label,
                label_offset_e, label_offset_o,
                output_filename):
    """Generuje pojedynczy rysunek O vs E w grupach wiekowych."""
    x = np.arange(len(GROUPS))

    fig, ax = plt.subplots(figsize=(10, 6.5))
    ax.bar(x - BAR_W/2, expected, BAR_W,
           label="Oczekiwane (E)", color=C_E, alpha=0.85)
    ax.bar(x + BAR_W/2, observed, BAR_W,
           label="Zaobserwowane (O)", color=C_O, alpha=0.95)

    # etykiety nad slupkami
    e_fmt = "{:.2f}" if expected.max() < 20 else "{:.1f}"
    for xi, (oi, ei) in enumerate(zip(observed, expected)):
        ax.text(xi - BAR_W/2, ei + label_offset_e, e_fmt.format(ei),
                ha="center", fontsize=8, color=C_E)
        ax.text(xi + BAR_W/2, oi + label_offset_o, f"{int(oi)}",
                ha="center", fontsize=8, color=C_O, fontweight="bold")

    ax.set_title(title, fontsize=12)
    ax.set_xlabel("Grupa wiekowa")
    ax.set_ylabel(ylabel)
    ax.set_xticks(x); ax.set_xticklabels(GROUPS)

    # legenda i ramka z wynikami – obie po lewej
    ax.legend(loc="upper left", frameon=False)
    box_x, box_ha = 0.02, "left"

    text = (f"ΣO = {observed.sum()}    ΣE = {expected.sum():.2f}\n"
            f"{ratio_label} = {ratio:.3f}  "
            f"(95% CI: {ratio_lo:.3f}–{ratio_hi:.3f})")
    ax.text(box_x, 0.72, text, transform=ax.transAxes,
            fontsize=10, va="top", ha=box_ha,
            bbox=dict(boxstyle="round,pad=0.5", facecolor="white",
                      edgecolor="lightgray"))

    fig.tight_layout()
    out = Path.cwd() / output_filename
    fig.savefig(out, dpi=200, bbox_inches="tight")
    print(f"Zapisano: {out}")
    return fig

# Rysunek 1 — zachorowania (SIR)
fig1 = make_figure(
    observed=O_INC, expected=E_INC,
    ratio=SIR, ratio_lo=SIR_lo, ratio_hi=SIR_hi, ratio_label="SIR",
    title=("Zachorowania na raka gruczołu krokowego (C61)\n"
           "powiat płoński, 2019–2023 — standaryzacja pośrednia\n"
           "(populacja referencyjna: woj. mazowieckie)"),
    ylabel="Liczba przypadków w okresie 5-letnim",
    sum_label="ΣO/ΣE",
    label_offset_e=1.5, label_offset_o=1.5,
    output_filename="wykres_SIR_zachorowania_plonsk_2019_2023.png",
)

# Rysunek 2 — zgony (SMR)
fig2 = make_figure(
    observed=O_MOR, expected=E_MOR,
    ratio=SMR, ratio_lo=SMR_lo, ratio_hi=SMR_hi, ratio_label="SMR",
    title=("Zgony z powodu raka gruczołu krokowego (C61)\n"
           "powiat płoński, 2019–2023 — standaryzacja pośrednia\n"
           "(populacja referencyjna: woj. mazowieckie)"),
    ylabel="Liczba zgonów w okresie 5-letnim",
    sum_label="ΣO/ΣE",
    label_offset_e=0.4, label_offset_o=0.4,
    output_filename="wykres_SMR_zgony_plonsk_2019_2023.png",
)

plt.show()
