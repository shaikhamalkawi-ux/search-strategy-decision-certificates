/* Browser port of the frozen finite-list count/identity certificate and target policies.
   Restricted interface: 2–8 equal-size portfolios, ASCII plan/record identifiers.
   No probabilities are used to establish the certificate. */
(function(root){
'use strict';
// Match the compensated floating-point summation used by Python 3.13.
function sum(a){let hi=0,lo=0;for(const v of a){const t=hi+v;lo+=Math.abs(hi)>=Math.abs(v)?(hi-t)+v:(v-t)+hi;hi=t;}return hi+lo;}
const cmp=(a,b)=>a<b?-1:a>b?1:0;
function require(ok,msg){if(!ok)throw Error(msg);}
const tok=s=>typeof s==='string'&&s.length>0&&s===s.trim()&&/^[\x20-\x7e]+$/.test(s);
function fields(x,keys){require(x&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).sort().join('|')===keys.split(' ').sort().join('|'),'Unexpected or missing fields');}
function normalize(x){
  fields(x,'schema context mode plans known settings');require(x.schema==='search-revision-audit/v1'&&x.mode==='portfolio'&&typeof x.context==='string'&&x.context.trim().length>0&&x.context===x.context.trim()&&!/[\x00-\x1f]/.test(x.context),'Invalid portfolio schema/context');
  require(Array.isArray(x.plans)&&x.plans.length>=2&&x.plans.length<=8,'Use 2 to 8 fixed lists');
  const names=[],S=[];for(const p of x.plans){fields(p,'name ids');require(tok(p.name)&&!names.includes(p.name),'Unique ASCII plan names required');require(Array.isArray(p.ids)&&p.ids.length>0&&p.ids.length<=2000&&p.ids.every(tok)&&new Set(p.ids).size===p.ids.length,'Lists require unique ASCII IDs (1–2000)');names.push(p.name);S.push(new Set(p.ids));}
  const k=S[0].size;require(S.every(s=>s.size===k),'All lists must have equal length');
  fields(x.settings,'tolerance identity');require(Number.isSafeInteger(x.settings.tolerance)&&x.settings.tolerance>=0&&typeof x.settings.identity==='boolean','Invalid tolerance or identity setting');
  const A=S[0],U=new Set(S.flatMap(s=>[...s])),Y=new Map();require(Array.isArray(x.known),'Judgments must be an array');for(const r of x.known){fields(r,'id label categories');require(tok(r.id)&&U.has(r.id)&&!Y.has(r.id)&&(r.label===0||r.label===1)&&Array.isArray(r.categories)&&r.categories.length===0,'Invalid or repeated binary judgment');Y.set(r.id,r.label);}
  require([...A].every(i=>Y.has(i)),'Every incumbent record must be judged');const positives=[...A].filter(i=>Y.get(i)===1);let E=S.map((_,j)=>j);if(x.settings.identity)E=E.filter(j=>positives.every(i=>S[j].has(i)));const V=new Set(E.flatMap(j=>[...S[j]]));require([...Y.keys()].every(i=>V.has(i)),'Judgment outside eligible union');
  return {names,S,Y,E,A,V,k};
}
function decide(x){const {names,S,Y,E,A,V}=normalize(x);const known=E.map(j=>sum([...S[j]].map(i=>Y.get(i)||0)));const D=E.map((j,q)=>E.map((h,r)=>known[r]-known[q]+[...S[h]].filter(i=>!S[j].has(i)&&!Y.has(i)).length));const safe=E.map((_,j)=>j).filter(j=>D[j][0]<=0);const R=D.map(row=>Math.max(...row));const q=safe.reduce((a,b)=>R[b]<R[a]?b:a);return {eligible:E.map(j=>names[j]),incumbent_screened:A.size,additional_screened:Y.size-A.size,remaining_eligible:[...V].filter(i=>!Y.has(i)).length,retained_observed_positives:[...Y].filter(([,v])=>v===1).map(([i])=>i).sort(),status:R[q]<=x.settings.tolerance?'CERTIFIED':'HOLD',selected:names[E[q]],certified_regret:R[q],incumbent_upper_loss:D[q][0],upper_difference:D,known_count:known,safe:safe.map(r=>names[E[r]])};}
function recommend(x,policy='estimated_winner'){
  require(['estimated_winner','estimated_effort'].includes(policy),'Unsupported target policy');const n=normalize(x),d=decide(x);if(d.status!=='HOLD')return null;
  const {names,S,Y,E,A,V,k}=n,J=E.length,tau=x.settings.tolerance,D=d.upper_difference;
  const qrank=r=>Math.min(3,Math.floor((r-1)*4/k));const ranks=new Map(),masks=new Map();for(let j=0;j<J;j++)x.plans[E[j]].ids.forEach((i,r)=>{if(!A.has(i)){ranks.set(i,Math.min(ranks.get(i)||Infinity,r+1));masks.set(i,(masks.get(i)||0)|(1<<j));}});
  const pc=[0,0,0,0],nc=[0,0,0,0];x.plans[0].ids.forEach((i,r)=>{const q=qrank(r+1);pc[q]+=Y.get(i);nc[q]++;});const prior=pc.map((p,q)=>(p+1)/(nc[q]+2));
  const groups=new Map();for(const i of V){if(A.has(i))continue;const mask=masks.get(i),q=qrank(ranks.get(i)),key=mask*4+q;if(!groups.has(key))groups.set(key,{mask,q,items:[],positive:0,observed:0});const g=groups.get(key);if(Y.has(i)){g.positive+=Y.get(i);g.observed++;}else g.items.push(i);}
  const G=[...groups].sort((a,b)=>a[0]-b[0]).map(([,g])=>g).filter(g=>g.items.length);for(const g of G){g.items.sort((a,b)=>ranks.get(a)-ranks.get(b)||cmp(a,b));g.n=g.items.length;g.p=(g.positive+20*prior[g.q])/(g.observed+20);g.b=E.map((_,j)=>(g.mask>>j)&1);}
  const estimated=E.map((_,j)=>d.known_count[j]+sum(G.map(g=>g.n*g.p*g.b[j])));const targets=[];
  for(let j=0;j<J;j++){const rivals=E.map((_,h)=>h).filter(h=>h!==j);const threshold=h=>h===0?0:tau;if(rivals.some(h=>-D[h][j]>threshold(h)))continue;const weights=[],efforts=[];for(const h of rivals){const need=Math.max(0,D[j][h]-threshold(h));if(!need)continue;const diff=G.filter(g=>g.b[j]!==g.b[h]),total=sum(diff.map(g=>g.n)),helpful=sum(diff.map(g=>g.n*(g.b[j]?g.p:1-g.p)));require(total>=need&&helpful>0,'Invalid remaining demand');weights.push([h,need/helpful]);efforts.push(need*total/helpful);}require(efforts.length>0,'Undecided state has no demand');targets.push({j,weights,key:policy==='estimated_winner'?[-estimated[j],Math.max(...efforts),j]:[Math.max(...efforts),sum(efforts),j]});}
  function lex(a,b){for(let i=0;i<a.length;i++){if(a[i]!==b[i])return cmp(a[i],b[i]);}return 0;}
  require(targets.length>0,'No feasible comparison target');targets.sort((a,b)=>lex(a.key,b.key));const t=targets[0];const ranked=G.map(g=>{const i=g.items[0],value=(g.b[t.j]?g.p:1-g.p)*sum(t.weights.filter(([h])=>g.b[t.j]!==g.b[h]).map(([,w])=>w));return {i,key:[-value,ranks.get(i),i]};}).sort((a,b)=>lex(a.key,b.key));require(ranked.length>0,'No undisclosed record');return {id:ranked[0].i,target:names[E[t.j]]};
}
function canonical(x){if(x===null||typeof x!=='object')return JSON.stringify(x).replace(/[\u007f-\uffff]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));if(Array.isArray(x))return '['+x.map(canonical).join(',')+']';return '{'+Object.keys(x).sort().map(k=>canonical(k)+':'+canonical(x[k])).join(',')+'}';}
const api={normalize,decide,recommend,canonical};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.SearchCertificate=api;
})(typeof globalThis!=='undefined'?globalThis:this);
