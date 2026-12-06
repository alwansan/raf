// Aggregate-only independent audit of WM01 skybox compiler-variant receipts.
// Reviewed WM 3049e28f12131a6e7beb0de85a552c9e11b77a5a. No private data or runtime claim.
// Authenticate official run/job/head, steps and artifact digest separately.
import fs from "node:fs";
function audit(stage,layout){
  const check=(ok,reason)=>{if(!ok)throw Error(reason)};
  const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
  const int=x=>Number.isSafeInteger(x)&&x>=0;
  const flags=["original_payload_exported","game_runtime","physical_phone","white_mesh_repair_verified","XAPK"];
  const labels=["raw_dxc","guard_dxc","guard_resources_dxc","raw_default","guard_default","guard_coordinate_dxc","guard_coordinate_default"];
  const bool=x=>typeof x==="boolean";
  const noClaims=x=>check(obj(x)&&flags.every(k=>x[k]===false),"scope_flags");
  noClaims(stage);
  if(stage.status==="INCONCLUSIVE"){
    check(stage.phase!=="complete"&&layout==null,"failure_is_not_measurement");
    const exact=stage.phase==="composer_sections"&&stage.section_join_exact===false&&stage.offline_pair_receipt_exact===true&&stage.source_owners_rehashed===true;
    return {classification:exact?"PRE_COMPILER_SECTION_JOIN_FAILURE":"OTHER_INCONCLUSIVE",runtime_verified:false};
  }
  check(stage.status==="PREPARED_SKYBOX_COMPILER_VARIANTS"&&stage.phase==="complete","stage_complete");
  check(stage.section_join_exact===true&&stage.offline_pair_receipt_exact===true&&stage.source_owners_rehashed===true&&stage.saved_color_rows===6&&stage.saved_float_rows===20&&stage.source_property_count===0,"source_contract");
  const variants=stage.offline_variants,attempts=stage.offline_variant_attempts;
  check(Array.isArray(variants)&&variants.length>=2&&variants.length<=7&&Array.isArray(attempts)&&attempts.length<=7&&attempts.length>=variants.length,"candidate_extent");
  check(new Set(variants.map(v=>v.label)).size===variants.length&&new Set(attempts.map(v=>v.label)).size===attempts.length,"unique_labels");
  for(const v of variants){
    check(labels.includes(v.label)&&v.compiler===(v.label.endsWith("_default")?"default":"dxc")&&bool(v.admitted)&&bool(v.normalized_exact)&&bool(v.comparison_only_location_remap),"candidate_shape");
    check(v.admitted===(v.normalized_exact!==v.comparison_only_location_remap)&&!(v.normalized_exact&&v.comparison_only_location_remap),"proof_exclusivity");
    if(v.comparison_only_location_remap)check(v.compiler==="default"&&Array.isArray(v.location_words_changed)&&v.location_words_changed.length===2&&v.location_words_changed.every(int),"location_proof");
    const a=attempts.find(a=>a.label===v.label);
    check(a&&a.compiler===v.compiler&&a.phase===(v.admitted?"admitted":"proof_rejected")&&a.admitted===v.admitted&&a.normalized_exact===v.normalized_exact&&a.comparison_only_location_remap===v.comparison_only_location_remap,"attempt_join");
  }
  check(attempts.every(a=>labels.includes(a.label)&&bool(a.admitted)&&(!a.admitted||variants.some(v=>v.label===a.label&&v.admitted))),"attempt_coverage");
  const expected=variants.filter(v=>v.admitted);
  check(expected.some(v=>v.label==="raw_dxc"&&v.normalized_exact)&&expected.some(v=>v.label!=="raw_dxc"),"baseline_and_alternative");
  if(layout==null)return {classification:"STAGED_NOT_MEASURED",admitted:expected.length,runtime_verified:false};
  noClaims(layout);
  if(layout.status==="INCONCLUSIVE"){
    check(layout.phase!=="complete","layout_failure_not_complete");
    return {classification:"LAYOUT_INCONCLUSIVE",admitted:expected.length,runtime_verified:false};
  }
  check(layout.status==="OBSERVED_SKYBOX_COMPILER_VARIANTS"&&layout.phase==="complete"&&layout.measurement_complete===true&&layout.runtime_verified===false&&layout.original_skybox_render_verified===false,"layout_scope");
  const rows=layout.rows;
  check(Array.isArray(rows)&&rows.length===expected.length,"row_count");
  const fields=["vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact","vertex_resource_names_types_exact","fragment_resource_names_types_exact","interstage_compatible"];
  let built=0,exact=0,strict=0;
  for(let i=0;i<rows.length;i++){
    const r=rows[i],v=expected[i];
    check(r.label===v.label&&r.compiler===v.compiler&&r.offline_normalized_exact===v.normalized_exact&&r.comparison_only_location_remap===v.comparison_only_location_remap,"row_identity");
    check(bool(r.built)&&int(r.shader_errors)&&r.shader_errors<=10000&&obj(r.diagnostic_classes)&&Object.values(r.diagnostic_classes).every(n=>int(n)&&n>0)&&Object.values(r.diagnostic_classes).reduce((a,b)=>a+b,0)<=64,"row_diagnostics");
    if(!r.built){check(!("modules" in r)&&!("material" in r)&&!("exact_io_and_resource_types" in r),"failed_row_not_admitted");continue;}
    built++;
    const m=r.material,c=r.modules;
    check(r.shader_errors===0&&obj(m)&&m.colors_exact===6&&m.floats_exact===20&&m.ints===0&&m.textures===0&&m.keywords===0&&bool(m.source_saved_order_exact),"material_contract");
    check(obj(c)&&int(c.vertex_modules)&&int(c.fragment_modules)&&fields.every(k=>bool(c[k]))&&bool(r.source_tags_and_lod_exact)&&bool(r.state_exact_excluding_compiler_id_and_pass_name),"module_contract");
    const parity=c.vertex_modules===1&&c.fragment_modules===1&&fields.every(k=>c[k]);
    check(r.exact_io_and_resource_types===parity,"module_parity_arithmetic");
    exact+=Number(parity);
    strict+=Number(parity&&m.source_saved_order_exact&&r.source_tags_and_lod_exact&&r.state_exact_excluding_compiler_id_and_pass_name);
  }
  check(layout.built_variants===built&&layout.exact_io_resource_variants===exact,"count_arithmetic");
  return {classification:"MEASUREMENT_ONLY",admitted:expected.length,built,exact_io_resource:exact,strict_serialized_candidates:strict,runtime_verified:false};
}
function selfTest(){
 const scope={original_payload_exported:false,game_runtime:false,physical_phone:false,white_mesh_repair_verified:false,XAPK:false};
 const v={label:"raw_dxc",compiler:"dxc",admitted:true,normalized_exact:true,comparison_only_location_remap:false};
 const w={...v,label:"guard_default",compiler:"default",normalized_exact:false,comparison_only_location_remap:true,location_words_changed:[0,2]};
 const stage={...scope,status:"PREPARED_SKYBOX_COMPILER_VARIANTS",phase:"complete",section_join_exact:true,offline_pair_receipt_exact:true,source_owners_rehashed:true,saved_color_rows:6,saved_float_rows:20,source_property_count:0,offline_variants:[v,w],offline_variant_attempts:[{...v,phase:"admitted"},{...w,phase:"admitted"}]};
 const failed={label:v.label,compiler:v.compiler,offline_normalized_exact:true,comparison_only_location_remap:false,built:false,shader_errors:1,diagnostic_classes:{spirv:1},phase:"compiler_check"};
 const material={colors_exact:6,floats_exact:20,ints:0,textures:0,keywords:0,source_saved_order_exact:true};
 const modules={vertex_modules:1,fragment_modules:1,vertex_inputs_exact:true,vertex_outputs_exact:true,fragment_inputs_exact:true,fragment_outputs_exact:true,vertex_resource_names_types_exact:true,fragment_resource_names_types_exact:true,interstage_compatible:true};
 const built={...failed,label:w.label,compiler:w.compiler,offline_normalized_exact:false,comparison_only_location_remap:true,built:true,shader_errors:0,diagnostic_classes:{},phase:"complete",material,modules,exact_io_and_resource_types:true,source_tags_and_lod_exact:true,state_exact_excluding_compiler_id_and_pass_name:true};
 const layout={...scope,status:"OBSERVED_SKYBOX_COMPILER_VARIANTS",phase:"complete",measurement_complete:true,runtime_verified:false,original_skybox_render_verified:false,rows:[failed,built],built_variants:1,exact_io_resource_variants:1};
 let count=0;
 function good(s,l,p){if(!p(audit(s,l)))throw Error("positive_control");count++}
 function bad(change){const s=JSON.parse(JSON.stringify(stage)),l=JSON.parse(JSON.stringify(layout));change(s,l);let rejected=false;try{audit(s,l)}catch{rejected=true}if(!rejected)throw Error("negative_control");count++}
 good(stage,layout,r=>r.strict_serialized_candidates===1);
 good(stage,null,r=>r.classification==="STAGED_NOT_MEASURED");
 good({...scope,status:"INCONCLUSIVE",phase:"composer_sections",section_join_exact:false,offline_pair_receipt_exact:true,source_owners_rehashed:true},null,r=>r.classification==="PRE_COMPILER_SECTION_JOIN_FAILURE");
 good(stage,{...layout,rows:[failed,{...built,built:false,shader_errors:1,material:undefined,modules:undefined,exact_io_and_resource_types:undefined}].map(x=>JSON.parse(JSON.stringify(x))),built_variants:0,exact_io_resource_variants:0},r=>r.built===0);
 good(stage,{...layout,rows:[failed,{...built,source_tags_and_lod_exact:false}]},r=>r.strict_serialized_candidates===0&&r.exact_io_resource===1);
 good(stage,{...layout,rows:[failed,{...built,modules:{...modules,fragment_inputs_exact:false},exact_io_and_resource_types:false}],exact_io_resource_variants:0},r=>r.built===1&&r.exact_io_resource===0);
 good(stage,{...scope,status:"INCONCLUSIVE",phase:"compiled_variants"},r=>r.classification==="LAYOUT_INCONCLUSIVE");
 bad(s=>s.section_join_exact=false);bad(s=>s.source_owners_rehashed=false);bad(s=>s.saved_color_rows=5);
 bad(s=>s.offline_variants[1].label="raw_dxc");bad(s=>s.offline_variants[1].comparison_only_location_remap=false);
 bad(s=>s.offline_variant_attempts[1].admitted=false);bad(s=>s.offline_variants[1].location_words_changed=[0]);
 bad((s,l)=>l.rows.reverse());bad((s,l)=>l.rows[1].material.floats_exact=19);
 bad((s,l)=>l.rows[1].shader_errors=1);bad((s,l)=>l.rows[1].modules.fragment_inputs_exact=false);
 bad((s,l)=>l.exact_io_resource_variants=2);bad((s,l)=>l.built_variants=2);bad((s,l)=>l.runtime_verified=true);
 bad((s,l)=>l.rows[0].material=material);bad((s,l)=>l.game_runtime=true);
 return count;
}
if(process.argv[2]==="--self-test") console.log("SKYBOX_VARIANT_AUDIT_CONTROLS_PASS",selfTest());
else {if(process.argv.length!==3&&process.argv.length!==4)throw Error("usage: stage.json [layout.json]");console.log(JSON.stringify(audit(JSON.parse(fs.readFileSync(process.argv[2],"utf8")),process.argv[3]?JSON.parse(fs.readFileSync(process.argv[3],"utf8")):null)));}
