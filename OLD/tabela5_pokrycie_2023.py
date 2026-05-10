"""
Tabela 5 – Liczba badań obrazowych prostaty oraz wskaźnik pokrycia diagnostycznego
(2022–2025)
Źródła: SPZZOZ Płońsk, Multi-Med, KRN 2023, BDL GUS (plik: Tabela_1_LUDN_2137_XPIV_20260321092505.xlsx)

METODOLOGIA – oczekiwane przypadki rocznie:
  Oczekiwane(rok) = wsp. surowy zachorowalności (KRN 2023) × populacja ogółem mężczyzn(rok) / 100 000
  Wsp. surowy = 193,4 / 100 000 (obliczony jako 80 zachorowań / 41 242 mężczyzn ogółem, KRN/GUS 2023)
  Populacja bazowa: wszyscy mężczyźni powiatu płońskiego wg BDL GUS (spójna z mianownikiem wsp. surowego)
  Dane GUS dostępne dla lat 2020–2024; rok 2025 – ekstrapolacja liniowa trendu 2020–2024
"""

import openpyxl
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

# ═══════════════════════════════════════════════════════════
# 1. WCZYTANIE DANYCH GUS Z PLIKU XLSX
# ═══════════════════════════════════════════════════════════

GUS_FILE = 'Tabela_1_LUDN_2137_XPIV_20260321092505.xlsx'

def load_gus(filepath):
    """Wczytuje dane o ludności z arkusza DANE pliku BDL GUS."""
    wb  = openpyxl.load_workbook(filepath)
    ws  = wb['DANE']
    rows = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] is not None:
            rows.append({
                'wiek': row[2],
                'plec': row[3],
                'rok':  int(row[4]),
                'n':    int(row[5]),
            })
    return rows

try:
    gus_data = load_gus(GUS_FILE)
    print(f"Wczytano {len(gus_data)} rekordów z pliku GUS.")
except FileNotFoundError:
    # Fallback – dane zakodowane (identyczne jak w pliku GUS)
    print("UWAGA: plik GUS nie znaleziony – używam danych zakodowanych.")
    gus_data = None

# Populacja bazowa: wszyscy mężczyźni (spójna z mianownikiem wsp. surowego 193,4/100 tys.)

def calc_total_men(data, rok):
    return sum(r['n'] for r in data
               if r['plec'] == 'mężczyźni' and r['rok'] == rok)

if gus_data:
    total_men_gus = {rok: calc_total_men(gus_data, rok) for rok in [2020,2021,2022,2023,2024]}
else:
    total_men_gus = {2020:41993, 2021:41650, 2022:41453, 2023:41242, 2024:40953}

# Ekstrapolacja liniowa na 2025 (trend ogółu mężczyzn 2020–2024)
years_known = list(total_men_gus.keys())
slope_tot   = np.polyfit(years_known, list(total_men_gus.values()), 1)
tot_2025    = int(np.round(np.polyval(slope_tot, 2025)))
total_all   = {**total_men_gus, 2025: tot_2025}

print("\nOgół mężczyzn wg BDL GUS (dane pierwotne + ekstrapolacja):")
for rok in sorted(total_all):
    est = ' [ekstrapolacja]' if rok == 2025 else ' [GUS]'
    print(f"  {rok}: ogół mężczyzn={total_all[rok]:,}{est}")

# ═══════════════════════════════════════════════════════════
# 2. PARAMETRY OBLICZENIOWE
# ═══════════════════════════════════════════════════════════

# Wsp. surowy zachorowalności (KRN 2023, próg 45 lat, EAU 2024)
CRUDE_RATE = 193.4 / 100_000

# Badania obrazowe (SPZZOZ Płońsk – USG; Multi-Med – MRI)
badania = {
    2022: {'usg': 590, 'mri':  50},
    2023: {'usg': 496, 'mri': 198},
    2024: {'usg': 390, 'mri': 274},
    2025: {'usg': 430, 'mri': 474},
}

# ═══════════════════════════════════════════════════════════
# 3. OBLICZENIA
# ═══════════════════════════════════════════════════════════

