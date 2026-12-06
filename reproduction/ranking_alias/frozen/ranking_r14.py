# Frozen R14 scientific definitions; original AST preserved. No Colab I/O or credentials.
from pathlib import Path,PurePosixPath
import collections,csv,hashlib,io,json,math,random,re,sqlite3,statistics,zipfile,gzip,shutil
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer,ENGLISH_STOP_WORDS
from sklearn.linear_model import LogisticRegression

PARAMS={'seeds':[19,41,73,101,131],'positive_seeds_per_repeat':3,'expansion_terms_max':5,'min_seed_document_frequency':2,'budget_fractions':[.01,.05,.10],'bm25_k1':1.2,'bm25_b':.75,'ranking_tie':'lexicographic normalized OpenAlex ID','tokenization':'Unicode letters, casefold, length>=3, sklearn English stopwords','scope':'held-out joined binary-labelled records only; review-level inclusion, not category-level gap'}

def write_rows(name,rows):
 pd.DataFrame(rows).to_csv(OUT/name,index=False)

def norm_id(x):
 s=str(x).strip();m=re.fullmatch(r'(?:https?://openalex\.org/)?(W\d+)',s,re.I);return m.group(1).upper() if m else None

def parse_work_objects(obj):
 if isinstance(obj,list):
  for a in obj:yield from parse_work_objects(a)
 elif isinstance(obj,dict):
  if norm_id(obj.get('id','')):yield obj
  elif isinstance(obj.get('results'),list):yield from parse_work_objects(obj['results'])
  elif isinstance(obj.get('works'),list):yield from parse_work_objects(obj['works'])
  elif obj and all(norm_id(k) and isinstance(v,dict) for k,v in obj.items()):
   for k,v in obj.items():
    a=dict(v);a.setdefault('id',k);yield a
  else:raise ValueError('unsupported work JSON object keys '+str(list(obj)[:12]))
 else:raise ValueError('unsupported JSON work structure')

def iter_works(outer,name):
 with outer.open(name) as f:raw=f.read()
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  for info in z.infolist():
   if info.is_dir():continue
   n=info.filename.lower()
   if n.endswith(('.json','.jsonl','.ndjson','.json.gz','.jsonl.gz','.ndjson.gz')):
    with z.open(info) as f:
     source=gzip.GzipFile(fileobj=f) if n.endswith('.gz') else f
     # Works may be one JSON object/array or newline-delimited records.
     if n.removesuffix('.gz').endswith(('.jsonl','.ndjson')):
      for line in source:
       if line.strip():yield from parse_work_objects(json.loads(line))
     else:
      payload=source.read()
      try:obj=json.loads(payload)
      except json.JSONDecodeError:
       for line in payload.splitlines():
        if line.strip():yield from parse_work_objects(json.loads(line))
      else:yield from parse_work_objects(obj)
   elif not n.endswith(('.txt','.md')):raise ValueError('unsupported inner member '+info.filename)

def abstract_text(work):
 a=work.get('abstract');idx=work.get('abstract_inverted_index')
 if isinstance(a,str):return a
 if not isinstance(idx,dict):return ''
 seq=[]
 for w,positions in idx.items():
  if not isinstance(positions,list):raise ValueError('invalid abstract inverted index')
  for j in positions:seq.append((int(j),str(w)))
 if len({j for j,_ in seq})!=len(seq):raise ValueError('duplicate abstract positions')
 return ' '.join(w for j,w in sorted(seq))

def tokens(s):return [t for t in re.findall(r'[^\W\d_]+',s.casefold(),flags=re.UNICODE) if len(t)>=3 and t not in ENGLISH_STOP_WORDS]

