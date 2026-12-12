#!/usr/bin/env python3
"""R35 retrospective CLEF policy selection and shared-ledger interleaving."""
import argparse,ast,collections,csv,hashlib,inspect,itertools,json,math,sys
from pathlib import Path

def coroutine(fn):
    tree=ast.parse(inspect.getsource(fn));count=0
    class Convert(ast.NodeTransformer):
        def visit_Call(self,node):
            nonlocal count
            if isinstance(node.func,ast.Name) and node.func.id=='reveal':
                assert len(node.args)==1 and not node.keywords;count+=1
                return ast.copy_location(ast.Yield(node.args[0]),node)
            return self.generic_visit(node)
    tree=Convert().visit(tree);assert count==1
    ns=dict(fn.__globals__);exec(compile(ast.fix_missing_locations(tree),'<reveal-coroutine>','exec'),ns)
    return ns[fn.__name__]

class Certificate:
    def __init__(self,plans,inc):
        self.S=list(map(set,plans));self.K=dict(inc);self.J=len(plans)
        self.U=set.union(*self.S)-self.K.keys()
        self.masks={i:sum(1<<j for j,s in enumerate(self.S) if i in s) for i in self.U};self.D=self.direct()
    def direct(self):
        S,K=self.S,self.K;U=[s-K.keys() for s in S];hits=[sum(K[i] for i in s&K.keys()) for s in S]
        return [hits[h]-hits[j]+len(U[h]-U[j]) for j in range(self.J) for h in range(self.J)]
    def check(self):return base.cert(self.D,self.J)
    def add(self,i,v):
        assert i in self.U and i not in self.K and v in (0,1);self.K[i]=v
        for q in base.delta(self.masks[i],v,self.J):self.D[q]-=1

def race(plans,inc,reveal,rid,tau,first):
    c=Certificate(plans,inc);old=c.check()[1];trace=[];virtual=[0,0];cache={};cached=0
    if old<=tau:return trace,virtual,cached,c.check()
    gs=[gco(plans,inc,None,rid,'greedy_safe_regret',False),wco(plans,inc,None,False,tau,'estimated_winner')]
    pending=[next(g) for g in gs];j=first
    while True:
        i=pending[j];assert i in c.U;virtual[j]+=1
        if i in cache:v=cache[i];cached+=1
        else:
            v=int(reveal(i));cache[i]=v;c.add(i,v);trace.append([i,v,j]);r=c.check()[1];assert r<=old;old=r
            if r<=tau:
                assert c.D==c.direct();return trace,virtual,cached,c.check()
        try:pending[j]=gs[j].send(v)
        except StopIteration:raise AssertionError('local stop without global certificate')
        j=1-j

def trace_coroutine(gen,y,inc):
    seq=[];seen=set(inc)
    try:i=next(gen)
    except StopIteration as e:return seq,e.value
    while True:
        assert i not in seen;seen.add(i);v=y[i];seq.append((i,v))
        try:i=gen.send(v)
        except StopIteration as e:return seq,e.value

def independent_stop(plans,inc,y,trace,tau):
    S=list(map(set,plans));K=dict(inc)
    def direct(K):
        U=[s-K.keys() for s in S];h=[sum(K[i] for i in s&K.keys()) for s in S]
        D=[[h[b]-h[a]+len(U[b]-U[a]) for b in range(len(S))] for a in range(len(S))]
        safe=[a for a in range(len(S)) if D[a][0]<=0];rr=[max(D[a]) for a in range(len(S))];a=min(safe,key=lambda a:(rr[a],a));return a,rr[a]
    for i,v,*_ in trace:
        assert i not in K and y[i]==v;K[i]=v
    a,r=direct(K);full=[sum(y[i] for i in s) for s in S]
    assert r<=tau and full[a]>=full[0] and max(full)-full[a]<=r
    if trace:
        del K[trace[-1][0]];assert direct(K)[1]>tau
    return a,r,max(full)-full[a]

