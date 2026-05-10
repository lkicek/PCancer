import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import os

# ── 1. Wczytanie danych ────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXCEL_FILE = os.path.join(BASE_DIR, 'Tabela_1_LUDN_2137_XPIV_20260321092505.xlsx')

# Jeśli plik nie istnieje obok skryptu – otwórz okno wyboru pliku
if not os.path.isfile(EXCEL_FILE):
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        print("Nie znaleziono pliku Excel obok skryptu.")
        print("Proszę wskazać plik w oknie dialogowym...")
        EXCEL_FILE = filedialog.askopenfilename(
            title="Wybierz plik Excel z danymi GUS BDL",
            filetypes=[("Pliki Excel", "*.xlsx *.xlsm *.xls")],
            initialdir=BASE_DIR
        )
        root.destroy()
        if not EXCEL_FILE:
            raise SystemExit("Nie wybrano pliku. Zakończono.")
    except Exception as e:
        raise FileNotFoundError(
            f"\n\nNie znaleziono pliku Excel!\n"
            f"Skopiuj plik:\n  Tabela_1_LUDN_2137_XPIV_20260321092505.xlsx\n"
            f"do tego samego folderu co skrypt:\n  {BASE_DIR}\n"
        ) from e

print(f"Wczytywanie: {EXCEL_FILE}")
df = pd.read_excel(EXCEL_FILE, sheet_name='DANE')

men = df[df['Płeć'] == 'mężczyźni'].copy()

# Porządek grup wiekowych (od najmłodszych do najstarszych)
age_order = ['0-4', '5-9', '10-14', '15-19', '20-24', '25-29', '30-34',
             '35-39', '40-44', '45-49', '50-54', '55-59', '60-64',
             '65-69', '70 i więcej']

men['Wiek'] = pd.Categorical(men['Wiek'], categories=age_order, ordered=True)
men = men.sort_values(['Rok', 'Wiek'])

THRESHOLD_AGE = '45-49'
threshold_idx = age_order.index(THRESHOLD_AGE)
age_45plus = age_order[threshold_idx:]
age_lt45   = age_order[:threshold_idx]

COLORS = {
    'above': '#C0392B',
    'below': '#85C1E9',
    'line':  '#2C3E50',
    'bar':   '#C0392B',
}

# ── 2. Dane do wykresu struktury (rok 2024) ───────────────────────────────────
struct_year = 2024
struct = men[men['Rok'] == struct_year].set_index('Wiek')['Wartosc']
struct = struct.reindex(age_order)

# ── 3. Dane do wykresu trendu (2020–2024) ─────────────────────────────────────
trend_years = [2020, 2021, 2022, 2023, 2024]
trend_45plus = []
trend_total  = []

for yr in trend_years:
    yr_data = men[men['Rok'] == yr].set_index('Wiek')['Wartosc']
    cnt_45plus = yr_data.reindex(age_45plus).sum()
    cnt_total  = yr_data.sum()
    trend_45plus.append(cnt_45plus)
    trend_total.append(cnt_total)

pct_45plus = [a / t * 100 for a, t in zip(trend_45plus, trend_total)]

# ── 4. Figura ─────────────────────────────────────────────────────────────────
fig, (ax1, ax2) = plt.subplots(
    1, 2,
    figsize=(16, 7),
    gridspec_kw={'wspace': 0.38}
)

fig.patch.set_facecolor('white')

# ─── Lewy wykres: Struktura wiekowa mężczyzn ──────────────────────────────────
values = struct.values
labels = list(struct.index)
bar_colors = [COLORS['above'] if a in age_45plus else COLORS['below']
              for a in labels]

bars = ax1.barh(labels, values, color=bar_colors, edgecolor='white',
                linewidth=0.5, height=0.72)

for bar, val in zip(bars, values):
    ax1.text(bar.get_width() + 30, bar.get_y() + bar.get_height() / 2,
             f'{int(val):,}'.replace(',', '\u202f'),
             va='center', ha='left', fontsize=8.5, color='#2C3E50')

