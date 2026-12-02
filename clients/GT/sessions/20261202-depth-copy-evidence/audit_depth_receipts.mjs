// Read only pinned retained aggregate receipts and authored source; never load original game assets.
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
const pins={
  "recovery": [
    "docs/W1_DEPTH_COPY_PASS_RECOVERY_2026-11-03.json",
    "8d38b4e0b08ce26fe3e690024b17aa110189d7c7"
  ],
  "wrapper": [
    "docs/W1_DEPTH_SHADERLAB_RECONSTRUCTION_2026-11-03.json",
    "a5fd5d34598be3ed973706a3ec063974fefde643"
  ],
  "fragment": [
    "docs/W1_DEPTH_FRAGMENT_NUMERICS_2026-11-03.json",
    "c93c875a60ff81707d886700c343d21a5b4197ed"
  ],
  "raster": [
    "docs/W1_DEPTH_RASTER_EQUIVALENCE_2026-11-03.json",
    "3c30d3722c64f609eab5472825dea295a9e6feaa"
  ],
  "unity": [
    "docs/W1_DEPTH_UNITY_COMPILATION_2026-11-03.json",
    "48ea42e80b31e70b15fc17dd9889473a0160b88a"
  ],
  "installer": [
    "scripts/w1_install_depth_copy.py",
    "1f7209b7eaa0ef0512a1a372776702d78a0849d7"
  ],
  "productionProbe": [
    "android-port/Editor/GTOriginalWaterPassImportProbe.cs",
    "39aa8ee2e1a053c5111ef978ad9ff2cdd997aba5"
  ]
};
function audit(raw){
 const must=(ok,label)=>{if(!ok)throw Error(label)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),sha=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
 const [a,w,f,r,u]=["recovery","wrapper","fragment","raster","unity"].map(k=>JSON.parse(raw[k]));
 const keys=["0:0","0:1","0:2","0:3","0:4","0:5","1:0","1:1","1:2"],stageKeys=keys.flatMap(k=>[k+":0",k+":1"]);
 function index(rows,label,st=false){const m=new Map();must(Array.isArray(rows),label+"_rows");for(const x of rows){const p=Object.hasOwn(x,"pass_index")?x.pass_index:x.pass;must(Number.isInteger(x.subshader)&&Number.isInteger(p)&&(!st||x.stage===0||x.stage===1),label+"_identity");const k=x.subshader+":"+p+(st?":"+x.stage:"");must(!m.has(k),label+"_duplicate");m.set(k,x);}const e=st?stageKeys:keys;must(m.size===e.length&&e.every(k=>m.has(k)),label+"_population");return m;}
 const pp=index(a.passes,"recovery_pass"),as=index(a.stages,"recovery_stage",true),ws=index(w.stages,"wrapper_stage",true),ps=index(w.pass_state_commitments,"wrapper_state"),fs=index(f.summary.rows,"fragment"),rs=index(r.summary.rows,"raster");
 must(sha(a.original_object_sha256)&&[w,f.summary,r.summary].every(x=>x.original_object_sha256===a.original_object_sha256)&&sha(a.original_parsed_form_sha256)&&w.original_parsed_form_sha256===a.original_parsed_form_sha256,"source_identity");
 must(a.original_pass_count===9&&a.original_property_count===0&&a.all_stages_recovered===true&&a.all_passes_have_matching_permutation_pair===true&&eq(w.subshader_pass_counts,[6,3])&&w.preserved_pass_count===9&&w.preserved_subshader_count===2&&w.all_wrapped_stages_valid===true,"source_topology");
 must(Object.keys(w.parameter_records).length===1&&w.parameter_records["0"].overrides_empty===true&&w.parameter_records["0"].consumed_bytes===28,"parameter_scope");
 for(const k of stageKeys){const x=as.get(k),y=ws.get(k);must(["blob_index","bytes","dxbc_sha256","entry_sha256","hlsl_sha256","metadata_sha256","parameter_blob_index","segment_index"].every(n=>Object.hasOwn(x,n)&&Object.hasOwn(y,n)&&x[n]===y[n])&&["dxbc_sha256","entry_sha256","hlsl_sha256","metadata_sha256"].every(n=>sha(x[n])),"stage_join");must(x.hlsl_recovered===true&&x.vulkan11_valid===true&&x.roundtrip_vulkan11_valid===true&&x.property_rebound_vulkan11_valid===true&&y.hlsl_recovered===true&&y.wrapped_stage_vulkan11_valid===true&&y.parameter_blob_index===0,"stage_validation");must(["textures_rebound","samplers_rebound","vertex_semantics_restored"].every(n=>x.original_binding_recovery[n]===y[n]),"binding_join");}
 const ctrl=(v,k)=>v&&typeof v==="object"&&!Array.isArray(v)&&eq(Object.keys(v).sort(),k.slice().sort())&&k.every(x=>v[x]===true),rows=[];
 for(const k of keys){const p=pp.get(k),q=ps.get(k),x=fs.get(k),y=rs.get(k),v=as.get(k+":1"),g=as.get(k+":0");
 must(sha(p.state_sha256)&&p.state_sha256===q.state_sha256&&p.state_sha256===y.state_sha256,"state_join");must(p.linked_pairs.length===1&&p.linked_pairs[0].original_location_types_match===true&&p.linked_pairs[0].roundtrip_location_types_match===true,"paired_interface");must(x.original_dxbc_sha256===g.dxbc_sha256,"fragment_program_join");
 must(x.status==="executed"&&x.all_selected_equal===true&&Array.isArray(x.scenarios)&&x.scenarios.length===3&&x.scenarios.every(s=>s.within_selected_tolerance===true&&s.max_abs_difference===0&&s.relative_l2_difference===0&&s.nonfinite_components===0&&s.write_coverage_mismatch_pixels===0),"fragment_population");must(ctrl(x.negative_controls_detected,["arithmetic","axis","resource"]),"fragment_controls");
 must(y.status==="executed"&&y.all_selected_equal===true&&Array.isArray(y.scenarios)&&y.scenarios.length===3&&y.scenarios.every(s=>s.within_tolerance===true&&s.max_color_abs===0&&s.max_depth_abs===0&&s.nonfinite_components===0&&s.coverage_mismatch_pixels===0&&s.changed_original_pixels===185&&s.changed_rebuilt_pixels===185&&s.width===31&&s.height===19&&s.cpu_vulkan===true&&s.synchronization_validation_enabled===true&&s.vulkan_validation_errors===0&&s.vulkan_validation_warnings===0),"raster_population");must(ctrl(y.negative_controls_detected,["1","2","3","4"]),"raster_controls");must(x.shape.texture_slots.length===g.original_binding_recovery.textures_rebound&&y.textures_mapped===g.original_binding_recovery.textures_rebound,"texture_count_join");
 rows.push({subshader:p.subshader,pass:p.pass_index,source_vs:v.dxbc_sha256,source_fs:g.dxbc_sha256,state:p.state_sha256,texture_count:y.textures_mapped});}
 must(f.conclusion==="success"&&f.positive_comparisons===27&&f.negative_controls_detected===27&&f.summary.equal_pairs===9&&f.summary.executed===9&&f.known_cpu_sum_canary_verified===true&&f.summary.compute_lift_not_raster_or_depth_state===true&&f.summary.numeric_equivalence_all_inputs===false,"fragment_scope");
 must(r.summary.executed===9&&r.summary.equal_pairs===9&&r.summary.actual_cpu_vulkan_graphics===true&&r.summary.unity_or_adreno_proven===false&&r.summary.canary.known_color_depth_canary===true&&r.summary.canary.synchronization_validation_enabled===true&&r.summary.canary.vulkan_validation_errors===0&&r.summary.canary.vulkan_validation_warnings===0&&r.summary.canary.within_tolerance===true,"raster_scope");
 const pin=raw.installer.match(/^WRAPPER_SHA256 = '([a-f0-9]{64})'$/m);must(pin&&pin[1]===w.shaderlab_sha256&&u.result.shaderSha256===pin[1],"wrapper_pin");must(u.result.shaderImported===true&&u.result.androidVulkanOnly===true&&u.result.privateShaderBundleBuilt===true&&u.result.shaderLabUnityValidated===true&&u.result.shaderErrors===0&&u.result.observedMaterialPassCount===6&&u.result.shaderMessages===20&&u.all_passes_rendered===false&&u.device_tested===false,"unity_scope");
 must(raw.installer.includes("guid = traced_guid(trace)")&&raw.installer.includes("source_shader_guid_matches_same_instance_trace"),"current_install_source");
 must(raw.productionProbe.includes("data.SerializedSubshaderCount != 2")&&raw.productionProbe.includes("data.GetSerializedSubshader(0).PassCount != 6")&&raw.productionProbe.includes("data.GetSerializedSubshader(1).PassCount != 3")&&raw.productionProbe.includes("AndroidSubshaderSelectionVerified=false"),"current_import_source");
 must([0,1,2].every(i=>rows[i].source_vs===rows[i+6].source_vs&&rows[i].source_fs===rows[i+6].source_fs&&rows[i].state!==rows[i+6].state),"repeated_pair_distinct_state");
 return {status:"PASS_PINNED_HISTORICAL_DEPTH_RECEIPT_JOIN",source_pass_occurrences:9,stage_identity_joins:18,unique_source_vertex_programs:new Set(rows.map(x=>x.source_vs)).size,unique_source_fragment_programs:new Set(rows.map(x=>x.source_fs)).size,distinct_states:new Set(rows.map(x=>x.state)).size,shared_pairs_with_distinct_states:3,fragment_dxbc_joins:9,fragment_comparisons:27,fragment_negative_controls:27,raster_state_joins:9,raster_comparisons:27,raster_negative_controls:36,raster_per_stage_digest_join_proven:false,unity_wrapper_pin_matches_current_installer:true,unity_observed_selected_pass_count:6,unity_all_passes_executed:false,current_same_instance_trace_required_in_source:true,current_import_gate_serialized_subshaders:[6,3],current_import_gate_executed_by_this_audit:false,game_runtime:false,Android:false,XAPK:false,rows};
}
function controls(raw){const cases=[["missing_pass","recovery",j=>j.passes.pop(),"recovery_pass_population"],["duplicate_stage","wrapper",j=>j.stages[1]={...j.stages[0]},"wrapper_stage_duplicate"],["stage_hash","wrapper",j=>j.stages[0].dxbc_sha256="0".repeat(64),"stage_join"],["state_hash","raster",j=>j.summary.rows[0].state_sha256="0".repeat(64),"state_join"],["wrong_fragment","fragment",j=>j.summary.rows[0].original_dxbc_sha256="0".repeat(64),"fragment_program_join"],["empty_fragment_controls","fragment",j=>j.summary.rows[0].negative_controls_detected={},"fragment_controls"],["missing_fragment_control","fragment",j=>delete j.summary.rows[0].negative_controls_detected.axis,"fragment_controls"],["empty_raster_controls","raster",j=>j.summary.rows[0].negative_controls_detected={},"raster_controls"],["missing_raster_scenario","raster",j=>j.summary.rows[0].scenarios.pop(),"raster_population"],["invalid_raster","raster",j=>j.summary.rows[0].scenarios[0].vulkan_validation_errors=1,"raster_population"],["wrong_unity_pin","unity",j=>j.result.shaderSha256="0".repeat(64),"wrapper_pin"],["false_unity_full_execution","unity",j=>j.all_passes_rendered=true,"unity_scope"]];return cases.map(([name,k,change,expected])=>{let j=JSON.parse(raw[k]);change(j);let err;try{audit({...raw,[k]:JSON.stringify(j)})}catch(e){err=e.message}if(err!==expected)throw Error("control "+name+" "+err);return name;});}
const dir=process.argv[2];if(!dir)throw Error('Specify pinned raf checkout');
const raw=Object.fromEntries(Object.entries(pins).map(([k,[p,sha]])=>{const b=readFileSync(join(dir,p));if(createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==sha)throw Error('pin '+k);return [k,b.toString('utf8')];}));
console.log(JSON.stringify({report:audit(raw),negative_controls:controls(raw)},null,2));
