# Original verification functions; unchanged AST.
import argparse,copy,csv,gzip,json,random,subprocess,sys,tempfile,zipfile,hashlib
from pathlib import Path
from audit_packet import issue,sha,load
from verify_packet import verify
from verify_session import verify_session
from session import Session,start,persist
from target_policy import TargetAudit
from replay import case,read_lines,METHODS

def run(cmd,*args,stdin=None,ok=True):
    p=subprocess.run([sys.executable,str(ROOT/'tool'/cmd),*map(str,args)],input=stdin,text=True,capture_output=True)
    assert (p.returncode==0)==ok,(cmd,p.returncode,p.stdout,p.stderr)
    return p

def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    counts={'synthetic_portfolio_sessions':0,'synthetic_pair_sessions':0,'synthetic_disclosures':0,'prefix_resume_roundtrips':0,'archived_sessions':0,'archived_disclosures':0,'malformed_session_rejections':0,'strict_import_rejections':0,'cli_workflows':0,'verified_predecessor_defects':0}
    rng=random.Random(12726)
    for n in range(100):
        U=[f'x{i}' for i in range(rng.randrange(4,11))];k=rng.randrange(1,len(U));plans=[rng.sample(U,k) for _ in range(4)];labels={i:rng.randrange(2) for i in U};pp=[[(i,labels[i]) for i in q] for q in plans]
        for pol in ('estimated_winner','estimated_effort'):
            x,_=case(f'synthetic-{n}',.1,pp,bool(n%2),n%4);s=Session(start(x,pol));initial=s.s['genesis_sha256'];t=0
            while (q:=s.suggest()) is not None:
                s.record(q[0],labels[q[0]],[]);t+=1;counts['synthetic_disclosures']+=1
                if t%2==1:
                    s=Session(json.loads(json.dumps(s.s)));counts['prefix_resume_roundtrips']+=1
            d=s.s['packet']['decision'];assert d['status']=='CERTIFIED';assert verify_session(s.s,expected_genesis=initial,expected_head=s.s['head_sha256'])['status']=='PASS'
            E=[j for j,q in enumerate(plans) if METHODS[j] in d['eligible']];tot=[sum(labels[i] for i in q) for q in plans];j=METHODS.index(d['selected']);assert tot[j]>=tot[0] and max(tot[h] for h in E)-tot[j]<=d['certified_regret']<=n%4;counts['synthetic_portfolio_sessions']+=1
    for n in range(80):
        U=[f'p{i}' for i in range(rng.randrange(3,10))];A=rng.sample(U,rng.randrange(len(U)+1));B=rng.sample(U,rng.randrange(len(U)+1));labels={i:rng.randrange(2) for i in U};cats={i:[c for c in ['rare','common'] if labels[i] and rng.randrange(2)] for i in U};contract=['C','CT','TC','CA'][n%4];e=(n//4)%3 if contract=='C' else 0
        x={'schema':'search-revision-audit/v1','context':'synthetic pair','mode':'pair','plans':[{'name':'A','ids':A},{'name':'B','ids':B}],'known':[{'id':i,'label':labels[i],'categories':cats[i]} for i in A],'settings':{'contract':contract,'categories':['rare','common'],'target':'rare' if contract in ('CT','TC') else None,'error_budget':e}}
        s=Session(start(x,'disagreement'));t=0
        while (q:=s.suggest()) is not None:
            i=q[0];s.record(i,labels[i],cats[i]);counts['synthetic_disclosures']+=1;t+=1;s=Session(json.loads(json.dumps(s.s)));counts['prefix_resume_roundtrips']+=1
        assert verify_session(s.s)['status']=='PASS'
        if s.s['packet']['decision']['status']=='HOLD':assert s.s['packet']['decision']['remaining_eligible']==0 and e>0
        counts['synthetic_pair_sessions']+=1
    # At least one nontrivial real archived path per (policy, objective, tolerance); choose smallest positive trace, not success/cost filter.
    with open_verified(a.inputs,'127_Keywords_R19_Results_20261204T170317238796Z.zip') as z:
        P={(r['review_id'],r['budget_fraction']):r for r in read_lines(z,'frozen_plans.jsonl.gz')};chosen={}
        for r in read_lines(z,'audit_traces.jsonl.gz'):
            if r['policy'] not in ('estimated_winner','estimated_effort') or not r['trace']:continue
            key=(r['policy'],r['objective'],r['tolerance']);old=chosen.get(key)
            if old is None or (len(r['trace']),r['review_id'],r['budget_fraction'])<(len(old['trace']),old['review_id'],old['budget_fraction']):chosen[key]=r
        for key,r in sorted(chosen.items()):
            f=P[r['review_id'],r['budget_fraction']];x,_=case(r['review_id'],r['budget_fraction'],f['plans'],r['objective']=='identity',r['tolerance']);s=Session(start(x,r['policy']))
            for i,v,j in r['trace']:
                assert s.suggest()==(i,METHODS[j]);s.record(i,v,[]);s=Session(json.loads(json.dumps(s.s)));counts['archived_disclosures']+=1;counts['prefix_resume_roundtrips']+=1
            d=s.s['packet']['decision'];assert s.suggest() is None and d['selected']==r['selected'] and d['certified_regret']==r['certified_regret'];counts['archived_sessions']+=1
    # A longer source-derived session is also restarted at every disclosure.
    with open_verified(a.inputs,'127_Keywords_R19_Results_20261204T170317238796Z.zip') as z:
        r=next(r for r in read_lines(z,'audit_traces.jsonl.gz') if r['review_id']=='Aouad_2024' and r['budget_fraction']==.05 and r['policy']=='estimated_winner' and r['objective']=='count' and r['tolerance']==3);f=P[r['review_id'],r['budget_fraction']];x,_=case(r['review_id'],r['budget_fraction'],f['plans'],False,3);s=Session(start(x,r['policy']))
        for i,v,j in r['trace']:
            assert s.suggest()==(i,METHODS[j]);s.record(i,v,[]);s=Session(json.loads(json.dumps(s.s)));counts['archived_disclosures']+=1;counts['prefix_resume_roundtrips']+=1
        assert s.s['packet']['decision']['certified_regret']==3 and len(s.s['events'])==6;counts['archived_sessions']+=1
    base=copy.deepcopy(s.s)
    def reject(mut,gen=None,head=None,order=False):
        x=copy.deepcopy(base);mut(x)
        try:
            if order:Session(x)
            else:verify_session(x,gen,head)
        except (ValueError,KeyError,TypeError,IndexError):counts['malformed_session_rejections']+=1;return
        raise AssertionError('invalid session accepted')
    for m in [lambda s:s['events'][0].update(label=1-s['events'][0]['label']),lambda s:s['events'].reverse(),lambda s:s['events'].pop(),lambda s:s.update(head_sha256='0'*64),lambda s:s.update(genesis_sha256='0'*64),lambda s:s['initial']['plans'][0]['ids'].reverse(),lambda s:s['packet']['decision'].update(certified_regret=99),lambda s:s['events'][0].update(seq=True),lambda s:s['events'][0].update(target='nonsense'),lambda s:s['events'].append(s['events'][0]),lambda s:s.update(policy='bogus'),lambda s:s.update(extra='x')]:reject(m)
    # A valid historical prefix is not an invalid session; trusted last head detects truncation.
    prefix=copy.deepcopy(base);prefix['events'].pop();prefix['head_sha256']=prefix['events'][-1]['sha256'];x=dict(prefix['initial'],known=prefix['initial']['known']+[{k:e[k] for k in ('id','label','categories')} for e in prefix['events']]);prefix['packet']=issue(x);assert verify_session(prefix)['status']=='PASS'
    reject(lambda z:z.update(prefix),head=base['head_sha256']);reject(lambda z:None,gen='0'*64)
    # Rehashing changed target alone preserves arithmetic, but is detected by policy replay.
    def retarget(z):
        h=z['genesis_sha256'];event=z['events'][0];event['target']=next(x for x in METHODS if x!=event['target'])
        for event in z['events']:
            event['prev_sha256']=h;h=sha({k:v for k,v in event.items() if k!='sha256'});event['sha256']=h
        z['head_sha256']=h
    modified=copy.deepcopy(base);retarget(modified);assert verify_session(modified)['status']=='PASS';reject(retarget,order=True);reject(retarget,head=base['head_sha256'])
    # Real CLI tests: strict CSV row fields, duplicate JSON settings, no writes on failure, interruption/EOF persistence.
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);P0=(ROOT/'examples/template_plans.csv').read_text();J0=(ROOT/'examples/template_judgments.csv').read_text();C0=(ROOT/'examples/template_settings.json').read_text()
        def adapter(P,J,C,ok):
            for name,val in [('p.csv',P),('j.csv',J),('cfg.json',C)]:(t/name).write_text(val)
            out=t/'input.json';out.unlink(missing_ok=True);run('prepare_input.py',t/'p.csv',t/'j.csv','--context','frozen fixture','--incumbent','original','--settings',t/'cfg.json','--output',out,ok=ok);assert out.exists()==ok
            return out
        # Known R25 acceptance bugs, demonstrated by original unmodified adapter in isolated old directory.
        with open_verified(a.inputs,'127_Keywords_R25_PortableDecisionAudit_Tool.zip') as z:z.extractall(t/'old')
        for P,J,C in [(P0.replace('original,1,record-01','original,1,record-01,unexpected'),J0,C0),(P0,J0,C0.replace('"mode":"pair"','"mode":"bogus","mode":"pair"'))]:
            (t/'p.csv').write_text(P);(t/'j.csv').write_text(J);(t/'cfg.json').write_text(C);out=t/'old_input.json';out.unlink(missing_ok=True);proc=subprocess.run([sys.executable,str(t/'old/tool/prepare_input.py'),str(t/'p.csv'),str(t/'j.csv'),'--context','fixture','--incumbent','original','--settings',str(t/'cfg.json'),'--output',str(out)],capture_output=True);assert proc.returncode==0;counts['verified_predecessor_defects']+=1
        bad=[(P0.replace('original,1,record-01','original,1,record-01,extra'),J0,C0),(P0.replace('original,1,record-01','original,1'),J0,C0),(P0,J0.replace('record-01,1,rare','record-01,1,rare,extra'),C0),(P0,J0.replace('record-01,1,rare','record-01,1'),C0),(P0,J0,C0.replace('"mode":"pair"','"mode":"bogus","mode":"pair"')),(P0.replace('original,2,','original,1,'),J0,C0),(P0.replace('original,2,record-02','original,2,record-01'),J0,C0),(P0,J0.replace('record-02,0,','record-xx,0,'),C0),(P0,J0.replace('record-02,0,','record-02,2,'),C0),(P0,J0.replace('record-01,1,rare','record-01,1,bogus'),C0),(P0+'"unclosed',J0,C0),(P0,J0.replace('record-02,0,','record-02,0,rare'),C0)]
        for P,J,C in bad:adapter(P,J,C,False);counts['strict_import_rejections']+=1
        x=adapter(P0,J0,C0,True);ss=t/'session.json';run('session.py','start',x,ss);orig=ss.read_bytes();run('session.py','record',ss,'--id','wrong','--label','1','--categories','rare',ok=False);assert ss.read_bytes()==orig;run('session.py','record',ss,'--id','record-03','--label','1',ok=False);assert ss.read_bytes()==orig;run('session.py','run',ss,'--budget','1',stdin='',ok=False);assert ss.read_bytes()==orig;run('session.py','run',ss,'--budget','1',stdin='q\n');assert ss.read_bytes()==orig;run('session.py','record',ss,'--id','record-03','--label','1','--categories','rare');pkt=t/'packet.json';run('session.py','export',ss,'--output',pkt);run('verify_session.py',ss);run('verify_packet.py',pkt);run('session.py','record',ss,'--id','record-03','--label','1','--categories','rare',ok=False);run('session.py','export',ss,'--output',pkt,ok=False);run('session.py','start',x,ss,ok=False);counts['cli_workflows']+=1
        # Multiple unknowns: first label saved, EOF on next prompt; continuation preserves prefix.
        z={'schema':'search-revision-audit/v1','context':'synthetic interrupt','mode':'pair','plans':[{'name':'A','ids':['a','b','c']},{'name':'B','ids':['d','e','f','g']}],'known':[{'id':i,'label':1,'categories':[]} for i in 'abc'],'settings':{'contract':'C','categories':[],'target':None,'error_budget':0}};xx=t/'multi.json';xx.write_text(json.dumps(z));p=t/'multi_session.json';run('session.py','start',xx,p);run('session.py','run',p,'--budget','4',stdin='1\n',ok=False);s0=load(p);assert len(s0['events'])==1 and s0['packet']['decision']['status']=='HOLD';run('session.py','next',p);run('session.py','run',p,'--budget','3',stdin='1\n1\n1\n');s1=load(p);assert len(s1['events'])==4 and s1['packet']['decision']['status']=='SWITCH' and s1['events'][:1]==s0['events'];run('verify_session.py',p,'--expected-head',s1['head_sha256']);counts['cli_workflows']+=1
    q={'status':'PASS',**counts,'scope':'scripted, retrospective operational conformance; not human usability, not a new retrieval experiment'};(a.out/'session_QA.json').write_text(json.dumps(q,indent=2)+'\n');print(json.dumps(q,indent=2))
