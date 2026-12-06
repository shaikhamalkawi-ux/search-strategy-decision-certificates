#!/usr/bin/env python3
"""Replay R17 exact minima and complete R18/R19 portfolio audit from fixed original sources.
Private plan fixtures are a separate offline test, never a source-only pass.
"""
import argparse, collections, csv, hashlib, itertools, json, math, platform, sys
from pathlib import Path
import numpy, scipy, sklearn
if not __debug__: raise RuntimeError('Assertions required; do not use -O')
ROOT=Path(__file__).resolve().parent; PRIMARY=ROOT.parent/'primary'
sys.path[:0]=[str(ROOT/'frozen'),str(PRIMARY),str(PRIMARY/'code'),str(PRIMARY/'source_kit')]
from replay_primary import source_groups,load_dev
from restore_sources import restore,digest_file
from frozen_four import frozen_four
from run_external import parse_review
import frozen_case_loader as base
from run_r18 import audit as target, POLICIES, TAUS
from verify_r18 import direct
from witness import cover,synthetic as witness_synthetic,TASKS
from audit_external import audit_case,summarize as external_summary
from brute_fixture import brute
from target_fixture import synthetic as target_synthetic
# Attach only the frozen exhaustive fixture helper for the historical synthetic test.
base.brute=brute
METHODS=base.METHODS; ORDERS=base.ORDERS

