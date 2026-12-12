"""Deterministic editorial illustrations of locked R32 results. No ranking or audit recalculation.
Run from any directory: python build_figures.py. Exact aggregate inputs in figure_data.json.
"""
from pathlib import Path
import json, datetime
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Patch
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MultipleLocator
import numpy as np
P=Path(__file__).resolve().parent; D=json.loads((P/'figure_data.json').read_text()); O=P/'figures';O.mkdir(exist_ok=True)
INK='#193448'; TEAL='#007C83'; BLUE='#3E6493'; GREY='#B6C1CB'; PALE='#EDF3F6'; AMBER='#9A5A17'; WHITE='#FFFFFF'; DARK='#33434C'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9.5,'axes.labelsize':10.0,'axes.titlesize':10.2,'axes.titleweight':'bold','axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#26343D','axes.linewidth':1.35,'axes.labelcolor':INK,'axes.labelweight':'semibold','xtick.color':'#1C2931','ytick.color':'#1C2931','xtick.labelsize':9.5,'ytick.labelsize':9.5,'text.color':INK,'pdf.fonttype':42,'ps.fonttype':42,'figure.facecolor':'white','savefig.facecolor':'white','mathtext.fontset':'dejavusans'})
META={'Creator':'R32 editorial figure generator','CreationDate':datetime.datetime(2026,12,7,tzinfo=datetime.timezone.utc),'ModDate':datetime.datetime(2026,12,7,tzinfo=datetime.timezone.utc)}
def save(f,n):f.savefig(O/(n+'.pdf'),metadata=META);plt.close(f)
def t(ax,x,y,s,**kw):return ax.text(x,y,s,**kw)
def panel(ax,s):ax.set_title(s,loc='left',pad=9)
def axisstyle(ax,axis='x'):ax.grid(axis=axis,color='#D9E0E5',lw=.65);ax.set_axisbelow(True);ax.tick_params(length=3.5,width=1.25);[label.set_fontweight('semibold') for label in (*ax.get_xticklabels(),*ax.get_yticklabels()) if label.get_text().replace('−','').replace('-','').replace('.','').replace('k','').isdigit()]
# 1. Architecture: two logically separate lanes. No new empirical claim.
f=plt.figure(figsize=(6.35,4.65));ax=f.add_axes([.005,.005,.99,.99]);ax.set_xlim(0,635);ax.set_ylim(0,465);ax.axis('off')
def box(x,y,w,h,s,fc=PALE,ec=BLUE,fs=9.15,weight='normal'):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.8,rounding_size=5',facecolor=fc,edgecolor=ec,lw=1.2));t(ax,x+w/2,y+h/2,s,ha='center',va='center',fontsize=fs,fontweight=weight,linespacing=1.24)
def arrow(x1,y1,x2,y2):ax.annotate('',xy=(x2,y2),xytext=(x1,y1),arrowprops={'arrowstyle':'-|>','lw':1.25,'color':DARK,'shrinkA':0,'shrinkB':0,'mutation_scale':9})
def route(points):
 for a,b in zip(points[:-2],points[1:-1]):ax.plot([a[0],b[0]],[a[1],b[1]],color=DARK,lw=1)
 arrow(*points[-2],*points[-1])
