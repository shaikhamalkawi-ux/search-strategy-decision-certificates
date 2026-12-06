import sys, pathlib, json, gzip, zipfile, csv, hashlib, collections, re, math, statistics, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'r19'))
from frozen_four import iter_works,abstract_text,norm_id
from frozen_case_loader import cert,delta
from verify_r18 import direct
ROOT=Path(__file__).parent; DATA=Path(os.environ.get('R23_RAW_DIR',str(ROOT.parent))); OUT=ROOT/'results';OUT.mkdir(exist_ok=True)
def readgz(p):
 with gzip.open(p,'rt') as f:return [json.loads(x) for x in f]
def write(p,rows):
 with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def expected(plans,inc,reveal):
 S=list(map(set,plans));J=len(S);k=len(inc);U=set.union(*S)-inc.keys();ranks={i:min(p.index(i)+1 for p in plans if i in p) for i in U};masks={i:sum(1<<j for j,s in enumerate(S) if i in s) for i in U};q=lambda r:min(3,(r-1)*4//k)
 nc=[0]*4;pc=[0]*4
 for r,i in enumerate(plans[0],1):nc[q(r)]+=1;pc[q(r)]+=inc[i]
 prior=[(p+1)/(n+2) for p,n in zip(pc,nc)];groups=collections.defaultdict(list)
 for i in U:groups[masks[i],q(ranks[i])].append(i)
 for g in groups.values():g.sort(key=lambda i:(ranks[i],i),reverse=True)
 obs={g:[0,0] for g in groups};ds={g:[delta(g[0],v,J) for v in (0,1)] for g in groups};D=[sum(inc.get(i,0) for i in S[h])-sum(inc.get(i,0) for i in S[j])+len((S[h]-S[j])-inc.keys()) for j in range(J) for h in range(J)];trace=[]
 while True:
  j,r,_,_=cert(D,J)
  if r<=3:return trace,j,r
  cand=[]
  for g,seq in groups.items():
   if not seq:continue
   prob=(obs[g][0]+20*prior[g[1]])/(obs[g][1]+20);rs=[]
   for v in (0,1):
    dd=D.copy()
    for ix in ds[g][v]:dd[ix]-=1
    rs.append(cert(dd,J)[1])
   i=seq[-1];cand.append(((1-prob)*rs[0]+prob*rs[1],max(rs),-g[0].bit_count()*(J-g[0].bit_count()),ranks[i],i,g))
  *_,i,g=min(cand);assert groups[g].pop()==i;v=reveal(i);obs[g][0]+=v;obs[g][1]+=1
  for ix in ds[g][v]:D[ix]-=1
  trace.append([i,v])
plans=readgz(ROOT/'ext/frozen_plans.jsonl.gz');traces=readgz(ROOT/'ext/audit_traces.jsonl.gz');traces=[r for r in traces if r['objective']=='count' and r['tolerance']==3];assert len(plans)==45 and len(traces)==270
report=json.loads((DATA/'127_Keywords_R19_Execution_20261204T170317238796Z.json').read_text());expected_hash={x['name']:x['sha256'] for x in report['outputs']};meta={};labels={};checks=0
for rid in sorted({p['review_id'] for p in plans}):
 p=DATA/(rid+'_original_verified.zip');assert hashlib.sha256(p.read_bytes()).hexdigest()==expected_hash[p.name]
 needed={i for x in plans if x['review_id']==rid for s in x['plans'] for i,v in s};m={};l={}
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  for x in csv.DictReader(z.read('labels.csv').decode('utf-8-sig').splitlines()):
   i=norm_id(x['openalex_id']);
   if i in needed:
    val=int(float(x['label_included']));assert val in (0,1) and (i not in l or l[i]==val);l[i]=val
  for n in z.namelist():
   if not re.fullmatch(r'works(?:_\d+)?\.zip',n):continue
   for w in iter_works(z,n):
    i=norm_id(w.get('id',''))
    if i in needed:
     t=w.get('title') or w.get('display_name') or '';a=abstract_text(w);v=(len(t.split()),len(a.split()),int(not a.strip()));assert i not in m or m[i]==v;m[i]=v
 assert set(m)==set(l)==needed;meta[rid]=m;labels[rid]=l;print('source PASS',rid,len(m),flush=True)
rows=[];details=[]
for p in plans:
 rid=p['review_id'];f=p['budget_fraction'];m=meta[rid];y=labels[rid];seqs=[[i for i,v in s] for s in p['plans']];S=list(map(set,seqs));inc={i:y[i] for i in seqs[0]};U=set.union(*S)-inc.keys();
 for s in p['plans']:
  for i,v in s:assert y[i]==v;checks+=1
 old=[r for r in traces if r['review_id']==rid and r['budget_fraction']==f];assert len(old)==6
 t,j,r=expected(seqs,inc,y.__getitem__);old.append(dict(policy='expected_one_step',trace=t,selected=p['methods'][j],certified_regret=r,screened=len(t)))
 for x in old:
  K=inc.copy();trace=x['trace'];assert len(trace)==x['screened'];
  for i,v,*_ in trace:
   assert i in U and i not in K and y[i]==v;K[i]=v;checks+=1
  j,r,loss,safe=direct(S,list(range(4)),K);assert r<=3 and r==x['certified_regret'] and p['methods'][j]==x['selected'];assert loss<=0
  if trace:
   prev=K.copy();del prev[trace[-1][0]];assert direct(S,list(range(4)),prev)[1]>3
  a=[i for i,v,*_ in trace];costs=[lambda i:1,lambda i:100+m[i][0]+m[i][1],lambda i:100+m[i][0]+m[i][1]+300*m[i][2]]
  for name,c in zip(('unit','text_length','missing_abstract_penalty'),costs):
   A=sum(map(c,a));B=sum(map(c,inc));F=sum(map(c,U));rows.append(dict(review_id=rid,budget=f,policy=x['policy'],scenario=name,additional=A,incumbent=B,full_added=F,screened=len(a),certificate=r,selected=x['selected']))
  if x['policy']=='expected_one_step':details.append(dict(review_id=rid,budget=f,trace=trace,selected=x['selected'],certificate=r))
write(OUT/'per_case.csv',rows);(OUT/'new_traces.json').write_text(json.dumps(details,separators=(',',':'))+'\n');summary=[]
for sc in sorted({x['scenario'] for x in rows}):
 g=[x for x in rows if x['scenario']==sc];base={(x['review_id'],x['budget']):x for x in g if x['policy']=='greedy_safe_regret'}
 for pol in sorted({x['policy'] for x in g}):
  v=[x for x in g if x['policy']==pol];A=sum(x['additional'] for x in v);B=sum(x['incumbent'] for x in v);R=sum(x['additional'] for x in base.values());d=collections.Counter()
  for x in v:d[x['review_id']]+=base[x['review_id'],x['budget']]['additional']-x['additional']
  summary.append(dict(scenario=sc,policy=pol,cases=len(v),added=A,incumbent=B,total=A+B,baseline_added=R,saving_added=(R-A)/R,saving_total=(R-A)/(B+R),wins=sum(v>0 for v in d.values()),ties=sum(v==0 for v in d.values()),losses=sum(v<0 for v in d.values())))
write(OUT/'summary.csv',summary);write(OUT/'record_cost_metadata.csv',[dict(review_id=r,id=i,title_words=v[0],abstract_words=v[1],abstract_missing=v[2]) for r,m in sorted(meta.items()) for i,v in sorted(m.items())]);(OUT/'QA.json').write_text(json.dumps(dict(status='PASS',source_archives=len(meta),cases=len(plans),paths=len(rows)//3,checks=checks,unique_review_record_pairs=sum(map(len,meta.values()))),indent=2)+'\n');print((OUT/'QA.json').read_text());print((OUT/'summary.csv').read_text())
