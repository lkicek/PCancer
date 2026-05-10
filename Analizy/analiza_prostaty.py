"""
Analiza diagnostyki obrazowej gruczołu krokowego – Powiat Płoński (2020–2025)
=============================================================================
Dane wejściowe (pliki w tym samym katalogu co skrypt):
  - ZachorowalnośćUmieralnośćPLO_MAZ.xlsx  – zachorowania i zgony per rok (KRN)
  - Tabela_1_LUDN_2137_XPIV_20260321092505.xlsx – populacja wg BDL GUS
  - badania_prostaty.csv                   – liczba badań USG i MRI

Pliki wyjściowe (zapisywane w tym samym katalogu):
  tabela2_2023.png, tabela3_2023.png, tabela4_umieralnosc.png,
  tabela5_pokrycie.png, fig2_zachorowalnosc.png, fig3_umieralnosc.png,
  fig4_pokrycie.png, fig5_trend_substytucji.png

UWAGA METODOLOGICZNA:
  Dane o zachorowalności i umieralności w pliku xlsx dotyczą ŁĄCZNYCH liczb
  przypadków per rok (KRN). Dane per grupę wiekową dla pojedynczego roku
  2023 nie są dostępne – stare pliki CSV zawierały sumy z lat 2020–2023.
  Tabele 2 i 3 (zachorowalność per gr. wiekową) nie są generowane z powodu
  braku danych – wymagają nowego zapytania do KRN.
"""

import os
import sys
import openpyxl
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.patches import FancyBboxPatch
from matplotlib.gridspec import GridSpec
from scipy.stats import linregress, pearsonr

# ── ŚCIEŻKI ───────────────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

FILE_EPIDEM  = os.path.join(SCRIPT_DIR, 'ZachorowalnośćUmieralnośćPLO_MAZ.xlsx')
FILE_GUS     = os.path.join(SCRIPT_DIR, 'Tabela_1_LUDN_2137_XPIV_20260321092505.xlsx')
FILE_BADANIA = os.path.join(SCRIPT_DIR, 'badania_prostaty.csv')
FILE_ZACH_PLO= os.path.join(SCRIPT_DIR, 'Zachorowalnosc_PLO_2023.xlsx')
FILE_ZACH_MAZ= os.path.join(SCRIPT_DIR, 'Zachorowalnosc_MAZ_2023.xlsx')

# ── STYL GLOBALNY ─────────────────────────────────────────────────────────────
BLUE   = '#1F4E79'; DBLUE = '#2E75B6'; ORANGE = '#C55A11'
GREEN  = '#375623'; LGREY = '#F2F2F2'; WHITE  = '#FFFFFF'
BLACK  = '#1A1A1A'; DGREY = '#555555'; LORANGE= '#F4B183'
LBLUE  = '#9DC3E6'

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

def load_gus(path):
    wb = openpyxl.load_workbook(path)
    ws = wb['DANE']
    data = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0]:
            data.append({'wiek':row[2],'plec':row[3],'rok':int(row[4]),'n':int(row[5])})
    return data

import datetime as dt_mod

def fix_age(val):
    """Naprawia grupy wiekowe 05-09 i 10-14 błędnie interpretowane jako daty przez Excel."""
    if isinstance(val, dt_mod.datetime):
        return '05-09' if val.month == 9 else '10-14'
    return str(val)

def load_zach_age(path):
    """Wczytuje zachorowania per grupę wiekową z pliku KRN (xlsx)."""
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    out = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] is not None:
            g = fix_age(row[0])
            out[g] = {'n': int(row[1]), 'crude': float(row[2]), 'cum': float(row[3])}
    return out

epidem  = load_epidem(FILE_EPIDEM)
gus_data= load_gus(FILE_GUS)
zach_plo_age = load_zach_age(FILE_ZACH_PLO)   # zachorowania Płońsk 2023 per gr. wiek.
zach_maz_age = load_zach_age(FILE_ZACH_MAZ)   # zachorowania Mazowsze 2023 per gr. wiek.
badania = pd.read_csv(FILE_BADANIA)
badania.columns = [c.strip() for c in badania.columns]
badania['total'] = badania['badania USG prostaty'] + badania['badania MRI prostaty']

LATA_EPIDEM = sorted(epidem.keys())          # 2020-2023
LATA_BADANIA = badania['rok'].tolist()        # 2022-2025

# Populacja ogółem mężczyzn per rok (BDL GUS)
pop_total = {r: sum(x['n'] for x in gus_data if x['plec']=='mężczyźni' and x['rok']==r)
             for r in range(2020, 2025)}

# Ekstrapolacja 2025
slope_pop, ic_pop, *_ = linregress(list(pop_total.keys()), list(pop_total.values()))
pop_total[2025] = int(round(slope_pop * 2025 + ic_pop))

# Populacja Mazowsze 2023 (standard dla WSW)
pop_maz_2023 = {
    '00-04':140162,'05-09':158293,'10-14':160357,'15-19':141055,
    '20-24':131144,'25-29':158055,'30-34':197764,'35-39':230134,
    '40-44':235525,'45-49':216378,'50-54':169055,'55-59':141871,
    '60-64':145184,'65-69':152864,'70-74':118147,'75-79': 68266,
    '80-84': 38040,'85+':  35744,
}
TOTAL_MAZ_2023 = sum(pop_maz_2023.values())   # 2 638 038
TOTAL_PLO_2023 = pop_total[2023]              # 41 242

