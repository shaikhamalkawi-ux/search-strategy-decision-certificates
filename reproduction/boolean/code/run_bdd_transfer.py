#!/usr/bin/env python3
from pathlib import Path
from collections import defaultdict,Counter
import sys, re, unicodedata, hashlib, csv, json,zipfile
from read_source import rows
root=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
rep=json.loads(next(root.glob('127_Keywords_Acquisition_*.json')).read_text())
for f in rep['files']:
 p=root/f['name'];assert p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256'] and hashlib.md5(p.read_bytes()).hexdigest()==f['md5'] and zipfile.ZipFile(p).testzip() is None

def norm(s):return ' '.join(re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',s or '').casefold()))
def read(name,s):return [(i,r) for i,r in rows(root/name,s) if i>1]
def write(name,rs):
 with (out/name).open('w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
a=read('ALL_citations.xlsx','Sheet1'); db=read('Included_set_of_papers.xlsx','final_data_from_database_search'); sn=read('Snowballing_results.xlsx','Sheet1')
groups=defaultdict(list)
for i,r in a:groups[norm(r['B'])].append((norm(r['B']),norm(r.get('C',''))))
R={norm(r['D']):r for i,r in db}; P=set(R)&set(groups); assert len(groups)==584 and len(R)==148 and len(P)==147
cats=defaultdict(set)
for k in P:
 for c in re.split(',|\n',R[k].get('L','')):
  if c.strip():cats[norm(c)].add(k)
terms=('Behaviour Driven Development','Behavior Driven Development','Behavioural software development','Given when then')
S={t:{k for k,v in groups.items() if any(re.search(r'(?<!\w)'+re.escape(norm(t))+r'(?!\w)',x) for pair in v for x in pair)} for t in terms}
full=set.union(*(S[t] for t in terms));opts=[('full',terms)]+[('omit:'+t,tuple(x for x in terms if x!=t)) for t in terms]+[('only:'+t,(t,)) for t in terms]
lib={frozenset():(0,'ABSTAIN')}
for name,ts in opts:
 h=frozenset().union(*(S[t] for t in ts));v=(len(ts),name)
 if h not in lib or v<lib[h]:lib[h]=v
Q=sorted(lib.items(),key=lambda x:x[1]);ids=range(len(Q))
write('bdd_transfer_query_library.csv',[dict(query_id=i,terms=Q[i][1][0],query=Q[i][1][1],candidate_title_groups=len(Q[i][0])) for i in ids])
rr=[]
for seed in range(12701,12706):
 fold={k:int(hashlib.sha256(f'{seed}:{k}'.encode()).hexdigest(),16)%5 for k in groups}
 for f in range(5):
  test={k for k,v in fold.items() if v==f};train=set(groups)-test
  gt=[len(h&P&train) for h,_ in Q];ge=[len(h&P&test) for h,_ in Q];cost=[len(h&test) for h,_ in Q]
  for pct in [10,25,50,75,100]:
   budget=len(full&test)*pct//100;feas=[i for i in ids if cost[i]<=budget];g=min(feas,key=lambda i:(-gt[i],cost[i],Q[i][1],i));safe=[i for i in feas if gt[i]==gt[g]]
   for c,keys in sorted(cats.items()):
    tn=len(keys&train);en=len(keys&test)
    tr=[len(h&keys&train) for h,_ in Q];te=[len(h&keys&test) for h,_ in Q]
    t=g if tn<2 else min(feas,key=lambda i:(-tr[i],-gt[i],cost[i],Q[i][1],i));guard=g if tn<2 else min(safe,key=lambda i:(-tr[i],-gt[i],cost[i],Q[i][1],i))
    assert all(cost[i]<=budget for i in [g,t,guard]);assert gt[guard]==gt[g]
    if tn>=2:assert tr[t]==max(tr[i] for i in feas) and tr[guard]==max(tr[i] for i in safe)
    if not en:continue
    r=dict(seed=seed,fold=f,budget_pct=pct,budget=budget,category=c,train_n=tn,test_n=en,fallback=int(tn<2))
    for l,i in [('global',g),('target',t),('guard',guard)]:r.update({l+'_query':i,l+'_cost':cost[i],l+'_train_target':tr[i],l+'_test_target':te[i],l+'_test_global':ge[i]})
    rr.append(r)
write('bdd_transfer_paired.csv',rr)
summary=[]
for pct in [10,25,50,75,100]:
 rs=[r for r in rr if r['budget_pct']==pct]
 r=dict(budget_pct=pct,comparisons=len(rs),supported=sum(not x['fallback'] for x in rs))
 for l in ['global','target','guard']:
  macros=[]
  for seed in range(12701,12706):
   ss=[]
   for c,keys in sorted(cats.items()):
    cr=[x for x in rs if x['seed']==seed and x['category']==c];den=sum(x['test_n'] for x in cr);assert den==len(keys);ss.append(sum(x[l+'_test_target'] for x in cr)/den)
   macros.append(sum(ss)/len(ss))
  r[l+'_macro_recall']=sum(macros)/5
  if l!='global':
   d=[x[l+'_test_target']-x['global_test_target'] for x in rs];r.update({l+'_wins':sum(y>0 for y in d),l+'_ties':sum(y==0 for y in d),l+'_losses':sum(y<0 for y in d),l+'_rescue':sum(x['global_test_target']==0 and x[l+'_test_target']>0 for x in rs),l+'_new_zero':sum(x['global_test_target']>0 and x[l+'_test_target']==0 for x in rs)})
 summary.append(r)
write('bdd_transfer_summary.csv',summary)
unmatched=[{'title':R[k]['D'],'repaired_title_candidate':norm(R[k]['D'].replace('ï¿½',' ')) in groups,'status':'candidate repair only; excluded primary'} for k in sorted(set(R)-P)]
res={'candidate_groups':len(groups),'known_joined_reference_groups':len(P),'evaluation_category_sizes':{k:len(v) for k,v in sorted(cats.items())},'query_hitsets':len(Q),'full_local_matches':len(full),'full_local_reference_hits':len(full&P),'paired_tests':len(rr),'paper_parity':'HOLD','unmatched':unmatched,'summary':summary}
(out/'bdd_transfer_summary.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
