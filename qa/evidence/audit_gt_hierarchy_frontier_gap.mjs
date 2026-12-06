// Exact historical bounded original G4 frontier audit; no extrapolation or runtime proof.
import fs from "node:fs";
function audit(p,o){
 const need=(x,l)=>{if(!x)throw Error(l)},sum=a=>a.reduce((x,y)=>x+y,0),nat=x=>Number.isSafeInteger(x)&&x>=0;
 const can=x=>Array.isArray(x)?`[${x.map(can).join(",")}]`:x&&typeof x==="object"?`{${Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")}}`:JSON.stringify(x);
 const eq=(a,b)=>can(a)===can(b),vec=(a,n)=>Array.isArray(a)&&a.length===n&&a.every(nat);
 need(p.run===47620687331&&p.conclusion==="success"&&p.independent_aggregate_pass===true&&p.cleanup_pass===true&&eq(p.totals.outcomes,[0,0,0,0,0,0,0,72]),"prior");
 need(o.status==="OBSERVED_BOUNDED_ORIGINAL_NONCHILD_AND_PARENT_GAP"&&o.scene_count===3&&o.max_batch_pairs===24&&o.exact_prior_sample_replayed===true&&o.original_export_unchanged===true,"status");
 need(["XAPK","device","dispatch_executed","external_resolution_verified","original_scene_loaded","production","projection_authorized","script_callback_safety_verified","semantic_binding_verified","whole_frontier_verified"].every(k=>o[k]===false),"scope");
 need(eq(o.ownership_outcome_columns,["missing_header","stripped_header","wrong_class","invalid_document","owner_mismatch","component_missing","component_duplicate","reciprocal"])&&eq(o.hierarchy_outcome_columns,["missing_header","stripped_header","wrong_class","invalid_document","parent_child_missing","parent_child_duplicate","child_father_mismatch","reciprocal"]),"labels");
 need(o.scene_aggregates.length===3&&p.observed.scene_aggregates.length===3,"scene_count");
 let t={candidate_pairs:0,candidate_parents:0,prior_sample_pairs:0,prior_sample_parents:0,new_gap_pairs:0,new_gap_reciprocal:0,untested_child_pairs:0,nonchild_rows:0,nonchild_reciprocal:0,nonchild_invalid:0,unavailable_endpoint_documents:0,nonchild_endpoint_documents_loaded:0,retained_unadmitted:0};
 const used=new Set(),routes=[0,0,0];
 for(const s of o.scene_aggregates){
   const matches=p.observed.scene_aggregates.map((v,i)=>({v,i})).filter(x=>eq(x.v.frontier_replay,s.frontier_replay));
   need(matches.length===1&&!used.has(matches[0].i),"exact_frontier_replay");used.add(matches[0].i);const q=matches[0].v;
   need(s.candidate_pairs===q.candidate_pairs&&s.candidate_parents===q.candidate_parents&&s.prior_sample_pairs===q.selected_pairs&&s.prior_sample_parents===q.selected_parents,"prior_population");
   need(s.new_gap_pairs===s.candidate_parents-s.prior_sample_parents&&vec(s.new_gap_outcomes,8)&&sum(s.new_gap_outcomes)===s.new_gap_pairs&&s.new_gap_outcomes[7]===s.new_gap_pairs,"gap");
   need(s.new_gap_endpoint_documents_loaded===2*s.new_gap_pairs&&s.untested_child_pairs===s.candidate_pairs-s.prior_sample_pairs-s.new_gap_pairs,"remaining");
   const n=s.nonchild,f=s.frontier_replay.frontier_origin_counts;
   need(eq(n.route_counts,f.slice(0,3))&&eq(n.retained_unadmitted,f.slice(4))&&n.outcomes.length===3&&n.outcomes.every(a=>vec(a,8))&&n.outcomes.every((a,i)=>sum(a)===n.route_counts[i]),"nonchild_partition");
   const total=sum(n.route_counts),batches=Array.from({length:Math.ceil(total/24)},(_,i)=>Math.min(24,total-i*24));
   need(eq(n.batch_sizes,batches)&&nat(n.distinct_endpoint_documents_loaded)&&nat(n.unavailable_endpoint_documents)&&n.distinct_endpoint_documents_loaded+n.unavailable_endpoint_documents<=2*total,"batch_endpoint_bound");
   const reciprocal=sum(n.outcomes.map(x=>x[7])),invalid=sum(n.outcomes.map(x=>x[3]));
   need(reciprocal+invalid===total,"outcomes");
   need(n.unavailable_endpoint_documents<=invalid*2,"unavailable_bound");
   for(const k of ["candidate_pairs","candidate_parents","prior_sample_pairs","prior_sample_parents","new_gap_pairs","untested_child_pairs"])t[k]+=s[k];
   t.new_gap_reciprocal+=s.new_gap_outcomes[7];t.nonchild_rows+=total;t.nonchild_reciprocal+=reciprocal;t.nonchild_invalid+=invalid;t.unavailable_endpoint_documents+=n.unavailable_endpoint_documents;t.nonchild_endpoint_documents_loaded+=n.distinct_endpoint_documents_loaded;t.retained_unadmitted+=sum(n.retained_unadmitted);
   n.route_counts.forEach((v,i)=>routes[i]+=v);
 }
 need(eq(routes,[32,18,32])&&t.candidate_pairs===6430&&t.candidate_parents===57&&t.prior_sample_pairs===72&&t.prior_sample_parents===56&&t.new_gap_pairs===1&&t.new_gap_reciprocal===1&&t.untested_child_pairs===6357&&t.nonchild_rows===82&&t.nonchild_reciprocal===81&&t.nonchild_invalid===1&&t.unavailable_endpoint_documents===1&&t.retained_unadmitted===8,"totals");
 need(t.candidate_pairs+t.nonchild_rows+t.retained_unadmitted===6520,"frontier_total");
 return {classification:"BOUNDED_SERIALIZED_NONCHILD_AND_PARENT_GAP_ONLY",...t,route_counts:routes,represented_parent_groups:t.prior_sample_parents+t.new_gap_pairs,new_reciprocal_pairs:t.new_gap_reciprocal+t.nonchild_reciprocal,total_sampled_reciprocal_pairs:t.prior_sample_pairs+t.new_gap_reciprocal+t.nonchild_reciprocal,whole_frontier_verified:false,original_scene_loaded:false,game_repair_verified:false};
}
function controls(p,o){
 let n=0;const a=audit(p,o);if(a.new_reciprocal_pairs!==82||a.total_sampled_reciprocal_pairs!==154)throw Error("positive");n++;
 const bad=fn=>{const x=JSON.parse(JSON.stringify(p)),y=JSON.parse(JSON.stringify(o));fn(x,y);let fail=false;try{audit(x,y)}catch{fail=true}if(!fail)throw Error("negative");n++};
 bad((x,y)=>y.scene_aggregates[0].nonchild.outcomes[1][3]=0);
 bad((x,y)=>{const a=y.scene_aggregates[0].nonchild.outcomes[1];a[3]=0;a[7]++});
 bad((x,y)=>y.scene_aggregates[0].nonchild.unavailable_endpoint_documents=0);
 bad((x,y)=>y.scene_aggregates[1].new_gap_pairs=0);
 bad((x,y)=>y.scene_aggregates[1].untested_child_pairs++);
 bad((x,y)=>y.scene_aggregates[1].new_gap_outcomes[7]=0);
 bad((x,y)=>y.scene_aggregates[0].nonchild.batch_sizes=[34]);
 bad((x,y)=>y.scene_aggregates[0].nonchild.retained_unadmitted[0]++);
 bad((x,y)=>y.scene_aggregates[0].frontier_replay.frontier_origin_counts[0]++);
 bad((x,y)=>y.scene_aggregates[0]=y.scene_aggregates[1]);
 bad((x,y)=>y.scene_aggregates[2].nonchild.distinct_endpoint_documents_loaded=39);
 bad((x,y)=>y.projection_authorized=true);
 bad((x,y)=>y.original_scene_loaded=true);
 bad((x,y)=>y.whole_frontier_verified=true);
 bad(x=>x.totals.outcomes[7]--);
 return n;
}
const a=process.argv.slice(2),t=a[0]==="--controls",p=t?a.slice(1):a;if(p.length!==2)throw Error("usage: [--controls] prior.json observed.json");const [prior,observed]=p.map(x=>JSON.parse(fs.readFileSync(x,"utf8")));console.log(JSON.stringify(t?{controls:controls(prior,observed)}:audit(prior,observed)));
