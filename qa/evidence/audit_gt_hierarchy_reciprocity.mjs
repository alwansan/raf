// Independent aggregate check of bounded GT hierarchy reciprocity sample.
// Reviewed GT c296b6e06ef4504f1d72dd511382bc8831e2ddb6. Authenticate run/job/head/digest separately.
// No original scene, IDs, callbacks, or runtime checked. Synthetic scenarios use actual prior frontier only.
import fs from "node:fs";
function audit(prior,obs){
 const need=(x,l)=>{if(!x)throw Error(l)},int=x=>Number.isSafeInteger(x)&&x>=0,sum=a=>a.reduce((s,n)=>s+n,0);
 const arr=(a,n)=>Array.isArray(a)&&a.length===n&&a.every(int);
 const canon=x=>Array.isArray(x)?`[${x.map(canon).join(",")}]`:x&&typeof x==="object"?`{${Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canon(x[k])).join(",")}}`:JSON.stringify(x);
 const eq=(a,b)=>canon(a)===canon(b);
 const scope=x=>["projection_authorized","original_scene_loaded","production","device","XAPK"].every(k=>x[k]===false);
 need(prior.run===47618283395&&prior.conclusion==="success"&&prior.cleanup_pass===true&&prior.independent_aggregate_pass===true,"prior_identity");
 const p=prior.observed;
 need(p.status==="OBSERVED_BOUNDED_ORIGINAL_FRONTIER_ATTRIBUTION"&&p.exact_prior_aggregate_replayed===true&&p.scene_count===3&&p.scene_aggregates.length===3&&scope(p),"prior_scope");
 need(scope(obs),"scope");
 if(obs.status==="INCONCLUSIVE_BOUNDED_ORIGINAL_HIERARCHY_RECIPROCITY_SAMPLE"){
   need(["prior","controls","pins","sample","final_pins"].includes(obs.failure_stage)&&!obs.whole_frontier_verified&&!obs.exact_prior_frontier_replayed,"inconclusive");
   return {classification:"INCONCLUSIVE",failure_stage:obs.failure_stage,runtime_verified:false};
 }
 need(obs.status==="OBSERVED_BOUNDED_ORIGINAL_HIERARCHY_RECIPROCITY_SAMPLE"&&obs.scene_count===3&&obs.max_pairs_per_scene===24&&obs.exact_prior_frontier_replayed===true&&obs.original_export_unchanged===true,"observation");
 need(["whole_frontier_verified","script_callback_safety_verified","external_resolution_verified","semantic_binding_verified","dispatch_executed"].every(k=>obs[k]===false),"strict_scope");
 const scenes=obs.scene_aggregates;
 need(Array.isArray(scenes)&&scenes.length===3&&eq(scenes.map(r=>canon(r.frontier_replay)).sort(),p.scene_aggregates.map(canon).sort()),"frontier_replay");
 const columns=["missing_header","stripped_header","wrong_class","invalid_document","parent_child_missing","parent_child_duplicate","child_father_mismatch","reciprocal"];
 const totals={candidate_pairs:0,selected_pairs:0,untested_candidate_pairs:0,distinct_documents_loaded:0,outcomes:Array(8).fill(0)};
 const seen=[];
 for(const row of scenes){
   const f=row.frontier_replay,q=row.sample,m=f.frontier_route_kind_matrix[3];
   need(arr(m,7)&&f.frontier_bodies_loaded===0&&sum(m)===f.frontier_origin_counts[3]&&m.every((n,i)=>i===1||i===6||n===0),"candidate_matrix");
   need(row.candidate_pairs===sum(m)&&row.candidate_pairs>=24&&int(row.candidate_parents)&&row.candidate_parents>=1&&row.candidate_parents<=Math.min(row.candidate_pairs,f.prior.visited),"candidate_population");
   need(row.selected_pairs===24&&row.selected_parents===Math.min(row.candidate_parents,24)&&arr(row.selected_child_header_counts,2)&&sum(row.selected_child_header_counts)===24&&row.untested_candidate_pairs===row.candidate_pairs-24,"selection_partition");
   need(q.pairs===24&&eq(q.outcome_columns,columns)&&arr(q.outcomes,8)&&sum(q.outcomes)===24&&scope(q)&&q.callback_safety_verified===false&&q.external_resolution_verified===false,"outcomes");
   // The discovering parent was parsed/visited, and route=3 requires Transform classes.
   // Stripped children may be selected but cannot be loaded or reciprocal.
   need(q.outcomes[0]===0&&q.outcomes[2]===0&&q.outcomes[1]<=m[6]&&24-q.outcomes[1]<=m[1],"header_consistency");
   need(q.distinct_documents_loaded===row.selected_parents+24-q.outcomes[1],"document_count");
   for(const k of ["candidate_pairs","selected_pairs","untested_candidate_pairs"])totals[k]+=row[k];
   totals.distinct_documents_loaded+=q.distinct_documents_loaded;
   q.outcomes.forEach((n,i)=>totals.outcomes[i]+=n);
   seen.push(row.candidate_pairs);
 }
 need(eq(seen.sort((a,b)=>a-b),[212,1939,4279])&&totals.candidate_pairs===6430&&totals.selected_pairs===72&&totals.untested_candidate_pairs===6358,"total_population");
 return {classification:"BOUNDED_SERIALIZED_RECIPROCITY_ONLY",...totals,reciprocal_pairs:totals.outcomes[7],nonreciprocal_or_unadmitted_pairs:72-totals.outcomes[7],all_selected_pairs_reciprocal:totals.outcomes[7]===72,whole_frontier_verified:false,projection_authorized:false,runtime_verified:false};
}
function controls(prior){
 const scope={projection_authorized:false,original_scene_loaded:false,production:false,device:false,XAPK:false};
 const obs={...scope,status:"OBSERVED_BOUNDED_ORIGINAL_HIERARCHY_RECIPROCITY_SAMPLE",scene_count:3,max_pairs_per_scene:24,exact_prior_frontier_replayed:true,original_export_unchanged:true,whole_frontier_verified:false,script_callback_safety_verified:false,external_resolution_verified:false,semantic_binding_verified:false,dispatch_executed:false,scene_aggregates:prior.observed.scene_aggregates.map(f=>({frontier_replay:f,candidate_pairs:f.frontier_origin_counts[3],candidate_parents:4,selected_pairs:24,selected_parents:4,selected_child_header_counts:[24,0],untested_candidate_pairs:f.frontier_origin_counts[3]-24,sample:{...scope,pairs:24,distinct_documents_loaded:28,outcome_columns:["missing_header","stripped_header","wrong_class","invalid_document","parent_child_missing","parent_child_duplicate","child_father_mismatch","reciprocal"],outcomes:[0,0,0,0,0,0,0,24],callback_safety_verified:false,external_resolution_verified:false}}))};
 let n=0;function good(o,p){if(!p(audit(prior,o)))throw Error("positive");n++}
 function bad(fn){let p=JSON.parse(JSON.stringify(prior)),o=JSON.parse(JSON.stringify(obs));fn(p,o);let failed=false;try{audit(p,o)}catch{failed=true}if(!failed)throw Error("negative");n++}
 good(obs,r=>r.reciprocal_pairs===72&&r.untested_candidate_pairs===6358&&!r.whole_frontier_verified);
 const partial=JSON.parse(JSON.stringify(obs));partial.scene_aggregates[0].sample.outcomes=[0,0,0,1,2,3,4,14];good(partial,r=>r.reciprocal_pairs===62&&r.nonreciprocal_or_unadmitted_pairs===10);
 good({...scope,status:"INCONCLUSIVE_BOUNDED_ORIGINAL_HIERARCHY_RECIPROCITY_SAMPLE",failure_stage:"sample"},r=>r.classification==="INCONCLUSIVE");
 bad((p,o)=>o.whole_frontier_verified=true);bad((p,o)=>o.projection_authorized=true);bad((p,o)=>o.scene_aggregates[0].frontier_replay.frontier_bodies_loaded=1);bad((p,o)=>o.scene_aggregates[0].candidate_pairs--);bad((p,o)=>o.scene_aggregates[0].selected_pairs=23);bad((p,o)=>o.scene_aggregates[0].selected_parents=3);bad((p,o)=>o.scene_aggregates[0].untested_candidate_pairs--);bad((p,o)=>o.scene_aggregates[0].sample.distinct_documents_loaded--);bad((p,o)=>o.scene_aggregates[0].sample.outcomes[7]--);bad((p,o)=>o.scene_aggregates[0].sample.outcomes=[0,1,0,0,0,0,0,23]);bad((p,o)=>o.scene_aggregates[0].sample.outcomes=[1,0,0,0,0,0,0,23]);bad((p,o)=>o.scene_aggregates[0].sample.outcome_columns.reverse());bad((p,o)=>o.scene_aggregates.pop());bad((p,o)=>o.scene_aggregates[0].sample.callback_safety_verified=true);bad((p,o)=>o.scene_aggregates[0].selected_child_header_counts=[23,0]);return n;
}
const a=process.argv.slice(2);if(a.length!==2)throw Error("usage: prior.json observed.json OR --controls prior.json");const read=x=>JSON.parse(fs.readFileSync(x,"utf8"));console.log(JSON.stringify(a[0]==="--controls"?{controls:controls(read(a[1]))}:audit(read(a[0]),read(a[1]))));
