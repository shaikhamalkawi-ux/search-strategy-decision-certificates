#!/usr/bin/env python3
"""Rebuild R25/R26 conformance from exact source-derived plans and pairs.
Fixture mode is a separate offline test, not fresh acquisition evidence.
Never publish generated examples, traces, record lists, or source files.
"""
import argparse,collections,csv,gzip,io,json,platform,subprocess,sys,zipfile
from pathlib import Path
if not __debug__:raise RuntimeError('Assertions required; do not use -O')
ROOT=Path(__file__).resolve().parent; REP=ROOT.parent; PRIMARY=REP/'primary'; TOOL=PRIMARY/'decision_tool'; FULL=REP/'portfolio_full'; BOOL=REP/'boolean'
sys.path[:0]=[str(ROOT/'frozen'),str(TOOL/'tool'),str(FULL)]
import packet_checks as pc
import replay as policy
import session_regression as session_tests
import run_portfolio as full
from replay_primary import verify_prefixes, summarize,canonical_sha
from audit_external import audit_case
from frozen_case_loader import audit as baseline
from run_r18 import audit as target,POLICIES,TAUS
from restore_sources import digest_file,restore

def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
class ResultsDirectory:
    def __init__(self,root):self.root=root
    def read(self,n):return (self.root/n.removeprefix('results/')).read_bytes()

def archive(plans,traces):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        for n,rows in [('frozen_plans.jsonl.gz',plans),('audit_traces.jsonl.gz',traces)]:z.writestr(n,gzip.compress(b''.join((json.dumps(x)+'\n').encode() for x in rows),mtime=0))
    return buf.getvalue()