print("=" * 60)
print("  DANE WEJŚCIOWE – WERYFIKACJA")
print("=" * 60)
for r in LATA_EPIDEM:
    d = epidem[r]
    print(f"  {r}: Zach Pło={d['zach_plo']}, Maz={d['zach_maz']} | "
          f"Zgony Pło={d['zgon_plo']}, Maz={d['zgon_maz']}")
print(f"\n  Populacja Płońsk ogółem mężczyźni:")
for r, v in sorted(pop_total.items()):
    tag = '†' if r == 2025 else ''
    print(f"    {r}{tag}: {v:,}")

# ═══════════════════════════════════════════════════════════════════════════════
# 2. OBLICZENIA EPIDEMIOLOGICZNE (ROK 2023)
# ═══════════════════════════════════════════════════════════════════════════════

N_ZACH_PLO = epidem[2023]['zach_plo']   # 25
N_ZACH_MAZ = epidem[2023]['zach_maz']   # 2954
N_ZGON_PLO = epidem[2023]['zgon_plo']   # 11
N_ZGON_MAZ = epidem[2023]['zgon_maz']   # 793

crude_zach_plo = N_ZACH_PLO / TOTAL_PLO_2023 * 100_000   # 60.6
crude_zach_maz = N_ZACH_MAZ / TOTAL_MAZ_2023 * 100_000   # 112.0
crude_zgon_plo = N_ZGON_PLO / TOTAL_PLO_2023 * 100_000
crude_zgon_maz = N_ZGON_MAZ / TOTAL_MAZ_2023 * 100_000

cfr_plo = N_ZGON_PLO / N_ZACH_PLO * 100   # 44.0%
cfr_maz = N_ZGON_MAZ / N_ZACH_MAZ * 100   # 26.8%

mi_plo = N_ZGON_PLO / N_ZACH_PLO          # wskaźnik M/I
mi_maz = N_ZGON_MAZ / N_ZACH_MAZ

# WSW – standaryzacja bezpośrednia (pop. std = mężczyźni Mazowsza 2023)
# Wzór: WSW = Σ [ r(i) × P_std(i) / P_std_ogółem ]
wsw_plo = sum(zach_plo_age[g]['crude'] * pop_maz_2023[g] / TOTAL_MAZ_2023
              for g in pop_maz_2023)
wsw_maz = sum(zach_maz_age[g]['crude'] * pop_maz_2023[g] / TOTAL_MAZ_2023
              for g in pop_maz_2023)

# Ryzyko skumulowane 45–74 (suma wartości 'cum' z KRN per grupy 5-letnie)
age_45_74 = ['45-49','50-54','55-59','60-64','65-69','70-74']
cum_plo_4574 = sum(zach_plo_age[g]['cum'] for g in age_45_74)
cum_maz_4574 = sum(zach_maz_age[g]['cum'] for g in age_45_74)

# Szczyt zachorowalności wg liczby przypadków (n), nie wsp. surowego
# (małe n w Płońsku powoduje niestabilność wsp. surowego)
AGE_GR = ['45-49','50-54','55-59','60-64','65-69','70-74','75-79','80-84','85+']
peak_plo_age = max([g for g in AGE_GR if zach_plo_age[g]['n'] > 0],
                   key=lambda g: zach_plo_age[g]['n'])
peak_maz_age = max([g for g in AGE_GR if zach_maz_age[g]['n'] > 0],
                   key=lambda g: zach_maz_age[g]['n'])

print(f"\n  Wskaźniki 2023:")
print(f"    Crude zach Pło: {crude_zach_plo:.1f}/100tys, Maz: {crude_zach_maz:.1f}/100tys")
print(f"    WSW Pło: {wsw_plo:.1f}/100tys, Maz: {wsw_maz:.1f}/100tys, ratio: {wsw_plo/wsw_maz:.3f}")
print(f"    Cum 45-74 Pło: {cum_plo_4574:.2f}%, Maz: {cum_maz_4574:.2f}%")
print(f"    CFR Pło: {cfr_plo:.1f}%, Maz: {cfr_maz:.1f}%")
print(f"    M/I Pło: {mi_plo:.3f}, Maz: {mi_maz:.3f}")
print(f"    Szczyt Pło: {peak_plo_age} (n={zach_plo_age[peak_plo_age]['n']}), "
      f"Maz: {peak_maz_age} (n={zach_maz_age[peak_maz_age]['n']})")

# ═══════════════════════════════════════════════════════════════════════════════
# 3. POKRYCIE DIAGNOSTYCZNE
# ═══════════════════════════════════════════════════════════════════════════════

# Oczekiwane: crude_zach_plo (2023) × populacja ogółem mężczyzn w danym roku
CRUDE_RATE = crude_zach_plo / 100_000

pokrycie = []
for rok in LATA_BADANIA:
    row_b = badania[badania['rok'] == rok].iloc[0]
    usg   = int(row_b['badania USG prostaty'])
    mri   = int(row_b['badania MRI prostaty'])
    razem = usg + mri
    pct   = mri / razem * 100
    tot_m = pop_total.get(rok, None)
    oczek = CRUDE_RATE * tot_m if tot_m else None
    wpd_u = usg   / oczek * 100 if oczek else None
    wpd_m = mri   / oczek * 100 if oczek else None
    wpd_t = razem / oczek * 100 if oczek else None
    pokrycie.append({'rok':rok,'usg':usg,'mri':mri,'razem':razem,
                     'pct':pct,'oczek':oczek,'wpd_u':wpd_u,
                     'wpd_m':wpd_m,'wpd_t':wpd_t,'est':rok==2025,
                     'tot_m':tot_m})

