#!/usr/bin/env python3
"""Compare the browser arithmetic and recommendation order to the unchanged Python tool.
Run: python tests/test_browser_core.py (Node.js must be installed)."""
from pathlib import Path
import sys, random, json, subprocess, copy, itertools, hashlib
ROOT=Path(__file__).resolve().parents[1]
TOOL=ROOT/'reproduction'/'primary'/'decision_tool'
sys.path.insert(0,str(TOOL/'tool'))
from audit_packet import decide, sha
from target_policy import TargetAudit
from verify_packet import verify

def run_js(states):
    script="""const fs=require('fs'),c=require(process.argv[1]);const states=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(states.map(z=>({decision:c.decide(z.x),next:c.recommend(z.x,z.policy),canonical:c.canonical(z.x)}))));"""
    p=subprocess.run(['node','-e',script,str(ROOT/'web/core.js')],input=json.dumps(states),text=True,check=True,capture_output=True)
    return json.loads(p.stdout)

def exact_bound(x,d):
    # Independent enumeration of all unknown binary completions for these small synthetic inputs.
    plans={p['name']:set(p['ids']) for p in x['plans']};known={r['id']:r['label'] for r in x['known']};names=d['eligible'];S=[plans[n] for n in names];unknown=sorted(set().union(*S)-known.keys());rows=[]
    for bits in itertools.product((0,1),repeat=len(unknown)):
        y=known|dict(zip(unknown,bits));rows.append([sum(y[i] for i in s) for s in S]);
    expected=[[max(r[h]-r[j] for r in rows) for h in range(len(S))] for j in range(len(S))];assert expected==d['upper_difference']
    return len(rows)

def main():
    rng=random.Random(127);states=[];expected=[];completions=0;paths=0
    def path(x,labels,policy):
        nonlocal completions,paths
        x=copy.deepcopy(x);eng=TargetAudit(x,policy);paths+=1
        while True:
            d=decide(x);r=eng.suggest();nxt={'id':r[0],'target':x['plans'][r[1]]['name']} if r else None
            assert eng.state()['selected']==d['selected'] and eng.state()['regret']==d['certified_regret'];completions+=exact_bound(x,d)
            states.append({'x':copy.deepcopy(x),'policy':policy});expected.append((d,nxt,sha(x)))
            if not r:break
            v=labels[r[0]];eng.disclose(r[0],v);x['known'].append({'id':r[0],'label':v,'categories':[]})
    fixture=json.loads((TOOL/'examples/portfolio_input.json').read_text());labels={'A':1,'B':0,'C':1,'D':0,'E':1,'F':1,'G':0}
    for pol in ('estimated_winner','estimated_effort'):path(fixture,labels,pol)
    for t in range(300):
        k=rng.randint(1,6);n=rng.randint(k,min(k+5,10));J=rng.randint(2,8);ids=[f'R{i:02}' for i in range(n)];y={i:rng.randrange(2) for i in ids};p=[{'name':f'Plan {j}','ids':rng.sample(ids,k)} for j in range(J)];x={'schema':'search-revision-audit/v1','context':'Synthetic test café — Δ','mode':'portfolio','plans':p,'known':[{'id':i,'label':y[i],'categories':[]} for i in p[0]['ids']],'settings':{'tolerance':rng.choice([0,0,0,1,2]),'identity':rng.choice([True,False])}}
        for pol in ('estimated_winner','estimated_effort'):path(x,y,pol)
    rows=run_js(states);assert len(rows)==len(expected)
    for k,(row,(d,next_,h)) in enumerate(zip(rows,expected)):
        assert row['decision']==d,(k,'decision',row,d)
        assert row['next']==next_,(k,'next',row['next'],next_)
        assert hashlib.sha256(row['canonical'].encode()).hexdigest()==h,(k,'digest')
        verify({'input':states[k]['x'],'input_sha256':h,'decision':row['decision']})
    # Verify inline page matches the tested core.
    assert (ROOT/'index.html').read_text()==(ROOT/'web/ui.html').read_text().replace('/* CORE_INSERT */',(ROOT/'web/core.js').read_text())
    print(json.dumps({'status':'PASS','synthetic_paths':paths,'matched_decisions':len(rows),'matched_recommendations_or_terminal_states':len(rows),'exhaustive_binary_completions_checked':completions,'verified_python_packets':len(rows),'inline_core_identical':True,'scope':'Synthetic implementation checks only; no empirical result, live deployment, or usability claim.'},indent=2))
if __name__=='__main__':main()
