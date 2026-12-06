"""Incremental, disclosure-only port of frozen R18 target policies (equal-size portfolios)."""
from collections import defaultdict
from audit_packet import normalize,require
POLICIES=('estimated_winner','estimated_effort')

def quartile(rank,k):return min(3,(rank-1)*4//k)

class TargetAudit:
    def __init__(self,x,policy):
        require(x['mode']=='portfolio' and policy in POLICIES,'target policy requires portfolio')
        names,S,Y,E=normalize(x);require(set(Y)==S[0],'session initial judgments must exactly cover incumbent')
        self.names=names;self.E=E;self.S=[S[j] for j in E];self.J=J=len(E);self.k=k=len(S[0]);self.tau=x['settings']['tolerance'];self.policy=policy
        self.known={i:v for i,(v,_) in Y.items()};U=set().union(*self.S)-S[0];self.M=len(U)
        self.ranks=ranks={};masks={}
        for j,e in enumerate(E):
            for r,i in enumerate(x['plans'][e]['ids'],1):
                if i in U:masks[i]=masks.get(i,0)|(1<<j);ranks[i]=min(ranks.get(i,r),r)
        pc=[0]*4;nc=[0]*4
        for r,i in enumerate(x['plans'][0]['ids'],1):
            q=quartile(r,k);nc[q]+=1;pc[q]+=self.known[i]
        self.prior=[(p+1)/(n+2) for p,n in zip(pc,nc)]
        groups=defaultdict(list)
        for i in U:groups[(masks[i],quartile(ranks[i],k))].append(i)
        self.groups=dict(sorted(groups.items()))
        for g in self.groups.values():g.sort(key=lambda i:(ranks[i],i),reverse=True)
        self.obs={g:[0,0] for g in self.groups};self.bits={g:tuple((g[0]>>j)&1 for j in range(J)) for g in self.groups}
        self.ds={g:tuple(tuple(j*J+h for j in range(J) for h in range(J) if self.bits[g][j]!=self.bits[g][h] and self.bits[g][j]==v) for v in (0,1)) for g in self.groups}
        self.counts=[sum(self.known.get(i,0) for i in s) for s in self.S]
        self.D=[self.counts[h]-self.counts[j]+len((self.S[h]-self.S[j])-S[0]) for j in range(J) for h in range(J)]
        self.n=0;self.gain=0;self._pending=None
    def state(self):
        J=self.J;D=self.D;safe=[j for j in range(J) if D[j*J]<=0];rr=[max(D[j*J:(j+1)*J]) for j in range(J)];j=min(safe,key=lambda j:(rr[j],j))
        return {'selected':self.names[self.E[j]],'regret':rr[j],'safe':[self.names[self.E[h]] for h in safe],'status':'CERTIFIED' if rr[j]<=self.tau else 'HOLD','t':self.n,'gained':self.gain}
    def suggest(self):
        if self.state()['status']!='HOLD':return None
        if self._pending is not None:return self._pending[1:]
        J=self.J;D=self.D;groups=self.groups;bits=self.bits;tau=self.tau
        avail=[g for g in groups if groups[g]];n={g:len(groups[g]) for g in avail};p={g:(self.obs[g][0]+20*self.prior[g[1]])/(self.obs[g][1]+20) for g in avail}
        estimated=[self.counts[j]+sum(n[g]*p[g]*bits[g][j] for g in avail) for j in range(J)];weights={};targets=[]
        for j in range(J):
            rivals=[h for h in range(J) if h!=j];th={h:0 if h==0 else tau for h in rivals}
            if any(-D[h*J+j]>th[h] for h in rivals):continue
            demand={h:max(0,D[j*J+h]-th[h]) for h in rivals};ww={};effort=[]
            for h,d in demand.items():
                if not d:continue
                G=[g for g in avail if bits[g][j]!=bits[g][h]];total=sum(n[g] for g in G);helpful=sum(n[g]*(p[g] if bits[g][j] else 1-p[g]) for g in G)
                require(total>=d and helpful>0,'invalid remaining demand');ww[h]=d/helpful;effort.append(d*total/helpful)
            require(bool(effort),'undecided state has no effort');weights[j]=ww
            key=(-estimated[j],max(effort),j) if self.policy=='estimated_winner' else (max(effort),sum(effort),j);targets.append((key,j))
        require(bool(targets),'no admissible target');_,target=min(targets)
        def priority(g):
            pr=p[g] if bits[g][target] else 1-p[g]
            value=pr*sum(w for h,w in weights[target].items() if bits[g][target]!=bits[g][h]);i=groups[g][-1]
            return (-value,self.ranks[i],i)
        g=min(avail,key=priority);i=groups[g][-1];self._pending=(g,i,self.E[target]);return i,self.E[target]
    def disclose(self,i,v):
        expected=self.suggest();require(expected is not None and i==expected[0] and type(v) is int and v in (0,1),'unexpected record or label')
        g,_,_=self._pending;self.groups[g].pop();self.obs[g][0]+=v;self.obs[g][1]+=1;self.gain+=v;self.known[i]=v
        for j in range(self.J):self.counts[j]+=v*self.bits[g][j]
        for q in self.ds[g][v]:self.D[q]-=1
        self.n+=1;self._pending=None