def load(p):return json.loads(p.read_text(encoding='utf-8'))
def canonical(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def csvrows(rows):return [{k:'' if v is None else str(v) for k,v in r.items()} for r in rows]
def match(name,rows,lock):
    h=canonical(rows);e=lock[name];assert (len(rows),h)==(e['rows'],e['sha256']),(name,len(rows),h,e)
    print('REFERENCE PASS',name,len(rows),flush=True);return len(rows)

def reconstruct(raw):
    lock=load(PRIMARY/'reference/cohort_lock.json');groups,ext,old,n=source_groups(raw,lock)
    result={'development':[],'external':[]};N=collections.Counter();P=collections.Counter()
    for cohort,source in [('development',groups),('external',ext)]:
        for rid,p in sorted(source.items()):
            data,title,_=load_dev(p) if cohort=='development' else parse_review(p,old)
            rr=frozen_four(rid,data,title);N[cohort]+=rr['N'];P[cohort]+=rr['P']
            for f in lock['budgets']:
                k=math.ceil(f*rr['N']);seqs=[rr['plans'][m][:k] for m in METHODS]
                result[cohort].append(dict(review_id=rid,budget_fraction=f,N=rr['N'],P=rr['P'],plans=[[[i,data[i][2]] for i in s] for s in seqs]))
            print('SOURCE PLAN PASS',cohort,rid,flush=True)
    assert dict(N)=={'development':169280,'external':51524} and dict(P)=={'development':2834,'external':1354}
    return result,{'publisher_members':n,'source_wrappers':18,'historical_label_ids':len(old),'records':dict(N),'positives':dict(P)}

def unpack(c):
    plans=[];y={};k=math.ceil(c['N']*c['budget_fraction'])
    for seq in c['plans']:
        ids=tuple(i for i,v in seq);assert len(ids)==len(set(ids))==k;plans.append(ids)
        for i,v in seq:assert v in (0,1) and (i not in y or y[i]==v);y[i]=v
    assert len(plans)==4
    return plans,y

def verify_witness(S,E,j,y,task,tau,t):
    # Independent signed-membership check of the integer lower bound and feasible witness.
    K=S[0];U=set.union(*(S[h] for h in E))-K;H=[h for h in E if h!=j];assert H==t['rivals']
    def diff(h,known):
        return sum((int(i in S[h])-int(i in S[j]))*y[i] if i in known else max(0,int(i in S[h])-int(i in S[j])) for i in S[h]|S[j])
    def threshold(h):return -int(h<j) if task=='tie_exact' else (0 if h==0 else tau)
    d=[max(0,diff(h,K)-threshold(h)) for h in H];assert d==t['demands']
    masks={};cap=collections.Counter()
    for i in U:
        b=0
        for q,h in enumerate(H):
            coeff=int(i in S[h])-int(i in S[j]);r=max(0,coeff)-coeff*y[i];assert r in (0,1);b+=r<<q
        masks[i]=b
        if b:cap[b]+=1
    assert dict(cap)==t['capacity'];feasible=all(diff(h,K|U)<=threshold(h) for h in H);assert feasible==t['feasible']
    if not feasible:return
    W=set(t['witness_ids']);assert len(W)==len(t['witness_ids'])==t['upper'] and W<=U
    assert collections.Counter(masks[i] for i in W)==collections.Counter({b:v for b,v in t['witness_counts'].items() if v})
    assert all(diff(h,K|W)<=threshold(h) for h in H)
    lam=t['dual_multiplier_twice'];assert len(lam)==len(d) and all(isinstance(v,int) and v>=0 for v in lam)
    val=sum(l*v for l,v in zip(lam,d))-sum(max(0,sum(lam[q] for q in range(len(H)) if masks[i]>>q&1)-2) for i in U)
    assert val==t['dual_twice'] and (val+1)//2==t['lower']==t['upper'] and t['exact']

def oracle_case(rid,f,plans,y):
    S=list(map(set,plans));K=S[0];pos={i for i in K if y[i]};rows=[];targets=[];costs={}
    for obj in ('count','identity'):
        E=[j for j in range(4) if obj=='count' or pos<=S[j]];M=len(set.union(*(S[j] for j in E))-K);nt=int(len({frozenset(S[j]) for j in E})>1)
        for task,tau in TASKS:
            group=[]
            for j in E:
                t=cover(S,E,j,y,task,tau);verify_witness(S,E,j,y,task,tau,t);group.append(t)
                targets.append(dict(review=rid,budget=f,objective=obj,task=task,tolerance=tau,**{k:v for k,v in t.items() if k in ('target','rivals','demands','capacity','feasible','lower','upper','exact')}))
            feasible=[t for t in group if t['feasible']];assert feasible;best=min(feasible,key=lambda t:(t['upper'],t['target']));hi=best['upper'];assert min(t['lower'] for t in feasible)==hi
            rows.append(dict(review_id=rid,budget_fraction=f,objective=obj,task=task,tolerance=tau,nontrivial=nt,incumbent_screened=len(K),M=M,eligible_plans=len(E),feasible_targets=len(feasible),oracle_min=hi,oracle_target=METHODS[best['target']],oracle_exact=1))
            if task=='safe_regret':costs[obj,tau]=hi
    return rows,targets,costs

def verify_path(S,E,y,trace,tau,selected,R,half_R):
    # Independent incremental signed-membership check at every prefix.
    known={i:y[i] for i in S[0]};U=set.union(*(S[j] for j in E))-known.keys();M=len(U);T=len(trace)
    D={(j,h):sum(known.get(i,0) for i in S[h]-S[j])-sum(known.get(i,0) for i in S[j]-S[h])+len((S[h]-S[j])-known.keys()) for j in E for h in E}
    score={j:sum(y[i] for i in S[j]) for j in E};prev=None;safe_prev=set();half=min(M//2,T)
    for t in range(T+1):
        safe=[j for j in E if D[j,0]<=0];reg={j:max(D[j,h] for h in E) for j in E};j=min(safe,key=lambda q:(reg[q],q));r=reg[j]
        assert 0<=max(score.values())-score[j]<=r and score[j]>=score[0];assert prev is None or r<=prev;assert safe_prev<=set(safe);prev=r;safe_prev=set(safe)
        assert (r<=tau)==(t==T)
        if t in (0,half,T):assert direct(S,E,known)[:3]==(j,r,D[j,0])
        if t==half:assert r==half_R
        if t==T:assert (METHODS[j],r)==(selected,R);break
        i,v,*_=trace[t];assert i in U and i not in known and v==y[i];known[i]=v
        for j0 in E:
            for h in E:
                coeff=int(i in S[h])-int(i in S[j0]);D[j0,h]-=max(0,coeff)-coeff*v
    return T+1

def development(c,plans,y,oracle):
    rid,f=c['review_id'],c['budget_fraction'];inc={i:y[i] for i in plans[0]};S=list(map(set,plans));counts=[sum(y[i] for i in p) for p in S];rows=[];traces=[];checks=0
    for identity in (False,True):
        obj='identity' if identity else 'count';B={s:base.audit(plans,inc,y.__getitem__,rid,s,identity) for s in ORDERS}
        for tau in TAUS:
            for pol in POLICIES:
                z=target(plans,inc,y.__getitem__,identity,tau,pol);E=z['E'];M=z['M'];best=max(counts[j] for j in E);stop=z['stop'];half=z['half'];o=oracle[obj,tau];t=stop['t'];assert o<=t<=M
                row=dict(review_id=rid,budget_fraction=f,objective=obj,tolerance=tau,policy=pol,M=M,k=len(inc),nontrivial=int(len({frozenset(plans[j]) for j in E})>1),oracle=o,screened=t,certified_regret=stop['R'],actual_regret=best-counts[stop['selected']],selected=METHODS[stop['selected']],half_screened=half['t'],half_certificate=half['R'],half_actual=best-counts[half['selected']],half_met=int(half['R']<=tau),new_positives=stop['gained'],**{s+'_cost':B[s]['first'][tau]['t'] for s in ORDERS},**{s+'_half_met':int(B[s]['checkpoints'][.5]['R']<=tau) for s in ORDERS})
                checks+=verify_path(S,E,y,z['trace'],tau,row['selected'],row['certified_regret'],row['half_certificate']);rows.append(row);traces.append(dict(review_id=rid,budget=f,objective=obj,tau=tau,policy=pol,**z))
    return rows,traces,checks

def dev_summary(rows):
    out=[]
    for obj,tau,pol,scope in itertools.product(('count','identity'),TAUS,POLICIES,('all','nontrivial')):
        x=[r for r in rows if (r['objective'],r['tolerance'],r['policy'])==(obj,tau,pol) and (scope=='all' or r['nontrivial'])];tot=lambda k:sum(r[k] for r in x);M=tot('M');t=tot('screened');old=tot('greedy_safe_regret_cost');oracle=tot('oracle');K=tot('k');s=dict(objective=obj,tolerance=tau,policy=pol,scope=scope,cases=len(x),M=M,k=K,screened=t,oracle=oracle,greedy=old,saved_added=(M-t)/M if M else 0,saved_total=(M-t)/(M+K),relative_vs_greedy=(old-t)/old if old else 0,excess_vs_oracle=t-oracle,half_met=tot('half_met'),half_oracle=sum(r['oracle']<=r['M']//2 for r in x),half_greedy=tot('greedy_safe_regret_half_met'))
        for sched in ORDERS:
            s[sched+'_cost']=tot(sched+'_cost');s[sched+'_wins']=sum(r['screened']<r[sched+'_cost'] for r in x);s[sched+'_ties']=sum(r['screened']==r[sched+'_cost'] for r in x);s[sched+'_losses']=sum(r['screened']>r[sched+'_cost'] for r in x)
        out.append(s)
    return out

def run_cases(cases,lock,out):
    matches={};checks=collections.Counter();match('development_plans',cases['development'],lock);match('external_plans',cases['external'],lock)
    syn={'r17':witness_synthetic(),'r18':target_synthetic()};assert syn['r17']==lock['r17_synthetic'] and syn['r18']==lock['r18_synthetic'];print('SYNTHETIC PASS',syn,flush=True)
    O=[];T=[];dr=[];dt=[];er=[];et=[]
    for c in cases['development']:
        plans,y=unpack(c);r,t,oracle=oracle_case(c['review_id'],c['budget_fraction'],plans,y);O.extend(r);T.extend(t);r,z,n=development(c,plans,y,oracle);dr.extend(r);dt.extend(z);checks['development_prefixes']+=n;print('DEVELOPMENT PASS',c['review_id'],c['budget_fraction'],flush=True)
    for name,x in [('r17_targets',T),('r17_oracle_rows',csvrows(O)),('r18_rows',csvrows(dr)),('r18_traces',dt),('r18_summary',csvrows(dev_summary(dr)))]:matches[name]=match(name,x,lock)
    for c in cases['external']:
        plans,y=unpack(c);r,z,q=audit_case(c['review_id'],c['budget_fraction'],c['N'],c['P'],plans,y);er.extend(r);et.extend(z);S=list(map(set,plans));pos={i for i in S[0] if y[i]}
        for x in z:
            E=[j for j in range(4) if x['objective']=='count' or pos<=S[j]];checks['external_prefixes']+=verify_path(S,E,y,x['trace'],x['tolerance'],x['selected'],x['certified_regret'],x['half_certificate'])
        print('EXTERNAL PASS',c['review_id'],c['budget_fraction'],flush=True)
    for name,x in [('r19_rows',csvrows(er)),('r19_traces',et),('r19_summary',csvrows(external_summary(er)))]:matches[name]=match(name,x,lock)
    assert sum(t['feasible'] for t in T)==1580 and sum(not t['feasible'] for t in T)==910
    # These detailed case counts and summaries are written only to the caller's output directory.
    # Do not upload this directory as a public CI artifact.
    for filename,table in [('r17_oracle_per_case.csv',O),('r18_per_case.csv',dr),('r18_summary.csv',dev_summary(dr)),('r19_per_case.csv',er),('r19_summary.csv',external_summary(er))]:
        with (out/filename).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=list(table[0]));w.writeheader();w.writerows(table)
    return dict(status='PASS',matched_reference_rows=matches,exact_feasible_targets=1580,infeasible_targets=910,independent_prefix_checks=dict(checks),synthetic=syn,scope='Frozen R17 minimum and all R18/R19 portfolio audit results; not a new cohort or human study. Witness identities are not distributed.')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--raw',type=Path);p.add_argument('--cache',type=Path);p.add_argument('--download',action='store_true');p.add_argument('--archived-plan-fixture',type=Path,help='Private offline test input only; does not establish raw-source reconstruction.');a=p.parse_args()
    assert platform.python_version()=='3.13.5' and (numpy.__version__,scipy.__version__,sklearn.__version__)==('2.3.5','1.17.0','1.8.0')
    a.out.mkdir(parents=True,exist_ok=False);lock=load(ROOT/'reference_lock.json')
    for n,v in lock['lineage'].items():assert digest_file(ROOT/'frozen'/n)==v['curated_sha256'],n
    if a.archived_plan_fixture:
        assert not a.raw and not a.cache and not a.download;cases=load(a.archived_plan_fixture);source={'mode':'private archived plan fixture only; not source retrieval or rank reconstruction'}
    else:
        if a.raw:assert not a.download and not a.cache;raw=a.raw
        else:
            raw=a.out/'raw';recipes=load(PRIMARY/'source_kit/archive_recipes.json');recipes={'wrappers':recipes['wrappers'],'direct':[],'optional_lineage':[]};r=restore(load(PRIMARY/'source_kit/source_registry.json'),recipes,a.cache or a.out/'publisher_cache',raw,a.download);assert r['wrappers']==18 and r['source_members']==177
        cases,source=reconstruct(raw);source['mode']='publisher download' if a.download else 'exact local source wrappers or verified cache'
    q=run_cases(cases,lock,a.out);q['source']=source;(a.out/'QA.json').write_text(json.dumps(q,indent=2,sort_keys=True)+'\n');print(json.dumps(q,indent=2),flush=True)
if __name__=='__main__':main()
