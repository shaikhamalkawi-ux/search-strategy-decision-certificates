"""Post-outcome descriptive sensitivity; not a prespecified transfer result."""
from pathlib import Path
import argparse,csv,json
p=argparse.ArgumentParser();p.add_argument('--results',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
r=[x for x in csv.DictReader((a.results/'per_case.csv').open()) if int(x['tolerance'])==3]
for x in r:
 for k in ('P','reference_extra','target_extra','reference_total','target_total'):x[k]=int(x[k])
def agg(name,rows):
 b=sum(x['reference_extra'] for x in rows);t=sum(x['target_extra'] for x in rows);B=sum(x['reference_total'] for x in rows);T=sum(x['target_total'] for x in rows)
 return dict(sensitivity=name,topics=len({x['topic'] for x in rows}),portfolios=len(rows),reference_extra=b,target_extra=t,reference_total=B,target_total=T,extra_reduction=(b-t)/b if b else None,total_reduction=(B-T)/B if B else None)
components=json.loads((a.results/'overlap.json').read_text())['components'];out=[agg('all',r),agg('exclude zero-inclusion topics',[x for x in r if x['P']>0]),agg('zero-inclusion topics only',[x for x in r if x['P']==0])]
for j,g in enumerate(components,1):
 out.extend([agg(f'omit component {j} (size {len(g)})',[x for x in r if x['topic'] not in g]),agg(f'component {j} (size {len(g)})',[x for x in r if x['topic'] in g])])
with a.out.open('w',newline='',encoding='utf8') as f:w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
