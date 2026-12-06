from zipfile import ZipFile
import xml.etree.ElementTree as E
from pathlib import Path
import re,posixpath
M='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
def sheets(p):
 with ZipFile(p) as z:
  rel={x.get('Id'):x.get('Target') for x in E.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
  return {x.get('name'):(rel[x.get(R+'id')].lstrip('/') if rel[x.get(R+'id')].startswith('/') else posixpath.normpath('xl/'+rel[x.get(R+'id')])) for x in E.fromstring(z.read('xl/workbook.xml')).find(M+'sheets')}
def rows(p,sheet):
 path=sheets(p)[sheet]
 with ZipFile(p) as z:
  ss=[]
  if 'xl/sharedStrings.xml' in z.namelist():
   ss=[''.join(t.text or '' for t in si.iter(M+'t')) for si in E.fromstring(z.read('xl/sharedStrings.xml'))]
  with z.open(path) as f:
   for event,e in E.iterparse(f,events=('end',)):
    if e.tag!=M+'row':continue
    row={}
    for c in e.findall(M+'c'):
     ref=c.get('r');col=re.match(r'[A-Z]+',ref)[0]; v=c.find(M+'v'); t=c.get('t'); val=v.text if v is not None else ''
     if t=='s' and val: val=ss[int(val)]
     elif t=='inlineStr': val=''.join(x.text or '' for x in c.iter(M+'t'))
     if val!='' and val is not None: row[col]=val
    if row:yield int(e.get('r')),row
    e.clear()
if __name__=='__main__':
 import sys,itertools
 for p in sorted(Path(sys.argv[1]).glob('*.xlsx')):
  print('\nFILE',p.name)
  for s in sheets(p):
   print('SHEET',s)
   for i,r in itertools.islice(rows(p,s),4 if 'readme' not in s.lower().replace(' ','') else 15):print(i,{k:str(v)[:210] for k,v in r.items()})