def eval_review(key,records,title):
 # labels not used for scoring except the declared known seed positives.
 ids=sorted(records);y=np.array([records[i][2] for i in ids]);counts=[collections.Counter(tokens(records[i][0]+' '+records[i][1])) for i in ids];lengths=np.array([sum(c.values()) for c in counts]);df=collections.Counter(t for c in counts for t in c);avg=max(float(lengths.mean()),1.)
 baseline=sorted(set(tokens(title)));assert baseline,'empty review-title query';positive=np.flatnonzero(y==1).tolist();assert len(positive)>=4,'need at least four joined positive records'
 def score(terms):
  s=np.zeros(len(ids));k=PARAMS['bm25_k1'];b=PARAMS['bm25_b']
  for t in terms:
   tf=np.array([c.get(t,0) for c in counts],dtype=float);freq=df[t];idf=math.log(1+(len(ids)-freq+.5)/(freq+.5));s+=idf*tf*(k+1)/(tf+k*(1-b+b*lengths/avg))
  return s
 base=score(baseline);rows=[];certs=[]
 for seed in PARAMS['seeds']:
  chosen=sorted(random.Random(seed).sample(positive,3));train_df=collections.Counter(t for j in chosen for t in counts[j]);terms=[t for t,d in train_df.items() if d>=2 and t not in baseline];terms=sorted(terms,key=lambda t:(-train_df[t]*math.log(1+(len(ids)-df[t]+.5)/(df[t]+.5)),t))[:5]
  alt=base+score(terms);test=np.array([i for i in range(len(ids)) if i not in set(chosen)]);total=int(y[test].sum());assert total>0
  # ids sorted, stable sort therefore deterministic lexicographic tie-breaking.
  ar=test[np.argsort(-base[test],kind='stable')];br=test[np.argsort(-alt[test],kind='stable')]
  for frac in PARAMS['budget_fractions']:
   k=max(1,math.ceil(frac*len(test)));A=set(ar[:k]);B=set(br[:k]);adds=[j for j in br[:k] if j not in A];lost=int(y[list(A-B)].sum()) if A-B else 0;gained=int(y[adds].sum()) if adds else 0;delta=gained-lost
   # Preserve complete ordered top-k prefixes and gained labels for later replay.
   WARM.write(json.dumps({'review_id':key,'seed':seed,'budget_fraction':frac,'A':[[ids[j],int(y[j])] for j in ar[:k]],'B':[[ids[j],int(y[j])] for j in br[:k]]},separators=(',',':'))+'\n')
   p=0;done=0
   for j in [None]+adds:
    if j is not None:p+=int(y[j]);done+=1
    lo=p-lost;hi=lo+len(adds)-done
    if lo>0:decision='ADOPT';break
    if hi<=0:decision='KEEP';break
   assert (decision=='ADOPT')==(delta>0) and done<=len(adds)
   a=int(y[list(A)].sum());b=int(y[list(B)].sum());assert b-a==delta
   rows.append({'review_id':key,'seed':seed,'seed_ids':'|'.join(ids[j] for j in chosen),'baseline_terms':'|'.join(baseline),'added_terms':'|'.join(terms),'test_records':len(test),'test_included':total,'budget_fraction':frac,'screening_count_each':k,'baseline_included_hits':a,'expansion_included_hits':b,'baseline_recall':a/total,'expansion_recall':b/total,'delta_recall':delta/total})
   certs.append({'review_id':key,'seed':seed,'budget_fraction':frac,'added_records':len(adds),'lost_included':lost,'gained_included':gained,'delta':delta,'decision':decision,'screened_added':done,'avoided_added':len(adds)-done,'lower_at_stop':lo,'upper_at_stop':hi,'decision_correct':True})
 return rows,certs

