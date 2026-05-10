"""
Rycina 2 – Zachorowalność na raka prostaty wg grup wiekowych (2023)
Lewy panel:  słupkowy – współczynniki surowe [/100 tys.]
Prawy panel: liniowy  – skumulowane ryzyko zachorowania [%]
Źródła: KRN 2023, BDL GUS 2023, obliczenia własne
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

# ═══════════════════════════════════════════════════════════
# 1. DANE (KRN 2023)
# ═══════════════════════════════════════════════════════════

age_bar = ['25-29','30-34','35-39','40-44','45-49','50-54',
           '55-59','60-64','65-69','70-74','75-79','80-84','85+']

age_line = ['00-04','05-09','10-14','15-19','20-24','25-29','30-34','35-39',
            '40-44','45-49','50-54','55-59','60-64','65-69','70-74',
            '75-79','80-84','85+']

crude_maz = {
    '25-29':  0.15, '30-34':  0.25, '35-39':  0.11, '40-44':   2.27,
    '45-49':  7.96, '50-54': 35.25, '55-59':  94.01, '60-64': 217.51,
    '65-69':393.80, '70-74':553.94, '75-79': 584.57, '80-84': 414.50,
    '85+'  :237.78,
}
crude_plo = {
    '25-29':  0.00, '30-34':  0.00, '35-39':  0.00, '40-44':   0.00,
    '45-49': 16.07, '50-54': 18.44, '55-59':  28.34, '60-64':  95.49,
    '65-69':238.80, '70-74':232.30, '75-79': 276.78, '80-84': 214.59,
    '85+'  :272.63,
}

cum_maz = {
    '00-04':0.00,'05-09':0.00,'10-14':0.00,'15-19':0.00,'20-24':0.00,
    '25-29':0.00,'30-34':0.00,'35-39':0.00,'40-44':0.01,
    '45-49':0.04,'50-54':0.17,'55-59':0.47,'60-64':1.09,
    '65-69':1.97,'70-74':2.75,'75-79':2.87,'80-84':2.10,'85+':1.20,
}
cum_plo = {
    '00-04':0.00,'05-09':0.00,'10-14':0.00,'15-19':0.00,'20-24':0.00,
    '25-29':0.00,'30-34':0.00,'35-39':0.00,'40-44':0.00,
    '45-49':0.08,'50-54':0.09,'55-59':0.14,'60-64':0.49,
    '65-69':1.18,'70-74':1.16,'75-79':1.40,'80-84':1.07,'85+':1.36,
}

pop_std = {
    '00-04':140162,'05-09':158293,'10-14':160357,'15-19':141055,
    '20-24':131144,'25-29':158055,'30-34':197764,'35-39':230134,
    '40-44':235525,'45-49':216378,'50-54':169055,'55-59':141871,
    '60-64':145184,'65-69':152864,'70-74':118147,'75-79': 68266,
    '80-84': 38040,'85+':  35744,
}
total_std = sum(pop_std.values())

wsw_maz = sum(crude_maz.get(g, 0) * pop_std[g] / total_std for g in pop_std)
wsw_plo = sum(crude_plo.get(g, 0) * pop_std[g] / total_std for g in pop_std)
print(f"WSW Mazowsze = {wsw_maz:.1f}  |  WSW Płońsk = {wsw_plo:.1f}")

# ═══════════════════════════════════════════════════════════
# 2. STYL
# ═══════════════════════════════════════════════════════════

BLUE   = '#1F4E79'
ORANGE = '#C55A11'
DGREY  = '#555555'

plt.rcParams.update({
    'font.family':       'DejaVu Sans',
    'axes.spines.top':   False,
    'axes.spines.right': False,
    'axes.grid':         True,
    'axes.grid.axis':    'y',
    'grid.alpha':        0.4,
    'grid.linewidth':    0.7,
    'grid.color':        '#CCCCCC',
    'savefig.facecolor': 'white',
})

# ═══════════════════════════════════════════════════════════
# 3. FIGURA – marginesy: L=4%, R=4%, środek proporcjonalny
# ═══════════════════════════════════════════════════════════
# figure width = 16 in
# left margin  = 4% → 0.04
# right margin = 4% → 1 - 0.04 = 0.96
# wspace steruje odstępem między panelami
# Każdy axes zajmuje (0.96-0.04-wspace_abs)/2 szerokości figury.
# wspace=0.10 przy width_ratios=[1,1] → odstęp ~6% szerokości figury

fig, (ax1, ax2) = plt.subplots(
    1, 2, figsize=(16, 6.5),
    gridspec_kw={'wspace': 0.10}
)
# Precyzyjne ustawienie obszaru rysowania: left=4%, right=96%
fig.subplots_adjust(left=0.04, right=0.96, top=0.91, bottom=0.18)

# ═══════════════════════════════════════════════════════════
# 4. LEWY PANEL – SŁUPKOWY
# ═══════════════════════════════════════════════════════════

x      = np.arange(len(age_bar))
w      = 0.40
vals_m = [crude_maz[g] for g in age_bar]
vals_p = [crude_plo[g] for g in age_bar]
y_max  = max(vals_m) * 1.14

ax1.bar(x - w/2, vals_m, w, label='Mazowsze',
        color=BLUE,   alpha=0.90, edgecolor='white', linewidth=0.4)
ax1.bar(x + w/2, vals_p, w, label='Powiat Płoński',
        color=ORANGE, alpha=0.90, edgecolor='white', linewidth=0.4)

# Linie WSW
ax1.axhline(wsw_maz, color=BLUE,   linestyle='--', linewidth=1.1, alpha=0.6)
ax1.axhline(wsw_plo, color=ORANGE, linestyle='--', linewidth=1.1, alpha=0.6)

# Etykiety WSW – lewa strona (x=0.01 w układzie danych → blisko osi Y)
ax1.text(0.01, wsw_maz + y_max * 0.015,
         f'WSW Maz={wsw_maz:.1f}',
         fontsize=8.2, color=BLUE,   ha='left', va='bottom',
         transform=ax1.get_yaxis_transform())
ax1.text(0.01, wsw_plo - y_max * 0.022,
         f'WSW Pło={wsw_plo:.1f}',
         fontsize=8.2, color=ORANGE, ha='left', va='top',
         transform=ax1.get_yaxis_transform())

ax1.set_xticks(x)
ax1.set_xticklabels(age_bar, rotation=45, ha='right', fontsize=9)
ax1.set_ylabel('Wsp. surowy (na 100 tys.)', fontsize=10.5, labelpad=6)
ax1.set_title('Zachorowalność na raka prostaty wg grup wiekowych\n'
              '(2023, na 100 000 mężczyzn)',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax1.legend(fontsize=9.5, framealpha=0.9, loc='upper left')
ax1.set_ylim(0, y_max)
ax1.yaxis.set_minor_locator(mticker.AutoMinorLocator(2))
ax1.spines['left'].set_color('#AAAAAA')
ax1.spines['bottom'].set_color('#AAAAAA')

# ═══════════════════════════════════════════════════════════
# 5. PRAWY PANEL – LINIOWY
# ═══════════════════════════════════════════════════════════

x_line = range(len(age_line))
y_maz  = [cum_maz[g] for g in age_line]
y_plo  = [cum_plo[g] for g in age_line]
y_max2 = max(y_maz) * 1.10

ax2.plot(x_line, y_maz, 'o-',
         color=BLUE,   linewidth=2.2, markersize=6,
         label='Mazowsze', zorder=5)
ax2.plot(x_line, y_plo, 's--',
         color=ORANGE, linewidth=2.2, markersize=6,
         label='Powiat Płoński', zorder=5)

# Linia pionowa przy 45-49 (EAU 2024)
idx_45 = age_line.index('45-49')
ax2.axvline(idx_45, color='red', linestyle=':', linewidth=1.3,
            alpha=0.70, zorder=3)
ax2.text(idx_45 + 0.15, y_max2 * 0.96,
         '↑ 45+ lat',
         fontsize=8.5, color='red', va='top')

ax2.set_xticks(range(len(age_line)))
ax2.set_xticklabels(age_line, rotation=45, ha='right', fontsize=9)
ax2.set_ylabel('Skumulowane ryzyko zachorowania (%)', fontsize=10.5, labelpad=6)
ax2.set_title('Skumulowane ryzyko zachorowania na raka prostaty\n(2023)',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax2.legend(fontsize=9.5, framealpha=0.9, loc='upper left')
ax2.set_ylim(0, y_max2)
ax2.yaxis.set_major_formatter(mticker.FormatStrFormatter('%.1f'))
ax2.yaxis.set_minor_locator(mticker.AutoMinorLocator(2))
ax2.spines['left'].set_color('#AAAAAA')
ax2.spines['bottom'].set_color('#AAAAAA')

# ═══════════════════════════════════════════════════════════
# 6. WSPÓLNA STOPKA
# ═══════════════════════════════════════════════════════════

fig.text(0.5, 0.01,'')
"""     0.5, 0.01,
    'Rycina 2. Lewy panel: surowe współczynniki zachorowalności na raka prostaty wg grup wiekowych '
    '(na 100 000 mężczyzn, 2023); linie przerywane = standaryzowane współczynniki (WSW). '
    'Prawy panel: skumulowane ryzyko zachorowania; '
    'pionowa linia przerywana zaznacza granicę 45. roku życia (EAU 2024). '
    'Źródło: KRN 2023, obliczenia własne.',
    ha='center', va='bottom', fontsize=8.2,
    color=DGREY, fontfamily='DejaVu Sans', style='italic' 
   
)
 """

plt.savefig('fig2_zachorowalnosc.png', dpi=200)
# plt.savefig('/mnt/user-data/outputs/fig2_zachorowalnosc.png', dpi=200)
plt.close()
print("Zapisano: fig2_zachorowalnosc.png")
