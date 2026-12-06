#!/usr/bin/env python3
"""Verify exact curated inventory and screen for disallowed payload classes."""
from pathlib import Path
import hashlib,json,re,urllib.parse
if not __debug__:raise RuntimeError('Run without -O')
ROOT=Path(__file__).resolve().parent
m=json.loads((ROOT/'SHA256SUMS.json').read_text())
files={p.relative_to(ROOT).as_posix():p for p in ROOT.rglob('*') if p.is_file() and p!=ROOT/'SHA256SUMS.json' and '__pycache__' not in p.parts}
assert set(files)==set(m),'Unexpected/missing file(s)'
assert all(not p.is_symlink() for p in ROOT.rglob('*')),'Symlink not permitted'
allow={'.md','.txt','.py','.csv','.json'}
# Scope: obvious raw payloads, private locators and literal OpenAlex work IDs; not a legal guarantee.
for n,p in files.items():
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==m[n],n;assert p.suffix in allow,n;t=b.decode('utf-8-sig')
 # Do not match the scanner's own expression or prose discussing forbidden locator syntax.
 if n!='verify_kit.py':
  assert not re.search(r'drive\.google\.com|docs\.google\.com|colab\.research\.google\.com|/mnt/data/|/content/|oaiusercontent\.com|[?&]sig=',t,re.I),n
  assert not re.search(r'\bW[0-9]{5,}\b',t),n
reg=json.loads((ROOT/'source_kit/source_registry.json').read_text());assert len(reg)==185
assert all(urllib.parse.urlparse(r['url']).scheme=='https' and urllib.parse.urlparse(r['url']).hostname in {'dataverse.nl','zenodo.org','static-content.springer.com'} for r in reg)
print(f'PASS {len(m)}/{len(m)} files, text-only allowlist, public-source locators and identifier scan')
