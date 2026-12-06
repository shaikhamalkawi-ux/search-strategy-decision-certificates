# Curated frozen functions, extracted from R19 source. See reference/code_lineage.json.
import collections, csv, gzip, io, json, math, re, zipfile
import numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS,TfidfVectorizer
from frozen_case_loader import METHODS
R14_PARAMS={'budgets':[.01,.05,.10],'methods':['BM25_TITLE','TFIDF_TITLE_SHARED_PREFIX','BM25_EXPANSION','ROCCHIO','ACTIVE_LOGISTIC']}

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

def frozen_four(key,records,title):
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
        for name in METHODS[1:]:plans[name]=prefix.copy()
    else:
        seed_df=collections.Counter(t for j in positive for t in counts[j])
        exp_terms=sorted((t for t,d in seed_df.items() if d>=2 and t not in baseline),
                         key=lambda t:(-seed_df[t]*idf(t),t))[:5]
        plans['TFIDF_TITLE_SHARED_PREFIX']=extend(rank(tf),prefix)
        plans['BM25_EXPANSION']=extend(rank(base+bm25(exp_terms)),prefix)
        plans['ROCCHIO']=extend(rank(centroid_scores(prefix)),prefix)
    # Return exactly the four plans admitted in R15-R18; no adaptive future trajectory.
    for name in METHODS:
        seq=plans[name]
        assert len(seq)==cap and len(set(seq))==cap and seq[:len(prefix)]==prefix
    return {'N':n,'P':int(y.sum()),'prefix_count':len(prefix),'seed_ids':[ids[j] for j in positive],
            'expansion_terms':exp_terms,'plans':{m:tuple(ids[j] for j in plans[m]) for m in METHODS}}
