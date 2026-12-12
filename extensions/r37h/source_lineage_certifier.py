#!/usr/bin/env python3
"""127 Keywords n — R37H-C4 source-lineage diagnostic (private, supporting only).

Reads immutable R37-H Colab ZIP, verifies its original manifest and published
MDE workbook MD5, and independently parses selected OOXML cell values using
Python stdlib. Never emits full bibliographic corpus or abstracts; never
converts source-author judgments into adjudicated ground truth.
"""
import argparse, collections, csv, hashlib, io, json, re, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

SOURCE_FILE='LLM_MDE_Literature_Review Protocol and Analysis-final.xlsx'
PUBLISHED_MD5='935b460614e5d6a44e966e736a89c838'
NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
DOI_RX=re.compile(r'^10\.\d{4,9}/\S+$')
CELL_RX=re.compile(r'^[A-Z]+')
SPECS={'Scopus':(2,'C','I','E'),'IEEE':(3,'C','I','E'),'ACM':(4,'B','G','I')}

def sha(b):return hashlib.sha256(b).hexdigest()
def clean_title(t):return (t or '').strip().casefold()
def canonical_doi(v):
    s=(v or '').strip().casefold()
    for prefix in ('https://dx.doi.org/','https://doi.org/','http://doi.org/','doi:'):
        if s.startswith(prefix):s=s[len(prefix):];break
    return s if DOI_RX.fullmatch(s) else ''

def parse_sheets(xlsx_bytes, nums=(2,3,4,5,6)):
    out={}
    with zipfile.ZipFile(io.BytesIO(xlsx_bytes)) as z:
        assert z.testzip() is None, 'OOXML CRC error'
        shared=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            root=ET.fromstring(z.read('xl/sharedStrings.xml'))
            shared=[''.join(node.text or '' for node in si.iter(NS+'t')) for si in root.findall(NS+'si')]
        def value(cell):
            v=cell.find(NS+'v')
            if cell.attrib.get('t')=='s' and v is not None:return shared[int(v.text)]
            inline=cell.find(NS+'is')
            if inline is not None:return ''.join(node.text or '' for node in inline.iter(NS+'t'))
            return v.text if v is not None and v.text is not None else ''
        for num in nums:
            rows=[]
            with z.open(f'xl/worksheets/sheet{num}.xml') as file:
                for _, elem in ET.iterparse(file, events=('end',)):
                    if elem.tag != NS+'row':continue
                    row={'sheet_row':int(elem.attrib['r'])}
                    for cell in elem.findall(NS+'c'):
                        addr=cell.attrib.get('r','')
                        matched=CELL_RX.match(addr)
                        if matched:row[matched.group(0)]=value(cell)
                    rows.append(row);elem.clear()
            out[num]=rows
    return out

