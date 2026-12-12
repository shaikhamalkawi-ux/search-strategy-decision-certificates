/* Separate R35 two-list specialization, not a change to strict-gain Contract C. */
(function(root){'use strict';
 function evaluate(lo,hi,tau){
  if(!Number.isSafeInteger(lo)||!Number.isSafeInteger(hi)||lo>hi)throw Error('Invalid exact difference interval.');
  if(!Number.isSafeInteger(tau)||tau<0)throw Error('Tolerance must be a nonnegative integer.');
  const revisedSafe=lo>=0;
  const originalRegret=Math.max(0,hi);
  const revisedRegret=Math.max(0,-lo);
  const selectRevised=revisedSafe&&revisedRegret<originalRegret;
  const bestRegret=selectRevised?revisedRegret:originalRegret;
  return {lower:lo,upper:hi,tolerance:tau,original_safe:true,revised_safe:revisedSafe,original_regret:originalRegret,revised_regret:revisedRegret,best_regret:bestRegret,safe_choice:selectRevised?'Revised':'Original',status:bestRegret<=tau?'CERTIFIED':'HOLD'};
 }
 const api={evaluate};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.PairRegret=api;
})(typeof globalThis!=='undefined'?globalThis:this);