rows = []
for rok in [2022, 2023, 2024, 2025]:
    usg   = badania[rok]['usg']
    mri   = badania[rok]['mri']
    razem = usg + mri
    pct_mri = mri / razem * 100
    total_m = total_all[rok]
    oczek   = CRUDE_RATE * total_m
    wpd_usg = usg   / oczek * 100
    wpd_mri = mri   / oczek * 100
    wpd_tot = razem / oczek * 100
    rows.append({
        'rok':     rok,
        'usg':     usg,
        'mri':     mri,
        'razem':   razem,
        'pct_mri': pct_mri,
        'total_m': total_m,
        'oczek':   oczek,
        'wpd_usg': wpd_usg,
        'wpd_mri': wpd_mri,
        'wpd_tot': wpd_tot,
        'est':     rok == 2025,
    })

print("\n" + "=" * 95)
print("  Tabela 5 – Badania obrazowe prostaty i wskaźnik pokrycia diagnostycznego (2022–2025)")
print("=" * 95)
print(f"{'Rok':<7} {'Ogół M':<9} {'Oczek.':<8} {'USG':<6} {'MRI':<6} "
      f"{'Razem':<7} {'%MRI':<7} {'WPD USG':>9} {'WPD MRI':>9} {'WPD łącznie':>11}")
print("-" * 95)
for r in rows:
    tag = '†' if r['est'] else ' '
    print(f"{r['rok']}{tag:<6} {r['total_m']:<9,} {r['oczek']:<8.1f} "
          f"{r['usg']:<6} {r['mri']:<6} {r['razem']:<7} "
          f"{r['pct_mri']:.1f}%  "
          f"{r['wpd_usg']:>8.0f}% {r['wpd_mri']:>8.0f}% {r['wpd_tot']:>10.0f}%")
print("-" * 95)
print(f"  † M45+ i oczekiwane przypadki – ekstrapolacja liniowa (dane GUS do 2024)")
print(f"\n  Wsp. surowy zachorowalności (stały): {CRUDE_RATE*100_000:.1f}/100 tys. (80 zachorowań / ogół mężczyzn, KRN/GUS 2023)")
print(f"  Trend ogółu mężczyzn (regresja liniowa 2020–2024): {slope_tot[0]:+.0f} os./rok")

# ═══════════════════════════════════════════════════════════
# 4. TABELA GRAFICZNA
# ═══════════════════════════════════════════════════════════

BLUE   = '#1F4E79'
DBLUE  = '#2E75B6'
ORANGE = '#C55A11'
LGREY  = '#F2F2F2'
HLBLUE = '#D6E9F8'
WHITE  = '#FFFFFF'
BLACK  = '#1A1A1A'

col_keys   = ['rok','total_m','oczek','usg','mri','razem','pct_mri','wpd_usg','wpd_mri','wpd_tot']
col_labels = ['Rok', 'Ogół\nmężczyzn\n(GUS)', 'Oczekiwane\nprzypadki\nrocznie',
              'Badania\nUSG', 'Badania\nMRI', 'Razem', '% MRI',
              'WPD\n(USG)', 'WPD\n(MRI)', 'WPD\nłącznie']
col_rel_w  = [0.07, 0.09, 0.11, 0.08, 0.08, 0.08, 0.08, 0.10, 0.10, 0.10]
HL_COLS    = {1, 2}   # M45+ i Oczekiwane – jaśniejsze tło

n_data = len(rows)
fig_w, fig_h = 14.5, 5.6
fig, ax = plt.subplots(figsize=(fig_w, fig_h))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')

fig.text(
    0.5, 0.970,
    'Tabela 5. Liczba badań obrazowych prostaty oraz wskaźnik pokrycia diagnostycznego (2022–2025)',
    ha='center', va='top', fontsize=11.0, fontweight='bold',
    color=BLACK, fontfamily='DejaVu Sans'
)

ML, MR = 0.015, 0.015
MT, MB = 0.105, 0.115
TW = 1 - ML - MR
TH = 1 - MT - MB

