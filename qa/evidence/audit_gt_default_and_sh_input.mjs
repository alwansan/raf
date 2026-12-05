// Independent checks for actual source-only default-expression and authored SH receipts.
// This is scoped to Dec 5 observed population, not a general IL or raw GPU verifier.
import {readFileSync} from "node:fs";
function auditDefault(d,e,z,old){
 const q=d.observed,sum=a=>a.reduce((a,b)=>a+b,0),eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),zero=a=>a.every(x=>x===0);
 const checks={
 scope:d.status==="PASS_AUTHENTICATED_CS0246_DEFAULT_CONTEXT"&&d.prior_site_aggregate_reproduced===true&&["production","device","XAPK"].every(k=>d[k]===false)&&q.semantic_binding_verified===false&&q.exact_instruction_mapping_verified===false,
 source:z.original_resources_verified===134&&z.source_verified_bytes===7532909297&&z.original_bytes_materialized_or_reused===z.source_verified_bytes&&z.original_payload_sha256_and_size_verified===true&&z.git_lfs_used===false,
 blocked:e.status==="BLOCKED_ORIGINAL_SCRIPT_EDITOR_IDENTITY"&&e.compilation_failed_observed===true&&e.cs0246_owner_authenticated_token_sites===2&&e.cs0246_distinct_location_rows===2&&e.cs0246_distinct_simple_names===1&&e.cs0246_owner_distinct_files===1&&e.cs0246_metadata_readable_providers===151&&e.cs0246_original_providers_rehashed===151&&e.cs0246_metadata_unreadable_providers===0&&e.full_export_unchanged===true&&e.projected_code_drift_files===0&&e.original_destination_script_identity_verified===false&&e.dispatch_executed===false,
 sites:d.authenticated_sites===2&&d.owner_unmatched_sites===0&&d.queries===1&&q.sites===2&&q.missing_sites===0&&q.parse_errors===0&&q.unique_methods_with_body===2&&["roles","type_matches","member_kinds","method_matches","default_shapes"].every(k=>sum(q[k])===2)&&q.method_matches[2]===2&&q.type_matches[1]===2,
 no_candidates:["generic_slot","type_token","initobj","base","default"].every(k=>q[k+"_candidates"]===0&&zero(q[k+(k==="default"?"_candidate_kinds":"_kinds")]))&&zero(q.generic_slot_container_kinds)&&zero(q.exact_or_arity_name_matches)&&zero(q.default_adjacent_producers)&&q.default_name_matches===0&&eq(q.default_shapes,[0,0,0,0,0,0,2]),
 prior:old.actual_run===47304488168&&old.authenticated_sites===d.authenticated_sites&&old.unique_methods_with_body===q.unique_methods_with_body&&eq(old.role_counts,q.roles)&&eq(old.exact_or_arity_name_matches,q.exact_or_arity_name_matches)&&["generic_slot_candidates","type_token_candidates","initobj_candidates","base_candidates"].every(k=>old[k]===q[k])
 };
 return {checks,admitted:Object.values(checks).every(Boolean)};
}
function auditSH(h){
 const groups=h.groups??[],usable=h.usable_paired_cases??[];
 const checks={
 scope:h.status==="OBSERVED_AUTHORED_RENDERER_SH_INPUTS"&&h.trusted===true&&h.source_free===true&&["original_sh_inputs_verified","original_scene_lighting_verified","original_runtime_keyword_route_verified","production","device","XAPK"].every(k=>h[k]===false),
 population:groups.length===4&&h.exact_gpu_groups===4&&usable.length===4,
 groups:groups.length===4&&groups.every((g,i)=>g.method===["vectors","arrays"][Math.floor(i/2)]&&g.instancing_requested===Boolean(i%2)&&g.exact_authored_sh_gpu_inputs===true&&g.prior_paired_mask_reproduced===true&&g.masks.length===3&&g.masks.every(m=>m===(i%2?19:3))&&g.frames.length===3&&g.frames.every((f,j)=>f.index===3*i+j&&f.method===Math.floor(i/2)&&f.instancing===Boolean(i%2)&&f.step===j&&f.mask===g.masks[j]&&["configurationExact","finite","forward","propertyBlocksExact"].every(k=>f[k]===true)&&Number.isInteger(f.left)&&Number.isInteger(f.right)&&f.left>=224&&f.right>=224&&f.left+f.right<=4096&&f.left===g.frames[0].left&&f.right===g.frames[0].right&&f.invalid===0&&f.outside===0&&f.repeatDelta===0&&f.restoreDelta===(j===2?0:-1))),
 usable:usable.length===4&&groups.length===4&&usable.every((u,i)=>u.method===groups[i].method&&u.instancing_requested===groups[i].instancing_requested&&u.mask===groups[i].masks[0])
 };
 return {checks,admitted:Object.values(checks).every(Boolean)};
}
const [mode,...paths]=process.argv.slice(2);if(!((mode==="g4"&&paths.length===4)||(mode==="sh"&&paths.length===1)))throw Error("Use g4 default.json editor.json source.json prior.json or sh sh.json");const inputs=paths.map(p=>JSON.parse(readFileSync(p,"utf8")));const result=mode==="g4"?auditDefault(...inputs):auditSH(...inputs);console.log(JSON.stringify(result,null,2));if(!result.admitted)process.exitCode=1;