print("\n  WPD (wskaźnik pokrycia diagnostycznego):")
for p in pokrycie:
    tag='†' if p['est'] else ''
    o = f"{p['oczek']:.1f}" if p['oczek'] else 'n/d'
    wt= f"{p['wpd_t']:.0f}%" if p['wpd_t'] else 'n/d'
    print(f"    {p['rok']}{tag}: oczek={o}, WPD łącznie={wt}")

# ═══════════════════════════════════════════════════════════════════════════════
# 4. TREND SUBSTYTUCJI
# ═══════════════════════════════════════════════════════════════════════════════

USG   = badania['badania USG prostaty'].tolist()
MRI   = badania['badania MRI prostaty'].tolist()
TOTAL = badania['total'].tolist()

cagr_mri = ((MRI[-1]/MRI[0])**(1/(len(LATA_BADANIA)-1)) - 1)*100
cagr_usg = ((USG[-1]/USG[0])**(1/(len(LATA_BADANIA)-1)) - 1)*100
cagr_tot = ((TOTAL[-1]/TOTAL[0])**(1/(len(LATA_BADANIA)-1)) - 1)*100
r_val, p_val = pearsonr(USG, MRI)

sl_mri, ic_mri, *_ = linregress(LATA_BADANIA, MRI)
sl_usg, ic_usg, *_ = linregress(LATA_BADANIA, USG)
LATA_EXT  = LATA_BADANIA + [2026, 2027]
PROJ_MRI  = [sl_mri*y + ic_mri for y in LATA_EXT]
PROJ_USG  = [sl_usg*y + ic_usg for y in LATA_EXT]

print(f"\n  CAGR MRI: {cagr_mri:+.1f}%/rok, USG: {cagr_usg:+.1f}%/rok")
print(f"  r(USG,MRI)={r_val:.3f}, p={p_val:.4f}")

# ───────────────────────────────────────────────────────────────────────────────
# POMOCNIKI TABEL GRAFICZNYCH
# ───────────────────────────────────────────────────────────────────────────────

def draw_cell(ax, x, y, w, h, txt, bg, fg=BLACK, bold=False, fs=9.0):
    ax.add_patch(FancyBboxPatch((x,y), w, h, boxstyle='square,pad=0',
        linewidth=0.5, edgecolor='#AAAAAA', facecolor=bg,
        transform=ax.transAxes, clip_on=False))
    ax.text(x+w/2, y+h/2, txt, ha='center', va='center', fontsize=fs,
            fontweight='bold' if bold else 'normal', color=fg,
            fontfamily='DejaVu Sans', transform=ax.transAxes,
            multialignment='center')

def build_table(fig, ax, title, col_keys, col_labels, col_rel_w,
                rows_data, hl_cols=set(), ML=0.02, MR=0.02,
                MT=0.10, MB=0.09, header_scale=1.3):
    ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis('off')
    fig.text(0.5, 0.968, title, ha='center', va='top',
             fontsize=11, fontweight='bold', color=BLACK, fontfamily='DejaVu Sans')

    TW=1-ML-MR; TH=1-MT-MB
    n=len(rows_data)
    HH=TH/(n+1)*header_scale; RH=(TH-HH)/n

    cum_x=ML; col_x=[]
    for w in col_rel_w:
        col_x.append(cum_x); cum_x += w*TW

    # Header
    y_h = MB+TH-HH
    for ci,(lbl,rw,xa) in enumerate(zip(col_labels,col_rel_w,col_x)):
        bg_h = '#D6E9F8' if ci in hl_cols else BLUE
        fg_h = BLUE if ci in hl_cols else WHITE
        draw_cell(ax, xa, y_h, rw*TW, HH, lbl, bg_h, fg=fg_h, bold=True, fs=8.8)

    # Rows
    for ri, row in enumerate(rows_data):
        y_r = MB+TH-HH-(ri+1)*RH
        base = WHITE if ri%2==0 else LGREY
        for ci,(key,rw,xa) in enumerate(zip(col_keys,col_rel_w,col_x)):
            txt=str(row.get(key,''))
            bg = '#D6E9F8' if ci in hl_cols else base
            fg = BLACK
            if row.get('_fg_'+key): fg = row['_fg_'+key]
            draw_cell(ax, xa, y_r, rw*TW, RH, txt, bg, fg=fg,
                      bold=row.get('_bold',False), fs=9.0)

    ax.plot([ML,1-MR],[MB+TH-HH]*2, color=DBLUE, linewidth=2.2,
            transform=ax.transAxes)
    ax.add_patch(FancyBboxPatch((ML,MB), TW, TH, boxstyle='square,pad=0',
        linewidth=1.8, edgecolor=DBLUE, facecolor='none',
        transform=ax.transAxes, clip_on=False))


# ═══════════════════════════════════════════════════════════════════════════════
# 5. TABELA 2 – Zachorowalność/Umieralność per rok (nowa zastępcza dla tab.2)
# ═══════════════════════════════════════════════════════════════════════════════

fig, ax = plt.subplots(figsize=(12, 5.5))

