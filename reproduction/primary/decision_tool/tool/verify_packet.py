#!/usr/bin/env python3
"""Separate arithmetic verifier. Does not import the issuer or ranking policies."""
import json,hashlib,argparse,sys
from pathlib import Path

def check(b,msg):
    if not b:raise ValueError(msg)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def parse(p):
    def strict(pairs):
        d={}
        for a,b in pairs:check(a not in d,'duplicate JSON key');d[a]=b
        return d
    return json.loads(Path(p).read_text(encoding='utf-8'),object_pairs_hook=strict,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def verify(p,expected=None):
    check(type(p) is dict and set(p)=={'input','input_sha256','decision'},'packet fields');x=p['input'];d=p['decision'];h=digest(x);check(p['input_sha256']==h and (expected is None or expected==h),'input digest mismatch')
    check(type(x) is dict and set(x)=={'schema','context','mode','plans','known','settings'} and x['schema']=='search-revision-audit/v1','input fields')
    def string(s):return isinstance(s,str) and len(s)>0 and s==s.strip() and not any(ord(c)<32 for c in s)
    check(string(x['context']) and x['mode'] in ['portfolio','pair'],'context/mode');check(type(x['plans']) is list and len(x['plans'])>=2,'plans')
    names=[];S=[]
    for row in x['plans']:
        check(type(row) is dict and set(row)=={'name','ids'} and string(row['name']) and row['name'] not in names,'plan fields/name');v=row['ids'];check(type(v) is list and all(string(i) for i in v) and len(set(v))==len(v),'plan ids');S.append(frozenset(v));names.append(row['name'])
    P=x['settings'];mode=x['mode'];cats=[]
    if mode=='portfolio':
        check(type(P) is dict and set(P)=={'identity','tolerance'} and type(P['identity']) is bool and type(P['tolerance']) is int and P['tolerance']>=0,'portfolio config');check(len(S[0])>0 and all(len(s)==len(S[0]) for s in S),'list sizes')
    else:
        check(type(P) is dict and set(P)=={'contract','categories','target','error_budget'} and len(S)==2,'pair config');cats=P['categories'];c=P['contract'];e=P['error_budget'];check(type(cats) is list and all(string(i) for i in cats) and len(set(cats))==len(cats),'category codes');check(c in ('C','CT','TC','CA') and type(e) is int and e>=0 and (e==0 or c=='C'),'contract/error');check((P['target'] is None if c in ('C','CA') else P['target'] in cats) and (c!='CA' or len(cats)>0),'target')
    check(type(x['known']) is list,'known');U=set().union(*S);Y={}
    for row in x['known']:
        check(type(row) is dict and set(row)=={'id','label','categories'},'judgment fields');i,v,k=row['id'],row['label'],row['categories'];check(string(i) and i in U and i not in Y and type(v) is int and v in [0,1],'judgment');check(type(k) is list and all(string(a) and a in cats for a in k) and len(set(k))==len(k) and (v==1 or not k),'membership');Y[i]=(v,set(k))
    A=S[0];K=set(Y);check(A<=K,'unscreened incumbent');E=list(range(len(S)))
    if mode=='portfolio' and P['identity']:
        E=[j for j in E if not any(Y[i][0] and i not in S[j] for i in A)];U=set().union(*(S[j] for j in E));check(K<=U,'ineligible judgments')
    want={'eligible':[names[j] for j in E],'incumbent_screened':len(A),'additional_screened':len(K-A),'remaining_eligible':len(U-K),'retained_observed_positives':sorted(i for i in K if Y[i][0])}
    if mode=='portfolio':
        # Direct symmetric-difference calculation instead of subtracting list counts.
        D=[]
        for j in E:
            line=[]
            for k in E:
                positive_side=S[k]-S[j];negative_side=S[j]-S[k]
                line.append(sum(Y[i][0] if i in K else 1 for i in positive_side)-sum(Y[i][0] for i in negative_side&K))
            D.append(line)
        safe=[r for r,a in enumerate(D) if a[0]<=0];r=min(safe,key=lambda r:(max(D[r]),r));R=max(D[r]);want.update(status='CERTIFIED' if R<=P['tolerance'] else 'HOLD',selected=names[E[r]],certified_regret=R,incumbent_upper_loss=D[r][0],upper_difference=D,known_count=[sum(Y[i][0] for i in S[j]&K) for j in E],safe=[names[E[r]] for r in safe])
    else:
        B=S[1];c=P['contract'];coords=[(None,0 if c=='TC' else 1)]+([(P['target'],int(c=='TC'))] if c in ('CT','TC') else [(a,0) for a in cats] if c=='CA' else []);bounds=[]
        for cat,thr in coords:
            def val(i):return Y[i][0] if cat is None else int(cat in Y[i][1])
            # Every disclosed symmetric-difference label contributes a signed unit or zero.
            terms=[val(i) for i in (B-A)&K]+[-val(i) for i in A-B];base=sum(terms);lo=base;hi=base+len((B-A)-K)
            if cat is None and P['error_budget']:
                # Count harmful/helpful flips by the sign of their change.
                flips=[1-2*Y[i][0] for i in (B-A)&K]+[2*Y[i][0]-1 for i in A-B];e=P['error_budget'];lo-=min(e,flips.count(-1));hi+=min(e,flips.count(1))
            bounds.append({'category':cat,'threshold':thr,'lower':lo,'upper':hi})
        status='SWITCH' if all(b['lower']>=b['threshold'] for b in bounds) else 'KEEP' if any(b['upper']<b['threshold'] for b in bounds) else 'HOLD';want.update(status=status,selected=names[int(status=='SWITCH')],bounds=bounds,identity_preserved=not any(Y[i][0] for i in A-B) if P['error_budget']==0 else None)
    check(json.dumps(d,sort_keys=True,ensure_ascii=True)==json.dumps(want,sort_keys=True,ensure_ascii=True),'decision arithmetic mismatch');return True
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('packet');ap.add_argument('--expected-input-sha256');a=ap.parse_args()
    try:verify(parse(a.packet),a.expected_input_sha256);print('PASS — conditional decision arithmetic and input binding; not source authentication')
    except (ValueError,KeyError,TypeError,OSError) as e:sys.exit('REJECT: '+str(e))
