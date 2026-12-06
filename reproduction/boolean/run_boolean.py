#!/usr/bin/env python3
"""Replay locked R22 Boolean/category audit from five original workbooks.
Use --download for direct publisher acquisition or --raw-dir for an existing exact copy.
Outputs include record-level material; keep working directory private.
"""
from pathlib import Path
import argparse,json,os,shutil,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'source'))
from restore_sources import fetch,verify,digest_file

def require(condition,msg):
    if not condition: raise RuntimeError(msg)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--raw-dir',type=Path);g.add_argument('--download',action='store_true')
    a=p.parse_args();require(not sys.flags.optimize,'Run with assertions enabled');out=a.out.resolve()
    require(not out.exists(),'Output directory must be new');out.mkdir(parents=True)
    registry=json.loads((ROOT/'source/source_registry.json').read_text());receipt=json.loads((ROOT/'source/acquisition_lock.json').read_text());ref=json.loads((ROOT/'reference/output_lock.json').read_text())
    raw=out/'raw';raw.mkdir();cache=out/'cache';cache.mkdir()
    require(len(registry)==len(receipt['files'])==5,'Expected five frozen files')
    for r in registry:
        name=r['filename'];require(Path(name).name==name,'Invalid filename')
        src=fetch(r,cache,True) if a.download else a.raw_dir.resolve()/name
        verify(src,r);shutil.copyfile(src,raw/name);verify(raw/name,r)
        rec=next(x for x in receipt['files'] if x['name']==name)
        require(digest_file(raw/name,'md5')==rec['md5'] and digest_file(raw/name)==rec['sha256'],'Acquisition lock mismatch: '+name)
        with zipfile.ZipFile(raw/name) as z:require(z.testzip() is None,'Corrupt XLSX: '+name)
        print('SOURCE PASS',name,flush=True)
    (raw/'127_Keywords_Acquisition_20261203T064512852197Z.json').write_text(json.dumps(receipt,indent=2)+'\n')
    stages={s:out/s for s in ('r6','r7b','r22')}
    for stage,d in stages.items():d.mkdir();(d/'results').mkdir()
    def copy_code(stage,names):
        for name in names:shutil.copyfile(ROOT/'code'/name,stages[stage]/name)
    def run(stage,*args):
        print('EXEC',stage,*map(str,args),flush=True)
        subprocess.run([sys.executable,*map(str,args)],cwd=stages[stage],check=True,env={**os.environ,'PYTHONHASHSEED':'0'})
    checks={}
    def match(stage):
        d=stages[stage]/'results'
        checks[stage]={f:(d/f).is_file() and digest_file(d/f)==h for f,h in ref[stage].items()}
        if not all(checks[stage].values()):
            print('MISMATCH',stage,[f for f,ok in checks[stage].items() if not ok],flush=True)
            raise RuntimeError('Frozen output parity failed: '+stage)
        print('OUTPUT PASS',stage,len(checks[stage]),flush=True)
    copy_code('r6',['read_source.py','reproduce.py','run_r6.py','run_bdd_transfer.py'])
    run('r6','run_r6.py',raw,stages['r6']/'results');run('r6','run_bdd_transfer.py',raw,stages['r6']/'results');match('r6')
    copy_code('r7b',['read_source.py','reproduce.py','run_r7.py'])
    for f in ('paired_target_tests.csv','bdd_transfer_paired.csv'):shutil.copyfile(stages['r6']/'results'/f,stages['r7b']/f)
    run('r7b','run_r7.py',raw,stages['r7b']/'results','--matched');match('r7b')
    (stages['r7b']/'results').rename(stages['r7b']/'results_matched')
    copy_code('r22',['read_source.py','reproduce.py','run_r22.py','verify_r22.py'])
    run('r22','run_r22.py','--raw',raw,'--r6',stages['r6'],'--r7',stages['r7b'],'--out',stages['r22']/'results')
    run('r22','verify_r22.py','--raw',raw,'--out',stages['r22']/'results');match('r22')
    qa={'status':'PASS','source_mode':'direct publisher download' if a.download else 'exact existing workbooks','python':sys.version.split()[0],'source_files':5,'output_hash_checks':checks,'production':json.loads((stages['r22']/'results/QA.json').read_text()),'independent':json.loads((stages['r22']/'results/independent_QA.json').read_text())}
    (out/'boolean_replay_parity.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2),flush=True)
if __name__=='__main__':main()
