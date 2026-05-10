"""
=============================================================================
Analiza umieralności na raka gruczołu krokowego – Powiat Płoński 2019–2023
Standaryzowany iloraz zgonów (SMR) z 95% przedziałami ufności

Metodologia: standaryzacja pośrednia (indirect standardization)
Populacja referencyjna: mężczyźni województwa mazowieckiego (dane BDL GUS)
Dane zachorowalności: Krajowy Rejestr Nowotworów (KRN)
Dane demograficzne: Bank Danych Lokalnych GUS

Wymagane pliki wejściowe (w tym samym katalogu co skrypt):
  - LUDN_Mazowsze.xlsx   (populacja Mazowsza wg grup wiekowych, BDL GUS)
  - zgonyMazowsze.csv    (zgony na raka prostaty wg grup wiekowych, KRN)
  - zgonyPlonsk.csv      (zgony na raka prostaty wg grup wiekowych, KRN)

Pliki wyjściowe:
  - tabele_umieralnosc_SMR.xlsx  (arkusze z wynikami)
  - rysunek_A_dekompozycja_zgony.png
  - rysunek_B_tabela_SMR.png
  - rysunek_C_SMR_trend.png
  - rysunek_D_populacja_mazowsze.png
=============================================================================
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.stats import chi2

# ── Ścieżki do plików ─────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def path(fname):
    return os.path.join(SCRIPT_DIR, fname)

# ── Sprawdź czy pliki wejściowe istnieją ──────────────────────────────────────
required = ['LUDN_Mazowsze.xlsx', 'zgonyMazowsze.csv', 'zgonyPlonsk.csv']
missing = [f for f in required if not os.path.exists(path(f))]
if missing:
    print(f"BŁĄD – brakujące pliki wejściowe: {missing}")
    print(f"Umieść je w katalogu: {SCRIPT_DIR}")
    sys.exit(1)

# =============================================================================
# 1. WCZYTANIE DANYCH
# =============================================================================

# Populacja Mazowsza – BDL GUS
df_maz_pop = pd.read_excel(path('LUDN_Mazowsze.xlsx'), sheet_name='DANE', header=0)
df_maz_pop.columns = ['Kod','Nazwa','Wiek','Plec','Rok','Wartosc','Jednostka','Atrybut']
df_maz_pop['Rok'] = df_maz_pop['Rok'].astype(int)

WIEK_MAP = {
    '45-49':'45–49', '50-54':'50–54', '55-59':'55–59',
    '60-64':'60–64', '65-69':'65–69', '70-74':'70–74',
    '75-79':'75–79', '80-84':'80–84', '85 i więcej':'85+',
}
df_maz_pop['gr'] = df_maz_pop['Wiek'].map(WIEK_MAP)
df_maz_pop = df_maz_pop.dropna(subset=['gr'])

# Zgony Mazowsze – KRN
df_zgony_maz = pd.read_csv(path('zgonyMazowsze.csv'))
df_zgony_maz.columns = ['Rok','00-04','05-09','10-14','15-19','20-24','25-29',
                         '30-34','35-39','40-44','45-49','50-54','55-59',
                         '60-64','65-69','70-74','75-79','80-84','85+']

# Zgony Płońsk – KRN
df_zgony_plo = pd.read_csv(path('zgonyPlonsk.csv'))
df_zgony_plo.columns = df_zgony_maz.columns

# =============================================================================
# 2. STAŁE I STRUKTURY DANYCH
# =============================================================================

AGE_GROUPS = ['45–49','50–54','55–59','60–64','65–69','70–74','75–79','80–84','85+']
CSV_COLS   = ['45-49','50-54','55-59','60-64','65-69','70-74','75-79','80-84','85+']
YEARS      = [2019, 2020, 2021, 2022, 2023]

# Osobolata Płońsk 2019–2023 – BDL GUS (zsumowane lata, te same co w analizie SIR)
OSOBOLATA_PLO = {
    '45–49': 15549, '50–54': 13580, '55–59': 13237,
    '60–64': 14417, '65–69': 13072, '70–74':  9132,
    '75–79':  4577, '80–84':  2929, '85+':    2325,
}

# =============================================================================
# 3. OBLICZENIA PODSTAWOWE
# =============================================================================

# Osobolata Mazowsze (suma 5 lat dla każdej grupy)
osobolata_maz = {}
for ag, col in zip(AGE_GROUPS, CSV_COLS):
    osobolata_maz[ag] = int(df_maz_pop[df_maz_pop['gr'] == ag]['Wartosc'].sum())

# Zgony Mazowsze per grupę (suma 2019–2023)
zgony_maz_5yr = {}
for ag, col in zip(AGE_GROUPS, CSV_COLS):
    zgony_maz_5yr[ag] = int(df_zgony_maz[col].sum())

# Współczynniki umieralności Mazowsze (na 100 000 osobolat)
wsp_maz = {ag: zgony_maz_5yr[ag] / osobolata_maz[ag] * 100_000 for ag in AGE_GROUPS}

# Oczekiwane zgony Płońsk  E_i = wsp_maz_i × osobolata_plo_i / 100 000
oczekiwane = {ag: wsp_maz[ag] * OSOBOLATA_PLO[ag] / 100_000 for ag in AGE_GROUPS}
E_TOTAL  = sum(oczekiwane.values())
E_ROCZNE = E_TOTAL / 5

# Obserwowane zgony Płońsk – per rok i łącznie
obs_per_year = {}
for y in YEARS:
    row = df_zgony_plo[df_zgony_plo['Rok'] == y].iloc[0]
    obs_per_year[y] = int(sum(row[col] for col in CSV_COLS))
O_TOTAL = sum(obs_per_year.values())

# Obserwowane zgony Płońsk per grupę wiekową (suma 2019–2023)
obs_per_age = {}
for ag, col in zip(AGE_GROUPS, CSV_COLS):
    obs_per_age[ag] = int(df_zgony_plo[col].sum())

# =============================================================================
# 4. SMR Z 95% CI (dokładna metoda chi², Breslow & Day 1987)
# =============================================================================

def smr_ci(O, E, alpha=0.05):
    """Zwraca (SMR, CI_dolny, CI_górny) metodą dokładną chi²."""
    smr = O / E
    ci_l = chi2.ppf(alpha/2,     2*O)     / (2*E) if O > 0 else 0.0
    ci_h = chi2.ppf(1-alpha/2,   2*(O+1)) / (2*E)
    return smr, ci_l, ci_h

# SMR per rok (E roczne)
smr_data = []
for y in YEARS:
    smr, ci_l, ci_h = smr_ci(obs_per_year[y], E_ROCZNE)
    smr_data.append({'Rok': y, 'O': obs_per_year[y],
                     'E': E_ROCZNE, 'SMR': smr, 'CI_low': ci_l, 'CI_high': ci_h})

# SMR sumaryczny (5 lat)
SMR_TOT, CI_TOT_L, CI_TOT_H = smr_ci(O_TOTAL, E_TOTAL)

# =============================================================================
# 5. RYSUNKI
# =============================================================================

BLUE   = '#2E6DA4'
GREEN  = '#3B8C5E'
ORANGE = '#D97216'
RED    = '#C0392B'

# ── Rysunek A – Dekompozycja oczekiwanych zgonów ─────────────────────────────
fig = plt.figure(figsize=(14, 11))
fig.suptitle(
    'Obliczenie oczekiwanej liczby zgonów na raka prostaty\n'
    'w powiecie płońskim w oknie 2019–2023 metodą standaryzacji pośredniej',
    fontsize=13, fontweight='bold', y=0.98)

# Panel 1 – współczynniki umieralności Mazowsze
ax1 = fig.add_subplot(2, 2, 1)
vals_maz = [wsp_maz[g] for g in AGE_GROUPS]
bars = ax1.bar(AGE_GROUPS, vals_maz, color=BLUE, edgecolor='white', linewidth=0.7)
for bar, v in zip(bars, vals_maz):
    ax1.text(bar.get_x()+bar.get_width()/2, bar.get_height()+8,
             f'{v:.1f}', ha='center', va='bottom', fontsize=8.5)
ax1.set_title('Współczynniki umieralności – Mazowsze\n(na 100 tys., 2019–2023)', fontsize=10)
ax1.set_ylabel('Wsp. surowy (na 100 tys.)', fontsize=9)
ax1.set_xlabel('Grupa wiekowa', fontsize=9)
ax1.tick_params(axis='x', labelsize=8.5)
ax1.set_ylim(0, max(vals_maz) * 1.18)
ax1.grid(axis='y', alpha=0.3)
ax1.spines[['top', 'right']].set_visible(False)

# Panel 2 – osobolata Płońsk
ax2 = fig.add_subplot(2, 2, 2)
vals_os = [OSOBOLATA_PLO[g] for g in AGE_GROUPS]
bars2 = ax2.bar(AGE_GROUPS, vals_os, color=GREEN, edgecolor='white', linewidth=0.7)
for bar, v in zip(bars2, vals_os):
    ax2.text(bar.get_x()+bar.get_width()/2, bar.get_height()+80,
             f'{v:,}', ha='center', va='bottom', fontsize=8.5)
ax2.set_title('Osobolata mężczyzn – powiat płoński (2019–2023)', fontsize=10)
ax2.set_ylabel('Liczba osobolat', fontsize=9)
ax2.set_xlabel('Grupa wiekowa', fontsize=9)
ax2.tick_params(axis='x', labelsize=8.5)
ax2.set_ylim(0, max(vals_os) * 1.18)
ax2.grid(axis='y', alpha=0.3)
ax2.spines[['top', 'right']].set_visible(False)

# Panel 3 – dekompozycja oczekiwanych zgonów + skumulowany %
ax3 = fig.add_subplot(2, 1, 2)
vals_e = [oczekiwane[g] for g in AGE_GROUPS]
cumul  = np.cumsum(vals_e) / E_TOTAL * 100
x = np.arange(len(AGE_GROUPS))
bars3 = ax3.bar(x, vals_e, color=ORANGE, edgecolor='white', linewidth=0.7,
                label='Oczekiwane zgony $E_i$')
for bar, v in zip(bars3, vals_e):
    ax3.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.1,
             f'{v:.2f}', ha='center', va='bottom', fontsize=9)
ax3b = ax3.twinx()
ax3b.plot(x, cumul, 'ko-', linewidth=1.8, markersize=7,
          label='Skumulowany udział % w E')
for xi, pct in enumerate(cumul):
    ax3b.annotate(f'{pct:.0f}%', (xi, pct),
                  textcoords='offset points', xytext=(4, 4), fontsize=8.5)
ax3.set_xticks(x)
ax3.set_xticklabels(AGE_GROUPS, fontsize=9)
ax3.set_xlabel('Grupa wiekowa', fontsize=10)
ax3.set_ylabel('Liczba oczekiwanych zgonów', fontsize=10)
ax3b.set_ylabel('Skumulowany udział (%) w E', fontsize=10)
ax3b.set_ylim(0, 115)
ax3.set_ylim(0, max(vals_e) * 1.25)
ax3.set_title(
    f'Oczekiwane zgony w okresie 2019–2023  (E = {E_TOTAL:.2f}  |  E/5 = {E_ROCZNE:.2f} rocznie)',
    fontsize=11)
ax3.grid(axis='y', alpha=0.3)
ax3.spines[['top', 'right']].set_visible(False)
ax3b.spines['top'].set_visible(False)
lines1, labels1 = ax3.get_legend_handles_labels()
lines2, labels2 = ax3b.get_legend_handles_labels()
ax3.legend(lines1+lines2, labels1+labels2, loc='upper left', fontsize=9)

plt.tight_layout(rect=[0, 0, 1, 0.97])
plt.savefig(path('rysunek_A_dekompozycja_zgony.png'), dpi=180, bbox_inches='tight')
plt.close()
print('[OK] rysunek_A_dekompozycja_zgony.png')

# ── Rysunek B – Tabela SMR (graficzna) ───────────────────────────────────────
fig2, ax = plt.subplots(figsize=(12, 4.5))
ax.axis('off')
col_labels = ['Rok',
              'O\nZgony p. płońskiego\nliczba obserwowana',
              'E\nZgony p. płońskiego\nliczba oczekiwana',
              'SMR (O/E)', '95% CI\ndolny', '95% CI\ngórny']
tdata = []
for d in smr_data:
    tdata.append([str(d['Rok']), str(d['O']), f"{d['E']:.2f}",
                  f"{d['SMR']:.3f}", f"{d['CI_low']:.3f}", f"{d['CI_high']:.3f}"])
tdata.append(['Suma\n2019–2023', str(O_TOTAL), f'{E_TOTAL:.2f}',
              f'✦ {SMR_TOT:.3f}', f'{CI_TOT_L:.3f}', f'{CI_TOT_H:.3f}'])

tbl = ax.table(cellText=tdata, colLabels=col_labels, loc='center', cellLoc='center')
tbl.auto_set_font_size(False)
tbl.set_fontsize(10)
tbl.scale(1.3, 2.2)
for j in range(len(col_labels)):
    tbl[0, j].set_facecolor('#2E6DA4')
    tbl[0, j].set_text_props(color='white', fontweight='bold')
for j in range(len(col_labels)):
    tbl[len(tdata), j].set_facecolor('#FFF3CD')
    tbl[len(tdata), j].set_text_props(fontweight='bold')
for i, d in enumerate(smr_data):
    tbl[i+1, 3].set_facecolor('#FDECEA' if d['SMR'] > 1.0 else '#E8F8F0')
ax.set_title(
    'Tabela SMR. Standaryzowany iloraz zgonów na raka prostaty – Powiat Płoński 2019–2023\n'
    '(populacja referencyjna: mężczyźni województwa mazowieckiego, dane BDL GUS)',
    fontsize=12, fontweight='bold', pad=15)
plt.tight_layout()
plt.savefig(path('rysunek_B_tabela_SMR.png'), dpi=180, bbox_inches='tight')
plt.close()
print('[OK] rysunek_B_tabela_SMR.png')

# ── Rysunek C – SMR per rok z przedziałami ufności ───────────────────────────
fig3, ax = plt.subplots(figsize=(9, 5.5))
x       = np.array(YEARS)
sv      = [d['SMR']    for d in smr_data]
cl      = [d['CI_low'] for d in smr_data]
ch      = [d['CI_high']for d in smr_data]
ov      = [d['O']      for d in smr_data]
yerr_lo = [s-l for s, l in zip(sv, cl)]
yerr_hi = [h-s for s, h in zip(sv, ch)]

ax.errorbar(x, sv, yerr=[yerr_lo, yerr_hi],
            fmt='o-', color=RED, linewidth=2, markersize=8,
            capsize=5, capthick=1.8, ecolor=RED, elinewidth=1.5,
            label='SMR (O/E) z 95% CI', zorder=5)
ax.axhline(1.0, color=BLUE, linewidth=1.5, linestyle='--',
           label='SMR = 1,0 (poziom referencyjny)')
ax.axhline(SMR_TOT, color=ORANGE, linewidth=1.5, linestyle=':',
           label=f'SMR sumaryczny = {SMR_TOT:.3f}')
ax.fill_between([2018.5, 2023.5], [CI_TOT_L]*2, [CI_TOT_H]*2,
                alpha=0.08, color=ORANGE,
                label=f'95% CI sumaryczne [{CI_TOT_L:.3f}–{CI_TOT_H:.3f}]')
for yr, smr, O in zip(YEARS, sv, ov):
    ax.annotate(f'O={O}\nSMR={smr:.2f}', (yr, smr),
                textcoords='offset points', xytext=(0, 14),
                ha='center', fontsize=8.5, color='#333333')
ax.set_xlim(2018.4, 2023.6)
ax.set_ylim(0, max(ch) * 1.2)
ax.set_xticks(YEARS)
ax.set_xlabel('Rok', fontsize=11)
ax.set_ylabel('Standaryzowany iloraz zgonów (SMR)', fontsize=11)
ax.set_title('Standaryzowany iloraz zgonów na raka prostaty\nPowiat Płoński vs Mazowsze, 2019–2023',
             fontsize=12)
ax.legend(fontsize=8.5, loc='upper right')
ax.grid(alpha=0.25)
ax.spines[['top', 'right']].set_visible(False)
plt.tight_layout()
plt.savefig(path('rysunek_C_SMR_trend.png'), dpi=180, bbox_inches='tight')
plt.close()
print('[OK] rysunek_C_SMR_trend.png')

# ── Rysunek D – Populacja Mazowsza wg grup i lat ─────────────────────────────
fig4, ax = plt.subplots(figsize=(11, 5))
colors_gr = plt.cm.tab10(np.linspace(0, 0.85, len(AGE_GROUPS)))
for ag, c in zip(AGE_GROUPS, colors_gr):
    pop_vals = [int(df_maz_pop[(df_maz_pop['gr']==ag) &
                               (df_maz_pop['Rok']==y)]['Wartosc'].values[0])
                for y in YEARS]
    ax.plot(YEARS, pop_vals, 'o-', color=c, linewidth=1.8, markersize=6, label=ag)
    ax.text(2023.05, pop_vals[-1], ag, fontsize=8, color=c, va='center')
ax.set_xticks(YEARS)
ax.set_xlabel('Rok', fontsize=11)
ax.set_ylabel('Liczba mężczyzn', fontsize=11)
ax.set_title(
    'Populacja mężczyzn woj. mazowieckiego wg grup wiekowych (2019–2023) – BDL GUS\n'
    '(mianownik referencyjnych współczynników umieralności)', fontsize=11)
ax.grid(alpha=0.25)
ax.spines[['top', 'right']].set_visible(False)
ax.legend(fontsize=8, loc='upper left', ncol=2)
plt.tight_layout()
plt.savefig(path('rysunek_D_populacja_mazowsze.png'), dpi=180, bbox_inches='tight')
plt.close()
print('[OK] rysunek_D_populacja_mazowsze.png')

# =============================================================================
# 6. WYDRUK TEKSTOWY TABEL
# =============================================================================
SEP = '=' * 80

print(f'\n{SEP}')
print('TABELA 2.  Obliczenie oczekiwanej liczby zgonów – standaryzacja pośrednia')
print(f'           Powiat Płoński, 2019–2023')
print(SEP)
print(f"{'Gr. wiek':8} {'Wsp. Maz.':>12} {'Os.-lata Maz.':>16} "
      f"{'Os.-lata Pło.':>15} {'Oczekiwane':>12}")
print('-' * 80)
for ag in AGE_GROUPS:
    print(f"{ag:8} {wsp_maz[ag]:>12.2f} {osobolata_maz[ag]:>16,} "
          f"{OSOBOLATA_PLO[ag]:>15,} {oczekiwane[ag]:>12.2f}")
print('-' * 80)
print(f"{'Razem':8} {'':>12} {sum(osobolata_maz.values()):>16,} "
      f"{sum(OSOBOLATA_PLO.values()):>15,} {E_TOTAL:>12.2f}")
print(f"{'E/5 rocznie':43} {E_ROCZNE:>12.2f}")

print(f'\n{SEP}')
print('TABELA SMR.  Standaryzowany iloraz zgonów – Powiat Płoński 2019–2023')
print(f'             Populacja referencyjna: mężczyźni woj. mazowieckiego (BDL GUS)')
print(SEP)
print(f"{'Rok':6} {'O':>5} {'E':>9} {'SMR (O/E)':>11} "
      f"{'95% CI dolny':>14} {'95% CI górny':>14}")
print('-' * 80)
for d in smr_data:
    print(f"{d['Rok']:6} {d['O']:>5} {d['E']:>9.2f} {d['SMR']:>11.3f} "
          f"{d['CI_low']:>14.3f} {d['CI_high']:>14.3f}")
print('-' * 80)
print(f"{'Suma':6} {O_TOTAL:>5} {E_TOTAL:>9.2f} {SMR_TOT:>11.3f} "
      f"{CI_TOT_L:>14.3f} {CI_TOT_H:>14.3f}")
print(SEP)
sig = ("95% CI NIE obejmuje 1,0 → istotny statystycznie"
       if CI_TOT_L > 1.0 or CI_TOT_H < 1.0
       else "95% CI obejmuje 1,0 → nieistotny statystycznie (p > 0,05)")
print(f'SMR sumaryczny: {sig}')

print('\n[ZAKOŃCZONO] Wszystkie pliki wyjściowe zapisane w katalogu skryptu.')
