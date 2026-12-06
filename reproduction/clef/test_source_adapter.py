#!/usr/bin/env python3
"""Synthetic checks of the source adapter; no private or empirical records included."""
import tempfile, pathlib, json
from source_adapter import *

def fails(fn):
    try:fn()
    except (ValueError,FileNotFoundError):return
    raise AssertionError('Expected source gate to fail')

def main():
    t='CD000001';text='Topic: CD000001 \n\nTitle: Synthetic topic \n\nQuery:\n test\n\nPids: \n 3\n 1\n 2\n';title,ids=parse_topic(text,t);assert title=='Synthetic topic' and ids==[3,1,2]
    q='CD000001 0 1 0\nCD000001 0 2 1\nCD000001 0 3 0\n';labels=parse_qrels(q,[t])[t];rank='CD000001 0 2 3 1.0 baseline\nCD000001 0 3 1 5.0 baseline\nCD000001 0 1 2 3.0 baseline\n';r=parse_ranks(rank,[t])[t];assert r==[3,1,2]
    ranks=[r,[2,3,1],[1,3,2],[3,2,1]];dig=digest_projection([1,2,3],[0,1,0],ranks);expected={'projection_sha256':dig,'records':3,'included':1};case=make_case(t,'DTA',title,ids,labels,ranks,expected);assert case['meta']['full_coverage'] and case['projection_digest']==dig
    fails(lambda:parse_topic(text,'CD999999'));fails(lambda:parse_topic(text+'bad',t));fails(lambda:parse_qrels(q+q,[t]));fails(lambda:parse_qrels(q.replace('2 1','2 2'),[t]));fails(lambda:parse_ranks(rank+rank,[t]));fails(lambda:parse_ranks(rank.replace('1 2','1 4'),[t]));fails(lambda:make_case(t,'DTA',title,ids,labels,[r,r,r,r[:2]],expected));fails(lambda:make_case(t,'DTA',title,ids,labels,ranks,dict(expected,projection_sha256='0'*64)))
    with tempfile.TemporaryDirectory() as d:
        cache=pathlib.Path(d);b=text.encode();key=git_blob_sha(b);row={'git_sha':key,'bytes':len(b),'path':'2019-TAR/synthetic'};fails(lambda:verified_blob(row,cache));p=cache/key;p.write_bytes(b);assert verified_blob(row,cache)==text;p.write_bytes(b[:-1]);fails(lambda:verified_blob(row,cache));p.write_bytes(b'X'+b[1:]);fails(lambda:verified_blob(row,cache))
    assert pmid('https://pubmed.ncbi.nlm.nih.gov/123/')==123 and pmid('W123') is None and norm('Café: TEST')=='cafétest'
    print(json.dumps({'status':'PASS','scope':'synthetic parser, exact projection, source-hash and fail-closed fixtures only; real acquisition and full historical gate separately required','negative_cases':11},indent=2))
if __name__=='__main__':main()
