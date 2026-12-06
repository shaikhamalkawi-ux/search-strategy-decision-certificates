#!/usr/bin/env python3
"""Offline regression tests; fixture does not contain research data."""
import base64,copy,hashlib,io,tempfile,zipfile
from pathlib import Path
from restore_sources import restore
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp);cache=root/'cache';cache.mkdir();payload=b'fixture source';h=hashlib.sha256(payload).hexdigest();(cache/h).write_bytes(payload)
 z=io.BytesIO()
 with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_STORED) as f:f.writestr('source.txt',payload)
 blob=z.getvalue();offset=blob.index(payload);fixture=[dict(id='fixture',url='https://zenodo.org/fixture',bytes=len(payload),sha256=h,publisher_algorithm='sha1',publisher_checksum=hashlib.sha1(payload).hexdigest())];w={'filename':'f.zip','bytes':len(blob),'sha256':hashlib.sha256(blob).hexdigest(),'member_count':1,'parts':[{'literal_b64':base64.b64encode(blob[:offset]).decode()},{'source_id':'fixture'},{'literal_b64':base64.b64encode(blob[offset+len(payload):]).decode()}]};rc={'wrappers':[w],'direct':[],'optional_lineage':[]}
 assert restore(fixture,rc,cache,root/'good')['status']=='PASS';assert (root/'good/f.zip').read_bytes()==blob
 errors=[]
 def expect(name,fn):
  try:fn()
  except (ValueError,FileNotFoundError,FileExistsError):errors.append(name)
  else:raise AssertionError(name)
 expect('existing-output',lambda:restore(fixture,rc,cache,root/'good'))
 bad=copy.deepcopy(rc);bad['wrappers'][0]['sha256']='0'*64;expect('wrong-wrapper-digest',lambda:restore(fixture,bad,cache,root/'badwrapper'))
 (cache/h).write_bytes(b'bad');expect('corrupted-cache',lambda:restore(fixture,rc,cache,root/'corrupted'))
 (cache/h).unlink();expect('missing-cache',lambda:restore(fixture,rc,cache,root/'missing'))
 assert len(errors)==4
 print('PASS positive fixture; rejected',', '.join(errors))
