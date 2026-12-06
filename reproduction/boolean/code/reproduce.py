#!/usr/bin/env python3
"""R5 exploratory, archived metadata-only replay. No live search or novelty validation."""
from read_source import sheets,rows
from pathlib import Path
from collections import defaultdict,Counter
from itertools import product
import csv,hashlib,json,re,sys,unicodedata,zipfile
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent
OUT=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parent/'results'
OUT.mkdir(parents=True,exist_ok=True)
def write(name,data):
 if not data:return
 with (OUT/name).open('w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
def norm(s):return ' '.join(re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',s or '').casefold()))
def read(name,s):return [(i,r) for i,r in rows(ROOT/name,s) if i>1]
def valid(s):return bool(s and s.strip().casefold() not in {'na','n/a','\\','[no abstract available]'})
def phrase(t):
 # explicitly defined local wildcard semantics; punctuation token boundaries; not proprietary database syntax
 s=unicodedata.normalize('NFKC',t).casefold(); parts=re.findall(r'[^\W_]+(?:[*$])?',s)
 return re.compile(r'(?<!\w)'+r'\s+'.join(re.escape(p[:-1])+('[^\\W_]*' if p[-1]=='*' else '[^\\W_]?') if p[-1] in '*$' else re.escape(p) for p in parts)+r'(?!\w)')
def termsets(records,terms):
 pats={t:phrase(t) for t in terms};return {t:{k for k,(a,b) in records.items() if p.search(a) or p.search(b)} for t,p in pats.items()}
def union(ts,sets):return set().union(*(sets[t] for t in ts))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
report=json.loads(next(ROOT.glob('127_Keywords_Acquisition_*.json')).read_text())
checks=[]
for x in report['files']:
 p=ROOT/x['name']; assert p.stat().st_size==x['bytes']; assert sha(p)==x['sha256']; assert hashlib.md5(p.read_bytes()).hexdigest()==x['md5']; assert zipfile.ZipFile(p).testzip() is None
 if x['expected_md5']:assert x['expected_md5']==x['md5']
 checks.append({'file':x['name'],'bytes':x['bytes'],'sha256':x['sha256'],'md5':x['md5'],'official_md5_in_report':x['expected_md5'] or '', 'status':'PASS'})
write('input_integrity.csv',checks)
p='13750_2023_318_MOESM2_ESM.xlsx';q='13750_2023_318_MOESM4_ESM.xlsx'
raw=read(p,'Citation screening'); keep={r['A']:r for _,r in raw if r['N'].casefold()=='no'}; inc={r['A']:r for _,r in read(q,'Included articles')}; mapped=read(q,'Map database'); rev=read(q,'Review database')
obs=[r for _,r in mapped if valid(r.get('C'))]; mids={r['A'] for _,r in mapped}; rev_ids={r['A'] for _,r in rev}; P=set(inc); assert len(raw)==11980 and len(keep)==8121 and len(P)==158 and P=={r['A'] for _,r in raw if r['AK']=='Yes'} and P<=keep.keys(); assert len(mids)==97 and len(rev_ids)==61 and mids|rev_ids==P and not mids&rev_ids; assert len(obs)==len({r['C'] for r in obs})==434 and len({r['B'] for r in obs})==137
cat=defaultdict(set);ocat=defaultdict(list)
for r in obs:
 for facet,label in [('taxon',r['AN']),('outcome',r['AZ']),('taxon_outcome',r['AN']+' | '+r['AZ'])]:
  if valid(label):cat[(facet,label)].add(r['A']);ocat[(facet,label)].append(r)
for k,r in inc.items():cat[('document_type',r['P'])].add(k)
# Terms directly extracted from the archived WoS source string; local semantics only.
query=next(r['D'] for i,r in rows(ROOT/p,'Search results') if r.get('C')=='WOSCC')
blocks=re.search(r'TS = \(\((.*?)\) AND \((.*?)\)\)',query).groups();exp,out=[tuple(x.strip(' “”)') for x in b.split(' OR ')) for b in blocks]
assert len(exp)==14 and len(out)==25,(exp,out)
records={k:(norm(r['D']),norm(r.get('L','')) if valid(r.get('L')) else '') for k,r in keep.items()}
sets=termsets(records,exp+out); allq=union(exp,sets)&union(out,sets)
plans={'full_source_terms':allq,'photovoltaic_AND_biodiversity':sets['photovoltaic$']&sets['biodiversity'],'only_photovoltaic_exposure':sets['photovoltaic$']&union(out,sets),'only_biodiversity_outcome':union(exp,sets)&sets['biodiversity']}
for t in exp:plans['omit_exposure:'+t]=union([x for x in exp if x!=t],sets)&union(out,sets)
for t in out:plans['omit_outcome:'+t]=union(exp,sets)&union([x for x in out if x!=t],sets)
# no inference from source absence; an empty category is a known counterexample inside the archive only.
def metrics(plans,ref,cats,baseline=None,all_records=None):
 s=[];c=[];w=[]
 for name,h in plans.items():
  hit=h&ref; z=0; zcmp=0
  for (facet,label),ids in sorted(cats.items()):
   n=len(ids);a=len(h&ids);zero=a==0; lost=(baseline is not None and zero and bool(baseline&ids));z+=zero;zcmp+=lost
   c.append({'query':name,'facet':facet,'category':label,'reference_members':n,'retrieved_members':a,'relative_recall':a/n,'observed_zero':int(zero),'zero_after_baseline_nonzero':int(lost)})
   if zero:
    for k in sorted(ids):w.append({'query':name,'facet':facet,'category':label,'missed_id':k})
  s.append({'query':name,'candidate_records':len(h&all_records) if all_records is not None else len(h),'known_reference_hits':len(hit),'reference_n':len(ref),'relative_recall':len(hit)/len(ref),'positive_categories':len(cats),'zero_categories':z,'new_zero_vs_full':zcmp})
 return s,c,w
pv_s,pv_c,pv_w=metrics(plans,P,cat,allq)
write('pv_query_summary.csv',pv_s);write('pv_category_results.csv',pv_c);write('pv_zero_witnesses.csv',pv_w)
write('pv_query_terms.csv',[{'block':b,'term':t,'matching_archived_records':len(sets[t])} for b,terms in [('exposure',exp),('outcome',out)] for t in terms])
write('pv_reference_crosswalk.csv',[{'article_id':k,'screening_source':keep[k]['B'],'title':r['D'],'doi':r.get('K',''),'document_content':r['P'],'coded_observations':sum(o['A']==k for o in obs),'full_replay_hit':int(k in allq)} for k,r in sorted(inc.items())])
# Historical retained source assignment, not unique source attribution. Report as observed source labels only.
route={s:{k for k,r in keep.items() if r['B']==s} for s in sorted({r['B'] for r in keep.values()})}
rs,rc,rw=metrics({**route,**{'without_retained_'+s:set(keep)-h for s,h in route.items()}},P,cat,set(keep))
write('pv_retained_source_summary.csv',rs);write('pv_retained_source_categories.csv',rc)
# BDD workbook-vintage pilot: 148 database rows and 19 snowball rows; paper 147+19. No paper-level parity.
a=read('ALL_citations.xlsx','Sheet1'); db=read('Included_set_of_papers.xlsx','final_data_from_database_search'); sn=read('Snowballing_results.xlsx','Sheet1'); assert (len(a),len(db),len(sn))==(601,148,19)
A={str(i):(norm(r['B']),norm(r.get('C','')) if valid(r.get('C')) else '') for i,r in a}; titleidx=defaultdict(list)
for i,r in a:titleidx[norm(r['B'])].append(str(i))
B={}; bc=defaultdict(set); bref=[];bmatch=[]
for stage,items,tcol,acol,ecol in [('database',db,'D','C','L'),('snowball',sn,'A','B','J')]:
 for i,r in items:
  k=stage+':'+str(i);title=r[tcol]; B[k]=(norm(title),norm(r.get(acol,'')) if valid(r.get(acol)) else '')
  # common evaluation labels only; case/whitespace normalization, split comma lists. No theme harmonization across stages.
  for lab in re.split(r',|\n',r.get(ecol,'')):
   if lab.strip():bc[('evaluation_method',norm(lab))].add(k)
  bref.append({'id':k,'stage':stage,'source_row':i,'title':title,'evaluation_raw':r.get(ecol,''),'exact_normalized_title_candidate_rows':'|'.join(titleidx.get(norm(title),[]))})
write('bdd_reference_crosswalk.csv',bref)
assert len({v[0] for v in B.values()})==167
bt=('Behaviour Driven Development','Behavior Driven Development','Behavioural software development','Given when then');bst=termsets(B,bt); ast=termsets(A,bt); bfull=union(bt,bst)
bplans={'full_published_terms':bfull,**{'only:'+t:bst[t] for t in bt},'both_spellings':union(bt[:2],bst),**{'omit:'+t:union([x for x in bt if x!=t],bst) for t in bt}}
aplans={'full_published_terms':union(bt,ast),**{'only:'+t:ast[t] for t in bt},'both_spellings':union(bt[:2],ast),**{'omit:'+t:union([x for x in bt if x!=t],ast) for t in bt}}
bs,bb,bw=metrics(bplans,set(B),bc,bfull)
for s in bs:
 h=bplans[s['query']];s['candidate_records']=len(aplans[s['query']]);s['candidate_unit']='raw archived ALL_citations rows; may repeat';s['database_hits']=sum(k.startswith('database:') for k in h);s['snowball_hits']=sum(k.startswith('snowball:') for k in h)
write('bdd_query_summary.csv',bs);write('bdd_category_results.csv',bb);write('bdd_zero_witnesses.csv',bw)
# Verify set arithmetic independently by per-reference membership counting.
for plans0,ref0,cats0,ss0,cc0 in [(plans,P,cat,pv_s,pv_c),(bplans,set(B),bc,bs,bb)]:
 for s in ss0:assert s['known_reference_hits']==sum(k in plans0[s['query']] for k in ref0)
 for c in cc0:assert c['retrieved_members']==sum(k in plans0[c['query']] for k in cats0[(c['facet'],c['category'])]);assert 0<=c['retrieved_members']<=c['reference_members']
summary={'pv':{'raw_rows':len(raw),'source_retained_unique':len(keep),'included_articles':len(P),'mapped_articles':len(mids),'review_articles':len(rev_ids),'observations':len(obs),'studies':len({r['B'] for r in obs}),'positive_categories':len(cat),'positive_cells':sum(f=='taxon_outcome' for f,c in cat),'no_abstract':sum(not valid(r.get('L')) for r in keep.values()),'query_variants':len(plans),'category_checks':len(pv_c)},'bdd':{'raw_candidate_rows':len(a),'distinct_normalized_candidate_titles':len(titleidx),'database_reference_rows':len(db),'snowball_reference_rows':len(sn),'distinct_reference_titles':len(B),'database_reference_title_matches':sum(bool(x['exact_normalized_title_candidate_rows']) for x in bref if x['stage']=='database'),'snowball_title_matches':sum(bool(x['exact_normalized_title_candidate_rows']) for x in bref if x['stage']=='snowball'),'paper_total':166,'paper_parity':'HOLD','query_variants':len(bplans),'evaluation_categories':len(bc),'category_checks':len(bb)},'status':'exploratory archived lexical replay; not live query validation, not held-out performance'}
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2));print('PV',pv_s[:4]);print('BDD',bs)
# Pair equal-known-recall query variants, preserving all facet-specific losses.
from itertools import combinations
pairs=[]
for a,b in combinations(pv_s,2):
 if a['known_reference_hits']!=b['known_reference_hits']:continue
 ha,hb=plans[a['query']],plans[b['query']]
 za={x for x,v in cat.items() if not ha&v};zb={x for x,v in cat.items() if not hb&v}
 if za!=zb:
  pairs.append({'query_a':a['query'],'query_b':b['query'],'equal_hits':a['known_reference_hits'],'ref_n':158,'candidate_a':a['candidate_records'],'candidate_b':b['candidate_records'],'zero_only_a':' ; '.join(f'{f}:{c}' for f,c in sorted(za-zb)),'zero_only_b':' ; '.join(f'{f}:{c}' for f,c in sorted(zb-za))})
