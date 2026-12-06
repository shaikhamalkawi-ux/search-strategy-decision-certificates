# Curated frozen functions, extracted from R19 source. See reference/code_lineage.json.
import collections, hashlib, math
METHODS=('BM25_TITLE','BM25_EXPANSION','ROCCHIO','TFIDF_TITLE_SHARED_PREFIX')

ORDERS=('rank','disagreement','sha256','greedy_safe_regret')

CAPS=(0,.1,.25,.5,.75,1.)

TOL=(0,1,3,5)

BUDGETS=(.01,.05,.1)

def sha(b):return hashlib.sha256(b).hexdigest()

def cert(D,J):
    safe=tuple(j for j in range(J) if D[j*J]<=0);rr=tuple(max(D[j*J:(j+1)*J]) for j in range(J));assert safe and safe[0]==0
    j=min(safe,key=lambda j:(rr[j],j));return j,rr[j],safe,rr

def delta(mask,v,J):
    return tuple(j*J+h for j in range(J) for h in range(J) if ((mask>>j)&1)!=((mask>>h)&1) and ((mask>>j)&1)==v)

def change(D,ds):
    x=D[:]
    for q in ds:x[q]-=1
    return x

def audit(plans,inc,reveal,rid,order,identity):
    pos={i for i,v in inc.items() if v};eligible=[j for j,p in enumerate(plans) if not identity or pos<=set(p)];seqs=[plans[j] for j in eligible];J=len(eligible)
    sets=list(map(set,seqs));assert set(inc)==sets[0] and eligible[0]==0
    U=set().union(*sets)-inc.keys();M=len(U);masks={};ranks={}
    for j,seq in enumerate(seqs):
        for k,i in enumerate(seq,1):
            if i in U:masks[i]=masks.get(i,0)|(1<<j);ranks[i]=min(ranks.get(i,k),k)
    score=[sum(inc.get(i,0) for i in p) for p in sets]
    D=[score[h]-score[j] for j in range(J) for h in range(J)]
    for b in masks.values():
        for q in delta(b,0,J):D[q]+=1
    # For j not in mask, h in mask, initial upper difference adds 1.
    groups=collections.defaultdict(list)
    for i,b in masks.items():groups[b].append(i)
    assert all(b!=(1<<J)-1 for b in groups) and set(masks)==U
    key=(lambda i:(sha((rid+'|'+i).encode()),i)) if order=='sha256' else lambda i:(ranks[i],i)
    for g in groups.values():g.sort(key=key,reverse=True)
    ds={b:(delta(b,0,J),delta(b,1,J)) for b in groups};sep={b:b.bit_count()*(J-b.bit_count()) for b in groups}
    check=collections.defaultdict(list)
    for f in CAPS:check[math.floor(f*M)].append(f)
    checkpoints={};first={};trace=[];t=gained=0;oldR=None;oldSafe=set()
    while True:
        j,r,safe,rr=cert(D,J);safe=tuple(eligible[h] for h in safe);assert (oldR is None or r<=oldR) and oldSafe<=set(safe);oldR=r;oldSafe=set(safe)
        s={'t':t,'R':r,'selected':eligible[j],'safe':list(safe),'regrets':{str(eligible[h]):rr[h] for h in range(J)},'gained':gained,'incumbent_upper_loss':D[j*J]}
        for f in check[t]:checkpoints[f]=s
        for q in TOL:
            if r<=q and q not in first:first[q]=s
        if r==0:
            for f in CAPS:checkpoints.setdefault(f,s)
            break
        assert t<M
        cand=[]
        for b,g in groups.items():
            if not g:continue
            i=g[-1]
            if order=='greedy_safe_regret':
                r0,r1=(cert(change(D,d),J)[1] for d in ds[b]);priority=(max(r0,r1),r0+r1,-sep[b],*key(i))
            elif order=='disagreement':priority=(-sep[b],*key(i))
            else:priority=key(i)
            cand.append((priority,b,i))
        _,b,i=min(cand);assert groups[b].pop()==i;v=int(reveal(i));assert v in (0,1)
        gained+=v;t+=1;trace.append([i,v,b])
        for q in ds[b][v]:D[q]-=1
    assert len(first)==len(TOL) and len(checkpoints)==len(CAPS)
    return {'eligible':eligible,'M':M,'trace':trace,'checkpoints':checkpoints,'first':first}
