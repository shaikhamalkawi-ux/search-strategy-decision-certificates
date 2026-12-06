# R17 mathematical functions; original AST preserved.
import collections, itertools, math, random
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
TASKS=[('tie_exact',0)]+[('safe_regret',t) for t in (0,1,3,5)]

def upper(S,j,h,K,y):
    return sum(y[i] for i in (S[h]-S[j])&K)-sum(y[i] for i in (S[j]-S[h])&K)+len((S[h]-S[j])-K)


def limit(j,h,task,tau):
    return -int(h<j) if task=='tie_exact' else (0 if h==0 else tau)


def direct_ok(S,E,j,K,y,task,tau):
    return all(upper(S,j,h,K,y)<=limit(j,h,task,tau) for h in E if h!=j)


def cover(S,E,j,y,task,tau):
    K=S[0];U=set().union(*(S[h] for h in E))-K
    rivals=[h for h in E if h!=j];d=[max(0,upper(S,j,h,K,y)-limit(j,h,task,tau)) for h in rivals]
    groups=collections.defaultdict(list)
    for i in sorted(U):
        b=sum(1<<k for k,h in enumerate(rivals) if (i in S[j])!=(i in S[h]) and int(i in S[j])==y[i]);
        if b:groups[b].append(i)
    cap={b:len(g) for b,g in groups.items()};B=sorted(cap)
    feasible=all(sum(cap[b] for b in B if b>>k&1)>=v for k,v in enumerate(d))
    assert feasible==direct_ok(S,E,j,K|U,y,task,tau)
    rec={'target':j,'rivals':rivals,'demands':d,'capacity':cap,'feasible':feasible}
    if not feasible:return rec
    # Exact weak dual bound: for lambda=a/2 >=0, 2|W| >= a.d - sum cap_b max(0,a.b-2).
    dual=lambda a:sum(x*v for x,v in zip(a,d))-sum(cap[b]*max(0,sum(a[k] for k in range(len(d)) if b>>k&1)-2) for b in B)
    a=max(itertools.product(range(3),repeat=len(d)),key=lambda a:(dual(a),a));lb2=dual(a);lb=(lb2+1)//2
    if not any(d):x=[0]*len(B)
    else:
        A=np.array([[(b>>k)&1 for b in B] for k in range(len(d))],dtype=float)
        z=milp(np.ones(len(B)),integrality=np.ones(len(B)),bounds=Bounds(0,[cap[b] for b in B]),constraints=LinearConstraint(A,d,np.inf),options={'mip_rel_gap':0.0})
        assert z.success and z.x is not None,z.message
        x=[round(v) for v in z.x];assert max(abs(v-w) for v,w in zip(z.x,x))<1e-6
    assert all(0<=v<=cap[b] for b,v in zip(B,x));assert all(sum(v for b,v in zip(B,x) if b>>k&1)>=r for k,r in enumerate(d))
    W=[i for b,v in zip(B,x) for i in groups[b][:v]];assert len(W)==len(set(W))==sum(x) and direct_ok(S,E,j,K|set(W),y,task,tau)
    assert lb<=len(W)
    return rec|{'dual_twice':lb2,'dual_multiplier_twice':a,'lower':lb,'upper':len(W),'exact':lb==len(W),'witness_counts':dict(zip(B,x)),'witness_ids':W}


def synthetic():
    rng=random.Random(12717);count=states=checks=0
    for t in range(320):
        U=[str(i) for i in range(rng.randint(4,7))];k=rng.randint(1,len(U)-1);S=[set(rng.sample(U,k)) for _ in range(4)];y={i:rng.randrange(2) for i in U};pos={i for i in S[0] if y[i]};E=[j for j in range(4) if t%2==0 or pos<=S[j]];task,tau=TASKS[t%len(TASKS)];extra=sorted(set().union(*(S[h] for h in E))-S[0]);K=S[0];truth={j:math.inf for j in E}
        for mask in range(1<<len(extra)):
            W={i for b,i in enumerate(extra) if mask>>b&1};known=K|W;unknown=sorted(set().union(*(S[h] for h in E))-known);ok={j:True for j in E};states+=1
            for bits in itertools.product((0,1),repeat=len(unknown)):
                yy={i:y[i] for i in known}|dict(zip(unknown,bits));sc={j:sum(yy[i] for i in S[j]) for j in E};checks+=1
                for j in E:
                    ok[j]&=(j==min(E,key=lambda h:(-sc[h],h))) if task=='tie_exact' else (sc[j]>=sc[0] and max(sc.values())-sc[j]<=tau)
            for j in E:
                assert ok[j]==direct_ok(S,E,j,known,y,task,tau)
                if ok[j]:truth[j]=min(truth[j],len(W))
        for j in E:
            v=cover(S,E,j,y,task,tau);assert v['feasible']==(truth[j]<math.inf)
            if v['feasible']:assert v['lower']==v['upper']==truth[j]
            count+=1
    return {'fixtures':320,'targets':count,'reveal_subsets':states,'binary_completions':checks,'status':'PASS'}

