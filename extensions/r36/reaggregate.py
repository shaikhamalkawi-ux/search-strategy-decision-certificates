"""R36 post-run matched four-list descriptive analysis. Python 3, standard library only."""
import argparse, csv, hashlib, io, json, pathlib, zipfile
from itertools import product
NAMES = {
 'kit':('127_Keywords_R36_CampbellPilot_and_FullValidationKit_PRIVATE.zip','5fd9d60dd8245eaefc4a23101997f5465200cb7cb883d8fe2e268226e49d9f0f'),
 'original':('R36_Full_Campbell_20261205T214119834026Z_PRIVATE_PACKAGE.zip','a429620bcd9cbcc3da6d6154123c54b1ee79b9c86af05f0d2506b058b7c67fcc'),
 'sensitivity':('127_Keywords_R36_TextDamageSensitivity_PRIVATE.zip','e0545ce84b30685926abd82061806c45b0090101f9d062234111c5c88427ff84')}
sha=lambda b: hashlib.sha256(b).hexdigest()
def verified_zip(b, expected):
 assert sha(b)==expected
 z=zipfile.ZipFile(io.BytesIO(b)); assert z.testzip() is None
 m=json.loads(z.read('SHA256SUMS.json')); assert len(z.namelist())==len(set(z.namelist())); assert set(m)==set(z.namelist())-{'SHA256SUMS.json'}
 assert all(sha(z.read(p))==h for p,h in m.items())
 return z,len(m)
def read(z,p):return list(csv.DictReader(io.StringIO(z.read(p).decode())))
def summarize(rows):
 assert rows
 g,w,k,m=(sum(int(r[x]) for r in rows) for x in ('G','W','k','M'))
 delta=g-w
 return dict(settings=len(rows),incumbent=k,eligible_additional=m,G_added=g,W_added=w,G_total=g+k,W_total=w+k,saved=delta,added_saving_pct=100*delta/g if g else None,total_saving_pct=100*delta/(g+k) if g+k else None,W_wins=sum(int(r['W'])<int(r['G']) for r in rows),W_ties=sum(int(r['W'])==int(r['G']) for r in rows),W_losses=sum(int(r['W'])>int(r['G']) for r in rows),hindsight_min=sum(min(int(r['G']),int(r['W'])) for r in rows))
def write(p,rows):
 assert rows
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
 a=argparse.ArgumentParser();a.add_argument('--inputs',type=pathlib.Path,required=True);a.add_argument('--out',type=pathlib.Path,required=True); args=a.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
 archives={};checks={}
 for key,(name,h) in NAMES.items():archives[key],checks[key]=verified_zip((args.inputs/name).read_bytes(),h)
 r35,checks['R35']=verified_zip(archives['kit'].read('baseline/127_Keywords_R35_PortfolioEfficiencyBoundary_PRIVATE_PACKAGE.zip'),'bfaecd013b34cbeab452d9d13c002a9fb0f89c7099f2f56c66374354758f82ed')
 r32,checks['R32']=verified_zip(r35.read('baseline/127_Keywords_R32_CLEF_ManuscriptIntegration_PRIVATE_PACKAGE.zip'),'2511d3f73f1da0278949f0d76f2c6f00943128b836a5f65d478208a1181661d1')
 full=read(archives['original'],'results/per_case.csv');sens=read(archives['sensitivity'],'results/per_case.csv');clef=read(r35,'results/per_portfolio.csv')
 assert (len(full),len(sens),len(clef))==(504,252,1176)
 # Encoding is not a separate experiment: exact equality after dropping its label.
 normalize=lambda rows:sorted(tuple((k,v) for k,v in r.items() if k!='encoding') for r in rows)
 primary=[r for r in full if r['encoding']=='utf8_replace'];other=[r for r in full if r['encoding']=='cp1252_fallback'];assert normalize(primary)==normalize(other)
 topics=sorted({r['topic'] for r in primary});caps=sorted({r['budget'] for r in primary},key=float)
 assert len(topics)==len(caps)==3
 pairs=[];summary=[];deletion=[];case=[]
 for branch,rows in [('original',primary),('text_exclusion',sens)]:
  assert len(rows)==252
  for r in rows:
   assert int(r['oracle_min'])==min(int(r['G']),int(r['W']))
   assert int(r['G_cert'])<=int(r['tau']) and int(r['W_cert'])<=int(r['tau'])
   assert 0<=int(r['G'])<=int(r['M']) and 0<=int(r['W'])<=int(r['M'])
   if r['J']=='4':case.append({'branch':branch,**r})
  for cohort,tau in product(['identity_clean','full_topic'],['0','3']):
   q=[r for r in rows if r['cohort']==cohort and r['tau']==tau];assert len(q)==63
   for j in ['2','3','4']:
    x=[r for r in q if r['J']==j];assert len(x)=={'2':27,'3':27,'4':9}[j]
    for group,values,field in [('ALL',['ALL'],None),('topic',topics,'topic'),('cap',caps,'budget')]:
     for v in values:
      z=x if field is None else [r for r in x if r[field]==v]
      summary.append({'branch':branch,'cohort':cohort,'tau':tau,'J':j,'group':group,'value':v,**summarize(z)})
    if j=='4':
     assert all(int(r['distinct_lists'])==4 for r in x)
     for drop in topics:
      z=[r for r in x if r['topic']!=drop];assert len(z)==6
      deletion.append({'branch':branch,'cohort':cohort,'tau':tau,'omitted_topic':drop,**summarize(z)})
  for r in rows:
   if r['cohort']=='identity_clean' and r['J']=='4':pairs.append({'branch':branch,**r})
 # Reconcile the exact four-list CLEF R35 replay with the R32 manuscript anchors.
 comparison=[]
 for tau,anchors in [('0',(6259,3321,11425)),('3',(5454,2625,11425))]:
  z=[r for r in clef if r['J']=='4' and r['tau']==tau];assert len(z)==84
  s=summarize(z);assert (s['G_added'],s['W_added'],s['incumbent'])==anchors
  comparison.append({'source':'CLEF_R35_replay','tau':tau,**s})
  for branch,rows in [('Campbell_original',primary),('Campbell_text_exclusion',sens)]:
   z=[r for r in rows if r['cohort']=='identity_clean' and r['J']=='4' and r['tau']==tau];comparison.append({'source':branch,'tau':tau,**summarize(z)})
 assert len(case)==72 and len(pairs)==36 and len(summary)==168 and len(deletion)==24
 write(out/'all_strata.csv',summary);write(out/'leave_one_topic_out.csv',deletion);write(out/'four_list_cases.csv',case);write(out/'matched_comparison.csv',comparison)
 qa={'input_manifest_counts':checks,'input_sha256':{k:v[1] for k,v in NAMES.items()},'duplicate_encoding_rows_equal':252,'source_rows':{'original':504,'sensitivity':252,'CLEF':1176},'unique_Campbell_rows_checked':504,'four_list_rows':len(case),'strata':len(summary),'deletion_rows':len(deletion),'CLEF_anchor_checks':2,'status':'PASS','scope':'Post-result descriptive reaggregation; no reranking, policy changes, independent sampling claim, or manuscript promotion.'}
 (out/'QA.json').write_text(json.dumps(qa,indent=2)+'\n')
if __name__=='__main__':main()
