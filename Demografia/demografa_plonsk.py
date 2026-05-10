"""
Analiza demograficzna – Powiat Płoński
Rysunek 1: Struktura wiekowa mężczyzn (2024) + Trend liczebności mężczyzn 45+ (2019–2024)
Dane: BDL GUS, obliczenia własne
"""

import matplotlib
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

# ── Parametry wyjściowe ────────────────────────────────────────────────────────
OUTPUT_PATH = "Rysunek1_Demografia_Plonsk.png"
DPI = 180

# ── Kolory zgodne z tezą ──────────────────────────────────────────────────────
COL_RISK   = "#E07B39"   # pomarańczowy – mężczyźni ≥ 45 lat (grupa ryzyka)
COL_YOUNG  = "#5B9BD5"   # niebieski    – mężczyźni < 45 lat
COL_LINE   = "#1A1A2E"   # ciemny       – linia trendu % udziału

# ── DANE: struktura wiekowa mężczyzn 2024 (BDL GUS) ──────────────────────────
# Grupy wiekowe od najstarszej do najmłodszej (kolejność wyświetlania na osi Y)
wiek_etykiety = [
    "70 i więcej",
    "65–69", "60–64", "55–59", "50–54", "45–49",   # ← grupa ryzyka (45+)
    "40–44", "35–39", "30–34", "25–29",
    "20–24", "15–19", "10–14", "5–9",  "0–4",
]
liczba_mezczyzn = [
    4320,
    2724, 2518, 2592, 2854, 3344,   # 45+
    3442, 2940, 2656, 2437,
    2362, 2485, 2214, 2268, 1797,
]
# Grupy ryzyka (45+): pierwsze 6 pozycji na liście (idx 0–5)
PROG_RYZY = 6   # liczba grup wiekowych należących do 45+

kolory_grup = [COL_RISK] * PROG_RYZY + [COL_YOUNG] * (len(wiek_etykiety) - PROG_RYZY)

# ── DANE: trend 2019–2024 ─────────────────────────────────────────────────────
lata   = [2019, 2020, 2021, 2022, 2023, 2024]
m45    = [17398, 17647, 17708, 17904, 18161, 18352]   # liczba mężczyzn 45+
udzial = [40.60, 42.03, 42.50, 43.20, 44.00, 44.80]  # % wśród mężczyzn

# ── Rysowanie ─────────────────────────────────────────────────────────────────
fig, (ax1, ax2) = plt.subplots(
    1, 2,
    figsize=(14, 7),
    gridspec_kw={"width_ratios": [1.05, 1]},
)
fig.subplots_adjust(wspace=0.38, left=0.13, right=0.97, top=0.91, bottom=0.09)

# ── Panel lewy: poziomy wykres słupkowy – struktura wiekowa ──────────────────
y_pos = np.arange(len(wiek_etykiety))
bars = ax1.barh(y_pos, liczba_mezczyzn, color=kolory_grup,
                edgecolor="white", linewidth=0.4, height=0.72)

# Etykiety wartości na końcu słupków
for bar, val in zip(bars, liczba_mezczyzn):
    ax1.text(
        bar.get_width() + 30, bar.get_y() + bar.get_height() / 2,
        f"{val:,}".replace(",", " "),
        va="center", ha="left", fontsize=7.5, color="#333333",
    )

ax1.set_yticks(y_pos)
ax1.set_yticklabels(wiek_etykiety, fontsize=8.5)
ax1.set_xlabel("Liczba mężczyzn", fontsize=9)
ax1.set_title(
    "Struktura wiekowa mężczyzn\nPowiat Płoński (2024)",
    fontsize=10.5, fontweight="bold", pad=8,
)
ax1.set_xlim(0, max(liczba_mezczyzn) * 1.28)
ax1.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}".replace(",", " ")))
ax1.tick_params(axis="x", labelsize=8)
ax1.spines[["top", "right"]].set_visible(False)
ax1.grid(axis="x", linestyle="--", linewidth=0.4, alpha=0.5)

