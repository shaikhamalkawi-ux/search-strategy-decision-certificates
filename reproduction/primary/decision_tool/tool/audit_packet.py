#!/usr/bin/env python3
"""Offline exact count/identity and Boolean revision decisions. Python 3 stdlib."""
import argparse, json, hashlib, sys
from pathlib import Path
SCHEMA='search-revision-audit/v1'

def require(ok,msg):
    if not ok: raise ValueError(msg)
def fields(x,names,where):
    require(type(x) is dict and set(x)==set(names.split()),f'{where}: unexpected or missing fields')
def token(x): return type(x) is str and bool(x) and x==x.strip() and all(ord(c)>=32 for c in x)
def integer(x): return type(x) is int and x>=0
def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def load(p):
    def pairs(items):
        d={}
        for k,v in items:
            require(k not in d,'duplicate JSON key: '+k);d[k]=v
        return d
    return json.loads(Path(p).read_text(encoding='utf-8'),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))

def normalize(x):
    fields(x,'schema context mode plans known settings','input');require(x['schema']==SCHEMA,'schema');require(token(x['context']),'context must name review, eligibility rule and snapshot')
    mode=x['mode'];require(mode in ('portfolio','pair'),'unsupported mode');require(type(x['plans']) is list and len(x['plans'])>=2,'need incumbent and alternative')
    names=[];S=[]
    for row in x['plans']:
        fields(row,'name ids','plan');n=row['name'];ids=row['ids'];require(token(n) and n not in names,'invalid/duplicate plan name');require(type(ids) is list and all(token(i) for i in ids) and len(ids)==len(set(ids)),'invalid/duplicate record ID');names.append(n);S.append(set(ids))
    cfg=x['settings'];categories=[]
    if mode=='portfolio':
        fields(cfg,'tolerance identity','portfolio settings');require(integer(cfg['tolerance']) and type(cfg['identity']) is bool,'tolerance/identity');require(len(S[0])>0 and len({len(s) for s in S})==1,'portfolio requires equal nonempty list sizes')
    else:
        fields(cfg,'contract categories target error_budget','pair settings');require(len(S)==2,'pair requires two plans');categories=cfg['categories'];require(type(categories) is list and all(token(c) for c in categories) and len(set(categories))==len(categories),'category dictionary');require(cfg['contract'] in ('C','CT','TC','CA'),'unsupported contract');require(integer(cfg['error_budget']),'error budget');require(cfg['error_budget']==0 or cfg['contract']=='C','error sensitivity supports count only');require(cfg['target'] is None if cfg['contract'] in ('C','CA') else cfg['target'] in categories,'target category');require(cfg['contract']!='CA' or bool(categories),'CA requires declared categories')
    U=set().union(*S);known={};require(type(x['known']) is list,'known must be rows')
    for r in x['known']:
        fields(r,'id label categories','judgment');i=r['id'];v=r['label'];cs=r['categories'];require(token(i) and i in U and i not in known,'unknown or duplicate judgment identity');require(type(v) is int and v in (0,1),'label must be 0 or 1');require(type(cs) is list and all(token(c) and c in categories for c in cs) and len(cs)==len(set(cs)) and (v==1 or not cs),'invalid category membership');known[i]=(v,frozenset(cs))
    require(S[0]<=known.keys(),'incumbent must be fully adjudicated')
    eligible=list(range(len(S)))
    if mode=='portfolio' and cfg['identity']:
        positives={i for i in S[0] if known[i][0]};eligible=[j for j,s in enumerate(S) if positives<=s]
        require(known.keys()<=set().union(*(S[j] for j in eligible)),'judgments outside eligible union')
    return names,S,known,eligible

def decide(x):
    names,S,y,E=normalize(x);cfg=x['settings'];mode=x['mode'];K=set(y);A=S[0];U=set().union(*(S[j] for j in E));out={'eligible':[names[j] for j in E],'incumbent_screened':len(A),'additional_screened':len(K-A),'remaining_eligible':len(U-K),'retained_observed_positives':sorted(i for i,(v,_) in y.items() if v)}
    if mode=='portfolio':
        c={j:sum(y[i][0] for i in S[j]&K) for j in E};D=[[c[h]-c[j]+len((S[h]-S[j])-K) for h in E] for j in E];safe=[q for q in range(len(E)) if D[q][0]<=0];q=min(safe,key=lambda q:(max(D[q]),q));j=E[q];r=max(D[q]);out.update(status='CERTIFIED' if r<=cfg['tolerance'] else 'HOLD',selected=names[j],certified_regret=r,incumbent_upper_loss=D[q][0],upper_difference=D,known_count=[c[j] for j in E],safe=[names[E[q]] for q in safe]);return out
    B=S[1];G=B-A;L=A-B;u=len(G-K);obs=G&K;req=[(None,1)] if cfg['contract'] in ('C','CT','CA') else [(None,0)]
    if cfg['contract'] in ('CT','TC'):req.append((cfg['target'],int(cfg['contract']=='TC')))
    elif cfg['contract']=='CA':req.extend((s,0) for s in cfg['categories'])
    bounds=[]
    for cat,thr in req:
        def has(i):return y[i][0] if cat is None else int(cat in y[i][1])
        p=sum(has(i) for i in obs);ell=sum(has(i) for i in L);lo=p-ell;hi=lo+u
        if cat is None:
            e=cfg['error_budget'];lo-=min(e,p+len(L)-ell);hi+=min(e,len(obs)-p+ell)
        bounds.append({'category':cat,'threshold':thr,'lower':lo,'upper':hi})
    status='SWITCH' if all(b['lower']>=b['threshold'] for b in bounds) else 'KEEP' if any(b['upper']<b['threshold'] for b in bounds) else 'HOLD'
    out.update(status=status,selected=names[1] if status=='SWITCH' else names[0],bounds=bounds,identity_preserved=all(not y[i][0] for i in L) if cfg['error_budget']==0 else None);return out

def issue(x):return {'input':x,'input_sha256':sha(x),'decision':decide(x)}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('input');ap.add_argument('-o','--output',required=True);a=ap.parse_args();p=Path(a.output);require(not p.exists(),'output already exists');x=load(a.input);packet=issue(x);p.write_text(json.dumps(packet,ensure_ascii=True,indent=2)+'\n',encoding='utf-8');print(packet['decision']['status'],packet['input_sha256'])
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,TypeError,OSError) as e:sys.exit('REJECT: '+str(e))
