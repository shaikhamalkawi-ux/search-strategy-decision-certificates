#!/usr/bin/env python3
"""Convert two CSV files to a strict decision input. No text or hidden labels required."""
import argparse,csv,json,sys
from pathlib import Path
from audit_packet import normalize,require,SCHEMA,load

def read(path,header):
    with open(path,encoding='utf-8-sig',newline='') as f:
        d=csv.reader(f,strict=True);require(next(d,None)==header,'expected CSV header '+','.join(header));rows=[]
        for line,row in enumerate(d,2):
            require(len(row)==len(header),f'CSV row {line}: missing or extra field');rows.append(dict(zip(header,row)))
        return rows
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plans_csv');p.add_argument('judgments_csv');p.add_argument('--context',required=True);p.add_argument('--incumbent',required=True);p.add_argument('--settings',required=True,help='JSON file with mode and settings');p.add_argument('--output',required=True);a=p.parse_args();out=Path(a.output);require(not out.exists(),'output exists');plans={}
    for r in read(a.plans_csv,['plan','rank','id']):
        plans.setdefault(r['plan'],[]).append((int(r['rank']),r['id']))
    require(a.incumbent in plans,'incumbent absent');names=[a.incumbent]+[n for n in plans if n!=a.incumbent]
    for n,rs in plans.items():require(sorted(r for r,_ in rs)==list(range(1,len(rs)+1)),f'{n}: ranks must be unique and consecutive')
    cfg=load(a.settings);require(type(cfg) is dict and set(cfg)=={'mode','settings'},'settings file fields');known=[]
    for r in read(a.judgments_csv,['id','label','categories']):
        require(r['label'] in ('0','1'),'label must be 0 or 1');known.append({'id':r['id'],'label':int(r['label']),'categories':r['categories'].split(';') if r['categories'] else []})
    x={'schema':SCHEMA,'context':a.context,'mode':cfg['mode'],'plans':[{'name':n,'ids':[i for _,i in sorted(plans[n])]} for n in names],'known':known,'settings':cfg['settings']};normalize(x);
    with out.open('x',encoding='utf-8') as f:f.write(json.dumps(x,indent=2,ensure_ascii=True)+'\n')
    print('PASS',out)
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,TypeError,OSError,csv.Error) as e:sys.exit('REJECT: '+str(e))