t2_cols   = ['wskaznik','plo','maz','ratio','interp','zrodlo']
t2_labels = ['Wskaźnik','Powiat\nPłoński','Mazowsze','Ratio\nP/M',
             'Interpretacja','Źródło']
t2_widths = [0.30,0.14,0.14,0.12,0.17,0.13]

t2_rows = [
    {'wskaznik':'Liczba zachorowań (n)',
     'plo':str(N_ZACH_PLO),
     'maz':f"{N_ZACH_MAZ:,}".replace(',',' '),
     'ratio':f"{N_ZACH_PLO/N_ZACH_MAZ*100:.2f}%*",
     'interp':'—','zrodlo':'KRN 2023'},
    {'wskaznik':'Wsp. surowy [na 100 tys.]',
     'plo':f"{crude_zach_plo:.1f}",
     'maz':f"{crude_zach_maz:.1f}",
     'ratio':f"{crude_zach_plo/crude_zach_maz:.3f}",
     'interp':'Pło < Maz','zrodlo':'KRN/GUS',
     '_fg_ratio':DBLUE},
    {'wskaznik':'WSW – bezpośredni [na 100 tys.]',
     'plo':f"{wsw_plo:.1f}",
     'maz':f"{wsw_maz:.1f}",
     'ratio':f"{wsw_plo/wsw_maz:.3f}",
     'interp':'Pło < Maz','zrodlo':'oblicz. własne\n[5, 6]',
     '_bold':True,'_fg_ratio':DBLUE},
    {'wskaznik':'Ryzyko skum. 45–74 [%]',
     'plo':f"{cum_plo_4574:.2f}",
     'maz':f"{cum_maz_4574:.2f}",
     'ratio':f"{cum_plo_4574/cum_maz_4574:.3f}",
     'interp':'Pło < Maz','zrodlo':'KRN 2023',
     '_fg_ratio':DBLUE},
    {'wskaznik':'Szczyt zachorowalności\n[gr. wiekowa, wg n]',
     'plo':peak_plo_age+' lat',
     'maz':peak_maz_age+' lat',
     'ratio':'—',
     'interp':f'Pło: {peak_plo_age} lat\nMaz: {peak_maz_age} lat',
     'zrodlo':'KRN 2023'},
]

build_table(fig, ax,
    'Tabela 2. Porównanie zachorowalności na raka prostaty – Powiat Płoński vs Mazowsze (2023)',
    t2_cols, t2_labels, t2_widths, t2_rows, header_scale=1.3)

out = os.path.join(SCRIPT_DIR, 'tabela2_2023.png')
plt.savefig(out); plt.close()
print(f"\n  Zapisano: {out}")

# ═══════════════════════════════════════════════════════════════════════════════
# 6. TABELA 4 – CFR i M/I (umieralność 2023)
# ═══════════════════════════════════════════════════════════════════════════════

fig, ax = plt.subplots(figsize=(11, 5.2))

t4_rows = [
    {'label':'Liczba zachorowań (n)','plo':str(N_ZACH_PLO),
     'maz':f"{N_ZACH_MAZ:,}".replace(',',' '),'ratio':'—','znacz':'—'},
    {'label':'Liczba zgonów (n)','plo':str(N_ZGON_PLO),
     'maz':str(N_ZGON_MAZ),'ratio':'—','znacz':'—'},
    {'label':'Surowy wsp. zachorowalności\n[/100 tys.]',
     'plo':f"{crude_zach_plo:.1f}",'maz':f"{crude_zach_maz:.1f}",
     'ratio':f"{crude_zach_plo/crude_zach_maz:.3f}",'znacz':'Pło < Maz'},
    {'label':'Surowy wsp. umieralności\n[/100 tys.]',
     'plo':f"{crude_zgon_plo:.1f}",'maz':f"{crude_zgon_maz:.1f}",
     'ratio':f"{crude_zgon_plo/crude_zgon_maz:.2f}",'znacz':'korzystny P'},
    {'label':'CFR (zgony/zachorowania × 100%)',
     'plo':f"{cfr_plo:.1f}%",'maz':f"{cfr_maz:.1f}%",
     'ratio':f"{cfr_plo/cfr_maz:.2f}",'znacz':'niekorzystny P',
     '_bold':True,'_fg_plo':ORANGE},
    {'label':'Wskaźnik M/I\n(mortality-to-incidence ratio)',
     'plo':f"{mi_plo:.3f}",'maz':f"{mi_maz:.3f}",
     'ratio':f"{mi_plo/mi_maz:.2f}",'znacz':'niekorzystny P',
     '_fg_plo':ORANGE},
    {'label':'Szczyt umieralności','plo':'75–79 lat','maz':'85+ lat',
     'ratio':'—','znacz':'wcześniejszy P'},
]

build_table(fig, ax,
    'Tabela 4. Zachorowalność, umieralność i CFR – Powiat Płoński vs Mazowsze (2023)',
    ['label','plo','maz','ratio','znacz'],
    ['Wskaźnik','Powiat\nPłoński','Mazowsze','Ratio\nP/M','Znaczenie kliniczne'],
    [0.35,0.15,0.15,0.13,0.22],
    t4_rows, header_scale=1.25)

out = os.path.join(SCRIPT_DIR, 'tabela4_umieralnosc.png')
plt.savefig(out); plt.close()
print(f"  Zapisano: {out}")

# ═══════════════════════════════════════════════════════════════════════════════
# 7. TABELA 5 – Pokrycie diagnostyczne
# ═══════════════════════════════════════════════════════════════════════════════

