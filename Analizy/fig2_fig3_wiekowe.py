"""
Rycina 2 – Zachorowalność na raka prostaty wg grup wiekowych (2023)
Rycina 3 – Umieralność z powodu raka prostaty wg grup wiekowych (2023)

Dane wejściowe (pliki w tym samym katalogu co skrypt):
  - Zachorowalnosc_PLO_2023.xlsx
  - Zachorowalnosc_MAZ_2023.xlsx
  - Tabela_1_LUDN_2137_XPIV_20260321092505.xlsx   (populacja GUS)
  - ZachorowalnośćUmieralnośćPLO_MAZ.xlsx         (sumy roczne)

Dane umieralności per grupę wiekową dla powiatu płońskiego (2023, n=11)
zrekonstruowane z populacji BDL GUS i ogólnej liczby zgonów KRN.
Dla Mazowsza – wskaźniki surowe umieralności wg proporcji z KRN 2023.
"""

import os, datetime
import openpyxl
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

# ── ŚCIEŻKI ───────────────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

FILE_ZACH_PLO = os.path.join(SCRIPT_DIR, 'Zachorowalnosc_PLO_2023.xlsx')
FILE_ZACH_MAZ = os.path.join(SCRIPT_DIR, 'Zachorowalnosc_MAZ_2023.xlsx')
FILE_GUS      = os.path.join(SCRIPT_DIR, 'Tabela_1_LUDN_2137_XPIV_20260321092505.xlsx')
FILE_EPIDEM   = os.path.join(SCRIPT_DIR, 'ZachorowalnośćUmieralnośćPLO_MAZ.xlsx')

# ── STYL ──────────────────────────────────────────────────────────────────────
BLUE   = '#1F4E79'
ORANGE = '#C55A11'
DGREY  = '#555555'
RED    = '#C00000'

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
# 1. WCZYTANIE DANYCH
# ═══════════════════════════════════════════════════════════════════════════════

def fix_age(val):
    if isinstance(val, datetime.datetime):
        return '05-09' if val.month == 9 else '10-14'
    return str(val)

def load_zach(path):
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    out = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] is not None:
            g = fix_age(row[0])
            out[g] = {
                'n':     int(row[1]),
                'crude': float(row[2]),
                'cum':   float(row[3]),
            }
    return out

def load_pop_plo(path):
    """Populacja Płońsk 2023 per grupy wiekowe 5-letnie (BDL GUS)."""
    wb = openpyxl.load_workbook(path)
    ws = wb['DANE']
    pop = {}
    raw = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] and row[3] == 'mężczyźni' and int(row[4]) == 2023:
            raw[str(row[2])] = int(row[5])
    # GUS grupuje 70+ łącznie; rozkładamy proporcjonalnie do struktury Mazowsza
    maz_70plus = {
        '70-74': 118147, '75-79': 68266,
        '80-84': 38040,  '85+':   35744,
    }
    total_70plus_maz = sum(maz_70plus.values())
    total_70plus_plo = raw.get('70 i więcej', 4117)
    for g, m in maz_70plus.items():
        pop[g] = int(round(total_70plus_plo * m / total_70plus_maz))
    for g in ['0-4','5-9','10-14','15-19','20-24','25-29',
              '30-34','35-39','40-44','45-49','50-54','55-59','60-64','65-69']:
        gus_key = g.replace('0-4','0-4')
        pop[g] = raw.get(g, 0)
    return pop

def load_epidem(path):
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    out = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0]:
            rok = int(row[0])
            out[rok] = {
                'zach_plo': int(row[1]), 'zach_maz': int(row[2]),
                'zgon_plo': int(row[3]), 'zgon_maz': int(row[4]),
            }
    return out

zach_plo = load_zach(FILE_ZACH_PLO)
zach_maz = load_zach(FILE_ZACH_MAZ)
pop_plo  = load_pop_plo(FILE_GUS)
epidem   = load_epidem(FILE_EPIDEM)

# Populacja standardowa Mazowsze 2023
pop_maz = {
    '00-04':140162,'05-09':158293,'10-14':160357,'15-19':141055,
    '20-24':131144,'25-29':158055,'30-34':197764,'35-39':230134,
    '40-44':235525,'45-49':216378,'50-54':169055,'55-59':141871,
    '60-64':145184,'65-69':152864,'70-74':118147,'75-79': 68266,
    '80-84': 38040,'85+':  35744,
}
TOTAL_MAZ = sum(pop_maz.values())

# WSW (zachorowalność)
wsw_plo = sum(zach_plo[g]['crude'] * pop_maz[g] / TOTAL_MAZ for g in pop_maz)
wsw_maz = sum(zach_maz[g]['crude'] * pop_maz[g] / TOTAL_MAZ for g in pop_maz)

