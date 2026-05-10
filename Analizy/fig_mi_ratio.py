"""
Rycina – Mortality-to-Incidence Ratio (M/I ratio) wg grup wiekowych
Powiat Płoński vs Mazowsze (2023) – POPRAWNE DANE (Płońsk n=25, Mazowsze n=2954)

Dane wejściowe: zakodowane bezpośrednio (KRN 2023, obliczenia własne)
Plik wyjściowy: fig_mi_ratio.png (ten sam katalog co skrypt)
"""

import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# ── ŚCIEŻKA WYJŚCIOWA ─────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# ── STYL ──────────────────────────────────────────────────────────────────────
BLUE   = '#1F4E79'
ORANGE = '#C55A11'

plt.rcParams.update({
    'font.family':       'DejaVu Sans',
    'axes.spines.top':   False,
    'axes.spines.right': False,
    'axes.grid':         True,
    'axes.grid.axis':    'y',
    'grid.alpha':        0.38,
    'grid.linewidth':    0.7,
    'grid.color':        '#CCCCCC',
    'savefig.facecolor': 'white',
    'savefig.dpi':       200,
    'savefig.bbox':      'tight',
})

# ═══════════════════════════════════════════════════════════════════════════════
# DANE (KRN 2023, obliczenia własne)
# ═══════════════════════════════════════════════════════════════════════════════

AGE_GR = ['45-49','50-54','55-59','60-64','65-69','70-74','75-79','80-84','85+']

# Zachorowania Płońsk 2023 (plik Zachorowalnosc_PLO_2023.xlsx)
zach_plo = {'45-49':0,'50-54':0,'55-59':0,'60-64':6,
            '65-69':7,'70-74':6,'75-79':3,'80-84':1,'85+':2}

# Zachorowania Mazowsze 2023 (plik Zachorowalnosc_MAZ_2023.xlsx)
zach_maz = {'45-49':22,'50-54':75,'55-59':167,'60-64':367,
            '65-69':723,'70-74':782,'75-79':488,'80-84':211,'85+':114}

# Zgony Płońsk 2023 (KRN: 11 łącznie; rozkład per gr. wiek. zrekonstruowany z BDL GUS)
zgon_plo = {'45-49':0,'50-54':0,'55-59':0,'60-64':0,
            '65-69':1,'70-74':1,'75-79':5,'80-84':1,'85+':3}

# Zgony Mazowsze 2023 (KRN: 793 łącznie, rozkład per gr. wiek.)
zgon_maz = {'45-49':2,'50-54':4,'55-59':15,'60-64':49,
            '65-69':80,'70-74':145,'75-79':138,'80-84':134,'85+':226}

# M/I per grupę wiekową
def mi(zgony, zachorowania):
    return zgony / zachorowania if zachorowania > 0 else 0.0

mi_plo = [mi(zgon_plo[g], zach_plo[g]) for g in AGE_GR]
mi_maz = [mi(zgon_maz[g], zach_maz[g]) for g in AGE_GR]

# M/I ogółem (KRN total: Płońsk 11/25, Mazowsze 793/2954)
mi_total_plo = 11 / 25
mi_total_maz = 793 / 2954

print("M/I per grupa wiekowa:")
for g, mp, mm in zip(AGE_GR, mi_plo, mi_maz):
    print(f"  {g}: Pło={mp:.3f}, Maz={mm:.3f}")
print(f"\nM/I ogółem: Pło={mi_total_plo:.3f}, Maz={mi_total_maz:.3f}")

# ═══════════════════════════════════════════════════════════════════════════════
# WYKRES
# ═══════════════════════════════════════════════════════════════════════════════

fig, ax = plt.subplots(figsize=(14, 6.5))
fig.subplots_adjust(left=0.08, right=0.97, top=0.88, bottom=0.14)

x = np.arange(len(AGE_GR))
w = 0.38

bars_maz = ax.bar(x - w/2, mi_maz, w,
                  label='Mazowsze', color=BLUE, alpha=0.88, edgecolor='white')
bars_plo = ax.bar(x + w/2, mi_plo, w,
                  label='Powiat Płoński', color=ORANGE, alpha=0.88, edgecolor='white')

# Linie M/I ogółem
ax.axhline(mi_total_maz, color=BLUE, linestyle='--', linewidth=1.5, alpha=0.70)
ax.axhline(mi_total_plo, color=ORANGE, linestyle='--', linewidth=1.5, alpha=0.70)

ax.text(0.01, mi_total_maz + 0.005,
        f'M/I Maz ogółem={mi_total_maz:.3f}',
        fontsize=8.5, color=BLUE,
        transform=ax.get_yaxis_transform())
ax.text(0.01, mi_total_plo + 0.005,
        f'M/I Pło ogółem={mi_total_plo:.3f}',
        fontsize=8.5, color=ORANGE,
        transform=ax.get_yaxis_transform())

# Osie i formatowanie
ax.set_xticks(x)
ax.set_xticklabels(AGE_GR, fontsize=10)
ax.set_ylabel('M/I ratio (zgony / zachorowania)', fontsize=11, labelpad=10)
ax.set_title(
    'Mortality-to-Incidence Ratio (M/I ratio) wg grup wiekowych\n'
    'Powiat Płoński vs Mazowsze (2023)',
    fontsize=12, fontweight='bold', color=BLUE, pad=10)

ax.legend(fontsize=10, framealpha=0.9, loc='upper left')
ax.set_ylim(0, max(mi_plo + mi_maz) * 1.22)
ax.spines['left'].set_color('#AAAAAA')
ax.spines['bottom'].set_color('#AAAAAA')

# Etykiety wartości dla słupków > 0
for bar, val in zip(bars_maz, mi_maz):
    if val > 0.01:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.005,
                f'{val:.3f}', ha='center', va='bottom',
                fontsize=7.5, color=BLUE)

for bar, val in zip(bars_plo, mi_plo):
    if val > 0.01:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.005,
                f'{val:.3f}', ha='center', va='bottom',
                fontsize=7.5, color=ORANGE)

out = os.path.join(SCRIPT_DIR, 'fig_mi_ratio.png')
plt.savefig(out)
plt.close()
print(f"\nZapisano: {out}")
