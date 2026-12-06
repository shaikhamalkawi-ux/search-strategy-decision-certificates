#!/usr/bin/env python3
"""Reproduce frozen R14 ranking context and R20 post-hoc DOI/PMID exclusion.
No historical case tables are inputs; source identities and texts stay in private run output.
"""
from pathlib import Path
import argparse,collections,csv,gzip,hashlib,io,json,math,platform,sys,zipfile
from decimal import Decimal
if not __debug__:raise RuntimeError('Verification assertions required')
ROOT=Path(__file__).resolve().parent
PRIMARY=ROOT.parent/'primary'; PORT=ROOT.parent/'portfolio_full'
sys.path[:0]=[str(PRIMARY),str(PRIMARY/'code'),str(PRIMARY/'source_kit'),str(PORT),str(PORT/'frozen'),str(ROOT/'frozen')]
from restore_sources import restore,digest_file
from replay_primary import source_groups
from frozen_four import frozen_four,norm_id
from run_external import parse_review
from audit_external import audit_case,summarize
from frozen_case_loader import METHODS
from alias_keys import labels,dkey,pkey
import ranking_r14 as r14
import numpy,pandas,scipy,sklearn

def load(p):return json.loads(p.read_text(encoding='utf-8'))
def dump(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def canon(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def write(p,rows):
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def csvrows(rows):return [{k:'' if v is None else str(v) for k,v in r.items()} for r in rows]
def verify_table(path,ref):
    with path.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f);cols=r.fieldnames;rows=[]
        assert cols==ref['columns']
        for x in r:
            rows.append([format(Decimal(x[k]).quantize(Decimal('0.00000000001')),'f') if k in ref['fractional_columns'] and x[k] else x[k] for k in cols])
    assert len(rows)==ref['rows'] and canon([cols,rows])==ref['sha256'],(path.name,len(rows),canon([cols,rows]),ref['sha256'])
    return len(rows)*len(cols)
def verify_output(directory,refs):
    tables={};traces={};objects={}
    for name,ref in refs.items():
        p=directory/name
        if name.endswith('.csv'):tables[name]=verify_table(p,ref)
        elif name.endswith('.jsonl.gz'):
            with gzip.open(p,'rt',encoding='utf-8') as f:x=[json.loads(line) for line in f]
            assert len(x)==ref['rows'] and canon(x)==ref['sha256'],name;traces[name]=len(x)
        else:
            assert name.endswith('.json') and canon(load(p))==ref['sha256'],name;objects[name]=True
        print('REFERENCE PASS',name,flush=True)
    return {'table_cells':tables,'trace_rows':traces,'json_objects':objects}

def fixture():
    assert r14.first_three(numpy.arange(7),numpy.array([0,1,0,1,0,1,1]),4)==([0,1,2,3],[1,3])
    assert r14.first_three(numpy.arange(7),numpy.array([0,1,0,1,0,1,1]),7)==([0,1,2,3,4,5],[1,3,5])
    assert list(r14.rank([0.,1.,1.,0.]))==[1,2,0,3]
    f={f'W{i+1}':('cardiac treatment trial' if i%3==0 else 'other evidence review','dose therapy' if i%3==0 else 'general topic',int(i%3==0)) for i in range(60)}
    r14.COLD_ROWS=[];r14.evaluate_cold('fixture',f,'cardiac treatment',write_trace=False)
    assert len(r14.COLD_ROWS)==18
    assert all(x['included_hits']<=x['screening_count'] and x['included_hits']<=x['P'] for x in r14.COLD_ROWS)
    assert len({(x['method'],x['budget_fraction']) for x in r14.COLD_ROWS})==18
    r14.COLD_ROWS=[]
    assert dkey(' DOI: 10.1234/ABC ')=='10.1234/abc' and dkey('https://dx.doi.org/10.1234/abc')=='10.1234/abc' and not dkey('not a DOI')
    assert pkey('https://pubmed.ncbi.nlm.nih.gov/12345/')=='12345' and not pkey('not a PMID')
    return {'status':'PASS','ranking_fixture_rows':18,'alias_normalization_fixture':True}

def ranking(raw,out,refs):
    out.mkdir();aggregate=out/'development_member_preserved.zip';seen=set()
    with zipfile.ZipFile(aggregate,'w',compression=zipfile.ZIP_STORED) as dst:
        for p in sorted(raw.glob('R9B_SYNERGY_verified_part_*.zip')):
            with zipfile.ZipFile(p) as src:
                for n in src.namelist():
                    assert n not in seen;dst.writestr(n,src.read(n));seen.add(n)
    assert len(seen)==132
    r14.OUT=out;r14.paths={'R9_SYNERGY_v1_original_files.zip':aggregate};r14.R={'stages':{'SYNERGY_member_split':{'status':'PASS'}}};r14.COLD_ROWS=[]
    try:
        with gzip.open(out/'R14_warm_ranked_prefixes.jsonl.gz','wt',encoding='utf-8') as r14.WARM,gzip.open(out/'R14_cold_screening_trace.jsonl.gz','wt',encoding='utf-8') as r14.COLD:
            stage=r14.synergy_benchmark()
        assert stage['status']=='PASS' and stage['paired_tests']==390 and len(r14.COLD_ROWS)==468
        summary=r14.cold_summary();assert summary['status']=='PASS'
        return {'status':'PASS','ranking':stage,'cold':summary,'parity':verify_output(out,refs)}
    finally:aggregate.unlink(missing_ok=True)

def evaluate(rid,data,title):
    r=frozen_four(rid,data,title);N,P=r['N'],r['P'];rows=[];checks=0
    for f in (.01,.05,.10):
        k=math.ceil(f*N);plans=[r['plans'][m][:k] for m in METHODS]
        y={i:data[i][2] for i in set().union(*map(set,plans))}
        rr,_,qa=audit_case(rid,f,N,P,plans,y);rows.extend(rr);checks+=qa['direct_states']
    assert len(rows)==144
    return rows,checks

def alias(raw,ext,old,out,refs):
    out.mkdir();old_d=collections.defaultdict(set);old_p=collections.defaultdict(set)
    for path in sorted(raw.glob('R9B_SYNERGY_verified_part_*.zip')):
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                if n.endswith('/labels.csv'):
                    for r in labels(z,n):
                        i=norm_id(r['openalex_id']);d=dkey(r.get('doi'));p=pkey(r.get('pmid'))
                        if i and d:old_d[d].add(i)
                        if i and p:old_p[p].add(i)
    assert old_d and old_p
    rows=[];sumv=collections.Counter();sensitivity=[];primary=[];changed=0;checks=0
    for key,path in sorted(ext.items()):
        data,title,diag=parse_review(path,old);v=collections.Counter();matched=set()
        with zipfile.ZipFile(path) as z:
            for r in labels(z,'labels.csv'):
                i=norm_id(r['openalex_id']);d=dkey(r.get('doi'));p=pkey(r.get('pmid'))
                if i not in data:continue
                dm=bool(d and old_d.get(d));pm=bool(p and old_p.get(p))
                v['nonempty_doi']+=bool(d);v['nonempty_pmid']+=bool(p);v['old_doi_alias']+=dm;v['old_pmid_alias']+=pm
                if (dm or pm) and i not in matched:
                    matched.add(i);v['union_alias']+=1;v['alias_positive']+=data[i][2]
        rows.append({'review_id':key,'N':diag['N'],'P':diag['P'],**{k:v[k] for k in ['nonempty_doi','nonempty_pmid','old_doi_alias','old_pmid_alias','union_alias','alias_positive']}});sumv.update(v)
        rr,n=evaluate(key,data,title);primary.extend(rr);checks+=n
        if matched:
            changed+=1;rr,n=evaluate(key,{i:v for i,v in data.items() if i not in matched},title);checks+=n
        sensitivity.extend(rr);print('ALIAS REVIEW PASS',key,len(matched),flush=True)
    assert len(rows)==15 and len(sensitivity)==len(primary)==2160 and changed==8
    # Verify the unchanged primary reference before using the post-hoc sensitivity.
    primary_lock=load(PORT/'reference_lock.json');ps=summarize(primary)
    for name,rr in [('r19_rows',primary),('r19_summary',ps)]:
        e=primary_lock[name];assert len(rr)==e['rows'] and canon(csvrows(rr))==e['sha256'],name
    write(out/'identifier_alias_diagnostic.csv',rows)
    report={'old_unique_doi':len(old_d),'old_unique_pmid':len(old_p),'diagnostic':dict(sumv),'scope':'Exact normalized DOI and PMID from source label rows, after frozen OpenAlex exclusion. Diagnostic only; no change to primary cohort, not full alias detection.'}
    dump(out/'identifier_alias_diagnostic.json',report)
    write(out/'doi_pmid_sensitivity_per_case.csv',sensitivity);ss=summarize(sensitivity);write(out/'doi_pmid_sensitivity_summary.csv',ss)
    pick=lambda r:r['objective']=='count' and int(r['tolerance'])==3 and r['policy']=='estimated_winner' and r['scope']=='all'
    row=next(r for r in ss if pick(r));old_row=next(r for r in csvrows(ps) if pick(r))
    result={'status':'PASS','scope':'Post-hoc sensitivity, excluding exact DOI or PMID aliases in addition to the frozen OpenAlex rule; not the primary cohort and not full bibliographic disjointness. No policy or tolerance tuning.','removed':sumv['union_alias'],'removed_positive':sumv['alias_positive'],'N':sum(r['N'] for r in rows)-sumv['union_alias'],'P':sum(r['P'] for r in rows)-sumv['alias_positive'],'primary':old_row,'sensitivity':row}
    dump(out/'doi_pmid_sensitivity.json',result)
    return {'status':'PASS','recomputed_changed_reviews':changed,'primary_rows':len(primary),'sensitivity_rows':len(sensitivity),'independent_direct_states':checks,'diagnostic':report,'primary_and_sensitivity':result,'parity':verify_output(out,refs)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);p.add_argument('--raw',type=Path);p.add_argument('--cache',type=Path);p.add_argument('--download',action='store_true');p.add_argument('--fixture-only',action='store_true');a=p.parse_args()
    assert platform.python_version()=='3.13.5' and (numpy.__version__,pandas.__version__,scipy.__version__,sklearn.__version__)==('2.3.5','2.2.3','1.17.0','1.8.0')
    lock=load(ROOT/'reference_lock.json')
    for name,e in lock['lineage'].items():assert digest_file(ROOT/'frozen'/name)==e['sha256']
    f=fixture();print(json.dumps(f),flush=True)
    if a.fixture_only:return
    assert a.out is not None and not a.out.exists();a.out.mkdir(parents=True)
    if a.raw:assert not a.download and not a.cache;raw=a.raw;acq={'mode':'verified local wrappers'}
    else:
        raw=a.out/'raw';rec=load(PRIMARY/'source_kit/archive_recipes.json');r=restore(load(PRIMARY/'source_kit/source_registry.json'),{'wrappers':rec['wrappers'],'direct':[],'optional_lineage':[]},a.cache or a.out/'publisher_cache',raw,a.download);assert r['wrappers']==18 and r['source_members']==177;acq={'mode':'publisher download or verified cache','network_enabled':a.download,'source_members':r['source_members']}
    _,ext,old,n=source_groups(raw,load(PRIMARY/'reference/cohort_lock.json'));assert n==177
    q={'status':'PASS','acquisition':acq,'fixture':f,'ranking':ranking(raw,a.out/'ranking',lock['ranking']),'alias':alias(raw,ext,old,a.out/'alias',lock['alias']),'scope':'Retrospective R14 ranking context and R20 post-hoc DOI/PMID sensitivity, not new independent validation, complete bibliographic disjointness, or human-time evidence. Outputs are local; do not publish raw text or record identities.'}
    dump(a.out/'QA.json',q);print(json.dumps(q,indent=2),flush=True)
if __name__=='__main__':main()
