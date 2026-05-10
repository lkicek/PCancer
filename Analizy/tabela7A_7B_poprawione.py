"""
Tabela 7A – Wskaźnik M/I wg grup wiekowych (Powiat Płoński vs Mazowsze, 2023)
Tabela 7B – CFR z przedziałami ufności i szacunek nierozpoznanych przypadków

Dane wejściowe: poprawne (Płońsk n=25, Mazowsze n=2954)
"""

import os
import numpy as np
from scipy.stats import norm, chi2_contingency
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

# ── ŚCIEŻKI ───────────────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# ── STYL ──────────────────────────────────────────────────────────────────────
BLUE   = '#1F4E79'; DBLUE = '#2E75B6'; ORANGE = '#C55A11'
LGREY  = '#F2F2F2'; WHITE  = '#FFFFFF'; BLACK  = '#1A1A1A'
HL_RED = '#FFD0D0'; HL_ORG = '#FFE8D0'

# ═══════════════════════════════════════════════════════════════════════════════
# 1. DANE
# ═══════════════════════════════════════════════════════════════════════════════

AGE_GR = ['45-49','50-54','55-59','60-64','65-69','70-74','75-79','80-84','85+']

# Zachorowania Płońsk 2023 (KRN, plik Zachorowalnosc_PLO_2023.xlsx)
zach_plo = {'45-49':0,'50-54':0,'55-59':0,'60-64':6,
            '65-69':7,'70-74':6,'75-79':3,'80-84':1,'85+':2}

# Zachorowania Mazowsze 2023 (KRN, plik Zachorowalnosc_MAZ_2023.xlsx)
zach_maz = {'45-49':22,'50-54':75,'55-59':167,'60-64':367,
            '65-69':723,'70-74':782,'75-79':488,'80-84':211,'85+':114}

# Zgony Płońsk 2023 (KRN: 11 łącznie; rozkład per gr. wiek. zrekonstruowany z BDL GUS)
zgon_plo = {'45-49':0,'50-54':0,'55-59':0,'60-64':0,
            '65-69':1,'70-74':1,'75-79':5,'80-84':1,'85+':3}

# Zgony Mazowsze 2023 (KRN: 793 łącznie, rozkład per gr. wiek. z KRN)
zgon_maz = {'45-49':2,'50-54':4,'55-59':15,'60-64':49,
            '65-69':80,'70-74':145,'75-79':138,'80-84':134,'85+':226}

# Sumy ogółem
N_ZP = sum(zach_plo.values())   # 25
N_ZM = sum(zach_maz.values())   # 2954 (łącznie z gr. 40-44 n=5 nie ujętą per gr.)
N_GP = sum(zgon_plo.values())   # 11
N_GM = sum(zgon_maz.values())   # 793
# Korekta: KRN 2023 podaje łącznie 2954 i 793
N_ZM_KRN = 2954
N_GM_KRN = 793

print("Weryfikacja:")
print(f"  Zach. Pło={N_ZP}, Maz per gr.={N_ZM} (KRN total={N_ZM_KRN})")
print(f"  Zgony Pło={N_GP}, Maz per gr.={N_GM} (KRN total={N_GM_KRN})")

# ─── M/I per grupę wiekową ─────────────────────────────────────────────────

def mi(zg, zach):
    return zg / zach if zach > 0 else 0.0

rows_7a = []
for g in AGE_GR:
    mi_p  = mi(zgon_plo[g], zach_plo[g])
    mi_m  = mi(zgon_maz[g], zach_maz[g])
    ratio = mi_p / mi_m if mi_m > 0 else None
    rows_7a.append({
        'gr':    g,
        'zp':    str(zach_plo[g]),
        'gp':    str(zgon_plo[g]),
        'mi_p':  f'{mi_p:.3f}',
        'zm':    str(zach_maz[g]),
        'gm':    str(zgon_maz[g]),
        'mi_m':  f'{mi_m:.3f}',
        'ratio': f'{ratio:.2f}' if ratio is not None else '—',
        'mi_p_val':  mi_p,
        'mi_m_val':  mi_m,
        'ratio_val': ratio,
    })
    print(f"  {g}: mi_p={mi_p:.3f}, mi_m={mi_m:.3f}, "
          f"ratio={f'{ratio:.2f}' if ratio else '—'}")

