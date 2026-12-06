"""Independent aggregation and trace-based cost verifier; not a new raw ranking replay."""
from pathlib import Path
import pandas as pd, numpy as np, json, gzip, itertools, math, collections, os, zipfile
R=Path(__file__).resolve().parent;O=R/'results';I=R/'_r23';raw=Path(os.environ.get('R24_RAW_DIR',str(R.parent)))
with gzip.open(O/'admitted_ids.json.gz','rt') as f:labels=json.load(f)
with gzip.open(I/'ext/frozen_plans.jsonl.gz','rt') as f:plans={(r['review_id'],r['budget_fraction']):r for r in map(json.loads,f)}
with gzip.open(I/'ext/audit_traces.jsonl.gz','rt') as f:traces={(r['review_id'],r['budget_fraction'],r['policy']):r['trace'] for r in map(json.loads,f) if r['objective']=='count' and r['tolerance']==3}
for r in json.loads((I/'results/new_traces.json').read_text()):traces[r['review_id'],r['budget'],'expected_one_step']=r['trace']
assert len(plans)==45 and len(traces)==315
cost=pd.read_csv(I/'results/record_cost_metadata.csv').set_index(['review_id','id']);cases=pd.read_csv(I/'results/per_case.csv');meta=pd.read_csv(O/'review_metadata.csv').set_index('review_id');q=collections.Counter();computed=[]
for rid,f,pol in sorted(traces):
    p=plans[rid,f];ss=[set(i for i,y in s) for s in p['plans']];inc=ss[0];added=set.union(*ss)-inc;trace=traces[rid,f,pol];seen=set()
    for i,y,*_ in trace:assert i in added and i not in seen and labels[rid][i]==y;seen.add(i);q['trace_labels']+=1
    def val(i,sc):
        if sc=='unit':return 1
        x=cost.loc[rid,i];return int(100+x.title_words+x.abstract_words+(300*x.abstract_missing if sc=='missing_abstract_penalty' else 0))
    for sc in ('unit','text_length','missing_abstract_penalty'):
        a,b,c=[sum(val(i,sc) for i in s) for s in (seen,inc,added)];computed.append([rid,f,pol,sc,a,b,c,len(seen)])
        q['trace_cost_fields']+=4
keys=['review_id','budget','policy','scenario'];fields=['additional','incumbent','full_added','screened'];x=pd.DataFrame(computed,columns=keys+fields).set_index(keys).sort_index();y=cases.set_index(keys).sort_index();pd.testing.assert_frame_equal(x,y[fields]);q['cost_rows']=len(x)
U={r:set().union(*(set(i for s in p['plans'] for i,_ in s) for (rid,f),p in plans.items() if rid==r)) for r in labels}
pairs=pd.read_csv(O/'pairwise_overlap.csv')
for row in pairs.itertuples():
    a,b=row.review_a,row.review_b;shared=set(labels[a]).intersection(labels[b]);assert len(shared)==row.shared_ids and sum(labels[a][i]!=labels[b][i] for i in shared)==row.discordant_review_labels and len(U[a]&U[b])==row.shared_plan_union and abs(len(shared)/min(len(labels[a]),len(labels[b]))-row.shared_fraction_smaller)<1e-12;q['overlap_fields']+=4
for r,d in labels.items():
    assert (len(d),sum(d.values()))==(meta.loc[r,'N'],meta.loc[r,'P'])
    with zipfile.ZipFile(raw/(r+'_original_verified.zip')) as z:pub=json.loads(z.read('metadata_publication.json'))
    assert pub['primary_topic']['domain']['display_name']==meta.loc[r,'domain'];q['review_metadata_checks']+=3
