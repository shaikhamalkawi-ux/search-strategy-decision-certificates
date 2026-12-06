# Original verification functions; unchanged AST.
import collections,copy,csv,gzip,io,itertools,json,random
from functools import lru_cache
from audit_packet import issue,sha,SCHEMA
from verify_packet import verify

def rows(z,n):return csv.DictReader(io.StringIO(z.read(n).decode()))

def lines(z,n):return (json.loads(s) for s in gzip.decompress(z.read(n)).splitlines())

def lab(i,v,c=()):return {'id':i,'label':v,'categories':list(c)}

def inp(context,mode,names,plans,known,settings):return {'schema':SCHEMA,'context':context,'mode':mode,'plans':[{'name':n,'ids':list(s)} for n,s in zip(names,plans)],'known':known,'settings':settings}

def write(p,o):p.write_text(json.dumps(o,indent=2,ensure_ascii=True)+'\n')

def portfolio(z,out):
 P={(r['review_id'],r['budget_fraction']):r for r in lines(z,'frozen_plans.jsonl.gz')};assert len(P)==45
 count=before=labels=0;example=None
 for r in lines(z,'audit_traces.jsonl.gz'):
  f=P[r['review_id'],r['budget_fraction']];names=f['methods'];plans=[[i for i,v in s] for s in f['plans']];all_y={}
  for s in f['plans']:
   for i,v in s:assert i not in all_y or all_y[i]==v;all_y[i]=v
  A=[lab(i,v) for i,v in f['plans'][0]];T=[lab(i,v) for i,v,_ in r['trace']];assert len(T)==r['screened'] and all(all_y[x['id']]==x['label'] for x in T)
  cfg={'identity':r['objective']=='identity','tolerance':r['tolerance']};ctx=f"SYNERGY+ v3.0 | {r['review_id']} | {r['budget_fraction']} | archived review-specific eligibility labels"
  x=inp(ctx,'portfolio',names,plans,A+T,cfg);p=issue(x);assert verify(p);d=p['decision'];assert d['status']=='CERTIFIED' and d['selected']==r['selected'] and d['certified_regret']==r['certified_regret'] and d['additional_screened']==r['screened'] and len(d['retained_observed_positives'])==r['incumbent_hits']+r['observed_new_positives'];assert len(d['eligible'])==r['eligible_plans']
  if T:
   p0=issue(inp(ctx,'portfolio',names,plans,A+T[:-1],cfg));assert verify(p0) and p0['decision']['status']=='HOLD';before+=1
  if r['review_id']=='Aouad_2024' and r['budget_fraction']==.05 and r['policy']=='estimated_winner' and r['objective']=='count' and r['tolerance']==3:
   example=p;write(out/'examples'/'aouad_2024_input.json',x);write(out/'examples'/'aouad_2024_certificate.json',p);write(out/'examples'/'aouad_2024_initial.json',inp(ctx,'portfolio',names,plans,A,cfg))
  count+=1;labels+=len(T)
 assert count==2160 and labels==116399 and example is not None
 return {'endpoints':count,'preceding_hold_states':before,'label_occurrences':labels,'case_count':len(P),'example':example['decision']|{'retained_observed_positives':len(example['decision']['retained_observed_positives'])}}

def boolean(z,out):
 total=collections.Counter();example=None
 for domain in ['PV','BDD']:
  cats=[r['facet']+' | '+r['category'] for r in rows(z,f'results/{domain}_categories.csv')];assert len(cats)==len(set(cats));pairs={r['pair_id']:r for r in lines(z,f'results/{domain}_frozen_pairs.jsonl.gz')};total['unique_pairs']+=len(pairs)
  def input_at(pid,contract,target,e,t):
   r=pairs[pid];a=r['A'];g=r['added_order'];assert 0<=t<=len(g);return inp(f'{domain} archived local Boolean replay | pair {pid} | admitted reference and category coding','pair',['incumbent','candidate'],[[i for i,v,c in a],r['B']],[lab(i,v,[cats[j] for j in c]) for i,v,c in a+g[:t]],{'contract':contract,'categories':cats,'target':target,'error_budget':e})
  @lru_cache(None)
  def state(pid,contract,target,e,t):
   x=input_at(pid,contract,target,e,t);p=issue(x);assert verify(p);d=p['decision'];return d['status'],tuple((b['lower'],b['upper']) for b in d['bounds'])
  for r in rows(z,f'results/{domain}_per_case.csv'):
   pid=int(r['pair_id']);c=r['contract'];target=cats[int(r['target_index'])] if c in ['CT','TC'] else None;t=int(r['audit']);assert state(pid,c,target,0,t)[0]==r['decision']
   if t:assert state(pid,c,target,0,t-1)[0]=='HOLD';total['contract_preceding_states']+=1
   total['contract_endpoints']+=1
   if example is None and domain=='PV' and r['cohort']=='matched_expansion' and c=='CA' and r['decision']=='KEEP' and int(r['delta_count'])>0 and int(r['categories_decreased'])>0 and 2<=int(r['added'])<=25 and int(r['base_cost'])<=120:
    x=input_at(pid,'CA',None,0,t);p=issue(x);example={'case':r,'decision':p['decision']};write(out/'examples'/'pv_category_input.json',x);write(out/'examples'/'pv_category_certificate.json',p);write(out/'examples'/'pv_category_initial.json',input_at(pid,'CA',None,0,0))
  for r in rows(z,f'results/{domain}_error_sensitivity.csv'):
   pid,e,t=map(int,[r['pair_id'],r['error_budget'],r['audit']]);s,b=state(pid,'C',None,e,t);assert s==r['decision'] and b==((int(r['lower']),int(r['upper'])),)
   if t:assert state(pid,'C',None,e,t-1)[0]=='HOLD';total['error_preceding_states']+=1
   total['error_endpoints']+=1
  total['distinct_packet_states']+=state.cache_info().currsize;state.cache_clear();print(domain,dict(total),flush=True)
 assert total['contract_endpoints']==total['error_endpoints']==52600 and example is not None
 return dict(total),example