def synergy_benchmark():
 assert R['stages'].get('SYNERGY_member_split',{}).get('status')=='PASS','member integrity prerequisite not passed'
 inventory=[];results=[];certs=[]
 with zipfile.ZipFile(paths['R9_SYNERGY_v1_original_files.zip']) as z:
  labels=sorted(n for n in z.namelist() if n.endswith('/labels.csv'))
  for name in labels:
   key=PurePosixPath(name).parts[1];row={'review_id':key,'status':'HOLD'};prefix=str(PurePosixPath(name).parent)+'/'
   try:
    with z.open(name) as f:df=pd.read_csv(f,dtype=str,keep_default_na=False)
    row['label_rows']=len(df);row['label_columns']='|'.join(df.columns)
    idcols=[c for c in ['openalex_id','id','openalex'] if c in df.columns];labelcols=[c for c in ['label_included','included','label'] if c in df.columns];assert len(idcols)==1 and len(labelcols)==1,'ambiguous or absent label fields'
    label_map={};unknown=0;unmatched_id=0;duplicates=0
    for i,v in zip(df[idcols[0]],df[labelcols[0]]):
     ident=norm_id(i);v=v.strip()
     if v not in ('0','1','0.0','1.0'):unknown+=1;continue
     if not ident:unmatched_id+=1;continue
     lab=int(float(v));
     if ident in label_map:duplicates+=1;assert label_map[ident]==lab,'conflicting duplicate labels'
     label_map[ident]=lab
    row.update(unique_binary_ids=len(label_map),positive_labels=sum(label_map.values()),unknown_label_rows=unknown,invalid_id_rows=unmatched_id,duplicate_label_rows=duplicates)
    pub=json.loads(z.read(prefix+'metadata_publication.json'));assert isinstance(pub,dict)
    title=pub.get('title') or pub.get('display_name');assert isinstance(title,str) and title.strip(),'publication title not identified';row['review_title']=title
    data={};works=0;duplicates_work=0
    for n in sorted(x for x in z.namelist() if x.startswith(prefix+'works_') and x.endswith('.zip')):
     for w in iter_works(z,n):
      works+=1;i=norm_id(w.get('id',''))
      if i not in label_map:continue
      t=w.get('title') or w.get('display_name') or '';assert isinstance(t,str);ab=abstract_text(w)
      if i in data:duplicates_work+=1;assert data[i]==(t,ab,label_map[i]),'conflicting duplicate work text'
      data[i]=(t,ab,label_map[i])
    row['works_seen']=works;row['duplicate_joined_works']=duplicates_work;row['joined_ids']=len(data);row['joined_positive']=sum(x[2] for x in data.values());row['unmatched_label_ids']=len(set(label_map)-set(data));row['unmatched_positive']=sum(label_map[i] for i in set(label_map)-set(data))
    data={i:x for i,x in data.items() if x[0].strip() or x[1].strip()};row['usable_joined_ids']=len(data);row['usable_positive']=sum(x[2] for x in data.values());row['excluded_empty_text']=row['joined_ids']-len(data)
    rr,cc=eval_review(key,data,title);results.extend(rr);certs.extend(cc);row['status']='PASS_JOINED_SUBSET';row['reason']='only exact joined, binary-labelled, nonempty-text records';print('PASS benchmark',key,len(data),row['usable_positive'])
   except Exception as e:row['reason']=str(e);print('HOLD benchmark',key,str(e))
   inventory.append(row);write_rows('SYNERGY_review_admission.csv',inventory);write_rows('SYNERGY_fixed_cost_benchmark.csv',results);write_rows('SYNERGY_R8_certificate_replay.csv',certs)
 passed=[r for r in inventory if r['status']=='PASS_JOINED_SUBSET'];return {'status':'PASS' if len(passed)==len(inventory)==26 else 'PARTIAL','reviews':len(inventory),'reviews_admitted_joined_subset':len(passed),'held_reviews':len(inventory)-len(passed),'usable_joined_records_across_reviews':sum(r['usable_joined_ids'] for r in passed),'usable_positive_across_reviews':sum(r['usable_positive'] for r in passed),'paired_tests':len(results),'certificate_agreement':sum(c['decision_correct'] for c in certs),'scope':'fixed-cost title-query vs positive-seed expansion on joined labelled records; dependent repetitions; not historical retrieval or gap validation'}

