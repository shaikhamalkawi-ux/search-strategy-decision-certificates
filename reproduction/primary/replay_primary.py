#!/usr/bin/env python3
"""Portable replay of the frozen main R18/R20 result, with no archived article rows."""
from pathlib import Path
import argparse, collections, csv, hashlib, io, json, math, sys, zipfile, platform
if not __debug__:raise RuntimeError('Run without Python -O: verification assertions are required')
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'code'));sys.path.insert(0,str(ROOT/'source_kit'))
from restore_sources import digest_file
from frozen_four import frozen_four,norm_id
from run_external import parse_review
from frozen_case_loader import audit as baseline,METHODS
from run_r18 import audit as target
from verify_r18 import direct
import numpy,scipy,sklearn

def canonical_sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,rows):
 with p.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def source_groups(raw,lock):
 registry=load(ROOT/'source_kit/source_registry.json');rec=load(ROOT/'source_kit/archive_recipes.json');lookup={r['id']:r for r in registry};groups=collections.defaultdict(list);ext={};old=set();member_count=0
 for wrap in rec['wrappers']:
  p=raw/wrap['filename'];assert p.stat().st_size==wrap['bytes'] and digest_file(p)==wrap['sha256'],wrap['filename']
  isdev=p.name.startswith('R9B_'); rs=[lookup[x['source_id']] for x in wrap['parts'] if 'source_id' in x]; expected={(r['filename'] if isdev else Path(r['filename']).name):r for r in rs};assert len(expected)==wrap['member_count']
  with zipfile.ZipFile(p) as z:
   assert set(z.namelist())==set(expected) and len(z.namelist())==len(expected) and z.testzip() is None
   for n,r in expected.items():
    b=z.read(n);assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256'];assert hashlib.new(r['publisher_algorithm'],b).hexdigest()==r['publisher_checksum'];member_count+=1
    if isdev:
     rid=n.split('/')[-2];groups[rid].append((p,n))
     if n.endswith('/labels.csv'):
      for x in csv.DictReader(io.StringIO(b.decode('utf-8-sig'))):
       i=norm_id(x['openalex_id'])
       if i:old.add(i)
   if not isdev:ext[p.name.removesuffix('_original_verified.zip')]=p
 assert member_count==177 and sorted(groups)==lock['development_reviews'] and sorted(ext)==lock['external_reviews']
 assert len(old)==lock['development_source_label_ids'] and hashlib.sha256(('\n'.join(sorted(old))+'\n').encode()).hexdigest()==lock['old_id_list_sha256']
 return groups,ext,old,member_count

def load_dev(members):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w',compression=zipfile.ZIP_STORED) as z:
  for p,n in members:
   name=Path(n).name
   if name in ('labels.csv','metadata_publication.json') or (name.startswith('works_') and name.endswith('.zip')):
    with zipfile.ZipFile(p) as zz:z.writestr(name,zz.read(n))
 b.seek(0);return parse_review(b,set())

