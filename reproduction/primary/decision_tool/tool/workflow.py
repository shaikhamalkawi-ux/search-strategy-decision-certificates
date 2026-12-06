#!/usr/bin/env python3
"""Offline interactive audit. Freeze a JSON input, disclose labels manually, export a packet at any time."""
import argparse,sys,json
from pathlib import Path
from audit_packet import load,issue,require,normalize
from verify_packet import verify

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',help='JSON input containing only disclosed judgments');p.add_argument('--output',required=True);p.add_argument('--budget',type=int,default=0,help='additional judgments allowed in this session; 0 issues the current decision');a=p.parse_args();out=Path(a.output);require(not out.exists(),'output already exists');require(a.budget>=0,'budget must be nonnegative');x=load(a.input)
    for t in range(a.budget+1):
        pkt=issue(x);verify(pkt);d=pkt['decision'];print('\nDecision:',d['status'],'| list:',d['selected'],'| extra:',d['additional_screened'],'| remaining:',d['remaining_eligible'],'| observed positives:',len(d['retained_observed_positives']))
        if x['mode']=='portfolio':print('Certified worst-case regret:',d['certified_regret'])
        else:
            for b in d['bounds']:
                if b['category'] is None or b['lower']<b['threshold']:print(b['category'] or 'total count',f"[{b['lower']},{b['upper']}]",'threshold',b['threshold'])
        if d['status']!='HOLD' or t==a.budget or not d['remaining_eligible']:break
        names,S,Y,E=normalize(x);unknown=set().union(*(S[j] for j in E))-set(Y);ranks={}
        for j in E:
            for r,i in enumerate(x['plans'][j]['ids'],1):
                if i in unknown:ranks[i]=min(ranks.get(i,r),r)
        # Transparent disagreement order, not the frozen Target-winner algorithm. The guarantee is order-independent.
        def key(i):
            n=sum(i in S[j] for j in E);return (-n*(len(E)-n),ranks[i],i)
        i=min(unknown,key=key);print('Suggested next record:',i);resp=input('Label 0 (excluded), 1 (included), or q (save/stop): ').strip()
        if resp=='q':break
        require(resp in ('0','1'),'invalid label; rerun from unchanged input');v=int(resp);cats=[]
        if v and x['mode']=='pair' and x['settings']['categories']:
            print('\n'.join(f'{j+1}: {c}' for j,c in enumerate(x['settings']['categories'])))
            raw=input('All matching category numbers, comma separated (blank means none): ').strip();cats=[x['settings']['categories'][int(j)-1] for j in raw.split(',')] if raw else [];require(all(1<=int(j)<=len(x['settings']['categories']) for j in raw.split(',')) if raw else True,'category index')
        x['known'].append({'id':i,'label':v,'categories':cats})
    pkt=issue(x);verify(pkt);out.write_text(json.dumps(pkt,indent=2,ensure_ascii=True)+'\n');print('Saved:',out,'\nInput SHA256:',pkt['input_sha256'])
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,IndexError,TypeError,OSError,EOFError) as e:sys.exit('REJECT: '+str(e))
