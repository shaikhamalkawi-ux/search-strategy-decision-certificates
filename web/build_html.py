#!/usr/bin/env python3
"""Deterministically inline the unchanged core into both standalone HTML entry points."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
template=(root/'web/ui.html').read_text(encoding='utf-8')
core=(root/'web/core.js').read_text(encoding='utf-8')
assert template.count('/* CORE_INSERT */')==1
result=template.replace('/* CORE_INSERT */',core).encode('utf-8')
for p in ('index.html','docs/index.html'):(root/p).write_bytes(result)
assert (root/'index.html').read_bytes()==(root/'docs/index.html').read_bytes()
