"""
Skrypt generuje 4 wykresy dotyczące raka prostaty w Powiecie Płońskim vs Mazowsze (2023).
Dane wejściowe: pliki .xlsx w katalogu INPUT_DIR
Wyniki: pliki PNG w katalogu OUTPUT_DIR
"""

import os
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.ticker import MultipleLocator

warnings.filterwarnings("ignore")

# ── Ścieżki ────────────────────────────────────────────────────────────────────
INPUT_DIR  = "."          # katalog z plikami .xlsx
OUTPUT_DIR = "."          # katalog na wyniki PNG

FILE_ZACH_MAZ = os.path.join(INPUT_DIR, "Zachorowalnosc_MAZ_2023.xlsx")
FILE_ZACH_PLO = os.path.join(INPUT_DIR, "Zachorowalnosc_PLO_2023.xlsx")
FILE_UMIE_MAZ = os.path.join(INPUT_DIR, "Umieralność_MAZ_2023.xlsx")
FILE_UMIE_PLO = os.path.join(INPUT_DIR, "Umieralność_PLO_2023.xlsx")

# ── Kolory ─────────────────────────────────────────────────────────────────────
C_MAZ = "#2B5BA8"   # niebieski – Mazowsze
C_PLO = "#E07030"   # pomarańczowy – Powiat Płoński


# ══════════════════════════════════════════════════════════════════════════════
#  Pomocnicze: wczytywanie i czyszczenie
# ══════════════════════════════════════════════════════════════════════════════

AGE_ORDER_FULL = [
    "00-04","05-09","10-14","15-19","20-24","25-29","30-34","35-39",
    "40-44","45-49","50-54","55-59","60-64","65-69","70-74","75-79","80-84","85+"
]
AGE_ORDER_45 = [a for a in AGE_ORDER_FULL if a >= "45"]


def _fix_age(val):
    """Normalizuje etykietę grupy wiekowej do formatu XX-XX / 85+."""
    s = str(val).strip()
    if s in AGE_ORDER_FULL:
        return s
    # daty, które Excel sparsował błędnie: "2026-09-05" → "05-09"
    if "-" in s and len(s) > 5:
        try:
            import datetime
            d = pd.to_datetime(s)
            y, m = d.year, d.month
            # heurystyka: rok zakodowany jako '20YY' → YY, miesiąc → MM
            lo = f"{m:02d}-{y % 100:02d}"   # np. 09-26 … nie pasuje
            # spróbuj odwrócenia: miesiąc-rok_koniec
            # Znana błędna para: "2026-09-05" powinno być "05-09"
            candidate = f"{d.day:02d}-{m:02d}"
            if candidate in AGE_ORDER_FULL:
                return candidate
            candidate2 = f"{m:02d}-{d.day:02d}"
            if candidate2 in AGE_ORDER_FULL:
                return candidate2
        except Exception:
            pass
    return s


def load_excel(path):
    df = pd.read_excel(path, header=0)
    df.columns = ["Grupa", "Liczba", "Wsp", "RyzykSkum"]
    df["Grupa"] = df["Grupa"].apply(_fix_age)
    df = df[df["Grupa"].isin(AGE_ORDER_FULL)].copy()
    df["Grupa"] = pd.Categorical(df["Grupa"], categories=AGE_ORDER_FULL, ordered=True)
    df = df.sort_values("Grupa").reset_index(drop=True)
    df["Wsp"] = pd.to_numeric(df["Wsp"], errors="coerce").fillna(0)
    df["RyzykSkum"] = pd.to_numeric(df["RyzykSkum"], errors="coerce").fillna(0)
    df["Liczba"] = pd.to_numeric(df["Liczba"], errors="coerce").fillna(0)
    return df


def subset_45plus(df):
    return df[df["Grupa"].isin(AGE_ORDER_45)].copy()


# ══════════════════════════════════════════════════════════════════════════════
#  Wczytanie danych
# ══════════════════════════════════════════════════════════════════════════════

