// Independent aggregate matrix audit, not private source replay.
// Authenticated external run/job/artifact evidence required separately.
import fs from "node:fs";
function audit(prior,now){
 const need=(x,l)=>{if(!x)throw Error(l)},sum=a=>a.reduce((s,n)=>s+n,0),int=n=>Number.isSafeInteger(n)&&n>=0;
 const arr=(a,n)=>Array.isArray(a)&&a.length===n&&a.every(int);
 const canon=x=>Array.isArray(x)?`[${x.map(canon).join(",")}]`:x!==null&&typeof x==="object"?`{${Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canon(x[k])).join(",")}}`:JSON.stringify(x);
 const eq=(a,b)=>canon(a)===canon(b);
 const p=prior.observed,o=now.observed;
 need(prior.run===47615118116&&prior.conclusion==="success"&&prior.cleanup_pass===true&&prior.independent_aggregate_pass===true,"prior_identity");
 need(now.run===47618283395&&now.prior_run===prior.run&&now.prior_receipt_blob==="2e681ba6ccf87c5f66a32132ce7cbea3bd2420f0"&&now.conclusion==="success"&&now.cleanup_pass===true&&now.independent_aggregate_pass===true&&now.controls_passed===16,"actual_identity");
 for(const x of [p,o])need(x.scene_count===3&&x.reference_rows===9&&x.max_nodes===64&&x.max_depth===3&&x.original_export_unchanged===true&&["XAPK","device","production","projection_authorized","original_scene_loaded","script_callback_safety_verified","semantic_binding_verified","dispatch_executed","external_resolution_verified"].every(k=>x[k]===false),"scope");
 need(p.status==="OBSERVED_BOUNDED_ORIGINAL_SCENE_DEPENDENCY_CLOSURE"&&o.status==="OBSERVED_BOUNDED_ORIGINAL_FRONTIER_ATTRIBUTION"&&o.exact_prior_aggregate_replayed===true,"status");
 need(eq(o.route_columns,["component_owner","gameobject_component","transform_parent","transform_child","structural_shape_or_target_unadmitted","other_local"])&&eq(o.kind_columns,["gameobject","transform","monobehaviour","mesh_renderer_filter","other_supported","unsupported","stripped"]),"columns");
 need(p.scene_aggregates.length===3&&o.scene_aggregates.length===3&&eq(p.scene_aggregates.map(canon).sort(),o.scene_aggregates.map(s=>canon(s.prior)).sort()),"prior_scene_join");
 const kinds=Array(7).fill(0),origins=Array(6).fill(0),first=Array(6).fill(0),local=Array(6).fill(0);let discovered=0,visited=0,frontier=0;
 for(const s of o.scene_aggregates){
  const q=s.prior,m=s.frontier_route_kind_matrix;
  need(arr(s.local_route_counts,6)&&arr(s.first_discovery_route_counts,6)&&arr(s.frontier_origin_counts,6)&&arr(s.frontier_kind_counts,7)&&Array.isArray(m)&&m.length===6&&m.every(x=>arr(x,7)),"matrix_shape");
  need([q.visited,q.discovered,q.frontier,q.seeds,q.local_edges,q.already_discovered_local_edges,q.missing_local_edges].every(int)&&q.visited<=64&&q.discovered===q.visited+q.frontier&&q.discovered===q.seeds+q.local_edges-q.already_discovered_local_edges,"prior_arithmetic");
  need(sum(q.depth_counts)===q.visited&&q.depth_counts.length<=4&&sum(q.outcomes)===q.visited&&q.local_closure_complete===false&&q.frontier>0,"prior_partition");
  need(sum(s.local_route_counts)===q.local_edges&&sum(s.first_discovery_route_counts)===q.discovered-q.seeds&&sum(s.frontier_origin_counts)===q.frontier&&sum(s.frontier_kind_counts)===q.frontier&&s.frontier_bodies_loaded===0,"route_partition");
  for(let i=0;i<6;i++){
    need(sum(m[i])===s.frontier_origin_counts[i]&&s.frontier_origin_counts[i]<=s.first_discovery_route_counts[i]&&s.first_discovery_route_counts[i]<=s.local_route_counts[i],"matrix_row");
    if(i===0)need(m[i].every((n,j)=>j===0||j===6||n===0),"owner_class");
    if(i===2||i===3)need(m[i].every((n,j)=>j===1||j===6||n===0),"transform_class");
    origins[i]+=s.frontier_origin_counts[i];first[i]+=s.first_discovery_route_counts[i];local[i]+=s.local_route_counts[i];
  }
  for(let j=0;j<7;j++){need(sum(m.map(r=>r[j]))===s.frontier_kind_counts[j],"matrix_column");kinds[j]+=s.frontier_kind_counts[j]}
  discovered+=q.discovered;visited+=q.visited;frontier+=q.frontier;
 }
 need(now.totals.frontier===frontier&&eq(now.totals.frontier_kind_counts,kinds)&&eq(now.totals.frontier_origin_counts,origins)&&now.totals.frontier_bodies_loaded===0,"totals");
 return {classification:"BOUNDED_FRONTIER_ATTRIBUTION_ONLY",discovered,visited,frontier,kinds,origins,first,local,untested_transform_child_frontier:origins[3],frontier_bodies_loaded:0,projection_authorized:false,runtime_verified:false};
}
function controls(prior,now){
 const good=audit(prior,now);if(good.frontier!==6520||good.untested_transform_child_frontier!==6430)throw Error("actual");
 const bads=[(p,n)=>n.observed.projection_authorized=true,(p,n)=>n.observed.scene_aggregates[0].frontier_bodies_loaded=1,(p,n)=>n.observed.scene_aggregates[0].frontier_route_kind_matrix[3][1]--,(p,n)=>n.observed.scene_aggregates[0].local_route_counts[0]--,(p,n)=>n.observed.scene_aggregates[0].prior.discovered++,(p,n)=>n.totals.frontier--,(p,n)=>n.observed.scene_aggregates[0].first_discovery_route_counts[3]--,(p,n)=>n.observed.scene_aggregates[0].frontier_kind_counts[1]--,(p,n)=>n.observed.kind_columns.reverse(),(p,n)=>n.prior_receipt_blob="wrong",(p,n)=>n.observed.exact_prior_aggregate_replayed=false];
 let pass=1;for(const f of bads){let p=JSON.parse(JSON.stringify(prior)),n=JSON.parse(JSON.stringify(now));f(p,n);let reject=false;try{audit(p,n)}catch{reject=true}if(!reject)throw Error("negative_control");pass++}return pass;
}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;if(files.length!==2)throw Error("usage: [--controls] prior.json frontier.json");const [p,n]=files.map(x=>JSON.parse(fs.readFileSync(x,"utf8")));console.log(JSON.stringify(test?{controls:controls(p,n)}:audit(p,n)));