# Legenda
from matplotlib.patches import Patch
legenda = [
    Patch(facecolor=COL_RISK,  label="Wiek 45+ (grupa ryzyka)"),
    Patch(facecolor=COL_YOUNG, label="Wiek < 45"),
]
ax1.legend(handles=legenda, fontsize=8, loc="upper right",
           bbox_to_anchor=(1.0, 0.97),
           framealpha=0.85, edgecolor="#cccccc")

# ── Panel prawy: słupki + linia trendu % ─────────────────────────────────────
x_pos = np.arange(len(lata))
bar_width = 0.55

# Słupki (wszystkie lata: 2019 szary – rok bazowy przed zmianą grupy ryzyka)
bar_kolory = ["#C0392B" if rok >= 2020 else "#B0B0B0" for rok in lata]
bars2 = ax2.bar(x_pos, m45, width=bar_width, color=COL_RISK,
                edgecolor="white", linewidth=0.5, zorder=2)

# Etykiety na słupkach
for bar, val in zip(bars2, m45):
    ax2.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height() + 80,
        f"{val:,}".replace(",", " "),
        ha="center", va="bottom", fontsize=8.5,
        fontweight="bold", color="#1A1A2E",
    )

ax2.set_xticks(x_pos)
ax2.set_xticklabels([str(r) for r in lata], fontsize=9)
ax2.set_ylabel("Liczba mężczyzn 45+", fontsize=9, color="#1A1A2E")
ax2.set_ylim(0, max(m45) * 1.15)
ax2.yaxis.set_major_formatter(
    mticker.FuncFormatter(lambda x, _: f"{int(x):,}".replace(",", " "))
)
ax2.tick_params(axis="y", labelsize=8, labelcolor="#1A1A2E")
ax2.spines[["top", "right"]].set_visible(False)
ax2.grid(axis="y", linestyle="--", linewidth=0.4, alpha=0.4, zorder=0)

# Oś wtórna – % udziału
ax2b = ax2.twinx()
ax2b.plot(x_pos, udzial, color=COL_LINE, marker="o",
          markersize=5.5, linewidth=1.8, zorder=3, label="Udział % wśród mężczyzn")
ax2b.set_ylabel("Udział % wśród mężczyzn", fontsize=9, color=COL_LINE)
ax2b.tick_params(axis="y", labelsize=8, labelcolor=COL_LINE)
ax2b.set_ylim(39, 47)
ax2b.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.1f}%"))
ax2b.spines[["top"]].set_visible(False)

# Etykiety na linii
for xi, yi in zip(x_pos, udzial):
    ax2b.text(xi, yi + 0.25, f"{yi:.2f}%", ha="center", fontsize=7.5, color=COL_LINE)

ax2.set_title(
    "Trend liczebności mężczyzn 45+\nPowiat Płoński (2019–2024)",
    fontsize=10.5, fontweight="bold", pad=8,
)

# Legenda panelu prawego
from matplotlib.lines import Line2D
leg_handles = [
    Patch(facecolor=COL_RISK,  label="Liczba mężczyzn 45+"),
    Line2D([0], [0], color=COL_LINE, marker="o", markersize=5, linewidth=1.8,
           label="Udział % wśród mężczyzn"),
]
ax2.legend(handles=leg_handles, fontsize=8, loc="upper left",
           framealpha=0.85, edgecolor="#cccccc")

# ── Podpis wspólny ────────────────────────────────────────────────────────────
fig.text(
    0.5, 0.01,
    "",
    ha="center", va="bottom", fontsize=7.5, color="#555555",
    style="italic",
)

plt.savefig(OUTPUT_PATH, dpi=DPI, bbox_inches="tight", facecolor="white")
print(f"Wykres zapisany: {OUTPUT_PATH}")
plt.close()