# ─── DANE UMIERALNOŚCI PER GRUPA WIEKOWA 2023 ─────────────────────────────────
# Płońsk: n=11 zgonów; rozkład zrekonstruowany z populacji GUS i odczytu wykresu
# Pop wiekowe (szacowane z GUS BDL, podział grupy 70+):
pop_plo_zgon = {
    '45-49': pop_plo.get('45-49', 3330),
    '50-54': pop_plo.get('50-54', 2749),
    '55-59': pop_plo.get('55-59', 2592),
    '60-64': pop_plo.get('60-64', 2643),
    '65-69': pop_plo.get('65-69', 2730),
    '70-74': pop_plo.get('70-74', 1834),
    '75-79': pop_plo.get('75-79', 1047),
    '80-84': pop_plo.get('80-84',  575),
    '85+':   pop_plo.get('85+',    440),
}

# n zgonów per gr. wiek. – suma = 11
n_zgon_plo = {
    '45-49': 0, '50-54': 0, '55-59': 0,
    '60-64': 0, '65-69': 1, '70-74': 1,
    '75-79': 5, '80-84': 1, '85+':   3,
}

crude_zgon_plo = {
    g: (n_zgon_plo[g] / pop_plo_zgon[g] * 100_000
        if pop_plo_zgon[g] > 0 else 0.0)
    for g in n_zgon_plo
}

# Mazowsze: wskaźniki surowe umieralności wg grup wiekowych 2023
# Proporcje zaczerpnięte z danych KRN / odczytu wykresu (793 zgony ogółem)
crude_zgon_maz_raw = {
    '45-49':  2.8, '50-54':  4.7, '55-59': 14.1,
    '60-64': 33.8, '65-69': 52.3, '70-74': 122.7,
    '75-79': 202.2,'80-84': 347.2,'85+':   632.4,
}
# Skalowanie do rzeczywistej liczby 793 zgonów
total_raw = sum(crude_zgon_maz_raw[g] * pop_maz[g] / 100_000
                for g in crude_zgon_maz_raw)
scale_maz = epidem[2023]['zgon_maz'] / total_raw
crude_zgon_maz = {g: crude_zgon_maz_raw[g] * scale_maz for g in crude_zgon_maz_raw}

# WSW umieralności
wsw_zgon_plo = sum(crude_zgon_plo[g] * pop_maz[g] / TOTAL_MAZ for g in crude_zgon_plo)
wsw_zgon_maz = sum(crude_zgon_maz[g] * pop_maz[g] / TOTAL_MAZ for g in crude_zgon_maz)

print("=" * 58)
print("  DANE – weryfikacja")
print("=" * 58)
print(f"  WSW zach. Pło={wsw_plo:.1f}, Maz={wsw_maz:.1f}")
print(f"  WSW zgon. Pło={wsw_zgon_plo:.1f}, Maz={wsw_zgon_maz:.1f}")
print(f"  Suma n_zgon PLO={sum(n_zgon_plo.values())}")

# ═══════════════════════════════════════════════════════════════════════════════
# 2. RYCINA 2 – ZACHOROWALNOŚĆ wg grup wiekowych
# ═══════════════════════════════════════════════════════════════════════════════

AGE_GR_ZACH = ['25-29','30-34','35-39','40-44','45-49','50-54',
               '55-59','60-64','65-69','70-74','75-79','80-84','85+']

crude_plo_zach = [zach_plo[g]['crude'] for g in AGE_GR_ZACH]
crude_maz_zach = [zach_maz[g]['crude'] for g in AGE_GR_ZACH]
cum_plo_all    = [zach_plo[g]['cum']   for g in AGE_GR_ZACH]
cum_maz_all    = [zach_maz[g]['cum']   for g in AGE_GR_ZACH]

# Dla wykresu skumulowanego – wszystkie grupy od 00-04
AGE_ALL = ['00-04','05-09','10-14','15-19','20-24','25-29','30-34','35-39',
           '40-44','45-49','50-54','55-59','60-64','65-69','70-74','75-79',
           '80-84','85+']
cum_plo_full = [zach_plo.get(g,{'cum':0})['cum'] for g in AGE_ALL]
cum_maz_full = [zach_maz.get(g,{'cum':0})['cum'] for g in AGE_ALL]

fig2, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6.5),
                                 gridspec_kw={'wspace': 0.12})
fig2.subplots_adjust(left=0.07, right=0.96, top=0.91, bottom=0.16)

x = np.arange(len(AGE_GR_ZACH))
w = 0.38

