// Independent aggregate audit. Synthetic coordinate repetition is not general calibration.
import fs from "node:fs";
const need=(v,k)=>{if(!v)throw Error(k)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),sum=a=>a.reduce((s,v)=>s+v,0);
const tags={vertex:4,fragment:8};
function decode(i){need(Number.isInteger(i)&&i>=0&&i<2**32,"uint32");return {tag:i>>>24,set:(i>>>16)&255,binding:i&65535}}
function audit(a){
 const [wr,w,wp,gr,g,gp]=a;
 need(wr.run_id===47650538856&&wr.job_id===146085330914&&wr.head_sha==="c10dc8b15fa1d5621c8c5629d45b418d3edf27d6"&&wr.conclusion==="success"&&eq(wr.observation,w),"wm_receipt");
 need(wp.run_id===47649570387&&wp.conclusion==="success"&&wp.observation.training_observations===0&&wp.observation.held_out_observations===0,"wm_prior");
 need(w.status==="OBSERVED_AUTHORED_CBUFFER_TYPE_ORACLE"&&w.old_aggregate_reproduced===true&&w.measurement_complete===true&&["actual_uniform_delivery_verified","game_runtime","original_source_accessed","physical_phone","source_binding_calibrated","white_mesh_repair_verified","XAPK"].every(k=>w[k]===false),"wm_scope");
 const labels=["raw_default","binding_control","shared_control","samplerless_control"];
 need(eq(w.lanes.map(x=>x.label),labels),"lanes");
 const coords=new Set(),distinct=new Set();let scalar=0,matrix=0,obs=0,changed=0;
 for(let i=0;i<4;i++){
  const l=w.lanes[i];need(l.tables.length===3&&l.tables.every(x=>eq(x,l.tables[0])),"repeated_tables");
  for(const t of l.tables){
   need(eq(t.counts,{authored_offset_equals_compiled:i===0||i===3?3:0,expected:7,independent_scalar_vector_groups:2,metadata_offset_equals_compiled:6,offset_corroborated_groups:2,unique_type_candidate:6,unsupported_matrix:1}),"type_census");
   need(t.rows.length===7&&new Set(t.rows.map(r=>r.name)).size===7,"rows");
   const memberIds=new Set();
   for(const r of t.rows){
    if(r.type==="mat4"){
     need(r.type_candidates===0&&r.compiled_member===undefined,"matrix_not_admitted");
     const m=t.compiled_direct_members[r.stage].filter(z=>z.offset===r.metadata_offset&&z.type==="vec4"&&eq(z.array,[4])&&z.array_stride===16);
     need(m.length===1,"matrix_shape_candidate");matrix++;continue;
    }
    const m=r.compiled_member;
    need(r.type_candidates===1&&m&&m.type===r.type&&eq(m.array,[])&&m.offset===r.metadata_offset,"scalar_vector_exact");
    const matching=t.compiled_direct_members[r.stage].filter(z=>z.type===r.type&&eq(z.array,[]));
    need(matching.length===1&&eq(m,matching[0]),"independent_member");
    const id=[r.stage,m.set,m.binding,m.offset].join(":");need(!memberIds.has(id),"unique_member");memberIds.add(id);
    distinct.add([i,r.name].join(":"));scalar++;changed+=r.authored_offset!==m.offset;
   }
   need(t.independent_group_candidates.length===2&&t.offset_corroborated_observations.length===2,"groups");
   for(const x of t.offset_corroborated_observations){
    need(tags[x.stage]!==undefined&&eq(decode(x.index),{tag:tags[x.stage],set:x.set,binding:x.binding}),"candidate_stage_tag");
    const members=t.rows.filter(r=>r.stage===x.stage&&r.compiled_member);
    need(members.length===3&&members.every(r=>r.compiled_member.set===x.set&&r.compiled_member.binding===x.binding),"coordinate_join");
    coords.add([x.stage,x.set,x.binding,x.index].join(":"));obs++;
   }
  }
 }
 need(scalar===72&&distinct.size===24&&matrix===12&&obs===24&&changed===54&&coords.size===2,"observation_cardinality");
 need(eq([...coords].sort(),["fragment:1:0:134283264","vertex:1:1:67174401"]),"fixed_coords");
 for(const [k,n] of [["combined",2],["vertex",1],["fragment",1]])need(eq(w.heldout_binding_calibration[k],{complete:true,distinct_coordinates:n,heldout_formats:[],heldout_observations:n*9,heldout_tags:[],training_formats:[],training_observations:n*3,training_tags:[]}),"prior_encoding_negative");
 need(gp.run===47649657704&&gp.conclusion==="success"&&sum(gp.controls_passed)===336,"gt_prior");
 need(gr.run===47650628599&&gr.job===146085599470&&gr.head==="b142378dd4768242e0893205d23ee8742559b2fc"&&gr.conclusion==="success"&&sum(gr.controls_passed)===343&&gr.cleanup_pass===true&&eq(gr.authenticated_providers_before_after,[151,151])&&eq(gr.observed,g),"gt_receipt");
 const {weight_sources_diagnostic:d,...rest}=g;
 need(eq(rest,gp.observed)&&g.providers_read===151&&["actual_sh_values_verified","device","method_signature_resolution_verified","production","runtime_reachability_verified","scene_association_verified","XAPK"].every(k=>g[k]===false),"gt_replay_scope");
 need(d.distinct_callers===1&&d.distinct_field_defs===1&&d.distinct_owner_types===1&&d.distinct_time_refs===1&&eq(d.sites.map(x=>x.focus),[3,4,5]),"gt_identity");
 const expected={field:2,field_serialization:3,local_stores:1,receiver:3,store_outcomes:[0,0,1,0,0],store_roles:[0,0,2,0,0,0,0,0,0,0,0,0],store_terminal_kinds:[0,0,0,0,0,2,0,0,0,0],store_typed:[0,0,2,0],time:1};
 need(d.sites.every(x=>eq(x.sources,expected)),"source_roles");
 return {wm:{classification:"STAGE_TYPE_ORACLE_TAG_HYPOTHESIS_TWO_COORDINATES_ONLY",scalar_vector_matches_per_fixture:6,scalar_vector_fixture_rows:24,repeated_scalar_vector_observations:72,matrix_shape_candidates:12,tag_observations:24,distinct_stage_coordinates:2,general_encoding_proven:false},gt:{classification:"STATIC_DELTATIME_THIS_FIELD_AND_TARGET_TERMINAL_ROLES",delta_time_sites:3,distinct_weight_fields:1,exact_this_receivers:3,typed_target_terminal_observations:6,live_values_verified:false}};
}
function controls(a){audit(a);let n=1;const bad=f=>{const b=JSON.parse(JSON.stringify(a));f(b);let fail=false;try{audit(b)}catch{fail=true}need(fail,"negative");n++};const wm=(b,f)=>{f(b[1]);b[0].observation=b[1]},gt=(b,f)=>{f(b[4]);b[3].observed=b[4]};
 bad(b=>wm(b,o=>o.source_binding_calibrated=true));bad(b=>wm(b,o=>o.lanes[0].tables[0].rows[0].compiled_member.offset++));bad(b=>wm(b,o=>o.lanes[0].tables[0].compiled_direct_members.vertex[3].array_stride=8));bad(b=>wm(b,o=>o.lanes[0].tables[0].offset_corroborated_observations[0].index++));bad(b=>wm(b,o=>o.lanes[0].tables[0].counts.unsupported_matrix=0));bad(b=>wm(b,o=>o.heldout_binding_calibration.combined.distinct_coordinates=24));bad(b=>gt(b,o=>o.weight_sources_diagnostic.distinct_field_defs=3));bad(b=>gt(b,o=>o.weight_sources_diagnostic.sites[0].sources.time=2));bad(b=>gt(b,o=>o.weight_sources_diagnostic.sites[1].sources.receiver=2));bad(b=>gt(b,o=>o.weight_sources_diagnostic.sites[2].sources.store_typed=[0,0,1,1]));bad(b=>gt(b,o=>o.actual_sh_values_verified=true));bad(b=>b[3].controls_passed.pop());return n;}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;
if(files.length!==6)throw Error("usage: [--controls] wm-receipt.json wm-official.json prior-wm.json gt-receipt.json gt-official.json prior-gt.json");
const a=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));console.log(JSON.stringify(test?{controls:controls(a)}:audit(a)));
