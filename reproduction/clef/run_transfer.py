#!/usr/bin/env python3
"""Portable R31 calculation body; policy functions and per-case formulas unchanged.
The source adapter reconstructs original input; output QA explicitly states the input route.
"""
from pathlib import Path
import argparse,collections,csv,hashlib,json,math,sys,itertools
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'primary'/'code'))
import frozen_case_loader as base
import run_r18 as focused
from source_adapter import prepare, norm, sha
BUDGETS=(.01,.05,.10);TAUS=(0,1,3,5)
class Reveal:
    def __init__(self,y,inc):self._y=y;self.inc=set(inc);self.used=set()
    def __call__(self,i):
        assert i not in self.inc and i not in self.used and i in self._y
        self.used.add(i);return self._y[i]

def independent_prefix(plans,inc,y,trace,taus):
    """Separate direct set-based arithmetic for every prefix (not policy deltas)."""
    S=list(map(set,plans));U=set.union(*S)-set(inc);M=len(U);K=dict(inc);J=len(S);full=[sum(y[i] for i in s) for s in S];first={};prev=None;checks=0;target_counts=collections.Counter();states=[]
    for t in range(len(trace)+1):
        unknown=[s-K.keys() for s in S];counts=[sum(K[i] for i in s if i in K) for s in S]
        D=[[counts[h]-counts[j]+len(unknown[h]-unknown[j]) for h in range(J)] for j in range(J)]
        safe=[j for j in range(J) if D[j][0]<=0];reg=[max(D[j]) for j in range(J)];sel=min(safe,key=lambda j:(reg[j],j));r=reg[sel];actual=max(full)-full[sel]
        assert full[sel]>=full[0] and 0<=actual<=r and (prev is None or r<=prev);prev=r;checks+=1
        state={'t':t,'selected':sel,'R':r,'actual_regret':actual,'true_selected_hits':full[sel],'incumbent_upper_loss':D[sel][0],'safe':safe,'gained':sum(K[i] for i in K.keys()-inc.keys())}
        for tau in taus:
            if r<=tau and tau not in first:first[tau]=state.copy()
        if t==len(trace):break
        i,v,target=trace[t];assert i in U and i not in K and y[i]==v;K[i]=v
    return first,checks,state,full

