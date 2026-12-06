// Independent aggregate-only check for saved RGBA Color vs Vector4 delivery.
// No private vectors or frames; equality of getters never substitutes for raster proof.
import {readFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
const N=384;
const labels=["baseline","constructor_only","raw_3","color_3","raw_4","color_4","raw_pair","color_pair","color_3_repeat","color_4_repeat","raw_pair_repeat","color_pair_repeat","baseline_rollback"];
const cases=["3","4","pair"];
const need=(v,m)=>{if(!v)throw Error(m);};
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function auditApi(o,s,w){
 need(s.status==="OBSERVED_SAVED_COLOR_SINGLETON_ANDROID"&&s.saved_color_singleton_contrasts_admitted===true&&eq(s.conditional_coverage_sufficient_saved_ordinals,[3,4]),"prior saved anchors");
 need(w.status==="OBSERVED_COLOR_FIELD_WRITERS"&&w.ordinal===4&&w.writer_provenance.exact_writer_expressions===7&&w.writer_provenance.total_direct_writer_sites===9&&w.original_runtime_numeric_value_verified===false,"writer anchors");
 need(o.status==="OBSERVED_COLOR_API_CONTRAST_ANDROID"&&o.color_api_contrasts_admitted===true&&o.saved_candidate_api_contrast_only===true,"contrast admission");
 for(const k of ["actual_guest_renderer","clean_exit","measurement_complete","authored_sky_controls_exact","authored_sky_rollback_exact","clear_control_exact","custom_cube_positive_control_exact","global_restore_exact","numeric_restore_exact","numeric_readback_exact_all_arms"])need(o[k]===true,k);
 for(const k of ["game_runtime","physical_phone","XAPK","original_numeric_values_verified","original_runtime_field_value_verified","original_game_repair_verified","original_payload_exported","white_mesh_repair_verified","source_program_uniform_delivery_verified","source_program_arithmetic_equivalence_verified"])need(o[k]===false,k);
 need(o.candidate_native_uploads_exact===5&&o.candidate_native_slices_exact===24,"textures");
 const q=o.perturbation,r=q.rows;
 need(q.pixels_per_arm===N&&Object.keys(r).length===labels.length&&q.baseline_rollback_exact===true,"row census");
 for(const l of labels){const x=r[l];need(x&&x.finite===N&&x.dual_clear_independent===N&&x.repeat_exact===true&&Number.isInteger(x.finite_nonblack)&&x.finite_nonblack>=0&&x.finite_nonblack<=N,l);}
 const n=l=>r[l].finite_nonblack;
 need(["baseline","constructor_only","raw_3","raw_4","raw_pair"].map(n).join()==="0,0,192,192,192","raw reproduction");
 const expected=["color_3","color_4","raw_pair","color_pair"];
 need(Object.keys(q.cross_arm_repeats).sort().join()===expected.slice().sort().join()&&expected.every(k=>q.cross_arm_repeats[k]===true&&eq(r[k],r[k+"_repeat"]))&&eq(r.baseline,r.baseline_rollback),"cross arm replay");
 need(q.comparisons.length===3,"comparisons");
 const results=q.comparisons.map((z,i)=>{
  const k=cases[i],len=k==="pair"?2:1,a=n("raw_"+k),b=n("color_"+k);
  need(z.case===k,"case order");
  for(const key of ["vector_getter_equal_lanes","color_getter_equal_lanes"]){const v=z[key];need(Array.isArray(v)&&v.length===len&&v.every(x=>Number.isInteger(x)&&x>=0&&x<=4),key);}
  const match=z.color_api_vector_getter_matches_input;
  need(Array.isArray(match)&&match.length===len&&match.every((x,j)=>typeof x==="boolean"&&x===(z.vector_getter_equal_lanes[j]===4)),"raw hash vs exact lane equality");
  const d=z.finite_rgb_changed;
  need(Number.isInteger(d)&&d>=Math.abs(a-b)&&d<=Math.min(N,a+b)&&typeof z.raster_all_bytes_equal==="boolean","RGB bound");
  need(!z.raster_all_bytes_equal||(d===0&&a===b&&eq(r["raw_"+k],r["color_"+k])),"byte equality contradiction");
  return {case:k,raw_nonblack:a,color_nonblack:b,vector_equal_lanes:z.vector_getter_equal_lanes,color_equal_lanes:z.color_getter_equal_lanes,vector_input_hash_matches:match,rgb_changed:d,raster_exact:z.raster_all_bytes_equal};
 });
 for(const k of ["literal_only","saved_colors_only","combined"]){const x=o.numeric_candidate_contrasts[k];need(x.finite_both_pixels===1536&&x.finite_changed_pixels===0&&x.new_finite_nonblack_pixels===0,"prior numeric contrast");}
 return {classification:"SAVED_RGBA_API_CONTRAST_ONLY",results,all_rasters_exact:results.every(x=>x.raster_exact),all_vector_inputs_exact:results.every(x=>x.vector_input_hash_matches.every(Boolean)),original_runtime_value_verified:false,game_repair_verified:false};
}
function fixture(s,mode){
 const o={...s,status:"OBSERVED_COLOR_API_CONTRAST_ANDROID",color_api_contrasts_admitted:true,saved_candidate_api_contrast_only:true};
 const rows=Object.fromEntries(labels.map(k=>[k,{finite:N,dual_clear_independent:N,repeat_exact:true,finite_nonblack:k==="baseline"||k==="baseline_rollback"||k==="constructor_only"?0:(mode==="color_black"&&k.startsWith("color_")?0:192)}]));
 o.perturbation={rows,pixels_per_arm:N,baseline_rollback_exact:true,cross_arm_repeats:{color_3:true,color_4:true,raw_pair:true,color_pair:true},comparisons:cases.map(k=>{const len=k==="pair"?2:1,lanes=Array(len).fill(mode==="getter"||mode==="color_black"?3:4);return {case:k,vector_getter_equal_lanes:lanes,color_getter_equal_lanes:Array(len).fill(4),color_api_vector_getter_matches_input:lanes.map(x=>x===4),finite_rgb_changed:mode==="color_black"||mode==="raster"?192:0,raster_all_bytes_equal:mode!=="color_black"&&mode!=="raster"&&mode!=="alpha"};})};return o;
}
function selfTest(s,w){
 let count=0;const ck=(x,m)=>{need(x,m);count++};
 const f=fixture(s,"equal");ck(auditApi(f,s,w).all_rasters_exact,"equal");
 ck(!auditApi(fixture(s,"getter"),s,w).all_vector_inputs_exact&&auditApi(fixture(s,"getter"),s,w).all_rasters_exact,"getter change alone");
 ck(!auditApi(fixture(s,"raster"),s,w).all_rasters_exact&&auditApi(fixture(s,"raster"),s,w).all_vector_inputs_exact,"equal getter not raster proof");
 ck(!auditApi(fixture(s,"alpha"),s,w).all_rasters_exact,"zero RGB not bytes");
 ck(auditApi(fixture(s,"color_black"),s,w).results.every(x=>x.color_nonblack===0&&x.rgb_changed===192),"valid negative color");
 for(const mutate of [o=>o.original_runtime_field_value_verified=true,o=>o.color_api_contrasts_admitted=false,o=>o.saved_candidate_api_contrast_only=false,o=>o.perturbation.rows.raw_4.finite_nonblack=191,o=>delete o.perturbation.rows.color_4_repeat,o=>o.perturbation.cross_arm_repeats.color_pair=false,o=>o.perturbation.rows.color_3.finite=383,o=>o.perturbation.comparisons[2].vector_getter_equal_lanes=[4],o=>o.perturbation.comparisons[0].color_getter_equal_lanes=[5],o=>o.perturbation.comparisons[0].color_api_vector_getter_matches_input=[false],o=>o.perturbation.comparisons[0].finite_rgb_changed=1,o=>o.perturbation.comparisons[0].finite_rgb_changed=385,o=>o.perturbation.comparisons[0].case="4",o=>o.numeric_candidate_contrasts.combined.finite_changed_pixels=1]){
  const v=JSON.parse(JSON.stringify(f));mutate(v);let refused=false;try{auditApi(v,s,w)}catch{refused=true}ck(refused,"negative control");
 }
 return count;
}
export {auditApi,selfTest};
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const load=p=>{const x=JSON.parse(readFileSync(p,"utf8"));return x.observation??x;};
 const [a,b,c]=process.argv.slice(2);need(a&&b&&c,"expected actual (or --self-test), saved singleton, writer census");
 console.log(JSON.stringify(a==="--self-test"?{source_free_controls:selfTest(load(b),load(c))}:auditApi(load(a),load(b),load(c)),null,2));
}
