"""
=============================================================================
Rysunek: Umieralność z powodu raka prostaty wg grup wiekowych
         (2023, na 100 000 mężczyzn) – Mazowsze vs Powiat Płoński

Wymagane pliki wejściowe (ten sam katalog co skrypt):
  - zgonyMazowsze.csv          (KRN – zgony wg grup wiekowych, Mazowsze)
  - zgonyPlonsk.csv            (KRN – zgony wg grup wiekowych, Płońsk)
  - LUDN_Mazowsze.xlsx         (BDL GUS – populacja mężczyzn, woj. mazowieckie)
  - LUDN_2137_XTAB_*.xlsx      (BDL GUS – populacja mężczyzn, powiat płoński)

Plik wyjściowy:
  - rysunek_umieralnosc_grupy_wiekowe.png
=============================================================================
"""

import os, sys, glob
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# ── Ścieżki ──────────────────────────────────────────────────────────────────
DIR = os.path.dirname(os.path.abspath(__file__))

def p(fname):
    return os.path.join(DIR, fname)

def find_file(pattern):
    """Znajdź plik pasujący do wzorca w katalogu skryptu."""
    matches = glob.glob(os.path.join(DIR, pattern))
    if not matches:
        print(f'BŁĄD – nie znaleziono pliku pasującego do: {pattern}')
        sys.exit(1)
    return matches[0]

# ── Wczytanie danych ──────────────────────────────────────────────────────────
COLS = ['Rok','00-04','05-09','10-14','15-19','20-24','25-29',
        '30-34','35-39','40-44','45-49','50-54','55-59',
        '60-64','65-69','70-74','75-79','80-84','85+']
AGE_COLS = ['45-49','50-54','55-59','60-64','65-69','70-74','75-79','80-84','85+']
AGE_LABELS = ['45–49','50–54','55–59','60–64','65–69','70–74','75–79','80–84','85+']
WIEK_MAP = {'45-49':'45–49','50-54':'50–54','55-59':'55–59',
            '60-64':'60–64','65-69':'65–69','70-74':'70–74',
            '75-79':'75–79','80-84':'80–84','85 i więcej':'85+'}
PLO_AGE_ORDER = ['0-4','5-9','10-14','15-19','20-24','25-29','30-34','35-39',
                 '40-44','45-49','50-54','55-59','60-64','65-69','70-74',
                 '75-79','80-84','85+']

# Zgony 2023
df_zm = pd.read_csv(p('zgonyMazowsze.csv')); df_zm.columns = COLS
df_zp = pd.read_csv(p('zgonyPlonsk.csv'));   df_zp.columns = COLS
zgony_maz = df_zm[df_zm['Rok'] == 2023].iloc[0]
zgony_plo = df_zp[df_zp['Rok'] == 2023].iloc[0]

# Populacja Mazowsze 2023
df_mp = pd.read_excel(p('LUDN_Mazowsze.xlsx'), sheet_name='DANE', header=0)
df_mp.columns = ['Kod','Nazwa','Wiek','Plec','Rok','Wartosc','Jednostka','Atrybut']
df_mp['Rok'] = df_mp['Rok'].astype(int)
df_mp['gr']  = df_mp['Wiek'].map(WIEK_MAP)
df_mp = df_mp.dropna(subset=['gr'])
pop_maz = df_mp[df_mp['Rok'] == 2023].set_index('gr')['Wartosc'].to_dict()

# Populacja Płońsk 2023
plo_file = find_file('LUDN_2137_XTAB_*.xlsx')
df_pp = pd.read_excel(plo_file, sheet_name='TABLICA', header=None)
pop_plo_raw = {}
for i, ag in enumerate(PLO_AGE_ORDER):
    col_idx = 2 + i * 5 + 4          # blok 5 kolumn (lata 2019-2023), indeks 4 = 2023
    pop_plo_raw[ag] = int(df_pp.iloc[4, col_idx])
pop_plo = {WIEK_MAP.get(k, k): pop_plo_raw[k]
           for k in AGE_COLS}

# ── Weryfikacja ───────────────────────────────────────────────────────────────
print('Populacja Mazowsze 2023:')
for ag in AGE_LABELS:
    print(f'  {ag}: {pop_maz[ag]:>8,}')
print('\nPopulacja Płońsk 2023:')
for ag in AGE_LABELS:
    print(f'  {ag}: {pop_plo[ag]:>5}')

# ── Współczynniki umieralności (na 100 000) ───────────────────────────────────
wsp_maz = {ag: float(zgony_maz[col]) / pop_maz[ag]  * 100_000
           for ag, col in zip(AGE_LABELS, AGE_COLS)}
wsp_plo = {ag: float(zgony_plo[col]) / pop_plo[ag]  * 100_000
           for ag, col in zip(AGE_LABELS, AGE_COLS)}

print('\nWspółczynniki umieralności 2023 (na 100 000):')
print(f"{'Gr.':8} {'Mazowsze':>10} {'Płońsk':>10}")
for ag in AGE_LABELS:
    print(f'{ag:8} {wsp_maz[ag]:>10.1f} {wsp_plo[ag]:>10.1f}')

