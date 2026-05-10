"""
Tabela 3 – Surowe współczynniki zachorowalności na raka prostaty
wg grup wiekowych – Powiat Płoński vs Mazowsze (2023)
Źródła: KRN 2023, BDL GUS 2023, obliczenia własne
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

# ═══════════════════════════════════════════════════════════
# 1. DANE (KRN 2023, BDL GUS 2023)
# ═══════════════════════════════════════════════════════════

# Grupy wiekowe od 45 lat (EAU 2024)
age_groups = ['45-49','50-54','55-59','60-64','65-69','70-74','75-79','80-84','85+']

# n=liczba zachorowań, crude=wsp. surowy [/100 tys.], cum=ryzyko skum. [%]
zach_plo = {
    '45-49': {'n':  2, 'crude':  16.07, 'cum': 0.08},
    '50-54': {'n':  2, 'crude':  18.44, 'cum': 0.09},
    '55-59': {'n':  3, 'crude':  28.34, 'cum': 0.14},
    '60-64': {'n': 11, 'crude':  95.49, 'cum': 0.49},
    '65-69': {'n': 25, 'crude': 238.80, 'cum': 1.18},
    '70-74': {'n': 17, 'crude': 232.30, 'cum': 1.16},
    '75-79': {'n': 10, 'crude': 276.78, 'cum': 1.40},
    '80-84': {'n':  5, 'crude': 214.59, 'cum': 1.07},
    '85+':   {'n':  5, 'crude': 272.63, 'cum': 1.36},
}

zach_maz = {
    '45-49': {'n':   65, 'crude':   7.96, 'cum': 0.04},
    '50-54': {'n':  225, 'crude':  35.25, 'cum': 0.17},
    '55-59': {'n':  540, 'crude':  94.01, 'cum': 0.47},
    '60-64': {'n': 1358, 'crude': 217.51, 'cum': 1.09},
    '65-69': {'n': 2398, 'crude': 393.80, 'cum': 1.97},
    '70-74': {'n': 2468, 'crude': 553.94, 'cum': 2.75},
    '75-79': {'n': 1413, 'crude': 584.57, 'cum': 2.87},
    '80-84': {'n':  664, 'crude': 414.50, 'cum': 2.10},
    '85+':   {'n':  345, 'crude': 237.78, 'cum': 1.20},
}

# ═══════════════════════════════════════════════════════════
# 2. OBLICZENIA
# ═══════════════════════════════════════════════════════════

rows = []
for g in age_groups:
    ratio = zach_plo[g]['crude'] / zach_maz[g]['crude'] \
            if zach_maz[g]['crude'] > 0 else None
    rows.append({
        'grupa':    g,
        'n_plo':    str(zach_plo[g]['n']),
        'wsp_plo':  f"{zach_plo[g]['crude']:.1f}",
        'wsp_maz':  f"{zach_maz[g]['crude']:.1f}",
        'ratio':    f"{ratio:.2f}" if ratio else '—',
        'cum_plo':  f"{zach_plo[g]['cum']:.2f}%",
        'cum_maz':  f"{zach_maz[g]['cum']:.2f}%",
        'ratio_val': ratio,
    })

# Raport tekstowy
print("=" * 75)
print("  Tabela 3 – Zachorowalność na raka prostaty wg grup wiekowych (2023)")
print("  Powiat Płoński vs Mazowsze")
print("=" * 75)
print(f"{'Gr. wiek.':<9} {'n Pło':>6} {'Wsp.Pło':>9} {'Wsp.Maz':>9} "
      f"{'Ratio':>7} {'Cum.Pło':>9} {'Cum.Maz':>9}")
print("-" * 75)
for r in rows:
    flag = ' ◄' if r['ratio_val'] and r['ratio_val'] > 1 else ''
    print(f"{r['grupa']:<9} {r['n_plo']:>6} {r['wsp_plo']:>9} {r['wsp_maz']:>9} "
          f"{r['ratio']:>7} {r['cum_plo']:>9} {r['cum_maz']:>9}{flag}")
print("-" * 75)
print("  ◄ Ratio > 1: wsp. w powiecie wyższy niż w województwie")
print("\nŹródła: KRN 2023, BDL GUS 2023, obliczenia własne")

# ═══════════════════════════════════════════════════════════
# 3. TABELA GRAFICZNA
# ═══════════════════════════════════════════════════════════

BLUE   = '#1F4E79'
DBLUE  = '#2E75B6'
ORANGE = '#C55A11'
LGREY  = '#F0F0F0'
HLGREY = '#C0C0C0'   # wyróżnienie ratio > 1 (jak na oryginale)
HLORANGE = '#FFE0CC' # wyróżnienie ratio >> 1
WHITE  = '#FFFFFF'
BLACK  = '#1A1A1A'

col_keys   = ['grupa','n_plo','wsp_plo','wsp_maz','ratio','cum_plo','cum_maz']
col_labels = ['Grupa\nwiek.', 'Zachor.\nPło (n)', 'Wsp. Pło',
              'Wsp. Maz', 'Ratio P/M', 'Ryzyko\nskum. Pło', 'Ryzyko\nskum. Maz']
col_rel_w  = [0.13, 0.12, 0.12, 0.12, 0.13, 0.19, 0.19]
col_align  = ['center','center','center','center','center','center','center']

n_data = len(rows)
fig_w, fig_h = 12, 6.8
fig, ax = plt.subplots(figsize=(fig_w, fig_h))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')

fig.text(0.5, 0.968,
         'Tabela 3. Surowe współczynniki zachorowalności na raka prostaty '
         'wg grup wiekowych\nPowiat Płoński vs Mazowsze (2023, na 100 000 mężczyzn)',
         ha='center', va='top', fontsize=11, fontweight='bold',
         color=BLACK, fontfamily='DejaVu Sans')

ML, MR = 0.01, 0.01
MT, MB = 0.115, 0.075
TW = 1 - ML - MR
TH = 1 - MT - MB

HEADER_H = TH / (n_data + 1) * 1.35
ROW_H    = (TH - HEADER_H) / n_data

cum_x = ML
col_x = []
for w in col_rel_w:
    col_x.append(cum_x)
    cum_x += w * TW

def cell(ax, x, y, w, h, txt, bg, fg=BLACK, bold=False,
         align='center', fs=9.0):
    rect = FancyBboxPatch((x, y), w, h,
                          boxstyle='square,pad=0',
                          linewidth=0.4, edgecolor='#AAAAAA',
                          facecolor=bg,
                          transform=ax.transAxes, clip_on=False)
    ax.add_patch(rect)
    tx = (x + w/2) if align == 'center' else (x + 0.009)
    ax.text(tx, y + h/2, txt,
            ha=align if align == 'center' else 'left',
            va='center', fontsize=fs,
            fontweight='bold' if bold else 'normal',
            color=fg, fontfamily='DejaVu Sans',
            transform=ax.transAxes, multialignment='center')

# Nagłówek
y_h = MB + TH - HEADER_H
for lbl, rw, xa in zip(col_labels, col_rel_w, col_x):
    cell(ax, xa, y_h, rw * TW, HEADER_H,
         lbl, LGREY, fg=BLACK, bold=True, fs=9.2)

# Wiersze danych
for ri, row in enumerate(rows):
    y_r = MB + TH - HEADER_H - (ri + 1) * ROW_H
    base_bg = WHITE if ri % 2 == 0 else '#F8F8F8'

    ratio_val = row['ratio_val']

    for ci, (key, rw, xa, aln) in enumerate(
            zip(col_keys, col_rel_w, col_x, col_align)):

        txt = row[key]
        bg  = base_bg
        fg  = BLACK

        # Kolumna Ratio: wyróżnienie jeśli > 1
        if key == 'ratio' and ratio_val:
            if ratio_val > 1.5:
                bg = HLORANGE
                fg = ORANGE
            elif ratio_val > 1.0:
                bg = HLGREY
                fg = BLACK

        cell(ax, xa, y_r, rw * TW, ROW_H,
             txt, bg, fg=fg,
             bold=(key == 'grupa'), align=aln, fs=9.0)

# Linia pod nagłówkiem
ax.plot([ML, 1 - MR], [MB + TH - HEADER_H] * 2,
        color=DBLUE, linewidth=2.0, transform=ax.transAxes)

# Ramka zewnętrzna
outer = FancyBboxPatch((ML, MB), TW, TH,
                       boxstyle='square,pad=0',
                       linewidth=1.8, edgecolor=DBLUE,
                       facecolor='none',
                       transform=ax.transAxes, clip_on=False)
ax.add_patch(outer)

# Stopka
footnote = (
    'Wsp. = współczynnik surowy zachorowalności na 100 000 mężczyzn; '
    'Ryzyko skum. = ryzyko skumulowane [%] wg KRN.\n'
    'Wyróżnienie w kol. Ratio P/M: szary = Ratio > 1,0 (wsp. w powiecie wyższy niż w woj.); '
    'pomarańczowy = Ratio > 1,5.\n'
    'Źródła: Krajowy Rejestr Nowotworów 2023; BDL GUS 2023; obliczenia własne.'
)
fig.text(0.5, 0.018, footnote,
         ha='center', va='bottom', fontsize=7.6,
         color='#555555', fontfamily='DejaVu Sans', style='italic')

plt.savefig('tabela3_2023.png',
            dpi=200, bbox_inches='tight', facecolor='white')
plt.close()
print("\nZapisano: tabela3_2023.png")