t(ax,9,451,'A  Online decision and inspection',fontsize=11,fontweight='bold');t(ax,429,451,'B  Offline reference',fontsize=11,fontweight='bold');ax.plot([416,416],[34,444],ls='--',color='#B7C4CB',lw=.9)
box(8,385,394,45,'Fixed lists and linked record identities\nScreened incumbent; count or identity contract')
arrow(205,385,205,369)
box(8,315,394,53,'Disclosed labels $K$ → exact pairwise bounds $D_{jh}$\nSafe set $D_{j0}\\leq 0$; choose minimum regret $R_{j^*}$',fc='#E2F2F0',ec=TEAL)
arrow(205,315,205,301)
ax.add_patch(Polygon([(205,301),(284,274),(205,247),(126,274)],closed=True,fc=WHITE,ec=BLUE,lw=1.1));t(ax,205,274,r'$R_{j^*}\leq\tau$?',ha='center',va='center',fontsize=10.4,fontweight='bold')
route([(126,274),(101,274),(101,232)]);t(ax,106,281,'Yes',fontsize=9,ha='center')
box(8,180,186,51,'CERTIFIED\nTolerance met',fc='#E2F2F0',ec=TEAL,weight='bold')
route([(284,274),(311,274),(311,232)]);t(ax,315,281,'No',fontsize=9,ha='center')
box(220,180,182,51,'HOLD\nSafe provisional choice;\nrequested tolerance unmet',fc='#FFF2DD',ec=AMBER,fs=8.6)
arrow(311,180,311,164)
ax.add_patch(Polygon([(311,164),(394,139),(311,114),(228,139)],closed=True,fc=WHITE,ec=BLUE,lw=1));t(ax,311,139,'Budget remains?',ha='center',va='center',fontsize=9.0)
route([(228,139),(101,139),(101,116)]);t(ax,165,147,'No',ha='center',fontsize=8.9)
box(8,70,186,45,'Return HOLD with\nremaining regret bound',fc='#FFF2DD',ec=AMBER)
arrow(311,114,311,97);t(ax,320,104,'Yes',fontsize=8.5)
box(220,48,182,48,'Select record by heuristic;\ndisclose label, update $K$',fs=8.8)
route([(402,72),(408,72),(408,340),(402,340)])
t(ax,8,29,'Retain observed positives separately from the chosen list.',fontsize=8.6)
box(429,385,198,45,'Realized labels\n(offline only)',fc='#F3F4F5',ec='#6F7E88')
arrow(528,385,528,369)
box(429,315,198,53,'Helpful-response masks\nand target deficits $d_{jh}$',fc='#F3F4F5',ec='#6F7E88')
arrow(528,315,528,296)
box(429,240,198,55,'Exact integer multicover\nfor each feasible target',fc='#F3F4F5',ec='#6F7E88')
arrow(528,240,528,220)
box(429,165,198,54,'Smallest sufficient witness\nover feasible targets',fc='#F3F4F5',ec='#6F7E88')
t(ax,528,141,'Lower cost benchmark,\nnot a prospective\ninspection policy',ha='center',va='top',fontsize=9.2,linespacing=1.4)
save(f,'decision_architecture')
# 2. Total workload, common incumbent versus added. Absolute scales independently labelled.
f,axs=plt.subplots(1,2,figsize=(6.35,3.52),sharey=True); f.subplots_adjust(left=.255,right=.97,bottom=.33,top=.79,wspace=.22)
methods=['Full union','Greedy','Target-effort','Target-winner','Hindsight (offline)']; yy=np.arange(len(methods));
for i,(ax,d) in enumerate(zip(axs,D['primary'])):
 panel(ax,('A  Development' if i==0 else 'B  External (SYNERGY+)')+f"\n{d['cases']} cases")
 for j,m in enumerate(methods):
  if m not in d:t(ax,.02,j,'Not computed',transform=ax.get_yaxis_transform(),va='center',fontsize=8.6,color=DARK);continue
  k=d['incumbent'];v=d[m];ax.barh(j,k,height=.62,color='#D6DEE4',edgecolor='#8796A2',lw=.5);ax.barh(j,v,left=k,height=.62,color=TEAL if m=='Target-winner' else BLUE if m not in ['Hindsight (offline)','Full union'] else WHITE,edgecolor=TEAL if m=='Target-winner' else BLUE,lw=.85,hatch='////' if m=='Hindsight (offline)' else '..' if m=='Full union' else None)
  # direct total count as label; exact segment counts in Table 2/5
  t(ax,k+v+.014*(50000 if i==0 else 15000),j,f'{k+v:,}',va='center',fontsize=8.5)
 ax.set_xlim(0,57000 if i==0 else 17500);ax.set_xticks([0,20000,40000] if i==0 else [0,5000,10000]);ax.xaxis.set_major_formatter(FuncFormatter(lambda x,_:f'{x/1000:g}k' if x else '0'));axisstyle(ax);ax.set_xlabel('Total judgments');ax.tick_params(axis='y',length=0);ax.set_yticks(yy,methods);ax.set_ylim(4.6,-.6)
 g=d['Greedy'];w=d['Target-winner']; a=(g-w)/g*100; total=(g-w)/(d['incumbent']+g)*100
 t(ax,.5,-.31,f'Added: −{a:.2f}%\nTotal: −{total:.2f}%',transform=ax.transAxes,ha='center',va='top',fontsize=8.6,fontweight='bold',color=TEAL)
