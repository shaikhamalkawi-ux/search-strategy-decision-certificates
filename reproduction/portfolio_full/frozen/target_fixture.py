# R18 original synthetic suite; uses the same frozen audit.
import random
from run_r18 import audit, POLICIES, TAUS

def synthetic():
    from frozen_case_loader import brute
    rng=random.Random(12718);runs=states=completions=prefix_tests=0
    for fixture in range(240):
        U=list(map(str,range(rng.randint(4,8))));k=rng.randint(1,len(U)-1);plans=[tuple(rng.sample(U,k)) for _ in range(4)];y={i:rng.randrange(2) for i in U};inc={i:y[i] for i in plans[0]}
        for pol in POLICIES:
            for tau in TAUS:
                for identity in (False,True):
                    z=audit(plans,inc,y.__getitem__,identity,tau,pol);known=inc.copy();S=list(map(set,plans));E=z['E'];trace=z['trace'];outcomes=[]
                    for t in range(len(trace)+1):
                        j,r,safe,rr,c=brute(S,E,known);completions+=c;states+=1;outcomes.append((j,r))
                        if t<len(trace):
                            i,v,_=trace[t];assert i not in known and r>tau;known[i]=v
                    assert outcomes[-1]==(z['stop']['selected'],z['stop']['R']) and z['stop']['R']<=tau
                    h=min(z['M']//2,len(trace));assert outcomes[h]==(z['half']['selected'],z['half']['R']) and h==z['half']['t']
                    # Change all undisclosed labels after a fixed prefix; selection through next query must not change.
                    if trace:
                        prefix=len(trace)//2;known=inc|{i:v for i,v,_ in trace[:prefix]};alt={i:known[i] if i in known else 1-y[i] for i in y};zz=audit(plans,inc,alt.__getitem__,identity,tau,pol)
                        assert zz['trace'][:prefix]==trace[:prefix] and zz['trace'][prefix][0]==trace[prefix][0];prefix_tests+=1
                    runs+=1
    return dict(runs=runs,states=states,binary_completions=completions,prefix_noninterference=prefix_tests,status='PASS')

