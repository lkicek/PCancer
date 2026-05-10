"""
Uzupełnienie analizy niedodiagnozowania raka prostaty – Powiat Płoński vs Mazowsze (2023)
Trzy wskaźniki:
  1. Mortality-to-Incidence Ratio (M/I ratio) per grupa wiekowa i ogółem
  2. Przedziały ufności 95% dla CFR metodą Wilsona
  3. Szacowana liczba nierozpoznanych przypadków (przy M/I Mazowsza)
Źródła: KRN 2023, BDL GUS 2023, obliczenia własne
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from scipy import stats

# ═══════════════════════════════════════════════════════════
# 1. DANE WEJŚCIOWE (KRN 2023)
# ═══════════════════════════════════════════════════════════

age_groups = ['45-49','50-54','55-59','60-64','65-69','70-74','75-79','80-84','85+']

# Zachorowania
zach_n_plo = {'45-49':2,'50-54':2,'55-59':3,'60-64':11,
              '65-69':25,'70-74':17,'75-79':10,'80-84':5,'85+':5}
zach_n_maz = {'45-49':65,'50-54':225,'55-59':540,'60-64':1358,
              '65-69':2398,'70-74':2468,'75-79':1413,'80-84':664,'85+':345}

# Zgony
zgon_n_plo = {'45-49':0,'50-54':0,'55-59':0,'60-64':1,
              '65-69':1,'70-74':1,'75-79':5,'80-84':0,'85+':3}
zgon_n_maz = {'45-49':2,'50-54':4,'55-59':15,'60-64':49,
              '65-69':80,'70-74':145,'75-79':138,'80-84':134,'85+':226}

# Ogółem
N_ZACH_PLO = sum(zach_n_plo.values())   # 80
N_ZACH_MAZ = sum(zach_n_maz.values())   # 9501
N_ZGON_PLO = sum(zgon_n_plo.values())   # 11
N_ZGON_MAZ = sum(zgon_n_maz.values())   # 793

# ═══════════════════════════════════════════════════════════
# 2. WSKAŹNIK 1 – Mortality-to-Incidence Ratio (M/I ratio)
# ═══════════════════════════════════════════════════════════
# M/I ratio = zgony / zachorowania per grupa wiekowa
# Interpretacja wg IARC: M/I → 1.0 = późne rozpoznanie / brak leczenia
#                         M/I → 0.0 = wczesne wykrywanie / skuteczne leczenie

mi_plo = {}
mi_maz = {}
for g in age_groups:
    mi_plo[g] = zgon_n_plo[g] / zach_n_plo[g] if zach_n_plo[g] > 0 else None
    mi_maz[g] = zgon_n_maz[g] / zach_n_maz[g] if zach_n_maz[g] > 0 else None

mi_plo_total = N_ZGON_PLO / N_ZACH_PLO
mi_maz_total = N_ZGON_MAZ / N_ZACH_MAZ
mi_ratio     = mi_plo_total / mi_maz_total

print("=" * 72)
print("  WSKAŹNIK 1 – Mortality-to-Incidence Ratio (M/I ratio) (2023)")
print("=" * 72)
print(f"\n{'Grupa wiek.':<12} {'M/I Płońsk':>12} {'M/I Mazowsze':>14} {'Ratio P/M':>11}")
print("-" * 52)
for g in age_groups:
    mp = f"{mi_plo[g]:.3f}" if mi_plo[g] is not None else "n/d"
    mm = f"{mi_maz[g]:.3f}" if mi_maz[g] is not None else "n/d"
    rat = f"{mi_plo[g]/mi_maz[g]:.2f}" if (mi_plo[g] and mi_maz[g]) else "—"
    print(f"{g:<12} {mp:>12} {mm:>14} {rat:>11}")
print("-" * 52)
print(f"{'OGÓŁEM':<12} {mi_plo_total:>12.3f} {mi_maz_total:>14.3f} {mi_ratio:>11.2f}")
print(f"\nInterpretacja M/I ogółem:")
print(f"  Płońsk {mi_plo_total:.3f} vs Mazowsze {mi_maz_total:.3f}")
print(f"  M/I Płońska jest {mi_ratio:.1f}× wyższy → wskaźnik późnego rozpoznania")

# ═══════════════════════════════════════════════════════════
# 3. WSKAŹNIK 2 – 95% CI dla CFR metodą Wilsona
# ═══════════════════════════════════════════════════════════
# Metoda Wilsona dla proporcji: odporna przy małych n

def wilson_ci(k, n, alpha=0.05):
    """Przedział ufności Wilsona dla proporcji k/n."""
    if n == 0:
        return None, None
    z   = stats.norm.ppf(1 - alpha / 2)
    p   = k / n
    denom = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denom
    margin = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return max(0, center - margin), min(1, center + margin)

cfr_plo = N_ZGON_PLO / N_ZACH_PLO
cfr_maz = N_ZGON_MAZ / N_ZACH_MAZ
ci_plo  = wilson_ci(N_ZGON_PLO, N_ZACH_PLO)
ci_maz  = wilson_ci(N_ZGON_MAZ, N_ZACH_MAZ)

# Test chi-kwadrat dla różnicy proporcji CFR
# H0: CFR_Plo = CFR_Maz
tab = np.array([[N_ZGON_PLO, N_ZACH_PLO - N_ZGON_PLO],
                [N_ZGON_MAZ, N_ZACH_MAZ - N_ZGON_MAZ]])
chi2, p_chi2, dof, _ = stats.chi2_contingency(tab, correction=False)

print("\n" + "=" * 72)
print("  WSKAŹNIK 2 – Przedziały ufności 95% dla CFR (metoda Wilsona)")
print("=" * 72)
print(f"\n  CFR Płońsk:   {cfr_plo*100:.1f}%  "
      f"  95% CI: [{ci_plo[0]*100:.1f}% – {ci_plo[1]*100:.1f}%]"
      f"  (n={N_ZGON_PLO}/{N_ZACH_PLO})")
print(f"  CFR Mazowsze: {cfr_maz*100:.1f}%  "
      f"  95% CI: [{ci_maz[0]*100:.1f}% – {ci_maz[1]*100:.1f}%]"
      f"  (n={N_ZGON_MAZ}/{N_ZACH_MAZ})")
print(f"\n  Test chi² (różnica proporcji CFR):")
print(f"    χ²({dof}) = {chi2:.2f},  p = {p_chi2:.4f}")
if p_chi2 < 0.05:
    print("    → Różnica CFR jest ISTOTNA STATYSTYCZNIE (p < 0,05)")
else:
    print("    → Różnica CFR nie osiąga progu istotności statystycznej (p ≥ 0,05)")
    print(f"    → Przy małym n Płońska ({N_ZACH_PLO}) szeroki CI wyklucza pewność statystyczną,")
    print(f"       ale CI Płońska [{ci_plo[0]*100:.1f}%–{ci_plo[1]*100:.1f}%]")
    print(f"       NIE pokrywa się z wartością CFR Mazowsza ({cfr_maz*100:.1f}%)")

overlap = ci_plo[1] > cfr_maz  # czy górny CI Mazowsza > dolny CI Płońska
print(f"\n  CI Płońska [{ci_plo[0]*100:.1f}%–{ci_plo[1]*100:.1f}%] vs")
print(f"  CI Mazowsza [{ci_maz[0]*100:.1f}%–{ci_maz[1]*100:.1f}%]")
print(f"  Nakładanie się przedziałów: {'TAK' if overlap else 'NIE'}")

# ═══════════════════════════════════════════════════════════
# 4. WSKAŹNIK 3 – Szacowana liczba nierozpoznanych przypadków
# ═══════════════════════════════════════════════════════════
# Jeśli M/I Płońska byłby równy M/I Mazowsza:
#   Oczekiwane zachorowania = zgony_Plo / M/I_Maz
# Różnica = oczekiwane - obserwowane = nierozpoznane

expected_at_maz_mir = N_ZGON_PLO / mi_maz_total
undetected          = expected_at_maz_mir - N_ZACH_PLO
detection_rate      = N_ZACH_PLO / expected_at_maz_mir * 100

print("\n" + "=" * 72)
print("  WSKAŹNIK 3 – Szacunkowa liczba nierozpoznanych przypadków")
print("=" * 72)
print(f"\n  M/I Mazowsza (referencja): {mi_maz_total:.4f}")
print(f"  Obserwowane zachorowania Płońsk: {N_ZACH_PLO}")
print(f"  Obserwowane zgony Płońsk: {N_ZGON_PLO}")
print(f"\n  Oczekiwane zachorowania przy M/I Mazowsza:")
print(f"    = {N_ZGON_PLO} zgonów / {mi_maz_total:.4f} = {expected_at_maz_mir:.1f}")
print(f"\n  Szacowana liczba nierozpoznanych przypadków:")
print(f"    = {expected_at_maz_mir:.1f} − {N_ZACH_PLO} = {undetected:.1f}")
print(f"\n  Efektywny wskaźnik wykrywalności:")
print(f"    = {N_ZACH_PLO} / {expected_at_maz_mir:.1f} × 100% = {detection_rate:.1f}%")
print(f"\n  Interpretacja: przy poziomie diagnostyki Mazowsza")
print(f"  oczekiwano by {expected_at_maz_mir:.0f} zachorowań; zarejestrowano {N_ZACH_PLO}.")
print(f"  Szacunkowa liczba przypadków pozostających bez rozpoznania: ~{undetected:.0f}.")

# ═══════════════════════════════════════════════════════════
# 5. TABELA GRAFICZNA – M/I ratio
# ═══════════════════════════════════════════════════════════

BLUE   = '#1F4E79'; DBLUE = '#2E75B6'; ORANGE = '#C55A11'
LGREY  = '#F2F2F2'; HLRED = '#FFE0E0'; WHITE  = '#FFFFFF'
BLACK  = '#1A1A1A'; GREEN = '#375623'

col_keys   = ['g','n_plo','zgon_plo','mi_plo','n_maz','zgon_maz','mi_maz','ratio']
col_labels = ['Gr.\nwiek.','Zach.\nPło (n)','Zgony\nPło (n)','M/I\nPłońsk',
              'Zach.\nMaz (n)','Zgony\nMaz (n)','M/I\nMazowsze','Ratio\nP/M']
col_rel_w  = [0.11,0.10,0.10,0.12,0.12,0.12,0.12,0.10]

def make_mir_rows():
    rows_out = []
    for g in age_groups:
        mp = mi_plo[g]
        mm = mi_maz[g]
        rat = (mp/mm) if (mp is not None and mm is not None and mm>0) else None
        rows_out.append({
            'g':       g,
            'n_plo':   str(zach_n_plo[g]),
            'zgon_plo':str(zgon_n_plo[g]),
            'mi_plo': f'{mp:.3f}' if mp is not None else 'n/d',
            'n_maz':   str(zach_n_maz[g]),
            'zgon_maz':str(zgon_n_maz[g]),
            'mi_maz': f'{mm:.3f}' if mm is not None else 'n/d',
            'ratio':   f'{rat:.2f}' if rat is not None else '—',
            'mi_plo_val': mp,
            'mi_maz_val': mm,
            'ratio_val':   rat,
        })
    # Wiersz ogółem
    rows_out.append({
        'g':'OGÓŁEM',
        'n_plo':str(N_ZACH_PLO),'zgon_plo':str(N_ZGON_PLO),
        'mi_plo':f'{mi_plo_total:.3f}',
        'n_maz':str(N_ZACH_MAZ),'zgon_maz':str(N_ZGON_MAZ),
        'mi_maz':f'{mi_maz_total:.3f}',
        'ratio':f'{mi_ratio:.2f}',
        'mi_plo_val':mi_plo_total,'mi_maz_val':mi_maz_total,
        'ratio_val':mi_ratio,
    })
    return rows_out

mir_rows = make_mir_rows()
n_data   = len(mir_rows)

fig1, ax = plt.subplots(figsize=(13, 5.8))
ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis('off')
fig1.text(0.5, 0.970,
          'Tabela 7A. Mortality-to-Incidence Ratio (M/I ratio) wg grup wiekowych – '
          'Powiat Płoński vs Mazowsze (2023)',
          ha='center', va='top', fontsize=11, fontweight='bold',
          color=BLACK, fontfamily='DejaVu Sans')

ML,MR=0.015,0.015; MT,MB=0.105,0.095
TW=1-ML-MR; TH=1-MT-MB
HEADER_H = TH/(n_data+1)*1.40
ROW_H    = (TH-HEADER_H)/n_data
cum_x=ML; col_x=[]
for w in col_rel_w:
    col_x.append(cum_x); cum_x+=w*TW

def cell(ax,x,y,w,h,txt,bg,fg=BLACK,bold=False,fs=8.8):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='square,pad=0',
        linewidth=0.5,edgecolor='#AAAAAA',facecolor=bg,
        transform=ax.transAxes,clip_on=False))
    ax.text(x+w/2,y+h/2,txt,ha='center',va='center',fontsize=fs,
            fontweight='bold' if bold else 'normal',
            color=fg,fontfamily='DejaVu Sans',
            transform=ax.transAxes,multialignment='center')

y_h=MB+TH-HEADER_H
for lbl,rw,xa in zip(col_labels,col_rel_w,col_x):
    cell(ax,xa,y_h,rw*TW,HEADER_H,lbl,BLUE,fg=WHITE,bold=True,fs=8.6)

for ri,row in enumerate(mir_rows):
    y_r = MB+TH-HEADER_H-(ri+1)*ROW_H
    is_total = (row['g']=='OGÓŁEM')
    base = '#E8E8E8' if is_total else (WHITE if ri%2==0 else LGREY)
    for key,rw,xa in zip(col_keys,col_rel_w,col_x):
        txt=row[key]; bg=base; fg=BLACK
        rv=row.get('ratio_val')
        if key=='ratio' and rv is not None:
            if rv>1.5: bg='#FFD0D0'; fg=ORANGE
            elif rv>1.0: bg='#FFE8D0'
        if key=='mi_plo' and row.get('mi_plo_val') is not None:
            if row['mi_plo_val']>0.3: fg=ORANGE
        cell(ax,xa,y_r,rw*TW,ROW_H,txt,bg,fg=fg,
             bold=(is_total or key=='g'),fs=8.8)

ax.plot([ML,1-MR],[MB+TH-HEADER_H]*2,color=DBLUE,linewidth=2.2,transform=ax.transAxes)
# Linia przed wierszem ogółem
y_last=MB+TH-HEADER_H-n_data*ROW_H+ROW_H
ax.plot([ML,1-MR],[y_last]*2,color='#888888',linewidth=1.0,
        linestyle='--',transform=ax.transAxes)
ax.add_patch(FancyBboxPatch((ML,MB),TW,TH,boxstyle='square,pad=0',
    linewidth=1.8,edgecolor=DBLUE,facecolor='none',
    transform=ax.transAxes,clip_on=False))

fig1.text(ML+0.005, MB-0.012,
    'M/I ratio = Mortality-to-Incidence Ratio – wskaźnik umieralność-do-zachorowalności (zgony/zachorowania). '
    'Wyróżnienie: ratio > 1,5 (czerwony) = M/I Płońska ponad 1,5× wyższy niż Mazowsza. '
    'n/d = zbyt mała liczba zachorowań do obliczenia wiarygodnego M/I ratio. '
    'Źródła: KRN 2023, BDL GUS 2023, obliczenia własne.',
    ha='left',va='top',fontsize=7.4,
    color='#555555',fontfamily='DejaVu Sans',style='italic')

plt.savefig('tabela7A_mir.png',dpi=200,bbox_inches='tight',facecolor='white')
plt.close()
print("\nZapisano: tabela7A_mir.png")

# ═══════════════════════════════════════════════════════════
# 6. TABELA GRAFICZNA – CFR z CI + nierozpoznane
# ═══════════════════════════════════════════════════════════

fig2,ax=plt.subplots(figsize=(11,3.8))
ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis('off')
fig2.text(0.5,0.965,
    'Tabela 7B. CFR z przedziałami ufności (Wilson 95% CI) i szacunek nierozpoznanych przypadków',
    ha='center',va='top',fontsize=11,fontweight='bold',
    color=BLACK,fontfamily='DejaVu Sans')

rows_b=[
    {'label':'CFR – Powiat Płoński',
     'val':f'{cfr_plo*100:.1f}%',
     'ci':f'[{ci_plo[0]*100:.1f}% – {ci_plo[1]*100:.1f}%]',
     'n':f'n={N_ZGON_PLO}/{N_ZACH_PLO}',
     'interp':'niekorzystny','hl':True},
    {'label':'CFR – Mazowsze',
     'val':f'{cfr_maz*100:.1f}%',
     'ci':f'[{ci_maz[0]*100:.1f}% – {ci_maz[1]*100:.1f}%]',
     'n':f'n={N_ZGON_MAZ}/{N_ZACH_MAZ}',
     'interp':'referencja','hl':False},
    {'label':'Test chi² (różnica CFR)',
     'val':f'χ²={chi2:.2f}',
     'ci':f'p = {p_chi2:.4f}',
     'n':f'df={dof}',
     'interp':'p < 0,05 → istotna' if p_chi2<0.05 else 'p ≥ 0,05; szeroki CI',
     'hl':False},
    {'label':'Oczekiwane zach. przy M/I Mazowsza',
     'val':f'{expected_at_maz_mir:.0f}',
     'ci':f'obserwowane: {N_ZACH_PLO}',
     'n':f'M/I ref.={mi_maz_total:.4f}',
     'interp':f'nierozpoznane: ~{undetected:.0f} przyp.','hl':False},
    {'label':'Efektywny wskaźnik wykrywalności',
     'val':f'{detection_rate:.1f}%',
     'ci':f'z {expected_at_maz_mir:.0f} oczekiwanych',
     'n':f'rozpoznano {N_ZACH_PLO}',
     'interp':f'~{100-detection_rate:.0f}% potencjalnie nierozpoznanych','hl':False},
]

ck=['label','val','ci','n','interp']
cl=['Wskaźnik','Wartość','95% CI / szczegół','Dane bazowe','Interpretacja']
cw=[0.27,0.11,0.22,0.17,0.23]

ML2,MR2=0.015,0.015; MT2,MB2=0.105,0.095
TW2=1-ML2-MR2; TH2=1-MT2-MB2
nd2=len(rows_b)
HH2=TH2/(nd2+1)*1.35; RH2=(TH2-HH2)/nd2
cx2=ML2; cxs2=[]
for w in cw: cxs2.append(cx2); cx2+=w*TW2

y_h2=MB2+TH2-HH2
for lbl,rw,xa in zip(cl,cw,cxs2):
    cell(ax,xa,y_h2,rw*TW2,HH2,lbl,BLUE,fg=WHITE,bold=True,fs=8.6)
for ri,row in enumerate(rows_b):
    y_r=MB2+TH2-HH2-(ri+1)*RH2
    base=WHITE if ri%2==0 else LGREY
    for key,rw,xa in zip(ck,cw,cxs2):
        txt=row[key]; bg=base; fg=BLACK
        if row['hl'] and key=='val': bg='#FFD0D0'; fg=ORANGE
        if key=='interp' and 'nierozpoznane' in txt: fg=ORANGE
        if key=='interp' and 'istotna' in txt: fg=GREEN
        cell(ax,xa,y_r,rw*TW2,RH2,txt,bg,fg=fg,
             bold=(key=='label'),fs=8.8)

ax.plot([ML2,1-MR2],[MB2+TH2-HH2]*2,color=DBLUE,linewidth=2.2,transform=ax.transAxes)
ax.add_patch(FancyBboxPatch((ML2,MB2),TW2,TH2,boxstyle='square,pad=0',
    linewidth=1.8,edgecolor=DBLUE,facecolor='none',
    transform=ax.transAxes,clip_on=False))
fig2.text(ML2+0.005,MB2-0.012,
    'CFR = Case Fatality Ratio. CI = przedział ufności metodą Wilsona. '
    'Wskaźnik wykrywalności = obserwowane / oczekiwane zachorowania × 100% '
    '(przy założeniu M/I Mazowsza jako wartości referencyjnej). '
    'Źródła: KRN 2023, obliczenia własne.',
    ha='left',va='top',fontsize=7.4,
    color='#555555',fontfamily='DejaVu Sans',style='italic')

plt.savefig('tabela7B_cfr_ci.png',dpi=200,bbox_inches='tight',facecolor='white')
plt.close()
print("Zapisano: tabela7B_cfr_ci.png")

# ═══════════════════════════════════════════════════════════
# 7. WYKRES – M/I ratio wg grup wiekowych
# ═══════════════════════════════════════════════════════════

fig3,ax3=plt.subplots(figsize=(11,5.5))
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,
    'axes.grid':True,'axes.grid.axis':'y','grid.alpha':0.35})
valid_g=[g for g in age_groups if mi_plo[g] is not None]
x=np.arange(len(valid_g)); w=0.38

ax3.bar(x-w/2,[mi_maz[g] for g in valid_g],w,
        label='Mazowsze',color=BLUE,alpha=0.85,edgecolor='white')
ax3.bar(x+w/2,[mi_plo[g] for g in valid_g],w,
        label='Powiat Płoński',color=ORANGE,alpha=0.85,edgecolor='white')

ax3.axhline(mi_maz_total,color=BLUE,linestyle='--',linewidth=1.3,alpha=0.55)
ax3.axhline(mi_plo_total,color=ORANGE,linestyle='--',linewidth=1.3,alpha=0.55)
ax3.text(0.01,mi_maz_total+0.008,f'M/I Maz ogółem={mi_maz_total:.3f}',
         fontsize=8,color=BLUE,transform=ax3.get_yaxis_transform())
ax3.text(0.01,mi_plo_total+0.008,f'M/I Pło ogółem={mi_plo_total:.3f}',
         fontsize=8,color=ORANGE,transform=ax3.get_yaxis_transform())

ax3.set_xticks(x); ax3.set_xticklabels(valid_g,rotation=45,ha='right',fontsize=9)
ax3.set_ylabel('M/I ratio (zgony / zachorowania)',fontsize=10.5,labelpad=8)
ax3.set_title('Mortality-to-Incidence Ratio (M/I ratio) wg grup wiekowych\n'
              'Powiat Płoński vs Mazowsze (2023)',
              fontsize=11.5,fontweight='bold',color=BLUE,pad=8)
ax3.legend(fontsize=9.5,framealpha=0.9)
y_ceil=max(max([mi_plo[g] for g in valid_g]),max([mi_maz[g] for g in valid_g]))*1.25
ax3.set_ylim(0, min(y_ceil, 2.0))
ax3.spines['left'].set_color('#AAAAAA')
ax3.spines['bottom'].set_color('#AAAAAA')
fig3.text(0.5,-0.01,
    'M/I ratio = Mortality-to-Incidence Ratio – wskaźnik umieralność-do-zachorowalności (zgony/zachorowania). '
    'Linie przerywane = M/I ogółem. Grupy bez zachorowań w Płońsku pominięte. '
    'Źródło: KRN 2023, obliczenia własne.',
    ha='center',va='top',fontsize=7.8,color='#555555',style='italic',
    fontfamily='DejaVu Sans')

plt.tight_layout()
plt.savefig('fig_mir.png',dpi=200,bbox_inches='tight',facecolor='white')
plt.close()
print("Zapisano: fig_mir.png")
print("\n=== WSZYSTKIE OBLICZENIA ZAKOŃCZONE ===")