HEADER_H = TH / (n_data + 1) * 1.60
ROW_H    = (TH - HEADER_H) / n_data

cum_x = ML
col_x = []
for w in col_rel_w:
    col_x.append(cum_x)
    cum_x += w * TW

def cell(ax, x, y, w, h, txt, bg, fg=BLACK, bold=False, fs=8.9):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle='square,pad=0',
        linewidth=0.5, edgecolor='#AAAAAA',
        facecolor=bg, transform=ax.transAxes, clip_on=False
    ))
    ax.text(x + w/2, y + h/2, txt,
            ha='center', va='center', fontsize=fs,
            fontweight='bold' if bold else 'normal',
            color=fg, fontfamily='DejaVu Sans',
            transform=ax.transAxes, multialignment='center')

# Nagłówek
y_h = MB + TH - HEADER_H
for ci, (lbl, rw, xa) in enumerate(zip(col_labels, col_rel_w, col_x)):
    bg   = HLBLUE if ci in HL_COLS else BLUE
    fg_h = BLUE   if ci in HL_COLS else WHITE
    cell(ax, xa, y_h, rw*TW, HEADER_H, lbl, bg, fg=fg_h, bold=True, fs=8.6)

# Wiersze
for ri, row in enumerate(rows):
    y_r    = MB + TH - HEADER_H - (ri+1) * ROW_H
    base   = WHITE if ri % 2 == 0 else LGREY

    vals = {
        'rok':     str(row['rok']) + ('†' if row['est'] else ''),
        'total_m': f"{row['total_m']:,}".replace(',', '\u202f'),
        'oczek':   f"{row['oczek']:.1f}",
        'usg':     str(row['usg']),
        'mri':     str(row['mri']),
        'razem':   str(row['razem']),
        'pct_mri': f"{row['pct_mri']:.1f}%",
        'wpd_usg': f"{row['wpd_usg']:.0f}%",
        'wpd_mri': f"{row['wpd_mri']:.0f}%",
        'wpd_tot': f"{row['wpd_tot']:.0f}%",
    }

    for ci, (key, rw, xa) in enumerate(zip(col_keys, col_rel_w, col_x)):
        bg = HLBLUE if ci in HL_COLS else base
        fg = BLUE   if ci in HL_COLS else BLACK
        if key == 'pct_mri' and row['pct_mri'] >= 50:
            fg = ORANGE
        cell(ax, xa, y_r, rw*TW, ROW_H, vals[key], bg, fg=fg,
             bold=(key in ('rok','oczek','total_m')), fs=9.0)

ax.plot([ML, 1-MR], [MB+TH-HEADER_H]*2,
        color=DBLUE, linewidth=2.2, transform=ax.transAxes)
ax.add_patch(FancyBboxPatch(
    (ML, MB), TW, TH, boxstyle='square,pad=0',
    linewidth=1.8, edgecolor=DBLUE, facecolor='none',
    transform=ax.transAxes, clip_on=False
))

fig.text(
    ML+0.005, MB-0.012,
    '* Oczekiwane przypadki = wsp. surowy zachorowalności KRN 2023 (193,4/100 tys.) × ogół mężczyzn(rok) / 100 000.  '
    'Wsp. surowy obliczony jako 80 zachorowań / 41 242 mężczyzn ogółem (GUS 2023) – spójny mianownik.  '
    '† rok 2025: ogół mężczyzn – ekstrapolacja liniowa (trend 2020–2024).  '
    'WPD = wskaźnik pokrycia diagnostycznego.  Źródła: SPZZOZ Płońsk, Multi-Med, KRN 2023, BDL GUS, obliczenia własne.',
    ha='left', va='top', fontsize=7.4,
    color='#555555', fontfamily='DejaVu Sans', style='italic'
)

plt.savefig('tabela5_pokrycie_2023.png',
            dpi=200, bbox_inches='tight', facecolor='white')
plt.close()
print("\nZapisano: tabela5_pokrycie_2023.png")
