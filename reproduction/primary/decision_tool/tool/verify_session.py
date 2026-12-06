#!/usr/bin/env python3
"""Independent arithmetic and append-only prefix verification, not source authentication."""
import argparse,json,sys
from verify_packet import verify,parse,digest,check

SCHEMA='search-revision-session/v1'
POLICIES=('estimated_winner','estimated_effort','disagreement')

def status(x):
    # Independent direct set differences; assumes full schema verified elsewhere.
    S=[set(p['ids']) for p in x['plans']];A=S[0];y={r['id']:(r['label'],set(r['categories'])) for r in x['known']};K=set(y);cfg=x['settings']
    if x['mode']=='portfolio':
        E=[j for j,s in enumerate(S) if not cfg['identity'] or all(not y[i][0] or i in s for i in A)]
        def upper(j,h):return sum(y[i][0] if i in K else 1 for i in S[h]-S[j])-sum(y[i][0] for i in (S[j]-S[h])&K)
        return 'CERTIFIED' if min(max(upper(j,h) for h in E) for j in E if upper(j,0)<=0)<=cfg['tolerance'] else 'HOLD'
    B=S[1];G=B-A;L=A-B;C=cfg['contract'];e=cfg['error_budget'];coords=[(None,0 if C=='TC' else 1)]
    if C in ('CT','TC'):coords.append((cfg['target'],int(C=='TC')))
    elif C=='CA':coords.extend((c,0) for c in cfg['categories'])
    good=True;bad=False
    for c,t in coords:
        def val(i):return y[i][0] if c is None else int(c in y[i][1])
        terms=[val(i) for i in G&K]+[-val(i) for i in L];base=sum(terms);lo=base;hi=base+len(G-K)
        if c is None and e:
            flips=[1-2*y[i][0] for i in G&K]+[2*y[i][0]-1 for i in L];lo-=min(e,flips.count(-1));hi+=min(e,flips.count(1))
        good&=lo>=t;bad|=hi<t
    return 'SWITCH' if good else 'KEEP' if bad else 'HOLD'

def verify_session(s,expected_genesis=None,expected_head=None):
    check(type(s) is dict and set(s)=={'schema','initial','policy','genesis_sha256','events','head_sha256','packet'},'session fields');check(s['schema']==SCHEMA and s['policy'] in POLICIES,'session schema/policy')
    x=s['initial'];g=digest({'schema':SCHEMA,'initial':x,'policy':s['policy']});check(g==s['genesis_sha256'] and (expected_genesis is None or g==expected_genesis),'genesis digest mismatch')
    p=s['packet'];verify(p);check(x['mode']!='pair' or s['policy']=='disagreement','pair policy');check({r['id'] for r in x['known']}==set(x['plans'][0]['ids']),'initial must contain precisely incumbent judgments')
    check(type(s['events']) is list,'events');h=g;known=list(x['known']);ids={r['id'] for r in known};names={r['name'] for r in x['plans']}
    for n,event in enumerate(s['events'],1):
        check(type(event) is dict and set(event)=={'seq','id','label','categories','target','prev_sha256','sha256'},'event fields');check(type(event['seq']) is int and event['seq']==n and event['prev_sha256']==h,'event order/previous digest')
        check(event['id'] not in ids and event['target'] in names,'duplicate record/invalid target');check(type(event['label']) is int and event['label'] in (0,1),'event label')
        row={k:v for k,v in event.items() if k!='sha256'};h=digest(row);check(h==event['sha256'],'event digest');ids.add(event['id']);known.append({k:event[k] for k in ('id','label','categories')})
    check(h==s['head_sha256'] and (expected_head is None or h==expected_head),'head digest mismatch')
    reconstructed=dict(x,known=known);check(digest(reconstructed)==p['input_sha256'],'final input must equal initial plus events');check(status(reconstructed)==p['decision']['status'],'independent status')
    # Bounds can only tighten after disclosure; the safe set can only grow.
    # If any earlier prefix were terminal, the immediate predecessor would also be terminal.
    if s['events']:check(status(dict(x,known=known[:-1]))=='HOLD','event after terminal decision')
    return {'status':'PASS','events':len(s['events']),'genesis_sha256':g,'head_sha256':h,'decision':p['decision']['status'],'scope':'input, event chain and conditional arithmetic; recommendation policy checked separately by session replay; not authentication'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('session');p.add_argument('--expected-genesis');p.add_argument('--expected-head');a=p.parse_args();print(json.dumps(verify_session(parse(a.session),a.expected_genesis,a.expected_head),indent=2))
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,TypeError,IndexError,OSError) as e:sys.exit('REJECT: '+str(e))