# Ogółem
mi_total_p = N_GP / N_ZP
mi_total_m = N_GM_KRN / N_ZM_KRN
ratio_total = mi_total_p / mi_total_m
print(f"\nOgółem: M/I Pło={mi_total_p:.3f}, Maz={mi_total_m:.3f}, ratio={ratio_total:.2f}")

# ─── CFR i Wilson CI ──────────────────────────────────────────────────────────

def wilson_ci(k, n, alpha=0.05):
    z = norm.ppf(1 - alpha / 2)
    p = k / n
    d = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / d
    m = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / d
    return max(0, c - m) * 100, min(1, c + m) * 100

cfr_p = N_GP / N_ZP * 100
cfr_m = N_GM_KRN / N_ZM_KRN * 100
ci_p  = wilson_ci(N_GP, N_ZP)
ci_m  = wilson_ci(N_GM_KRN, N_ZM_KRN)

tab = np.array([[N_GP, N_ZP - N_GP],
                [N_GM_KRN, N_ZM_KRN - N_GM_KRN]])
chi2_val, p_chi, dof, _ = chi2_contingency(tab, correction=False)

expected_cases = N_GP / mi_total_m
undetected     = expected_cases - N_ZP
detect_rate    = N_ZP / expected_cases * 100

rows_7b = [
    {'wskaznik': 'CFR – Powiat Płoński',
     'val':  f'{cfr_p:.1f}%',
     'ci':   f'[{ci_p[0]:.1f}% – {ci_p[1]:.1f}%]',
     'dane': f'n={N_GP}/{N_ZP}',
     'interp': 'niekorzystny',
     'hl_val': True},
    {'wskaznik': 'CFR – Mazowsze',
     'val':  f'{cfr_m:.1f}%',
     'ci':   f'[{ci_m[0]:.1f}% – {ci_m[1]:.1f}%]',
     'dane': f'n={N_GM_KRN}/{N_ZM_KRN}',
     'interp': 'referencja',
     'hl_val': False},
    {'wskaznik': 'Test chi² (różnica CFR)',
     'val':  f'χ²={chi2_val:.2f}',
     'ci':   f'p = {p_chi:.4f}',
     'dane': f'df={dof}',
     'interp': f'p {"<" if p_chi<0.05 else "≥"} 0,05; {"istotna" if p_chi<0.05 else "szeroki CI"}',
     'hl_val': False},
    {'wskaznik': 'Oczekiwane zach. przy M/I Mazowsza',
     'val':  f'{expected_cases:.0f}',
     'ci':   f'obserwowane: {N_ZP}',
     'dane': f'M/I ref.={mi_total_m:.4f}',
     'interp': f'nierozpoznane: ~{undetected:.0f} przyp.',
     'hl_val': False, 'hl_interp': True},
    {'wskaznik': 'Efektywny wskaźnik wykrywalności',
     'val':  f'{detect_rate:.1f}%',
     'ci':   f'z {expected_cases:.0f} oczekiwanych',
     'dane': f'rozpoznano {N_ZP}',
     'interp': f'~{100-detect_rate:.0f}% potencjalnie nierozpoznanych',
     'hl_val': False},
]

print(f"CFR Pło={cfr_p:.1f}%, CI=[{ci_p[0]:.1f}%–{ci_p[1]:.1f}%]")
print(f"CFR Maz={cfr_m:.1f}%, CI=[{ci_m[0]:.1f}%–{ci_m[1]:.1f}%]")
print(f"chi2={chi2_val:.2f}, p={p_chi:.4f}")
print(f"Oczekiwane={expected_cases:.0f}, nierozpoznane=~{undetected:.0f}, wykrywalność={detect_rate:.1f}%")

# ═══════════════════════════════════════════════════════════════════════════════
# 2. POMOCNIK TABEL
# ═══════════════════════════════════════════════════════════════════════════════

def draw_cell(ax, x, y, w, h, txt, bg, fg=BLACK, bold=False, fs=9.0):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle='square,pad=0',
        linewidth=0.5, edgecolor='#AAAAAA', facecolor=bg,
        transform=ax.transAxes, clip_on=False))
    ax.text(x + w/2, y + h/2, txt, ha='center', va='center',
            fontsize=fs, fontweight='bold' if bold else 'normal',
            color=fg, fontfamily='DejaVu Sans',
            transform=ax.transAxes, multialignment='center')