def exhaustive():
 rng=random.Random(12725);n=states=pair_states=pair_completions=0
 for _ in range(360):
  U=[f'R{i}' for i in range(rng.randint(3,7))];k=rng.randint(1,len(U)-1);S=[rng.sample(U,k) for _ in range(rng.randint(2,4))];A=set(S[0]);y={i:rng.randrange(2) for i in U}
  for identity in (False,True):
   E=[j for j,p in enumerate(S) if not identity or {i for i in A if y[i]}<=set(p)];adds=sorted(set().union(*(set(S[j]) for j in E))-A);rng.shuffle(adds)
   for t in range(len(adds)+1):
    K=A|set(adds[:t]);unknown=adds[t:];x=inp('synthetic portfolio','portfolio',[str(j) for j in range(len(S))],S,[lab(i,y[i]) for i in sorted(K)],{'identity':identity,'tolerance':rng.randrange(4)});p=issue(x);assert verify(p);d=p['decision'];D=[[-10**9]*len(E) for j in E]
    for b in itertools.product((0,1),repeat=len(unknown)):
     z={i:y[i] for i in K}|dict(zip(unknown,b));c=[sum(z[i] for i in S[j]) for j in E]
     for j in range(len(E)):
      for h in range(len(E)):D[j][h]=max(D[j][h],c[h]-c[j])
     n+=1
    assert D==d['upper_difference'];states+=1
 for _ in range(240):
  U=[f'R{i}' for i in range(rng.randint(3,7))];A=set(rng.sample(U,rng.randrange(len(U)+1)));B=set(rng.sample(U,rng.randrange(len(U)+1)));G=sorted(B-A);L=A-B;t=rng.randrange(len(G)+1);K=A|set(G[:t]);y={i:rng.randrange(2) for i in sorted(K)};cs={i:([j for j in ['rare','common'] if rng.randrange(2)] if y[i] else []) for i in sorted(K)}
  for c in ['C','CT','TC','CA']:
   for e in ([0,1,2] if c=='C' else [0]):
    x=inp('synthetic pair','pair',['A','B'],[sorted(A),sorted(B)],[lab(i,y[i],cs[i]) for i in sorted(K)],{'contract':c,'categories':['rare','common'],'target':'rare' if c in ['CT','TC'] else None,'error_budget':e});p=issue(x);assert verify(p);bounds=p['decision']['bounds'];seen=sorted(((B-A)&K)|L);unseen=G[t:];lo=[999]*len(bounds);hi=[-999]*len(bounds)
    for f in itertools.product((0,1),repeat=len(seen)):
     if sum(f)>e:continue
     yy=y|{i:y[i]^v for i,v in zip(seen,f)}
     for comp in itertools.product(range(5) if c!='C' else range(2),repeat=len(unseen)):
      z=yy|{i:int(v>0) for i,v in zip(unseen,comp)};cc=cs|{i:([j for bit,j in enumerate(['rare','common']) if (v-1)&(1<<bit)] if v>0 else []) for i,v in zip(unseen,comp)}
      for j,b in enumerate(bounds):
       v=sum((1 if i in B else -1)*(z[i] if b['category'] is None else int(b['category'] in cc[i])) for i in A^B);lo[j]=min(lo[j],v);hi[j]=max(hi[j],v)
      pair_completions+=1
    assert [(b['lower'],b['upper']) for b in bounds]==list(zip(lo,hi));pair_states+=1
 return {'portfolio_states':states,'portfolio_completions':n,'pair_states':pair_states,'pair_completions':pair_completions}

def malformed(example):
 x=example['input'];checks=0
 def reject(p,expected=None):
  nonlocal checks
  try:verify(p,expected)
  except (ValueError,TypeError,KeyError):checks+=1;return
  raise AssertionError('verifier accepted bad packet')
 for mutate in [lambda p:p['decision'].update(certified_regret=-1),lambda p:p['decision'].update(selected='nonexistent'),lambda p:p['decision'].update(status='HOLD' if p['decision']['status']!='HOLD' else 'CERTIFIED'),lambda p:p['input']['known'][0].update(label=1-p['input']['known'][0]['label']),lambda p:p['input']['plans'][0]['ids'].reverse(),lambda p:p['input']['settings'].update(tolerance=99),lambda p:p.update(input_sha256='0'*64),lambda p:p['input'].update(context='changed review')]:
  p=copy.deepcopy(example);mutate(p);reject(p)
 for mutate in [lambda y:y['known'].append(y['known'][0]),lambda y:y['known'].pop(0),lambda y:y['known'][0].update(label=True),lambda y:y['known'][0].update(label=2),lambda y:y['known'][0].update(id='unknown'),lambda y:y['plans'][0]['ids'].append(y['plans'][0]['ids'][0]),lambda y:y['plans'][1].update(name=y['plans'][0]['name']),lambda y:y['settings'].update(tolerance=-1),lambda y:y['settings'].update(identity=1),lambda y:y.update(hidden_labels={}),lambda y:y['plans'][1]['ids'].pop(),lambda y:y.update(context='')]:
  y=copy.deepcopy(x);mutate(y)
  try:issue(y)
  except (ValueError,TypeError,KeyError):checks+=1
  else:raise AssertionError('issuer accepted malformed input')
  reject({'input':y,'input_sha256':sha(y),'decision':example['decision']})
 y=copy.deepcopy(x);y['context']='a different snapshot';reject(issue(y),example['input_sha256']);return checks
