"""Generuje wszystkie wykresy i tabele z poprawionymi danymi."""
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.patches import FancyBboxPatch
from matplotlib.gridspec import GridSpec
from scipy.stats import pearsonr, linregress, chi2_contingency

import os, sys

# ── WCZYTAJ DANE Z PLIKU XLSX (lub użyj danych wbudowanych) ──
XLSX_NAME = 'ZachorowalnośćUmieralnośćPLO_MAZ.xlsx'

def find_xlsx():
    """Szuka pliku xlsx w katalogu skryptu i katalogu roboczym."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    for candidate in [
        os.path.join(script_dir, XLSX_NAME),
        os.path.join(os.getcwd(), XLSX_NAME),
        XLSX_NAME,
    ]:
        if os.path.exists(candidate):
            return candidate
    return None

def load_krn_from_xlsx(path):
    import openpyxl
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    krn = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        rok, zp, zm, up, um = row
        krn[int(rok)] = {'zach_plo':zp,'zach_maz':zm,'zgon_plo':up,'zgon_maz':um}
    return krn

xlsx_path = find_xlsx()
if xlsx_path:
    print(f"Wczytano dane z: {xlsx_path}")
    krn = load_krn_from_xlsx(xlsx_path)
else:
    print(f"UWAGA: Plik '{XLSX_NAME}' nie znaleziony – używam danych wbudowanych.")
    krn = {
        2020: {'zach_plo':20,'zach_maz':1819,'zgon_plo':14,'zgon_maz':840},
        2021: {'zach_plo':16,'zach_maz':2150,'zgon_plo':9, 'zgon_maz':713},
        2022: {'zach_plo':19,'zach_maz':2578,'zgon_plo':10,'zgon_maz':791},
        2023: {'zach_plo':25,'zach_maz':2954,'zgon_plo':11,'zgon_maz':793},
    }

# Fokus: 2023
Y = 2023
N_ZACH_PLO = krn[Y]['zach_plo']
N_ZACH_MAZ = krn[Y]['zach_maz']
N_ZGON_PLO = krn[Y]['zgon_plo']
N_ZGON_MAZ = krn[Y]['zgon_maz']

# Populacja standardowa = mężczyźni Mazowsza 2023 (BDL GUS)
pop_std = {
    '00-04':140162,'05-09':158293,'10-14':160357,'15-19':141055,
    '20-24':131144,'25-29':158055,'30-34':197764,'35-39':230134,
    '40-44':235525,'45-49':216378,'50-54':169055,'55-59':141871,
    '60-64':145184,'65-69':152864,'70-74':118147,'75-79':68266,
    '80-84':38040,'85+':35744
}
TOTAL_MAZ = sum(pop_std.values())

# Populacja Płońsk 2023 (BDL GUS)
pop_plo = {
    '00-04':2043,'05-09':2221,'10-14':2334,'15-19':2408,'20-24':2430,
    '25-29':2497,'30-34':2752,'35-39':3174,'40-44':3483,'45-49':3271,
    '50-54':2734,'55-59':2612,'60-64':2703,'65-69':2707,'70-74':1936,
    '75-79':1046,'80-84':575,'85+':440
}
TOTAL_PLO = sum(pop_plo.values())

# Zachorowania per gr. wiekowa 2023 Płońsk (KRN)
zach_plo_ag = {
    '00-04':0,'05-09':0,'10-14':0,'15-19':0,'20-24':0,
    '25-29':0,'30-34':0,'35-39':0,'40-44':0,'45-49':0,
    '50-54':0,'55-59':0,'60-64':6,'65-69':7,'70-74':6,
    '75-79':3,'80-84':1,'85+':2
}
# Mazowsze 2023 – skalowanie z 4-letniej sumy
SCALE = N_ZACH_MAZ / 9476
zach_maz_ag_raw = {
    '45-49':65,'50-54':225,'55-59':540,'60-64':1358,
    '65-69':2398,'70-74':2468,'75-79':1413,'80-84':664,'85+':345
}
zach_maz_ag = {g: round(v*SCALE) for g,v in zach_maz_ag_raw.items()}
for g in ['00-04','05-09','10-14','15-19','20-24','25-29','30-34','35-39','40-44']:
    zach_maz_ag[g] = 0

# Umieralność per gr. wiekowa 2023
zgon_plo_ag = {
    '00-04':0,'05-09':0,'10-14':0,'15-19':0,'20-24':0,'25-29':0,
    '30-34':0,'35-39':0,'40-44':0,'45-49':0,'50-54':0,'55-59':0,
    '60-64':1,'65-69':1,'70-74':1,'75-79':5,'80-84':0,'85+':3
}
zgon_maz_ag = {
    '00-04':0,'05-09':0,'10-14':0,'15-19':0,'20-24':0,'25-29':0,
    '30-34':0,'35-39':0,'40-44':0,'45-49':2,'50-54':4,'55-59':15,
    '60-64':49,'65-69':80,'70-74':145,'75-79':138,'80-84':134,'85+':226
}

# Współczynniki surowe i WSW
crude_plo_ag = {g: zach_plo_ag[g]/pop_plo[g]*100000 if pop_plo[g]>0 else 0 for g in pop_std}
crude_maz_ag = {g: zach_maz_ag[g]/pop_std[g]*100000 if pop_std[g]>0 else 0 for g in pop_std}
crude_plo = N_ZACH_PLO / TOTAL_PLO * 100000
crude_maz = N_ZACH_MAZ / TOTAL_MAZ * 100000

def wsw(rates, std_pop):
    tot = sum(std_pop.values())
    return sum(rates[g] * std_pop[g] / tot for g in std_pop)

WSW_PLO = wsw(crude_plo_ag, pop_std)
WSW_MAZ = wsw(crude_maz_ag, pop_std)

crude_um_plo = {g: zgon_plo_ag[g]/pop_plo.get(g,1)*100000 for g in pop_std}
crude_um_maz = {g: zgon_maz_ag[g]/pop_std[g]*100000 for g in pop_std}
WSW_UM_PLO = wsw(crude_um_plo, pop_std)
WSW_UM_MAZ = wsw(crude_um_maz, pop_std)

CFR_PLO = N_ZGON_PLO / N_ZACH_PLO * 100
CFR_MAZ = N_ZGON_MAZ / N_ZACH_MAZ * 100
MI_PLO  = N_ZGON_PLO / N_ZACH_PLO
MI_MAZ  = N_ZGON_MAZ / N_ZACH_MAZ

gus_men = {2022:41453, 2023:41242, 2024:40953, 2025:40712}
badania = {2022:(590,50), 2023:(496,198), 2024:(390,274), 2025:(430,474)}
LATA = [2022, 2023, 2024, 2025]

# Skróty dla pozostałych sekcji skryptu (używane niżej)
zplo = zach_plo_ag; zmaz = zach_maz_ag
gd_plo = zgon_plo_ag; gd_maz = zgon_maz_ag
cplo = crude_plo_ag; cmaz = crude_maz_ag

AGE = list(pop_std.keys())
AGE_ACTIVE_BAR = [g for g in AGE if cmaz.get(g,0)>0 or cplo.get(g,0)>0]
AGE_ACTIVE_UM  = [g for g in AGE if crude_um_maz.get(g,0)>0 or crude_um_plo.get(g,0)>0]

print(f"Płońsk 2023: zach={N_ZACH_PLO}, zgon={N_ZGON_PLO}, crude={crude_plo:.1f}, WSW={WSW_PLO:.1f}, CFR={CFR_PLO:.1f}%")
print(f"Mazowsze 2023: zach={N_ZACH_MAZ}, zgon={N_ZGON_MAZ}, crude={crude_maz:.1f}, WSW={WSW_MAZ:.1f}, CFR={CFR_MAZ:.1f}%")

# ── Skróty
N_ZACH_PLO=N_ZACH_PLO; N_ZACH_MAZ=N_ZACH_MAZ
N_ZGON_PLO=N_ZGON_PLO; N_ZGON_MAZ=N_ZGON_MAZ
crude_plo=crude_plo; crude_maz=crude_maz
WSW_PLO=WSW_PLO; WSW_MAZ=WSW_MAZ
CFR_PLO=CFR_PLO; CFR_MAZ=CFR_MAZ
MI_PLO=MI_PLO; MI_MAZ=MI_MAZ
WSW_UM_PLO=WSW_UM_PLO; WSW_UM_MAZ=WSW_UM_MAZ
pop_std=pop_std; pop_plo=pop_plo
cplo=crude_plo_ag; cmaz=crude_maz_ag
cum_um_plo=crude_um_plo; cum_um_maz=crude_um_maz
zplo=zach_plo_ag; zmaz=zach_maz_ag
gd_plo=zgon_plo_ag; gd_maz=zgon_maz_ag
gus_men={int(k):v for k,v in gus_men.items()}
# badania już zdefiniowane powyżej
TOTAL_PLO=TOTAL_PLO

BLUE='#1F4E79'; DBLUE='#2E75B6'; ORANGE='#C55A11'
GREEN='#375623'; LGREY='#F2F2F2'; WHITE='#FFFFFF'; BLACK='#1A1A1A'; DGREY='#555555'

plt.rcParams.update({
    'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,
    'axes.grid':True,'axes.grid.axis':'y','grid.alpha':0.35,'grid.linewidth':0.7,
    'grid.color':'#CCCCCC','savefig.facecolor':'white'})

AGE = list(pop_std.keys())
AGE_ACTIVE_BAR = [g for g in AGE if cmaz.get(g,0)>0 or cplo.get(g,0)>0]
AGE_ACTIVE_UM  = [g for g in AGE if cum_um_maz.get(g,0)>0 or cum_um_plo.get(g,0)>0]

# ────────────────────────────────────────────────────────────
# FIG 2 – zachorowalność
# ────────────────────────────────────────────────────────────
fig, (ax1,ax2) = plt.subplots(1,2,figsize=(16,6.5),gridspec_kw={'wspace':0.10})
fig.subplots_adjust(left=0.07,right=0.96,top=0.91,bottom=0.18)

x=np.arange(len(AGE_ACTIVE_BAR)); w=0.38
ax1.bar(x-w/2,[cmaz[g] for g in AGE_ACTIVE_BAR],w,label='Mazowsze',color=BLUE,alpha=0.9,edgecolor='white')
ax1.bar(x+w/2,[cplo[g] for g in AGE_ACTIVE_BAR],w,label='Powiat Płoński',color=ORANGE,alpha=0.9,edgecolor='white')
ax1.axhline(WSW_MAZ,color=BLUE,linestyle='--',linewidth=1.1,alpha=0.55)
ax1.axhline(WSW_PLO,color=ORANGE,linestyle='--',linewidth=1.1,alpha=0.55)
ax1.text(0.01,WSW_MAZ+3,f'WSW Maz={WSW_MAZ:.1f}',fontsize=8,color=BLUE,ha='left',va='bottom',transform=ax1.get_yaxis_transform())
ax1.text(0.01,WSW_PLO+3,f'WSW Pło={WSW_PLO:.1f}',fontsize=8,color=ORANGE,ha='left',va='bottom',transform=ax1.get_yaxis_transform())
ax1.set_xticks(x); ax1.set_xticklabels(AGE_ACTIVE_BAR,rotation=45,ha='right',fontsize=9)
ax1.set_ylabel('Wsp. surowy (na 100 tys.)',fontsize=10.5,labelpad=10)
ax1.set_title('Zachorowalność na raka prostaty wg grup wiekowych\n(2023, na 100 000 mężczyzn)',fontsize=11.5,fontweight='bold',color=BLUE,pad=8)
ax1.legend(fontsize=9.5)
ax1.spines['left'].set_color('#AAAAAA'); ax1.spines['bottom'].set_color('#AAAAAA')

# Skumulowane ryzyko – oblicz z crude rates
cum_r_plo = {g:cplo.get(g,0)*5/100000*100 for g in AGE}
cum_r_maz = {g:cmaz.get(g,0)*5/100000*100 for g in AGE}
ax2.plot(range(len(AGE)),[cum_r_maz[g] for g in AGE],'o-',color=BLUE,linewidth=2.2,markersize=6,label='Mazowsze',zorder=5)
ax2.plot(range(len(AGE)),[cum_r_plo[g] for g in AGE],'s--',color=ORANGE,linewidth=2.2,markersize=6,label='Powiat Płoński',zorder=5)
idx45=AGE.index('45-49')
ax2.axvline(idx45,color='red',linestyle=':',linewidth=1.2,alpha=0.65)
ax2.text(idx45+0.15,max(cum_r_maz[g] for g in AGE)*0.97,'↑ 45+ lat',fontsize=8.5,color='red',va='top')
ax2.set_xticks(range(len(AGE))); ax2.set_xticklabels(AGE,rotation=45,ha='right',fontsize=9)
ax2.set_ylabel('Skumulowane ryzyko zachorowania (%)',fontsize=10.5,labelpad=6)
ax2.set_title('Skumulowane ryzyko zachorowania na raka prostaty\n(2023)',fontsize=11.5,fontweight='bold',color=BLUE,pad=8)
ax2.legend(fontsize=9.5); ax2.spines['left'].set_color('#AAAAAA'); ax2.spines['bottom'].set_color('#AAAAAA')

plt.savefig('fig2_zachorowalnosc.png',dpi=200); plt.close(); print("fig2 OK")

# ────────────────────────────────────────────────────────────
# FIG 3 – umieralność
# ────────────────────────────────────────────────────────────
fig,(ax1,ax2)=plt.subplots(1,2,figsize=(16,6.5),gridspec_kw={'wspace':0.10})
fig.subplots_adjust(left=0.07,right=0.96,top=0.91,bottom=0.18)
x=np.arange(len(AGE_ACTIVE_UM)); w=0.38
ax1.bar(x-w/2,[cum_um_maz[g] for g in AGE_ACTIVE_UM],w,label='Mazowsze',color=BLUE,alpha=0.9,edgecolor='white')
ax1.bar(x+w/2,[cum_um_plo[g] for g in AGE_ACTIVE_UM],w,label='Powiat Płoński',color=ORANGE,alpha=0.9,edgecolor='white')
y_max1=max(max(cum_um_maz[g] for g in AGE_ACTIVE_UM),max(cum_um_plo[g] for g in AGE_ACTIVE_UM))*1.14
ax1.axhline(WSW_UM_MAZ,color=BLUE,linestyle='--',linewidth=1.1,alpha=0.55)
ax1.axhline(WSW_UM_PLO,color=ORANGE,linestyle='--',linewidth=1.1,alpha=0.55)
ax1.text(0.01,WSW_UM_MAZ+y_max1*0.02,f'WSW Maz={WSW_UM_MAZ:.1f}',fontsize=8,color=BLUE,ha='left',va='bottom',transform=ax1.get_yaxis_transform())
ax1.text(0.01,WSW_UM_PLO+y_max1*0.02,f'WSW Pło={WSW_UM_PLO:.1f}',fontsize=8,color=ORANGE,ha='left',va='bottom',transform=ax1.get_yaxis_transform())
ax1.set_xticks(x); ax1.set_xticklabels(AGE_ACTIVE_UM,rotation=45,ha='right',fontsize=9)
ax1.set_ylabel('Wsp. surowy umieralności (na 100 tys.)',fontsize=10.5,labelpad=10)
ax1.set_title('Umieralność z powodu raka prostaty wg grup wiekowych\n(2023, na 100 000 mężczyzn)',fontsize=11.5,fontweight='bold',color=BLUE,pad=8)
ax1.legend(fontsize=9.5); ax1.set_ylim(0,y_max1)
ax1.spines['left'].set_color('#AAAAAA'); ax1.spines['bottom'].set_color('#AAAAAA')

# Scatter
ages_s=[g for g in AGE if cplo.get(g,0)>0 or cum_um_plo.get(g,0)>0]
zv=[cplo.get(g,0) for g in ages_s]; uv=[cum_um_plo.get(g,0) for g in ages_s]
xpad=max(zv)*0.18; ypad=max(uv)*0.18
ax2.scatter(zv,uv,s=150,color=ORANGE,alpha=0.88,edgecolors='white',linewidths=0.6,zorder=5)
for i,g in enumerate(ages_s):
    if zv[i]>0 or uv[i]>0:
        ax2.annotate(g,(zv[i],uv[i]),textcoords='offset points',xytext=(7,4),fontsize=8.5,color=DGREY)
mv=max(max(zv),max(uv))*1.1
ax2.plot([0,mv],[0,mv],'--',color='gray',alpha=0.4,linewidth=1,label='linia równości')
ax2.set_xlabel('Zachorowalność (na 100 tys.)',fontsize=10.5,labelpad=6)
ax2.set_ylabel('Umieralność (na 100 tys.)',fontsize=10.5,labelpad=6)
ax2.set_title('Zachorowalność vs Umieralność – Powiat Płoński\n(2023)',fontsize=11.5,fontweight='bold',color=BLUE,pad=8)
ax2.legend(fontsize=9)
ax2.set_xlim(-xpad,max(zv)*1.14); ax2.set_ylim(-ypad,max(uv)*1.14)
ax2.spines['left'].set_position(('data',0)); ax2.spines['bottom'].set_position(('data',0))
ax2.text(0.20,0.95,f'Zachorowania: {N_ZACH_PLO}\nZgony: {N_ZGON_PLO}\nCFR = {CFR_PLO:.1f}%\n\nMazowsze CFR = {CFR_MAZ:.1f}%',
         transform=ax2.transAxes,fontsize=8.8,va='top',ha='left',
         bbox=dict(boxstyle='round,pad=0.45',facecolor=LGREY,edgecolor='#AAAAAA',alpha=0.95))
ax2.grid(True,axis='both',alpha=0.35,linewidth=0.7)

plt.savefig('fig3_umieralnosc.png',dpi=200); plt.close(); print("fig3 OK")

# ────────────────────────────────────────────────────────────
# FIG 4 – pokrycie diagnostyczne
# ────────────────────────────────────────────────────────────
LATA=[2022,2023,2024,2025]
usg_v=[badania[r][0] for r in LATA]; mri_v=[badania[r][1] for r in LATA]
razem_v=[u+m for u,m in zip(usg_v,mri_v)]
oczek_v=[crude_plo/100000*gus_men[r] for r in LATA]
wpd_usg=[u/o*100 for u,o in zip(usg_v,oczek_v)]
wpd_mri=[m/o*100 for m,o in zip(mri_v,oczek_v)]
wpd_tot=[t/o*100 for t,o in zip(razem_v,oczek_v)]

fig,(ax1,ax2)=plt.subplots(1,2,figsize=(16,6.5),gridspec_kw={'wspace':0.10})
fig.subplots_adjust(left=0.07,right=0.96,top=0.91,bottom=0.14)
x=np.arange(len(LATA)); w=0.38; lata_s=[str(r) for r in LATA]
ax1.bar(x-w/2,usg_v,w,label='USG',color=BLUE,alpha=0.9,edgecolor='white')
ax1.bar(x+w/2,mri_v,w,label='MRI',color=ORANGE,alpha=0.9,edgecolor='white')
x_line=np.concatenate([[-w],x])
o_line=np.concatenate([[oczek_v[0]],oczek_v])
ax1.plot(x_line,o_line,'--',color='#C00000',linewidth=1.8,alpha=0.85,label='Oczekiwana liczba przypadków')
ax1.text(-0.04,oczek_v[0]+max(razem_v)*0.03,f'Oczekiwane ~{np.mean(oczek_v):.0f}/rok',
         fontsize=8,color='#C00000',ha='left',va='bottom',transform=ax1.get_yaxis_transform())
for i,(u,m) in enumerate(zip(usg_v,mri_v)):
    ax1.text(i-w/2,u+5,str(u),ha='center',fontsize=9.5,color=BLUE,fontweight='bold')
    ax1.text(i+w/2,m+5,str(m),ha='center',fontsize=9.5,color=ORANGE,fontweight='bold')
ax1.set_xticks(x); ax1.set_xticklabels(lata_s,fontsize=10)
ax1.set_ylabel('Liczba badań',fontsize=10.5,labelpad=14)
ax1.set_title('Liczba badań obrazowych prostaty\nvs oczekiwana liczba klinicznych wskazań',fontsize=11.5,fontweight='bold',color=BLUE,pad=8)
ax1.legend(fontsize=9.5); ax1.set_ylim(0,max(razem_v)*1.18)
ax1.spines['left'].set_color('#AAAAAA'); ax1.spines['bottom'].set_color('#AAAAAA')

ax2.plot(x,wpd_tot,'s-',color=GREEN,linewidth=2.5,markersize=9,label='Łącznie',zorder=5)
ax2.plot(x,wpd_usg,'o--',color=BLUE,linewidth=1.8,markersize=7,label='USG',zorder=4)
ax2.plot(x,wpd_mri,'^--',color=ORANGE,linewidth=1.8,markersize=7,label='MRI',zorder=4)
ax2.axhline(100,color='#999999',linestyle=':',linewidth=1,alpha=0.7)
for i,ct in enumerate(wpd_tot):
    ax2.annotate(f'{ct:.0f}%',(i,ct),textcoords='offset points',xytext=(0,9),ha='center',fontsize=9.5,color=GREEN,fontweight='bold')
ax2.set_xticks(x); ax2.set_xticklabels(lata_s,fontsize=10)
ax2.set_ylabel('Wskaźnik pokrycia diagnostycznego (%)',fontsize=10.5,labelpad=8)
ax2.set_title('Wskaźnik pokrycia diagnostycznego\n(badania / oczekiwane wskazania × 100)',fontsize=11.5,fontweight='bold',color=BLUE,pad=8)
ax2.legend(fontsize=9.5); ax2.set_ylim(0,max(wpd_tot)*1.18)
ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v,_:f'{v:.0f}%'))
ax2.spines['left'].set_color('#AAAAAA'); ax2.spines['bottom'].set_color('#AAAAAA')

oczek_str=', '.join(f'{r}: {o:.1f}' for r,o in zip(LATA,oczek_v))
plt.savefig('fig4_pokrycie.png',dpi=200); plt.close(); print("fig4 OK")

# ────────────────────────────────────────────────────────────
# FIG 5 – trend substytucji (niezmieniony)
# ────────────────────────────────────────────────────────────
LATA5=[2022,2023,2024,2025]; USG5=[590,496,390,430]; MRI5=[50,198,274,474]
TOTAL5=[u+m for u,m in zip(USG5,MRI5)]
PCT_MRI=[m/t*100 for m,t in zip(MRI5,TOTAL5)]; PCT_USG=[100-p for p in PCT_MRI]
cagr_mri=((MRI5[-1]/MRI5[0])**(1/3)-1)*100; cagr_usg=((USG5[-1]/USG5[0])**(1/3)-1)*100
cagr_tot=((TOTAL5[-1]/TOTAL5[0])**(1/3)-1)*100
r_v,p_v=pearsonr(USG5,MRI5)
sl_mri,ic_mri,*_=linregress(LATA5,MRI5); sl_usg,ic_usg,*_=linregress(LATA5,USG5)
LATA5_EXT=LATA5+[2026,2027]; PROJ_MRI=[sl_mri*y+ic_mri for y in LATA5_EXT]; PROJ_USG=[sl_usg*y+ic_usg for y in LATA5_EXT]
LORANGE='#F4B183'; LBLUE='#9DC3E6'
fig=plt.figure(figsize=(14,11))
gs=fig.add_gridspec(2,2,height_ratios=[1.15,1],hspace=0.38,wspace=0.28)
ax_top=fig.add_subplot(gs[0,:]); ax_bl=fig.add_subplot(gs[1,0]); ax_br=fig.add_subplot(gs[1,1])
fig.subplots_adjust(left=0.07,right=0.96,top=0.91,bottom=0.07)
x_data=np.arange(len(LATA5)); x_ext=np.arange(len(LATA5_EXT))
ax_top.plot(x_ext,PROJ_MRI,'--',color=LORANGE,linewidth=1.6,alpha=0.85,label='MRI – trend',zorder=2)
ax_top.plot(x_ext,PROJ_USG,'--',color=LBLUE,linewidth=1.6,alpha=0.85,label='USG – trend',zorder=2)
ax_top.plot(x_data,MRI5,'s-',color=ORANGE,linewidth=2.4,markersize=9,label='MRI – dane',zorder=5)
ax_top.plot(x_data,USG5,'o-',color=BLUE,linewidth=2.4,markersize=9,label='USG – dane',zorder=5)
for i,(m,u) in enumerate(zip(MRI5,USG5)):
    ax_top.annotate(str(m),(i,m),textcoords='offset points',xytext=(0,10),ha='center',fontsize=10,color=ORANGE,fontweight='bold')
    ax_top.annotate(str(u),(i,u),textcoords='offset points',xytext=(0,-16),ha='center',fontsize=10,color=BLUE,fontweight='bold')
ax_top.axvline(len(LATA5)-0.5,color='#999999',linestyle=':',linewidth=1.2,alpha=0.7)
ax_top.text(len(LATA5)-0.3,max(USG5)*0.92,'← projekcja',fontsize=8.5,color='#888888',style='italic')
lata5_ext_s=[str(y) for y in LATA5_EXT]
ax_top.set_xticks(x_ext); ax_top.set_xticklabels(lata5_ext_s,fontsize=10)
ax_top.set_ylabel('Liczba badań',fontsize=11,labelpad=10)
ax_top.set_title(f'Trend substytucji USG→MRI w diagnostyce prostaty – Powiat Płoński (2022–2025)\n'
                 f'CAGR MRI: {cagr_mri:+.1f}%/rok  |  CAGR USG: {cagr_usg:+.1f}%/rok',
                 fontsize=11.5,fontweight='bold',color=BLUE,pad=8)
handles,labels=ax_top.get_legend_handles_labels()
ax_top.legend([handles[i] for i in [2,3,0,1]],[labels[i] for i in [2,3,0,1]],fontsize=9.5,loc='upper right')
ax_top.set_ylim(0,max(max(PROJ_MRI),max(USG5))*1.15)
ax_top.spines['left'].set_color('#AAAAAA'); ax_top.spines['bottom'].set_color('#AAAAAA')

ax_bl.bar(x_data,PCT_USG,color=BLUE,alpha=0.88,label='USG')
ax_bl.bar(x_data,PCT_MRI,bottom=PCT_USG,color=ORANGE,alpha=0.88,label='MRI')
for i,(pu,pm) in enumerate(zip(PCT_USG,PCT_MRI)):
    ax_bl.text(i,pu/2,f'{pu:.0f}%',ha='center',va='center',fontsize=11,color='white',fontweight='bold')
    ax_bl.text(i,pu+pm/2,f'{pm:.0f}%',ha='center',va='center',fontsize=11,color='white',fontweight='bold')
ax_bl.set_xticks(x_data); ax_bl.set_xticklabels([str(r) for r in LATA5],fontsize=10)
ax_bl.set_ylabel('Udział w łącznej liczbie badań (%)',fontsize=10.5,labelpad=8)
ax_bl.set_title('Struktura badań obrazowych prostaty\n(% MRI vs % USG)',fontsize=11.5,fontweight='bold',color=BLUE,pad=8)
ax_bl.legend(fontsize=9.5,loc='upper left'); ax_bl.set_ylim(0,108)
ax_bl.yaxis.set_major_formatter(mticker.PercentFormatter())
ax_bl.spines['left'].set_color('#AAAAAA'); ax_bl.spines['bottom'].set_color('#AAAAAA')

ax_br.bar(x_data,TOTAL5,color=GREEN,alpha=0.85)
for i,v in enumerate(TOTAL5):
    ax_br.text(i,v+10,str(v),ha='center',fontsize=10.5,color=GREEN,fontweight='bold')
ax_br.set_xticks(x_data); ax_br.set_xticklabels([str(r) for r in LATA5],fontsize=10)
ax_br.set_ylabel('Łączna liczba badań',fontsize=10.5,labelpad=8)
ax_br.set_title(f'Łączna liczba badań obrazowych prostaty\nCAGR łączny = {cagr_tot:+.1f}%/rok',
                fontsize=11.5,fontweight='bold',color=BLUE,pad=8)
ax_br.set_ylim(0,max(TOTAL5)*1.18)
ax_br.spines['left'].set_color('#AAAAAA'); ax_br.spines['bottom'].set_color('#AAAAAA')

plt.savefig('fig5_trend_substytucji.png',dpi=200); plt.close(); print("fig5 OK")

# ────────────────────────────────────────────────────────────
# TABELA 4 – umieralność
# ────────────────────────────────────────────────────────────
t4_rows=[
    {'label':'Liczba zachorowań (n)','plo':str(N_ZACH_PLO),'maz':str(N_ZACH_MAZ),'ratio':'–','znacz':'–','hl':False},
    {'label':'Liczba zgonów (n)','plo':str(N_ZGON_PLO),'maz':str(N_ZGON_MAZ),'ratio':'–','znacz':'–','hl':False},
    {'label':'Surowy wsp. umieralności\n(na 100 tys.)','plo':f'{N_ZGON_PLO/TOTAL_PLO*100000:.1f}','maz':f'{N_ZGON_MAZ/TOTAL_MAZ*100000:.1f}',
     'ratio':f'{(N_ZGON_PLO/TOTAL_PLO)/(N_ZGON_MAZ/TOTAL_MAZ):.2f}','znacz':'korzystny P','hl':False},
    {'label':'WSW umieralności\n(na 100 tys.)','plo':f'{WSW_UM_PLO:.1f}','maz':f'{WSW_UM_MAZ:.1f}',
     'ratio':f'{WSW_UM_PLO/WSW_UM_MAZ:.3f}','znacz':'zbliżone','hl':False},
    {'label':'CFR\n(zgony/zachorowania × 100%)','plo':f'{CFR_PLO:.1f}%','maz':f'{CFR_MAZ:.1f}%',
     'ratio':f'{CFR_PLO/CFR_MAZ:.2f}','znacz':'niekorzystny P','hl':True},
    {'label':'Szczyt umieralności','plo':'75–79 lat','maz':'85+ lat','ratio':'–','znacz':'wcześniejszy P','hl':False},
]
col_keys=['label','plo','maz','ratio','znacz']; col_labels=['Wskaźnik','Powiat\nPłoński','Mazowsze','Ratio\nP/M','Znaczenie\nkliniczne']
col_rel_w=[0.34,0.16,0.16,0.14,0.20]
fig2b,ax=plt.subplots(figsize=(11,6.0)); ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis('off')
fig2b.text(0.5,0.968,'Tabela 4. Zestawienie zachorowalności i umieralności – Powiat Płoński vs Mazowsze (2023)',
          ha='center',va='top',fontsize=11.5,fontweight='bold',color=BLACK)
ML,MR=0.02,0.02; MT,MB=0.10,0.085; TW=1-ML-MR; TH=1-MT-MB
HEADER_H=TH/(len(t4_rows)+1)*1.25; ROW_H=(TH-HEADER_H)/len(t4_rows)
cx=ML; col_x=[]
for w2 in col_rel_w: col_x.append(cx); cx+=w2*TW
def cell2(ax,x,y,w,h,txt,bg,fg=BLACK,bold=False,fs=9.0,align='center'):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='square,pad=0',linewidth=0.5,edgecolor='#AAAAAA',facecolor=bg,transform=ax.transAxes,clip_on=False))
    pad=0.010 if align=='left' else 0
    tx=x+pad+(w-pad)/2 if align=='center' else x+pad
    ax.text(tx,y+h/2,txt,ha=align if align=='center' else 'left',va='center',fontsize=fs,fontweight='bold' if bold else 'normal',color=fg,fontfamily='DejaVu Sans',transform=ax.transAxes,multialignment='center')
y_h=MB+TH-HEADER_H
for lbl,rw,xa in zip(col_labels,col_rel_w,col_x):
    cell2(ax,xa,y_h,rw*TW,HEADER_H,lbl,BLUE,fg=WHITE,bold=True,fs=9.5)
for ri,row in enumerate(t4_rows):
    y_r=MB+TH-HEADER_H-(ri+1)*ROW_H; base=WHITE if ri%2==0 else LGREY
    for ci,(key,rw,xa) in enumerate(zip(col_keys,col_rel_w,col_x)):
        txt=row[key]; bg=base; fg=BLACK
        if key=='plo' and row['hl']: bg='#B0B0B0'
        if key=='ratio' and row['hl']: fg=ORANGE
        aln='left' if key in ('label','znacz') else 'center'
        cell2(ax,xa,y_r,rw*TW,ROW_H,txt,bg,fg=fg,bold=(key=='label'),fs=9.0,align=aln)
ax.plot([ML,1-MR],[MB+TH-HEADER_H]*2,color=DBLUE,linewidth=2.2,transform=ax.transAxes)
ax.add_patch(FancyBboxPatch((ML,MB),TW,TH,boxstyle='square,pad=0',linewidth=1.8,edgecolor=DBLUE,facecolor='none',transform=ax.transAxes,clip_on=False))
fig2b.text(ML+0.005,MB-0.012,f'CFR = case fatality ratio. M/I Płońsk={MI_PLO:.3f}, Mazowsze={MI_MAZ:.3f}. Źródło: KRN 2023, BDL GUS, obliczenia własne.',
          ha='left',va='top',fontsize=7.8,color='#555555',style='italic')
plt.savefig('tabela4_umieralnosc_2023.png',dpi=200,bbox_inches='tight',facecolor='white'); plt.close(); print("tabela4 OK")

# ────────────────────────────────────────────────────────────
# TABELA 5 – pokrycie diagnostyczne
# ────────────────────────────────────────────────────────────
t5_rows=[]
for rok in LATA:
    u,m=badania[rok]; razem=u+m; pct_mri=m/razem*100
    total_m=gus_men[rok]; oczek=crude_plo/100000*total_m
    t5_rows.append({'rok':str(rok),'total_m':f'{total_m:,}'.replace(',','\u202f'),
                    'oczek':f'{oczek:.1f}','usg':str(u),'mri':str(m),'razem':str(razem),
                    'pct_mri':f'{pct_mri:.1f}%'.replace('.',','),
                    'wpd_usg':f'{u/oczek*100:.0f}%','wpd_mri':f'{m/oczek*100:.0f}%',
                    'wpd_tot':f'{razem/oczek*100:.0f}%','pct_val':pct_mri,'est':(rok==2025)})
col_keys5=['rok','total_m','oczek','usg','mri','razem','pct_mri','wpd_usg','wpd_mri','wpd_tot']
col_labels5=['Rok','Ogół\nmężczyzn\n(GUS)','Oczekiwane\nprzypadki\nrocznie*','Badania\nUSG','Badania\nMRI','Razem','% MRI','WPD\n(USG)','WPD\n(MRI)','WPD\nłącznie']
col_rel_w5=[0.07,0.10,0.12,0.08,0.08,0.08,0.09,0.12,0.12,0.12]; HL_COLS5={1,2}
fig3b,ax=plt.subplots(figsize=(14.5,5.6)); ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis('off')
fig3b.text(0.5,0.970,'Tabela 5. Liczba badań obrazowych prostaty oraz wskaźnik pokrycia diagnostycznego (2022–2025)',
          ha='center',va='top',fontsize=11.0,fontweight='bold',color=BLACK)
HLBLUE='#D6E9F8'
ML5,MR5=0.015,0.015; MT5,MB5=0.105,0.115; TW5=1-ML5-MR5; TH5=1-MT5-MB5
HH5=TH5/(len(t5_rows)+1)*1.60; RH5=(TH5-HH5)/len(t5_rows)
cx5=ML5; col_x5=[]
for w5 in col_rel_w5: col_x5.append(cx5); cx5+=w5*TW5
y_h5=MB5+TH5-HH5
for ci,(lbl,rw,xa) in enumerate(zip(col_labels5,col_rel_w5,col_x5)):
    bg2=HLBLUE if ci in HL_COLS5 else BLUE; fg2=BLUE if ci in HL_COLS5 else WHITE
    cell2(ax,xa,y_h5,rw*TW5,HH5,lbl,bg2,fg=fg2,bold=True,fs=8.6)
for ri,row in enumerate(t5_rows):
    y_r5=MB5+TH5-HH5-(ri+1)*RH5; base5=WHITE if ri%2==0 else LGREY
    for ci,(key,rw,xa) in enumerate(zip(col_keys5,col_rel_w5,col_x5)):
        txt=row[key]; bg5=HLBLUE if ci in HL_COLS5 else base5; fg5=BLACK
        if ci in HL_COLS5: fg5=BLUE
        if key=='pct_mri' and row['pct_val']>=50: fg5=ORANGE
        cell2(ax,xa,y_r5,rw*TW5,RH5,txt,bg5,fg=fg5,bold=(key in ('rok','oczek','total_m')),fs=9.0)
ax.plot([ML5,1-MR5],[MB5+TH5-HH5]*2,color=DBLUE,linewidth=2.2,transform=ax.transAxes)
ax.add_patch(FancyBboxPatch((ML5,MB5),TW5,TH5,boxstyle='square,pad=0',linewidth=1.8,edgecolor=DBLUE,facecolor='none',transform=ax.transAxes,clip_on=False))
fig3b.text(ML5+0.005,MB5-0.012,
    f'* Oczekiwane przypadki = crude KRN 2023 ({crude_plo:.1f}/100 tys.) × ogół mężczyzn(rok)/100 000. '
    'Ogół mężczyzn wg BDL GUS (2022–2024); 2025: ekstrapolacja liniowa. '
    'WPD = wskaźnik pokrycia diagnostycznego. Źródła: SPZZOZ Płońsk, Multi-Med, KRN 2023, BDL GUS.',
    ha='left',va='top',fontsize=7.4,color='#555555',style='italic')
plt.savefig('tabela5_pokrycie_2023.png',dpi=200,bbox_inches='tight',facecolor='white'); plt.close(); print("tabela5 OK")

print("\n=== WSZYSTKIE PLIKI WYGENEROWANE ===")
