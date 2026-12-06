#!/usr/bin/env python3
from pathlib import Path
from collections import defaultdict
from fractions import Fraction
import csv,json,sys,re,hashlib,contextlib,io,runpy,itertools
import numpy as np
base=Path(__file__).resolve().parent; root=Path(sys.argv[1]).resolve(); out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
MATCHED='--matched' in sys.argv[3:]
old=sys.argv[:];sys.argv=[str(base/'reproduce.py'),str(root),str(out/'r5_replay')]
with contextlib.redirect_stdout(io.StringIO()):d=runpy.run_path(str(base/'reproduce.py'))
sys.argv=old;norm=d['norm'];read=d['read']
STOP=set('the and for from with this that these those have has had were was are been being their them they our your its not but can could should would will may might must also such into over under between among through during which what when where who how some more most other than each both all any only one two three used using use based study studies research results paper work data method methods analysis approach new different however within without'.split())
PCTS=[10,25,50,75,100];SEEDS=range(12701,12706)
def write(name,rs):
 if rs:
  with (out/name).open('w',encoding='utf8',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def run(domain,docs,positives,cats,blocks,original_sets,oldcsv):
 ids=sorted(docs);idx={k:i for i,k in enumerate(ids)};ALL=(1<<len(ids))-1
 def union(ms):
  z=0
  for m in ms:z|=m
  return z
 def mask(xs):return union(1<<idx[x] for x in xs)
 def keys(z):
  a=[]
  while z:
   b=z&-z;a.append(ids[b.bit_length()-1]);z^=b
  return a
 tm={t:mask(s) for t,s in original_sets.items()};bm=[union(tm[t] for t in b) for b in blocks];F=bm[0] if len(bm)==1 else bm[0]&bm[1];P=mask(positives);CM={c:mask(s) for c,s in sorted(cats.items())}
 def opts(ts):return [(('all' if domain=='PV' else 'full'),tuple(ts))]+[('omit:'+t,tuple(x for x in ts if x!=t)) for t in ts]+[('only:'+t,(t,)) for t in ts]
 lib={0:(0,'ABSTAIN')}
 for parts in itertools.product(*(opts(b) for b in blocks)):
  ms=[union(tm[t] for t in ts) for l,ts in parts];m=ms[0] if len(ms)==1 else ms[0]&ms[1];v=(sum(len(ts) for l,ts in parts),' || '.join(l for l,ts in parts))
  if m not in lib or v<lib[m]:lib[m]=v
 Q=sorted([(m,*v) for m,v in lib.items()],key=lambda x:x[1:]);nQ=len(Q);assert nQ==(719 if domain=='PV' else 8)
 banned=STOP|set(' '.join(norm(t) for b in blocks for t in b).split());V=defaultdict(int)
 for k in ids:
  b=1<<idx[k]
  for t in set(re.findall(r'\b[a-z]{3,30}\b',' '.join(docs[k])))-banned:V[t]|=b
 anchors=[('original_exposure',bm[0],len(blocks[0])),('original_outcome',bm[1],len(blocks[1]))] if len(bm)==2 else [('unanchored',ALL,0)]
 with (base/oldcsv).open() as f:oldrows={(int(r['seed']),int(r['fold']),int(r['budget_pct']),r.get('facet',''),r['category']):r for r in csv.DictReader(f)}
 pair=[];terms=[];choices=[];novel=set();novel_by_budget=defaultdict(set);checks=0
 for seed in SEEDS:
  folds=[mask(k for k in ids if int(hashlib.sha256(f'{seed}:{k}'.encode()).hexdigest(),16)%5==f) for f in range(5)]
  for f,te in enumerate(folds):
   tr=ALL^te;pt=P&tr;pe=P&te;missing=pt&~F;new=[]
   for family,anchor,nanchor in anchors:
    eligible=[]
    for tok,m in V.items():
     gain=(m&missing&anchor).bit_count()
     if gain<2:continue
     route=m&anchor;cost=(route&~F&tr).bit_count();assert gain<=cost;eligible.append((tok,route,gain,cost))
    top=sorted(eligible,key=lambda x:(-x[2],x[3],x[0]))[:2]+sorted(eligible,key=lambda x:(-Fraction(x[2],x[3]),-x[2],x[3],x[0]))[:2]
    for tok,(t,route,gain,cost) in sorted({a[0]:a for a in top}.items()):
     new.append((route,nanchor+1,family+' AND '+tok if nanchor else tok));novel.add((family,tok))
     terms.append(dict(domain=domain,seed=seed,fold=f,family=family,token=tok,eligible_terms=len(eligible),train_extra_reference_hits=gain,train_extra_matches=cost,train_witness_ids='|'.join(keys(route&missing)),test_extra_reference_hits=(route&~F&pe).bit_count(),test_extra_matches=(route&~F&te).bit_count(),test_witness_ids='|'.join(keys(route&~F&pe))))
   ext={}
   for route,comp,label in new:
    for m,n,name in Q:
     z=m|route
     if z in lib:continue
     val=(n+comp,name+' OR ('+label+')')
     if z not in ext or val<ext[z]:ext[z]=val
   expanded=Q+sorted([(m,*v) for m,v in ext.items()],key=lambda a:a[1:]);MS=[a[0] for a in expanded];N=len(MS)
   def counts(x):return np.fromiter(((m&x).bit_count() for m in MS),dtype=np.int32,count=N)
   gt=counts(pt);ge=counts(pe);cost=counts(te);extra=counts(pe&~F);complexity=np.array([a[1] for a in expanded]);order=np.arange(N)
   def pick(pool,ct=None):
    kk=(order[pool],complexity[pool],cost[pool],-gt[pool]);return int(pool[np.lexsort(kk if ct is None else (*kk,-ct[pool]))[0]])
   info={}
   for pct in PCTS:
    cap=(F&te).bit_count()*pct//100;bf=np.flatnonzero(cost[:nQ]<=cap);ef=np.flatnonzero(cost<=cap);g=pick(bf);egpool=ef[cost[ef]<=cost[g]] if MATCHED else ef;eg=pick(egpool);bg=bf[gt[bf]==gt[g]];egf=ef[gt[ef]==gt[eg]];assert gt[eg]>=gt[g];info[pct]=(cap,bf,ef,g,eg,bg,egf)
    choices.append(dict(domain=domain,seed=seed,fold=f,budget_pct=pct,budget=cap,learned_routes=len(new),base_candidates=nQ,expanded_candidates=N,global_query=expanded[g][2],expanded_global_query=expanded[eg][2],global_train_hits=int(gt[g]),expanded_global_train_hits=int(gt[eg]),global_test_hits=int(ge[g]),expanded_global_test_hits=int(ge[eg]),global_cost=int(cost[g]),expanded_global_cost=int(cost[eg]),expanded_global_extra=int(extra[eg])))
   for c,cm in CM.items():
    tn=(cm&tr).bit_count();en=(cm&te).bit_count()
    if not en:continue
    ct=counts(cm&tr);ce=counts(cm&te);cx=counts(cm&te&~F);facet,cat=c if domain=='PV' else ('',c)
    for pct,(cap,bf,ef,g,eg,bg,egf) in info.items():
     if tn<2:t=cg=g;et=ec=eg
     else:
      t=pick(bf,ct);cg=pick(bg,ct)
      ep=ef[cost[ef]<=cost[t]] if MATCHED else ef
      if MATCHED:
       gp=ef[cost[ef]<=cost[cg]];gp=gp[gt[gp]==gt[gp].max()]
      else:gp=egf
      et=pick(ep,ct);ec=pick(gp,ct);assert ct[et]>=ct[t] and ct[et]==ct[ep].max() and ct[ec]==ct[gp].max() and gt[ec]==gt[gp].max()
     if MATCHED:assert all(cost[x]<=cost[y] for x,y in [(eg,g),(et,t),(ec,cg)])
     sels={'global':g,'target':t,'guard':cg,'expanded_global':eg,'expanded_target':et,'expanded_guard':ec};prev=oldrows[(seed,f,pct,facet,cat)]
     for l in ['global','target','guard']:
      i=sels[l];assert int(prev[l+'_cost'])==cost[i] and int(prev[l+'_test_target'])==ce[i] and int(prev[l+'_test_global'])==ge[i],(domain,seed,f,pct,facet,cat,l);checks+=3
     row=dict(domain=domain,seed=seed,fold=f,budget_pct=pct,budget=cap,facet=facet,category=cat,train_n=tn,test_n=en,fallback=int(tn<2))
     for l,i in sels.items():
      assert cost[i]<=cap and ce[i]<=en
      row.update({l+'_query':expanded[i][2],l+'_cost':int(cost[i]),l+'_train_target':int(ct[i]),l+'_train_global':int(gt[i]),l+'_test_target':int(ce[i]),l+'_test_global':int(ge[i]),l+'_extra_target':int(cx[i]),l+'_extra_global':int(extra[i])})
      if l.startswith('expanded'):novel_by_budget[pct,l].update(keys(MS[i]&pe&~F))
     pair.append(row)
   print(domain,seed,f,'terms',len(new),'queries',N,flush=True)
 assert len(pair)==len(oldrows)
 write(domain+'_paired.csv',pair);write(domain+'_learned_terms.csv',terms);write(domain+'_fold_global.csv',choices)
 agg=[]
 for pct in PCTS:
  rr=[r for r in pair if r['budget_pct']==pct];groups=defaultdict(list)
  for r in rr:groups[r['seed'],r['facet'],r['category']].append(r)
  for a,b in [('global','expanded_global'),('target','expanded_target'),('guard','expanded_guard')]:
   def macro(l):
    vals=[sum(x[l+'_test_target'] for x in rs)/sum(x['test_n'] for x in rs) for rs in groups.values()];assert len(vals)==len(SEEDS)*len(CM);return sum(vals)/len(vals)
   ds=[r[b+'_test_target']-r[a+'_test_target'] for r in rr];n=len(rr)
   agg.append(dict(domain=domain,budget_pct=pct,comparison=b+'_vs_'+a,paired_cases=n,base_macro=macro(a),expanded_macro=macro(b),delta_pp=100*(macro(b)-macro(a)),wins=sum(z>0 for z in ds),ties=sum(z==0 for z in ds),losses=sum(z<0 for z in ds),rescue=sum(r[a+'_test_target']==0 and r[b+'_test_target']>0 for r in rr),new_zero=sum(r[a+'_test_target']>0 and r[b+'_test_target']==0 for r in rr),mean_cost_delta=sum(r[b+'_cost']-r[a+'_cost'] for r in rr)/n,mean_global_delta=sum(r[b+'_test_global']-r[a+'_test_global'] for r in rr)/n,extra_target_case_count=sum(r[b+'_extra_target']>0 for r in rr),distinct_extra_global_ids=len(novel_by_budget[pct,b])))
 write(domain+'_summary.csv',agg);write(domain+'_novel_reference_ids.csv',[dict(budget_pct=pct,method=m,reference_id=k) for (pct,m),ks in sorted(novel_by_budget.items()) for k in sorted(ks)])
 return dict(domain=domain,archive_n=len(ids),reference_n=len(positives),full_local_reference_hits=(F&P).bit_count(),full_local_archive_matches=F.bit_count(),categories=len(CM),base_library=nQ,pairs=len(pair),baseline_checks=checks,learned_route_instances=len(terms),distinct_family_token_pairs=len(novel),max_library=max(r['expanded_candidates'] for r in choices),summary=agg)
pv=run('PV',d['records'],d['P'],d['cat'],[d['exp'],d['out']],d['sets'],'paired_target_tests.csv')
A=read('ALL_citations.xlsx','Sheet1');db=read('Included_set_of_papers.xlsx','final_data_from_database_search');groups=defaultdict(list)
for i,r in A:groups[norm(r['B'])].append((norm(r['B']),norm(r.get('C',''))))
R={norm(r['D']):r for i,r in db};P=set(R)&set(groups);assert len(groups)==584 and len(P)==147
cats=defaultdict(set)
for k in P:
 for c in re.split(',|\n',R[k].get('L','')):
  if c.strip():cats[norm(c)].add(k)
terms=('Behaviour Driven Development','Behavior Driven Development','Behavioural software development','Given when then');S={t:{k for k,v in groups.items() if any(re.search(r'(?<!\w)'+re.escape(norm(t))+r'(?!\w)',x) for pair in v for x in pair)} for t in terms};docs={k:tuple(s for pair in v for s in pair) for k,v in groups.items()}
bdd=run('BDD',docs,P,cats,[terms],S,'bdd_transfer_paired.csv');result={'scope':'Retrospective archived metadata experiment; training-only term selection; transductive screening cap; no independent topic or live search validation.','PV':pv,'BDD':bdd,'BDD_paper_parity':'HOLD',**({'matched_realized_cost':True} if MATCHED else {})};(out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print('COMPLETE',flush=True)