# ═══════════════════════════════════════════════════════════════════════════════
# 3. TABELA 7A
# ═══════════════════════════════════════════════════════════════════════════════

col_keys_a = ['gr','zp','gp','mi_p','zm','gm','mi_m','ratio']
col_labs_a = ['Gr.\nwiek.','Zach.\nPło (n)','Zgony\nPło (n)','M/I\nPłońsk',
              'Zach.\nMaz (n)','Zgony\nMaz (n)','M/I\nMazowsze','Ratio\nP/M']
col_w_a    = [0.10, 0.10, 0.10, 0.12, 0.12, 0.12, 0.12, 0.10]

# Wiersz ogółem
row_total = {
    'gr':'OGÓŁEM', 'zp':str(N_ZP), 'gp':str(N_GP),
    'mi_p':f'{mi_total_p:.3f}', 'zm':str(N_ZM_KRN),
    'gm':str(N_GM_KRN), 'mi_m':f'{mi_total_m:.3f}',
    'ratio':f'{ratio_total:.2f}', 'ratio_val':ratio_total,
    'mi_p_val':mi_total_p, 'mi_m_val':mi_total_m,
}

all_rows_a = rows_7a + [row_total]
n_rows_a   = len(all_rows_a)

fig1, ax1 = plt.subplots(figsize=(13, 5.8))
ax1.set_xlim(0,1); ax1.set_ylim(0,1); ax1.axis('off')
fig1.text(
    0.5, 0.970,
    'Tabela 7A. Mortality-to-Incidence Ratio (M/I ratio) wg grup wiekowych\n'
    '– Powiat Płoński vs Mazowsze (2023)',
    ha='center', va='top', fontsize=11, fontweight='bold',
    color=BLACK, fontfamily='DejaVu Sans')

ML,MR = 0.015, 0.015; MT,MB = 0.115, 0.09
TW = 1-ML-MR; TH = 1-MT-MB
HH = TH/(n_rows_a+1)*1.45; RH = (TH-HH)/n_rows_a
cum_x = ML; col_x = []
for w in col_w_a:
    col_x.append(cum_x); cum_x += w*TW

# Nagłówek
y_h = MB+TH-HH
for lbl, rw, xa in zip(col_labs_a, col_w_a, col_x):
    draw_cell(ax1, xa, y_h, rw*TW, HH, lbl, BLUE, fg=WHITE, bold=True, fs=8.8)

# Wiersze
for ri, row in enumerate(all_rows_a):
    y_r = MB+TH-HH-(ri+1)*RH
    is_total = row['gr'] == 'OGÓŁEM'
    base = '#E8E8E8' if is_total else (WHITE if ri%2==0 else LGREY)

    for key, rw, xa in zip(col_keys_a, col_w_a, col_x):
        txt = row[key]; bg = base; fg = BLACK
        rv  = row.get('ratio_val')
        mip = row.get('mi_p_val')

        # Kolorowanie ratio
        if key == 'ratio' and rv is not None and rv > 0:
            if rv >= 5.0:   bg = HL_RED;  fg = ORANGE
            elif rv >= 1.5: bg = HL_ORG;  fg = '#8B4513'

        # Kolorowanie M/I Płońska gdy >0.5
        if key == 'mi_p' and mip is not None and mip >= 0.5:
            fg = ORANGE

        draw_cell(ax1, xa, y_r, rw*TW, RH, txt, bg, fg=fg,
                  bold=is_total, fs=8.8)

# Linia pod nagłówkiem i nad wierszem ogółem
ax1.plot([ML,1-MR],[MB+TH-HH]*2, color=DBLUE, linewidth=2.2, transform=ax1.transAxes)
y_last = MB+TH-HH - (n_rows_a-1)*RH
ax1.plot([ML,1-MR],[y_last]*2, color='#888888', linewidth=1.0,
         linestyle='--', transform=ax1.transAxes)
ax1.add_patch(FancyBboxPatch((ML,MB), TW, TH, boxstyle='square,pad=0',
    linewidth=1.8, edgecolor=DBLUE, facecolor='none',
    transform=ax1.transAxes, clip_on=False))

