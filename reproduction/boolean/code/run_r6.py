#!/usr/bin/env python3
"""R6: deterministic internal goal-conditioned query comparison. Python 3 + numpy."""
from pathlib import Path
import sys, runpy, json, hashlib, csv, math, contextlib, io
from collections import Counter, defaultdict
import numpy as np
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parent.parent
out=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else Path(__file__).resolve().parent/'results'
out.mkdir(parents=True,exist_ok=True)
base=Path(__file__).resolve().parent
# Reproduce R5 with all original input gates; temporary R5 files are retained separately.
old=sys.argv[:]; sys.argv=[str(base/'reproduce.py'),str(root),str(out/'r5_replay')]
with contextlib.redirect_stdout(io.StringIO()): d=runpy.run_path(str(base/'reproduce.py'))
sys.argv=old
records=d['records']; P=d['P']; cats=d['cat']; exp=d['exp']; ot=d['out']; sets=d['sets']; full=d['allq']; norm=d['norm']; read=d['read']
ids=sorted(records); idx={k:i for i,k in enumerate(ids)}
def mask(xs):
 v=0
 for x in xs:v|=1<<idx[x]
 return v
term={t:mask(sets[t]) for t in exp+ot}; pm=mask(P); fm=mask(full)
def opts(ts):return [('all',tuple(ts))]+[('omit:'+t,tuple(x for x in ts if x!=t)) for t in ts]+[('only:'+t,(t,)) for t in ts]
def block(ts):
 a=0
 for t in ts:a|=term[t]
 return a
lib={0:(0,'ABSTAIN',(),())}; raw_count=0
for en,e in opts(exp):
 for on,o in opts(ot):
  raw_count+=1;m=block(e)&block(o); q=(len(e)+len(o),en+' || '+on,e,o)
  if m not in lib or q[:2]<lib[m][:2]:lib[m]=q
