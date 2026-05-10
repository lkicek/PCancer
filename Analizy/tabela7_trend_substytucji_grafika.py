"""
Tabela 7 – Parametry statystyczne trendu substytucji USG → MRI
Powiat Płoński, 2022–2025
Wyjście: plik graficzny PNG z tabelą sformatowaną akademicko
"""

import numpy as np
from scipy import stats
from scipy.stats import pearsonr
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
import os

# ── 1. DANE WEJŚCIOWE ────────────────────────────────────────────────────────

lata  = np.array([2022, 2023, 2024, 2025])
usg   = np.array([590,  496,  390,  430])
mri   = np.array([50,   198,  274,  474])
razem = usg + mri

# ── 2. OBLICZENIA ─────────────────────────────────────────────────────────────

n_lat = lata[-1] - lata[0]

def cagr(v_start, v_end, n):
    return (v_end / v_start) ** (1 / n) - 1

cagr_mri   = cagr(mri[0],   mri[-1],   n_lat)
cagr_usg   = cagr(usg[0],   usg[-1],   n_lat)
cagr_razem = cagr(razem[0], razem[-1], n_lat)

r_pearson, p_pearson = pearsonr(usg, mri)

slope_usg, intercept_usg, *_ = stats.linregress(lata, usg)
slope_mri, intercept_mri, *_ = stats.linregress(lata, mri)

crossover_year = (intercept_usg - intercept_mri) / (slope_mri - slope_usg)

def proj(rok, slope, intercept):
    return max(0, round(slope * rok + intercept))

pm26 = proj(2026, slope_mri, intercept_mri)
pm27 = proj(2027, slope_mri, intercept_mri)
pu26 = proj(2026, slope_usg, intercept_usg)
pu27 = proj(2027, slope_usg, intercept_usg)

# ── 3. DANE DO TABELI ─────────────────────────────────────────────────────────

# Kolumny: Parametr | Wartość | Interpretacja
rows = [
    ("CAGR MRI (2022–2025)",
     f"{cagr_mri*100:+.1f}%/rok",
     "gwałtowny wzrost"),

    ("CAGR USG (2022–2025)",
     f"{cagr_usg*100:+.1f}%/rok",
     "stopniowy spadek"),

    ("CAGR łączny (2022–2025)",
     f"{cagr_razem*100:+.1f}%/rok",
     "wzrost całkowitej aktywności diagnostycznej"),

    ("Korelacja Pearsona r\n(USG, MRI)",
     f"r = {r_pearson:.3f}\np = {p_pearson:.2f}",
     "silna ujemna zależność\n(efekt substytucji)"),

    ("Rok crossover\n(dominacja MRI)",
     f"{crossover_year:.1f}",
     "przełom nastąpił w 2025 r."),

    ("Projekcja 2026:\nMRI / USG",
     f"~{pm26} / ~{pu26}",
     f"MRI ≈ {pm26/pu26:.1f}× więcej niż USG"),

    ("Projekcja 2027:\nMRI / USG",
     f"~{pm27} / ~{pu27}",
     f"MRI ≈ {pm27/pu27:.1f}× więcej niż USG"),
]

col_labels = ["Parametr", "Wartość", "Interpretacja"]

# ── 4. KOLORY I STYL ──────────────────────────────────────────────────────────

C_HEADER_BG  = "#1a3a5c"      # granatowy nagłówek
C_HEADER_FG  = "#ffffff"      # biały tekst nagłówka
C_ROW_ODD    = "#f0f4f8"      # jasnoszary – nieparzyste
C_ROW_EVEN   = "#ffffff"      # biały – parzyste
C_ACCENT     = "#d04a2a"      # ceglasty akcent (wartości kluczowe)
C_BORDER     = "#2c5f8a"      # niebieski obramowanie
C_TITLE_BG   = "#2c5f8a"
C_FOOTER     = "#666666"
C_SUBHEADER  = "#e8f0f7"

FONT_MAIN    = "DejaVu Sans"

# ── 5. RYSUNEK ────────────────────────────────────────────────────────────────

fig_w = 14
row_h = 0.72          # wysokość wiersza [cale]
n_rows = len(rows)
header_h  = 0.55
title_h   = 0.70
footer_h  = 0.45
fig_h = title_h + header_h + n_rows * row_h + footer_h + 0.3

fig, ax = plt.subplots(figsize=(fig_w, fig_h))
ax.set_xlim(0, 1)
ax.set_ylim(0, fig_h)
ax.axis('off')

# Tło całej figury
fig.patch.set_facecolor('#f7f9fb')

# Szerokości kolumn (proporcje)
col_x   = [0.02, 0.34, 0.56]   # x start każdej kolumny
col_w   = [0.32, 0.22, 0.44]   # szerokość każdej kolumny

def draw_cell(ax, x, y, w, h, text, bg, fg, fontsize=9.5,
              bold=False, ha='left', va='center', multiline=False):
    rect = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="square,pad=0",
        linewidth=0,
        facecolor=bg,
        zorder=1
    )
    ax.add_patch(rect)
    pad_x = 0.012
    tx = x + pad_x if ha == 'left' else x + w / 2
    ty = y + h / 2
    weight = 'bold' if bold else 'normal'
    ax.text(tx, ty, text,
            ha=ha, va=va,
            fontsize=fontsize,
            fontweight=weight,
            color=fg,
            fontfamily=FONT_MAIN,
            wrap=True,
            zorder=2,
            multialignment='left' if ha == 'left' else 'center')