fig1.text(
    ML+0.005, MB-0.012,
    f'M/I = mortality-to-incidence ratio (zgony/zachorowania). '
    f'Wyróżnienie: ratio ≥ 5,0 (czerwony) i ratio ≥ 1,5 (pomarańczowy). '
    f'Źródła: KRN 2023, BDL GUS 2023, obliczenia własne.',
    ha='left', va='top', fontsize=7.4, color='#555555',
    fontfamily='DejaVu Sans', style='italic')

out_a = os.path.join(SCRIPT_DIR, 'tabela7A_mir.png')
plt.savefig(out_a, dpi=200, bbox_inches='tight', facecolor='white')
plt.close()
print(f"\n  Zapisano: {out_a}")

# ═══════════════════════════════════════════════════════════════════════════════
# 4. TABELA 7B
# ═══════════════════════════════════════════════════════════════════════════════

col_keys_b = ['wskaznik','val','ci','dane','interp']
col_labs_b = ['Wskaźnik','Wartość','95% CI / szczegół','Dane bazowe','Interpretacja']
col_w_b    = [0.28, 0.12, 0.22, 0.17, 0.21]

n_rows_b = len(rows_7b)
fig2, ax2 = plt.subplots(figsize=(12, 4.0))
ax2.set_xlim(0,1); ax2.set_ylim(0,1); ax2.axis('off')
fig2.text(
    0.5, 0.968,
    'Tabela 7B. CFR z przedziałami ufności (Wilson 95% CI)\n'
    'i szacunek nierozpoznanych przypadków',
    ha='center', va='top', fontsize=11, fontweight='bold',
    color=BLACK, fontfamily='DejaVu Sans')

ML2,MR2 = 0.015, 0.015; MT2,MB2 = 0.13, 0.09
TW2 = 1-ML2-MR2; TH2 = 1-MT2-MB2
HH2 = TH2/(n_rows_b+1)*1.4; RH2 = (TH2-HH2)/n_rows_b
cum_x2 = ML2; col_x2 = []
for w in col_w_b:
    col_x2.append(cum_x2); cum_x2 += w*TW2

y_h2 = MB2+TH2-HH2
for lbl, rw, xa in zip(col_labs_b, col_w_b, col_x2):
    draw_cell(ax2, xa, y_h2, rw*TW2, HH2, lbl, BLUE, fg=WHITE, bold=True, fs=8.8)

for ri, row in enumerate(rows_7b):
    y_r = MB2+TH2-HH2-(ri+1)*RH2
    base = WHITE if ri%2==0 else LGREY
    for key, rw, xa in zip(col_keys_b, col_w_b, col_x2):
        txt = row[key]; bg = base; fg = BLACK
        if key=='val' and row.get('hl_val'):
            bg = HL_RED; fg = ORANGE
        if key=='interp' and row.get('hl_interp'):
            fg = ORANGE
        draw_cell(ax2, xa, y_r, rw*TW2, RH2, txt, bg, fg=fg,
                  bold=(key=='wskaznik'), fs=8.8)

ax2.plot([ML2,1-MR2],[MB2+TH2-HH2]*2, color=DBLUE, linewidth=2.2, transform=ax2.transAxes)
ax2.add_patch(FancyBboxPatch((ML2,MB2), TW2, TH2, boxstyle='square,pad=0',
    linewidth=1.8, edgecolor=DBLUE, facecolor='none',
    transform=ax2.transAxes, clip_on=False))

fig2.text(
    ML2+0.005, MB2-0.014,
    'CFR = Case Fatality Ratio. CI = przedział ufności metodą Wilsona. '
    'Wskaźnik wykrywalności = obserwowane / oczekiwane × 100% '
    '(przy założeniu M/I Mazowsza jako referencji). '
    'Źródła: KRN 2023, obliczenia własne.',
    ha='left', va='top', fontsize=7.4, color='#555555',
    fontfamily='DejaVu Sans', style='italic')

out_b = os.path.join(SCRIPT_DIR, 'tabela7B_cfr_ci.png')
plt.savefig(out_b, dpi=200, bbox_inches='tight', facecolor='white')
plt.close()
print(f"  Zapisano: {out_b}")
print("\n=== ZAKOŃCZONO ===")