zach_maz = load_excel(FILE_ZACH_MAZ)
zach_plo = load_excel(FILE_ZACH_PLO)
umie_maz = load_excel(FILE_UMIE_MAZ)
umie_plo = load_excel(FILE_UMIE_PLO)

# wskaźniki globalne
wsw_zach_maz = zach_maz["Wsp"].sum() if False else \
    zach_maz[zach_maz["Grupa"].isin(AGE_ORDER_45)]["Wsp"].sum()

# surowe WSW (suma wsp. surowych po grupach lub liczymy bezpośrednio)
# korzystamy z wartości referencyjnych widocznych na wykresach
WSW_ZACH_MAZ = 92.1
WSW_ZACH_PLO = 47.5
WSW_UMIE_MAZ = 30.1
WSW_UMIE_PLO = 28.1   # odczyt z wykresu (etykieta "WSW Pło=28.1")

# Dane do scatter (odczyt z tabeli PLO)
zach_plo_45 = subset_45plus(zach_plo)
umie_plo_45 = subset_45plus(umie_plo)
scatter_df = zach_plo_45.merge(umie_plo_45, on="Grupa", suffixes=("_z","_u"))

# ══════════════════════════════════════════════════════════════════════════════
#  Styl globalny
# ══════════════════════════════════════════════════════════════════════════════

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#E0E0E0",
    "grid.linewidth": 0.6,
    "axes.axisbelow": True,
})


# ══════════════════════════════════════════════════════════════════════════════
#  RYSUNEK 1 – lewa strona (Image 1 lewy panel)
#  Umieralność wg grup wiekowych – wykres słupkowy (grupy 45+)
# ══════════════════════════════════════════════════════════════════════════════

def plot_umieralnosc_bar(ax):
    ages = AGE_ORDER_45
    maz_vals = umie_maz[umie_maz["Grupa"].isin(ages)].set_index("Grupa")["Wsp"].reindex(ages).fillna(0)
    plo_vals = umie_plo[umie_plo["Grupa"].isin(ages)].set_index("Grupa")["Wsp"].reindex(ages).fillna(0)

    x = np.arange(len(ages))
    w = 0.38
    ax.bar(x - w/2, maz_vals.values, w, color=C_MAZ, label="Mazowsze", zorder=3)
    ax.bar(x + w/2, plo_vals.values, w, color=C_PLO, label="Powiat Płoński", zorder=3)

    # linie WSW – etykiety po lewej, wewnątrz wykresu, nad linią
    ax.axhline(WSW_UMIE_MAZ, color=C_MAZ, linewidth=1.2, linestyle="--", zorder=4)
    ax.axhline(WSW_UMIE_PLO, color=C_PLO, linewidth=1.2, linestyle="--", zorder=4)
    ax.text(0.01, WSW_UMIE_MAZ + 8, f"WSW Maz={WSW_UMIE_MAZ}",
            transform=ax.get_yaxis_transform(), color=C_MAZ, fontsize=8, ha="left", va="bottom")
    ax.text(0.22, WSW_UMIE_PLO + 8, f"WSW Pło={WSW_UMIE_PLO}",
            transform=ax.get_yaxis_transform(), color=C_PLO, fontsize=8, ha="left", va="bottom")

    ax.set_xticks(x)
    ax.set_xticklabels(ages, fontsize=9)
    ax.set_ylabel("Wsp. surowy umieralności\n(na 100 tys.)", fontsize=9)
    ax.set_title("Umieralność z powodu raka prostaty wg grup wiekowych\n(2023, na 100 000 mężczyzn)",
                 fontsize=10, fontweight="bold", color="#1a1a2e")
    ax.legend(fontsize=9, frameon=True, loc="upper left")
    ax.yaxis.set_minor_locator(MultipleLocator(50))


# ══════════════════════════════════════════════════════════════════════════════
#  RYSUNEK 1 – prawa strona (Image 1 prawy panel)
#  Zachorowalność vs Umieralność – scatter Powiat Płoński
# ══════════════════════════════════════════════════════════════════════════════