R14_PARAMS={'budgets':[.01,.05,.10],'required_seed_positives':3,
 'shared_prefix':'BM25 title ranking, screen sequentially until 3 positives or 10% total cap',
 'methods':['BM25_TITLE','TFIDF_TITLE_SHARED_PREFIX','BM25_EXPANSION','ROCCHIO','ACTIVE_LOGISTIC'],
 'separate_cold_comparator':'TFIDF_TITLE_FROM_START',
 'rocchio':'normalized TF-IDF title + mean positive vectors - 0.25*mean negative vectors',
 'active_learning':'balanced logistic regression, C=1, liblinear; batch ceil(0.25% of N); if only one class, Rocchio fallback',
 'seed_expansion':'R9B token rule, first three actual discovered positives only',
 'tie_break':'stable ascending normalized OpenAlex ID','cost':'one per distinct screened record; initial prefix charged to every shared-prefix method',
 'scope':'retrospective local finite-pool inclusion replay; not live database, human time, universal ranking or gap validation'}

COLD_ROWS=[]

eval_review_r9b=eval_review

def rank(score):
    score=np.asarray(score,dtype=float).reshape(-1)
    assert np.isfinite(score).all()
    return np.argsort(-score,kind='stable')

def first_three(order,y,cap):
    seen=[];positive=[]
    for j in order[:cap]:
        j=int(j);seen.append(j)
        if y[j]==1:
            positive.append(j)
            if len(positive)==3:break
    return seen,positive

def evaluate_cold(key,records,title,write_trace=True):
    ids=sorted(records);n=len(ids);y=np.array([records[i][2] for i in ids],dtype=np.int8)
    text=[records[i][0]+' '+records[i][1] for i in ids]
    assert n>=4 and 4<=int(y.sum())<=n and set(y.tolist())<={0,1}
    caps={f: max(1,math.ceil(f*n)) for f in R14_PARAMS['budgets']}
    cap=max(caps.values())
    counts=[collections.Counter(tokens(s)) for s in text]
    lengths=np.array([sum(c.values()) for c in counts]);df=collections.Counter(t for c in counts for t in c);avg=max(float(lengths.mean()),1.)
    baseline=sorted(set(tokens(title)));assert baseline
    def idf(t):return math.log(1+(n-df[t]+.5)/(df[t]+.5))
    def bm25(terms):
        s=np.zeros(n)
        for t in terms:
            tf=np.array([c.get(t,0) for c in counts],dtype=float)
            s+=idf(t)*tf*2.2/(tf+1.2*(.25+.75*lengths/avg))
        return s
    base=bm25(baseline);order=rank(base)
    prefix,positive=first_three(order,y,cap)
    prefix_set=set(prefix)
    vec=TfidfVectorizer(analyzer=tokens,dtype=np.float64,norm='l2')
    X=vec.fit_transform(text).tocsr()
    tq=vec.transform([title])
    tf=np.asarray((X@tq.T).toarray()).ravel()
    def extend(order,initial):
        used=set(initial)
        return (list(initial)+[int(j) for j in order if int(j) not in used])[:cap]
    plans={'BM25_TITLE':list(map(int,order[:cap])),
        'TFIDF_TITLE_FROM_START':list(map(int,rank(tf)[:cap]))}
    exp_terms=[]
    def centroid_scores(seen):
        idx=np.array(seen,dtype=int)
        pos=idx[y[idx]==1];neg=idx[y[idx]==0]
        q=tq.toarray().ravel().copy()
        if len(pos):q+=np.asarray(X[pos].mean(axis=0)).ravel()
        if len(neg):q-=.25*np.asarray(X[neg].mean(axis=0)).ravel()
        return np.asarray(X@q).ravel()
    if len(positive)<3:
        # No method may receive hidden positives to create a seed.
        for name in R14_PARAMS['methods'][1:]:plans[name]=prefix.copy()
    else:
        seed_df=collections.Counter(t for j in positive for t in counts[j])
        exp_terms=sorted((t for t,d in seed_df.items() if d>=2 and t not in baseline),
                         key=lambda t:(-seed_df[t]*idf(t),t))[:5]
        plans['TFIDF_TITLE_SHARED_PREFIX']=extend(rank(tf),prefix)
        plans['BM25_EXPANSION']=extend(rank(base+bm25(exp_terms)),prefix)
        plans['ROCCHIO']=extend(rank(centroid_scores(prefix)),prefix)
        seen=prefix.copy();used=set(seen);batch=max(1,math.ceil(.0025*n))
        while len(seen)<cap:
            idx=np.asarray(seen,dtype=int)
            if len(np.unique(y[idx]))==2:
                clf=LogisticRegression(C=1,class_weight='balanced',solver='liblinear',max_iter=1000,random_state=0)
                clf.fit(X[idx],y[idx])
                assert int(clf.n_iter_.max())<1000,'active classifier convergence'
                scores=clf.decision_function(X)
            else:scores=centroid_scores(seen)
            take=[]
            for j in rank(scores):
                j=int(j)
                if j not in used:
                    take.append(j)
                    if len(take)==min(batch,cap-len(seen)):break
            assert take
            seen.extend(take);used.update(take)
        plans['ACTIVE_LOGISTIC']=seen
    # All labels after the ranking/selection decisions are for evaluation only.
    assert set(plans)==set(R14_PARAMS['methods'])|{'TFIDF_TITLE_FROM_START'}
    for name,seq in plans.items():
        assert len(seq)==cap and len(set(seq))==cap and min(seq)>=0 and max(seq)<n
        if name!='TFIDF_TITLE_FROM_START':assert seq[:len(prefix)]==prefix
        cum=np.cumsum(y[seq]);total=int(y.sum())
        if write_trace:
            COLD.write(json.dumps({'review_id':key,'method':name,'N':n,'P':total,'prefix_count':len(prefix),'seed_ids':[ids[j] for j in positive],'expansion_terms':exp_terms if name=='BM25_EXPANSION' else [],'ordered_screening_trace':[[ids[j],int(y[j])] for j in seq]},separators=(',',':'))+'\n')
        for f,k in caps.items():
            h=int(cum[k-1]);COLD_ROWS.append({'review_id':key,'method':name,'N':n,'P':total,'budget_fraction':f,'screening_count':k,'included_hits':h,'recall':h/total,'seed_discovery_count':len(prefix) if len(positive)==3 else None,'seed_ready_at_budget':len(positive)==3 and len(prefix)<=k,'common_initial_screen_count':min(k,len(prefix)) if name!='TFIDF_TITLE_FROM_START' else None})