def write_csv(path,rows):
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    global base,focused,gco,wco
    if not __debug__: raise RuntimeError('Do not disable assertions')
    p=argparse.ArgumentParser();p.add_argument('--cache',type=Path,required=True);p.add_argument('--r31-results',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--download',action='store_true');a=p.parse_args()
    root=Path(__file__).resolve().parents[2]; clef=root/'reproduction'/'clef'
    sys.path.insert(0,str(clef));import run_transfer as r31
    from source_adapter import prepare
    base,focused=r31.base,r31.focused;gco=coroutine(base.audit);wco=coroutine(focused.audit)
    lock=json.loads((clef/'reference_lock.json').read_text())['expected_outputs']
    for name,h in lock.items():
        assert hashlib.sha256((a.r31_results/name).read_bytes()).hexdigest()==h, name
    cases,_,old,_,_,_=prepare(a.cache,a.download)
    source=list(csv.DictReader((a.r31_results/'per_case.csv').open()));locked={(r['topic'],float(r['budget_fraction']),int(r['tolerance'])):(int(r['reference_extra']),int(r['target_extra'])) for r in source}
    a.out.mkdir(parents=True,exist_ok=False)
    rows=[];checks=collections.Counter();sets={}
    for topic,c in sorted(cases.items()):
        retained=set(c['ids'])-old;sets[topic]=retained;y={str(i):v for i,v in zip(c['ids'],c['y']) if i in retained};rr=[[str(i) for i in r if i in retained] for r in c['rankings']]
        for f in r31.BUDGETS:
            k=math.ceil(len(y)*f);all_plans=[r[:k] for r in rr];inc={i:y[i] for i in all_plans[0]};rid=f'CLEF2019|{topic}|{f:.2f}'
            for size in (2,3,4):
                for sub in itertools.combinations(range(1,4),size-1):
                    plans=[all_plans[j] for j in (0,*sub)];M=len(set.union(*map(set,plans))-inc.keys());init=Certificate(plans,inc).check()[1]
                    b=base.audit(plans,inc,r31.Reveal(y,inc),rid,'greedy_safe_regret',False)
                    t0,b0=trace_coroutine(gco(plans,inc,None,rid,'greedy_safe_regret',False),y,inc);assert t0==[tuple(x[:2]) for x in b['trace']] and b0==b;checks['greedy_coroutine_full_trace']+=1
                    for tau in (0,3):
                        G=b['first'][tau]['t'];w=focused.audit(plans,inc,r31.Reveal(y,inc),False,tau,'estimated_winner');W=len(w['trace'])
                        t1,w1=trace_coroutine(wco(plans,inc,None,False,tau,'estimated_winner'),y,inc);assert t1==[tuple(x[:2]) for x in w['trace']] and w1==w;checks['winner_coroutine_full_trace']+=1
                        if size==4:assert (G,W)==locked[(topic,f,tau)];checks['R31_full_portfolio_cost_pairs']+=1
                        independent_stop(plans,inc,y,b['trace'][:G],tau);independent_stop(plans,inc,y,w['trace'],tau);checks['independent_policy_stop_checks']+=2
                        res=[]
                        for first in (0,1):
                            t,v,cached,cert=race(plans,inc,r31.Reveal(y,inc),rid,tau,first)
                            H=len(t);a1,r,reg=independent_stop(plans,inc,y,t,tau);assert (a1,r)==cert[:2]
                            assert H<=min(M,2*min(G,W));assert sum(v)==H+cached
                            if min(G,W):assert sum(v)<=min(2*G-(1 if first==0 else 0),2*W-(1 if first==1 else 0))
                            checks['race_stop_and_bound_checks']+=1;res.extend([H,cached,r,reg])
                        rows.append(dict(topic=topic,domain=c['meta']['domain'],budget=f,k=k,J=size,subset='0'+''.join(map(str,sub)),distinct_lists=len({frozenset(p) for p in plans}),tau=tau,M=M,R0=init,G=G,W=W,size_selector=G if size==2 else W,H_Gfirst=res[0],cache_Gfirst=res[1],cert_Gfirst=res[2],regret_Gfirst=res[3],H_Wfirst=res[4],cache_Wfirst=res[5],cert_Wfirst=res[6],regret_Wfirst=res[7],oracle_min=min(G,W)))
        print('PASS',topic,flush=True)
    assert len(rows)==1176 and checks['R31_full_portfolio_cost_pairs']==168
    write_csv(a.out/'per_portfolio.csv',rows)
    pending=set(sets);components=[]
    while pending:
        c={pending.pop()};union=set.union(*(sets[t] for t in c))
        while True:
            added={t for t in pending if sets[t]&union}
            if not added:break
            c|=added;pending-=added;union|=set.union(*(sets[t] for t in added))
        components.append(sorted(c))
    components.sort(key=lambda c:(-len(c),c));assert sorted(map(len,components))==[1,1,2,24]
    (a.out/'components.json').write_text(json.dumps(components,indent=2)+'\n')
    summary=[];methods=['G','W','size_selector','H_Gfirst','H_Wfirst','oracle_min']
    for tau in (0,3):
        for group,topics in [('ALL',set(sets)),('WITHOUT_LARGEST',set(sets)-set(components[0])),*[(f'COMPONENT_{i+1}',set(c)) for i,c in enumerate(components)]]:
            for J in (0,2,3,4):
                z=[r for r in rows if r['tau']==tau and r['topic'] in topics and (J==0 or r['J']==J)];assert z
                costs={m:sum(r[m] for r in z) for m in methods};I=sum(r['k'] for r in z)
                summary.append(dict(tau=tau,group=group,J=J,topics=len(topics),portfolios=len(z),incumbent=I,**costs,**{m+'_total':costs[m]+I for m in methods},**{m+'_vs_G':(costs['G']-costs[m])/costs['G'] if costs['G'] else '' for m in methods},race_below_both=sum(r['H_Gfirst']<r['oracle_min'] for r in z),race_equal_best=sum(r['H_Gfirst']==r['oracle_min'] for r in z),race_above_best=sum(r['H_Gfirst']>r['oracle_min'] for r in z),cache_Gfirst=sum(r['cache_Gfirst'] for r in z)))
    write_csv(a.out/'summary.csv',summary)
    checks['portfolios']=len(rows);checks['certificate_errors']=0
    expected=json.loads((Path(__file__).resolve().parent/'reference_lock.json').read_text())['expected_outputs']
    for name,h in expected.items():
        assert hashlib.sha256((a.out/name).read_bytes()).hexdigest()==h, name
    checks['locked_scientific_outputs_matched']=len(expected)
    (a.out/'QA.json').write_text(json.dumps(dict(checks),indent=2,sort_keys=True)+'\n');print(dict(checks),flush=True)
if __name__=='__main__':main()