def lineage(archive):
    archive=Path(archive)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:raise ValueError('Original ZIP CRC mismatch')
        manifest=json.loads(z.read('SHA256SUMS.json'))
        if len(manifest)!=8 or not all(sha(z.read(name))==h for name,h in manifest.items()):
            raise ValueError('Original ZIP 8-member SHA-256 manifest mismatch')
        xlsx=z.read(SOURCE_FILE)
    if hashlib.md5(xlsx).hexdigest()!=PUBLISHED_MD5:raise ValueError('Zenodo workbook MD5 mismatch')
    sheets=parse_sheets(xlsx)
    raw=[]
    for db,(s,tcol,dcol,lcol) in SPECS.items():
        for r in sheets[s]:
            if r['sheet_row']<2:continue
            raw.append({'source':db,'row':r['sheet_row'],'title':clean_title(r.get(tcol,'')),
                        'doi':canonical_doi(r.get(dcol,'')),'decision':r.get(lcol,'').strip(),
                        'raw_doi_present':bool(r.get(dcol,'').strip())})
    first=[r for r in raw if r['decision']=='IC1']
    source_index=collections.defaultdict(list)
    for r in first:source_index[r['title']].append(r)
    second=[{'row':r['sheet_row'],'title':clean_title(r.get('C','')),
             'doi':canonical_doi(r.get('L','')),'raw_doi_present':bool(r.get('L','').strip()),
             'first_code':r.get('E','').strip(),'second_code':r.get('F','').strip(),
             'reason_present':bool(r.get('G','').strip()),'source':r.get('N','').strip(),
             'year':r.get('J','').strip(),'venue':r.get('I','').strip()}
            for r in sheets[5] if r['sheet_row']>=3 and clean_title(r.get('C',''))]
    final=[{'row':r['sheet_row'],'title':clean_title(r.get('B','')),
            'doi':canonical_doi(r.get('G','')),'source':r.get('I','').strip(),
            'year':r.get('E','').strip(),'venue':r.get('D','').strip()}
           for r in sheets[6] if r['sheet_row']>=3 and clean_title(r.get('B',''))]
    stage2_index={r['title']:r for r in second}
    second_inc_index={r['title']:r for r in second if r['second_code']=='IC'}
    final_index={r['title']:r for r in final}
    source_index_all=collections.defaultdict(list)
    for r in raw:source_index_all[r['title']].append(r)
    # These are source-observed title memberships, not bibliographic identity proofs.
    first_duplicates=[(key,rows) for key,rows in source_index.items() if len(rows)>1]
    first_missing=[r for r in first if r['title'] not in stage2_index]
    source_groups=lambda rows: collections.Counter(('+'.join(sorted({a['source'] for a in source_index[r['title']]})),r['source']) for r in rows)
    m2=source_groups(second)
    mf=source_groups(final)
    # For each source title, retain only exact DOI strings from the original IC1 rows.
    valid_raw_doi={title:set(a['doi'] for a in rs if a['doi']) for title,rs in source_index.items()}
    s2_doi_recoverable=[r for r in second if not r['doi'] and len(valid_raw_doi[r['title']])==1]
    doiconflicts=[(title,rs) for title,rs in source_index_all.items() if len({r['doi'] for r in rs if r['doi']})>1]
    stage2_only=[second_inc_index[k] for k in second_inc_index.keys()-final_index.keys()]
    final_only=[final_index[k] for k in final_index.keys()-second_inc_index.keys()]
    concordance=set(second_inc_index)&set(final_index)
    mismatch=[]
    for r in stage2_only:
        mismatch.append({'type':'IC_in_stage2_absent_final','stage2_row':r['row'],'final_row':None,'stage2_code':r['second_code'],'doi':next(iter(valid_raw_doi[r['title']]),''),'reason_present':r['reason_present'],'title':r['title']})
    for r in final_only:
        other=stage2_index.get(r['title'])
        mismatch.append({'type':'final_in_stage2_excluded','stage2_row':other['row'] if other else None,'final_row':r['row'],'stage2_code':other['second_code'] if other else None,'doi':r['doi'],'reason_present':other['reason_present'] if other else None,'title':r['title']})
    tests={
      'source_zip_manifest_8':len(manifest)==8,
      'source_raw_rows_3431':len(raw)==3431,
      'source_database_counts':dict(collections.Counter(r['source'] for r in raw))=={'Scopus':1246,'IEEE':1187,'ACM':998},
      'first_stage_IC1_count_184':len(first)==184,
      'first_stage_distinct_titles_183':len(source_index)==183,
      'one_firststage_duplicate_group':len(first_duplicates)==1 and len(first_duplicates[0][1])==2,
      'duplicated_IC1_same_DOI':len({r['doi'] for r in first_duplicates[0][1]})==1 and bool(first_duplicates[0][1][0]['doi']),
      'two_initial_titles_missing_stage2':len(first_missing)==2 and len({r['title'] for r in first_missing})==2,
      'all_stage2_titles_exist_firststage_IC1':all(r['title'] in source_index for r in second),
      'stage2_distinct_titles_181':len(second)==len(set(r['title'] for r in second))==181,
      'stage_count_arithmetic':len(first)-sum(len(v)-1 for v in source_index.values())-len(first_missing)==len(second),
      'stage2_firststep_IC_field_all':all(r['first_code']=='IC' for r in second),
      'stage2_included_96':len(second_inc_index)==96,
      'stage2_excluded_85':sum(r['second_code']!='IC' for r in second)==85,
      'final_unique_titles_96':len(final)==len(final_index)==96,
      'stage2_final_overlap_95':len(concordance)==95,
      'stage2_final_union_97':len(second_inc_index.keys()|final_index.keys())==97,
      'stage2_final_symmetric_difference_2':len(mismatch)==2 and len(stage2_only)==len(final_only)==1,
      'excluded_in_final_is_EC2':len(final_only)==1 and stage2_index[final_only[0]['title']]['second_code']=='EC2',
      'included_absent_final_reason_present':len(stage2_only)==1 and stage2_only[0]['reason_present'],
      'stage2_doi_fields_valid_130':sum(bool(r['doi']) for r in second)==130,
      'stage2_nonDOI_nonempty_field_44':sum(not r['doi'] and r['raw_doi_present'] for r in second)==44,
      'stage2_missing_source DOI_recoverable_44':len(s2_doi_recoverable)==44,
      'stage2_source_unique_DOI_174':sum(len(valid_raw_doi[r['title']])==1 for r in second)==174,
      'stage2_source_DOI_conflicts_zero':all(len(valid_raw_doi[r['title']])<=1 for r in second),
      'final_valid_DOI_94':sum(bool(r['doi']) for r in final)==94,
      'stage2_ACMonly_labeled_IEEE_15':m2[('ACM','IEEE')]==15,
      'final_ACMonly_IEEE_6':mf[('ACM','IEEE')]==6,
      'final_ACMonly_ACM_1':mf[('ACM','ACM')]==1,
      'all_raw_multiDOI_titles_2':len(doiconflicts)==2,
      'multiDOI_title_groups_all_EC':all(all(r['decision']!='IC1' for r in rs) for _,rs in doiconflicts),
      'raw_casefold_title_dup_excess_259':len(raw)-len(source_index_all)==259,
      's2_sources_bounded_to_raw_sources':all(r['source'] in ('IEEE','Scopus') for r in second),
      'final_titles_from_stage2':all(r['title'] in stage2_index for r in final),
    }
    if not all(tests.values()):raise AssertionError('Unmet source-specific invariants: '+str([k for k,v in tests.items() if not v]))
    def category(d):return {k+' => '+v:n for (k,v),n in sorted(d.items())}
    return {
     'data_asset':'R37H immutable Colab ZIP (private)', 'input_sha256':sha(archive.read_bytes()),
     'mde_md5':hashlib.md5(xlsx).hexdigest(), 'check_count':len(tests),'checks':tests,
     'reconstruction':{'raw_records':len(raw),'first_IC1_occurrences':len(first),'first_IC1_distinct_title_keys':len(source_index),'first_IC1_title_duplicate_excess':len(first)-len(source_index),'first_IC1_missing_stage2_title_keys':len(first_missing),'stage2_record_rows':len(second),'stage2_IC':len(second_inc_index),'stage2_EC':len(second)-len(second_inc_index),'final_rows':len(final),'stage2_IC_final_intersection':len(concordance),'stage2_IC_final_union':len(second_inc_index.keys()|final_index.keys()),'stage2_IC_final_symmetric_difference':len(mismatch),'stable_concordance_fraction_of_each_list':f'{len(concordance)}/96','note':'Counts summarize present cells, not independently adjudicated correctness.'},
     'identity_diagnostic':{'stage2_valid_DOI_cells':sum(bool(r['doi']) for r in second),'stage2_nonDOI_nonempty_cells':sum(not r['doi'] and r['raw_doi_present'] for r in second),'stage2_missing_or_invalid_DOI_fields':sum(not r['doi'] for r in second),'stage2_raw_source_unique_valid_DOI_titlejoin':sum(len(valid_raw_doi[r['title']])==1 for r in second),'stage2_unique_DOI_possible_only_via_raw_same_title':len(s2_doi_recoverable),'stage2_without_source_unique_DOI':sum(not valid_raw_doi[r['title']] for r in second),'final_valid_DOI_cells':sum(bool(r['doi']) for r in final),'two_raw_identical_title_conflicting_DOI_groups_excluded':len(doiconflicts),'warning':'Source-title join is diagnostic; even exact DOI does not independently certify screening decisions or a search-revision universe.'},
     'source_provenance':{'stage2_origin_to_recorded_source':category(m2),'final_origin_to_recorded_source':category(mf),'ACM_only_stage2_recorded_IEEE':m2[('ACM','IEEE')],'ACM_only_final_recorded_IEEE':mf[('ACM','IEEE')],'ACM_only_final_recorded_ACM':mf[('ACM','ACM')], 'note':'Source labels may reflect a convention unknown to this audit; no unapproved correction.'},
     'exceptions':{'stage1_missing_stage2':[{'origin':r['source'],'raw_row':r['row'],'doi':r['doi'],'title':r['title']} for r in first_missing], 'stage2_vs_final':mismatch, 'initial_IC1_duplicate': [{'source':r['source'],'raw_row':r['row'],'doi':r['doi']} for r in first_duplicates[0][1]], 'final_missing_DOI_rows':[r['row'] for r in final if not r['doi']], 'stage2_IEEE_source_ACM_only_raw_rows':[r['row'] for r in second if {v['source'] for v in source_index[r['title']]}=={'ACM'} and r['source']=='IEEE'], 'multiDOI_title_conflict_all_excluded':[{'raw_rows':[{'db':r['source'],'row':r['row'],'doi':r['doi']} for r in rs]} for _,rs in doiconflicts]},
     'data_admission':{'source_integrity':'PASS','stage1_to_stage2_cardinality':'RECONSTRUCTED WITH EXCEPTIONS','source_lineage':'HOLD','final_adjudication':'HOLD','same_universe_retrieval_revision':'HOLD','certificate_efficacy':'NOT RUN'},
     'baseline':'R32 mathematical basis, EP17 manuscript, EP20 public app, EP21 private app — preserved',
     'scope_limit':'Retrospective audit of one independent MDE workbook. No new criterion, weighting, empirical effect, adjudication, DOI correction, source reassignment, usability study, or manuscript modification.'
    }

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('input_zip',type=Path)
    ap.add_argument('--output',type=Path,default=Path('R37H_C4_Receipt.json'))
    ns=ap.parse_args()
    result=lineage(ns.input_zip)
    ns.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('PASS',result['check_count'],'source-specific invariants; output',str(ns.output))
if __name__=='__main__':main()
