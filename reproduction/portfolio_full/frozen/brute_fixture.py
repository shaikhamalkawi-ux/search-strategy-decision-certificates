# R16 original exhaustive completion routine.
import itertools

def brute(sets,eligible,known):
    unseen=sorted(set().union(*(sets[j] for j in eligible))-known.keys());rr={j:0 for j in eligible};safe={j:True for j in eligible};ct=0
    for bits in itertools.product((0,1),repeat=len(unseen)):
        c=known|dict(zip(unseen,bits));sc={j:sum(c[i] for i in sets[j]) for j in eligible};best=max(sc.values());ct+=1
        for j in eligible:rr[j]=max(rr[j],best-sc[j]);safe[j]&=sc[j]>=sc[0]
    ok=[j for j in eligible if safe[j]];j=min(ok,key=lambda j:(rr[j],j));return j,rr[j],ok,rr,ct

