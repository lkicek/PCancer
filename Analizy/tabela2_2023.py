"""
Tabela 2 – Porównanie zachorowalności na raka prostaty
Powiat Płoński vs Mazowsze (2023)
Źródła: KRN 2023, BDL GUS, obliczenia własne

UWAGI METODOLOGICZNE:
1. Szczyt zachorowalności: wg liczby przypadków (n), nie wg wsp. surowego.
   - Wg n: Płońsk = 65–69 lat (25 przypadków), Mazowsze = 70–74 lat (2 468 przypadków)
   - Wg crude rate: obie populacje – 75–79 lat (wyższy wsp. przy mniejszej populacji)
   - W tabeli stosuje się szczyt wg n, jako klinicznie bardziej reprezentatywny.

2. Ryzyko skumulowane 45–74: suma wartości 'Ryzyko skumulowane' z pliku KRN
   dla grup wiekowych 45–49 do 70–74.
   Próg dolny 45 lat przyjęto zgodnie z wytycznymi EAU 2024, które rekomendują
   pierwsze oznaczenie PSA od 45. roku życia u mężzyzn z czynnikami ryzyka.
   Grupa 40–44 wnośiła 0,00% (Płońsk) i 0,01% (Mazowsze) – pomijalna klinicznie.
"""

import pandas as pd
import numpy as np
import matplotlib
# matplotlib.use('Agg')  # odkomentuj jeśli uruchamiasz bez GUI
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import warnings
warnings.filterwarnings('ignore')

# ═══════════════════════════════════════════════════════════
# 1. DANE WEJŚCIOWE (KRN 2023, BDL GUS 2023)
# ═══════════════════════════════════════════════════════════

pop_std = {   # Populacja standardowa = mężczyźni Mazowsza 2023 (BDL GUS)
    '00-04': 140162, '05-09': 158293, '10-14': 160357,
    '15-19': 141055, '20-24': 131144, '25-29': 158055,
    '30-34': 197764, '35-39': 230134, '40-44': 235525,
    '45-49': 216378, '50-54': 169055, '55-59': 141871,
    '60-64': 145184, '65-69': 152864, '70-74': 118147,
    '75-79':  68266, '80-84':  38040, '85+':   35744,
}

pop_plo = {   # Populacja Płońsk 2023 (BDL GUS)
    '00-04':  2043, '05-09':  2221, '10-14':  2334,
    '15-19':  2408, '20-24':  2430, '25-29':  2497,
    '30-34':  2752, '35-39':  3174, '40-44':  3483,
    '45-49':  3271, '50-54':  2734, '55-59':  2612,
    '60-64':  2703, '65-69':  2707, '70-74':  1936,
    '75-79':  1046, '80-84':   575, '85+':     440,
}