# ── TYTUŁ ────────────────────────────────────────────────────────────────────
y_cur = fig_h - title_h
title_rect = FancyBboxPatch(
    (0.01, y_cur), 0.98, title_h - 0.04,
    boxstyle="round,pad=0.01",
    linewidth=0,
    facecolor=C_TITLE_BG,
    zorder=1
)
ax.add_patch(title_rect)
ax.text(0.5, y_cur + (title_h - 0.04) / 2,
        "Tabela 7. Parametry statystyczne trendu substytucji USG → MRI",
        ha='center', va='center',
        fontsize=11.5, fontweight='bold',
        color='white', fontfamily=FONT_MAIN, zorder=2)

# ── PODTYTUŁ ─────────────────────────────────────────────────────────────────
y_cur -= 0.26
ax.text(0.5, y_cur,
        "Powiat Płoński  ·  okres analizy: 2022–2025  ·  "
        "Źródło: SPZZOZ Płońsk, Multi-Med, obliczenia własne",
        ha='center', va='center',
        fontsize=8.2, color='#444444', fontfamily=FONT_MAIN)

# ── NAGŁÓWEK KOLUMN ───────────────────────────────────────────────────────────
y_cur -= header_h + 0.04
for j, (label, cx, cw) in enumerate(zip(col_labels, col_x, col_w)):
    rect = FancyBboxPatch(
        (cx, y_cur), cw, header_h,
        boxstyle="square,pad=0",
        linewidth=0,
        facecolor=C_HEADER_BG,
        zorder=1
    )
    ax.add_patch(rect)
    ax.text(cx + cw / 2, y_cur + header_h / 2,
            label,
            ha='center', va='center',
            fontsize=10, fontweight='bold',
            color=C_HEADER_FG, fontfamily=FONT_MAIN, zorder=2)

# linia pod nagłówkiem
ax.axhline(y=y_cur, color=C_BORDER, linewidth=1.8, zorder=3)

# ── WIERSZE DANYCH ────────────────────────────────────────────────────────────

# Które wiersze mają wieloliniową wartość – zwiększona wysokość
tall_rows = {3, 4}   # indeksy (0-based) wierszy z \n w wartości

for i, (param, wartosc, interpr) in enumerate(rows):
    h = row_h * 1.35 if i in tall_rows else row_h
    bg = C_ROW_ODD if i % 2 == 0 else C_ROW_EVEN
    y_cur -= h

    # Cienie wierszy
    for j, (cx, cw) in enumerate(zip(col_x, col_w)):
        rect = FancyBboxPatch(
            (cx, y_cur), cw, h,
            boxstyle="square,pad=0",
            linewidth=0,
            facecolor=bg,
            zorder=1
        )
        ax.add_patch(rect)

    # Lewa pionowa linia akcentująca
    ax.plot([col_x[0], col_x[0]], [y_cur, y_cur + h],
            color=C_BORDER, linewidth=2.5, zorder=3)

    # Tekst: PARAMETR
    ax.text(col_x[0] + 0.012, y_cur + h / 2,
            param,
            ha='left', va='center',
            fontsize=9.2, fontweight='bold',
            color='#1a2e40', fontfamily=FONT_MAIN,
            multialignment='left', zorder=2)

    # Tekst: WARTOŚĆ – w kolorze akcentu
    ax.text(col_x[1] + (col_w[1] / 2), y_cur + h / 2,
            wartosc,
            ha='center', va='center',
            fontsize=10.5, fontweight='bold',
            color=C_ACCENT, fontfamily=FONT_MAIN,
            multialignment='center', zorder=2)

    # Tekst: INTERPRETACJA
    ax.text(col_x[2] + 0.012, y_cur + h / 2,
            interpr,
            ha='left', va='center',
            fontsize=9.0,
            color='#2a2a2a', fontfamily=FONT_MAIN,
            multialignment='left', zorder=2)

    # Linia rozdzielająca wiersze
    ax.axhline(y=y_cur, color='#cccccc', linewidth=0.6, zorder=3)

# Dolna linia tabeli
ax.axhline(y=y_cur, color=C_BORDER, linewidth=1.8, zorder=3)

# Pionowe linie między kolumnami
for cx in [col_x[1], col_x[2]]:
    ax.plot([cx, cx],
            [y_cur, y_cur + (n_rows + 1) * row_h + header_h],
            color='#bbccdd', linewidth=0.8, zorder=3)

# ── STOPKA ────────────────────────────────────────────────────────────────────
y_foot = y_cur - 0.28
ax.text(0.02, y_foot,
        "CAGR = Compound Annual Growth Rate (skumulowana roczna stopa wzrostu). "
        "Projekcja liniowa ma charakter orientacyjny (n = 4; brak przedziałów ufności).\n"
        "Korelacja Pearsona: n = 4, p = 0,22 – brak istotności statystycznej wynika z niskiej mocy testu przy małej próbie.",
        ha='left', va='top',
        fontsize=7.5, color=C_FOOTER, fontfamily=FONT_MAIN,
        style='italic')

# ── ZAPIS ─────────────────────────────────────────────────────────────────────
out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "tabela7_trend_substytucji.png")
plt.savefig(out_path, dpi=200, bbox_inches='tight',
            facecolor=fig.get_facecolor())
plt.close()
print(f"Zapisano: {out_path}")
