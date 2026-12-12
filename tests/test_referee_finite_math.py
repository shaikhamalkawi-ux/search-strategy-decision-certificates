#!/usr/bin/env python3
"""Independent small finite tests for two propositions and integer q lower bound.
No project production modules or archived label files are imported. Not a general proof.
"""
import itertools, json, random, math, collections, pathlib
rng=random.Random(20261211)
checks=collections.Counter(); failures=[]
for case in range(230):
    n=rng.randint(3,6); allids=list(range(n)); jn=rng.randint(2,4)
    S=[set(i for i in allids if rng.randint(0,1)) for _ in range(jn)]
    if not S[0]:S[0]={rng.choice(allids)}
    y={i:rng.randint(0,1) for i in allids}
    K0=set(S[0]); pos={i for i in K0 if y[i]}
    E=[j for j in range(jn) if case%2==0 or pos<=S[j]]
    U=sorted(set.union(*(S[j] for j in E))-K0)
    tau=case%4
    def D(j,h,K):
        return sum(y[i] for i in S[h]&K)-sum(y[i] for i in S[j]&K)+len((S[h]-S[j])-K)
    def C(j,lab):return sum(lab[i] for i in S[j])
    def comps(K):
        un=sorted(set.union(*(S[z] for z in E))-K)
        for bits in itertools.product((0,1),repeat=len(un)):
            yield {i:y[i] for i in K}|dict(zip(un,bits))
    for mask in range(1<<len(U)):
        W={u for i,u in enumerate(U) if mask>>i&1};K=K0|W
        allc=list(comps(K));safe=[j for j in E if D(j,0,K)<=0]
        assert 0 in safe
        for j in E:
            for h in E:
                assert D(j,h,K)==max(C(h,l)-C(j,l) for l in allc),(case,j,h,mask)
                checks['sharp_differences']+=1
            want=all(C(j,l)>=C(0,l) for l in allc)
            assert want == (j in safe)
            assert max(D(j,h,K) for h in E)==max(max(C(h,l) for h in E)-C(j,l) for l in allc)
            checks['safe_and_regret']+=1
        chosen=min(safe,key=lambda j:(max(D(j,h,K) for h in E),j))
        assert all(C(chosen,l)>=C(0,l) for l in allc)
        checks['selected_list']+=1
        for j in E:
            d={h:max(0,D(j,h,K0)-(0 if h==0 else tau)) for h in E if h!=j}
            helpful={h:sum(int(i in S[j] and i not in S[h] and y[i]==1)+int(i in S[h] and i not in S[j] and y[i]==0) for i in W) for h in d}
            witness=all(helpful[h]>=d[h] for h in d)
            certified=(D(j,0,K)<=0 and max(D(j,h,K) for h in E)<=tau)
            assert witness==certified,(case,mask,j,witness,certified)
            checks['witness_equivalence']+=1
    # For each target, brute force minimal witness and independently check every dual q bound
    for j in E:
        H=[h for h in E if h!=j]
        d=[max(0,D(j,h,K0)-(0 if h==0 else tau)) for h in H]
        masks={i:tuple(int(i in S[j] and i not in S[h] and y[i]==1)+int(i in S[h] and i not in S[j] and y[i]==0) for h in H) for i in U}
        costs=[]
        for mask in range(1<<len(U)):
            W=[i for k,i in enumerate(U) if mask>>k&1]
            if all(sum(masks[i][z] for i in W)>=d[z] for z in range(len(H))):costs.append(len(W))
        if not costs:continue
        opt=min(costs)
        for q in itertools.product((0,1,2),repeat=len(H)):
            dual=sum(q[z]*d[z] for z in range(len(H))) - sum(max(0,sum(q[z]*masks[i][z] for z in range(len(H)))-2) for i in U)
            lower=math.ceil(dual/2)
            assert lower<=opt,(case,j,q,lower,opt)
            checks['dual_lower_bound_sound']+=1
        checks['brute_minima']+=1
# Edge limitation: externally forbid y_b=1, product model still regards it possible.
S0={'a'};S1={'b'};K={'a'};observed={'a':1}
product_upper=sum(observed.get(i,0) for i in S1)-sum(observed.get(i,0) for i in S0)+len((S1-S0)-K)
actual_restricted=(0-1)
assert product_upper>actual_restricted
checks['coupled_completion_limitation_examples']+=1
out={'seed':20261211,'cases':230,'checks':dict(checks),'total_checks':sum(checks.values()),'outcome':'PASS','limits':'Small finite enumerations only; no raw empirical rerun or general optimality proof.','restricted_completion_example':{'product_upper':product_upper,'restricted_upper':actual_restricted}}
# Portable output: stdout only; no private path or empirical data.
print(json.dumps(out,indent=2))
