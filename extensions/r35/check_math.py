#!/usr/bin/env python3
"""Exact integer-state proof conformance and frozen-policy counterexample."""
import argparse,itertools,json,sys
from pathlib import Path
import run_r35 as q
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'reproduction'/'clef'));import run_transfer as r
q.base,q.focused=r.base,r.focused;q.gco=q.coroutine(r.base.audit);q.wco=q.coroutine(r.focused.audit)
checks=0;conditions=0
for M in range(13):
 for d in range(M+3):
  for p0 in range(M+1):
   for f0 in range(M-p0+1):
    u=M-p0-f0;completion=[p0+x-d for x in range(u+1)]
    # Incumbent always safe, alternative safe if all compatible differences >=0.
    regrets=[max(0,max(completion))]
    if min(completion)>=0:regrets.append(max(0,-min(completion)))
    R=min(regrets);formula=0 if p0>=d else max(0,M-d-f0);assert R==formula;checks+=1
    for tau in range(7):
     assert (R<=tau)==(p0>=d or f0>=M-d-tau);conditions+=1
plans=[['a1','a2','a3','a4'],['b1','b2','b3','b4']];inc=dict(zip(plans[0],[0,0,0,1]));examples=[]
for bits in itertools.product((0,1),repeat=4):
 y={**inc,**dict(zip(plans[1],bits))}
 for tau in (0,1,3):
  g=r.base.audit(plans,inc,r.Reveal(y,inc),'pair-example','greedy_safe_regret',False);w=r.focused.audit(plans,inc,r.Reveal(y,inc),False,tau,'estimated_winner');G=g['first'][tau]['t'];W=len(w['trace'])
  H,virtual,cached,cert=q.race(plans,inc,r.Reveal(y,inc),'pair-example',tau,0);q.independent_stop(plans,inc,y,H,tau);assert len(H)<=min(4,2*min(G,W))
  if tau==0 and bits in ((1,0,0,0),(0,0,0,1)):
   examples.append(dict(hidden_labels=list(bits),G=G,W=W,H=len(H),G_order=[x[0] for x in g['trace'][:G]],W_order=[x[0] for x in w['trace']],H_order=[x[0] for x in H]))
assert {(x['G'],x['W'],x['H']) for x in examples}=={(1,2,1),(3,1,2)}
a.out.mkdir(parents=True,exist_ok=True);res={'pair_integer_state_checks':checks,'pair_threshold_checks':conditions,'synthetic_policy_cases':48,'synthetic_examples':examples,'status':'PASS'};(a.out/'math_QA.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