write('pv_equal_recall_different_zeros.csv',pairs)
# Example is selected AFTER exploratory evaluation, not an independent confirmatory outcome.
a='omit_exposure:solar power';b='omit_outcome:biodiversity';target=('taxon_outcome','Aves | Behaviour');T=cat[target];ha,hb=plans[a],plans[b]; assert len(ha&P)==len(hb&P)==106 and not ha&T and len(hb&T)==1
witness=sorted(hb&T); certificate={'scope':'archived PV citation screening, author-retained records, local title/abstract match only','reference_category':target,'reference_n':len(T),'reference_article_ids':sorted(T),'query_a':a,'query_b':b,'global_hits_a':len(ha&P),'global_hits_b':len(hb&P),'candidate_count_a':len(ha),'candidate_count_b':len(hb),'category_hits_a':len(ha&T),'category_hits_b':len(hb&T),'counterexample_article_ids':witness,'witness_dois':[inc[k].get('K','') for k in witness],'action':'Do not infer absence of bird-behaviour evidence from query A; inspect the source-coded witness returned by query B.','claim':'Finite archive counterexample only. Category membership is original map coding, not new critical appraisal.'}
(OUT/'pv_example_decision_certificate.json').write_text(json.dumps(certificate,indent=2)+'\n');print('equal-recall discordant pairs',len(pairs));print('certificate',certificate)
