// Aggregate-only independent audit of WM01 skybox calibrated binding drift.
// Reviewed WM 9dba767d9977ddb4fc74fafa3eb5ce5ecc48c650; authenticate run/head/job/digest separately.
// Counts and reported predicates only; not a private shader/graph reconstruction or runtime verification.
import fs from "node:fs";
function audit(stage,obs){
 const need=(ok,label)=>{if(!ok)throw Error(label)};
 const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
 const int=x=>Number.isSafeInteger(x)&&x>=0;
 const bool=x=>typeof x==="boolean";
 const fields=["original_payload_exported","game_runtime","physical_phone","white_mesh_repair_verified","XAPK"];
 const labels=["raw_default","binding_control","shared_control","samplerless_control"];
 const expectedVariants=["raw_dxc","guard_dxc","guard_resources_dxc","raw_default","guard_default","guard_coordinate_dxc","guard_coordinate_default"];
 const scope=x=>need(obj(x)&&fields.every(k=>x[k]===false),"scope");
 scope(stage);scope(obs);
 need(stage.status==="PREPARED_SKYBOX_BINDING_AUDIT"&&stage.phase==="complete"&&stage.source_candidates===1&&stage.authored_binding_controls===3,"staging");
 need(stage.source_owners_rehashed===true&&stage.section_join_exact===true&&stage.offline_pair_receipt_exact===true&&stage.source_property_count===0&&stage.saved_color_rows===6&&stage.saved_float_rows===20,"source");
 need(stage.vertex_image_resource_count===0&&stage.vertex_image_opcode_count===0&&stage.fragment_only_resource_declarations===10&&stage.recognized_coordinate_calls===6,"prior_census");
 const v=stage.offline_variants,a=stage.offline_variant_attempts;
 need(Array.isArray(v)&&Array.isArray(a)&&v.length===7&&a.length===7,"variant_count");
 for(let i=0;i<7;i++){
   const x=v[i],y=a[i],label=expectedVariants[i],d=label.endsWith("_default");
   need(x.label===label&&y.label===label&&x.compiler===(d?"default":"dxc")&&y.compiler===x.compiler&&x.admitted===true&&y.admitted===true&&y.phase==="admitted","variant_identity");
   need(x.normalized_exact===!d&&x.comparison_only_location_remap===d&&y.normalized_exact===!d&&y.comparison_only_location_remap===d,"proof_mode");
   if(d)need(JSON.stringify(x.location_words_changed)==="[7,7]"&&JSON.stringify(y.location_words_changed)==="[7,7]","comparison_only_remap");
 }
 function material(m){need(obj(m)&&m.colors_exact===6&&m.floats_exact===20&&m.ints===0&&m.textures===0&&m.keywords===0&&m.source_saved_order_exact===true,"material")}
 const complete=obs.status==="OBSERVED_SKYBOX_CALIBRATED_BINDING_DRIFT";
 // Legacy assembly-count observations remain supported. Consumer-aware receipts
 // are stricter: a transport sampler is not a generic samplerless sentinel.
 const consumerAware=obs.bundle_rows?.some(r=>r.consumer_measurement!==undefined)||obs.actual_consumer_measurement!==undefined||obs.original_consumer_measurement!==undefined;
 const consumerFields=["real_sample_ops","sampled_image_assemblies","direct_ops","direct_via_sampled_image"];
 function consumer(g,m){
   need(obj(g)&&consumerFields.every(k=>int(g[k]))&&g.direct_via_sampled_image<=g.direct_ops,"consumer_census");
   if(m)need(g.sampled_image_assemblies===m.sampled_edges&&g.direct_ops===m.direct_ops&&m.sampled_unknown===0&&m.direct_unknown===0,"consumer_raw_crosscheck");
   // A construction can be shared by multiple consumers, so no generic
   // equality of static instruction counts is assumed.
   need(g.sampled_image_assemblies<=g.real_sample_ops+g.direct_via_sampled_image,"consumer_coverage");
   return g;
 }
 need(complete||obs.status==="INCONCLUSIVE","observation_status");
 if(!complete)need(obs.phase!=="complete"&&!obs.measurement_complete&&!obs.all_named_image_graphs_exact,"partial_not_admitted");
 if(obs.material)material(obs.material);
 if(!obs.bundle_rows){
   need(!complete,"missing_rows");
   return {classification:obs.phase==="bundle_decode"&&!!obs.material?"LEGACY_SOURCE_MATERIAL_ONLY":"LEGACY_INCONCLUSIVE",material_exact:!!obs.material,graph_admitted:false,runtime_verified:false};
 }
 const rows=obs.bundle_rows,controls=obs.same_run_controls;
 need(Array.isArray(rows)&&rows.length<=4&&obj(controls),"rows");
 const controlLabels=labels.slice(1);
 let completed=0;
 for(let i=0;i<rows.length;i++){
   const r=rows[i],source=i===0;
   need(r.label===labels[i]&&bool(r.built)&&int(r.shader_errors),"row_identity");
   need(["editor_result","source_hash","bundle_hash","bundle_container","shader_schema","module_decode","metadata_tables","material_or_control","control_calibration","complete"].includes(r.phase),"row_phase");
   if(r.phase!=="complete"){
     need(typeof r.failure_type==="string"&&r.failure_type.length<=64,"failed_arm");
     need(!(r.label in controls),"failed_control_admitted");continue;
   }
   completed++;
   need(r.built===true&&r.shader_errors===0&&r.shader_name_exact===true&&r.actual_property_count===(source?0:27)&&r.android_vulkan_only===true&&r.subshader_count===1&&r.pass_count===1&&r.vertex_modules===1&&r.fragment_modules===1,"completed_arm");
   need(r.container_expected_addresses===(source?2:1)&&r.container_exact_address_matches===r.container_expected_addresses&&int(r.container_entries)&&r.container_entries>=r.container_expected_addresses,"container_addresses");
   const m=r.fragment_measurement;
   need(obj(m)&&["image_count","sampler_count","sampled_edges","sampled_unknown","direct_ops","direct_unknown"].every(k=>int(m[k]))&&m.sampled_unknown<=m.sampled_edges&&m.direct_unknown<=m.direct_ops,"fragment_counts");
   need(Array.isArray(r.metadata_table_sizes)&&r.metadata_table_sizes.length>=1&&r.metadata_table_sizes.length<=32&&r.metadata_table_count===r.metadata_table_sizes.length&&r.metadata_table_sizes.every(int),"table_counts");
   const g=consumerAware?consumer(r.consumer_measurement,m):null;
   if(source){material(obs.material);continue;}
   need(r.metadata_table_sizes.every(n=>n===3)&&m.image_count===3&&m.sampler_count===(i===1?3:2)&&m.sampled_unknown===0,"control_fragment");
   if(consumerAware){
     need(g.real_sample_ops===(i===3?2:3)&&g.direct_ops===(i===3?1:0),"true_control_consumers");
     if(i!==3)need(g.sampled_image_assemblies===3&&g.direct_via_sampled_image===0,"control_assemblies");
     else need([2,3].includes(g.sampled_image_assemblies),"fetch_assemblies");
   }else need(m.sampled_edges===(i===3?2:3),"legacy_control_assemblies");
   const c=controls[r.label];need(obj(c),"control_receipt");
   const n=r.metadata_table_count;
   if(i===1){
     need(c.calibration_observations===3*n&&c.known_dimension_oracle_exact===true&&c.actual_sampled_edges_complete===true&&Array.isArray(c.image_candidates)&&Array.isArray(c.sampler_candidates),"descriptor_control");
   }else if(i===2){
     need(c.measurement_complete===true&&c.authored_shared_sampler_graph_exact===true&&c.authored_variant_comparisons===n&&int(c.authored_explicit_shared_index_rows)&&int(c.authored_missing_shared_index_rows)&&c.authored_explicit_shared_index_rows+c.authored_missing_shared_index_rows===n,"shared_partition");
     need(c.shared_sentinel_calibrated===(c.authored_missing_shared_index_rows===n&&c.authored_explicit_shared_index_rows===0),"shared_calibration");
   }else{
     need(m.direct_ops===1&&m.direct_unknown===0&&c.measurement_complete===true&&c.authored_variant_comparisons===n&&c.authored_fetch_proven===true&&c.authored_sampled_edges_exact===true,"samplerless_control");
     if(consumerAware){
       need(bool(c.fetch_transport_present)&&c.fetch_transport_present===(g.direct_via_sampled_image===1)&&int(c.fetch_transport_metadata_explicit_rows)&&int(c.fetch_metadata_missing_rows)&&c.fetch_transport_metadata_explicit_rows+c.fetch_metadata_missing_rows===n&&(c.fetch_transport_metadata_explicit_rows===n||c.fetch_metadata_missing_rows===n),"fetch_metadata_partition");
       need(!c.fetch_transport_metadata_explicit_rows||c.fetch_transport_present,"transport_explicit_requires_transport");
       const calibrated=!c.fetch_transport_present&&c.fetch_metadata_missing_rows===n;
       need(c.sentinel_calibrated===calibrated&&(calibrated?Number.isSafeInteger(c.sentinel)&&c.sentinel<0:c.sentinel===null),"no_false_sentinel");
     }else need(Number.isSafeInteger(c.sentinel),"legacy_sentinel");
   }
 }
 need(Object.keys(controls).every(k=>controlLabels.includes(k)&&rows.some(r=>r.label===k&&r.phase==="complete")),"control_coverage");
 const sourceComplete=rows[0]?.phase==="complete";
 if(obs.interface){
   need(sourceComplete&&obj(obs.interface),"source_interface_gate");
   const sides=["vertex_inputs","vertex_outputs","fragment_inputs","fragment_outputs"];
   need(Object.keys(obs.interface).length===4&&sides.every(k=>obj(obs.interface[k])),"interface_shape");
   for(const k of sides){
     const q=obs.interface[k];
     need(int(q.original_count)&&int(q.actual_count)&&["type_multiset_exact","locations_exact","unique_type_only_bijection"].every(x=>bool(q[x])),"interface_counts");
     need(!q.type_multiset_exact||q.original_count===q.actual_count,"type_multiset_cardinality");
     need(!q.locations_exact||q.type_multiset_exact,"location_implies_type");
     need(!q.unique_type_only_bijection||q.type_multiset_exact,"bijection_implies_multiset");
   }
 }
 if(["calibrated_metadata","named_image_graph","complete"].includes(obs.phase)){
   need(sourceComplete&&obj(obs.interface)&&bool(obs.interstage_compatible)&&["subshader_tags_exact","pass_tags_exact","lod_exact","pass_type_exact"].every(k=>bool(obs[k]))&&Array.isArray(obs.state_difference_fields)&&new Set(obs.state_difference_fields).size===obs.state_difference_fields.length&&int(obs.other_state_difference_count),"state_census");
 }
 if(!complete)return {classification:"PARTIAL_CALIBRATION",completed_arms:completed,source_bundle_admitted:sourceComplete,source_interface_measured:!!obs.interface,graph_admitted:false,runtime_verified:false};
 need(obs.phase==="complete"&&obs.measurement_complete===true&&obs.runtime_binding_verified===false&&obs.original_skybox_render_verified===false&&completed===4,"full_measurement");
 const bc=controls.binding_control,sc=controls.shared_control,dc=controls.samplerless_control;
 need(JSON.stringify(bc.image_candidates)==='["tag08_set0_low8"]'&&JSON.stringify(bc.sampler_candidates)==='["tag08_set0_low8"]'&&sc.shared_sentinel_calibrated===true&&dc.measurement_complete===true,"calibrated_gate");
 const src=rows[0],m=src.fragment_measurement,graphs=obs.graph_rows;
 const ac=consumerAware?consumer(obs.actual_consumer_measurement,m):null;
 const oc=consumerAware?consumer(obs.original_consumer_measurement,null):null;
 if(consumerAware)need(consumerFields.every(k=>ac[k]===src.consumer_measurement[k]),"source_consumer_join");
 need(Array.isArray(graphs)&&graphs.length===src.metadata_table_count&&obs.metadata_table_count===graphs.length,"graph_count");
 const flags=["metadata_image_map_exact","metadata_sampler_map_exact","named_sampling_multiplicity_exact","named_direct_access_exact","sampler_groups_exact"];
 for(const g of graphs){
   need(obj(g)&&[...flags,"graph_exact"].every(k=>bool(g[k])),"graph_flags");
   need(g.actual_images===m.image_count&&g.actual_samplers===m.sampler_count&&g.actual_samples===(consumerAware?ac.real_sample_ops:m.sampled_edges)&&g.actual_direct_ops===m.direct_ops&&["original_images","original_samplers","original_samples","original_direct_ops","unresolved_ops"].every(k=>int(g[k])),"graph_population");
   need(g.unresolved_ops>=m.sampled_unknown+m.direct_unknown,"unresolved_partition");
   if(consumerAware)need(g.original_samples===oc.real_sample_ops&&g.original_direct_ops===oc.direct_ops&&g.actual_direct_ops===ac.direct_ops,"original_consumer_join");
   need(g.graph_exact===flags.every(k=>g[k]),"graph_exactness");
   if(g.metadata_image_map_exact)need(g.actual_images===g.original_images&&g.unresolved_ops===0,"image_map");
   if(g.metadata_sampler_map_exact)need(g.metadata_image_map_exact&&int(g.shared_sentinel_rows)&&int(g.samplerless_sentinel_rows)&&g.shared_sentinel_rows+g.samplerless_sentinel_rows<=g.actual_images,"sampler_metadata");
   if(consumerAware&&g.metadata_sampler_map_exact)need(!g.samplerless_sentinel_rows||dc.sentinel_calibrated===true,"uncalibrated_sentinel_admission");
   if(g.sampler_groups_exact)need(g.actual_samplers===g.original_samplers,"sampler_groups");
   if(g.named_sampling_multiplicity_exact)need(g.actual_samples===g.original_samples,"sample_count");
   if(g.named_direct_access_exact)need(g.actual_direct_ops===g.original_direct_ops,"direct_count");
 }
 need(obs.all_named_image_graphs_exact===graphs.every(g=>g.graph_exact),"aggregate_graph");
 return {classification:"MEASUREMENT_ONLY",completed_arms:4,source_bundle_admitted:true,source_interface_measured:true,graph_admitted:obs.all_named_image_graphs_exact,...(consumerAware?{consumer_aware:true,graph_rows:graphs.length,exact_graph_rows:graphs.filter(g=>g.graph_exact).length,fetch_transport_present:dc.fetch_transport_present,samplerless_sentinel_calibrated:dc.sentinel_calibrated}:{}),runtime_verified:false};
}
function selfTest(){
 const scope={original_payload_exported:false,game_runtime:false,physical_phone:false,white_mesh_repair_verified:false,XAPK:false};
 const vs=["raw_dxc","guard_dxc","guard_resources_dxc","raw_default","guard_default","guard_coordinate_dxc","guard_coordinate_default"].map(label=>{let d=label.endsWith("_default");return {label,compiler:d?"default":"dxc",admitted:true,normalized_exact:!d,comparison_only_location_remap:d,...(d?{location_words_changed:[7,7]}:{})}});
 const stage={...scope,status:"PREPARED_SKYBOX_BINDING_AUDIT",phase:"complete",source_candidates:1,authored_binding_controls:3,source_owners_rehashed:true,section_join_exact:true,offline_pair_receipt_exact:true,source_property_count:0,saved_color_rows:6,saved_float_rows:20,vertex_image_resource_count:0,vertex_image_opcode_count:0,fragment_only_resource_declarations:10,recognized_coordinate_calls:6,offline_variants:vs,offline_variant_attempts:vs.map(x=>({...x,phase:"admitted"}))};
 const mat={colors_exact:6,floats_exact:20,ints:0,textures:0,keywords:0,source_saved_order_exact:true};
 const row=(label,i)=>({label,phase:"complete",built:true,shader_errors:0,shader_name_exact:true,actual_property_count:i===0?0:27,android_vulkan_only:true,subshader_count:1,pass_count:1,vertex_modules:1,fragment_modules:1,container_expected_addresses:i===0?2:1,container_exact_address_matches:i===0?2:1,container_entries:i===0?2:1,metadata_table_sizes:[3],metadata_table_count:1,fragment_measurement:{image_count:3,sampler_count:i===0||i===1?3:2,sampled_edges:i===3?2:3,sampled_unknown:0,direct_ops:i===3?1:0,direct_unknown:0}});
 const rows=["raw_default","binding_control","shared_control","samplerless_control"].map(row);
 const controls={binding_control:{calibration_observations:3,known_dimension_oracle_exact:true,actual_sampled_edges_complete:true,image_candidates:["tag08_set0_low8"],sampler_candidates:["tag08_set0_low8"]},shared_control:{measurement_complete:true,authored_shared_sampler_graph_exact:true,authored_variant_comparisons:1,authored_explicit_shared_index_rows:0,authored_missing_shared_index_rows:1,shared_sentinel_calibrated:true},samplerless_control:{measurement_complete:true,authored_variant_comparisons:1,authored_fetch_proven:true,authored_sampled_edges_exact:true,sentinel:-1}};
 const iface={original_count:7,actual_count:7,type_multiset_exact:true,locations_exact:false,unique_type_only_bijection:false};
 const graph={actual_images:3,original_images:3,actual_samplers:3,original_samplers:3,actual_samples:3,original_samples:3,actual_direct_ops:0,original_direct_ops:0,unresolved_ops:0,metadata_image_map_exact:true,metadata_sampler_map_exact:true,named_sampling_multiplicity_exact:true,named_direct_access_exact:true,sampler_groups_exact:true,shared_sentinel_rows:0,samplerless_sentinel_rows:0,graph_exact:true};
 const obs={...scope,status:"OBSERVED_SKYBOX_CALIBRATED_BINDING_DRIFT",phase:"complete",measurement_complete:true,runtime_binding_verified:false,original_skybox_render_verified:false,material:mat,bundle_rows:rows,same_run_controls:controls,interface:Object.fromEntries(["vertex_inputs","vertex_outputs","fragment_inputs","fragment_outputs"].map(x=>[x,iface])),interstage_compatible:true,subshader_tags_exact:true,pass_tags_exact:true,lod_exact:true,pass_type_exact:true,state_difference_fields:[],other_state_difference_count:0,metadata_table_count:1,graph_rows:[graph],all_named_image_graphs_exact:true};
 let n=0;function good(o,f){if(!f(audit(stage,o)))throw Error("positive");n++}
 function bad(fn){const s=JSON.parse(JSON.stringify(stage)),o=JSON.parse(JSON.stringify(obs));fn(s,o);let rejected=false;try{audit(s,o)}catch{rejected=true}if(!rejected)throw Error("negative");n++}
 good(obs,r=>r.graph_admitted===true&&r.runtime_verified===false);
 good({...scope,status:"INCONCLUSIVE",phase:"bundle_decode",material:mat},r=>r.classification==="LEGACY_SOURCE_MATERIAL_ONLY");
 good({...obs,status:"INCONCLUSIVE",phase:"calibrated_metadata",measurement_complete:undefined,all_named_image_graphs_exact:undefined,bundle_rows:[...rows.slice(0,3),{label:"samplerless_control",phase:"control_calibration",built:true,shader_errors:0,failure_type:"ValueError"}],same_run_controls:{binding_control:controls.binding_control,shared_control:controls.shared_control}},r=>r.completed_arms===3&&r.source_interface_measured&&!r.graph_admitted);
 good({...obs,graph_rows:[{...graph,graph_exact:false,metadata_image_map_exact:false,metadata_sampler_map_exact:false,sampler_groups_exact:false,named_sampling_multiplicity_exact:false,named_direct_access_exact:false}],all_named_image_graphs_exact:false},r=>!r.graph_admitted);
 bad(s=>s.offline_variants[3].location_words_changed=[7,6]);bad(s=>s.source_candidates=2);bad((s,o)=>o.material.floats_exact=19);
 bad((s,o)=>o.bundle_rows.reverse());bad((s,o)=>o.bundle_rows[1].fragment_measurement.sampled_edges=2);
 bad((s,o)=>o.bundle_rows[3].fragment_measurement.direct_unknown=1);
 bad((s,o)=>o.same_run_controls.binding_control.calibration_observations=2);
 bad((s,o)=>o.same_run_controls.shared_control.authored_explicit_shared_index_rows=1);
 bad((s,o)=>o.interface.fragment_inputs.actual_count=6);bad((s,o)=>o.graph_rows[0].original_samples=4);
 bad((s,o)=>o.graph_rows[0].graph_exact=false);bad((s,o)=>o.all_named_image_graphs_exact=false);
 bad((s,o)=>o.runtime_binding_verified=true);bad((s,o)=>o.game_runtime=true);
 return n;
}
function consumerControls(receipt){
 const p=receipt.stage,o=receipt.observation;
 const good=audit(p,o);
 if(!good.graph_admitted||good.exact_graph_rows!==3||!good.fetch_transport_present||good.samplerless_sentinel_calibrated||good.runtime_verified)throw Error("actual_v2");
 let n=1;
 function bad(fn){const s=JSON.parse(JSON.stringify(p)),v=JSON.parse(JSON.stringify(o));fn(s,v);let rejected=false;try{audit(s,v)}catch{rejected=true}if(!rejected)throw Error("consumer_negative");n++}
 bad((s,o)=>o.bundle_rows[3].consumer_measurement.real_sample_ops=3);
 bad((s,o)=>o.bundle_rows[3].consumer_measurement.sampled_image_assemblies=2);
 bad((s,o)=>o.bundle_rows[3].consumer_measurement.direct_via_sampled_image=0);
 bad((s,o)=>o.bundle_rows[3].fragment_measurement.direct_unknown=1);
 bad((s,o)=>o.same_run_controls.samplerless_control.sentinel_calibrated=true);
 bad((s,o)=>o.same_run_controls.samplerless_control.sentinel=-1);
 bad((s,o)=>o.same_run_controls.samplerless_control.fetch_metadata_missing_rows=2);
 bad((s,o)=>o.same_run_controls.samplerless_control.fetch_transport_metadata_explicit_rows=1);
 bad((s,o)=>o.original_consumer_measurement.real_sample_ops=5);
 bad((s,o)=>o.actual_consumer_measurement.direct_via_sampled_image=1);
 bad((s,o)=>o.graph_rows[0].samplerless_sentinel_rows=1);
 bad((s,o)=>o.graph_rows[1].named_sampling_multiplicity_exact=false);
 bad((s,o)=>delete o.bundle_rows[2].consumer_measurement);
 bad((s,o)=>o.original_skybox_render_verified=true);
 bad((s,o)=>o.graph_rows[2].actual_samples=5);
 return n;
}
if(process.argv[2]==="--self-test")console.log("SKYBOX_BINDING_DRIFT_AUDIT_CONTROLS_PASS",selfTest());
else if(process.argv[2]==="--consumer-controls"&&process.argv.length===4)console.log("SKYBOX_CONSUMER_RECEIPT_CONTROLS_PASS",consumerControls(JSON.parse(fs.readFileSync(process.argv[3],"utf8"))));
else if(process.argv[2]==="--receipt"&&process.argv.length===4){const q=JSON.parse(fs.readFileSync(process.argv[3],"utf8"));console.log(JSON.stringify(audit(q.stage,q.observation)));}
else {if(process.argv.length!==4)throw Error("usage: stage.json observed.json");console.log(JSON.stringify(audit(JSON.parse(fs.readFileSync(process.argv[2],"utf8")),JSON.parse(fs.readFileSync(process.argv[3],"utf8")))));}