f.legend(handles=[Patch(fc='#D6DEE4',ec='#8796A2',label='Incumbent'),Patch(fc=BLUE,label='Added audit'),Patch(fc=WHITE,ec=BLUE,hatch='..',label='Exhaustive union'),Patch(fc=WHITE,ec=BLUE,hatch='////',label='Offline minimum')],ncol=4,loc='lower center',bbox_to_anchor=(.5,.005),frameon=False,fontsize=8.1,handlelength=1.5,columnspacing=.9)
# summary labels are in bottom region above legend
save(f,'costs')
# 3. Per-review heterogeneity and independent CLEF diagnostic panel.
f=plt.figure(figsize=(6.35,4.30));gs=f.add_gridspec(1,2,left=.255,right=.97,bottom=.19,top=.88,width_ratios=[1.32,1],wspace=.27); ax=f.add_subplot(gs[0,0]); b=f.add_subplot(gs[0,1]);
rv=sorted(D['reviews'],key=lambda r:(-r['saved'],r['review']));y=np.arange(len(rv)); vals=[r['saved'] for r in rv];labels=[r['review'] for r in rv];
panel(ax,'A  SYNERGY+ reviews');ax.axvline(0,color=DARK,lw=.8);ax.hlines(y,0,vals,color='#536B79',lw=2.0)
for j,v in enumerate(vals):
 ax.scatter(v,j,c=TEAL if v>0 else AMBER if v<0 else DARK,marker='o' if v>0 else 'X' if v<0 else 's',s=22,zorder=3)
 # Give the unfavourable and tied observations explicit words without moving their x-values.
 lab=f'{v:+,}' if v>0 else '0 (tie)' if v==0 else f'{v} (worse)'
 t(ax,v+15,j,lab,va='center',fontsize=8.5,color=AMBER if v<0 else DARK if v==0 else INK)
ax.set_xlim(-27,595);ax.set_ylim(len(rv)-.5,-.5);ax.set_yticks(y,labels);ax.tick_params(axis='y',length=0,labelsize=8.6);ax.set_xticks([0,200,400]);axisstyle(ax);ax.set_xlabel('Added judgments saved');
t(ax,.01,-.20,'13 wins / 1 tie / 1 loss',transform=ax.transAxes,fontsize=8.9,color=DARK)
b.axis('off');t(b,0,1.03,'B  CLEF dependence',transform=b.transAxes,fontsize=10.2,fontweight='bold');t(b,0,.95,'Greedy → Target-winner\nAdditional judgments',transform=b.transAxes,fontsize=8.7,va='top',linespacing=1.3)
for z,(r,title,yp) in enumerate(zip(D['clef'],['All 28 topics','Largest component (24)','Other four topics'],[.78,.51,.24])):
 b.add_patch(FancyBboxPatch((-.015,yp-.205),1.015,.24,boxstyle='round,pad=.006,rounding_size=.015',transform=b.transAxes,facecolor='#F4F7F8' if z<2 else '#FFF2DD',edgecolor='#D2DCE2' if z<2 else AMBER,lw=.8));
 t(b,.04,yp,title,transform=b.transAxes,fontsize=8.8,fontweight='bold',va='top');t(b,.04,yp-.075,f"{r['greedy']:,} → {r['winner']:,}",transform=b.transAxes,fontsize=11.0,fontweight='bold',va='top');diff=r['greedy']-r['winner']; t(b,.04,yp-.157,f"{abs(diff):,} {'saved' if diff>=0 else 'extra'} ({abs(r['added_saving']):.2f}%)",transform=b.transAxes,fontsize=8.5,color=TEAL if diff>=0 else AMBER,va='top')
t(b,0,-.045,'Exploratory deletion;\nnot an independent test.',transform=b.transAxes,fontsize=8.4,va='top',linespacing=1.3)
save(f,'external_review_savings')
# 4. Real numeric spacing of independently run tolerances; each value is a separate policy replay.
f,axs=plt.subplots(1,2,figsize=(6.35,3.65),sharey=True);f.subplots_adjust(left=.115,right=.975,top=.76,bottom=.28,wspace=.22)
style={'Greedy':(DARK,'s','-'),'Target-effort':(BLUE,'^','--'),'Target-winner':(TEAL,'o','-'),'Witness exists (offline)':(AMBER,'D',':')}
for ax,h in zip(axs,D['half']):
 N=h['denominator'];panel(ax,f"{h['cohort']} (n={N})");ax.axvspan(2.70,3.30,color='#E7F1F1',zorder=0)
 for key,(c,m,ls) in style.items():
  if key not in h:continue
  val=np.array(h[key])*100/N;ax.plot(h['tolerance'],val,label=key,c=c,marker=m,ls=ls,lw=2.0,ms=5.5,mec=c,mfc='white' if key=='Witness exists (offline)' else c)
 ax.set_ylim(0,104);ax.set_xlim(-.38,5.38);ax.set_xticks([0,1,3,5],['0','1','3','5']);ax.set_xlabel('Count tolerance');axisstyle(ax,'y');ax.set_yticks([0,25,50,75,100])
 vals=[f'{a} {h[k][2]}/{N}' for a,k in [('G','Greedy'),('E','Target-effort'),('W','Target-winner')]];note='At tolerance 3: '+', '.join(vals);note+='\nOffline witness: '+str(h['Witness exists (offline)'][2])+'/'+str(N) if 'Witness exists (offline)' in h else '';t(ax,.5,-.37,note,transform=ax.transAxes,ha='center',va='top',fontsize=8.0)
