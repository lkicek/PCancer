"""
Tabela 4 – Zestawienie zachorowalności i umieralności
Powiat Płoński vs Mazowsze (2023)
Źródła: KRN 2023, BDL GUS 2023, obliczenia własne
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

# ═══════════════════════════════════════════════════════════
# 1. DANE WEJŚCIOWE (KRN 2023, BDL GUS 2023)
# ═══════════════════════════════════════════════════════════

age_groups = ['00-04','05-09','10-14','15-19','20-24','25-29','30-34','35-39',
              '40-44','45-49','50-54','55-59','60-64','65-69','70-74',
              '75-79','80-84','85+']

# Populacja standardowa = mężczyźni Mazowsza 2023 (BDL GUS)
pop_std = {
    '00-04':140162, '05-09':158293, '10-14':160357, '15-19':141055,
    '20-24':131144, '25-29':158055, '30-34':197764, '35-39':230134,
    '40-44':235525, '45-49':216378, '50-54':169055, '55-59':141871,
    '60-64':145184, '65-69':152864, '70-74':118147, '75-79': 68266,
    '80-84': 38040, '85+':   35744,
}

# Populacja Płońsk 2023 (BDL GUS)
pop_plo = {
    '00-04': 2043, '05-09': 2221, '10-14': 2334, '15-19': 2408,
    '20-24': 2430, '25-29': 2497, '30-34': 2752, '35-39': 3174,
    '40-44': 3483, '45-49': 3271, '50-54': 2734, '55-59': 2612,
    '60-64': 2703, '65-69': 2707, '70-74': 1936, '75-79': 1046,
    '80-84':  575, '85+':    440,
}

# Zachorowania KRN 2023
n_zach_plo = 80
n_zach_maz = 9501

# Umieralność KRN 2023 – wsp. surowy [/100 tys.]
umier_plo_crude = {
    '00-04':  0.00, '05-09':  0.00, '10-14':  0.00, '15-19':  0.00,
    '20-24':  0.00, '25-29':  0.00, '30-34':  0.00, '35-39':  0.00,
    '40-44':  0.00, '45-49':  0.00, '50-54':  0.00, '55-59':  0.00,
    '60-64': 37.00, '65-69': 36.94, '70-74': 51.65, '75-79':478.01,
    '80-84':  0.00, '85+':  681.82,
}
umier_plo_n = {
    '00-04':0,'05-09':0,'10-14':0,'15-19':0,'20-24':0,'25-29':0,
    '30-34':0,'35-39':0,'40-44':0,'45-49':0,'50-54':0,'55-59':0,
    '60-64':1,'65-69':1,'70-74':1,'75-79':5,'80-84':0,'85+':3,
}

umier_maz_crude = {
    '00-04':  0.00, '05-09':  0.00, '10-14':  0.00, '15-19':  0.00,
    '20-24':  0.00, '25-29':  0.00, '30-34':  0.00, '35-39':  0.00,
    '40-44':  0.00, '45-49':  0.92, '50-54':  2.37, '55-59': 10.57,
    '60-64': 33.75, '65-69': 52.33, '70-74':122.73, '75-79':202.15,
    '80-84':352.26, '85+':  632.27,
}
umier_maz_n = {
    '00-04':0,'05-09':0,'10-14':0,'15-19':0,'20-24':0,'25-29':0,
    '30-34':0,'35-39':0,'40-44':0,'45-49':2,'50-54':4,'55-59':15,
    '60-64':49,'65-69':80,'70-74':145,'75-79':138,'80-84':134,'85+':226,
}

# ═══════════════════════════════════════════════════════════
# 2. OBLICZENIA
# ═══════════════════════════════════════════════════════════

n_zgon_plo = sum(umier_plo_n.values())
n_zgon_maz = sum(umier_maz_n.values())

total_plo  = sum(pop_plo.values())
total_maz  = sum(pop_std.values())

# Surowy wsp. umieralności [/100 tys.]
crude_um_plo = n_zgon_plo / total_plo * 100_000
crude_um_maz = n_zgon_maz / total_maz * 100_000
ratio_crude  = crude_um_plo / crude_um_maz

# WSW umieralności – standaryzacja bezpośrednia
# WSW = Σ [ r(i) × P_std(i) / P_std_ogółem ]
# Dos Santos Silva, IARC 1999, s. 67–89
def calc_wsw(crude_dict, std_pop):
    total_std = sum(std_pop.values())
    return sum(crude_dict[g] * std_pop[g] / total_std for g in std_pop)

wsw_um_plo  = calc_wsw(umier_plo_crude, pop_std)
wsw_um_maz  = calc_wsw(umier_maz_crude, pop_std)
ratio_wsw   = wsw_um_plo / wsw_um_maz

# CFR = zgony / zachorowania × 100%
cfr_plo = n_zgon_plo / n_zach_plo * 100
cfr_maz = n_zgon_maz / n_zach_maz * 100
ratio_cfr = cfr_plo / cfr_maz

# Szczyt umieralności:
# Płońsk – wg liczby zgonów (n), bo mała populacja → wsp. surowy niestabilny
# Mazowsze – wg wsp. surowego
peak_plo = max([g for g in age_groups if umier_plo_n[g] > 0],
               key=lambda g: umier_plo_n[g])
peak_maz = max(age_groups, key=lambda g: umier_maz_crude[g])

# ═══════════════════════════════════════════════════════════
# 3. RAPORT TEKSTOWY
# ═══════════════════════════════════════════════════════════

print("=" * 68)
print("  Tabela 4 – Umieralność z powodu raka prostaty (2023)")
print("  Powiat Płoński vs Mazowsze")
print("=" * 68)
print(f"\n{'Wskaźnik':<42} {'Pło':>7} {'Maz':>9} {'Ratio':>7}")
print("-" * 68)
print(f"{'Liczba zachorowań (n)':<42} {n_zach_plo:>7} {n_zach_maz:>9,}")
print(f"{'Liczba zgonów (n)':<42} {n_zgon_plo:>7} {n_zgon_maz:>9,}")
print(f"{'Surowy wsp. umieralności [/100 tys.]':<42} {crude_um_plo:>7.1f} {crude_um_maz:>9.1f} {ratio_crude:>7.2f}")
print(f"{'WSW umieralności [/100 tys.]':<42} {wsw_um_plo:>7.1f} {wsw_um_maz:>9.1f} {ratio_wsw:>7.3f}")
print(f"{'CFR [zgony/zachorowania × 100%]':<42} {cfr_plo:>6.1f}% {cfr_maz:>8.1f}% {ratio_cfr:>7.2f}")
print(f"{'Szczyt umieralności (wg wsp. surowego)':<42} {peak_plo+' lat':>7} {peak_maz+' lat':>9}")
print("-" * 68)
print(f"\nŹródła: KRN 2023, BDL GUS 2023, obliczenia własne")

# ═══════════════════════════════════════════════════════════
# 4. TABELA GRAFICZNA
# ═══════════════════════════════════════════════════════════

BLUE   = '#1F4E79'
DBLUE  = '#2E75B6'
ORANGE = '#C55A11'
LGREY  = '#F2F2F2'
HLGREY = '#B0B0B0'   # wyróżnienie CFR Płońsk (szary jak w oryginale)
WHITE  = '#FFFFFF'
BLACK  = '#1A1A1A'

# Dane wierszy
rows = [
    {
        'label':  'Liczba zachorowań (n)',
        'plo':    str(n_zach_plo),
        'maz':    f'{n_zach_maz:,}'.replace(',', '\u202f'),
        'ratio':  '–',
        'znacz':  '–',
        'hl_plo': False,
    },
    {
        'label':  'Liczba zgonów (n)',
        'plo':    str(n_zgon_plo),
        'maz':    str(n_zgon_maz),
        'ratio':  '–',
        'znacz':  '–',
        'hl_plo': False,
    },
    {
        'label':  'Surowy wsp. umieralności\n(na 100 tys.)',
        'plo':    f'{crude_um_plo:.1f}',
        'maz':    f'{crude_um_maz:.1f}',
        'ratio':  f'{ratio_crude:.2f}',
        'znacz':  'korzystny P',
        'hl_plo': False,
    },
    {
        'label':  'WSW umieralności\n(na 100 tys.)',
        'plo':    f'{wsw_um_plo:.1f}',
        'maz':    f'{wsw_um_maz:.1f}',
        'ratio':  f'{ratio_wsw:.3f}',
        'znacz':  'zbliżone',
        'hl_plo': False,
    },
    {
        'label':  'CFR\n(zgony/zachorowania × 100%)',
        'plo':    f'{cfr_plo:.1f}%',
        'maz':    f'{cfr_maz:.1f}%',
        'ratio':  f'{ratio_cfr:.2f}',
        'znacz':  'niekorzystny P',
        'hl_plo': True,   # wyróżnienie szarym jak w oryginale
    },
    {
        'label':  'Szczyt umieralności',
        'plo':    peak_plo.replace('-', '\u2013') + ' lat',
        'maz':    peak_maz.replace('+', '+') + ' lat',
        'ratio':  '–',
        'znacz':  'wcześniejszy P',
        'hl_plo': False,
    },
]

col_keys   = ['label', 'plo', 'maz', 'ratio', 'znacz']
col_labels = ['Wskaźnik', 'Powiat\nPłoński', 'Mazowsze',
              'Ratio\nP/M', 'Znaczenie\nkliniczne']
col_rel_w  = [0.34, 0.16, 0.16, 0.14, 0.20]
col_align  = ['left', 'center', 'center', 'center', 'left']

n_data = len(rows)
fig_w, fig_h = 11, 6.0
fig, ax = plt.subplots(figsize=(fig_w, fig_h))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')

fig.text(
    0.5, 0.968,
    'Tabela 4. Zestawienie zachorowalności i umieralności '
    '– Powiat Płoński vs Mazowsze (2023)',
    ha='center', va='top', fontsize=11.5, fontweight='bold',
    color=BLACK, fontfamily='DejaVu Sans'
)

ML, MR = 0.02, 0.02
MT, MB = 0.10, 0.085
TW = 1 - ML - MR
TH = 1 - MT - MB

HEADER_H = TH / (n_data + 1) * 1.25
ROW_H    = (TH - HEADER_H) / n_data

cum_x = ML
col_x = []
for w in col_rel_w:
    col_x.append(cum_x)
    cum_x += w * TW

def cell(ax, x, y, w, h, txt, bg, fg=BLACK, bold=False,
         align='center', fs=9.2):
    rect = FancyBboxPatch(
        (x, y), w, h, boxstyle='square,pad=0',
        linewidth=0.5, edgecolor='#AAAAAA',
        facecolor=bg, transform=ax.transAxes, clip_on=False
    )
    ax.add_patch(rect)
    pad  = 0.010 if align == 'left' else 0
    tx   = x + pad + (w - pad) / 2 if align == 'center' else x + pad
    ax.text(
        tx, y + h / 2, txt,
        ha=align if align == 'center' else 'left',
        va='center', fontsize=fs,
        fontweight='bold' if bold else 'normal',
        color=fg, fontfamily='DejaVu Sans',
        transform=ax.transAxes, multialignment='center'
    )

# Nagłówek
y_h = MB + TH - HEADER_H
for lbl, rw, xa, aln in zip(col_labels, col_rel_w, col_x, col_align):
    cell(ax, xa, y_h, rw * TW, HEADER_H,
         lbl, BLUE, fg=WHITE, bold=True, align='center', fs=9.5)

# Wiersze danych
for ri, row in enumerate(rows):
    y_r    = MB + TH - HEADER_H - (ri + 1) * ROW_H
    base_bg = WHITE if ri % 2 == 0 else LGREY

    for ci, (key, rw, xa, aln) in enumerate(
            zip(col_keys, col_rel_w, col_x, col_align)):

        txt = row[key]
        bg  = base_bg
        fg  = BLACK

        # Wyróżnienie komórki Płońsk w wierszu CFR
        if key == 'plo' and row['hl_plo']:
            bg  = HLGREY
            fg  = BLACK
            bold_cell = True
        else:
            bold_cell = (key == 'label')

        # Ratio CFR – pogrubiony kolor pomarańczowy
        if key == 'ratio' and row['hl_plo']:
            fg = ORANGE

        cell(ax, xa, y_r, rw * TW, ROW_H,
             txt, bg, fg=fg,
             bold=bold_cell, align=aln, fs=9.0)

# Linia pod nagłówkiem
ax.plot([ML, 1 - MR], [MB + TH - HEADER_H] * 2,
        color=DBLUE, linewidth=2.2, transform=ax.transAxes)

# Ramka zewnętrzna
outer = FancyBboxPatch(
    (ML, MB), TW, TH, boxstyle='square,pad=0',
    linewidth=1.8, edgecolor=DBLUE,
    facecolor='none', transform=ax.transAxes, clip_on=False
)
ax.add_patch(outer)

# Stopka
fig.text(
    ML + 0.01, MB - 0.01,
    'CFR = case fatality ratio. '
    'Źródło: KRN 2023, BDL GUS 2023, obliczenia własne.',
    ha='left', va='top', fontsize=8.0,
    color='#555555', fontfamily='DejaVu Sans', style='italic'
)

plt.savefig('tabela4_umieralnosc_2023.png',
            dpi=200, bbox_inches='tight', facecolor='white')
# plt.savefig('/mnt/user-data/outputs/tabela4_umieralnosc_2023.png', dpi=200, ...)
plt.close()
print("\nZapisano: tabela4_umieralnosc_2023.png")
