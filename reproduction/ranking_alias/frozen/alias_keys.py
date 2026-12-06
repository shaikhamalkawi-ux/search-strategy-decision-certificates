# Frozen R19/R20 identifier functions; original AST preserved.
import csv,io,re

def doi(s):
    return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',str(s or '').strip().lower()).strip()

def labels(z,n):return csv.DictReader(io.StringIO(z.read(n).decode('utf-8-sig')))

def dkey(x):
    d=doi(x);return d if re.fullmatch(r'10\.\d{4,9}/\S+',d) else ''

def pkey(x):
    m=re.fullmatch(r'(?:https?://pubmed\.ncbi\.nlm\.nih\.gov/)?(\d+)/?',str(x or '').strip(),re.I);return m[1] if m else ''