ax1.set_xlim(0, max(values) * 1.22)
ax1.set_xlabel('Liczba mężczyzn', fontsize=10, color='#2C3E50')
ax1.set_title(
    f'Struktura wiekowa mężczyzn\nPowiat Płoński ({struct_year})',
    fontsize=12, fontweight='bold', color='#2C3E50', pad=12
)
ax1.tick_params(axis='y', labelsize=9)
ax1.tick_params(axis='x', labelsize=9)
ax1.xaxis.set_major_formatter(
    mticker.FuncFormatter(lambda x, _: f'{int(x):,}'.replace(',', '\u202f'))
)
ax1.spines['top'].set_visible(False)
ax1.spines['right'].set_visible(False)
ax1.set_facecolor('#FAFAFA')

from matplotlib.patches import Patch
legend_elements = [
    Patch(facecolor=COLORS['above'], label='Wiek 45+ (grupa ryzyka)'),
    Patch(facecolor=COLORS['below'], label='Wiek < 45'),
]
ax1.legend(handles=legend_elements, loc='lower right',
           fontsize=9, framealpha=0.85, edgecolor='#ccc')

# ─── Prawy wykres: Trend liczebności mężczyzn 45+ ────────────────────────────
x = np.arange(len(trend_years))
bars2 = ax2.bar(x, trend_45plus, color=COLORS['bar'], width=0.55,
                edgecolor='white', linewidth=0.5, zorder=3)

for xi, val in zip(x, trend_45plus):
    ax2.text(xi, val + 80, f'{val:,}'.replace(',', '\u202f'),
             ha='center', va='bottom', fontsize=9.5, fontweight='bold',
             color='#C0392B')

ax2.set_xticks(x)
ax2.set_xticklabels([str(y) for y in trend_years], fontsize=10)
ax2.set_ylabel('Liczba mężczyzn 45+', fontsize=10, color='#2C3E50')
ax2.set_ylim(0, max(trend_45plus) * 1.15)
ax2.yaxis.set_major_formatter(
    mticker.FuncFormatter(lambda v, _: f'{int(v):,}'.replace(',', '\u202f'))
)
ax2.spines['top'].set_visible(False)
ax2.spines['right'].set_visible(False)
ax2.set_facecolor('#FAFAFA')
ax2.set_title(
    'Trend liczebności mężczyzn 45+\nPowiat Płoński (2020–2024)',
    fontsize=12, fontweight='bold', color='#2C3E50', pad=12
)
ax2.tick_params(axis='y', labelsize=9)

ax2b = ax2.twinx()
ax2b.plot(x, pct_45plus, color=COLORS['line'], marker='o',
          linewidth=2, markersize=6, zorder=5)
ax2b.set_ylabel('Udział % wśród mężczyzn', fontsize=10, color='#2C3E50')
ax2b.tick_params(axis='y', labelsize=9)
ax2b.set_ylim(min(pct_45plus) * 0.97, max(pct_45plus) * 1.03)
ax2b.yaxis.set_major_formatter(
    mticker.FuncFormatter(lambda v, _: f'{v:.1f}%')
)
ax2b.spines['top'].set_visible(False)

from matplotlib.lines import Line2D
legend2 = [
    plt.Rectangle((0, 0), 1, 1, fc=COLORS['bar'], label='Liczba mężczyzn 45+'),
    Line2D([0], [0], color=COLORS['line'], marker='o', linewidth=2,
           markersize=6, label='Udział % wśród mężczyzn'),
]
ax2.legend(handles=legend2, loc='upper left', fontsize=9,
           framealpha=0.85, edgecolor='#ccc')

# ── 5. Zapis ──────────────────────────────────────────────────────────────────
plt.tight_layout()
out_path = os.path.join(BASE_DIR, 'wykres_plonsk_45plus_2020_2024.png')
plt.savefig(out_path, dpi=180, bbox_inches='tight', facecolor='white')
print(f"Zapisano: {out_path}")
plt.close()