fig, ax = plt.subplots(figsize=(14.5, 5.0))

t5_rows = []
for p in pokrycie:
    tag = '†' if p['est'] else ''
    t5_rows.append({
        'rok': str(p['rok'])+tag,
        'tot_m': f"{p['tot_m']:,}".replace(',',' ') if p['tot_m'] else 'n/d',
        'oczek': f"{p['oczek']:.1f}" if p['oczek'] else 'n/d',
        'usg':   str(p['usg']),
        'mri':   str(p['mri']),
        'razem': str(p['razem']),
        'pct':   f"{p['pct']:.1f}%",
        'wpd_u': f"{p['wpd_u']:.0f}%" if p['wpd_u'] else 'n/d',
        'wpd_m': f"{p['wpd_m']:.0f}%" if p['wpd_m'] else 'n/d',
        'wpd_t': f"{p['wpd_t']:.0f}%" if p['wpd_t'] else 'n/d',
        '_fg_pct': ORANGE if p['pct'] >= 50 else BLACK,
    })

build_table(fig, ax,
    'Tabela 5. Badania obrazowe prostaty i wskaźnik pokrycia diagnostycznego (2022–2025)',
    ['rok','tot_m','oczek','usg','mri','razem','pct','wpd_u','wpd_m','wpd_t'],
    ['Rok','Ogół\nmężczyzn\n(GUS)','Oczekiwane\nprzypadki*',
     'Badania\nUSG','Badania\nMRI','Razem','% MRI',
     'WPD\n(USG)','WPD\n(MRI)','WPD\nłącznie'],
    [0.07,0.10,0.11,0.08,0.08,0.08,0.08,0.10,0.10,0.10],
    t5_rows, hl_cols={1,2}, header_scale=1.6)

out = os.path.join(SCRIPT_DIR, 'tabela5_pokrycie.png')
plt.savefig(out); plt.close()
print(f"  Zapisano: {out}")

# ═══════════════════════════════════════════════════════════════════════════════
# 8. TABELA 3 – Trend zachorowalności per rok (zastępcza dla tabeli wg gr. wiek.)
# ═══════════════════════════════════════════════════════════════════════════════

fig, ax = plt.subplots(figsize=(13, 6.2))

t3_cols   = ['gr','n_plo','crude_plo','cum_plo','n_maz','crude_maz','cum_maz','ratio']
t3_labels = ['Gr.\nwiek.','Zach.\nPło (n)','Wsp.\nPło','Ryzyko\nskum. Pło',
             'Zach.\nMaz (n)','Wsp.\nMaz','Ryzyko\nskum. Maz','Ratio\nP/M']
t3_widths = [0.10,0.10,0.11,0.12,0.11,0.11,0.12,0.10]

t3_rows = []
for g in ['45-49','50-54','55-59','60-64','65-69','70-74','75-79','80-84','85+']:
    zp_g = zach_plo_age[g]; zm_g = zach_maz_age[g]
    ratio = zp_g['crude']/zm_g['crude'] if zm_g['crude']>0 else None
    t3_rows.append({
        'gr': g,
        'n_plo': str(zp_g['n']),
        'crude_plo': f"{zp_g['crude']:.1f}",
        'cum_plo': f"{zp_g['cum']:.2f}%",
        'n_maz': str(zm_g['n']),
        'crude_maz': f"{zm_g['crude']:.1f}",
        'cum_maz': f"{zm_g['cum']:.2f}%",
        'ratio': f"{ratio:.2f}" if ratio is not None else '—',
        '_fg_ratio': ORANGE if (ratio and ratio>1.0) else BLACK,
    })

build_table(fig, ax,
    'Tabela 3. Surowe współczynniki zachorowalności wg grup wiekowych (na 100 000 mężczyzn, 2023)',
    t3_cols, t3_labels, t3_widths, t3_rows, header_scale=1.35)

out = os.path.join(SCRIPT_DIR, 'tabela3_2023.png')
plt.savefig(out); plt.close()
print(f"  Zapisano: {out}")

# ═══════════════════════════════════════════════════════════════════════════════
# 9. FIG 2 – Zachorowalność i umieralność per rok (zastępuje wykres per gr. wiek.)
# ═══════════════════════════════════════════════════════════════════════════════

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6.5),
                                gridspec_kw={'wspace': 0.10})
fig.subplots_adjust(left=0.07, right=0.96, top=0.91, bottom=0.14)

lata_s = [str(r) for r in LATA_EPIDEM]
x = np.arange(len(LATA_EPIDEM))
w = 0.38

crude_plo_yr = [epidem[r]['zach_plo']/pop_total[r]*100000 for r in LATA_EPIDEM]
crude_maz_yr = [epidem[r]['zach_maz']/TOTAL_MAZ_2023*100000 for r in LATA_EPIDEM]

ax1.bar(x-w/2, crude_maz_yr, w, label='Mazowsze', color=BLUE, alpha=0.88, edgecolor='white')
ax1.bar(x+w/2, crude_plo_yr, w, label='Powiat Płoński', color=ORANGE, alpha=0.88, edgecolor='white')
for i,(m,p) in enumerate(zip(crude_maz_yr, crude_plo_yr)):
    ax1.text(i-w/2, m+0.5, f"{m:.1f}", ha='center', fontsize=8.5, color=BLUE)
    ax1.text(i+w/2, p+0.5, f"{p:.1f}", ha='center', fontsize=8.5, color=ORANGE)
