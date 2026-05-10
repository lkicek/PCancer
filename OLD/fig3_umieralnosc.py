"""
Rycina 3 – Umieralność z powodu raka prostaty (2023)
Lewy panel:  słupkowy – surowe wsp. umieralności wg grup wiekowych [/100 tys.]
Prawy panel: scatter – zachorowalność vs umieralność, Powiat Płoński (2023)
Układ i marginesy identyczne jak fig2_zachorowalnosc.py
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

# Grupy wiekowe z niezerowymi wartościami (lewy panel od 45+)
age_bar = ['45-49','50-54','55-59','60-64','65-69','70-74',
           '75-79','80-84','85+']

# Surowy wsp. umieralności [/100 tys.] – KRN 2023
crude_um_maz = {
    '45-49':  0.92, '50-54':  2.37, '55-59': 10.57,
    '60-64': 33.75, '65-69': 52.33, '70-74':122.73,
    '75-79':202.15, '80-84':352.26, '85+':  632.27,
}
crude_um_plo = {
    '45-49':  0.00, '50-54':  0.00, '55-59':  0.00,
    '60-64': 37.00, '65-69': 36.94, '70-74': 51.65,
    '75-79':478.01, '80-84':  0.00, '85+':  681.82,
}

# Dane do scatter: zachorowalność vs umieralność (Płońsk, gr. z n>0)
scatter_data = {
    '45-49': {'zach':  16.07, 'umier':  0.00},
    '50-54': {'zach':  18.44, 'umier':  0.00},
    '55-59': {'zach':  28.34, 'umier':  0.00},
    '60-64': {'zach':  95.49, 'umier': 37.00},
    '65-69': {'zach': 238.80, 'umier': 36.94},
    '70-74': {'zach': 232.30, 'umier': 51.65},
    '75-79': {'zach': 276.78, 'umier':478.01},
    '80-84': {'zach': 214.59, 'umier':  0.00},
    '85+':   {'zach': 272.63, 'umier':681.82},
}

# CFR

n_zach_plo = 80;  n_zgon_plo = 11;  cfr_plo = n_zgon_plo/n_zach_plo*100
n_zach_maz = 9501; n_zgon_maz = 793; cfr_maz = n_zgon_maz/n_zach_maz*100

# Populacja standardowa (Mazowsze 2023) – do WSW
pop_std = {
    '00-04':140162,'05-09':158293,'10-14':160357,'15-19':141055,
    '20-24':131144,'25-29':158055,'30-34':197764,'35-39':230134,
    '40-44':235525,'45-49':216378,'50-54':169055,'55-59':141871,
    '60-64':145184,'65-69':152864,'70-74':118147,'75-79': 68266,
    '80-84': 38040,'85+':  35744,
}
total_std = sum(pop_std.values())
wsw_um_maz = sum(crude_um_maz.get(g,0)*pop_std[g]/total_std for g in pop_std)
wsw_um_plo = sum(crude_um_plo.get(g,0)*pop_std[g]/total_std for g in pop_std)
print(f"WSW umier Maz={wsw_um_maz:.1f}  Pło={wsw_um_plo:.1f}")

# ═══════════════════════════════════════════════════════════
# 2. STYL (identyczny jak fig2)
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
# 3. FIGURA – identyczne marginesy jak fig2
# ═══════════════════════════════════════════════════════════

fig, (ax1, ax2) = plt.subplots(
    1, 2, figsize=(16, 6.5),
    gridspec_kw={'wspace': 0.10}
)
fig.subplots_adjust(left=0.04, right=0.96, top=0.91, bottom=0.18)

# ═══════════════════════════════════════════════════════════
# 4. LEWY PANEL – SŁUPKOWY umieralność
# ═══════════════════════════════════════════════════════════

x      = np.arange(len(age_bar))
w      = 0.40
vals_m = [crude_um_maz[g] for g in age_bar]
vals_p = [crude_um_plo[g] for g in age_bar]
y_max1 = max(max(vals_m), max(vals_p)) * 1.14

ax1.bar(x - w/2, vals_m, w, label='Mazowsze',
        color=BLUE,   alpha=0.90, edgecolor='white', linewidth=0.4)
ax1.bar(x + w/2, vals_p, w, label='Powiat Płoński',
        color=ORANGE, alpha=0.90, edgecolor='white', linewidth=0.4)

# Linie WSW
ax1.axhline(wsw_um_maz, color=BLUE,   linestyle='--', linewidth=1.1, alpha=0.6)
ax1.axhline(wsw_um_plo, color=ORANGE, linestyle='--', linewidth=1.1, alpha=0.6)

# Etykiety WSW – lewa strona (identycznie jak fig2)
ax1.text(0.01, wsw_um_maz + y_max1 * 0.015,
         f'WSW Maz={wsw_um_maz:.1f}',
         fontsize=8.2, color=BLUE,   ha='left', va='bottom',
         transform=ax1.get_yaxis_transform())
ax1.text(0.01, wsw_um_plo - y_max1 * 0.022,
         f'WSW Pło={wsw_um_plo:.1f}',
         fontsize=8.2, color=ORANGE, ha='left', va='top',
         transform=ax1.get_yaxis_transform())

ax1.set_xticks(x)
ax1.set_xticklabels(age_bar, rotation=45, ha='right', fontsize=9)
ax1.set_ylabel('Wsp. surowy umieralności (na 100 tys.)', fontsize=10.5, labelpad=6)
ax1.set_title('Umieralność z powodu raka prostaty wg grup wiekowych\n'
              '(2023, na 100 000 mężczyzn)',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax1.legend(fontsize=9.5, framealpha=0.9, loc='upper left')
ax1.set_ylim(0, y_max1)
ax1.yaxis.set_minor_locator(mticker.AutoMinorLocator(2))
ax1.spines['left'].set_color('#AAAAAA')
ax1.spines['bottom'].set_color('#AAAAAA')

# ═══════════════════════════════════════════════════════════
# 5. PRAWY PANEL – SCATTER zachorowalność vs umieralność
# ═══════════════════════════════════════════════════════════

zach_vals = [scatter_data[g]['zach']  for g in age_bar]
umier_vals= [scatter_data[g]['umier'] for g in age_bar]

# Zakres danych
x_max_data = max(zach_vals)
y_max_data = max(umier_vals)

# Przesunięcie punktu (0,0) – margines wewnętrzny 8% zakresu danych
# dzięki temu punkty przy osi nie są obcięte
pad_x = x_max_data * 0.18
pad_y = y_max_data * 0.18
x_min = -pad_x
y_min = -pad_y
x_max = x_max_data * 1.14
y_max = y_max_data * 1.14

# Linia równości (y=x) przez cały zakres
eq_max = min(x_max, y_max)
ax2.plot([0, eq_max], [0, eq_max],
         '--', color='#999999', linewidth=1.2, alpha=0.7,
         label='linia równości', zorder=2)

# Punkty
ax2.scatter(zach_vals, umier_vals,
            s=140, color=ORANGE, alpha=0.88,
            edgecolors='white', linewidths=0.6, zorder=5)

# Etykiety grup wiekowych przy punktach
# Etykiety: punkty z umier=0 naprzemiennie góra/dół; pozostałe z boku
label_cfg = {
    # gr.    (dx,  dy,   va,       ha     )
    '45-49': ( 0,  13, 'bottom', 'center'),  # nad – pierwsza z lewej
    '50-54': ( 0, -13, 'top',    'center'),  # pod
    '55-59': ( 0,  13, 'bottom', 'center'),  # nad
    '60-64': ( 7,   0, 'center', 'left'  ),  # prawo
    '65-69': ( 7, -10, 'top',    'left'  ),  # prawo-dół (blisko 70-74)
    '70-74': ( 7,   6, 'bottom', 'left'  ),  # prawo-góra
    '75-79': ( 7,   0, 'center', 'left'  ),  # prawo
    '80-84': ( 0, -13, 'top',    'center'),  # pod (umier=0, na prawo od 65-69)
    '85+':   ( 7,   0, 'center', 'left'  ),  # prawo
}
skip_labels = {'45-49', '50-54', '55-59'}
for g in age_bar:
    if g in skip_labels:
        continue
    zv = scatter_data[g]['zach']
    uv = scatter_data[g]['umier']
    dx, dy, va, ha = label_cfg.get(g, (7, 0, 'center', 'left'))
    ax2.annotate(
        g, (zv, uv),
        textcoords='offset points', xytext=(dx, dy),
        fontsize=8.5, color=DGREY, va=va, ha=ha
    )

# Box z CFR
info_txt = (f"Zachorowania: {n_zach_plo}\n"
            f"Zgony: {n_zgon_plo}\n"
            f"CFR = {cfr_plo:.2f}%\n\n"
            f"Mazowsze CFR = {cfr_maz:.2f}%")
ax2.text(0.20, 0.95, info_txt,
         transform=ax2.transAxes,
         fontsize=8.8, va='top', ha='left',
         bbox=dict(boxstyle='round,pad=0.45',
                   facecolor='#F2F2F2', edgecolor='#AAAAAA',
                   alpha=0.95))

ax2.set_xlim(x_min, x_max)
ax2.set_ylim(y_min, y_max)
ax2.set_xlabel('Zachorowalność (na 100 tys.)', fontsize=10.5, labelpad=6)
ax2.set_ylabel('Umieralność (na 100 tys.)',    fontsize=10.5, labelpad=6)
ax2.set_title('Zachorowalność vs Umieralność – Powiat Płoński\n(2023)',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax2.legend(fontsize=9.0, framealpha=0.9, loc='lower right')

# Siatka na obu osiach dla scatter
ax2.grid(True, axis='both', alpha=0.35, linewidth=0.7, color='#CCCCCC')
ax2.spines['left'].set_color('#AAAAAA')
ax2.spines['bottom'].set_color('#AAAAAA')

# Oś X i Y przebiegają przez x=0, y=0 (nie przez krawędź)
ax2.spines['left'].set_position(('data', 0))
ax2.spines['bottom'].set_position(('data', 0))

# ═══════════════════════════════════════════════════════════
# 6. WSPÓLNA STOPKA
# ═══════════════════════════════════════════════════════════

fig.text(0.5, 0.01, 
    '',
    ha='center', va='bottom', fontsize=8.2,
    color=DGREY, fontfamily='DejaVu Sans', style='italic'
)

plt.savefig('fig3_umieralnosc.png', dpi=200)
# plt.savefig('/mnt/user-data/outputs/fig3_umieralnosc.png', dpi=200)
plt.close()
print("Zapisano: fig3_umieralnosc.png")
