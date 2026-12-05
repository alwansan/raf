// Aggregate-only gate for WM01 fresh nonanchor second-shader samples.
// Run: node qa/android-visual-validation/audit_wm_nonanchor_payload.mjs --self-test
// Or pass a retained receipt JSON (observation wrapper or aggregate).
// An optional sample.hierarchy object must be the full anonymous hierarchy.compare output.
// This tool never establishes raw file identity, actual Android raster or game repair.
import {readFileSync} from 'node:fs';
function audit(q) {
 let checks=0;
 const need=(ok,label)=>{if(!ok)throw Error(label);checks++};
 const nat=n=>Number.isSafeInteger(n)&&n>=0;
 const positive=n=>nat(n)&&n>0;
 const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const sum=x=>Object.values(x).reduce((a,b)=>a+b,0);
 const exactKeys=(x,ks)=>x&&typeof x==="object"&&!Array.isArray(x)&&same(Object.keys(x).sort(),ks.slice().sort());
 need(q.status==="OBSERVED_NEW_SECOND_SHADER_SAMPLE_GRAPH_AND_PAYLOAD"&&q.phase==="complete","terminal scope");
 for(const k of ["game_runtime","white_mesh_repair_verified","original_payload_exported","production_modified","XAPK","full_mip_runtime_parity"])need(q[k]===false,"negative scope "+k);
 for(const k of ["new_sample_input_verified","new_sample_input_rehashed","new_same_instance_trace_exact","source_owners_rehashed"])need(q[k]===true,"input "+k);
 need(q.new_export_child_exit===0,"export exit");
 const n=q.selected_new_graphs,t=q.selected_new_textures;
 need(nat(n)&&n>=2&&n<=4&&q.selected_new_materials===n&&q.selected_new_meshes===n,"distinct selected counts");
 need(positive(t)&&t<=24&&positive(q.selected_source_texture_mips)&&q.selected_source_texture_mips>=t&&positive(q.selected_source_texture_bytes)&&q.selected_source_texture_bytes<=128*1024**2,"texture budget");
 need(nat(q.selected_provider_count)&&q.selected_provider_count<=6&&q.authenticated_sample_providers===q.selected_provider_count&&nat(q.selected_provider_bytes)&&q.selected_provider_bytes<=4804912896,"provider budget");
 need((q.selected_provider_count===0)===(q.selected_provider_bytes===0),"provider zero relation");
 need(positive(q.selected_serialized_owners)&&positive(q.selected_serialized_bytes)&&q.selected_serialized_bytes<=1024**3,"serialized budget");
 need(nat(q.source_descriptor_pairs_examined)&&q.source_descriptor_pairs_examined<=128&&q.source_descriptor_pairs_examined>=n&&nat(q.source_descriptor_pairs_admitted)&&q.source_descriptor_pairs_admitted>=n&&q.source_descriptor_pairs_admitted<=q.source_descriptor_pairs_examined,"descriptor partition");
 need(nat(q.source_new_single_slot_pairs_in_anchor_scene)&&q.source_new_single_slot_pairs_in_anchor_scene>=q.source_descriptor_pairs_examined,"source population");
 need(same(q.source_materials_by_shader,[5,674])&&q.source_material_objects_scanned===1556&&q.source_scope_scene_owners_scanned===40&&q.source_scope_resource_owners_scanned===42,"pinned source scope");
 need(q.source_sample_hierarchy_admitted===n&&exactKeys(q.source_sample_hierarchy_failure_types,[]),"source hierarchy admission");
 const depthMap=q.source_sample_hierarchy_depths;
 need(depthMap&&Object.entries(depthMap).every(([k,v])=>/^[1-9][0-9]*$/.test(k)&&+k<=256&&positive(v))&&sum(depthMap)===n,"source depth histogram");
 need(q.sample_renderer_mesh_trace_counts?.unique_physical===3*n&&q.sample_renderer_mesh_trace_counts?.alias_rejected===0,"trace partition");
 need(q.sample_texture_targets_traced===t&&q.sample_texture_targets_physical===t&&q.sample_texture_top_exact===t,"texture coverage");
 let sem=q.sample_texture_top_semantics;
 need(sem&&Object.keys(sem).length>0&&Object.entries(sem).every(([k,v])=>["RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH"].includes(k)&&positive(v))&&sum(sem)===t&&positive(q.sample_texture_pixel_coordinates),"texture semantic population");
 need(Array.isArray(q.sample_observations)&&q.sample_observations.length===n&&q.sample_payload_and_graph_exact===n,"sample population");
 let totals={meshFields:0,localVectors:0,exactLocalVectors:0,nonnull:0,null:0,uv:0,worldWithinTolerance:0,reportedCompleteHierarchy:0};
 let observedDepths={};const rows=[];
 for(const [i,r] of q.sample_observations.entries()){
   for(const k of ["graph_exact","material_exact","mesh_exact","texture_top_exact"])need(r[k]===true,"sample "+i+" "+k);
   need(r.mesh_geometry_fields===10&&r.mesh_geometry_matched_fields===10,"mesh fields "+i);
   const s=r.material_slot_counts;
   need(s&&nat(s.nonnull_pointer_uv_physical_exact)&&nat(s.null_exact)&&s.uv_exact===9&&s.nonnull_pointer_uv_physical_exact+s.null_exact===9&&s.extra_slots===0&&s.missing_slots===0,"saved slots "+i);
   const e=r.hierarchy_local_vectors_expected,x=r.hierarchy_local_vectors_exact,w=r.hierarchy_world_within_tolerance;
   // Missing legacy hierarchy measurements are not payload success failures, but never pass hierarchy admission.
   const any=[e,x,w].some(v=>v!==undefined);
   let state="HIERARCHY_OBSERVATION_ABSENT";
   if(any){
     need(positive(e)&&e%3===0&&e<=768&&nat(x)&&x<=e&&typeof w==="boolean","hierarchy population "+i);
     const depth=e/3;observedDepths[depth]=(observedDepths[depth]||0)+1;
     totals.localVectors+=e;totals.exactLocalVectors+=x;totals.worldWithinTolerance+=Number(w);
     state=!w?"WORLD_TOLERANCE_NOT_MET":x<e?"LOCAL_VECTOR_DRIFT_UNCLASSIFIED":"EXACT_LOCAL_COUNTS_BUT_FULL_CHAIN_UNREPORTED";
   }
   // Optional future producer field: full anonymous output from hierarchy.compare.
   // This does not substitute for an actual same-instance runtime observation.
   if(r.hierarchy!==undefined){
     const h=r.hierarchy;
     need(any&&h&&h.status==="MEASURED"&&h.source_chain_depth===e/3&&positive(h.export_chain_depth)&&h.export_chain_depth<=256,"detailed hierarchy depths "+i);
     for(const k of ["depth_exact","active_hierarchy_exact","layer_exact","world_matrix_measured","world_matrix_within_tolerance","exported_world_transform_verified","independent_ancestor_source_id_trace","unity_runtime_world_verified"])need(typeof h[k]==="boolean","detailed hierarchy flag "+i+" "+k);
     need(h.depth_exact===(h.source_chain_depth===h.export_chain_depth)&&h.local_trs_vectors_exact===x&&h.local_trs_vectors_expected===e&&h.world_matrix_within_tolerance===w,"hierarchy summary agreement "+i);
     need(!w||h.world_matrix_measured,"unmeasured world "+i);
     need(h.depth_exact||x===0,"depth mismatch count "+i);
     const complete=h.depth_exact&&h.active_hierarchy_exact&&h.layer_exact&&h.world_matrix_measured&&w&&x===e;
     need(h.exported_world_transform_verified===complete,"derived hierarchy gate "+i);
     need(h.independent_ancestor_source_id_trace===false&&h.unity_runtime_world_verified===false,"source-only hierarchy scope "+i);
     if(complete){totals.reportedCompleteHierarchy++;state="EXACT_SERIALIZED_HIERARCHY_REPORTED";}
     else state="SERIALIZED_HIERARCHY_NOT_EXACT";
   }
   totals.meshFields+=10;totals.nonnull+=s.nonnull_pointer_uv_physical_exact;totals.null+=s.null_exact;totals.uv+=s.uv_exact;
   rows.push({sample:i,hierarchyState:state,localVectorsExpected:e??null,localVectorsExact:x??null,worldWithinTolerance:w??null});
 }
 for(const [d,count] of Object.entries(observedDepths))need(count<=(depthMap[d]||0),"hierarchy depth histogram "+d);
 need(totals.nonnull>=t&&totals.uv===9*n&&totals.nonnull+totals.null===totals.uv,"texture slot totals");
 return {checks,sourceExportPayloadAggregateAdmitted:true,selectedGraphs:n,textureTopTargets:t,totals,rows,serializedHierarchyAggregateAdmitted:totals.reportedCompleteHierarchy===n,localVectorDrift:totals.localVectors-totals.exactLocalVectors,rawPayloadIndependentlyVerified:false,actualRuntimeWorldVerified:false,fullMipRuntimeParityVerified:false,androidRasterRepairVerified:false,originalGameRepairVerified:false};
}
function fixture(){
 const row=()=>({graph_exact:true,material_exact:true,mesh_exact:true,texture_top_exact:true,mesh_geometry_fields:10,mesh_geometry_matched_fields:10,material_slot_counts:{nonnull_pointer_uv_physical_exact:3,null_exact:6,uv_exact:9,extra_slots:0,missing_slots:0},hierarchy_local_vectors_expected:21,hierarchy_local_vectors_exact:20,hierarchy_world_within_tolerance:true});
 return {status:"OBSERVED_NEW_SECOND_SHADER_SAMPLE_GRAPH_AND_PAYLOAD",phase:"complete",game_runtime:false,white_mesh_repair_verified:false,original_payload_exported:false,production_modified:false,XAPK:false,full_mip_runtime_parity:false,new_sample_input_verified:true,new_sample_input_rehashed:true,new_same_instance_trace_exact:true,source_owners_rehashed:true,new_export_child_exit:0,selected_new_graphs:2,selected_new_materials:2,selected_new_meshes:2,selected_new_textures:6,selected_source_texture_mips:12,selected_source_texture_bytes:1024,selected_provider_count:1,authenticated_sample_providers:1,selected_provider_bytes:2048,selected_serialized_owners:2,selected_serialized_bytes:4096,source_descriptor_pairs_examined:2,source_descriptor_pairs_admitted:2,source_new_single_slot_pairs_in_anchor_scene:2,source_materials_by_shader:[5,674],source_material_objects_scanned:1556,source_scope_scene_owners_scanned:40,source_scope_resource_owners_scanned:42,source_sample_hierarchy_admitted:2,source_sample_hierarchy_failure_types:{},source_sample_hierarchy_depths:{"7":2},sample_renderer_mesh_trace_counts:{unique_physical:6,alias_rejected:0},sample_texture_targets_traced:6,sample_texture_targets_physical:6,sample_texture_top_exact:6,sample_texture_top_semantics:{RAW_MATCH:4,SOURCE_DECLARED_UNPACK_MATCH:2},sample_texture_pixel_coordinates:256,sample_payload_and_graph_exact:2,sample_observations:[row(),row()]};
}
function selfTest(){
 const results=[];
 function run(name,mutate,expected){
   const q=fixture();mutate(q);
   try{const a=audit(q);results.push({name,pass:expected!=="reject"&&a.serializedHierarchyAggregateAdmitted===(expected==="complete")});}
   catch(e){results.push({name,pass:expected==="reject",error:expected==="reject"?undefined:e.message});}
 }
 function full(r){r.hierarchy_local_vectors_exact=21;r.hierarchy={status:"MEASURED",source_chain_depth:7,export_chain_depth:7,depth_exact:true,active_hierarchy_exact:true,layer_exact:true,world_matrix_measured:true,world_matrix_within_tolerance:true,local_trs_vectors_exact:21,local_trs_vectors_expected:21,exported_world_transform_verified:true,independent_ancestor_source_id_trace:false,unity_runtime_world_verified:false};}
 run("payload pass does not imply hierarchy pass",()=>{},"partial");
 run("missing hierarchy observations remain unadmitted",q=>{for(const r of q.sample_observations){delete r.hierarchy_local_vectors_expected;delete r.hierarchy_local_vectors_exact;delete r.hierarchy_world_within_tolerance}},"partial");
 run("exact legacy local counts still insufficient",q=>q.sample_observations.forEach(r=>r.hierarchy_local_vectors_exact=21),"partial");
 run("full exact serialized reports",q=>q.sample_observations.forEach(full),"complete");
 run("one full report insufficient",q=>full(q.sample_observations[0]),"partial");
 run("false hierarchy flag",q=>{q.sample_observations.forEach(full);q.sample_observations[0].hierarchy.layer_exact=false},"reject");
 run("declared mismatch not admitted",q=>{q.sample_observations.forEach(full);let h=q.sample_observations[0].hierarchy;h.layer_exact=false;h.exported_world_transform_verified=false},"partial");
 run("unmeasured world",q=>{q.sample_observations.forEach(full);q.sample_observations[0].hierarchy.world_matrix_measured=false},"reject");
 run("invalid local count",q=>q.sample_observations[0].hierarchy_local_vectors_exact=22,"reject");
 run("impossible depth population",q=>q.source_sample_hierarchy_depths={"9":2},"reject");
 run("missing texture",q=>q.sample_texture_top_exact=5,"reject");
 run("bad semantic partition",q=>q.sample_texture_top_semantics.RAW_MATCH=5,"reject");
 run("misleading pixel semantics",q=>q.sample_texture_top_semantics={RAW_MATCH:5,SEMANTIC_UNPROVED:1},"reject");
 run("missing saved slot",q=>q.sample_observations[1].material_slot_counts.null_exact=5,"reject");
 run("mesh mismatch",q=>q.sample_observations[1].mesh_geometry_matched_fields=9,"reject");
 run("provider not authenticated",q=>q.authenticated_sample_providers=0,"reject");
 run("aliased graph",q=>q.sample_renderer_mesh_trace_counts.alias_rejected=1,"reject");
 run("partial terminal aggregate",q=>q.sample_payload_and_graph_exact=1,"reject");
 run("no false runtime claim",q=>q.game_runtime=true,"reject");
 run("no full mip claim",q=>q.full_mip_runtime_parity=true,"reject");
 return results;
}
const arg=process.argv[2];
try {
 if(arg==='--self-test'){const t=selfTest();console.log(JSON.stringify(t,null,2));if(t.some(x=>!x.pass))process.exitCode=2;}
 else {const q=JSON.parse(readFileSync(arg,'utf8'));console.log(JSON.stringify(audit(q.observation??q),null,2));}
} catch(e){console.error(e.message);process.exitCode=2;}
