from pathlib import Path
import os,sys,json,hashlib,zipfile,csv,gzip,itertools,collections,statistics
R=Path(__file__).resolve().parent
RAW=Path(os.environ.get('R24_RAW_DIR',str(R.parent)))
# Portable release: _r23 is a locally reconstructed workspace, verified by the driver.
OUT=Path(os.environ.get('R24_OUT',str(R/'results')));OUT.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
inp=R/'_r23';assert inp.is_dir()
sys.path.insert(0,str(inp/'r19'))
from run_external import parse_review

def read(p):
    with open(p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(n,rows):
    assert rows
    with open(OUT/n,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def dump(n,x):(OUT/n).write_text(json.dumps(x,indent=2,sort_keys=True)+'\n',encoding='utf-8')
a={r['review_id']:r for r in read(inp/'ext/admission.csv')}
reg=json.loads((inp/'raw_source_registry.json').read_text());hashes={x['name']:x['sha256'] for x in reg['source_bundles']}
old=set((inp/'r19/old_synergy_ids.txt').read_text().splitlines());assert len(old)==166085
with gzip.open(inp/'ext/frozen_plans.jsonl.gz','rt') as f:plans=[json.loads(x) for x in f]
assert len(plans)==45
ids={};unions={};meta=[];qc=collections.Counter()
for rid,row in sorted(a.items()):
    path=RAW/(rid+'_original_verified.zip');assert sha(path.read_bytes())==hashes[path.name]
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None;pub=json.loads(z.read('metadata_publication.json'))
    data,title,diag=parse_review(path,old)
    for k in ('N','P','nonempty_abstract','joined','empty_text','old_id_removed_nonempty'):
        assert diag[k]==int(row[k]);qc['admission_fields']+=1
    assert pub['doi'].lower()==row['doi'].lower() and title==row['title'];qc['publication_identity']+=1
    topic=pub['primary_topic'];assert topic['domain']['display_name'] in ('Health Sciences','Social Sciences','Life Sciences','Physical Sciences')
    ids[rid]={i:x[2] for i,x in data.items()};u=set()
    for p in plans:
        if p['review_id']!=rid:continue
        for s in p['plans']:
            for i,y in s:assert ids[rid][i]==y;qc['plan_label_occurrences']+=1;u.add(i)
    unions[rid]=u
    meta.append(dict(review_id=rid,doi=row['doi'],domain=topic['domain']['display_name'],field=topic['field']['display_name'],subfield=topic['subfield']['display_name'],N=diag['N'],P=diag['P'],prevalence=diag['P']/diag['N'],abstract_fraction=diag['nonempty_abstract']/diag['N'],nonempty_abstract=diag['nonempty_abstract'],plan_union=len(u),source_sha256=hashes[path.name]))
    print('PASS',rid,diag['N'],diag['P'],topic['domain']['display_name'],flush=True)
assert len(meta)==15 and sum(x['N'] for x in meta)==51524 and sum(x['P'] for x in meta)==1354
RIDS=sorted(ids);M={r['review_id']:r for r in meta};write('review_metadata.csv',meta)
# Store derived admitted identities privately for exact independent overlap verification.
with gzip.GzipFile(filename=str(OUT/'admitted_ids.json.gz'),mode='wb',mtime=0) as f:f.write(json.dumps(ids,sort_keys=True,separators=(',',':')).encode())
rows=[]
for i,j in itertools.combinations(RIDS,2):
    shared=ids[i].keys()&ids[j].keys();over=len(shared);diff=sum(ids[i][x]!=ids[j][x] for x in shared)
    rows.append(dict(review_a=i,review_b=j,shared_ids=over,shared_fraction_smaller=over/min(len(ids[i]),len(ids[j])),shared_plan_union=len(unions[i]&unions[j]),discordant_review_labels=diff))
write('pairwise_overlap.csv',rows)
occ=collections.defaultdict(list)
for rid in RIDS:
    for i,v in ids[rid].items():occ[i].append(v)
assert len(occ)==51077 and sum(len(v)>1 for v in occ.values())==442 and sum(len(set(v))>1 for v in occ.values())==15

def comps(predicate):
    s={x:{x} for x in RIDS}
    for p in rows:
        if predicate(p):
            a,b=p['review_a'],p['review_b'];u=s[a]|s[b]
            for k in u:s[k]=u
    return sorted(set(tuple(sorted(x)) for x in s.values()))
graphs={'any_shared':comps(lambda p:p['shared_ids']>0),'one_percent_smaller':comps(lambda p:p['shared_fraction_smaller']>=.01),'plan_union_shared':comps(lambda p:p['shared_plan_union']>0)}
dump('overlap_graphs.json',dict(graphs=graphs,unique_ids=len(occ),shared_ids=sum(len(v)>1 for v in occ.values()),discordant_ids=sum(len(set(v))>1 for v in occ.values()),pairwise_shared_counts=sum(r['shared_ids'] for r in rows)))
C=read(inp/'results/per_case.csv');assert len(C)==945
K={(r['review_id'],float(r['budget']),r['policy'],r['scenario']):{k:int(r[k]) for k in ('additional','incumbent','full_added','screened','certificate')} for r in C};assert len(K)==945
budgets=(.01,.05,.10);scenarios=('unit','text_length','missing_abstract_penalty');base='greedy_safe_regret';target='estimated_winner';policies=(target,'estimated_effort','expected_one_step')
assert set(K)==set(itertools.product(RIDS,budgets,sorted({r['policy'] for r in C}),scenarios))
for rid,b,pol,sc in K:
    x=K[rid,b,pol,sc];ref=K[rid,b,base,sc];assert x['incumbent']==ref['incumbent'] and x['full_added']==ref['full_added'] and 0<=x['certificate']<=3 and 0<=x['additional']<=x['full_added'];qc['cost_keys']+=1

def agg(rs,bs,pol,sc,refpol=base):
    z=[(K[r,b,refpol,sc],K[r,b,pol,sc]) for r in rs for b in bs];A=sum(x['additional'] for x,y in z);B=sum(y['additional'] for x,y in z);I=sum(x['incumbent'] for x,y in z)
    rd=[];totalfrac=[];wins=ties=losses=0
    for r in rs:
        ra=sum(K[r,b,refpol,sc]['additional'] for b in bs);rb=sum(K[r,b,pol,sc]['additional'] for b in bs);ri=sum(K[r,b,refpol,sc]['incumbent'] for b in bs)
        if ra:rd.append((ra-rb)/ra)
        if ra+ri:totalfrac.append((ra-rb)/(ra+ri))
        wins+=ra>rb;ties+=ra==rb;losses+=ra<rb
    return dict(reviews=len(rs),cases=len(z),reference_added=A,policy_added=B,incumbent=I,avoided=A-B,additional_saving=(A-B)/A if A else None,total_saving=(A-B)/(A+I) if A+I else None,mean_review_additional_saving=statistics.mean(rd) if rd else None,median_review_additional_saving=statistics.median(rd) if rd else None,mean_review_total_saving=statistics.mean(totalfrac) if totalfrac else None,positive_reference_reviews=len(rd),wins=wins,ties=ties,losses=losses)
groups=[('all','all',RIDS,budgets)]
for d in sorted({r['domain'] for r in meta}):groups.append(('domain',d,[r for r in RIDS if M[r]['domain']==d],budgets))
for f in budgets:groups.append(('retrieval_cap',str(f),RIDS,(f,)))
medians={}
for k in ('N','prevalence','abstract_fraction'):
    med=statistics.median(M[r][k] for r in RIDS);medians[k]=med;groups.extend([(k,'<=median',[r for r in RIDS if M[r][k]<=med],budgets),(k,'>median',[r for r in RIDS if M[r][k]>med],budgets)])
sub=[dict(group_type=t,group=n,scenario=sc,policy=pol,**agg(rs,bs,pol,sc)) for t,n,rs,bs in groups for sc,pol in itertools.product(scenarios,policies)]
write('subgroups.csv',sub);dump('median_splits.json',medians)
review=[dict(review_id=r,domain=M[r]['domain'],scenario=sc,policy=pol,**agg([r],budgets,pol,sc)) for r,sc,pol in itertools.product(RIDS,scenarios,policies)];write('review_costs.csv',review)
dels=[]
for n in (1,2,3):
    for removed in itertools.combinations(RIDS,n):dels.append(dict(removed_count=n,removed='|'.join(removed),**agg([r for r in RIDS if r not in removed],budgets,target,'unit')))
write('deletion_all_subsets.csv',dels)
leave=[]
for n in (1,2,3):
    vv=[r for r in dels if r['removed_count']==n];leave.append(dict(removed_count=n,subsets=len(vv),min_additional=min(r['additional_saving'] for r in vv),max_additional=max(r['additional_saving'] for r in vv),min_total=min(r['total_saving'] for r in vv),max_total=max(r['total_saving'] for r in vv),negative_or_zero=sum(r['avoided']<=0 for r in vv),worst_removed=min(vv,key=lambda r:r['additional_saving'])['removed']))
write('deletion_summary.csv',leave)
other=[]
for typ,cs in graphs.items():
    for c in cs:
        rs=[r for r in RIDS if r not in c]
        if rs:other.append(dict(test='leave_component_'+typ,removed='|'.join(c),**agg(rs,budgets,target,'unit')))
for d in sorted({r['domain'] for r in meta}):
    removed=[r for r in RIDS if M[r]['domain']==d];other.append(dict(test='leave_domain',removed=d,**agg([r for r in RIDS if r not in removed],budgets,target,'unit')))
size=sorted(RIDS,key=lambda r:(-sum(K[r,b,base,'unit']['additional'] for b in budgets),r))
for n in (1,3,5):other.append(dict(test='leave_largest_reference_cost_'+str(n),removed='|'.join(size[:n]),**agg(size[n:],budgets,target,'unit')))
write('block_deletion.csv',other)
write('expected_comparator_by_domain.csv',[dict(domain=n,scenario=sc,**agg(rs,budgets,target,sc,'expected_one_step')) for t,n,rs,bs in groups if t in ('domain','all') for sc in scenarios])
locked=agg(RIDS,budgets,target,'unit');assert (locked['reference_added'],locked['policy_added'],locked['incumbent'],locked['wins'],locked['ties'],locked['losses'])==(4029,2620,8268,13,1,1)
qc.update({'source_archives':len(meta),'pairwise_overlap_rows':len(rows),'deletion_subsets':len(dels),'subgroup_rows':len(sub),'review_rows':len(review)})
dump('QA.json',{'status':'PASS',**qc,'locked_primary':locked});print(json.dumps({'locked':locked,'graphs':graphs,'deletion':leave},indent=2),flush=True)
