"""
Rycina 4 – Liczba badań obrazowych prostaty i wskaźnik pokrycia diagnostycznego (2022–2025)
Lewy panel:  słupkowy – liczba badań USG i MRI + linia oczekiwanych przypadków (per rok)
Prawy panel: liniowy  – wskaźnik pokrycia diagnostycznego WPD (%)
Układ i marginesy identyczne jak fig2 i fig3.
Źródła: SPZZOZ Płońsk, Multi-Med, KRN 2023, BDL GUS, obliczenia własne
"""

import openpyxl
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

# ═══════════════════════════════════════════════════════════
# 1. DANE
# ═══════════════════════════════════════════════════════════

GUS_FILE = 'Tabela_1_LUDN_2137_XPIV_20260321092505.xlsx'

def load_total_men(filepath):
    """Wczytuje ogół mężczyzn per rok z arkusza DANE pliku BDL GUS."""
    wb  = openpyxl.load_workbook(filepath)
    ws  = wb['DANE']
    data = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] is not None:
            data.append({'wiek':row[2],'plec':row[3],'rok':int(row[4]),'n':int(row[5])})
    return {r: sum(x['n'] for x in data if x['plec']=='mężczyźni' and x['rok']==r)
            for r in [2020,2021,2022,2023,2024]}

try:
    tot_gus = load_total_men(GUS_FILE)
    print("GUS: wczytano ogół mężczyzn")
except FileNotFoundError:
    tot_gus = {2020:41993, 2021:41650, 2022:41453, 2023:41242, 2024:40953}
    print("Fallback: dane zakodowane")

# Ekstrapolacja 2025 (ogół mężczyzn, trend malejący)
slope   = np.polyfit(list(tot_gus.keys()), list(tot_gus.values()), 1)
tot_all = {**tot_gus, 2025: int(round(np.polyval(slope, 2025)))}

# Wsp. surowy: 80 zachorowań / 41 242 mężczyzn ogółem (GUS 2023) – spójny mianownik
CRUDE   = 193.4 / 100_000
LATA    = [2022, 2023, 2024, 2025]

badania = {2022:(590, 50), 2023:(496,198), 2024:(390,274), 2025:(430,474)}

usg_vals   = [badania[r][0] for r in LATA]
mri_vals   = [badania[r][1] for r in LATA]
razem_vals = [u+m for u,m in zip(usg_vals, mri_vals)]
oczek_vals = [CRUDE * tot_all[r] for r in LATA]   # per-rok, lekko malejące

wpd_usg  = [u/o*100 for u,o in zip(usg_vals,   oczek_vals)]
wpd_mri  = [m/o*100 for m,o in zip(mri_vals,   oczek_vals)]
wpd_tot  = [t/o*100 for t,o in zip(razem_vals, oczek_vals)]

print("\nOczekiwane przypadki per rok (ogół mężczyzn GUS):")
for r,o in zip(LATA, oczek_vals):
    tag = '†' if r == 2025 else ''
    print(f"  {r}{tag}: ogół={tot_all[r]:,}, oczekiwane={o:.1f}")
print("\nWPD łącznie:", [f"{v:.0f}%" for v in wpd_tot])

# ═══════════════════════════════════════════════════════════
# 2. STYL
# ═══════════════════════════════════════════════════════════

BLUE   = '#1F4E79'
ORANGE = '#C55A11'
GREEN  = '#375623'
DGREY  = '#555555'
RED    = '#C00000'
BLACK = '#000000'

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

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6.5),
                                gridspec_kw={'wspace': 0.10})
fig.subplots_adjust(left=0.07, right=0.96, top=0.91, bottom=0.14)

x      = np.arange(len(LATA))
lata_s = [str(r) for r in LATA]

# ═══════════════════════════════════════════════════════════
# 3. LEWY PANEL – SŁUPKOWY
# ═══════════════════════════════════════════════════════════

w = 0.38
bars_u = ax1.bar(x - w/2, usg_vals, w, label='USG',
                 color=BLUE,   alpha=0.90, edgecolor='white', linewidth=0.4)
bars_m = ax1.bar(x + w/2, mri_vals, w, label='MRI',
                 color=ORANGE, alpha=0.90, edgecolor='white', linewidth=0.4)

# Etykiety liczb na słupkach
for bar, val in zip(bars_u, usg_vals):
    ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 6,
             str(val), ha='center', va='bottom', fontsize=9.5,
             color=BLUE, fontweight='bold')
for bar, val in zip(bars_m, mri_vals):
    ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 6,
             str(val), ha='center', va='bottom', fontsize=9.5,
             color=ORANGE, fontweight='bold')