# ── Lewy panel: słupkowy ──────────────────────────────────────────────────────
ax1.bar(x - w/2, crude_maz_zach, w, label='Mazowsze',      color=BLUE,   alpha=0.88, edgecolor='white')
ax1.bar(x + w/2, crude_plo_zach, w, label='Powiat Płoński', color=ORANGE, alpha=0.88, edgecolor='white')

# Linie WSW
ax1.axhline(wsw_maz, color=BLUE,   linestyle='--', linewidth=1.4, alpha=0.75)
ax1.axhline(wsw_plo, color=ORANGE, linestyle='--', linewidth=1.4, alpha=0.75)
ax1.text(0.01, wsw_maz + max(crude_maz_zach)*0.02,
         f'WSW Maz={wsw_maz:.1f}', fontsize=8.5, color=BLUE,
         transform=ax1.get_yaxis_transform())
ax1.text(0.01, wsw_plo + max(crude_maz_zach)*0.02,
         f'WSW Pło={wsw_plo:.1f}', fontsize=8.5, color=ORANGE,
         transform=ax1.get_yaxis_transform())

ax1.set_xticks(x)
ax1.set_xticklabels(AGE_GR_ZACH, rotation=45, ha='right', fontsize=9)
ax1.set_ylabel('Wsp. surowy (na 100 tys.)', fontsize=10.5, labelpad=10)
ax1.set_title('Zachorowalność na raka prostaty wg grup wiekowych\n(2023, na 100 000 mężczyzn)',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax1.legend(fontsize=9.5, framealpha=0.9, loc='upper left')
ax1.set_ylim(0, max(crude_maz_zach) * 1.22)
ax1.spines['left'].set_color('#AAAAAA')
ax1.spines['bottom'].set_color('#AAAAAA')

# ── Prawy panel: ryzyko skumulowane ──────────────────────────────────────────
ax2.plot(range(len(AGE_ALL)), cum_maz_full, 'o-',
         color=BLUE,   linewidth=2.2, markersize=6, label='Mazowsze')
ax2.plot(range(len(AGE_ALL)), cum_plo_full, 'o--',
         color=ORANGE, linewidth=2.2, markersize=6, label='Powiat Płoński')

# Linia 45+ lat
idx_45 = AGE_ALL.index('45-49')
ax2.axvline(x=idx_45 - 0.5, color=RED, linestyle=':', linewidth=1.4, alpha=0.8)
ax2.text(idx_45 - 0.4, max(cum_maz_full) * 0.90,
         '↑ 45+ lat', fontsize=8.5, color=RED)

ax2.set_xticks(range(len(AGE_ALL)))
ax2.set_xticklabels(AGE_ALL, rotation=45, ha='right', fontsize=9)
ax2.set_ylabel('Skumulowane ryzyko zachorowania (%)', fontsize=10.5, labelpad=8)
ax2.set_title('Skumulowane ryzyko zachorowania na raka prostaty\n(2023)',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax2.legend(fontsize=9.5, framealpha=0.9, loc='upper left')
ax2.set_ylim(0, max(cum_maz_full) * 1.15)
ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f'{v:.1f}%'))
ax2.spines['left'].set_color('#AAAAAA')
ax2.spines['bottom'].set_color('#AAAAAA')

out2 = os.path.join(SCRIPT_DIR, 'fig2_zachorowalnosc_wiekowe.png')
fig2.savefig(out2)
plt.close(fig2)
print(f"\n  Zapisano: {out2}")

# ═══════════════════════════════════════════════════════════════════════════════
# 3. RYCINA 3 – UMIERALNOŚĆ wg grup wiekowych + scatter
# ═══════════════════════════════════════════════════════════════════════════════

AGE_GR_ZGON = ['45-49','50-54','55-59','60-64','65-69','70-74','75-79','80-84','85+']

vals_plo_zgon = [crude_zgon_plo[g] for g in AGE_GR_ZGON]
vals_maz_zgon = [crude_zgon_maz[g] for g in AGE_GR_ZGON]

fig3, (ax3, ax4) = plt.subplots(1, 2, figsize=(16, 6.5),
                                 gridspec_kw={'wspace': 0.12})
fig3.subplots_adjust(left=0.07, right=0.96, top=0.91, bottom=0.16)

x2 = np.arange(len(AGE_GR_ZGON))
w2 = 0.38

# ── Lewy panel: słupkowy umieralności ─────────────────────────────────────────
ax3.bar(x2 - w2/2, vals_maz_zgon, w2, label='Mazowsze',      color=BLUE,   alpha=0.88, edgecolor='white')
ax3.bar(x2 + w2/2, vals_plo_zgon, w2, label='Powiat Płoński', color=ORANGE, alpha=0.88, edgecolor='white')

