// Independent aggregate-only audit. Authenticate official runs, source pins, upload/API metadata separately.
import {readFileSync} from "node:fs";
function audit(w,b,field,g,prior,counts){
 const ck=(v,m)=>{if(!v)throw Error(m)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 ck(b.run_id==="47665850250-1"&&b.apk_present===true&&b.child_exit===0&&b.build.android_vulkan_only===true&&b.build.x86_64_enum===true&&b.build.apk_bytes===13564904,"build");
 for(const k of ["actual_guest_renderer","clean_exit","measurement_complete","literal_candidate_contrasts_admitted","singleton_count_reproduced","numeric_readback_exact_all_arms","perturb_restore_exact"])ck(w[k]===true,k);
 for(const k of ["game_runtime","physical_phone","XAPK","original_numeric_values_verified","original_runtime_field_value_verified","original_game_repair_verified","original_payload_exported","white_mesh_repair_verified","source_program_uniform_delivery_verified","source_program_arithmetic_equivalence_verified"])ck(w[k]===false,k);
 ck(w.status==="OBSERVED_VERTEX_LITERAL_REPLAY_ANDROID"&&w.exact_original_il_literal_candidates_replayed===2&&w.candidate_native_uploads_exact===5&&w.candidate_native_slices_exact===24,"replay");
 ck(field.vertex_provider_rows[0].ordinal===2&&field.vertex_provider_rows[0].exact_field.finite_literal_stores===2&&field.vertex_provider_rows[0].exact_field.distinct_finite_literal_values===2,"field join");
 const q=w.perturbation,r=q.rows;
 const expected={baseline:0,fragment_only:4,full:192,constructor_candidate:192,other_literal_candidate:4,baseline_rollback:0,full_repeat:192,constructor_repeat:192,other_literal_repeat:4};
 ck(q.pixels_per_arm===384&&Object.keys(r).length===9&&["baseline_rollback_exact","full_repeat_exact","constructor_repeat_exact","other_literal_repeat_exact"].every(k=>q[k]===true),"repeat");
 for(const [l,n] of Object.entries(expected))ck(r[l].finite===384&&r[l].dual_clear_independent===384&&r[l].repeat_exact===true&&r[l].finite_nonblack===n&&r[l].new_finite_nonblack===n&&r[l].finite_changed_from_baseline===n,"arm "+l);
 ck(eq(q.literal_candidate_comparisons,[{candidate:"constructor_candidate",vs_fragment:{exact_all_bytes:false,finite_changed:192},vs_synthetic:{exact_all_bytes:false,finite_changed:192}},{candidate:"other_literal_candidate",vs_fragment:{exact_all_bytes:true,finite_changed:0},vs_synthetic:{exact_all_bytes:false,finite_changed:192}}]),"aligned contrast");
 const {palette_construction_diagnostic:d,...rest}=g;ck(eq(rest,prior),"prior static replay");
 ck(g.providers_read===151&&counts.length===23&&counts.reduce((a,b)=>a+b,0)===403&&counts.at(-1)===89,"controls");
 for(const k of ["XAPK","device","production","actual_sh_values_verified","scene_association_verified","runtime_reachability_verified"])ck(g[k]===false,k);
 ck(d.methods===19512&&d.bodies===19118&&d.unresolved_member_refs===0&&d.constructors.length===2&&d.stores.length===7&&d.calls.length===5,"construction census");
 ck(eq(d.constructors.map(c=>[c.id,c.body,c.serializable,c.parameter_types]),[[1,2,false,[4,4,4,3,3,3]],[2,2,true,[4,4,4,3,3]]]),"constructors");
 ck(eq(d.stores.map(x=>[x.ctor,x.store.field,x.store.kind,x.store.argument,x.store.child,x.store.match,x.store.receiver]),[[1,1,7,0,2,2,2],[2,2,4,1,0,2,2],[1,3,4,6,0,2,2],[2,4,4,2,0,2,2],[2,5,4,3,0,2,2],[2,6,4,4,0,2,2],[2,7,4,5,0,2,2]]),"store mapping");
 ck(eq(d.stores[0].store.inputs.map(x=>[x.argument,x.kind,x.typed]),[2,3,4,5,6].map(i=>[i,4,2])),"nested input mapping");
 ck(eq(d.calls.map(x=>[x.ctor,x.admission,x.form,x.owner_base,x.lifecycle]),[[1,1,2,1,5],[1,1,1,1,5],[2,2,1,1,5],[2,2,1,4,5],[2,2,1,4,0]]),"call sites");
 ck(eq(d.calls.map(x=>x.inputs.map(y=>y.kind)),[[0,0,0,5,5,8],[5,5,5,2,2,9],[6,6,6,2,2],[6,6,6,6,6],[4,4,4,4,4]]),"input partition");
 return {classification:["SOURCE_IL_CONSTRUCTOR_LITERAL_CONDITIONAL_RASTER_RESPONSE_ONLY","STATIC_PALETTE_CONSTRUCTOR_MAPPING_WITH_UNRESOLVED_OUTER_CALLS"],constructorNonblack:192,otherNonblack:4,controls:403,constructorSites:5,outerPartiallyAdmitted:2};
}
const args=process.argv.slice(2);if(args.length!==6)throw Error("usage: node audit_wm01_vertex_literal_gt_construction.mjs wm.json build.json fields.json gt.json gt-prior.json gt-controls.json");
console.log(JSON.stringify(audit(...args.map(p=>JSON.parse(readFileSync(p,"utf8")))),null,2));
