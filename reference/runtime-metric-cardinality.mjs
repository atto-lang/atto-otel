// Draft standalone bounded reference, not production runtime evidence.
// Run: node reference/runtime-metric-cardinality.mjs
// Scope: test(otel): reference bounded runtime metric cardinality and overflow.
// Reconcile with existing contracts and connect to real runtime/guest traces before promotion.
const run = function(assert){function recorder(cap){const values=new Map();let overflow=0;return {record(key){if(values.has(key))values.set(key,values.get(key)+1);else if(values.size<cap)values.set(key,1);else overflow++},snapshot(){return {values:[...values],overflow}}}}for(let cap=0;cap<=4;cap++){const r=recorder(cap);const keys=["routeA","routeB","routeA","routeC","routeD","routeB"];for(const k of keys)r.record(k);const s=r.snapshot();assert(s.values.length<=cap,"cardinality bound");assert(s.values.reduce((n,x)=>n+x[1],0)+s.overflow===keys.length,"sample conservation");if(cap===0)assert(s.overflow===keys.length,"all overflow");if(cap===4)assert(s.overflow===0,"no overflow")}return {cases:5}};
console.log(JSON.stringify(run((ok,msg)=>{if(!ok)throw new Error(msg)})));