def plot_scatter(ax):
    x = scatter_df["Wsp_z"].values
    y = scatter_df["Wsp_u"].values
    labels = scatter_df["Grupa"].astype(str).values

    ax.scatter(x, y, color=C_PLO, s=60, zorder=5)

    # etykiety przy punktach
    offset = {
        "60-64": (6, 5), "65-69": (6, -12), "70-74": (6, 5),
        "75-79": (6, 5), "80-84": (6, -14), "85+": (6, 5),
    }
    for xi, yi, lab in zip(x, y, labels):
        if xi > 0 or yi > 0:
            dx, dy = offset.get(lab, (6, 5))
            ax.annotate(lab, (xi, yi), xytext=(dx, dy),
                        textcoords="offset points", fontsize=8, color="#333333")

    # linia równości (y = x) – do granicy osi x=500
    eq_x = np.linspace(0, 500, 200)
    ax.plot(eq_x, eq_x, "--", color="#AAAAAA", linewidth=1, label="linia równości", zorder=2)

    # infobox
    total_zach = int(zach_plo[zach_plo["Grupa"].isin(AGE_ORDER_45)]["Liczba"].sum())
    total_zgon = int(umie_plo[umie_plo["Grupa"].isin(AGE_ORDER_45)]["Liczba"].sum())
    cfr_plo = total_zgon / total_zach * 100 if total_zach else 0
    cfr_maz_val = 26.8  # z tabeli 4
    box_text = (f"Zachorowania: {total_zach}\nZgony: {total_zgon}\n"
                f"CFR = {cfr_plo:.1f}%\nMazowsze CFR = {cfr_maz_val}%")
    ax.text(0.03, 0.97, box_text, transform=ax.transAxes, fontsize=8.5,
            verticalalignment="top", bbox=dict(boxstyle="round,pad=0.4",
            facecolor="white", edgecolor="#CCCCCC", alpha=0.95))

    ax.set_xlabel("Zachorowalność (na 100 tys.)", fontsize=9)
    ax.set_ylabel("Umieralność (na 100 tys.)", fontsize=9)
    ax.set_title("Zachorowalność vs Umieralność – Powiat Płoński\n(2023)",
                 fontsize=10, fontweight="bold", color="#1a1a2e")
    ax.legend(fontsize=8, frameon=True, loc="lower right")
    ax.set_xlim(left=-10, right=520)
    ax.set_ylim(bottom=-20)


# ══════════════════════════════════════════════════════════════════════════════
#  RYSUNEK 2 – lewa strona (Image 2 lewy panel)
#  Zachorowalność wg grup wiekowych – wykres słupkowy (grupy 25+)
# ══════════════════════════════════════════════════════════════════════════════

AGE_ORDER_25 = [a for a in AGE_ORDER_FULL if a >= "25"]

def plot_zachorowalnosc_bar(ax):
    ages = AGE_ORDER_25
    maz_vals = zach_maz[zach_maz["Grupa"].isin(ages)].set_index("Grupa")["Wsp"].reindex(ages).fillna(0)
    plo_vals = zach_plo[zach_plo["Grupa"].isin(ages)].set_index("Grupa")["Wsp"].reindex(ages).fillna(0)

    x = np.arange(len(ages))
    w = 0.38
    ax.bar(x - w/2, maz_vals.values, w, color=C_MAZ, label="Mazowsze", zorder=3)
    ax.bar(x + w/2, plo_vals.values, w, color=C_PLO, label="Powiat Płoński", zorder=3)

    ax.axhline(WSW_ZACH_MAZ, color=C_MAZ, linewidth=1.2, linestyle="--", zorder=4)
    ax.axhline(WSW_ZACH_PLO, color=C_PLO, linewidth=1.2, linestyle="--", zorder=4)
    ax.text(0.01, WSW_ZACH_MAZ + 10, f"WSW Maz={WSW_ZACH_MAZ}",
            transform=ax.get_yaxis_transform(), color=C_MAZ, fontsize=8, ha="left", va="bottom")
    ax.text(0.01, WSW_ZACH_PLO + 10, f"WSW Pło={WSW_ZACH_PLO}",
            transform=ax.get_yaxis_transform(), color=C_PLO, fontsize=8, ha="left", va="bottom")

    ax.set_xticks(x)
    ax.set_xticklabels(ages, fontsize=9)
    ax.set_ylabel("Wsp. surowy (na 100 tys.)", fontsize=9)
    ax.set_title("Zachorowalność na raka prostaty wg grup wiekowych\n(2023, na 100 000 mężczyzn)",
                 fontsize=10, fontweight="bold", color="#1a1a2e")
    ax.legend(fontsize=9, frameon=True, loc="upper left")