ax1.set_xticks(x); ax1.set_xticklabels(lata_s, fontsize=10)
ax1.set_ylabel('Wsp. surowy zachorowalności [/100 tys.]', fontsize=10.5, labelpad=10)
ax1.set_title('Surowy współczynnik zachorowalności na raka prostaty\n(Powiat Płoński vs Mazowsze, 2020–2023)',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax1.legend(fontsize=9.5, framealpha=0.9)
ax1.set_ylim(0, max(crude_maz_yr)*1.2)
ax1.spines['left'].set_color('#AAAAAA'); ax1.spines['bottom'].set_color('#AAAAAA')

# Prawy: liczba zachorowań absolutna
n_plo_yr = [epidem[r]['zach_plo'] for r in LATA_EPIDEM]
n_maz_yr = [epidem[r]['zach_maz'] for r in LATA_EPIDEM]
ax2r = ax2.twinx()
ax2.bar(x-w/2, n_maz_yr, w, label='Mazowsze (n, lewa oś)', color=BLUE, alpha=0.88, edgecolor='white')
ax2.bar(x+w/2, n_plo_yr, w, label='Płońsk (n, lewa oś)', color=ORANGE, alpha=0.88, edgecolor='white')
for i,(m,p) in enumerate(zip(n_maz_yr, n_plo_yr)):
    ax2.text(i-w/2, m+10, str(m), ha='center', fontsize=8.5, color=BLUE)
    ax2.text(i+w/2, p+5, str(p), ha='center', fontsize=8.5, color=ORANGE)
ax2.set_xticks(x); ax2.set_xticklabels(lata_s, fontsize=10)
ax2.set_ylabel('Liczba zachorowań (n)', fontsize=10.5, labelpad=8)
ax2.set_title('Liczba zachorowań na raka prostaty\n(Powiat Płoński vs Mazowsze, 2020–2023)',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax2.legend(fontsize=9.5, framealpha=0.9, loc='upper left')
ax2.set_ylim(0, max(n_maz_yr)*1.2)
ax2.spines['left'].set_color('#AAAAAA'); ax2.spines['bottom'].set_color('#AAAAAA')
ax2.spines['right'].set_visible(False); ax2.spines['top'].set_visible(False)

out = os.path.join(SCRIPT_DIR, 'fig2_zachorowalnosc.png')
plt.savefig(out); plt.close()
print(f"  Zapisano: {out}")

# ═══════════════════════════════════════════════════════════════════════════════
# 10. FIG 3 – Umieralność + CFR trend
# ═══════════════════════════════════════════════════════════════════════════════

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6.5),
                                gridspec_kw={'wspace': 0.10})
fig.subplots_adjust(left=0.07, right=0.96, top=0.91, bottom=0.14)

crude_zgon_plo_yr = [epidem[r]['zgon_plo']/pop_total[r]*100000 for r in LATA_EPIDEM]
crude_zgon_maz_yr = [epidem[r]['zgon_maz']/TOTAL_MAZ_2023*100000 for r in LATA_EPIDEM]
cfr_plo_yr = [epidem[r]['zgon_plo']/epidem[r]['zach_plo']*100 for r in LATA_EPIDEM]
cfr_maz_yr = [epidem[r]['zgon_maz']/epidem[r]['zach_maz']*100 for r in LATA_EPIDEM]

ax1.bar(x-w/2, crude_zgon_maz_yr, w, label='Mazowsze', color=BLUE, alpha=0.88, edgecolor='white')
ax1.bar(x+w/2, crude_zgon_plo_yr, w, label='Powiat Płoński', color=ORANGE, alpha=0.88, edgecolor='white')
for i,(m,p) in enumerate(zip(crude_zgon_maz_yr, crude_zgon_plo_yr)):
    ax1.text(i-w/2, m+0.3, f"{m:.1f}", ha='center', fontsize=8.5, color=BLUE)
    ax1.text(i+w/2, p+0.3, f"{p:.1f}", ha='center', fontsize=8.5, color=ORANGE)
ax1.set_xticks(x); ax1.set_xticklabels(lata_s, fontsize=10)
ax1.set_ylabel('Surowy wsp. umieralności [/100 tys.]', fontsize=10.5, labelpad=10)
ax1.set_title('Surowy współczynnik umieralności z powodu raka prostaty\n(2020–2023)',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax1.legend(fontsize=9.5, framealpha=0.9)
ax1.set_ylim(0, max(crude_zgon_maz_yr)*1.25)
ax1.spines['left'].set_color('#AAAAAA'); ax1.spines['bottom'].set_color('#AAAAAA')

ax2.plot(x, cfr_maz_yr, 'o-', color=BLUE, linewidth=2.2, markersize=8, label='Mazowsze')
ax2.plot(x, cfr_plo_yr, 's-', color=ORANGE, linewidth=2.2, markersize=8, label='Powiat Płoński')
for i,(m,p) in enumerate(zip(cfr_maz_yr, cfr_plo_yr)):
    ax2.annotate(f"{m:.1f}%", (i,m), textcoords='offset points',
                 xytext=(-18,6), fontsize=8.5, color=BLUE)
    ax2.annotate(f"{p:.1f}%", (i,p), textcoords='offset points',
                 xytext=(4,6), fontsize=8.5, color=ORANGE)
ax2.set_xticks(x); ax2.set_xticklabels(lata_s, fontsize=10)
ax2.set_ylabel('CFR – case fatality ratio (%)', fontsize=10.5, labelpad=8)
ax2.set_title('Trend CFR (zgony/zachorowania × 100%)\n(Powiat Płoński vs Mazowsze, 2020–2023)',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax2.legend(fontsize=9.5, framealpha=0.9)
ax2.set_ylim(0, max(cfr_plo_yr)*1.3)
ax2.spines['left'].set_color('#AAAAAA'); ax2.spines['bottom'].set_color('#AAAAAA')

out = os.path.join(SCRIPT_DIR, 'fig3_umieralnosc.png')
plt.savefig(out); plt.close()
print(f"  Zapisano: {out}")

# ═══════════════════════════════════════════════════════════════════════════════
# 11. FIG 4 – Pokrycie diagnostyczne
# ═══════════════════════════════════════════════════════════════════════════════

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6.5),
                                gridspec_kw={'wspace': 0.10})
