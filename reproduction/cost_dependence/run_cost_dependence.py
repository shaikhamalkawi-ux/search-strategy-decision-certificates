#!/usr/bin/env python3
"""Rebuild R23/R24 inputs from pinned source members; no record-level data distributed."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,math,os,shutil,subprocess,sys,zipfile,platform
if not __debug__:raise RuntimeError('Assertions required; do not use -O')
ROOT=Path(__file__).resolve().parent
PRIMARY=ROOT.parent/'primary'
sys.path.insert(0,str(PRIMARY/'source_kit'));sys.path.insert(0,str(PRIMARY/'code'))
from restore_sources import restore,fetch,digest_file
from frozen_four import frozen_four,norm_id
from run_external import parse_review
from frozen_case_loader import audit as r16_audit,METHODS,ORDERS
from run_r18 import audit as r18_audit,POLICIES
import numpy,scipy,pandas,sklearn

def load(p):return json.loads(p.read_text(encoding='utf-8'))
def dump(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n',encoding='utf-8')
def canon(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def ids_bytes(old):return ('\n'.join(sorted(old))+'\n').encode()
def writegz(p,rows):
    with p.open('wb') as f,gzip.GzipFile(fileobj=f,filename='',mode='wb',mtime=0) as z:
        for r in rows:z.write((json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n').encode())
def prepare_sources(args,lock,work):
    registry=load(PRIMARY/'source_kit/source_registry.json');recipes=load(PRIMARY/'source_kit/archive_recipes.json');wrappers=[w for w in recipes['wrappers'] if w['filename'].endswith('_original_verified.zip')];assert len(wrappers)==15
    ref={x['name']:x for x in lock['source_wrappers']};assert set(ref)=={w['filename'] for w in wrappers}
    for w in wrappers:assert (w['sha256'],w['bytes'])==(ref[w['filename']]['sha256'],ref[w['filename']]['bytes'])
    if args.raw_dir:
        raw=Path(args.raw_dir).resolve(); old=set(Path(args.historical_ids).read_text().splitlines());assert digest_file(Path(args.historical_ids))==lock['old_id_sha256']; acquisition={'mode':'local frozen wrappers and verified historical ID list','publisher_member_retrieval':False}
    else:
        raw=work/'raw'; cache=(args.cache or work/'publisher_cache').resolve();cache.mkdir(parents=True,exist_ok=True)
        report=restore(registry,{'wrappers':wrappers,'direct':[],'optional_lineage':[]},cache,raw,args.download)
        assert report['wrappers']==15 and report['source_members']==45
        development=[r for r in registry if r['id'].startswith('synergy-v1-') and r['filename'].endswith('/labels.csv')];assert len(development)==26
        old=set()
        for r in development:
            p=fetch(r,cache,args.download)
            with p.open(encoding='utf-8-sig',newline='') as f:
                reader=csv.DictReader(f);assert 'openalex_id' in reader.fieldnames
                for row in reader:
                    i=norm_id(row['openalex_id'])
                    if i:old.add(i)
        acquisition={'mode':'pinned publisher members / verified cache','network_enabled':args.download,'external_members':45,'historical_label_members':26}
    assert len(old)==lock['old_id_count'] and hashlib.sha256(ids_bytes(old)).hexdigest()==lock['old_id_sha256']
    for n,r in ref.items():
        p=raw/n;assert p.stat().st_size==r['bytes'] and digest_file(p)==r['sha256'],n
    return raw,old,acquisition

def regenerate(raw,old,lock,r23):
    ext=r23/'ext';ext.mkdir(parents=True);plans=[];traces=[];admission=[]
    for item in lock['source_wrappers']:
        rid=item['name'].removesuffix('_original_verified.zip');p=raw/item['name'];data,title,diag=parse_review(p,old)
        with zipfile.ZipFile(p) as z:pub=json.loads(z.read('metadata_publication.json'))
        row={'review_id':rid,'title':title,'doi':pub['doi'],**diag};admission.append({k:str(row[k]) for k in lock['admission_keys']})
        rr=frozen_four(rid,data,title);assert (rr['N'],rr['P'])==(diag['N'],diag['P'])
        for f in (.01,.05,.10):
            k=math.ceil(f*rr['N']);seqs=[rr['plans'][m][:k] for m in METHODS];assert all(len(s)==len(set(s))==k for s in seqs)
            y={i:data[i][2] for i in set().union(*map(set,seqs))};inc={i:y[i] for i in seqs[0]}
            plans.append(dict(review_id=rid,budget_fraction=f,N=rr['N'],P=rr['P'],methods=list(METHODS),prefix_count=rr['prefix_count'],seed_ids=rr['seed_ids'],expansion_terms=rr['expansion_terms'],plans=[[[i,y[i]] for i in seq] for seq in seqs]))
            for pol in ORDERS+POLICIES:
                if pol in ORDERS:
                    z=r16_audit(seqs,inc,y.__getitem__,rid,pol,False);stop=z['first'][3];trace=z['trace'][:stop['t']]
                else:
                    z=r18_audit(seqs,inc,y.__getitem__,False,3,pol);stop=z['stop'];trace=z['trace']
                traces.append(dict(review_id=rid,budget_fraction=f,objective='count',tolerance=3,policy=pol,trace=trace,selected=METHODS[stop['selected']],certified_regret=stop['R'],screened=len(trace)))
        print('Reconstructed',rid,diag['N'],diag['P'],flush=True)
    assert len(plans)==lock['frozen_plans'] and canon(plans)==lock['plan_digest'],'Frozen R19 plan parity failed'
    assert len(traces)==lock['frozen_traces'] and canon(traces)==lock['trace_digest'],'Frozen R19 trace parity failed'
    assert canon(admission)==lock['admission_digest'],'Frozen R19 admission parity failed'
    writegz(ext/'frozen_plans.jsonl.gz',plans);writegz(ext/'audit_traces.jsonl.gz',traces)
    with (ext/'admission.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=lock['admission_keys']);writer.writeheader();writer.writerows(admission)
    print('PASS 45 plan, 270 trace, 15 admission reference records',flush=True)

def run(args):
    assert platform.python_version()=='3.13.5','Use the frozen Python 3.13.5 runtime'
    assert (numpy.__version__,scipy.__version__,sklearn.__version__,pandas.__version__)==('2.3.5','1.17.0','1.8.0','2.2.3'),'Frozen numeric dependencies required'
    work=args.out.resolve();work.mkdir(parents=True,exist_ok=False);lock=load(ROOT/'reference_lock.json')
    for n,v in lock['lineage'].items():assert digest_file(ROOT/'frozen'/n)==v['distributed_sha256'],n
    raw,old,acquisition=prepare_sources(args,lock,work)
    r23=work/'r23';r23.mkdir();(r23/'r19').mkdir()
    for p in (PRIMARY/'code').glob('*.py'):shutil.copyfile(p,r23/'r19'/p.name)
    (r23/'r19/old_synergy_ids.txt').write_bytes(ids_bytes(old));dump(r23/'raw_source_registry.json',{'source_bundles':lock['source_wrappers']})
    for n in ('run','verify'):shutil.copyfile(ROOT/'frozen'/f'r23_{n}.py',r23/f'{n}.py')
    regenerate(raw,old,lock,r23)
    # The frozen R23 runner consumes only the name/hash mapping. Supply an equivalent verified receipt in scratch, not a fictitious historical upload record.
    receipt_dir=work/'r23_sources';receipt_dir.mkdir()
    for r in lock['source_wrappers']: (receipt_dir/r['name']).symlink_to(raw/r['name'])
    dump(receipt_dir/'127_Keywords_R19_Execution_20261204T170317238796Z.json',{'outputs':lock['source_wrappers'],'scope':'Reconstructed source-hash receipt, not original Drive acquisition report'})
    env=dict(os.environ,R23_RAW_DIR=str(receipt_dir),R24_RAW_DIR=str(raw),PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1')
    env.pop('R24_OUT',None)
    for n in ('run','verify'):subprocess.run([sys.executable,str(r23/f'{n}.py')],env=env,check=True)
    h23={n:digest_file(r23/'results'/n)==h for n,h in lock['r23_results'].items()};assert all(h23.values()),h23
    r24=work/'r24';r24.mkdir();(r24/'_r23').symlink_to(r23,target_is_directory=True)
    for n in ('run','verify'):shutil.copyfile(ROOT/'frozen'/f'r24_{n}.py',r24/f'{n}.py')
    for n in ('run','verify'):subprocess.run([sys.executable,str(r24/f'{n}.py')],env=env,check=True)
    h24={n:digest_file(r24/'results'/n)==h for n,h in lock['r24_results'].items() if n!='QA.json'};assert all(h24.values()),h24
    scientific=load(r24/'results/QA.json');assert scientific==lock['r24_scientific_QA']
    q={'status':'PASS','scope':'Exact frozen admitted external panel, reconstructed rankings and six inherited count/tau=3 trajectories; original R23 algorithms/verification and R24 scientific operations; no new cohort admission, independence claim or time measurement.', 'acquisition':acquisition,'source_archives':15,'historical_label_ids':len(old),'plan_parity':45,'trace_parity':270,'admission_parity':15,'r23_output_hash_checks':h23,'r24_output_hash_checks':h24,'r24_QA_scientific_fields_match':True,'r24_QA_note':'Legacy archive_manifest_members removed because the private R23 archive is not extracted in this portable workflow. All remaining QA fields match.','r23_independent_QA':load(r23/'results/independent_QA.json'),'r24_independent_QA':load(r24/'results/independent_QA.json'),'r24_scientific_QA':scientific}
    dump(work/'cost_dependence_parity.json',q);print(json.dumps(q,indent=2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--cache',type=Path);p.add_argument('--download',action='store_true');p.add_argument('--raw-dir',type=Path);p.add_argument('--historical-ids',type=Path)
    a=p.parse_args()
    if bool(a.raw_dir)!=bool(a.historical_ids) or (a.raw_dir and a.download):p.error('Use --raw-dir and --historical-ids together, or use publisher cache / --download')
    run(a)
