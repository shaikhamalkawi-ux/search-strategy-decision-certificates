#!/usr/bin/env python3
import argparse, csv, json, hashlib, sys, runpy, contextlib, io, re, collections, itertools, math, gzip
from pathlib import Path
from functools import lru_cache
from collections import defaultdict
from fractions import Fraction

def readcsv(p):
 with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def write(p,rs):
 assert rs
 with p.open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bitindices(m):
 while m:
  b=m&-m;yield b.bit_length()-1;m^=b

def synth():
 checks=0; states=0
 # Unknown positives plus disclosed gained/lost labels; exhaustive independent possible flips.
 for l in range(5):
  for g in range(5):
   for u in range(5):
    if l+g+u>9:continue
    for bits in itertools.product((0,1),repeat=l+g):
     a=bits[:l];b=bits[l:];L=sum(b)-sum(a);U=L+u
     for e in range(4):
      vals=[]
      for flip in itertools.product((0,1),repeat=l+g):
       if sum(flip)>e:continue
       x=tuple(v^f for v,f in zip(bits,flip));d=sum(x[l:])-sum(x[:l]);vals.extend((d,d+u))
      lo=L-min(e,sum(b)+l-sum(a));hi=U+min(e,g-sum(b)+sum(a));assert (lo,hi)==(min(vals),max(vals));checks+=1
     states+=1
 # Joint target/count acceptance and sound rejection for nested membership, target implies included.
 joint=0
 for lost in itertools.product((0,1,2),repeat=2):
  for seen in itertools.product((0,1,2),repeat=2):
   for u in range(4):
    def counts(xs):return sum(x>=1 for x in xs),sum(x==2 for x in xs)
    a,b=counts(lost),counts(seen);lo=tuple(y-x for x,y in zip(a,b));hi=tuple(x+u for x in lo)
    for thr in ((1,0),(0,1)):
     vals=[]
     for comp in itertools.product((0,1,2),repeat=u):
      c=counts(comp);vals.append(all(lo[i]+c[i]>=thr[i] for i in (0,1)))
     assert all(vals)==all(lo[i]>=thr[i] for i in (0,1));assert not(any(hi[i]<thr[i] for i in (0,1)) and any(vals));joint+=1
 return {'robust_states':states,'robust_exact_checks':checks,'joint_completion_checks':joint,'status':'PASS'}

