// Source-free test: equal explicit record counts do not establish per-occurrence slot identity.
function checkExplicitSamplerCensus(){
  const slots=[0,1,2,3];
  const subsets=Array.from({length:16},(_,mask)=>slots.filter(s=>mask&(1<<s)));
  const occurrences=(n)=>n===0?[[]]:occurrences(n-1).flatMap(a=>slots.map(s=>[...a,s]));
  function exact(missing,common,variant){
    // Strict diagnostic: each missing declaration needs exactly one record
    // in either lane; collisions and surplus records are unproven.
    // This deliberately assumes no override rule or sampler-state encoding.
    const all=[...common,...variant],m=new Map();
    for(const x of all)m.set(x,(m.get(x)||0)+1);
    return missing.length===all.length&&missing.every(x=>m.get(x)===1)&&m.size===missing.length;
  }
  let cases=0,matchingCounts=0,exactMatches=0,falseCountMatches=0,duplicateRecords=0;
  for(const missing of subsets){
    for(let n=0;n<=4;n++){
      for(const records of occurrences(n)){
        for(let split=0;split<=n;split++){
          const common=records.slice(0,split),variant=records.slice(split);
          const count=missing.length===n;
          const oracle=count&&JSON.stringify([...records].sort((a,b)=>a-b))===JSON.stringify(missing);
          const actual=exact(missing,common,variant);
          if(actual!==oracle)throw Error("oracle mismatch");
          cases++;matchingCounts+=Number(count);exactMatches+=Number(actual);falseCountMatches+=Number(count&&!actual);
          duplicateRecords+=Number(count&&new Set(records).size<records.length);
        }
      }
    }
  }
  const examples=[
    {missing:[0,1],common:[0],variant:[1],expected:true},
    {missing:[0,1],common:[0],variant:[0],expected:false},
    {missing:[0,1],common:[2],variant:[3],expected:false},
    {missing:[0,1],common:[0,1],variant:[2],expected:false},
    {missing:[1],common:[],variant:[1],expected:true},
    {missing:[1],common:[1],variant:[1],expected:false}
  ];
  for(const x of examples)if(exact(x.missing,x.common,x.variant)!==x.expected)throw Error("fixture");
  return {cases,matchingCounts,exactMatches,falseCountMatches,duplicateRecords,examples:examples.length,source_free:true,actual_sampler_state_verified:false,actual_resource_binding_verified:false,scope:"Authored integer-slot identity oracle only; does not establish Unity sampler states, common/variant override semantics, or original metadata correspondence."};
}
console.log(JSON.stringify(checkExplicitSamplerCensus(),null,2));
