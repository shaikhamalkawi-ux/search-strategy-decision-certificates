#!/usr/bin/env python3
"""Verify exact file membership and SHA-256 for an extracted R29 distribution."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/'SHA256SUMS.json').read_text())
actual={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file() and p.name!='SHA256SUMS.json' and '__pycache__' not in p.parts}
assert actual==set(manifest),'Unexpected or missing files; verify an unmodified fresh extraction'
for n,v in manifest.items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==v,n
print(f'PASS {len(manifest)}/{len(manifest)} files')