# Recompute connected components with breadth-first traversal, not the merge implementation.
G=json.loads((O/'overlap_graphs.json').read_text())['graphs']
for key,col,threshold in [('any_shared','shared_ids',1),('one_percent_smaller','shared_fraction_smaller',.01),('plan_union_shared','shared_plan_union',1)]:
    adj={r:set() for r in labels}
    for row in pairs[pairs[col]>=threshold].itertuples():adj[row.review_a].add(row.review_b);adj[row.review_b].add(row.review_a)
    pending=set(adj);components=[]
    while pending:
        todo=[min(pending)];v=set()
        while todo:
            n=todo.pop()
            if n in v:continue
            v.add(n);todo.extend(adj[n]-v)
        pending-=v;components.append(sorted(v))
    assert sorted(components)==sorted(G[key]);q['graphs']+=1
# Reference cost/policy cost computed from dataframe alignment independently of run.py.
def check(row,rs,bs,ref='greedy_safe_regret',pol=None,sc=None):
    pol=pol or row.policy;sc=sc or row.scenario
    d=cases[(cases.scenario==sc)&cases.review_id.isin(rs)&cases.budget.isin(bs)]
    r=d[d.policy==ref].groupby('review_id')[['additional','incumbent']].sum();p=d[d.policy==pol].groupby('review_id').additional.sum();v=r.additional-p
    a,b,i=r.additional.sum(),p.sum(),r.incumbent.sum();rec=dict(reviews=len(rs),cases=len(rs)*len(bs),reference_added=a,policy_added=b,incumbent=i,avoided=a-b,additional_saving=(a-b)/a if a else np.nan,total_saving=(a-b)/(a+i),mean_review_additional_saving=(v[r.additional>0]/r.additional[r.additional>0]).mean(),median_review_additional_saving=(v[r.additional>0]/r.additional[r.additional>0]).median(),mean_review_total_saving=(v/(r.additional+r.incumbent)).mean(),positive_reference_reviews=int((r.additional>0).sum()),wins=int((v>0).sum()),ties=int((v==0).sum()),losses=int((v<0).sum()))
    for k,v in rec.items():
        w=getattr(row,k);assert (pd.isna(v) and pd.isna(w)) or math.isclose(v,w,rel_tol=0,abs_tol=1e-11),(k,v,w);q['aggregate_fields']+=1
    q['aggregate_rows']+=1
allr=list(meta.index);bs=[.01,.05,.1]
for row in pd.read_csv(O/'subgroups.csv').itertuples():
    rs=allr;caps=bs;g=row.group_type
    if g=='domain':rs=list(meta[meta.domain==row.group].index)
    elif g=='retrieval_cap':caps=[float(row.group)]
    elif g!='all':rs=list(meta[(meta[g]<=meta[g].median()) if row.group=='<=median' else (meta[g]>meta[g].median())].index)
    check(row,rs,caps)
for row in pd.read_csv(O/'review_costs.csv').itertuples():check(row,[row.review_id],bs)
delrows=pd.read_csv(O/'deletion_all_subsets.csv');assert set(delrows.removed)=={'|'.join(c) for n in (1,2,3) for c in itertools.combinations(sorted(allr),n)}
for row in delrows.itertuples():check(row,sorted(set(allr)-set(row.removed.split('|'))),bs,pol='estimated_winner',sc='unit')
for row in pd.read_csv(O/'block_deletion.csv').itertuples():
    excluded=set(meta[meta.domain==row.removed].index) if row.test=='leave_domain' else set(row.removed.split('|'));check(row,sorted(set(allr)-excluded),bs,pol='estimated_winner',sc='unit')
for row in pd.read_csv(O/'expected_comparator_by_domain.csv').itertuples():check(row,allr if row.domain=='all' else list(meta[meta.domain==row.domain].index),bs,ref='expected_one_step',pol='estimated_winner')
for row in pd.read_csv(O/'deletion_summary.csv').itertuples():
    d=delrows[delrows.removed_count==row.removed_count];assert len(d)==row.subsets and int((d.avoided<=0).sum())==row.negative_or_zero
    for col in ('additional','total'):
        for how in ('min','max'):assert abs(getattr(row,how+'_'+col)-getattr(d[col+'_saving'],how)())<1e-12;q['deletion_ranges']+=1
(O/'independent_QA.json').write_text(json.dumps({'status':'PASS',**q},indent=2,sort_keys=True)+'\n');print(json.dumps(q,indent=2))