# n = liczba zachorowań, crude = wsp. surowy [/100 tys.], cum = ryzyko skum. [%]
zach_plo = {
    '00-04': {'n':  0, 'crude':   0.00, 'cum': 0.00},
    '05-09': {'n':  0, 'crude':   0.00, 'cum': 0.00},
    '10-14': {'n':  0, 'crude':   0.00, 'cum': 0.00},
    '15-19': {'n':  0, 'crude':   0.00, 'cum': 0.00},
    '20-24': {'n':  0, 'crude':   0.00, 'cum': 0.00},
    '25-29': {'n':  0, 'crude':   0.00, 'cum': 0.00},
    '30-34': {'n':  0, 'crude':   0.00, 'cum': 0.00},
    '35-39': {'n':  0, 'crude':   0.00, 'cum': 0.00},
    '40-44': {'n':  0, 'crude':   0.00, 'cum': 0.00},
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
    '00-04': {'n':    0, 'crude':   0.00, 'cum': 0.00},
    '05-09': {'n':    0, 'crude':   0.00, 'cum': 0.00},
    '10-14': {'n':    0, 'crude':   0.00, 'cum': 0.00},
    '15-19': {'n':    0, 'crude':   0.00, 'cum': 0.00},
    '20-24': {'n':    0, 'crude':   0.00, 'cum': 0.00},
    '25-29': {'n':    1, 'crude':   0.15, 'cum': 0.00},
    '30-34': {'n':    2, 'crude':   0.25, 'cum': 0.00},
    '35-39': {'n':    1, 'crude':   0.11, 'cum': 0.00},
    '40-44': {'n':   21, 'crude':   2.27, 'cum': 0.01},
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

age_groups = list(pop_std.keys())

# ═══════════════════════════════════════════════════════════
# 2. OBLICZENIA
# ═══════════════════════════════════════════════════════════

n_plo  = sum(zach_plo[g]['n'] for g in age_groups)
n_maz  = sum(zach_maz[g]['n'] for g in age_groups)
udzial = n_plo / n_maz * 100

total_plo = sum(pop_plo.values())
total_maz = sum(pop_std.values())

crude_plo   = n_plo / total_plo * 100_000
crude_maz   = n_maz / total_maz * 100_000
ratio_crude = crude_plo / crude_maz

def calc_wsw(crude_dict, std_pop):
    """Standaryzacja bezpośrednia wg Dos Santos Silva, IARC 1999, s. 67–89."""
    total_std = sum(std_pop.values())
    return sum(crude_dict[g] * std_pop[g] / total_std for g in std_pop)

wsw_plo   = calc_wsw({g: zach_plo[g]['crude'] for g in age_groups}, pop_std)
wsw_maz   = calc_wsw({g: zach_maz[g]['crude'] for g in age_groups}, pop_std)
ratio_wsw = wsw_plo / wsw_maz

# Ryzyko skumulowane 45–74: suma wartości cum z KRN dla gr. 45–49 do 70–74 (EAU 2024)
age_45_74 = ['45-49','50-54','55-59','60-64','65-69','70-74']
cum_plo   = sum(zach_plo[g]['cum'] for g in age_45_74)
cum_maz   = sum(zach_maz[g]['cum'] for g in age_45_74)
ratio_cum = cum_plo / cum_maz

# Szczyt zachorowalności wg liczby przypadków (n)
peak_plo = max(age_groups, key=lambda g: zach_plo[g]['n'])
peak_maz = max(age_groups, key=lambda g: zach_maz[g]['n'])

# ═══════════════════════════════════════════════════════════
# 3. RAPORT TEKSTOWY
# ═══════════════════════════════════════════════════════════

print("=" * 68)
print("  TABELA 2 – Zachorowalność na raka prostaty (2023)")
print("  Powiat Płoński vs Mazowsze")
print("=" * 68)
print(f"\n{'Wskaźnik':<42} {'Pło':>7} {'Maz':>10} {'Ratio':>7}")
print("-" * 68)
print(f"{'Liczba zachorowań (n)':<42} {n_plo:>7} {n_maz:>10,} {udzial:>6.2f}%*")
print(f"{'Wsp. surowy [/100 tys.]':<42} {crude_plo:>7.1f} {crude_maz:>10.1f} {ratio_crude:>7.3f}")
print(f"{'WSW – bezpośredni [/100 tys.]':<42} {wsw_plo:>7.1f} {wsw_maz:>10.1f} {ratio_wsw:>7.3f}")
print(f"{'Ryzyko skum. 45–74 [%] (suma gr. 5-letnich)':<42} {cum_plo:>7.2f} {cum_maz:>10.2f} {ratio_cum:>7.3f}")
print(f"{'Szczyt zachorowalności (wg n)':<42} {peak_plo+' lat':>7} {peak_maz+' lat':>10} {'—':>7}")
print("-" * 68)
print(f"  * Udział powiatu w łącznej zachorowalności województwa\n")

print("UWAGI METODOLOGICZNE:")
print(f"  - WSW: metoda standaryzacji bezpośredniej (pop. std = Mazowsze 2023)")
print(f"  - Szczyt wg n: Pło={peak_plo} ({zach_plo[peak_plo]['n']} przyp.),",
      f"Maz={peak_maz} ({zach_maz[peak_maz]['n']:,} przyp.)")
print(f"  - Szczyt wg crude rate: Pło=75-79 (276,8), Maz=75-79 (584,6)")
print(f"  - Ryzyko skum.: suma wartości z pliku KRN dla gr. 45-49 do 70-74")
print(f"\nŹródła: KRN 2023, BDL GUS 2023, obliczenia własne [5,6]")

# ═══════════════════════════════════════════════════════════
# 4. TABELA GRAFICZNA
# ═══════════════════════════════════════════════════════════

BLUE  = '#1F4E79'; DBLUE = '#2E75B6'; ORANGE = '#C55A11'
LGREY = '#F2F2F2'; HLROW = '#EBF3FB'; WHITE  = '#FFFFFF'
BLACK = '#1A1A1A'

rows = [
    {'label': 'Liczba zachorowań (n)',
     'plo': str(n_plo),
     'maz': f'{n_maz:,}'.replace(',', '\u202f'),
     'ratio': f'{udzial:.2f}%*',
     'interp': '—',
     'zrodlo': 'KRN 2023',
     'hl': False, 'warn': False},
    {'label': 'Wsp. surowy\n[na 100 tys.]',
     'plo': f'{crude_plo:.1f}',
     'maz': f'{crude_maz:.1f}',
     'ratio': f'{ratio_crude:.3f}',
     'interp': 'Pło < Maz',
     'zrodlo': 'KRN/GUS',
     'hl': False, 'warn': False},
    {'label': 'WSW – bezpośredni\n[na 100 tys.]',
     'plo': f'{wsw_plo:.1f}',
     'maz': f'{wsw_maz:.1f}',
     'ratio': f'{ratio_wsw:.3f}',
     'interp': 'Pło < Maz',
     'zrodlo': 'oblicz. własne\n[5, 6]',
     'hl': True,  'warn': False},
    {'label': 'Ryzyko skum. 45–74\n[%]',
     'plo': f'{cum_plo:.2f}',
     'maz': f'{cum_maz:.2f}',
     'ratio': f'{ratio_cum:.3f}',
     'interp': 'Pło < Maz',
     'zrodlo': 'KRN 2023',
     'hl': False, 'warn': False},
    {'label': 'Szczyt zachorowalności\n[gr. wiekowa, wg n]',
     'plo': peak_plo + ' lat',
     'maz': peak_maz + ' lat',
     'ratio': '—',
     'interp': 'Pło: 65–69 lat\nMaz: 70–74 lat',
     'zrodlo': 'KRN 2023',
     'hl': False, 'warn': True},
]

col_keys    = ['label', 'plo', 'maz', 'ratio', 'interp', 'zrodlo']
col_labels  = ['Wskaźnik', 'Powiat\nPłoński', 'Mazowsze',
               'Ratio\nP/M', 'Interpretacja', 'Źródło']
col_rel_w   = [0.28, 0.13, 0.13, 0.12, 0.20, 0.14]
col_align   = ['left', 'center', 'center', 'center', 'center', 'center']

fig_w, fig_h = 13, 5.6
fig, ax = plt.subplots(figsize=(fig_w, fig_h))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')

fig.text(0.5, 0.965,
         'Tabela 2. Porównanie zachorowalności na raka prostaty – Powiat Płoński vs Mazowsze (2023)',
         ha='center', va='top', fontsize=11.5, fontweight='bold',
         color=BLACK, fontfamily='DejaVu Sans')

ML, MR = 0.01, 0.01
MT, MB = 0.09, 0.10
TW = 1 - ML - MR
TH = 1 - MT - MB

n_data_rows = len(rows)
HEADER_H = TH / (n_data_rows + 1) * 1.18
ROW_H    = (TH - HEADER_H) / n_data_rows

cum_x = ML
col_x = []
for w in col_rel_w:
    col_x.append(cum_x)
    cum_x += w * TW

def cell(ax, x, y, w, h, txt, bg, fg=BLACK, bold=False,
         align='center', fs=9.2):
    rect = FancyBboxPatch((x, y), w, h, boxstyle='square,pad=0',
                          linewidth=0.4, edgecolor='#AAAAAA',
                          facecolor=bg, transform=ax.transAxes, clip_on=False)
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
for i, (lbl, rw, xa, aln) in enumerate(
        zip(col_labels, col_rel_w, col_x, col_align)):
    cell(ax, xa, y_h, rw * TW, HEADER_H,
         lbl, BLUE, fg=WHITE, bold=True, align='center', fs=9.5)

# Wiersze danych
for ri, row in enumerate(rows):
    y_r = MB + TH - HEADER_H - (ri + 1) * ROW_H
    base_bg = WHITE if ri % 2 == 0 else LGREY

    for ci, (key, rw, xa, aln) in enumerate(
            zip(col_keys, col_rel_w, col_x, col_align)):

        txt = row[key]
        bg  = HLROW if row['hl'] else base_bg
        fg  = BLACK

        if key == 'ratio':
            if row['warn']:
                fg = ORANGE
            elif not row['hl'] and txt not in ('—', f'{udzial:.2f}%*'):
                fg = DBLUE

        cell(ax, xa, y_r, rw * TW, ROW_H,
             txt, bg, fg=fg,
             bold=(key == 'label'), align=aln, fs=9.0)

    # Pomarańczowy pasek lewej krawędzi dla wiersza WSW
    if row['hl']:
        bar = FancyBboxPatch((ML, y_r), 0.0045, ROW_H,
                             boxstyle='square,pad=0',
                             linewidth=0, facecolor=ORANGE,
                             transform=ax.transAxes, clip_on=False)
        ax.add_patch(bar)

# Linia pod nagłówkiem
ax.plot([ML, 1 - MR], [MB + TH - HEADER_H] * 2,
        color=DBLUE, linewidth=2.2, transform=ax.transAxes)

# Ramka zewnętrzna
outer = FancyBboxPatch((ML, MB), TW, TH,
                       boxstyle='square,pad=0',
                       linewidth=1.8, edgecolor=DBLUE,
                       facecolor='none',
                       transform=ax.transAxes, clip_on=False)
ax.add_patch(outer)

# Stopka
footnote = (
    '* Udział powiatu w łącznej zachorowalności województwa.  '
    '│ = wiersz WSW (kluczowy wskaźnik dla porównań między-populacyjnych).\n'
    'Ryzyko skum. 45–74: suma wartości z KRN dla grup 45–49 do 70–74 (próg dolny 45 lat wg EAU 2024). Szczyt wg n: Płońsk=65–69 lat (25 przyp.), Mazowsze=70–74 lat (2 468 przyp.).\n'
    'Źródła: Krajowy Rejestr Nowotworów 2023; BDL GUS 2023; '
    'Dos Santos Silva I., IARC 1999, s. 67–89 [5]; '
    'Wojciechowska U. i in., KRN 2023 [6]; obliczenia własne.'
)
fig.text(0.5, 0.022, footnote,
         ha='center', va='bottom', fontsize=7.6,
         color='#555555', fontfamily='DejaVu Sans', style='italic')

plt.savefig('tabela2_2023.png',
            dpi=200, bbox_inches='tight', facecolor='white')
# plt.savefig('/mnt/user-data/outputs/tabela2_2023.png', dpi=200, bbox_inches='tight', facecolor='white')
plt.close()
print("\nZapisano: tabela2_2023.png")