# Linia oczekiwanych przypadków – per rok (lekko rosnąca)
# Linia zaczyna się od osi Y – dodajemy punkt startowy przy x = -w/2 - w/2 = -w
x_line   = np.concatenate([[-w], x])
o_line   = np.concatenate([[oczek_vals[0]], oczek_vals])
ax1.plot(x_line, o_line, '--', color=RED, linewidth=1.8, alpha=0.85,
         label=f'Oczekiwana liczba przypadków')
# Etykieta linii przy lewej krawędzi
ax1.text(-0.04, oczek_vals[0] + max(razem_vals)*0.03,
         f'Oczekiwane ~{np.mean(oczek_vals):.0f}/rok',
         fontsize=8.0, color=BLACK, ha='left', va='bottom',
         transform=ax1.get_yaxis_transform())

ax1.set_xticks(x)
ax1.set_xticklabels(lata_s, fontsize=10)
ax1.set_ylabel('Liczba badań', fontsize=10.5, labelpad=14)
ax1.set_title('Liczba badań obrazowych prostaty\nvs oczekiwana liczba klinicznych wskazań',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax1.legend(fontsize=9.5, framealpha=0.9, loc='upper right')
ax1.set_ylim(0, max(razem_vals) * 1.18)
ax1.spines['left'].set_color('#AAAAAA')
ax1.spines['bottom'].set_color('#AAAAAA')

# ═══════════════════════════════════════════════════════════
# 4. PRAWY PANEL – LINIOWY WPD
# ═══════════════════════════════════════════════════════════

ax2.plot(x, wpd_tot, 's-',  color=GREEN,  linewidth=2.5, markersize=9,
         label='Łącznie', zorder=5)
ax2.plot(x, wpd_usg, 'o--', color=BLUE,   linewidth=2.0, markersize=7,
         label='USG',     zorder=4)
ax2.plot(x, wpd_mri, '^--', color=ORANGE, linewidth=2.0, markersize=7,
         label='MRI',     zorder=4)

# Etykiety wartości WPD łącznie
for i, val in enumerate(wpd_tot):
    ax2.annotate(f'{val:.0f}%', (i, val),
                 textcoords='offset points', xytext=(0, 10),
                 ha='center', fontsize=9.5, color=GREEN, fontweight='bold')

# Linia pozioma 100%
ax2.axhline(100, color='#999999', linestyle=':', linewidth=1.0, alpha=0.7)
ax2.text(0.01, 100 + max(wpd_tot)*0.01, '100%',
         fontsize=7.5, color='#999999', ha='left', va='bottom',
         transform=ax2.get_yaxis_transform())

ax2.set_xticks(x)
ax2.set_xticklabels(lata_s, fontsize=10)
ax2.set_ylabel('Wskaźnik pokrycia diagnostycznego (%)', fontsize=10.5, labelpad=6)
ax2.set_title('Wskaźnik pokrycia diagnostycznego\n(badania / oczekiwane wskazania × 100)',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax2.legend(fontsize=9.5, framealpha=0.9, loc='upper left')
ax2.set_ylim(0, max(wpd_tot) * 1.18)
ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f'{v:.0f}%'))
ax2.spines['left'].set_color('#AAAAAA')
ax2.spines['bottom'].set_color('#AAAAAA')

# ═══════════════════════════════════════════════════════════
# 5. WSPÓLNA STOPKA
# ═══════════════════════════════════════════════════════════

oczek_str = ', '.join(f'{r}: {o:.1f}' for r,o in zip(LATA, oczek_vals))
fig.text(
    0.5, 0.01,'',
    # f'Rycina 4. Lewy panel: liczba badań USG i MRI prostaty (2022–2025) z linią oczekiwanych nowych zachorowań '
    # f'(per rok: {oczek_str}; wsp. surowy KRN 2023 = 193,4/100 tys. × ogół mężczyzn wg BDL GUS). '
    # f'Prawy panel: wskaźnik pokrycia diagnostycznego (%) dla USG, MRI i łącznie. '
    # f'Rok 2025: M45+ ekstrapolacja liniowa. Źródło: SPZZOZ Płońsk, Multi-Med, obliczenia własne.',
    ha='center', va='bottom', fontsize=7.8,
    color=DGREY, fontfamily='DejaVu Sans', style='italic'
)

plt.savefig('fig4_pokrycie.png', dpi=200)
# plt.savefig('/mnt/user-data/outputs/fig4_pokrycie.png', dpi=200)
plt.close()
print("\nZapisano: fig4_pokrycie.png")
