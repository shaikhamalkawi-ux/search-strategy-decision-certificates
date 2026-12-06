#!/usr/bin/env python3
"""Resumable, single-writer decision session. Use next, record, run, export."""
import argparse,copy,json,os,sys,tempfile
from pathlib import Path
from audit_packet import load,issue,normalize,require,sha
from verify_session import verify_session,SCHEMA,POLICIES
from target_policy import TargetAudit

def persist(path,s,new=False):
    path=Path(path);data=(json.dumps(s,ensure_ascii=True,indent=2)+'\n').encode()
    if new:
        with path.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    else:
        fd,tmp=tempfile.mkstemp(prefix='.'+path.name+'.',suffix='.tmp',dir=path.parent)
        try:
            with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
            os.replace(tmp,path)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)

def start(x,policy):
    names,S,Y,E=normalize(x);require(set(Y)==S[0],'initial must contain exactly incumbent judgments');require(policy in POLICIES and (x['mode']=='portfolio' or policy=='disagreement'),'unsupported policy for mode')
    g=sha({'schema':SCHEMA,'initial':x,'policy':policy});return {'schema':SCHEMA,'initial':copy.deepcopy(x),'policy':policy,'genesis_sha256':g,'events':[],'head_sha256':g,'packet':issue(copy.deepcopy(x))}

class Session:
    def __init__(self,s):
        verify_session(s);self.s=copy.deepcopy(s);x=self.s['initial'];self.x=copy.deepcopy(x);self.engine=TargetAudit(x,s['policy']) if s['policy']!='disagreement' else None
        # Verify each event was the recommendation at that historical disclosure prefix.
        for e in self.s['events']:
            nxt=self.suggest();require(nxt is not None and (e['id'],e['target'])==nxt,'recommendation replay mismatch');self._disclose(e['id'],e['label'],e['categories'])
        require(sha(self.x)==s['packet']['input_sha256'],'session replay mismatch')
    def suggest(self):
        if self.engine:
            p=self.engine.suggest();return (p[0],self.engine.names[p[1]]) if p else None
        if issue(self.x)['decision']['status']!='HOLD':return None
        names,S,Y,E=normalize(self.x);unknown=set().union(*(S[j] for j in E))-set(Y);ranks={}
        for j in E:
            for r,i in enumerate(self.x['plans'][j]['ids'],1):
                if i in unknown:ranks[i]=min(ranks.get(i,r),r)
        if not unknown:return None  # bounded-error pair can remain HOLD after all disclosures
        def key(i):
            n=sum(i in S[j] for j in E);return (-n*(len(E)-n),ranks[i],i)
        i=min(unknown,key=key);target=next(names[j] for j in E if i in S[j]);return i,target
    def _disclose(self,i,v,cats):
        self.x['known'].append({'id':i,'label':v,'categories':list(cats)})
        try:normalize(self.x)
        except Exception:self.x['known'].pop();raise
        if self.engine:self.engine.disclose(i,v)
    def record(self,i,v,cats):
        n=self.suggest();require(n is not None,'decision terminal');require(i==n[0],'record does not match current suggestion');require(type(v) is int and v in (0,1),'label must be binary');require(type(cats) is list,'categories must be explicit list')
        self._disclose(i,v,cats);event={'seq':len(self.s['events'])+1,'id':i,'label':v,'categories':list(cats),'target':n[1],'prev_sha256':self.s['head_sha256']};event['sha256']=sha(event);self.s['events'].append(event);self.s['head_sha256']=event['sha256'];self.s['packet']=issue(self.x);verify_session(self.s);return self.s

def categories(session,v,raw):
    x=session.x;declared=x['settings'].get('categories',[])
    if v and declared:require(raw is not None,'explicit categories required: use --categories "" for none')
    require(raw is None or type(raw) is str,'categories argument');return raw.split(';') if raw else []

def display(s):
    d=s.s['packet']['decision'];print(json.dumps({'decision':d,'next':s.suggest(),'genesis_sha256':s.s['genesis_sha256'],'head_sha256':s.s['head_sha256']},indent=2))

def main():
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('start');a.add_argument('input');a.add_argument('session');a.add_argument('--policy',choices=POLICIES,default=None)
    for name in ('next','record','run','export','verify-order'):
        a=sub.add_parser(name);a.add_argument('session')
        if name=='record':a.add_argument('--id',required=True);a.add_argument('--label',type=int,choices=(0,1),required=True);a.add_argument('--categories')
        elif name=='run':a.add_argument('--budget',type=int,required=True)
        elif name=='export':a.add_argument('--output',required=True)
    a=ap.parse_args();p=Path(a.session)
    if a.cmd=='start':
        x=load(a.input);s=start(x,a.policy or ('estimated_winner' if x['mode']=='portfolio' else 'disagreement'));persist(p,s,new=True);display(Session(s));return
    s=Session(load(p))
    if a.cmd=='next':display(s)
    elif a.cmd=='record':
        s.record(a.id,a.label,categories(s,a.label,a.categories));persist(p,s.s);display(s)
    elif a.cmd=='run':
        require(a.budget>=0,'nonnegative budget')
        for _ in range(a.budget):
            display(s);n=s.suggest()
            if n is None:break
            resp=input(f'{n[0]} label [0/1/q]: ').strip()
            if resp=='q':break
            require(resp in ('0','1'),'invalid label; earlier records are saved');v=int(resp);raw=None
            if v and s.x['settings'].get('categories'):
                print('Declared categories:', ';'.join(s.x['settings']['categories']));raw=input('Matching codes separated by semicolon (blank = explicit none): ').strip()
            s.record(n[0],v,categories(s,v,raw));persist(p,s.s)
        display(s)
    elif a.cmd=='export':persist(a.output,s.s['packet'],new=True)
    elif a.cmd=='verify-order':print('PASS — all recommendations replayed from disclosed judgments')
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,TypeError,IndexError,OSError,EOFError) as e:sys.exit('REJECT: '+str(e))
    except KeyboardInterrupt:sys.exit('STOP: earlier completed checkpoints are saved')