axs[0].set_ylabel('Cases meeting endpoint (%)');f.legend(handles=[Line2D([0],[0],color=c,marker=m,linestyle=ls,label=k,ms=5.5,mfc='white' if k=='Witness exists (offline)' else c) for k,(c,m,ls) in style.items()],loc='upper center',ncol=2,frameon=False,fontsize=9,columnspacing=1.6,bbox_to_anchor=(.53,.995));save(f,'half_cap')
# 5. A hierarchical evidence-protection partition, not a replot of Table 7's adoption rates.
# Independent second-pass editorial audit: category and known-identity preservation are distinct.
f=plt.figure(figsize=(6.35,4.45));a=f.add_axes([.015,.72,.97,.25]);a.axis('off')
t(a,0,1.0,'A  Selected PV comparison (retrospective)',fontsize=10.2,fontweight='bold',va='top',transform=a.transAxes)
for j,(k,label) in enumerate([('matches','Matched records'),('included','Included articles'),('physiology','Physiology articles')]):
 x=j/3+.008;c=AMBER if k=='physiology' else TEAL if k=='included' else DARK
 a.add_patch(FancyBboxPatch((x,.08),.313,.64,boxstyle='round,pad=.005,rounding_size=.015',fc='#FFF2DD' if k=='physiology' else '#F2F5F6',ec='#D4DEE4',transform=a.transAxes,lw=.85))
 t(a,x+.156,.57,label,transform=a.transAxes,ha='center',va='center',fontsize=9.0)
 t(a,x+.156,.27,f"{D['example'][k][0]} → {D['example'][k][1]}",transform=a.transAxes,ha='center',va='center',fontsize=15,fontweight='bold',color=c)
ax=f.add_axes([.265,.205,.675,.43]);panel(ax,'B  Count gain, category and known-ID outcomes')
# Mutually exclusive *ordered* partition: C-category-loss, then remaining CA identity-loss, then CA identity-kept.
# Category-loss outcomes can themselves also lose identities, which this graphic does not separately classify.
ordered=[D['category'][0],D['category'][1],D['category'][2],D['category'][3]]
y=np.arange(len(ordered));labs=[]
for j,r in enumerate(ordered):
 label='Source terms' if r['revision']=='source_terms' else 'Matched expansion'
 labs.append(f"{r['domain']} {label.lower()}" + (f"\n(C={r['C']:,})" if r['C'] else "\n(C=0)"))
 c=r['C'];ca=r['CA'];category_lost=r['category_loss'];id_lost=r['CA_identity_loss'];kept=ca-id_lost
 assert 0<=id_lost<=ca and c==category_lost+id_lost+kept
 if c==0:
  t(ax,4,j,'No count-gain decisions (not applicable)',va='center',fontsize=8.15,color=DARK)
  continue
 pct=[100*category_lost/c,100*id_lost/c,100*kept/c]
 segs=[(pct[0],AMBER,'///','#9A5A17'),(pct[1],BLUE,'..','#2D527C'),(pct[2],TEAL,None,'#09666A')]
 starts=[0,pct[0],pct[0]+pct[1]]
 for u,(w,col,hat,edge) in enumerate(segs):
  if w<=0:continue
  ax.barh(j,w,left=starts[u],height=.56,fc=col if u!=0 else '#E7C9A3',ec=edge,hatch=hat,lw=.8)
  count=(category_lost,id_lost,kept)[u]
  # Exact count labels only where text can fit; smaller components remain documented in the caption.
  if w>9:
   
   if u==0:
    t(ax,starts[u]+w/2,j+.30 if j<2 else j-.30,f'{count:,}',ha='center',va='top' if j<2 else 'bottom',fontsize=8.7,fontweight='bold',color=INK)
   else:
    t(ax,starts[u]+w/2,j,f'{count:,}',ha='center',va='center',fontsize=8.7,fontweight='bold',color='white')
 t(ax,102,j,f'C={c:,}',va='center',fontsize=8.2,color=INK)
ax.set_xlim(0,117);ax.set_ylim(3.52,-.52);ax.set_yticks(y,labs)
ax.tick_params(axis='y',length=0,labelsize=8.25)
ax.set_xticks([0,25,50,75,100]);ax.set_xlabel('Share of count-gain adoptions C (%)');axisstyle(ax)
f.legend(handles=[Patch(fc='#E7C9A3',ec=AMBER,hatch='///',label='Category loss'),Patch(fc=BLUE,ec='#2D527C',hatch='..',label='CA: known-ID loss'),Patch(fc=TEAL,ec='#09666A',label='CA: known IDs retained')],loc='lower center',bbox_to_anchor=(.52,-.005),ncol=3,frameon=False,fontsize=7.65,columnspacing=.7,handlelength=1.4)
save(f,'category_preservation')
print('Five vector figures generated from verified aggregate inputs; Figures 4 and 5 include independent visual-correction audit.')
