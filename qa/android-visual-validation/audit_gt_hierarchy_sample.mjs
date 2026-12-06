// Visual validation: aggregate-only audit for GT 47620687331.
// Requires the authenticated prior frontier aggregate from 47618283395.
// Never uses original document IDs or bytes. Authenticate run, job, head,
// cleanup and artifact metadata outside this utility. Controls are synthetic
// sample outcomes joined to the actual historical safe frontier aggregate.
import fs from "node:fs";
function auditSample(prior,observed){
 const need=(ok,reason)=>{if(!ok)throw Error(reason)};
 const canonical=x=>JSON.stringify(x,(_,v)=>v&&typeof v==="object"&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
 const int=x=>Number.isSafeInteger(x)&&x>=0;
 const sum=a=>a.reduce((s,x)=>s+x,0);
 const flags=["whole_frontier_verified","projection_authorized","script_callback_safety_verified","original_scene_loaded","external_resolution_verified","semantic_binding_verified","dispatch_executed","production","device","XAPK"];
 const localFlags=["projection_authorized","original_scene_loaded","callback_safety_verified","external_resolution_verified","production","device","XAPK"];
 const outcomes=["missing_header","stripped_header","wrong_class","invalid_document","parent_child_missing","parent_child_duplicate","child_father_mismatch","reciprocal"];
 need(prior.status==="OBSERVED_BOUNDED_ORIGINAL_FRONTIER_ATTRIBUTION"&&prior.scene_count===3&&prior.max_nodes===64&&prior.max_depth===3&&prior.exact_prior_aggregate_replayed===true&&prior.original_export_unchanged===true,"prior_contract");
 need(observed.status==="OBSERVED_BOUNDED_ORIGINAL_HIERARCHY_RECIPROCITY_SAMPLE"&&observed.scene_count===3&&observed.max_pairs_per_scene===24&&observed.exact_prior_frontier_replayed===true&&observed.original_export_unchanged===true&&flags.every(k=>observed[k]===false),"observation_contract");
 need(prior.scene_aggregates.length===3&&observed.scene_aggregates.length===3,"scene_count");
 const historical=prior.scene_aggregates.map(canonical);
 need(new Set(historical).size===3,"historical_scene_identity");
 const joins=new Set();
 let population=0,selected=0,parents=0,docs=0,untested=0,reciprocal=0;
 const counts=Array(8).fill(0),children=Array(2).fill(0),partitions=[];
 for(const r of observed.scene_aggregates){
   const key=canonical(r.frontier_replay);
   need(historical.includes(key)&&!joins.has(key),"prior_scene_join");joins.add(key);
   const f=r.frontier_replay, m=f.frontier_route_kind_matrix;
   need(Array.isArray(m)&&m.length===6&&m.every(a=>a.length===7&&a.every(int)),"matrix_shape");
   need(sum(m[3])===f.frontier_origin_counts[3]&&m[3].every((x,i)=>i===1||x===0),"original_child_header_partition");
   need([r.candidate_pairs,r.candidate_parents,r.selected_pairs,r.selected_parents,r.untested_candidate_pairs].every(int),"sample_counts");
   need(r.candidate_pairs===m[3][1]&&r.candidate_parents>=1&&r.candidate_parents<=Math.min(r.candidate_pairs,f.prior.visited),"candidate_population");
   need(r.selected_pairs===24&&r.selected_parents===Math.min(24,r.candidate_parents)&&r.untested_candidate_pairs===r.candidate_pairs-24,"sample_partition");
   need(Array.isArray(r.selected_child_header_counts)&&r.selected_child_header_counts.length===2&&r.selected_child_header_counts.every(int)&&sum(r.selected_child_header_counts)===24,"child_types");
   const s=r.sample;
   need(s.pairs===24&&localFlags.every(k=>s[k]===false),"sample_scope");
   need(canonical(s.outcome_columns)===canonical(outcomes)&&Array.isArray(s.outcomes)&&s.outcomes.length===8&&s.outcomes.every(int)&&sum(s.outcomes)===24,"outcome_partition");
   // For this exact historical population, every selected child header is an
   // unstripped Transform/RectTransform. Its first-discovery parent was parsed
   // in the visited set. The child and parent sets are disjoint by definition.
   // These stronger bounds follow from the producer's pinned selection contract.
   need(s.distinct_documents_loaded===24+r.selected_parents,"endpoint_document_partition");
   need(s.outcomes.slice(0,3).every(n=>n===0),"admissible_headers");
   population+=r.candidate_pairs;selected+=r.selected_pairs;parents+=r.selected_parents;docs+=s.distinct_documents_loaded;untested+=r.untested_candidate_pairs;reciprocal+=s.outcomes[7];
   s.outcomes.forEach((n,i)=>counts[i]+=n);r.selected_child_header_counts.forEach((n,i)=>children[i]+=n);
   partitions.push(r.candidate_pairs);
 }
 need(canonical(partitions.sort((a,b)=>a-b))===canonical([212,1939,4279])&&population===6430&&selected===72&&untested===6358&&docs===selected+parents&&sum(counts)===selected&&sum(children)===selected,"global_partition");
 return {classification:"BOUNDED_SAMPLE_ONLY",candidate_pairs:population,selected_pairs:selected,untested_pairs:untested,selected_parents_scene_local_sum:parents,distinct_documents_loaded_scene_local_sum:docs,reciprocal_pairs:reciprocal,nonreciprocal_or_unresolved_sample_pairs:selected-reciprocal,outcomes:counts,selected_child_header_counts:children,whole_frontier_verified:false,runtime_verified:false};
}
function controls(prior){
 const flags={whole_frontier_verified:false,projection_authorized:false,script_callback_safety_verified:false,original_scene_loaded:false,external_resolution_verified:false,semantic_binding_verified:false,dispatch_executed:false,production:false,device:false,XAPK:false};
 const local={projection_authorized:false,original_scene_loaded:false,callback_safety_verified:false,external_resolution_verified:false,production:false,device:false,XAPK:false};
 const q={...flags,status:"OBSERVED_BOUNDED_ORIGINAL_HIERARCHY_RECIPROCITY_SAMPLE",scene_count:3,max_pairs_per_scene:24,exact_prior_frontier_replayed:true,original_export_unchanged:true,scene_aggregates:prior.scene_aggregates.map((f,i)=>({frontier_replay:f,candidate_pairs:f.frontier_origin_counts[3],candidate_parents:[1,5,32][i],selected_pairs:24,selected_parents:[1,5,24][i],untested_candidate_pairs:f.frontier_origin_counts[3]-24,selected_child_header_counts:[20,4],sample:{...local,pairs:24,distinct_documents_loaded:24+[1,5,24][i],outcome_columns:["missing_header","stripped_header","wrong_class","invalid_document","parent_child_missing","parent_child_duplicate","child_father_mismatch","reciprocal"],outcomes:[0,0,0,0,0,0,0,24]}}))};
 let n=0;
 const good=(x,p)=>{if(!p(auditSample(prior,x)))throw Error("positive_control");n++};
 const bad=fn=>{let x=JSON.parse(JSON.stringify(q));fn(x);let rejected=false;try{auditSample(prior,x)}catch{rejected=true}if(!rejected)throw Error("negative_control");n++};
 good(q,r=>r.reciprocal_pairs===72&&r.untested_pairs===6358&&r.distinct_documents_loaded_scene_local_sum===102&&!r.whole_frontier_verified);
 let mixed=JSON.parse(JSON.stringify(q));mixed.scene_aggregates[0].sample.outcomes=[0,0,0,1,1,1,1,20];good(mixed,r=>r.reciprocal_pairs===68&&r.nonreciprocal_or_unresolved_sample_pairs===4);
 good({...q,scene_aggregates:[...q.scene_aggregates].reverse()},r=>r.selected_pairs===72);
 bad(x=>x.whole_frontier_verified=true);bad(x=>x.original_scene_loaded=true);bad(x=>x.scene_aggregates[0].candidate_pairs++);bad(x=>x.scene_aggregates[0].selected_parents++);bad(x=>x.scene_aggregates[0].untested_candidate_pairs--);bad(x=>x.scene_aggregates[0].sample.distinct_documents_loaded--);bad(x=>x.scene_aggregates[0].sample.outcomes=[1,0,0,0,0,0,0,23]);bad(x=>x.scene_aggregates[0].sample.outcomes=[0,1,0,0,0,0,0,23]);bad(x=>x.scene_aggregates[0].sample.outcomes=[0,0,1,0,0,0,0,23]);bad(x=>x.scene_aggregates[0].sample.outcomes[7]=23);bad(x=>x.scene_aggregates[0].selected_child_header_counts=[25,0]);bad(x=>x.scene_aggregates[0].sample.callback_safety_verified=true);bad(x=>x.scene_aggregates[1].frontier_replay=x.scene_aggregates[0].frontier_replay);bad(x=>x.scene_aggregates[0].frontier_replay.frontier_route_kind_matrix[3][1]--);
 return n;
}
try {
 const read=p=>JSON.parse(fs.readFileSync(p,"utf8"));
 const unwrap=x=>x.observed??x;
 if(process.argv[2]==="--self-test"&&process.argv.length===4) console.log("GT_HIERARCHY_SAMPLE_AUDIT_CONTROLS_PASS",controls(unwrap(read(process.argv[3]))));
 else if(process.argv.length===4) console.log(JSON.stringify(auditSample(unwrap(read(process.argv[2])),unwrap(read(process.argv[3])))));
 else throw Error("arguments");
} catch(e) {console.error("GT_HIERARCHY_SAMPLE_AUDIT_INCONCLUSIVE");process.exitCode=2;}
