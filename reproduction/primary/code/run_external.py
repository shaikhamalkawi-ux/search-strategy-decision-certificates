# Curated frozen functions, extracted from R19 source. See reference/code_lineage.json.
import csv,io,json,re,zipfile
from frozen_four import norm_id,iter_works,abstract_text,tokens
def parse_review(bundle,old_ids):
    with zipfile.ZipFile(bundle) as z:
        assert z.testzip() is None
        raw=z.read('labels.csv').decode('utf-8-sig'); reader=csv.DictReader(io.StringIO(raw));cols=reader.fieldnames
        assert cols and 'openalex_id' in cols and 'label_included' in cols, f'unsupported label columns {cols}'
        labs={};unknown=bad=dup=0
        for r in reader:
            i=norm_id(r['openalex_id']);v=r['label_included'].strip()
            if not i:bad+=1;continue
            if v not in ('0','1','0.0','1.0'):unknown+=1;continue
            v=int(float(v))
            if i in labs:dup+=1;assert labs[i]==v,'conflicting label'
            labs[i]=v
        pub=json.loads(z.read('metadata_publication.json'));title=pub.get('title') or pub.get('display_name');assert isinstance(title,str) and tokens(title)
        wn=sorted(n for n in z.namelist() if re.fullmatch(r'works(?:_\d+)?\.zip',n));assert wn,'no supported works ZIP'
        data={};workdup=0;workcount=0
        for n in wn:
            for w in iter_works(z,n):
                workcount+=1;i=norm_id(w.get('id',''))
                if i not in labs:continue
                t=w.get('title') or w.get('display_name') or '';a=abstract_text(w);assert isinstance(t,str) and isinstance(a,str)
                v=(t,a,labs[i])
                if i in data:workdup+=1;assert data[i]==v,'conflicting work'
                data[i]=v
        joined=len(data);unmatched=set(labs)-data.keys();unmatched_p=sum(labs[i] for i in unmatched)
        empty={i for i,v in data.items() if not (v[0].strip() or v[1].strip())};empty_p=sum(data[i][2] for i in empty)
        overlap=set(data)&old_ids;overlap_p=sum(data[i][2] for i in overlap)
        data={i:v for i,v in data.items() if i not in empty and i not in old_ids}
        diag=dict(binary_ids=len(labs),binary_positive=sum(labs.values()),unknown_labels=unknown,invalid_ids=bad,duplicate_labels=dup,works_seen=workcount,duplicate_works=workdup,joined=joined,unmatched_labels=len(unmatched),unmatched_positives=unmatched_p,empty_text=len(empty),empty_positives=empty_p,prior_id_overlap=len(overlap),prior_positive_overlap=overlap_p,old_id_removed_nonempty=len(overlap-empty),N=len(data),P=sum(v[2] for v in data.values()),nonempty_abstract=sum(bool(v[1].strip()) for v in data.values()))
        assert not (set(data)&old_ids)
        return data,title,diag
