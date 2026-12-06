"""Small fail-closed tests of the original source verifier and new run precondition."""
from pathlib import Path
import hashlib, tempfile, subprocess, sys, json
sys.path.insert(0,str(Path(__file__).resolve().parent/'source'))
from restore_sources import verify
with tempfile.TemporaryDirectory() as d:
    d=Path(d); p=d/'source'; p.write_bytes(b'correct test bytes')
    r={'id':'fixture','bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'publisher_algorithm':'md5','publisher_checksum':hashlib.md5(p.read_bytes()).hexdigest()}
    verify(p,r)
    for name, path, rec in [('missing',d/'missing',r),('wrong length',p,{**r,'bytes':r['bytes']+1}),('wrong SHA',p,{**r,'sha256':'0'*64}),('wrong publisher MD5',p,{**r,'publisher_checksum':'0'*32})]:
        try:verify(path,rec)
        except ValueError:pass
        else:raise AssertionError('Accepted '+name)
    s=subprocess.run([sys.executable,str(Path(__file__).with_name('run_boolean.py')),'--raw-dir',str(d),'--out',str(d)],capture_output=True,text=True)
    assert s.returncode!=0 and 'Output directory must be new' in s.stderr
print(json.dumps({'status':'PASS','valid_source':1,'rejected_invalid_sources':4,'rejected_existing_output':1},indent=2))
