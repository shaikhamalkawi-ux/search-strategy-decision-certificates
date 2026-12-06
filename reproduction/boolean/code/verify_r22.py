#!/usr/bin/env python3
"""Independent direct-set/prefix verifier; does not import the production replay."""
import argparse,collections,csv,gzip,hashlib,json,re,unicodedata
from pathlib import Path
from openpyxl import load_workbook

def rows(p,s):
 w=load_workbook(p,read_only=True,data_only=True);x=w[s].iter_rows(min_row=2,values_only=True)
 try:yield from x
 finally:w.close()
def txt(x):return '' if x is None else str(x)
def norm(s):return ' '.join(re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',txt(s)).casefold()))
def valid(s):return bool(s and txt(s).strip().casefold() not in {'na','n/a','\\','[no abstract available]'})
def read(p):
 with p.open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--raw',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();R=a.raw;O=a.out
 pvP={txt(r[0]):txt(r[15]) for r in rows(R/'13750_2023_318_MOESM4_ESM.xlsx','Included articles') if r[0] is not None};pvN={txt(r[0]) for r in rows(R/'13750_2023_318_MOESM2_ESM.xlsx','Citation screening') if txt(r[13]).casefold()=='no'};pvC=collections.defaultdict(set)
 for r in rows(R/'13750_2023_318_MOESM4_ESM.xlsx','Map database'):
  if not valid(r[2]):continue
  for f,v in [('taxon',txt(r[39])),('outcome',txt(r[51])),('taxon_outcome',txt(r[39])+' | '+txt(r[51]))]:
   if valid(v):pvC[f,v].add(txt(r[0]))
 for i,v in pvP.items():pvC['document_type',v].add(i)
 bddN={norm(r[1]) for r in rows(R/'ALL_citations.xlsx','Sheet1') if r[1] is not None};bddR={norm(r[3]):txt(r[11]) for r in rows(R/'Included_set_of_papers.xlsx','final_data_from_database_search') if r[3] is not None};bddP=set(bddR)&bddN;bddC=collections.defaultdict(set)
 for i in bddP:
  for c in re.split(',|\n',bddR[i]):
   if c.strip():bddC['evaluation_method',norm(c)].add(i)
 assert (len(pvN),len(pvP),len(pvC),len(bddN),len(bddP),len(bddC))==(8121,158,82,584,147,6)
 qa=collections.Counter()
 for dom,N,P,C in [('PV',pvN,set(pvP),pvC),('BDD',bddN,bddP,bddC)]:
  cats=[C[r['facet'],r['category']] for r in read(O/f'{dom}_categories.csv')];X=[P]+cats;pairs={};labels={}
  with gzip.open(O/f'{dom}_frozen_pairs.jsonl.gz','rt') as f:
   for line in f:
    z=json.loads(line);pid=z['pair_id'];A={x[0] for x in z['A']};B=set(z['B']);G=[x[0] for x in z['added_order']];L=A-B
    assert len(A)==len(z['A']) and len(B)==len(z['B']) and set(G)==B-A and len(G)==len(set(G)) and A|B<=N
    assert G==sorted(G,key=lambda i:(hashlib.sha256(f'R8-audit:{dom}:{i}'.encode()).hexdigest(),i))
    for i,y,cs in z['A']+z['added_order']:
     assert y==int(i in P) and cs==[j for j,c in enumerate(cats) if i in c];qa['raw_label_occurrences']+=1
    lost=[len(L&x) for x in X];d=[len(B&x)-len(A&x) for x in X]
    # Direct prefix cumulative counts, independently from hitting-time formula.
    prefix=[[0]*(len(G)+1) for x in X]
    for j,x in enumerate(X):
     p=0
     for t,i in enumerate(G,1):p+=i in x;prefix[j][t]=p
    pairs[pid]=(A,B,G,L,lost,d,prefix);qa['pair_ledgers']+=1
  nominal={}
  for r in read(O/f'{dom}_per_case.csv'):
   A,B,G,L,lost,d,prefix=pairs[int(r['pair_id'])];j=int(r['target_index'])+1;t=int(r['audit']);u=len(G)-t
   req={'C':[(0,1)],'CT':[(0,1),(j,0)],'TC':[(0,0),(j,1)],'CA':[(0,1)]+[(i,0) for i in range(1,len(X))]}[r['contract']]
   def decision(t):
    q=[(prefix[i][t]-lost[i],thr) for i,thr in req]
    return 'SWITCH' if all(lo>=thr for lo,thr in q) else ('KEEP' if any(lo+len(G)-t<thr for lo,thr in q) else 'HOLD')
   assert decision(t)==r['decision'] and (t==0 or decision(t-1)=='HOLD') and (r['decision']=='SWITCH')==all(d[i]>=thr for i,thr in req)
   assert (len(A),len(B),len(G),len(L),len(A&P),len(B&P),len(A&X[j]),len(B&X[j]),d[0],d[j],sum(v<0 for v in d[1:]),sum(bool(A&x) and not(B&x) for x in X[1:]),int(not(L&P)))==tuple(int(r[k]) for k in ['base_cost','candidate_cost','added','lost','base_count','candidate_count','base_target','candidate_target','delta_count','delta_target','categories_decreased','categories_new_zero','identity_preserved'])
   assert int(r['half_certified'])==int(t<=len(G)//2) and int(r['total_audit'])==len(A)+t
   assert all(int(hashlib.sha256(f"{r['seed']}:{i}".encode()).hexdigest(),16)%5==int(r['fold']) for i in A|B)
   if r['contract']=='C':nominal[r['cohort'],r['seed'],r['fold'],r['budget_pct'],r['facet'],r['category']]=(r['decision'],t)
   qa['contract_first_stop_checks']+=1
  for r in read(O/f'{dom}_error_sensitivity.csv'):
   A,B,G,L,lost,d,prefix=pairs[int(r['pair_id'])];e=int(r['error_budget']);t=int(r['audit'])
   def state(t):
    p=prefix[0][t];# count negative/positive coefficients directly from disclosed labels
    harmful=sum([p,len(L)-lost[0]]);helpful=t-p+lost[0];lo=p-lost[0]-min(e,harmful);hi=p-lost[0]+len(G)-t+min(e,helpful)
    return ('SWITCH' if lo>0 else 'KEEP' if hi<=0 else 'HOLD'),lo,hi
   z=state(t);assert z==(r['decision'],int(r['lower']),int(r['upper'])) and (t==0 or state(t-1)[0]=='HOLD') and (r['decision']!='HOLD' or t==len(G))
   if e==0:assert (r['decision'],t)==nominal[r['cohort'],r['seed'],r['fold'],r['budget_pct'],r['facet'],r['category']]
   qa['error_first_stop_checks']+=1
 print(json.dumps({'status':'PASS',**qa},indent=2));(O/'independent_QA.json').write_text(json.dumps({'status':'PASS',**qa},indent=2)+'\n')
if __name__=='__main__':main()