def verify_prefixes(plans,y,trace,tau,stop):
 # Independent signed-membership upper-bound calculation; does not call the policy.
 S=list(map(set,plans));E=list(range(len(S)));inc={i:y[i] for i in plans[0]};K=inc.copy();U=set.union(*S)-K.keys();M=len(U)
 scores=[sum(y[i] for i in s) for s in S];D=[[sum(K.get(i,0) for i in S[h]-S[j])-sum(K.get(i,0) for i in S[j]-S[h])+len((S[h]-S[j])-K.keys()) for h in E] for j in E]
 last=None;half=None
 for t in range(len(trace)+1):
  safe=[j for j in E if D[j][0]<=0];rr=[max(D[j]) for j in E];j=min(safe,key=lambda j:(rr[j],j));R=rr[j]
  assert last is None or R<=last;last=R
  assert scores[j]>=scores[0] and 0<=max(scores)-scores[j]<=R
  assert (R<=tau)==(t==len(trace))
  if t in (0,min(M//2,len(trace)),len(trace)):
   assert direct(S,E,K)[:3]==(j,R,D[j][0])
  if t==min(M//2,len(trace)):half=(t,R)
  if t==len(trace):assert (j,R,t)==(stop['selected'],stop['R'],stop['t']);break
  i,v,*_=trace[t];assert i in U and i not in K and v==y[i];K[i]=v
  for h in E:
   for j0 in E:
    if i in S[h] and i not in S[j0]:D[j0][h]-=1-v
    elif i in S[j0] and i not in S[h]:D[j0][h]-=v
 assert half is not None
 return half,len(trace)+1

def replay_review(cohort,rid,data,title,lock):
 rr=frozen_four(rid,data,title);N,P=rr['N'],rr['P'];out=[];checks=0
 for f in lock['budgets']:
  k=math.ceil(f*N);plans=[rr['plans'][m][:k] for m in METHODS];assert all(len(s)==len(set(s))==k for s in plans)
  y={i:data[i][2] for i in set().union(*map(set,plans))};inc={i:y[i] for i in plans[0]};scores=[sum(y[i] for i in s) for s in plans];ph=canonical_sha([[[i,y[i]] for i in seq] for seq in plans]);M=len(set(y)-inc.keys())
  for pol in lock['policies']:
   # Original R16 generates a complete trajectory; charge only its first tau=3 prefix.
   if pol=='greedy_safe_regret':
    z=baseline(plans,inc,y.__getitem__,rid,pol,False);stop=z['first'][3];trace=z['trace'][:stop['t']]
   else:
    z=target(plans,inc,y.__getitem__,False,3,pol);stop=z['stop'];trace=z['trace']
   assert z['M']==M
   half,steps=verify_prefixes(plans,y,trace,3,stop);checks+=steps;j=stop['selected']
   out.append(dict(cohort=cohort,review_id=rid,budget_fraction=f,N=N,P=P,k=k,M=M,policy=pol,screened=len(trace),half_screened=half[0],half_certificate=half[1],certified_regret=stop['R'],selected=METHODS[j],incumbent_hits=scores[0],selected_hits=scores[j],best_hits=max(scores),realized_regret=max(scores)-scores[j],observed_new_positives=sum(v for _,v,*_ in trace),plan_sha256=ph,trace_sha256=canonical_sha(trace)))
 return out,checks

def summarize(rows):
 out={}
 for cohort in ('development','external'):
  aa=[r for r in rows if r['cohort']==cohort and r['policy']=='greedy_safe_regret'];bb=[r for r in rows if r['cohort']==cohort and r['policy']=='estimated_winner'];assert len(aa)==len(bb);am={(r['review_id'],r['budget_fraction']):r for r in aa};bm={(r['review_id'],r['budget_fraction']):r for r in bb};assert set(am)==set(bm)
  diff=collections.Counter();B=T=K=0
  for key,a in am.items():
   b=bm[key];assert (a['k'],a['M'],a['plan_sha256'])==(b['k'],b['M'],b['plan_sha256']);B+=a['screened'];T+=b['screened'];K+=a['k'];diff[key[0]]+=a['screened']-b['screened']
  out[cohort]={'reviews':len(diff),'cases':len(aa),'baseline_added':B,'target_added':T,'incumbent_screening':K,'wins':sum(v>0 for v in diff.values()),'ties':sum(v==0 for v in diff.values()),'losses':sum(v<0 for v in diff.values())}
 return out

def run(raw,out):
 out.mkdir(parents=True,exist_ok=False);lock=load(ROOT/'reference/cohort_lock.json');assert list(METHODS)==lock['methods'] and lock['primary_tolerance']==3
 refs=list(csv.DictReader((ROOT/'reference/primary_cases.csv').open()));key=lambda r:(r['cohort'],r['review_id'],float(r['budget_fraction']),r['policy']);ref={key(r):r for r in refs};assert len(ref)==len(refs)==246
 groups,ext,old,member_count=source_groups(raw,lock);rows=[];cells=prefix=0;Ns=collections.Counter();Ps=collections.Counter()
 for cohort,group in [('development',groups),('external',ext)]:
  for rid,p in sorted(group.items()):
   data,title,diag=load_dev(p) if cohort=='development' else parse_review(p,old);Ns[cohort]+=len(data);Ps[cohort]+=sum(v[2] for v in data.values());rr,c=replay_review(cohort,rid,data,title,lock);prefix+=c
   for r in rr:
    oldrow=ref[key(r)];assert set(r)==set(oldrow)
    for k,v in r.items():assert str(v)==oldrow[k],(key(r),k);cells+=1
   rows.extend(rr);print('PASS',cohort,rid,len(data),flush=True)
 assert len(rows)==246 and len({key(r) for r in rows})==246
 assert dict(Ns)=={'development':169280,'external':51524} and dict(Ps)=={'development':2834,'external':1354}
 summary=summarize(rows);assert summary==load(ROOT/'reference/primary_aggregate.json');write(out/'primary_cases.csv',sorted(rows,key=key))
 for x in summary.values():B=x['baseline_added'];T=x['target_added'];K=x['incumbent_screening'];x['added_saving']=(B-T)/B;x['total_saving']=(B-T)/(B+K)
 q=dict(status='PASS',source_wrappers=18,publisher_members=member_count,source_label_exclusion_ids=len(old),review_counts={k:v['reviews'] for k,v in summary.items()},records=dict(Ns),positives=dict(Ps),portfolios=123,paths=len(rows),matched_plan_digests=123,matched_trace_digests=246,matched_cells=cells,prefix_checks=prefix,summary=summary,python=platform.python_version(),numpy=numpy.__version__,scipy=scipy.__version__,sklearn=sklearn.__version__,scope='Raw replay of primary R18/R20 count objective at tolerance 3, not a new outcome or a replay of all secondary analyses')
 (out/'QA.json').write_text(json.dumps(q,indent=2)+'\n');print(json.dumps(q,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.raw.resolve(),a.out.resolve())
