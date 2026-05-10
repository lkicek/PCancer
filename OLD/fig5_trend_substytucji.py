"""
Rycina 5 – Trend substytucji USG→MRI w diagnostyce prostaty – Powiat Płoński (2022–2025)
Górny panel:    liniowy – dane empiryczne + projekcja liniowa (2026–2027)
Dolny lewy:     słupkowy skumulowany – struktura % USG vs MRI
Dolny prawy:    słupkowy – łączna liczba badań + CAGR
Źródła: SPZZOZ Płońsk (USG), Multi-Med (MRI), obliczenia własne
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from scipy.stats import pearsonr, linregress

# ═══════════════════════════════════════════════════════════
# 1. DANE I OBLICZENIA
# ═══════════════════════════════════════════════════════════

LATA  = [2022, 2023, 2024, 2025]
USG   = [590, 496, 390, 430]
MRI   = [ 50, 198, 274, 474]
TOTAL = [u + m for u, m in zip(USG, MRI)]
PCT_MRI = [m / t * 100 for m, t in zip(MRI, TOTAL)]
PCT_USG = [100 - p for p in PCT_MRI]

# CAGR
cagr_mri = ((MRI[-1] / MRI[0]) ** (1 / (len(LATA) - 1)) - 1) * 100
cagr_usg = ((USG[-1] / USG[0]) ** (1 / (len(LATA) - 1)) - 1) * 100
cagr_tot = ((TOTAL[-1] / TOTAL[0]) ** (1 / (len(LATA) - 1)) - 1) * 100

# Korelacja Pearsona
r_val, p_val = pearsonr(USG, MRI)

# Regresja liniowa → projekcja 2026–2027
sl_mri, ic_mri, *_ = linregress(LATA, MRI)
sl_usg, ic_usg, *_ = linregress(LATA, USG)

LATA_EXT  = LATA + [2026, 2027]
PROJ_MRI  = [sl_mri * y + ic_mri for y in LATA_EXT]
PROJ_USG  = [sl_usg * y + ic_usg for y in LATA_EXT]

print(f"CAGR MRI: {cagr_mri:+.1f}%/rok")
print(f"CAGR USG: {cagr_usg:+.1f}%/rok")
print(f"CAGR łączny: {cagr_tot:+.1f}%/rok")
print(f"r(USG,MRI) = {r_val:.3f}, p = {p_val:.4f}")
print(f"Proj 2026: MRI={sl_mri*2026+ic_mri:.0f}, USG={sl_usg*2026+ic_usg:.0f}")
print(f"Proj 2027: MRI={sl_mri*2027+ic_mri:.0f}, USG={sl_usg*2027+ic_usg:.0f}")

# ═══════════════════════════════════════════════════════════
# 2. STYL
# ═══════════════════════════════════════════════════════════

BLUE   = '#1F4E79'
ORANGE = '#C55A11'
GREEN  = '#4E6B38'
LBLUE  = '#9DC3E6'
LORANGE= '#F4B183'
DGREY  = '#555555'

plt.rcParams.update({
    'font.family':       'DejaVu Sans',
    'axes.spines.top':   False,
    'axes.spines.right': False,
    'axes.grid':         True,
    'axes.grid.axis':    'y',
    'grid.alpha':        0.35,
    'grid.linewidth':    0.7,
    'grid.color':        '#CCCCCC',
    'savefig.facecolor': 'white',
})

# ═══════════════════════════════════════════════════════════
# 3. FIGURA – 3 panele (górny pełnej szerokości + 2 dolne)
# ═══════════════════════════════════════════════════════════

fig = plt.figure(figsize=(14, 11))
gs  = fig.add_gridspec(2, 2,
                       height_ratios=[1.15, 1],
                       hspace=0.38, wspace=0.28)

ax_top = fig.add_subplot(gs[0, :])   # pełna szerokość
ax_bl  = fig.add_subplot(gs[1, 0])   # dolny lewy
ax_br  = fig.add_subplot(gs[1, 1])   # dolny prawy

fig.subplots_adjust(left=0.07, right=0.96, top=0.91, bottom=0.07)

lata_s = [str(y) for y in LATA]
x_bar  = np.arange(len(LATA))

# ═══════════════════════════════════════════════════════════
# 4. GÓRNY PANEL – linia trendu + projekcja
# ═══════════════════════════════════════════════════════════

lata_ext_s = [str(y) for y in LATA_EXT]
x_ext      = np.arange(len(LATA_EXT))
x_data     = x_ext[:len(LATA)]

# Linie projektji (przerywane, jasne)
ax_top.plot(x_ext, PROJ_MRI, '--',
            color=LORANGE, linewidth=1.6, alpha=0.85, label='MRI – trend', zorder=2)
ax_top.plot(x_ext, PROJ_USG, '--',
            color=LBLUE,   linewidth=1.6, alpha=0.85, label='USG – trend', zorder=2)

# Dane empiryczne (ciągłe, nasycone)
ax_top.plot(x_data, MRI, 's-',
            color=ORANGE, linewidth=2.4, markersize=9,
            markerfacecolor=ORANGE, label='MRI – dane', zorder=5)
ax_top.plot(x_data, USG, 'o-',
            color=BLUE,   linewidth=2.4, markersize=9,
            markerfacecolor=BLUE,   label='USG – dane', zorder=5)

# Etykiety danych empirycznych
for i, (m, u) in enumerate(zip(MRI, USG)):
    ax_top.annotate(str(m), (i, m),
                    textcoords='offset points', xytext=(0, 10),
                    ha='center', fontsize=9.5, color=ORANGE, fontweight='bold')
    ax_top.annotate(str(u), (i, u),
                    textcoords='offset points', xytext=(0, -16),
                    ha='center', fontsize=9.5, color=BLUE,   fontweight='bold')

# Linia pionowa przy granicy danych/projekcji
ax_top.axvline(x=len(LATA) - 0.5, color='#999999',
               linestyle=':', linewidth=1.2, alpha=0.7)
ax_top.text(len(LATA) - 0.3, max(USG) * 0.92,
            'projekcja', fontsize=8.5, color='#888888', style='italic')

ax_top.set_xticks(x_ext)
ax_top.set_xticklabels(lata_ext_s, fontsize=10)
ax_top.set_ylabel('Liczba badań', fontsize=10.5, labelpad=10)
ax_top.set_ylim(0, max(max(PROJ_MRI), max(USG)) * 1.18)

title_str = (
    f'Trend substytucji USG→MRI w diagnostyce prostaty – Powiat Płoński (2022–2025)\n'
    f'CAGR MRI: {cagr_mri:+.1f}%/rok  |  CAGR USG: {cagr_usg:+.1f}%/rok  |  '
    f'r(USG,MRI)={r_val:.3f}, p={p_val:.4f}'
)
ax_top.set_title(title_str, fontsize=11.5, fontweight='bold',
                 color=BLUE, pad=10, linespacing=1.5)

# Legenda – kolejność: MRI dane, USG dane, MRI trend, USG trend
handles, labels = ax_top.get_legend_handles_labels()
order = [2, 3, 0, 1]  # MRI dane, USG dane, MRI trend, USG trend
ax_top.legend([handles[i] for i in order],
              [labels[i]  for i in order],
              fontsize=9.5, framealpha=0.9,
              loc='upper right', ncol=1)

ax_top.spines['left'].set_color('#AAAAAA')
ax_top.spines['bottom'].set_color('#AAAAAA')

# ═══════════════════════════════════════════════════════════
# 5. DOLNY LEWY – słupki skumulowane %
# ═══════════════════════════════════════════════════════════

b_usg = ax_bl.bar(x_bar, PCT_USG, color=BLUE,   alpha=0.88, label='USG')
b_mri = ax_bl.bar(x_bar, PCT_MRI, bottom=PCT_USG, color=ORANGE, alpha=0.88, label='MRI')

for i, (pu, pm) in enumerate(zip(PCT_USG, PCT_MRI)):
    ax_bl.text(i, pu / 2,       f'{pu:.0f}%',
               ha='center', va='center', fontsize=11, color='white', fontweight='bold')
    ax_bl.text(i, pu + pm / 2,  f'{pm:.0f}%',
               ha='center', va='center', fontsize=11, color='white', fontweight='bold')

ax_bl.set_xticks(x_bar)
ax_bl.set_xticklabels(lata_s, fontsize=10)
ax_bl.set_ylabel('Udział w łącznej liczbie badań (%)', fontsize=10.5, labelpad=8)
ax_bl.set_ylim(0, 108)
ax_bl.set_title('Struktura badań obrazowych prostaty\n(% MRI vs % USG)',
                fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax_bl.legend(fontsize=9.5, framealpha=0.9, loc='upper left')
ax_bl.spines['left'].set_color('#AAAAAA')
ax_bl.spines['bottom'].set_color('#AAAAAA')
ax_bl.yaxis.set_major_formatter(mticker.PercentFormatter())

# ═══════════════════════════════════════════════════════════
# 6. DOLNY PRAWY – łączna liczba badań
# ═══════════════════════════════════════════════════════════

bars = ax_br.bar(x_bar, TOTAL, color=GREEN, alpha=0.85)

for bar, val in zip(bars, TOTAL):
    ax_br.text(bar.get_x() + bar.get_width() / 2,
               bar.get_height() + 10,
               str(val), ha='center', fontsize=10.5,
               color=GREEN, fontweight='bold')

ax_br.set_xticks(x_bar)
ax_br.set_xticklabels(lata_s, fontsize=10)
ax_br.set_ylabel('Łączna liczba badań', fontsize=10.5, labelpad=8)
ax_br.set_ylim(0, max(TOTAL) * 1.18)
ax_br.set_title(f'Łączna liczba badań obrazowych prostaty\nCAGR łączny = {cagr_tot:+.1f}%/rok',
                fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax_br.spines['left'].set_color('#AAAAAA')
ax_br.spines['bottom'].set_color('#AAAAAA')

# ═══════════════════════════════════════════════════════════
# 7. WSPÓLNA STOPKA
# ═══════════════════════════════════════════════════════════

fig.text(
    0.5, 0.01,
    'Rycina 5. Górny panel: trend empiryczny i projekcja liniowa liczby badań USG oraz MRI prostaty (2022–2027). '
    f'CAGR MRI: {cagr_mri:+.1f}%/rok; CAGR USG: {cagr_usg:+.1f}%/rok. '
    'Dolny lewy panel: struktura procentowa badań. '
    'Dolny prawy panel: łączna liczba badań. '
    'Źródło: SPZZOZ Płońsk, Multi-Med, obliczenia własne.',
    ha='center', va='bottom', fontsize=8.0,
    color=DGREY, fontfamily='DejaVu Sans', style='italic'
)

plt.savefig('fig5_trend_substytucji.png', dpi=200)
# plt.savefig('/mnt/user-data/outputs/fig5_trend_substytucji.png', dpi=200)
plt.close()
print("Zapisano: fig5_trend_substytucji.png")
