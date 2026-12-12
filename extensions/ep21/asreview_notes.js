"use strict";
// Extracted exact EP21 pilot N1 decision parser; not the full importer.
function need(condition,message){if(!condition)throw Error(message);}
function asreviewNotes(raw){
  const notes=(Array.isArray(raw)?raw:raw==null?[]:[raw]).map(x=>String(x).trim()).filter(Boolean);
  const markers=new Map([['ASReview_relevant',1],['ASReview_irrelevant',0],['ASReview_not_seen',null]]);
  const found=new Set(), metadata=new Set();
  for(const n of notes){
    if(markers.has(n)){found.add(n);continue;}
    if(/^asreview_label\s*:/i.test(n)){
      const v=n.slice(n.indexOf(':')+1).trim();
      need(['0','1','null'].includes(v),'Unsupported ASReview label metadata; export an authoritative CSV.');
      metadata.add(v);continue;
    }
    need(!/ASReview_(?:relevant|irrelevant|not_seen)/i.test(n),'Embedded ASReview label is ambiguous; export an authoritative CSV or separate the exact N1 tag.');
  }
  need(found.size<=1,'Conflicting ASReview N1 label tags.');
  need(metadata.size<=1,'Conflicting ASReview label metadata.');
  if(!found.size){need(!metadata.size,'ASReview label metadata without an exact N1 tag; use authoritative CSV.');return null;}
  const y=markers.get([...found][0]);
  need(!metadata.size||metadata.has(y===null?'null':String(y)),'ASReview N1 tag disagrees with label metadata.');
  return y;
}
module.exports = {asreviewNotes};