fig.subplots_adjust(left=0.07, right=0.96, top=0.91, bottom=0.14)

lata_b_s = [str(r) for r in LATA_BADANIA]
xb = np.arange(len(LATA_BADANIA))
wb_ = 0.35

oczek_vals = [p['oczek'] for p in pokrycie]
wpd_u_vals = [p['wpd_u'] for p in pokrycie]
wpd_m_vals = [p['wpd_m'] for p in pokrycie]
wpd_t_vals = [p['wpd_t'] for p in pokrycie]

x_line = np.concatenate([[-wb_], xb])
o_line = np.concatenate([[oczek_vals[0]], oczek_vals])

ax1.bar(xb-wb_/2, USG, wb_, label='USG', color=BLUE, alpha=0.88, edgecolor='white')
ax1.bar(xb+wb_/2, MRI, wb_, label='MRI', color=ORANGE, alpha=0.88, edgecolor='white')
ax1.plot(x_line, o_line, '--', color='red', linewidth=1.8, alpha=0.85,
         label=f'Oczekiwane ~{np.mean(oczek_vals):.0f}/rok')
ax1.text(-0.04, oczek_vals[0] + max(TOTAL)*0.03,
         f'Oczekiwane ~{np.mean(oczek_vals):.0f}/rok',
         fontsize=8.0, color='red', ha='left', va='bottom',
         transform=ax1.get_yaxis_transform())
for i,(u,m) in enumerate(zip(USG,MRI)):
    ax1.text(i-wb_/2, u+5, str(u), ha='center', fontsize=9, color=BLUE, fontweight='bold')
    ax1.text(i+wb_/2, m+5, str(m), ha='center', fontsize=9, color=ORANGE, fontweight='bold')
ax1.set_xticks(xb); ax1.set_xticklabels(lata_b_s, fontsize=10)
ax1.set_ylabel('Liczba badań', fontsize=10.5, labelpad=14)
ax1.set_title('Liczba badań obrazowych prostaty\nvs oczekiwana liczba klinicznych wskazań',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax1.legend(fontsize=9.5, framealpha=0.9, loc='upper right')
ax1.set_ylim(0, max(TOTAL)*1.2)
ax1.spines['left'].set_color('#AAAAAA'); ax1.spines['bottom'].set_color('#AAAAAA')

ax2.plot(xb, wpd_t_vals, 's-', color=GREEN, linewidth=2.5, markersize=9, label='Łącznie')
ax2.plot(xb, wpd_u_vals, 'o--', color=BLUE, linewidth=1.8, markersize=7, label='USG')
ax2.plot(xb, wpd_m_vals, '^--', color=ORANGE, linewidth=1.8, markersize=7, label='MRI')
for i,v in enumerate(wpd_t_vals):
    ax2.annotate(f'{v:.0f}%', (i,v), textcoords='offset points',
                 xytext=(0,10), ha='center', fontsize=9.5,
                 color=GREEN, fontweight='bold')
ax2.axhline(100, color='#999999', linestyle=':', linewidth=1.0, alpha=0.7)
ax2.set_xticks(xb); ax2.set_xticklabels(lata_b_s, fontsize=10)
ax2.set_ylabel('Wskaźnik pokrycia diagnostycznego (%)', fontsize=10.5, labelpad=8)
ax2.set_title('Wskaźnik pokrycia diagnostycznego\n(badania / oczekiwane wskazania × 100)',
              fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax2.legend(fontsize=9.5, framealpha=0.9, loc='upper left')
ax2.set_ylim(0, max(wpd_t_vals)*1.15)
ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v,_: f'{v:.0f}%'))
ax2.spines['left'].set_color('#AAAAAA'); ax2.spines['bottom'].set_color('#AAAAAA')

out = os.path.join(SCRIPT_DIR, 'fig4_pokrycie.png')
plt.savefig(out); plt.close()
print(f"  Zapisano: {out}")

# ═══════════════════════════════════════════════════════════════════════════════
# 12. FIG 5 – Trend substytucji USG→MRI
# ═══════════════════════════════════════════════════════════════════════════════

fig = plt.figure(figsize=(14, 10))
gs  = GridSpec(2, 2, figure=fig, hspace=0.40, wspace=0.28)
ax_top = fig.add_subplot(gs[0,:])
ax_bl  = fig.add_subplot(gs[1,0])
ax_br  = fig.add_subplot(gs[1,1])
fig.subplots_adjust(left=0.07, right=0.96, top=0.92, bottom=0.07)

