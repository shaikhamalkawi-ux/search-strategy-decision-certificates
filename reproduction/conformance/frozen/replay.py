# Original verification functions; unchanged AST.
import gzip,json
from audit_packet import issue,sha
from verify_packet import verify
from session import Session,start
from verify_session import verify_session
from target_policy import TargetAudit
METHODS=["BM25_TITLE","BM25_EXPANSION","ROCCHIO","TFIDF_TITLE_SHARED_PREFIX"]

def read_lines(z,n):return [json.loads(l) for l in gzip.decompress(z.read(n)).splitlines()]

def case(rid,b,plans,identity,tau):
    assert len(plans)==4 and len(set(map(len,plans)))==1
    y={}
    for s in plans:
        for i,v in s:assert i not in y or y[i]==v;y[i]=v
    x={'schema':'search-revision-audit/v1','context':f'{rid} | {b} | archived eligibility labels','mode':'portfolio','plans':[{'name':n,'ids':[i for i,v in s]} for n,s in zip(METHODS,plans)],'known':[{'id':i,'label':v,'categories':[]} for i,v in plans[0]],'settings':{'identity':identity,'tolerance':tau}}
    return x,y

def run_one(rid,b,plans,identity,tau,policy,trace,expected,check_session=False):
    x,y=case(rid,b,plans,identity,tau);a=TargetAudit(x,policy);s=start(x,policy);head=s['genesis_sha256'];known=list(x['known']);verified=0
    for n,(i,v,j) in enumerate(trace,1):
        assert a.suggest()==(i,j),(rid,b,identity,tau,policy,n,a.suggest(),(i,j))
        assert y[i]==v and i not in a.known
        a.disclose(i,v);e={'seq':n,'id':i,'label':v,'categories':[],'target':METHODS[j],'prev_sha256':head};head=sha(e);e['sha256']=head;s['events'].append(e);known.append({'id':i,'label':v,'categories':[]})
        # Check independent arithmetic at initial/middle/last, not just policy state.
        if n in {1,len(trace)//2,len(trace)}:
            p=issue(dict(x,known=known));assert verify(p);d=p['decision'];assert d['status']==a.state()['status'] and d['selected']==a.state()['selected'] and d['certified_regret']==a.state()['regret'];verified+=1
    assert a.suggest() is None and a.state()['status']=='CERTIFIED';state=a.state();assert (state['t'],state['selected'],state['regret'])==expected,(state,expected)
    s['head_sha256']=head;s['packet']=issue(dict(x,known=known));assert verify_session(s)['status']=='PASS'
    if check_session:
        # Actual resumable interface (not only engine) across a halfway restart.
        c=Session(start(x,policy))
        for n,(i,v,j) in enumerate(trace,1):
            assert c.suggest()==(i,METHODS[j]);c.record(i,v,[])
            if n==len(trace)//2:c=Session(json.loads(json.dumps(c.s)))
        assert c.s==s
    return {'review_id':rid,'budget_fraction':b,'objective':'identity' if identity else 'count','tolerance':tau,'policy':policy,'steps':len(trace),'selected':state['selected'],'regret':state['regret'],'checkpoints':verified,'session_replay':int(check_session),'status':'PASS'}
