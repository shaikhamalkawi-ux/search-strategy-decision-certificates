"use strict";
const assert = require('node:assert/strict');
const {asreviewNotes:p} = require('./asreview_notes.js');
const accepts = [[['ASReview_relevant','a note'],1],[['ASReview_irrelevant','a note'],0],[['ASReview_not_seen'],null],[['a note'],null],[[],null],[['ASReview_relevant','ASReview_relevant'],1],[['ASReview_relevant','asreview_label: 1'],1],[['ASReview_not_seen','asreview_label: null'],null]];
const rejects = [['ASReview_relevant','ASReview_irrelevant'],['a note containing ASReview_relevant'],['ASReview_relevant','asreview_label: 0'],['asreview_label: 1'],['ASReview_not_seen','asreview_label: 1'],['ASReview_relevant','asreview_label: 2'],['ASReview_relevant','asreview_label: 1','asreview_label: 0']];
for(const [n,y] of accepts) assert.equal(p(n),y);
for(const n of rejects) assert.throws(()=>p(n));
console.log('PASS '+(accepts.length+rejects.length)+' synthetic exact-tag parser cases');
