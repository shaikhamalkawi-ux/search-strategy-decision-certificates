#!/usr/bin/env python3
"""Reconstruct R31's fixed CLEF pools and historical identity gate from pinned sources.
No raw records or projections are distributed. A missing/mismatched source fails closed.
"""
from pathlib import Path
import csv, hashlib, io, json, re, sys, unicodedata, urllib.parse, urllib.request, collections, tempfile, os
P=Path(__file__).resolve().parent
SOURCE=P.parent/'primary'/'source_kit'
sys.path.insert(0,str(SOURCE))
from restore_sources import fetch as fetch_publisher
REF='dbc13d02bb3e2f8ebc90e62ff47f5eb591e5ca20'
BASE='https://raw.githubusercontent.com/CLEF-TAR/tar/'+REF+'/'
DOMAINS=('DTA','Intervention')
METHODS={'DTA':('baseline','Chi-Squared','Log_Likelihood','Odds_Ratio'),'Intervention':('baseline','Chi_Squared','Log_likelihood','Odds_Ratio')}

def require(condition,message):
    if not condition:raise ValueError(message)
def sha(b):return hashlib.sha256(b).hexdigest()
def git_blob_sha(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def id_digest(ids):return sha(('\n'.join(map(str,sorted(ids)))+'\n').encode())
def digest_projection(ids,labels,rankings):return sha((','.join(map(str,ids))+'\n'+''.join(map(str,labels))+'\n'+'\n'.join(','.join(map(str,a)) for a in rankings)).encode())
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKC',str(s or '')).casefold() if c.isalnum())
def pmid(x):
    m=re.fullmatch(r'(?:https?://(?:www\.)?pubmed\.ncbi\.nlm\.nih\.gov/|https?://(?:www\.)?ncbi\.nlm\.nih\.gov/pubmed/)?(\d+)/?',str(x or '').strip(),flags=re.I)
    return int(m.group(1)) if m else None
def doi(s):return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',str(s or '').strip().lower()).strip()
def verified_blob(row,cache,network=False):
    key=row['git_sha'];size=int(row['bytes']);require(re.fullmatch('[0-9a-f]{40}',key) and size>0,'Invalid source registry entry')
    cache.mkdir(parents=True,exist_ok=True);p=cache/key
    if p.exists():b=p.read_bytes()
    elif network:
        path=row['path'];require(path.startswith('2019-TAR/') and '..' not in Path(path).parts,'Unexpected source path')
        req=urllib.request.Request(BASE+urllib.parse.quote(path,safe='/'),headers={'User-Agent':'R31 reproducibility source adapter'})
        with urllib.request.urlopen(req,timeout=120) as resp:
            b=resp.read(size+1)
    else:raise FileNotFoundError('Missing CLEF Git blob '+key+' ('+row['path']+')')
    require(len(b)==size and git_blob_sha(b)==key,'CLEF blob mismatch: '+row['path'])
    if not p.exists():
        fd,tmp=tempfile.mkstemp(dir=cache,prefix='verified_');os.close(fd);tmp=Path(tmp)
        try:tmp.write_bytes(b);os.replace(tmp,p)
        finally:tmp.unlink(missing_ok=True)
    return b.decode('utf-8-sig',errors='strict')

def parse_topic(text,topic):
    m=re.search(r'^Topic:\s*([^\r\n]+)',text,flags=re.M);t=re.search(r'^Title:[ \t]*([^\r\n]+)',text,flags=re.M);p=re.search(r'^Pids:[ \t]*\r?\n',text,flags=re.M)
    require(m is not None and m.group(1).strip()==topic and t is not None and p is not None,'Invalid topic header: '+topic)
    tokens=text[p.end():].split();require(tokens and all(re.fullmatch('[0-9]+',x) for x in tokens),'Invalid PIDs: '+topic)
    ids=list(map(int,tokens));require(all(i>0 for i in ids),'Nonpositive PID: '+topic)
    return t.group(1).strip(),ids

def parse_qrels(text,expected):
    pools={t:{} for t in expected}
    for line in text.splitlines():
        if not line.strip():continue
        v=line.split();require(len(v)==4 and v[0] in pools and v[1]=='0' and v[2].isdigit() and v[3] in ('0','1'),'Invalid binary content qrel row')
        t,_,i,y=v;i=int(i);require(i>0 and i not in pools[t],'Duplicate/nonpositive qrel ID: '+t);pools[t][i]=int(y)
    require(all(pools.values()),'Empty qrel topic');return pools

def parse_ranks(text,expected):
    rows={t:{} for t in expected};seen={t:set() for t in expected}
    for line in text.splitlines():
        if not line.strip():continue
        v=line.split();require(len(v)==6 and v[0] in rows and v[2].isdigit() and v[3].isdigit(),'Invalid ranking row')
        t=v[0];i=int(v[2]);rank=int(v[3]);require(i>0 and rank>0 and rank not in rows[t] and i not in seen[t],'Duplicate/nonpositive rank or ID: '+t);rows[t][rank]=i;seen[t].add(i)
    for t,r in rows.items():require(r and set(r)==set(range(1,len(r)+1)),'Missing rank position: '+t)
    return {t:[r[i] for i in sorted(r)] for t,r in rows.items()}

def make_case(topic,domain,title,source_ids,qrels,ranks,expected):
    ids=sorted(set(source_ids)&qrels.keys()&set.intersection(*map(set,ranks)))
    complete=len(ids)==len(set(source_ids))==len(qrels) and all(len(r)==len(ids) for r in ranks)
    require(complete,'Full-coverage lock not met: '+topic)
    labels=[qrels[i] for i in ids];rankings=[[i for i in r if i in set(ids)] for r in ranks] if not complete else ranks
    meta={'topic':topic,'domain':domain,'title':title,'source_rows':len(source_ids),'source_unique':len(set(source_ids)),'qrel_unique':len(qrels),'qrel_positive':sum(qrels.values()),'rank_rows':list(map(len,ranks)),'full_coverage':complete,'common_count':len(ids),'common_positive':sum(labels)}
    dig=digest_projection(ids,labels,rankings)
    require(dig==expected['projection_sha256'] and len(ids)==expected['records'] and sum(labels)==expected['included'],'Canonical source projection mismatch: '+topic)
    return {'meta':meta,'ids':ids,'y':labels,'rankings':rankings,'projection_digest':dig}

def build_clef(cache,network,lock):
    rows=list(csv.DictReader((P/'source_registry.csv').open(encoding='utf-8',newline='')));require(len(rows)==38 and len({r['path'] for r in rows})==38,'Expected 38 registered sources');registry={r['path']:r for r in rows}
    def read(path):return verified_blob(registry[path],cache,network)
    cases={};source=[]
    for domain in DOMAINS:
        topics=sorted(t for t,r in lock['topics'].items() if r['domain']==domain);prefix='2019-TAR/Task2/Testing/'+domain;rp='2019-TAR/participant-runs/Runs/University of Sheffield/'+domain+'/'+domain+'_sheffield-';qrels=parse_qrels(read(prefix+'/qrels/full.test.'+domain.lower()+'.content.2019.qrels'),topics);ranksets=[parse_ranks(read(rp+m),topics) for m in METHODS[domain]]
        for t in topics:
            title,ids=parse_topic(read(prefix+'/topics/'+t),t);cases[t]=make_case(t,domain,title,ids,qrels[t],[r[t] for r in ranksets],lock['topics'][t])
    require(set(cases)==set(lock['topics']),'Incomplete topic coverage');source=[{'path':r['path'],'bytes':int(r['bytes']),'git_sha':r['git_sha']} for r in rows];require(sum(r['bytes'] for r in source)==lock['source_bytes'],'Source size lock mismatch')
    return cases,source

def prior_gate(cache,network,lock):
    registry=json.loads((SOURCE/'source_registry.json').read_text());recipes=json.loads((SOURCE/'archive_recipes.json').read_text());lookup={r['id']:r for r in registry};require(len(lookup)==len(registry),'Duplicate publisher source ID');cache.mkdir(parents=True,exist_ok=True)
    # The original R19 registry traversed the 3 development wrappers and members in this order.
    dev=[];external=[];allids=set();counts=collections.Counter();acquired=set()
    def get(r):
        p=fetch_publisher(r,cache,network);acquired.add(r['id']);return p.read_bytes()
    for w in sorted(recipes['wrappers'],key=lambda r:r['filename']):
        isdev=w['filename'].startswith('R9B_SYNERGY_verified_part');isexternal=w['filename'].endswith('original_verified.zip');require(isdev or isexternal,'Unregistered prior wrapper');
        for part in w['parts']:
            if 'source_id' not in part:continue
            r=lookup[part['source_id']];name=r['filename']
            if name.endswith('metadata_publication.json'):
                m=json.loads(get(r));key=name.split('/')[-2] if isdev else w['filename'].removesuffix('_original_verified.zip')
                if isdev:dev.append({'source':'SYNERGY_v1','key':key,'doi':doi(m.get('doi')),'title':m.get('title') or m.get('display_name'),'year':m.get('publication_year')})
                else:external.append({'source':'SYNERGYplus_v3_R19','key':key,'doi':m.get('doi'),'title':m.get('title') or m.get('display_name')})
            elif name.endswith('labels.csv'):
                data=list(csv.DictReader(io.StringIO(get(r).decode('utf-8-sig'))));require(data and 'pmid' in data[0],'Missing PMID label field');counts['label_tables']+=1;counts['label_rows']+=len(data)
                for row in data:
                    i=pmid(row['pmid']);counts['valid_pmid_rows']+=bool(i)
                    if i:allids.add(i)
    sr=json.loads(get(lookup['sr4cs-sr4cs.json']));require(len(sr)==1212 and len(dev)==26 and len(external)==15,'Prior review count mismatch')
    prior=dev+[{'source':'SR4CS','key':str(r['id']),'doi':doi(r['sr_doi']),'title':r['sr_title']} for r in sr]+[{'source':'R5-PV','key':'PV','doi':'10.1186/s13750-023-00318-x','title':'Photovoltaic panels and biodiversity: a systematic map'},{'source':'R5-BDD','key':'BDD','doi':'10.1016/j.jss.2023.111749','title':''}]
    require(sha((json.dumps(prior,ensure_ascii=False,indent=2)+'\n').encode())==lock['prior_registry_sha256'],'R19 historical review registry mismatch')
    allprior=prior+external;codes={m.group(0).upper() for row in allprior for m in re.finditer(r'\bCD\d{6}\b',str(row.get('doi') or ''),flags=re.I)};titles=collections.defaultdict(list)
    for row in allprior:
        if norm(row.get('title')):titles[norm(row.get('title'))].append(row)
    qa=dict(counts,unique_pmid=len(allids),registry_rows=len(allprior),prior_pmid_sha256=id_digest(allids),source_members=len(acquired))
    for k,v in lock['prior_gate'].items():require(qa.get(k)==v,'Historical exclusion gate mismatch: '+k)
    return allids,codes,titles,qa

def prepare(cache,network):
    lock=json.loads((P/'reference_lock.json').read_text());cases,source=build_clef(cache/'clef',network,lock);allprior,codes,titles,qa=prior_gate(cache/'publisher',network,lock);old=allprior&set(i for c in cases.values() for i in c['ids']);require(len(old)==lock['matched_count'] and id_digest(old)==lock['matched_digest'],'Matched-PMID gate mismatch');require(not any(t in codes or titles.get(norm(c['meta']['title'])) for t,c in cases.items()),'Review identity gate mismatch');return cases,source,old,codes,titles,qa
