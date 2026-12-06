// Official aggregate-only verifier. Authenticate runs, source pins and artifact metadata separately.
import {readFileSync} from "node:fs";
function audit(w,b,g,prior,counts){
 const ck=(x,m)=>{if(!x)throw Error(m)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 ck(w.status==="OBSERVED_COLOR_API_CONTRAST_ANDROID"&&w.color_api_contrasts_admitted===true&&w.saved_candidate_api_contrast_only===true&&w.actual_guest_renderer===true&&w.clean_exit===true&&w.measurement_complete===true,"guest admission");
 for(const k of ["game_runtime","physical_phone","XAPK","original_numeric_values_verified","original_runtime_field_value_verified","original_game_repair_verified","original_payload_exported","white_mesh_repair_verified","source_program_uniform_delivery_verified","source_program_arithmetic_equivalence_verified"])ck(w[k]===false,k);
 ck(b.run_id==="47674425951-1"&&b.apk_present===true&&b.child_exit===0&&b.build.android_vulkan_only===true&&b.build.x86_64_enum===true&&b.build.linear===true&&b.build.apk_bytes===13579260,"build");
 const p=w.perturbation;ck(p.pixels_per_arm===384&&Object.keys(p.rows).length===13&&p.baseline_rollback_exact===true&&eq(p.cross_arm_repeats,{color_3:true,color_4:true,color_pair:true,raw_pair:true}),"repeat");
 const expected={baseline:0,baseline_rollback:0,constructor_only:0,raw_3:192,color_3:192,raw_4:192,color_4:192,raw_pair:192,color_pair:192,color_3_repeat:192,color_4_repeat:192,raw_pair_repeat:192,color_pair_repeat:192};
 for(const [k,n] of Object.entries(expected)){const a=p.rows[k];ck(a.finite===384&&a.dual_clear_independent===384&&a.repeat_exact===true&&a.finite_nonblack===n,"arm "+k)}
 ck(eq(p.comparisons,["3","4","pair"].map((name,i)=>({case:name,color_api_vector_getter_matches_input:i===2?[true,true]:[true],color_getter_equal_lanes:i===2?[4,4]:[4],finite_rgb_changed:0,raster_all_bytes_equal:true,vector_getter_equal_lanes:i===2?[4,4]:[4]}))),"exact per-candidate API parity");
 const {palette_gradient_inputs_diagnostic:d,...rest}=g;ck(eq(rest,prior),"prior aggregate");
 ck(g.providers_read===151&&counts.length===23&&counts.reduce((a,b)=>a+b,0)===433&&counts.at(-1)===119,"controls");
 for(const k of ["actual_sh_values_verified","scene_association_verified","runtime_reachability_verified","device","production","XAPK"])ck(g[k]===false,k);
 ck(d.endpoints.length===1&&d.inputs.length===3&&d.fields.length===9,"population");
 const e=d.endpoints[0];ck(e.id===1&&e.body===2&&e.cfg_preflight===5&&eq(e.switches,[{argument:3,targets:3,verified:3}])&&e.evaluations.length===3,"raw switch");
 ck(eq(d.inputs.map(x=>[x.writer,x.endpoint,x.arguments.map(a=>[a.direct.field,a.direct.actual_match,a.direct.actual_type,a.direct.path.outcome,a.outcome,a.states])]),[1,3,5].map(i=>[1,1,[[i,0,10,1,2,3],[i+1,2,2,1,2,1]]])),"caller operands");
 ck(eq(e.evaluations.map(x=>[x.receiver.direct.field,x.receiver.direct.actual_match,x.receiver.direct.detail.kind,x.receiver.outcome,x.receiver.states,x.time.direct.field,x.time.direct.actual_match,x.time.direct.path.outcome,x.time.outcome,x.time.states]),[7,8,9].map(i=>[0,0,9,2,3,i,2,2,2,1])),"distinct time fields and unresolved receiver");
 ck(d.inputs.every(x=>x.arguments.every(a=>a.origins.length===1&&eq(a.origins[0],a.direct)))&&e.evaluations.every(x=>[x.time,x.receiver].every(a=>a.origins.length===1&&eq(a.origins[0],a.direct))),"bounded origin replay");
 ck(eq(d.fields.map(x=>[x.id,x.descriptor.serialization,x.descriptor.assignments.stores]),[[1,2,1],[2,2,1],[3,2,1],[4,2,1],[5,2,1],[6,2,1],[7,4,2],[8,4,1],[9,4,1]]),"field census");
 return {classification:["EXACT_COLOR_VECTOR_PARITY_FOR_TWO_SAVED_CANDIDATES_ONLY","STATIC_THREE_SWITCH_TARGETS_DISTINCT_TIME_FIELDS_UNRESOLVED_GRADIENT_RECEIVERS"],guestPixels:384,apiCases:3,GTControls:433,switchTargetsVerified:3,timeFields:3};
}
const args=process.argv.slice(2);if(args.length!==5)throw Error("usage: node audit_wm01_color_api_gt_gradient_inputs.mjs api.json build.json gt.json gt-prior.json gt-controls.json");
console.log(JSON.stringify(audit(...args.map(p=>JSON.parse(readFileSync(p,"utf8")))),null,2));
