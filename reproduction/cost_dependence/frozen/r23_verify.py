import csv,json,gzip,collections,hashlib,zipfile,math
from pathlib import Path
p=Path(__file__).parent;out=p/'results'
def gz(n):
 with gzip.open(p/'ext'/n,'rt') as f:return [json.loads(x) for x in f]
meta={(x['review_id'],x['id']):tuple(int(x[k]) for k in ('title_words','abstract_words','abstract_missing')) for x in csv.DictReader(open(out/'record_cost_metadata.csv'))}
plans={(r['review_id'],r['budget_fraction']):r for r in gz('frozen_plans.jsonl.gz')};traces=[dict(r,budget=r['budget_fraction'],certificate=r['certified_regret']) for r in gz('audit_traces.jsonl.gz') if r['objective']=='count' and r['tolerance']==3]+[dict(r,policy='expected_one_step') for r in json.loads((out/'new_traces.json').read_text())]
rows={(r['review_id'],float(r['budget']),r['policy'],r['scenario']):r for r in csv.DictReader(open(out/'per_case.csv'))};assert len(rows)==945
states=costchecks=0
for r in traces:
 key=(r['review_id'],r['budget']);b=plans[key];S=[set(i for i,v in s) for s in b['plans']];y={i:v for s in b['plans'] for i,v in s};K={i:y[i] for i in S[0]};U=set.union(*S)-S[0];a=[]
 # direct set arithmetic; no reuse of scheduler or certificate code
 for t in range(len(r['trace'])+1):
  unknown=U-K.keys();C=[sum(K.get(i,0) for i in s) for s in S];D=[[C[h]-C[j]+len((S[h]-S[j])&unknown) for h in range(4)]for j in range(4)];safe=[j for j in range(4) if D[j][0]<=0];j=min(safe,key=lambda j:(max(D[j]),j));reg=max(D[j]);states+=1
  if t<len(r['trace']):
   assert reg>3;i,v,*_=r['trace'][t];assert i in unknown and y[i]==v;K[i]=v;a.append(i)
  else:assert reg<=3 and reg==r['certificate'] and b['methods'][j]==r['selected'];assert sum(y[i] for i in S[j])>=sum(y[i] for i in S[0]);assert max(sum(y[i] for i in s) for s in S)-sum(y[i] for i in S[j])<=reg
 for sc in ('unit','text_length','missing_abstract_penalty'):
  def cost(i):
   t,a,m=meta[key[0],i];return 1 if sc=='unit' else 100+t+a+(300*m if sc=='missing_abstract_penalty' else 0)
  row=rows[key[0],key[1],r['policy'],sc];assert (int(row['additional']),int(row['incumbent']),int(row['full_added']))==(sum(map(cost,a)),sum(map(cost,S[0])),sum(map(cost,U)));costchecks+=3
q=dict(status='PASS',paths=len(traces),direct_states=states,cost_scalar_checks=costchecks);(out/'independent_QA.json').write_text(json.dumps(q,indent=2)+'\n');print(q)
