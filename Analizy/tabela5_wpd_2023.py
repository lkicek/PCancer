"""
Tabela 5 – Liczba badań obrazowych prostaty oraz wskaźnik pokrycia diagnostycznego
(2022–2025)
Oczekiwana liczba przypadków rocznie: 35,1
Źródła: SPZZOZ Płońsk, Multi-Med, KRN 2023, obliczenia własne
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

# ═══════════════════════════════════════════════════════════
# 1. DANE WEJŚCIOWE
# ═══════════════════════════════════════════════════════════

EXPECTED = 35.1   # oczekiwana liczba nowych przypadków rocznie

data = [
    {'rok': 2022, 'usg': 590, 'mri':  50},
    {'rok': 2023, 'usg': 496, 'mri': 198},
    {'rok': 2024, 'usg': 390, 'mri': 274},
    {'rok': 2025, 'usg': 430, 'mri': 474},
]

# ═══════════════════════════════════════════════════════════
# 2. OBLICZENIA
# ═══════════════════════════════════════════════════════════

rows = []
for d in data:
    total   = d['usg'] + d['mri']
    pct_mri = d['mri'] / total * 100
    wpd_usg = d['usg'] / EXPECTED * 100
    wpd_mri = d['mri'] / EXPECTED * 100
    wpd_tot = total    / EXPECTED * 100
    rows.append({
        'rok':     str(d['rok']),
        'usg':     str(d['usg']),
        'mri':     str(d['mri']),
        'total':   str(total),
        'pct_mri': f"{pct_mri:.1f}%".replace('.', ','),
        'wpd_usg': f"{wpd_usg:.0f}%",
        'wpd_mri': f"{wpd_mri:.0f}%",
        'wpd_tot': f"{wpd_tot:.0f}%",
        'wpd_tot_val': wpd_tot,
    })

# Raport tekstowy
print("=" * 78)
print(f"  Tabela 5 – Wskaźnik pokrycia diagnostycznego (oczekiwane = {EXPECTED} przyp./rok)")
print("=" * 78)
print(f"{'Rok':<6} {'USG':>5} {'MRI':>5} {'Razem':>6} {'%MRI':>7} "
      f"{'WPD(USG)':>10} {'WPD(MRI)':>10} {'WPD łącz.':>10}")
print("-" * 78)
for r in rows:
    print(f"{r['rok']:<6} {r['usg']:>5} {r['mri']:>5} {r['total']:>6} "
          f"{r['pct_mri']:>7} {r['wpd_usg']:>10} {r['wpd_mri']:>10} {r['wpd_tot']:>10}")
print("-" * 78)
print(f"\nWPD = badania / {EXPECTED} (oczekiwane przypadki) × 100%")

# ═══════════════════════════════════════════════════════════
# 3. TABELA GRAFICZNA
# ═══════════════════════════════════════════════════════════

BLUE   = '#1F4E79'
DBLUE  = '#2E75B6'
ORANGE = '#C55A11'
LGREY  = '#F2F2F2'
HLBLUE = '#EBF3FB'   # wyróżnienie WPD łącznie
WHITE  = '#FFFFFF'
BLACK  = '#1A1A1A'

col_keys   = ['rok','usg','mri','total','pct_mri','wpd_usg','wpd_mri','wpd_tot']
col_labels = ['Rok', 'Badania\nUSG', 'Badania\nMRI', 'Razem',
              '% MRI', 'WPD\n(USG)', 'WPD\n(MRI)', 'WPD\nłącznie']
col_rel_w  = [0.10, 0.12, 0.12, 0.10, 0.10, 0.13, 0.13, 0.13]
# Wyrównanie: rok i wartości liczbowe do lewej jak w oryginale,
# nagłówki pogrubione
col_align  = ['left','left','left','left','left','left','left','left']

n_data = len(rows)
fig_w, fig_h = 13, 4.8
fig, ax = plt.subplots(figsize=(fig_w, fig_h))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')

fig.text(
    0.01, 0.97,
    f'Tabela 5. Liczba badań obrazowych prostaty oraz wskaźnik pokrycia diagnostycznego\n'
    f'(2022–2025) | Oczekiwana liczba przypadków rocznie: {EXPECTED}',
    ha='left', va='top', fontsize=11, fontweight='bold',
    color=BLACK, fontfamily='DejaVu Sans'
)

ML, MR = 0.01, 0.01
MT, MB = 0.21, 0.09
TW = 1 - ML - MR
TH = 1 - MT - MB

HEADER_H = TH / (n_data + 1) * 1.30
ROW_H    = (TH - HEADER_H) / n_data

cum_x = ML
col_x = []
for w in col_rel_w:
    col_x.append(cum_x)
    cum_x += w * TW

def cell(ax, x, y, w, h, txt, bg, fg=BLACK, bold=False,
         align='left', fs=9.5):
    rect = FancyBboxPatch(
        (x, y), w, h, boxstyle='square,pad=0',
        linewidth=0.5, edgecolor='#AAAAAA',
        facecolor=bg, transform=ax.transAxes, clip_on=False
    )
    ax.add_patch(rect)
    pad = 0.012
    tx  = x + pad if align == 'left' else x + w / 2
    ax.text(
        tx, y + h / 2, txt,
        ha='left' if align == 'left' else 'center',
        va='center', fontsize=fs,
        fontweight='bold' if bold else 'normal',
        color=fg, fontfamily='DejaVu Sans',
        transform=ax.transAxes, multialignment='center'
    )

# Nagłówek
y_h = MB + TH - HEADER_H
for lbl, rw, xa in zip(col_labels, col_rel_w, col_x):
    cell(ax, xa, y_h, rw * TW, HEADER_H,
         lbl, LGREY, fg=BLACK, bold=True, align='left', fs=9.5)

# Wiersze danych
for ri, row in enumerate(rows):
    y_r = MB + TH - HEADER_H - (ri + 1) * ROW_H
    bg  = WHITE

    for key, rw, xa in zip(col_keys, col_rel_w, col_x):
        txt = row[key]

        # Wyróżnienie kolumny WPD łącznie
        cell_bg = HLBLUE if key == 'wpd_tot' else bg
        cell_fg = BLUE   if key == 'wpd_tot' else BLACK
        bold_c  = (key == 'wpd_tot')

        cell(ax, xa, y_r, rw * TW, ROW_H,
             txt, cell_bg, fg=cell_fg,
             bold=bold_c, align='left', fs=9.5)

# Linia pod nagłówkiem
ax.plot([ML, 1 - MR], [MB + TH - HEADER_H] * 2,
        color=DBLUE, linewidth=2.0, transform=ax.transAxes)

# Ramka zewnętrzna
outer = FancyBboxPatch(
    (ML, MB), TW, TH, boxstyle='square,pad=0',
    linewidth=1.8, edgecolor=DBLUE,
    facecolor='none', transform=ax.transAxes, clip_on=False
)
ax.add_patch(outer)

# Stopka
fig.text(
    ML + 0.005, MB - 0.012,
    f'WPD = wskaźnik pokrycia diagnostycznego = liczba badań / {EXPECTED} '
    f'(oczekiwane nowe przypadki/rok) × 100%. '
    'Źródło: SPZZOZ Płońsk, Multi-Med, KRN 2023, obliczenia własne.',
    ha='left', va='top', fontsize=8.0,
    color='#555555', fontfamily='DejaVu Sans', style='italic'
)

plt.savefig('tabela5_wpd_2023.png',
            dpi=200, bbox_inches='tight', facecolor='white')
# plt.savefig('/mnt/user-data/outputs/tabela5_wpd_2023.png', dpi=200, ...)
plt.close()
print("\nZapisano: tabela5_wpd_2023.png")
