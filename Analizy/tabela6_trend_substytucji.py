"""
Tabela 6 – Trend substytucji USG → MRI w diagnostyce prostaty
Powiat Płoński (2022–2025)
Źródła: SPZZOZ Płońsk (USG), Multi-Med (MRI), obliczenia własne
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

# ═══════════════════════════════════════════════════════════
# 1. DANE
# ═══════════════════════════════════════════════════════════

badania = {
    2022: {'usg': 590, 'mri':  50},
    2023: {'usg': 496, 'mri': 198},
    2024: {'usg': 390, 'mri': 274},
    2025: {'usg': 430, 'mri': 474},
}

# ═══════════════════════════════════════════════════════════
# 2. OBLICZENIA
# ═══════════════════════════════════════════════════════════

rows = []
prev_mri = None
prev_usg = None

for rok in [2022, 2023, 2024, 2025]:
    usg   = badania[rok]['usg']
    mri   = badania[rok]['mri']
    razem = usg + mri
    pct   = mri / razem * 100

    if prev_mri is None:
        zm_mri = '—'
        zm_usg = '—'
    else:
        zm_mri = f"{(mri - prev_mri) / prev_mri * 100:+.1f}%".replace('.', ',')
        zm_usg = f"{(usg - prev_usg) / prev_usg * 100:+.1f}%".replace('.', ',')

    rows.append({
        'rok':    str(rok),
        'usg':    str(usg),
        'mri':    str(mri),
        'razem':  str(razem),
        'pct':    f"{pct:.1f}%".replace('.', ','),
        'zm_mri': zm_mri,
        'zm_usg': zm_usg,
        'mri_val': mri,
        'usg_val': usg,
        'pct_val': pct,
        'zm_mri_pos': (prev_mri is not None and mri > prev_mri),
        'zm_usg_pos': (prev_usg is not None and usg > prev_usg),
    })
    prev_mri = mri
    prev_usg = usg

# Raport tekstowy
print("=" * 70)
print("  Tabela 6 – Trend substytucji USG→MRI (2022–2025)")
print("=" * 70)
print(f"{'Rok':<6} {'USG':<6} {'MRI':<6} {'Razem':<7} "
      f"{'%MRI':<8} {'Zmiana MRI r/r':<16} {'Zmiana USG r/r'}")
print("-" * 70)
for r in rows:
    print(f"{r['rok']:<6} {r['usg']:<6} {r['mri']:<6} {r['razem']:<7} "
          f"{r['pct']:<8} {r['zm_mri']:<16} {r['zm_usg']}")
print("=" * 70)

# ═══════════════════════════════════════════════════════════
# 3. TABELA GRAFICZNA
# ═══════════════════════════════════════════════════════════

HGREY  = '#C0C0C0'   # nagłówek – szary jak w oryginale
LGREY  = '#F5F5F5'   # wiersze parzyste
WHITE  = '#FFFFFF'   # wiersze nieparzyste
BLACK  = '#1A1A1A'
DBLUE  = '#1F4E79'
GREEN  = '#375623'
RED_C  = '#C00000'

col_keys   = ['rok', 'usg', 'mri', 'razem', 'pct', 'zm_mri', 'zm_usg']
col_labels = ['Rok', 'USG', 'MRI', 'Razem', '% MRI',
              'Zmiana\nMRI r/r', 'Zmiana\nUSG r/r']
col_rel_w  = [0.12, 0.12, 0.12, 0.12, 0.12, 0.20, 0.20]

n_data = len(rows)
fig_w, fig_h = 10.0, 4.2
fig, ax = plt.subplots(figsize=(fig_w, fig_h))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')

ML, MR = 0.02, 0.02
MT, MB = 0.08, 0.10
TW = 1 - ML - MR
TH = 1 - MT - MB

HEADER_H = TH / (n_data + 1) * 1.25
ROW_H    = (TH - HEADER_H) / n_data

cum_x = ML
col_x = []
for w in col_rel_w:
    col_x.append(cum_x)
    cum_x += w * TW

def cell(ax, x, y, w, h, txt, bg, fg=BLACK, bold=False, fs=10.5):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle='square,pad=0',
        linewidth=0.6, edgecolor='#888888',
        facecolor=bg, transform=ax.transAxes, clip_on=False
    ))
    ax.text(x + w / 2, y + h / 2, txt,
            ha='center', va='center', fontsize=fs,
            fontweight='bold' if bold else 'normal',
            color=fg, fontfamily='DejaVu Sans',
            transform=ax.transAxes, multialignment='center')

# Nagłówek – szare tło jak w oryginale
y_h = MB + TH - HEADER_H
for lbl, rw, xa in zip(col_labels, col_rel_w, col_x):
    cell(ax, xa, y_h, rw * TW, HEADER_H,
         lbl, HGREY, fg=BLACK, bold=True, fs=10.5)

# Wiersze danych
for ri, row in enumerate(rows):
    y_r    = MB + TH - HEADER_H - (ri + 1) * ROW_H
    base   = WHITE if ri % 2 == 0 else LGREY

    for key, rw, xa in zip(col_keys, col_rel_w, col_x):
        txt  = row[key]
        bg   = base
        fg   = BLACK

        # Kolorowanie zmian r/r
        if key == 'zm_mri' and txt != '—':
            fg = GREEN if row['zm_mri_pos'] else RED_C
        if key == 'zm_usg' and txt != '—':
            fg = GREEN if row['zm_usg_pos'] else RED_C

        # Pogrubienie % MRI ≥ 50%
        bold_cell = (key == 'pct' and row['pct_val'] >= 50)

        cell(ax, xa, y_r, rw * TW, ROW_H,
             txt, bg, fg=fg, bold=bold_cell, fs=10.5)

# Ramka zewnętrzna
ax.add_patch(FancyBboxPatch(
    (ML, MB), TW, TH, boxstyle='square,pad=0',
    linewidth=1.2, edgecolor='#888888',
    facecolor='none', transform=ax.transAxes, clip_on=False
))

# Stopka
fig.text(
    ML + 0.01, MB - 0.015,
    'Zmiana r/r = zmiana rok do roku w stosunku do poprzedniego roku. '
    'Źródło: SPZZOZ Płońsk (USG), Multi-Med (MRI), obliczenia własne.',
    ha='left', va='top', fontsize=8.0,
    color='#555555', fontfamily='DejaVu Sans', style='italic'
)

plt.savefig('tabela6_trend_substytucji.png',
            dpi=200, bbox_inches='tight', facecolor='white')
# plt.savefig('/mnt/user-data/outputs/tabela6_trend_substytucji.png', dpi=200, ...)
plt.close()
print("\nZapisano: tabela6_trend_substytucji.png")