def eval_review(key,records,title):
    rr,cc=eval_review_r9b(key,records,title)
    evaluate_cold(key,records,title)
    return rr,cc

def cold_summary():
    d=pd.DataFrame(COLD_ROWS);assert len(d)==26*6*3
    assert not d.duplicated(['review_id','method','budget_fraction']).any()
    assert (d.screening_count==np.ceil(d.N*d.budget_fraction).astype(int)).all()
    assert (d.included_hits<=d.screening_count).all() and (d.included_hits<=d.P).all()
    assert (d.recall==d.included_hits/d.P).all()
    write_rows('R14_cold_per_review.csv',COLD_ROWS)
    out=[]
    for f,sub in d.groupby('budget_fraction'):
        base=sub[sub.method=='BM25_TITLE'].set_index('review_id')
        for name,ss in sub.groupby('method'):
            a=ss.set_index('review_id').loc[base.index]
            assert (a.screening_count==base.screening_count).all()
            delta=a.recall-base.recall
            out.append({'method':name,'budget_fraction':float(f),'review_count':len(a),'macro_recall':float(a.recall.mean()),'macro_delta_vs_bm25':float(delta.mean()),'wins':int((delta>1e-12).sum()),'ties':int((abs(delta)<=1e-12).sum()),'losses':int((delta<-1e-12).sum()),'seed_ready_reviews':int(a.seed_ready_at_budget.sum()),'screening_total':int(a.screening_count.sum())})
    write_rows('R14_cold_summary.csv',out)
    return {'status':'PASS','reviews':26,'methods':6,'comparisons':len(d),'scope':'descriptive review-level comparison; fixed equal total cost; all seed-discovery screening charged'}
