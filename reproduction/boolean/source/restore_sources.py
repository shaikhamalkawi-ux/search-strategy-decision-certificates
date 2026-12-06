#!/usr/bin/env python3
"""Rebuild frozen raw-input wrappers from verified publisher members, without Drive credentials.
The cache contains files named by SHA-256. No raw bytes are distributed in this kit.
"""
import argparse,base64,hashlib,json,os,shutil,tempfile,urllib.request,urllib.parse,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
ALLOWED={'dataverse.nl','zenodo.org','static-content.springer.com'}
def digest_file(p,alg='sha256'):
 h=hashlib.new(alg)
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def verify(p,r):
 if not p.is_file() or p.stat().st_size!=r['bytes'] or digest_file(p)!=r['sha256']:raise ValueError('Missing or incorrect bytes: '+r['id'])
 if r.get('publisher_algorithm') and digest_file(p,r['publisher_algorithm'])!=r['publisher_checksum']:raise ValueError('Publisher checksum mismatch: '+r['id'])
def fetch(r,cache,network):
 p=cache/r['sha256']
 if p.exists():verify(p,r);return p
 if not network:raise FileNotFoundError('Missing verified cache member: '+r['id']+'; '+r['url'])
 u=urllib.parse.urlparse(r['url'])
 if u.scheme!='https' or u.hostname not in ALLOWED:raise ValueError('Unsupported initial source URL')
 fd,tmp=tempfile.mkstemp(dir=cache,prefix='incoming_');os.close(fd);tmp=Path(tmp)
 try:
  req=urllib.request.Request(r['url'],headers={'User-Agent':'Research reproducibility source restoration (R29)'})
  with urllib.request.urlopen(req,timeout=180) as resp,tmp.open('wb') as f:shutil.copyfileobj(resp,f,1024*1024)
  verify(tmp,r);os.replace(tmp,p)
 finally:tmp.unlink(missing_ok=True)
 return p
def restore(registry,recipes,cache,out,network=False,optional=False):
 lookup={r['id']:r for r in registry};assert len(lookup)==len(registry)
 out.mkdir(parents=True,exist_ok=True);cache.mkdir(parents=True,exist_ok=True)
 result=[];used=set()
 for w in recipes['wrappers']:
  name=w['filename'];assert Path(name).name==name
  target=out/name
  if target.exists():raise FileExistsError(str(target))
  fd,tmp=tempfile.mkstemp(dir=out,prefix='.restore_');os.close(fd);tmp=Path(tmp)
  n=0
  try:
   with tmp.open('wb') as f:
    for part in w['parts']:
     if set(part)=={'literal_b64'}:f.write(base64.b64decode(part['literal_b64'],validate=True))
     elif set(part)=={'source_id'}:
      id=part['source_id'];assert id not in used;used.add(id);p=fetch(lookup[id],cache,network);n+=1
      with p.open('rb') as src:shutil.copyfileobj(src,f,1024*1024)
     else:raise ValueError('Invalid recipe part')
   if n!=w['member_count'] or tmp.stat().st_size!=w['bytes'] or digest_file(tmp)!=w['sha256']:raise ValueError('Wrapper mismatch: '+name)
   with zipfile.ZipFile(tmp) as z:
    if z.testzip() is not None or len(z.infolist())!=n:raise ValueError('ZIP member validation failed: '+name)
   os.replace(tmp,target);result.append({'file':name,'bytes':w['bytes'],'sha256':w['sha256'],'members':n,'status':'PASS'})
  finally:tmp.unlink(missing_ok=True)
 for id in recipes['direct']+(recipes['optional_lineage'] if optional else []):
  r=lookup[id];assert id not in used;used.add(id);name=r['filename'];assert Path(name).name==name;target=out/name
  if target.exists():raise FileExistsError(str(target))
  p=fetch(r,cache,network);shutil.copyfile(p,target);verify(target,r)
  result.append({'file':name,'bytes':r['bytes'],'sha256':r['sha256'],'members':None,'status':'PASS'})
 return {'status':'PASS','network_enabled':network,'wrappers':len(recipes['wrappers']),'source_members':len(used),'outputs':result}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cache',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--download',action='store_true',help='retrieve missing members from registered publisher URLs');p.add_argument('--optional-lineage',action='store_true');a=p.parse_args()
 if a.out.exists() and any(a.out.iterdir()):p.error('--out must be empty or new')
 r=restore(json.loads((ROOT/'source_registry.json').read_text()),json.loads((ROOT/'archive_recipes.json').read_text()),a.cache,a.out,a.download,a.optional_lineage)
 (a.out/'R29_RESTORATION_REPORT.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS',r['wrappers'],'wrappers,',r['source_members'],'source members/direct files')