def domain_run(domain,docs,positives,cats,blocks,sets,args):
 ids=sorted(docs);idx={k:i for i,k in enumerate(ids)};allmask=(1<<len(ids))-1
 def mask(ks):
  m=0
  for k in ks:m|=1<<idx[k]
  return m
 def union(ms):
  m=0
  for x in ms:m|=x
  return m
 tm={k:mask(v) for k,v in sets.items()};bm=[union(tm[t] for t in b) for b in blocks];P=mask(positives);C={k:mask(v) for k,v in sorted(cats.items())};assert all(c&~P==0 for c in C.values());
 vocab=defaultdict(int)
 for k,doc in docs.items():
  for tok in set(re.findall(r'\b[a-z]{3,30}\b',' '.join(doc))):vocab[tok]|=1<<idx[k]
 @lru_cache(None)
 def query(s):
  if ' OR (' in s:
   base,route=s.split(' OR (',1);assert route.endswith(')');route=route[:-1];m=query(base)
   if ' AND ' in route:
    fam,tok=route.split(' AND ',1);m|=bm[0 if fam=='original_exposure' else 1]&vocab[tok]
   else:m|=vocab[route]
  elif s=='ABSTAIN':m=0
  else:
   parts=s.split(' || ');assert len(parts)==len(blocks);ms=[]
   for part,block,bmask in zip(parts,blocks,bm):
    if part in ('full','all'):ms.append(bmask)
    elif part.startswith('omit:'):assert part[5:] in block;ms.append(union(tm[t] for t in block if t!=part[5:]))
    elif part.startswith('only:'):assert part[5:] in block;ms.append(tm[part[5:]])
    else:raise ValueError(part)
   m=ms[0] if len(ms)==1 else ms[0]&ms[1]
  return m
 ranks={j:r for r,j in enumerate(sorted(range(len(ids)),key=lambda j:(hashlib.sha256(f'R8-audit:{domain}:{ids[j]}'.encode()).hexdigest(),ids[j])))}
 folds={(s,f):mask(k for k in ids if int(hashlib.sha256(f'{s}:{k}'.encode()).hexdigest(),16)%5==f) for s in range(12701,12706) for f in range(5)}
 r6=args.r6/'results';r7=args.r7/'results_matched';PV=domain=='PV'
 lib=readcsv(r6/('query_library.csv' if PV else 'bdd_transfer_query_library.csv'))
 names={int(r['query_id']):r['description' if PV else 'query'] for r in lib}
 for r in lib:assert query(names[int(r['query_id'])]).bit_count()==int(r['archive_hits' if PV else 'candidate_title_groups'])
 srcs=[('source_terms',readcsv(r6/('paired_target_tests.csv' if PV else 'bdd_transfer_paired.csv'))),('matched_expansion',readcsv(r7/(domain+'_paired.csv')))]
 ckeys=list(C);ci={k:i for i,k in enumerate(ckeys)};cmasks=[C[k] for k in ckeys];masks=[P,*cmasks]
 catmeta=[{'facet':k[0] if PV else 'evaluation_method','category':k[1] if PV else k,'reference_count':C[k].bit_count()} for k in ckeys]
 write(args.out/f'{domain}_categories.csv',catmeta)
 paircache={};rows=[];robust=[];checks=0
 # Store one auditable record for every distinct ordered A,B set pair within a domain.
 with (args.out/f'{domain}_frozen_pairs.jsonl.gz').open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0) as ledger:
  for cohort,rs in srcs:
   assert len(rs)==(5900 if PV else 675)
   for r in rs:
    seed,f,b=map(int,[r['seed'],r['fold'],r['budget_pct']]);cat=(r['facet'],r['category']) if PV else r['category'];te=folds[seed,f];T=C[cat]&te
    if cohort=='source_terms':
     an,bn=names[int(r['global_query'])],names[int(r['target_query'])];a0,b0='global','target';tn='test_target_n' if PV else 'test_n'
    else:an,bn=r['target_query'],r['expanded_target_query'];a0,b0='target','expanded_target';tn='test_n'
    A=query(an)&te;B=query(bn)&te;assert T.bit_count()==int(r[tn]);checks+=1
    for m,q in ((A,a0),(B,b0)):
     assert (m.bit_count(),(m&T).bit_count(),(m&P).bit_count())==tuple(int(r[q+'_'+v]) for v in ('cost','test_target','test_global'));assert m.bit_count()<=int(r['budget']);checks+=4
    if cohort=='matched_expansion':assert B.bit_count()<=A.bit_count()
    key=(A,B)
    if key not in paircache:
     G=B&~A;L=A&~B;g=G.bit_count();l=L.bit_count();order=sorted(bitindices(G),key=ranks.get)
     lost=[(L&m).bit_count() for m in masks];gain=[(G&m).bit_count() for m in masks];delta=[p-q for p,q in zip(gain,lost)]
     # Coordinate first hitting times for thresholds 0 and 1. A coordinate lower increases; upper decreases.
     needed=[(j,h) for j in range(len(masks)) for h in (0,1)]
     times={};
     for j,h in needed:
      ell=lost[j];target=ell+h;full=gain[j]
      if full>=target:
       if target<=0:t=0
       else:
        p=0
        for t,i in enumerate(order,1):
         p+=int(bool(masks[j]&(1<<i)))
         if p>=target:break
       times[j,h]=(t,None)
      else:
       # rejection when number of known negatives > g-target
       needneg=g-target+1
       if needneg<=0:t=0
       else:
        p=0
        for t,i in enumerate(order,1):
         p+=int(not bool(masks[j]&(1<<i)))
         if p>=needneg:break
       times[j,h]=(None,t)
     def rob(e):
      p=0;ell=lost[0]
      for t in range(g+1):
       if t:p+=int(bool(P&(1<<order[t-1])))
       lo=p-ell-min(e,p+l-ell);hi=p-ell+g-t+min(e,t-p+ell)
       if lo>=1 or hi<1:return ('SWITCH' if lo>=1 else 'KEEP',t,lo,hi)
      return ('HOLD',g,lo,hi)
     robust0=[rob(e) for e in range(4)];assert robust0[0][:2]==(('SWITCH',times[0,1][0]) if delta[0]>0 else ('KEEP',times[0,1][1]));
     pid=len(paircache);paircache[key]=(pid,g,l,lost,gain,delta,times,robust0)
     # Preserve exact IDs, full labels and category codes from admitted workbook joins, not source text.
     def rec(i):
      bit=1<<i;return [ids[i],int(bool(P&bit)),[j for j,m in enumerate(cmasks) if m&bit]]
     ledger.write((json.dumps({'pair_id':pid,'A':[rec(i) for i in bitindices(A)],'B':sorted(ids[i] for i in bitindices(B)),'added_order':[rec(i) for i in order]},separators=(',',':'))+'\n').encode())
    pid,g,l,lost,gain,delta,times,rob=paircache[key];j=ci[cat]+1
    contracts={'C':[(0,1)],'CT':[(0,1),(j,0)],'TC':[(0,0),(j,1)],'CA':[(0,1)]+[(i,0) for i in range(1,len(masks))]}
    common=dict(domain=domain,cohort=cohort,pair_id=pid,seed=seed,fold=f,budget_pct=b,facet=r.get('facet','evaluation_method') or 'evaluation_method',category=r['category'],target_n=T.bit_count(),target_index=j-1,base_query=an,candidate_query=bn,base_cost=A.bit_count(),candidate_cost=B.bit_count(),added=g,lost=l,base_count=(A&P).bit_count(),candidate_count=(B&P).bit_count(),base_target=(A&T).bit_count(),candidate_target=(B&T).bit_count(),delta_count=delta[0],delta_target=delta[j],categories_decreased=sum(x<0 for x in delta[1:]),categories_new_zero=sum((A&m).bit_count()>0 and (B&m).bit_count()==0 for m in cmasks),lost_positive=lost[0],lost_target=lost[j],identity_preserved=int(lost[0]==0),same_set=int(A==B),no_greater_cost=int(B.bit_count()<=A.bit_count()),fallback=int(r['fallback']))
    for name,req in contracts.items():
     good=all(delta[q]>=h for q,h in req)
     if good:t=max(times[q,h][0] for q,h in req);decision='SWITCH'
     else:t=min(times[q,h][1] for q,h in req if times[q,h][1] is not None);decision='KEEP'
     assert 0<=t<=g
     rows.append(common|dict(contract=name,decision=decision,audit=t,half_certified=int(t<=g//2),total_audit=A.bit_count()+t))
    for e,(dec,t,lo,hi) in enumerate(rob):
     assert lo<=delta[0]<=hi and (dec!='SWITCH' or lo>=1) and (dec!='KEEP' or hi<1)
     robust.append(dict(domain=domain,cohort=cohort,pair_id=pid,seed=seed,fold=f,budget_pct=b,category=r['category'],facet=common['facet'],error_budget=e,delta_count=delta[0],added=g,decision=dec,audit=t,lower=lo,upper=hi))
   print(domain,cohort,len(rs),'cases',len(paircache),'distinct pairs',flush=True)
 write(args.out/f'{domain}_per_case.csv',rows);write(args.out/f'{domain}_error_sensitivity.csv',robust)
 return {'domain':domain,'records':len(ids),'reference_members':len(positives),'categories':len(C),'query_parity_checks':checks,'distinct_pairs':len(paircache),'contract_rows':len(rows),'error_rows':len(robust)}

def summarize(out):
 rows=[];error=[]
 for dom in ('PV','BDD'):
  rows+=readcsv(out/f'{dom}_per_case.csv');error+=readcsv(out/f'{dom}_error_sensitivity.csv')
 group=defaultdict(list);effects=defaultdict(list)
 for r in rows:
  for scope in ('all',*(['no_greater_cost'] if r['no_greater_cost']=='1' else []),*(['nonidentical'] if r['same_set']=='0' else [])):
   group[r['domain'],r['cohort'],scope,r['contract']].append(r)
   if r['contract']=='C':effects[r['domain'],r['cohort'],scope].append(r)
 def s(x,k):return sum(int(r[k]) for r in x)
 summaries=[];effect=[]
 for (dom,co,scope,contract),x in sorted(group.items()):
  M=s(x,'added');t=s(x,'audit');K=s(x,'base_cost');yes=[r for r in x if r['decision']=='SWITCH'];
  summaries.append(dict(domain=dom,cohort=co,scope=scope,contract=contract,cases=len(x),adopt=len(yes),keep=len(x)-len(yes),added=M,audit=t,incumbent=K,saving_added_pct=100*(M-t)/M if M else 0,saving_total_pct=100*(M-t)/(K+M) if K+M else 0,half_certified=s(x,'half_certified'),adopt_target_loss=sum(int(r['delta_target'])<0 for r in yes),adopt_count_loss=sum(int(r['delta_count'])<0 for r in yes),adopt_any_category_loss=sum(int(r['categories_decreased'])>0 for r in yes),adopt_new_zero=sum(int(r['categories_new_zero'])>0 for r in yes),adopt_identity_loss=sum(r['identity_preserved']=='0' for r in yes)))
 for (dom,co,scope),x in sorted(effects.items()):
  wins=[r for r in x if int(r['delta_count'])>0];tw=[r for r in x if int(r['delta_target'])>0];
  effect.append(dict(domain=dom,cohort=co,scope=scope,cases=len(x),count_win=len(wins),count_tie=sum(int(r['delta_count'])==0 for r in x),count_loss=sum(int(r['delta_count'])<0 for r in x),count_win_target_loss=sum(int(r['delta_target'])<0 for r in wins),count_win_other_category_loss=sum(int(r['categories_decreased'])>0 for r in wins),count_win_new_zero=sum(int(r['categories_new_zero'])>0 for r in wins),count_win_identity_loss=sum(r['identity_preserved']=='0' for r in wins),target_win=len(tw),target_win_count_loss=sum(int(r['delta_count'])<0 for r in tw),target_win_count_tie=sum(int(r['delta_count'])==0 for r in tw)))
 eg=defaultdict(list)
 for r in error:eg[r['domain'],r['cohort'],int(r['error_budget'])].append(r)
 errs=[]
 for (dom,co,e),x in sorted(eg.items()):
  win=[r for r in x if int(r['delta_count'])>0]
  errs.append(dict(domain=dom,cohort=co,error_budget=e,cases=len(x),switch=sum(r['decision']=='SWITCH' for r in x),keep=sum(r['decision']=='KEEP' for r in x),hold=sum(r['decision']=='HOLD' for r in x),nominal_count_wins=len(win),robust_win=sum(r['decision']=='SWITCH' for r in win),audit=s(x,'audit'),added=s(x,'added')))
 write(out/'contract_summary.csv',summaries);write(out/'effect_summary.csv',effect);write(out/'error_summary.csv',errs)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--raw',type=Path,required=True);ap.add_argument('--r6',type=Path,required=True);ap.add_argument('--r7',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 assert sha(a.raw/'127_Keywords_Acquisition_20261203T064512852197Z.json') # all workbook hashes checked in inherited parser
 sys.path.insert(0,str(Path(__file__).resolve().parent));old=sys.argv[:];sys.argv=[str(Path(__file__).parent/'reproduce.py'),str(a.raw),str(a.out/'source_replay')]
 with contextlib.redirect_stdout(io.StringIO()):d=runpy.run_path(str(Path(__file__).parent/'reproduce.py'))
 sys.argv=old;norm=d['norm'];read=d['read']
 qa=synth();print('synthetic',qa,flush=True)
 pv=domain_run('PV',d['records'],d['P'],d['cat'],[d['exp'],d['out']],d['sets'],a)
 A=read('ALL_citations.xlsx','Sheet1');db=read('Included_set_of_papers.xlsx','final_data_from_database_search');groups=defaultdict(list)
 for i,r in A:groups[norm(r['B'])].append((norm(r['B']),norm(r.get('C',''))))
 R={norm(r['D']):r for i,r in db};P=set(R)&set(groups);assert len(groups)==584 and len(R)==148 and len(P)==147
 cats=defaultdict(set)
 for k in P:
  for c in re.split(',|\n',R[k].get('L','')):
   if c.strip():cats[norm(c)].add(k)
 terms=('Behaviour Driven Development','Behavior Driven Development','Behavioural software development','Given when then');S={t:{k for k,v in groups.items() if any(re.search(r'(?<!\w)'+re.escape(norm(t))+r'(?!\w)',x) for pair in v for x in pair)} for t in terms};docs={k:tuple(s for pair in v for s in pair) for k,v in groups.items()}
 bdd=domain_run('BDD',docs,P,cats,[terms],S,a);summarize(a.out)
 (a.out/'QA.json').write_text(json.dumps({'status':'PASS','synthetic':qa,'domains':[pv,bdd]},indent=2)+'\n');print(pv,bdd,flush=True)
if __name__=='__main__':main()