Q=sorted([(k,*v) for k,v in lib.items()],key=lambda r:(r[1],r[2])); masks=[r[0] for r in Q]; nQ=len(Q); complexity=np.array([r[1] for r in Q]); order=np.arange(nQ); names=[r[2] for r in Q]; cm={c:mask(xs) for c,xs in sorted(cats.items())}
assert all(m&~fm==0 for m in masks)
def counts(m):return np.fromiter(((q&m).bit_count() for q in masks),dtype=np.int32,count=nQ)
def write(name,rs):
 if not rs:return
 with (out/name).open('w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
write('query_library.csv',[dict(query_id=i,description=r[2],terms=r[1],exposure=' | '.join(r[3]),outcome=' | '.join(r[4]),archive_hits=r[0].bit_count()) for i,r in enumerate(Q)])
rows=[]; foldrows=[]; assignments=[]; seedcert=[]
for seed in range(12701,12706):
 foldsets=[set() for _ in range(5)]
 for k in ids:
  f=int(hashlib.sha256(f'{seed}:{k}'.encode()).hexdigest(),16)%5;foldsets[f].add(k);assignments.append(dict(seed=seed,article_id=k,fold=f))
 for f,test in enumerate(foldsets):
  testm=mask(test); trainm=((1<<len(ids))-1)^testm; gt=counts(pm&trainm); ge=counts(pm&testm); cost=counts(testm); fullcost=(fm&testm).bit_count()
  trn=(pm&trainm).bit_count(); ten=(pm&testm).bit_count()
  for pct in [10,25,50,75,100]:
   budget=fullcost*pct//100; feas=np.flatnonzero(cost<=budget); assert len(feas)>0
   def pick(pool,ct=None):
    if ct is None:return int(pool[np.lexsort((order[pool],complexity[pool],cost[pool],-gt[pool]))[0]])
    return int(pool[np.lexsort((order[pool],complexity[pool],cost[pool],-gt[pool],-ct[pool]))[0]])
   g=pick(feas);maxg=int(gt[g]);safe=feas[gt[feas]==maxg];assert maxg==int(gt[feas].max())
   foldrows.append(dict(seed=seed,fold=f,budget_pct=pct,budget=budget,feasible_queries=len(feas),training_reference_n=trn,test_reference_n=ten,global_query=g,global_train_hits=maxg,global_test_hits=int(ge[g]),global_cost=int(cost[g])))
   for (facet,category),c in cm.items():
    tn=(c&trainm).bit_count();en=(c&testm).bit_count();tr=counts(c&trainm);te=counts(c&testm)
    fallback=tn<2; t=g if fallback else pick(feas,tr); guard=g if fallback else pick(safe,tr)
    # Verify finite-library optimality and shared cap, even for targets with no test positives.
    if not fallback:assert tr[t]==tr[feas].max() and gt[guard]==maxg and tr[guard]==tr[safe].max()
    assert all(cost[x]<=budget for x in [g,t,guard]); assert all(te[x]<=en for x in [g,t,guard])
    if not en:continue
    r=dict(seed=seed,fold=f,budget_pct=pct,budget=budget,facet=facet,category=category,train_target_n=tn,test_target_n=en,fallback=int(fallback),oracle_test_target_hits=int(te[feas].max()),training_max_target_hits=int(tr[feas].max()),training_guarded_max_target_hits=int(tr[safe].max()),test_global_n=ten)
    for label,x in [('global',g),('target',t),('guard',guard)]:
     r.update({label+'_query':x,label+'_cost':int(cost[x]),label+'_train_global':int(gt[x]),label+'_train_target':int(tr[x]),label+'_test_global':int(ge[x]),label+'_test_target':int(te[x])})
    rows.append(r)
  print(seed,f,'complete',flush=True)
write('fold_budget_baseline.csv',foldrows);write('fold_assignments.csv',assignments);write('paired_target_tests.csv',rows)
def agg(rs,label):
 ds=[r[label+'_test_target']-r['global_test_target'] for r in rs]; n=len(rs)
 if not n:return {}
 return dict(comparisons=n,supported=sum(not r['fallback'] for r in rs),wins=sum(x>0 for x in ds),ties=sum(x==0 for x in ds),losses=sum(x<0 for x in ds),rescue=sum(r['global_test_target']==0 and r[label+'_test_target']>0 for r in rs),new_zero=sum(r['global_test_target']>0 and r[label+'_test_target']==0 for r in rs),baseline_macro_recall=sum(r['global_test_target']/r['test_target_n'] for r in rs)/n,method_macro_recall=sum(r[label+'_test_target']/r['test_target_n'] for r in rs)/n,mean_target_recall_delta=sum(x/r['test_target_n'] for x,r in zip(ds,rs))/n,mean_global_hit_delta=sum(r[label+'_test_global']-r['global_test_global'] for r in rs)/n,mean_cost_delta=sum(r[label+'_cost']-r['global_cost'] for r in rs)/n,oracle_macro_recall=sum(r['oracle_test_target_hits']/r['test_target_n'] for r in rs)/n)
summary=[]
for pct in [10,25,50,75,100]:
 for facet in ['ALL']+sorted({r['facet'] for r in rows}):
  for subset in ['all','supported']:
   rs=[r for r in rows if r['budget_pct']==pct and (facet=='ALL' or r['facet']==facet) and (subset=='all' or not r['fallback'])]
   for lab in ['target','guard']:
    a=agg(rs,lab)
    if a:summary.append(dict(budget_pct=pct,facet=facet,subset=subset,method=lab,**a))
write('budget_facet_summary.csv',summary)
# Equal category weighting across the complete partition: every category's denominator sums to its reference membership.
groups=defaultdict(list)
for r in rows:groups[r['seed'],r['budget_pct'],r['facet'],r['category']].append(r)
catrows=[]
for (seed,pct,facet,category),rs in sorted(groups.items()):
 den=sum(r['test_target_n'] for r in rs);assert den==len(cats[(facet,category)])
 catrows.append(dict(seed=seed,budget_pct=pct,facet=facet,category=category,n=den,**{l+'_recall':sum(r[l+'_test_target'] for r in rs)/den for l in ['global','target','guard']}))
write('partition_category_recall.csv',catrows)
macro=[]
for pct in [10,25,50,75,100]:
 for seed in range(12701,12706):
  rr=[r for r in catrows if r['budget_pct']==pct and r['seed']==seed];assert len(rr)==len(cats)
  macro.append(dict(seed=seed,budget_pct=pct,categories=len(rr),**{l+'_macro_recall':sum(r[l+'_recall'] for r in rr)/len(rr) for l in ['global','target','guard']}))
write('partition_macro_summary.csv',macro)
# BDD reconciliation: exact normalized titles plus source ID audit. No fabricated deletion.
a=read('ALL_citations.xlsx','Sheet1');db=read('Included_set_of_papers.xlsx','final_data_from_database_search');sn=read('Snowballing_results.xlsx','Sheet1');ai=defaultdict(list)
for i,r in a:ai[norm(r['B'])].append((i,r.get('A','')))
bdd=[]
for i,r in db:
 match=ai[norm(r['D'])];bdd.append(dict(included_row=i,source_id=r.get('A',''),title=r['D'],matched_candidate_rows='|'.join(str(j) for j,_ in match),matched_source_ids='|'.join(k for _,k in match),match_count=len(match),status='exact_title_unique' if len(match)==1 else 'exact_title_ambiguous' if match else 'unmatched'))
write('bdd_database_join_audit.csv',bdd)
res=dict(raw_query_combinations=raw_count,distinct_hitsets_including_abstention=nQ,reference_n=len(P),categories=len(cats),folds=25,paired_cases=len(rows),source_input_checks=5,bdd_database_rows=len(db),bdd_snowball_rows=len(sn),bdd_match_status=dict(Counter(r['status'] for r in bdd)),bdd_paper_parity='HOLD',claim_scope='Retrospective internal article-level partitioning of one environmental review archive. Not independent topics or live retrieval.',macro_by_budget=[{ 'budget_pct':pct,**{l+'_mean':sum(r[l+'_macro_recall'] for r in macro if r['budget_pct']==pct)/5 for l in ['global','target','guard']}} for pct in [10,25,50,75,100]])
(out/'summary.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
# Post-hoc illustrative certificate; deterministic first qualifying row in registered traversal.
examples=[r for r in rows if r['budget_pct']==10 and r['facet']=='taxon_outcome' and not r['fallback'] and r['global_test_target']==0 and r['target_test_target']>0 and r['target_test_global']>=r['global_test_global'] and r['target_cost']<=r['global_cost']]
if examples:
 r=examples[0]; seed=r['seed']; f=r['fold']; T=cats[r['facet'],r['category']]; test={k for k in ids if int(hashlib.sha256(f'{seed}:{k}'.encode()).hexdigest(),16)%5==f};
 def matches(q,ks):return sorted(k for k in ks if (masks[q]>>idx[k])&1)
 g,t=r['global_query'],r['target_query']; recovered=matches(t,T&test); missed=sorted((T&test)-set(recovered)); assert len(recovered)==r['target_test_target'] and not matches(g,T&test)
 cert={'status':'post-hoc illustrative case, not independent confirmation','case':r,'qualifying_rows':len(examples),'global_query':{'exposure':Q[g][3],'outcome':Q[g][4]},'target_query':{'exposure':Q[t][3],'outcome':Q[t][4]},'target_test_reference_ids':sorted(T&test),'target_rescued_ids':recovered,'target_rescued_dois':[d['inc'][k].get('K','') for k in recovered],'target_missed_ids':missed,'claim':'At the same realized local screening cost in this selected fold, the target-conditioned strategy retrieved known witnesses that the global strategy missed. Selection used train labels and unlabeled test cost only. The illustration was chosen after the experiment; do not infer new literature discovery or absence of a true gap.'}
 (out/'posthoc_decision_certificate.json').write_text(json.dumps(cert,indent=2)+'\n')