def write_csv(path,rows):
    assert rows
    with path.open('w',newline='',encoding='utf8') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def run(cases,source,transport,old,codes,titles,priorqa,outdir,source_note):
    outdir.mkdir(parents=True,exist_ok=False)
    admission=[];out=[];checks=0;trace_rows=[];filtered_sets={};full_traces=0;projection_rows=[]
    for topic,c in sorted(cases.items()):
        m=c['meta'];ids=c['ids'];ys=dict(zip(ids,c['y']));prior_matches=titles.get(norm(m['title']),[]);same=topic.upper() in codes or bool(prior_matches)
        retained=set(ids)-old;exclude_reason='REVIEW_ID_OR_TITLE_OVERLAP' if same else 'EMPTY_AFTER_PMID_EXCLUSION' if not retained else ''
        projection_rows.append({'topic':topic,'projection_sha256':c['projection_digest'],'records':len(ids),'included':sum(ys.values()),'source_complete':m['full_coverage']})
        admission.append(dict(topic=topic,domain=m['domain'],title=m['title'],source_records=m['source_unique'],qrel_records=m['qrel_unique'],qrel_included=m['qrel_positive'],common_records=len(ids),common_included=sum(ys.values()),full_source_coverage=m['full_coverage'],prior_pmid_excluded=len(set(ids)&old),prior_pmid_included_excluded=sum(ys[i] for i in set(ids)&old),review_overlap=same,prior_title_matches='|'.join(str(x.get('key')) for x in prior_matches),admitted_records=0 if exclude_reason else len(retained),admitted_included=0 if exclude_reason else sum(ys[i] for i in retained),status=exclude_reason or 'ADMIT'))
        if exclude_reason:continue
        filtered_sets[topic]=retained
        # String record IDs preserve the exact frozen policy's ID tie-break convention.
        y={str(i):ys[i] for i in retained};rr=[[str(i) for i in r if i in retained] for r in c['rankings']];n=len(retained)
        assert all(len(r)==n and set(r)==set(y) for r in rr)
        for f in BUDGETS:
            k=math.ceil(n*f);plans=[r[:k] for r in rr];inc={i:y[i] for i in plans[0]};M=len(set().union(*map(set,plans))-inc.keys());rid=f'CLEF2019|{topic}|{f:.2f}';U=set().union(*map(set,plans))-inc.keys();assert len(U)==M
            oracle=max(sum(y[i] for i in p) for p in plans);nontrivial=len({frozenset(p) for p in plans})>1
            # Compare original baseline's complete zero-tolerance trajectory to each focused tau.
            cb=Reveal(y,inc);b=base.audit(plans,inc,cb,rid,'greedy_safe_regret',False);assert b['M']==M and b['eligible']==list(range(4))
            fs,cnt,last,full=independent_prefix(plans,inc,y,b['trace'],TAUS);checks+=cnt;full_traces+=1
            for tau in TAUS:
                s=b['first'][tau];v=fs[tau];assert all(s[key]==v[key] for key in ('t','selected','R','incumbent_upper_loss','safe','gained'))
                ca=Reveal(y,inc);q=focused.audit(plans,inc,ca,False,tau,'estimated_winner');assert q['M']==M and q['E']==list(range(4))
                f2,cnt,last,full2=independent_prefix(plans,inc,y,q['trace'],[tau]);checks+=cnt;full_traces+=1
                z=f2[tau];assert last==z and full2==full and all(q['stop'][key]==z[key] for key in ('t','selected','R','incumbent_upper_loss','safe','gained'));assert z['actual_regret']<=tau and v['actual_regret']<=tau
                out.append(dict(topic=topic,domain=m['domain'],budget_fraction=f,tolerance=tau,N=n,P=sum(y.values()),incumbent_k=k,M=M,nontrivial=nontrivial,incumbent_hits=sum(inc.values()),best_hits=oracle,reference_extra=v['t'],target_extra=z['t'],reference_total=k+v['t'],target_total=k+z['t'],reference_regret=v['actual_regret'],target_regret=z['actual_regret'],reference_certified=v['R'],target_certified=z['R'],reference_selected=v['selected'],target_selected=z['selected'],reference_gains=v['gained'],target_gains=z['gained']))
                trace_rows.append({'topic':topic,'budget_fraction':f,'tolerance':tau,'reference_trace_sha256':sha(json.dumps(b['trace'][:v['t']],separators=(',',':')).encode()),'target_trace_sha256':sha(json.dumps(q['trace'],separators=(',',':')).encode()),'list_sha256':sha(json.dumps(plans,separators=(',',':')).encode())})
        print('PASS',topic,n,sum(y.values()),flush=True)
    assert out and len(out)==len(filtered_sets)*3*4
    def agg(rows):
        b=sum(r['reference_extra'] for r in rows);t=sum(r['target_extra'] for r in rows);B=sum(r['reference_total'] for r in rows);T=sum(r['target_total'] for r in rows)
        groups=collections.defaultdict(lambda:[0,0]);
        for r in rows:groups[r['topic']][0]+=r['reference_extra'];groups[r['topic']][1]+=r['target_extra']
        return dict(topics=len(groups),portfolios=len(rows),nontrivial=sum(r['nontrivial'] for r in rows),full_extra=sum(r['M'] for r in rows),reference_extra=b,target_extra=t,reference_total=B,target_total=T,extra_saving=(b-t)/b if b else None,total_saving=(B-T)/B,topic_wins=sum(x>y for x,y in groups.values()),topic_ties=sum(x==y for x,y in groups.values()),topic_losses=sum(x<y for x,y in groups.values()),portfolio_wins=sum(r['target_extra']<r['reference_extra'] for r in rows),portfolio_ties=sum(r['target_extra']==r['reference_extra'] for r in rows),portfolio_losses=sum(r['target_extra']>r['reference_extra'] for r in rows))
    summary=[]
    for tau in TAUS:
        rows=[r for r in out if r['tolerance']==tau]
        for domain in ('ALL','DTA','Intervention'):
            x=[r for r in rows if domain=='ALL' or r['domain']==domain]
            if x:summary.append(dict(tolerance=tau,domain=domain,**agg(x)))
    primary=[r for r in out if r['tolerance']==3];loo=[dict(omitted=i,**agg([r for r in primary if r['topic']!=i])) for i in sorted(filtered_sets)]
    bybudget=[dict(budget=f,**agg([r for r in primary if r['budget_fraction']==f])) for f in BUDGETS]
    topiccost=[dict(topic=i,**agg([r for r in primary if r['topic']==i])) for i in sorted(filtered_sets)]
    pairs=[];union=set().union(*filtered_sets.values());edges=[]
    for x,y in itertools.combinations(sorted(filtered_sets),2):
        n=len(filtered_sets[x]&filtered_sets[y]);
        if n:edges.append((x,y));pairs.append({'a':x,'b':y,'shared_pmids':n})
    unvisited=set(filtered_sets);components=[]
    while unvisited:
        root=min(unvisited);seen={root};stack=[root]
        while stack:
            u=stack.pop()
            for aa,bb in edges:
                v=bb if aa==u else aa if bb==u else None
                if v and v not in seen:seen.add(v);stack.append(v)
        unvisited-=seen;components.append(sorted(seen))
    qa={'stage':'R31 fixed-ranking independent-source transfer','source_files':len(source),'source_bytes':sum(s['bytes'] for s in source),'source_topics':len(cases),'admitted_topics':len(filtered_sets),'prior_pmid_excluded':sum(r['prior_pmid_excluded'] for r in admission),'prior_review_excluded':sum(bool(r['review_overlap']) for r in admission),'admitted_records':sum(r['admitted_records'] for r in admission),'admitted_included':sum(r['admitted_included'] for r in admission),'unique_admitted_pmids':len(union),'overlap_edges':len(edges),'components':[len(c) for c in components],'zero_positive_topics':sum(r['admitted_included']==0 and r['status']=='ADMIT' for r in admission),'portfolios':len(filtered_sets)*3,'paired_rows':len(out),'policy_trajectories':full_traces,'independent_prefix_checks':checks,'certificate_errors':0,'source_projection_transport':transport,'prior_exclusions':priorqa,'raw_source_note':source_note}
    for name,rows in [('admission.csv',admission),('per_case.csv',out),('summary.csv',summary),('primary_leave_one_out.csv',loo),('primary_by_budget.csv',bybudget),('primary_review_costs.csv',topiccost),('trace_hashes.csv',trace_rows),('projection_digests.csv',projection_rows),('source_registry.csv',source)]:write_csv(outdir/name,rows)
    (outdir/'overlap.json').write_text(json.dumps({'components':components,'pairs':pairs},indent=2)+'\n');(outdir/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps({k:v for k,v in qa.items() if k not in ['prior_exclusions','source_projection_transport']},indent=2));print(json.dumps(summary,indent=2))


def main():
    if not __debug__:raise RuntimeError('Do not disable assertions')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cache',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--download',action='store_true');a=p.parse_args()
    cases,source,old,codes,titles,qa=prepare(a.cache,a.download)
    run(cases,source,[],old,codes,titles,qa,a.out,'Pinned raw-source reconstruction; all identity and projection digests verified. No retrieval training re-executed.')
    import subprocess
    subprocess.run([sys.executable,str(P/'dependence_sensitivity.py'),'--results',str(a.out),'--out',str(a.out/'dependence_sensitivity.csv')],check=True)
    lock=json.loads((P/'reference_lock.json').read_text());checks={k:sha((a.out/k).read_bytes())==v for k,v in lock['expected_outputs'].items()};assert all(checks.values()),[k for k,v in checks.items() if not v]
    (a.out/'replay_parity.json').write_text(json.dumps({'status':'PASS','source_files':len(source),'topics':len(cases),'output_hash_checks':checks,'prior_gate':qa},indent=2)+'\n');print('PASS',len(checks),'locked scientific output files')
if __name__=='__main__':main()