def verify_primary(cases,expected_count):
    refs=list(csv.DictReader((PRIMARY/'reference/primary_cases.csv').open()));key=lambda r:(r['cohort'],r['review_id'],float(r['budget_fraction']),r['policy']); ref={key(r):r for r in refs}; assert len(refs)==len(ref)==246
    rows=[];checks=0;cells=0
    for cohort,cc in cases.items():
        for c in cc:
            rid,f=c['review_id'],c['budget_fraction'];S,y=full.unpack(c);inc={i:y[i] for i in S[0]};M=len(y)-len(inc);scores=[sum(y[i] for i in s) for s in S];ph=canonical_sha([[[i,y[i]] for i in s] for s in S])
            for pol in ['greedy_safe_regret','estimated_winner']:
                if pol=='greedy_safe_regret':z=baseline(S,inc,y.__getitem__,rid,pol,False);stop=z['first'][3];trace=z['trace'][:stop['t']]
                else:z=target(S,inc,y.__getitem__,False,3,pol);stop=z['stop'];trace=z['trace']
                assert z['M']==M;half,n=verify_prefixes(S,y,trace,3,stop);checks+=n;j=stop['selected']
                r=dict(cohort=cohort,review_id=rid,budget_fraction=f,N=c['N'],P=c['P'],k=len(inc),M=M,policy=pol,screened=len(trace),half_screened=half[0],half_certificate=half[1],certified_regret=stop['R'],selected=full.METHODS[j],incumbent_hits=scores[0],selected_hits=scores[j],best_hits=max(scores),realized_regret=max(scores)-scores[j],observed_new_positives=sum(v for _,v,*_ in trace),plan_sha256=ph,trace_sha256=canonical_sha(trace))
                rr=ref[key(r)];assert set(r)==set(rr);assert all(str(v)==rr[k] for k,v in r.items()),key(r);cells+=len(r);rows.append(r)
    assert len(rows)==len({key(r) for r in rows})==246 and cells==expected_count;summary=summarize(rows);assert summary==read(PRIMARY/'reference/primary_aggregate.json')
    return dict(paths=len(rows),matched_cells=cells,prefix_checks=checks,summary=summary)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--download',action='store_true');p.add_argument('--raw',type=Path);p.add_argument('--cache',type=Path);p.add_argument('--fixture-cases',type=Path);p.add_argument('--verified-boolean-results',type=Path);p.add_argument('--boolean-raw',type=Path);a=p.parse_args();assert platform.python_version()=='3.13.5';out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);(out/'examples').mkdir();lock=read(ROOT/'reference_lock.json');ref=read(FULL/'reference_lock.json')
    for n,v in lock['lineage'].items():assert digest_file(ROOT/'frozen'/n)==v['curated_sha256'],n
    for n,h in lock['tool_hashes'].items():assert digest_file(TOOL/'tool'/n)==h,n
    if a.fixture_cases:
        assert not (a.download or a.raw or a.cache);cases=read(a.fixture_cases);source={'mode':'private archived-plan fixture only'}
    else:
        if a.raw:assert not (a.download or a.cache);raw=a.raw
        else:
            raw=out/'raw';recipes=read(PRIMARY/'source_kit/archive_recipes.json');r=restore(read(PRIMARY/'source_kit/source_registry.json'),{'wrappers':recipes['wrappers'],'direct':[],'optional_lineage':[]},a.cache or out/'cache',raw,a.download);assert r['wrappers']==18 and r['source_members']==177
        cases,source=full.reconstruct(raw);source['mode']='publisher download or checksum-addressed cache' if a.download else 'verified local source wrappers'
    for name in ('development','external'):full.match(name+'_plans',cases[name],ref)
    er=[];et=[];ep=[];devtr=[]
    for c in cases['external']:
        plans,y=full.unpack(c);r,t,q=audit_case(c['review_id'],c['budget_fraction'],c['N'],c['P'],plans,y);er.extend(r);et.extend(t);ep.append(dict(c,methods=list(full.METHODS)))
    full.match('r19_rows',full.csvrows(er),ref);full.match('r19_traces',et,ref)
    for c in cases['development']:
        plans,y=full.unpack(c);rid,b=c['review_id'],c['budget_fraction'];inc={i:y[i] for i in plans[0]}
        for identity in (False,True):
            for tau in TAUS:
                for pol in POLICIES:
                    z=target(plans,inc,y.__getitem__,identity,tau,pol);devtr.append(dict(review_id=rid,budget=b,objective='identity' if identity else 'count',tau=tau,policy=pol,**z))
    full.match('r18_traces',devtr,ref);print('SOURCE TRAJECTORIES PASS',flush=True)
    primary=verify_primary(cases,lock['primary_reference_cells']);print('PRIMARY PASS',primary,flush=True)
    zbytes=archive(ep,et)
    with zipfile.ZipFile(io.BytesIO(zbytes)) as z:pq=pc.portfolio(z,out)
    assert pq==lock['r25']['external_replay'];print('PACKET PORTFOLIO PASS',pq['endpoints'],flush=True)
    if a.verified_boolean_results:
        assert not (a.download or a.boolean_raw);br=a.verified_boolean_results
    else:
        bo=out/'boolean';cmd=[sys.executable,str(BOOL/'run_boolean.py'),'--out',str(bo)];cmd+=['--raw-dir',str(a.boolean_raw)] if a.boolean_raw else ['--download'];subprocess.run(cmd,check=True);br=bo/'r22/results'
    refs=read(BOOL/'reference/output_lock.json')['r22'];assert all(digest_file(br/n)==h for n,h in refs.items());bq,e=pc.boolean(ResultsDirectory(br),out);assert bq==lock['r25']['boolean_replay'];ex=pc.exhaustive();assert ex==lock['r25']['exhaustive'];bad=pc.malformed(read(out/'examples/aouad_2024_certificate.json'));assert bad==lock['r25']['rejected_invalid_or_mutated_packets']
    assert all(digest_file(out/'examples'/n)==h for n,h in lock['example_files'].items());pc.write(out/'pv_example.json',e);assert digest_file(out/'pv_example.json')==lock['pv_example_sha256'];print('PACKET FULL PASS',bq,ex,bad,flush=True)
    P={(r['review_id'],r['budget_fraction']):r['plans'] for r in cases['development']};E={(r['review_id'],r['budget_fraction']):r['plans'] for r in cases['external']};summary={}
    for cohort,rows,plans in [('development',devtr,P),('external',[r for r in et if r['policy'] in POLICIES],E)]:
        results=[]
        for r in rows:
            rid=r['review_id'];b=r['budget'] if cohort=='development' else r['budget_fraction'];tau=r['tau'] if cohort=='development' else r['tolerance'];expected=(r['stop']['t'],full.METHODS[r['stop']['selected']],r['stop']['R']) if cohort=='development' else (r['screened'],r['selected'],r['certified_regret']);q=policy.run_one(rid,b,plans[rid,b],r['objective']=='identity',tau,r['policy'],r['trace'],expected,False);results.append(q)
            if len(results)%100==0:print('POLICY PROGRESS',cohort,len(results),flush=True)
        summary[cohort]=dict(paths=len(results),exact_ordered_recommendations=sum(r['steps'] for r in results),independent_checkpoint_checks=sum(r['checkpoints'] for r in results),policy_breakdown=dict(collections.Counter(r['policy'] for r in results)));assert summary[cohort]==lock['r26_policy_summary'][cohort];print('POLICY PASS',cohort,summary[cohort],flush=True)
    def open_verified(_inputs,name):
        if name=='127_Keywords_R19_Results_20261204T170317238796Z.zip':return zipfile.ZipFile(io.BytesIO(zbytes))
        assert name=='127_Keywords_R25_PortableDecisionAudit_Tool.zip';b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:
            z.writestr('tool/prepare_input.py',(ROOT/'frozen/legacy_prepare_input.py').read_bytes());z.write(TOOL/'tool/audit_packet.py','tool/audit_packet.py')
        return zipfile.ZipFile(io.BytesIO(b.getvalue()))
    session_tests.ROOT=TOOL;session_tests.open_verified=open_verified;argv=sys.argv;sys.argv=['session_regression','--inputs',str(out),'--out',str(out/'session')]
    try:session_tests.main()
    finally:sys.argv=argv
    sq=read(out/'session/session_QA.json');assert {k:v for k,v in sq.items() if k!='scope'}==lock['r26_session']
    q=dict(status='PASS',source=source,boolean_source='verified local reconstructed result files' if a.verified_boolean_results else ('verified local workbooks' if a.boolean_raw else 'direct publisher acquisition'),primary=primary,r25={'external_replay':pq,'boolean_replay':bq,'exhaustive':ex,'rejected_invalid_or_mutated_packets':bad},r26_policy=summary,r26_session=sq,scope='Previously frozen packet and session conformance, not a new human or retrieval study. Legacy archive-manifest metadata is not reproduced from source-only regenerated inputs. No private examples distributed.')
    write(out/'QA.json',q);print(json.dumps(q,indent=2),flush=True)
if __name__=='__main__':main()