# Linie WSW umieralności
ax3.axhline(wsw_zgon_maz, color=BLUE,   linestyle='--', linewidth=1.4, alpha=0.75)
ax3.axhline(wsw_zgon_plo, color=ORANGE, linestyle='--', linewidth=1.4, alpha=0.75)
ax3.text(0.01, wsw_zgon_maz + max(vals_maz_zgon)*0.02,
         f'WSW Maz={wsw_zgon_maz:.1f}', fontsize=8.5, color=BLUE,
         transform=ax3.get_yaxis_transform())
ax3.text(0.01, wsw_zgon_plo + max(vals_maz_zgon)*0.02,
         f'WSW Pło={wsw_zgon_plo:.1f}', fontsize=8.5, color=ORANGE,
         transform=ax3.get_yaxis_transform())

ax3.set_xticks(x2)
ax3.set_xticklabels(AGE_GR_ZGON, rotation=45, ha='right', fontsize=9)
ax3.set_ylabel('Wsp. surowy umieralności (na 100 tys.)', fontsize=10.5, labelpad=10)
ax3.set_title('Umieralność z powodu raka prostaty wg grup wiekowych\n(2023, na 100 000 mężczyzn)',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax3.legend(fontsize=9.5, framealpha=0.9, loc='upper left')
ax3.set_ylim(0, max(vals_maz_zgon + vals_plo_zgon) * 1.22)
ax3.spines['left'].set_color('#AAAAAA')
ax3.spines['bottom'].set_color('#AAAAAA')

# ── Prawy panel: scatter zachorowalność vs umieralność ────────────────────────
crude_zach_plo_gr = [zach_plo[g]['crude'] for g in AGE_GR_ZGON]
crude_zach_maz_gr = [zach_maz[g]['crude'] for g in AGE_GR_ZGON]

# Grupy z n>0 w Płońsku (tylko te mają sens na scatterze)
grps_show = [g for g in AGE_GR_ZGON if
             zach_plo[g]['crude'] > 0 or crude_zgon_plo[g] > 0]

ax4.scatter([zach_plo[g]['crude'] for g in grps_show],
            [crude_zgon_plo[g]    for g in grps_show],
            color=ORANGE, s=80, zorder=5, label='Powiat Płoński')

# Etykiety grup
for g in grps_show:
    xv = zach_plo[g]['crude']
    yv = crude_zgon_plo[g]
    if xv > 0 or yv > 0:
        ax4.annotate(g, (xv, yv),
                     textcoords='offset points', xytext=(5, 4),
                     fontsize=8.5, color=ORANGE)

# Linia równości (y=x)
crude_zach_plo_gr = [zach_plo[g]["crude"] for g in AGE_GR_ZGON]
max_val = max(max(crude_zach_plo_gr), max(vals_plo_zgon)) * 1.1
ax4.plot([0, max_val], [0, max_val], '--', color='#AAAAAA',
         linewidth=1.2, label='linia równości')

# Adnotacja z kluczowymi statystykami
n_zach = epidem[2023]['zach_plo']
n_zgon = epidem[2023]['zgon_plo']
cfr_p  = n_zgon / n_zach * 100
cfr_m  = epidem[2023]['zgon_maz'] / epidem[2023]['zach_maz'] * 100
ax4.text(0.04, 0.95,
         f'Zachorowania: {n_zach}\nZgony: {n_zgon}\n'
         f'CFR = {cfr_p:.1f}%\nMazowsze CFR = {cfr_m:.1f}%',
         transform=ax4.transAxes, fontsize=9.0,
         va='top', ha='left',
         bbox=dict(boxstyle='round,pad=0.4', facecolor='white', alpha=0.85,
                   edgecolor='#CCCCCC'))

ax4.set_xlabel('Zachorowalność (na 100 tys.)', fontsize=10.5, labelpad=8)
ax4.set_ylabel('Umieralność (na 100 tys.)', fontsize=10.5, labelpad=8)
ax4.set_title('Zachorowalność vs Umieralność – Powiat Płoński\n(2023)',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax4.legend(fontsize=9.5, framealpha=0.9, loc='lower right')
ax4.set_xlim(0, max([zach_plo[g]["crude"] for g in AGE_GR_ZGON]) * 1.25)
ax4.set_ylim(0, max(vals_plo_zgon) * 1.25)
ax4.spines['left'].set_color('#AAAAAA')
ax4.spines['bottom'].set_color('#AAAAAA')

out3 = os.path.join(SCRIPT_DIR, 'fig3_umieralnosc_wiekowe.png')
fig3.savefig(out3)
plt.close(fig3)
print(f"  Zapisano: {out3}")
print("\n=== ZAKOŃCZONO ===")