# ── Standaryzowane współczynniki umieralności (WSW) ──────────────────────────
#
# WSW (standaryzowany współczynnik wieku, ang. age-standardized rate) eliminuje
# wpływ różnic w strukturze wiekowej między populacjami, umożliwiając rzetelne
# porównanie umieralności między powiatem a województwem.
#
# Metoda: standaryzacja bezpośrednia (Dos Santos Silva / IARC 1999)
#
#   WSW = Σ [ r(i) × P_std(i) / P_std_ogółem ]
#
#   gdzie:
#     r(i)           – surowy współczynnik umieralności w i-tej grupie wiekowej
#                      (zgony_i / populacja_i × 100 000)
#     P_std(i)       – liczebność i-tej grupy w populacji standardowej
#     P_std_ogółem   – łączna liczebność populacji standardowej
#
# Populacja standardowa: mężczyźni województwa mazowieckiego 2023 (N = 2 637 677)
# Jest to rozwiązanie standardowe przy porównaniach subrejonowych w Polsce,
# pozwalające zadać pytanie: „ile byłoby zgonów w powiecie, gdyby miał taką
# samą strukturę wiekową jak Mazowsze?" – i odwrotnie.
#
# Uzasadnienie stosowania WSW zamiast surowego współczynnika:
#   Powiat płoński cechuje się wyższym odsetkiem osób starszych niż średnia
#   województwa (52% mężczyzn w wieku 45+ vs ~46% w Mazowszu). Porównywanie
#   surowych współczynników prowadziłoby do przecenienia ryzyka w powiecie,
#   ponieważ wyższa umieralność na raka prostaty wynika po prostu ze starszej
#   struktury demograficznej, a nie z gorszych warunków zdrowotnych lub
#   diagnostycznych.
#
# Wartości WSW wpisane są na stałe na podstawie obliczeń z Tabeli 4 pracy
# (standaryzacja bezpośrednia, rok referencyjny 2023, dane KRN + BDL GUS).
# Służą wyłącznie jako poziome linie odniesienia na wykresie słupkowym –
# nie są używane do obliczeń w tym skrypcie.
WSW_MAZ = 30.1   # WSW umieralności – Mazowsze [zgony/100 000 mężczyzn, 2023]
WSW_PLO = 28.1   # WSW umieralności – Powiat Płoński [zgony/100 000 mężczyzn, 2023]

# ── RYSUNEK ───────────────────────────────────────────────────────────────────
BLUE   = '#2E6DA4'
ORANGE = '#D97216'

fig, ax = plt.subplots(figsize=(10, 6.5))

x = np.arange(len(AGE_LABELS))
w = 0.38

vals_maz = [wsp_maz[g] for g in AGE_LABELS]
vals_plo = [wsp_plo[g] for g in AGE_LABELS]

bars_maz = ax.bar(x - w/2, vals_maz, width=w, color=BLUE,
                  label='Mazowsze', zorder=3, edgecolor='white', linewidth=0.5)
bars_plo = ax.bar(x + w/2, vals_plo, width=w, color=ORANGE,
                  label='Powiat Płoński', zorder=3, edgecolor='white', linewidth=0.5)

# Adnotacje wartości na słupkach Płońsk (tylko niezerowe)
for bar, v in zip(bars_plo, vals_plo):
    if v > 0:
        ax.text(bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 8,
                f'{v:.0f}',
                ha='center', va='bottom', fontsize=9,
                color='#7B3F00', fontweight='bold')

# Linie WSW
ax.axhline(WSW_MAZ, color=BLUE,   linewidth=1.4, linestyle='--',
           alpha=0.85, zorder=4)
ax.axhline(WSW_PLO, color=ORANGE, linewidth=1.4, linestyle='--',
           alpha=0.85, zorder=4)

y_range = ax.get_ylim()[1] - ax.get_ylim()[0]

ax.text(0.01, WSW_MAZ + y_range * 0.013,
        f'WSW Maz={WSW_MAZ}',
        transform=ax.get_yaxis_transform(), ha='left', va='bottom', fontsize=8.5, color=BLUE)
ax.text(0.01, WSW_PLO - y_range * 0.055,
        f'WSW Pło={WSW_PLO}',
        transform=ax.get_yaxis_transform(), ha='left', va='bottom', fontsize=8.5, color=ORANGE)

ax.set_xticks(x)
ax.set_xticklabels(AGE_LABELS, fontsize=10)
ax.set_ylabel('Wsp. surowy umieralności (na 100 000 mężczyzn)', fontsize=10.5)
ax.set_xlabel('Grupa wiekowa', fontsize=10.5)
ax.set_title('Umieralność z powodu raka prostaty wg grup wiekowych\n'
             '(2023, na 100 000 mężczyzn)',
             fontsize=12, fontweight='bold', color='#1A1A2E', pad=12)
ax.legend(fontsize=10, loc='upper left', framealpha=0.9)
ax.set_ylim(0, max(max(vals_maz), max(vals_plo)) * 1.18)
ax.grid(axis='y', alpha=0.25, zorder=0)
ax.spines[['top', 'right']].set_visible(False)

plt.tight_layout()
out = p('rysunek_umieralnosc_grupy_wiekowe.png')
plt.savefig(out, dpi=180, bbox_inches='tight')
plt.close()
print(f'\n[OK] Zapisano: {out}')
