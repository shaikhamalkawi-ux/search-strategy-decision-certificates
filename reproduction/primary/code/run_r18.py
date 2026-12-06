# Curated frozen functions, extracted from R19 source. See reference/code_lineage.json.
import collections
from frozen_case_loader import cert,delta,sha,METHODS
POLICIES=('estimated_winner','estimated_effort')

TAUS=(0,1,3,5)

def quartile(rank,k):return min(3,(rank-1)*4//k)

def audit(plans,inc,reveal,identity,tau,policy):
    # Never accept complete unseen labels as an input.
    pos={i for i,v in inc.items() if v};E=[j for j,p in enumerate(plans) if not identity or pos<=set(p)];S=[set(plans[j]) for j in E];J=len(S);k=len(inc)
    assert S[0]==set(inc) and k>0
    U=set().union(*S)-S[0];M=len(U)
    ranks={};masks={}
    for j in range(J):
        for r,i in enumerate(plans[E[j]],1):
            if i in U:masks[i]=masks.get(i,0)|(1<<j);ranks[i]=min(ranks.get(i,r),r)
    pc=[0]*4;nc=[0]*4
    for r,i in enumerate(plans[0],1):q=quartile(r,k);nc[q]+=1;pc[q]+=inc[i]
    prior=[(p+1)/(n+2) for p,n in zip(pc,nc)]
    groups=collections.defaultdict(list)
    for i in U:groups[(masks[i],quartile(ranks[i],k))].append(i)
    groups=dict(sorted(groups.items()))
    for g in groups.values():g.sort(key=lambda i:(ranks[i],i),reverse=True)
    obs={g:[0,0] for g in groups};bits={g:tuple((g[0]>>j)&1 for j in range(J)) for g in groups};ds={g:(delta(g[0],0,J),delta(g[0],1,J)) for g in groups}
    known_counts=[sum(inc.get(i,0) for i in s) for s in S];D=[known_counts[h]-known_counts[j]+len((S[h]-S[j])-S[0]) for j in range(J) for h in range(J)]
    trace=[];half=None;gain=0;oldR=None
    while True:
        j,r,safe,rr=cert(D,J);t=len(trace)
        assert oldR is None or r<=oldR;oldR=r
        state={'t':t,'selected':E[j],'R':r,'incumbent_upper_loss':D[j*J],'gained':gain,'safe':[E[h] for h in safe]}
        if t==M//2:half=state.copy()
        if r<=tau:
            return {'E':E,'M':M,'trace':trace,'half':half or state.copy(),'stop':state}
        assert t<M
        avail=[g for g in groups if groups[g]]
        n={g:len(groups[g]) for g in avail};p={g:(obs[g][0]+20*prior[g[1]])/(obs[g][1]+20) for g in avail}
        estimated=[known_counts[j]+sum(n[g]*p[g]*bits[g][j] for g in avail) for j in range(J)]
        demands={};weights={};targets=[]
        for j in range(J):
            rivals=[h for h in range(J) if h!=j];th={h:0 if h==0 else tau for h in rivals}
            if any(-D[h*J+j]>th[h] for h in rivals):continue
            demand={h:max(0,D[j*J+h]-th[h]) for h in rivals};demands[j]=demand
            ww={};effort=[]
            for h,d in demand.items():
                if not d:continue
                G=[g for g in avail if bits[g][j]!=bits[g][h]];total=sum(n[g] for g in G);helpful=sum(n[g]*(p[g] if bits[g][j] else 1-p[g]) for g in G)
                assert total>=d and helpful>0
                ww[h]=d/helpful;effort.append(d*total/helpful)
            assert effort
            weights[j]=ww
            target_key=(-estimated[j],max(effort),j) if policy=='estimated_winner' else (max(effort),sum(effort),j)
            targets.append((target_key,j))
        assert targets
        _,target=min(targets)
        def priority(g):
            pr=p[g] if bits[g][target] else 1-p[g]
            value=pr*sum(w for h,w in weights[target].items() if bits[g][target]!=bits[g][h])
            i=groups[g][-1];return (-value,ranks[i],i)
        g=min(avail,key=priority);i=groups[g].pop()
        v=int(reveal(i));assert v in (0,1)
        obs[g][0]+=v;obs[g][1]+=1;gain+=v
        for j in range(J):known_counts[j]+=v*bits[g][j]
        for q in ds[g][v]:D[q]-=1
        trace.append([i,v,E[target]])
