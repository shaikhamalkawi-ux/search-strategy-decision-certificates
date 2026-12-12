const assert=require('assert');const {evaluate}=require('../regret_core.js');
let states=0,thresholds=0;
for(let m=0;m<=12;m++)for(let d=0;d<=m+2;d++)for(let p=0;p<=m;p++)for(let f=0;f<=m-p;f++){
 const lo=p-d,hi=m-d-f,completions=Array.from({length:m-p-f+1},(_,k)=>lo+k);
 const safe0=true,safe1=completions.every(x=>x>=0);
 const r0=Math.max(...completions.map(x=>Math.max(0,x))),r1=Math.max(...completions.map(x=>Math.max(0,-x)));
 const oracle=safe1?Math.min(r0,r1):r0;states++;
 for(let t=0;t<=6;t++){
  const a=evaluate(lo,hi,t);assert.equal(a.best_regret,oracle);assert.equal(a.status,oracle<=t?'CERTIFIED':'HOLD');assert.equal(a.revised_safe,safe1);assert(a.safe_choice==='Original'||safe1);assert.equal(a.safe_choice==='Original'?r0:r1,oracle);thresholds++;
 }
}
for(let x of [[2,1,0],[0,1,-1],[0,1,0.5],[NaN,0,0]])assert.throws(()=>evaluate(...x));
console.log(JSON.stringify({integer_states:states,tolerance_checks:thresholds,invalid_inputs:4,status:'PASS'},null,2));