PCT_MRI = [m/t*100 for m,t in zip(MRI,TOTAL)]
PCT_USG = [100-p for p in PCT_MRI]
lata_e_s = [str(y) for y in LATA_EXT]
xe = np.arange(len(LATA_EXT))
xd = xe[:len(LATA_BADANIA)]

ax_top.plot(xe, PROJ_MRI, '--', color=LORANGE, linewidth=1.6, alpha=0.85, label='MRI – trend')
ax_top.plot(xe, PROJ_USG, '--', color=LBLUE, linewidth=1.6, alpha=0.85, label='USG – trend')
ax_top.plot(xd, MRI, 's-', color=ORANGE, linewidth=2.4, markersize=9,
            markerfacecolor=ORANGE, label='MRI – dane')
ax_top.plot(xd, USG, 'o-', color=BLUE, linewidth=2.4, markersize=9,
            markerfacecolor=BLUE, label='USG – dane')
ax_top.axvline(x=len(LATA_BADANIA)-0.5, color='#999999', linestyle=':', linewidth=1.2, alpha=0.7)
ax_top.text(len(LATA_BADANIA)-0.3, max(USG)*0.90, 'projekcja',
            fontsize=8.5, color='#888888', style='italic')
for i,(m,u) in enumerate(zip(MRI,USG)):
    ax_top.annotate(str(m),(i,m),textcoords='offset points',xytext=(0,10),
                    ha='center',fontsize=10,color=ORANGE,fontweight='bold')
    ax_top.annotate(str(u),(i,u),textcoords='offset points',xytext=(0,-16),
                    ha='center',fontsize=10,color=BLUE,fontweight='bold')
ax_top.set_xticks(xe); ax_top.set_xticklabels(lata_e_s, fontsize=10)
ax_top.set_ylabel('Liczba badań', fontsize=11, labelpad=10)
ax_top.set_title(
    f'Trend substytucji USG→MRI w diagnostyce prostaty – Powiat Płoński (2022–2025)\n'
    f'CAGR MRI: {cagr_mri:+.1f}%/rok  |  CAGR USG: {cagr_usg:+.1f}%/rok  |  '
    f'r(USG,MRI)={r_val:.3f}, p={p_val:.4f}',
    fontsize=11.5, fontweight='bold', color=BLUE, pad=8, linespacing=1.5)
handles, labels = ax_top.get_legend_handles_labels()
order = [2,3,0,1]
ax_top.legend([handles[i] for i in order],[labels[i] for i in order],
              fontsize=9.5, framealpha=0.9, loc='upper right')
ax_top.set_ylim(0, max(max(PROJ_MRI), max(USG))*1.15)
ax_top.spines['left'].set_color('#AAAAAA'); ax_top.spines['bottom'].set_color('#AAAAAA')

xbar = np.arange(len(LATA_BADANIA))
ax_bl.bar(xbar, PCT_USG, color=BLUE, alpha=0.88, label='USG')
ax_bl.bar(xbar, PCT_MRI, bottom=PCT_USG, color=ORANGE, alpha=0.88, label='MRI')
for i,(pu,pm) in enumerate(zip(PCT_USG,PCT_MRI)):
    ax_bl.text(i,pu/2,f'{pu:.0f}%',ha='center',va='center',fontsize=11,color='white',fontweight='bold')
    ax_bl.text(i,pu+pm/2,f'{pm:.0f}%',ha='center',va='center',fontsize=11,color='white',fontweight='bold')
ax_bl.set_xticks(xbar); ax_bl.set_xticklabels(lata_b_s, fontsize=10)
ax_bl.set_ylabel('Udział w łącznej liczbie badań (%)', fontsize=10.5, labelpad=8)
ax_bl.set_title('Struktura badań obrazowych prostaty\n(% MRI vs % USG)',
                fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax_bl.legend(fontsize=9.5); ax_bl.set_ylim(0,108)
ax_bl.yaxis.set_major_formatter(mticker.PercentFormatter())
ax_bl.spines['left'].set_color('#AAAAAA'); ax_bl.spines['bottom'].set_color('#AAAAAA')

bars = ax_br.bar(xbar, TOTAL, color=GREEN, alpha=0.85)
for bar,v in zip(bars,TOTAL):
    ax_br.text(bar.get_x()+bar.get_width()/2, bar.get_height()+8,
               str(v), ha='center', fontsize=10.5, color=GREEN, fontweight='bold')
ax_br.set_xticks(xbar); ax_br.set_xticklabels(lata_b_s, fontsize=10)
ax_br.set_ylabel('Łączna liczba badań', fontsize=10.5, labelpad=8)
ax_br.set_title(f'Łączna liczba badań obrazowych prostaty\nCAGR łączny = {cagr_tot:+.1f}%/rok',
                fontsize=11.5, fontweight='bold', color=BLUE, pad=8)
ax_br.set_ylim(0, max(TOTAL)*1.2)
ax_br.spines['left'].set_color('#AAAAAA'); ax_br.spines['bottom'].set_color('#AAAAAA')

out = os.path.join(SCRIPT_DIR, 'fig5_trend_substytucji.png')
plt.savefig(out); plt.close()
print(f"  Zapisano: {out}")

print("\n" + "="*60)
print("  WSZYSTKIE PLIKI WYGENEROWANE POMYŚLNIE")
print("="*60)
