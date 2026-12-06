# R19 original audit and summary functions; original AST preserved.
import collections,itertools
from frozen_case_loader import audit as r16_audit, METHODS, ORDERS
from run_r18 import audit as r18_audit, POLICIES, TAUS
from verify_r18 import direct

def audit_case(key,f,N,P,plans,y):
    inc={i:y[i] for i in plans[0]};S=list(map(set,plans));scores=[sum(y[i] for i in s) for s in S];out=[];traces=[];checks=labels=0
    for identity in (False,True):
        obj='identity' if identity else 'count';pos={i for i,v in inc.items() if v};E=[j for j in range(4) if not identity or pos<=S[j]];U=set().union(*(S[j] for j in E))-S[0];M=len(U);best=max(scores[j] for j in E);nontrivial=int(len({frozenset(S[j]) for j in E})>1)
        # R16 fixed trajectory; stop at the original first threshold.
        for order in ORDERS:
            z=r16_audit(plans,inc,y.__getitem__,key,order,identity)
            assert z['eligible']==E and z['M']==M
            for tau in TAUS:
                t=z['first'][tau]['t'];trace=z['trace'][:t];h=min(M//2,t)
                # Independently recompute half-state rather than borrow beyond stopping.
                halfK=inc|{i:v for i,v,*_ in trace[:h]};j,r,loss,safe=direct(S,E,halfK)
                half=dict(t=h,selected=j,R=r,incumbent_upper_loss=loss)
                stop=z['first'][tau];out.append((order,tau,trace,half,stop))
        for pol in POLICIES:
            for tau in TAUS:
                z=r18_audit(plans,inc,y.__getitem__,identity,tau,pol);assert z['E']==E and z['M']==M
                out.append((pol,tau,z['trace'],z['half'],z['stop']))
        for name,tau,trace,half,stop in out[:]:
            # Only the current objective's paths are processed here.
            K=inc.copy();t=len(trace);h=min(t,M//2);states={}
            for ix in range(t+1):
                if ix in {0,h,max(0,t-1),t}:
                    j,r,loss,safe=direct(S,E,K);states[ix]=(j,r,loss);checks+=1
                    if ix<t:assert r>tau
                    else:assert r<=tau
                if ix<t:
                    i,v,*_=trace[ix];assert i in U and i not in K and y[i]==v;K[i]=v;labels+=1
            for s,ix in [(half,h),(stop,t)]:
                j,r,loss=states[ix];assert (s['t'],s['selected'],s['R'],s['incumbent_upper_loss'])==(ix,j,r,loss)
                assert scores[j]>=scores[0] and 0<=best-scores[j]<=r and (not identity or pos<=S[j])
            selected=stop['selected'];row=dict(review_id=key,budget_fraction=f,N=N,P=P,k=len(inc),objective=obj,tolerance=tau,policy=name,M=M,nontrivial=nontrivial,eligible_plans=len(E),screened=t,total_screened=len(inc)+t,half_screened=h,half_certificate=half['R'],half_met=int(half['R']<=tau),certified_regret=stop['R'],realized_regret=best-scores[selected],selected=METHODS[selected],incumbent_hits=scores[0],selected_hits=scores[selected],best_hits=best,observed_new_positives=sum(v for i,v,*_ in trace))
            traces.append(dict(row,trace=trace));
        out.clear()
    rows=[{k:v for k,v in r.items() if k!='trace'} for r in traces]
    assert len(rows)==48 and len({(r['objective'],r['tolerance'],r['policy']) for r in rows})==48
    return rows,traces,dict(direct_states=checks,disclosed_labels=labels)


def summarize(rows):
    out=[]
    for obj,tau,pol,scope in itertools.product(('count','identity'),TAUS,ORDERS+POLICIES,('all','nontrivial')):
        g=[r for r in rows if (r['objective'],r['tolerance'],r['policy'])==(obj,tau,pol) and (scope=='all' or r['nontrivial'])]
        if not g:continue
        base={(r['review_id'],r['budget_fraction']):r for r in rows if (r['objective'],r['tolerance'],r['policy'])==(obj,tau,'greedy_safe_regret')}
        M=sum(r['M'] for r in g);K=sum(r['k'] for r in g);t=sum(r['screened'] for r in g);b=sum(base[r['review_id'],r['budget_fraction']]['screened'] for r in g)
        d=collections.Counter();rev={r['review_id'] for r in g}
        for r in g:d[r['review_id']]+=base[r['review_id'],r['budget_fraction']]['screened']-r['screened']
        out.append(dict(objective=obj,tolerance=tau,policy=pol,scope=scope,reviews=len(rev),cases=len(g),M=M,k=K,screened=t,greedy_screened=b,added_saving_vs_greedy=(b-t)/b if b else None,total_saving_vs_greedy=(b-t)/(K+b),half_met=sum(r['half_met'] for r in g),wins=sum(d[x]>0 for x in rev),ties=sum(d[x]==0 for x in rev),losses=sum(d[x]<0 for x in rev)))
    return out