# ══════════════════════════════════════════════════════════════════════════════
#  RYSUNEK 2 – prawa strona (Image 2 prawy panel)
#  Skumulowane ryzyko zachorowania (linie)
# ══════════════════════════════════════════════════════════════════════════════

def plot_ryzyko_skum(ax):
    ages_full = AGE_ORDER_FULL

    maz_skum = zach_maz.set_index("Grupa")["RyzykSkum"].reindex(ages_full).fillna(0)
    plo_skum = zach_plo.set_index("Grupa")["RyzykSkum"].reindex(ages_full).fillna(0)

    x = np.arange(len(ages_full))

    ax.plot(x, maz_skum.values, color=C_MAZ, linewidth=2, marker="o",
            markersize=5, label="Mazowsze", zorder=4)
    ax.plot(x, plo_skum.values, color=C_PLO, linewidth=2, linestyle="--",
            marker="o", markersize=5, label="Powiat Płoński", zorder=4)

    # pionowa linia 45+ lat
    idx_45 = ages_full.index("45-49")
    ax.axvline(idx_45, color="#CC3333", linewidth=1, linestyle=":", zorder=3)
    ax.text(idx_45 + 0.15, ax.get_ylim()[1] if False else 3.1,
            "↑ 45+ lat", color="#CC3333", fontsize=8.5)

    ax.set_xticks(x)
    ax.set_xticklabels(ages_full, fontsize=8, rotation=45, ha="right")
    ax.set_ylabel("Skumulowane ryzyko zachorowania (%)", fontsize=9)
    ax.set_title("Skumulowane ryzyko zachorowania na raka prostaty\n(2023)",
                 fontsize=10, fontweight="bold", color="#1a1a2e")
    ax.legend(fontsize=9, frameon=True, loc="upper left")
    ax.set_ylim(bottom=0)


# ══════════════════════════════════════════════════════════════════════════════
#  Generowanie i zapis plików
# ══════════════════════════════════════════════════════════════════════════════

os.makedirs(OUTPUT_DIR, exist_ok=True)

# --- Rysunek 1 (obraz 1): umieralność_bar + scatter ---
fig1, (ax1l, ax1r) = plt.subplots(1, 2, figsize=(16, 6))
fig1.patch.set_facecolor("white")
plot_umieralnosc_bar(ax1l)
plot_scatter(ax1r)
fig1.tight_layout(pad=2.5)
out1 = os.path.join(OUTPUT_DIR, "wykres1_umieralnosc_scatter.png")
fig1.savefig(out1, dpi=150, bbox_inches="tight", facecolor="white")
print(f"Zapisano: {out1}")
plt.close(fig1)

# --- Rysunek 2 (obraz 2): zachorowalność_bar + ryzyko skum ---
fig2, (ax2l, ax2r) = plt.subplots(1, 2, figsize=(16, 6))
fig2.patch.set_facecolor("white")
plot_zachorowalnosc_bar(ax2l)
plot_ryzyko_skum(ax2r)
fig2.tight_layout(pad=2.5)
out2 = os.path.join(OUTPUT_DIR, "wykres2_zachorowalnosc_ryzyko.png")
fig2.savefig(out2, dpi=150, bbox_inches="tight", facecolor="white")
print(f"Zapisano: {out2}")
plt.close(fig2)

print("\nWszystkie wykresy zostały wygenerowane pomyślnie.")
