// Fixed observed CS0246 syntax refinement aggregate verifier.
import {readFileSync} from "node:fs";
function auditShape(s,e,z,p){
 const r=s.observed,prior=p.actual,old=prior.observed,zero=xs=>xs.every(x=>x===0),countShape=(xs,i)=>Array.isArray(xs)&&xs.length===26&&xs.every((x,j)=>x===(i===j?2:0));
 const checks={
 scope:s.status==="PASS_AUTHENTICATED_CS0246_DEFAULT_SHAPE"&&s.prior_aggregate_reproduced===true&&["exact_cross_run_site_identity_verified","original_destination_identity_verified","production","device","XAPK"].every(k=>s[k]===false)&&r.syntax_only===true&&r.semantic_binding_verified===false&&r.exact_instruction_mapping_verified===false,
 source:z.original_resources_verified===134&&z.source_verified_bytes===7532909297&&z.original_bytes_materialized_or_reused===z.source_verified_bytes&&z.original_payload_sha256_and_size_verified===true,
 blocked:e.status==="BLOCKED_ORIGINAL_SCRIPT_EDITOR_IDENTITY"&&e.compilation_failed_observed===true&&e.cs0246_distinct_simple_names===1&&e.cs0246_owner_authenticated_token_sites===2&&e.cs0246_original_providers_rehashed===151&&e.cs0246_metadata_readable_providers===151&&e.cs0246_metadata_unreadable_providers===0&&e.projected_code_drift_files===0&&e.full_export_unchanged===true&&e.original_destination_script_identity_verified===false&&e.dispatch_executed===false,
 prior:p.run===47548249229&&p.conclusion==="success"&&prior.status==="PASS_AUTHENTICATED_CS0246_DEFAULT_CONTEXT"&&prior.authenticated_sites===2&&old.unique_methods_with_body===2&&JSON.stringify(old.default_shapes)==="[0,0,0,0,0,0,2]"&&old.default_candidates===0&&old.semantic_binding_verified===false&&p.editor_identity.status===e.status,
 population:s.authenticated_sites===2&&s.unique_methods_with_body===2&&r.sites===2&&r.missing_sites===0&&r.parse_errors===0&&r.parenthesized_sites===0&&r.max_parentheses===0,
 shapes:countShape(r.immediate_shapes,16)&&countShape(r.outer_shapes,1)
 };return {checks,admitted:Object.values(checks).every(Boolean),scope:"authenticated current syntax shape only; no cross-run token identity, exact IL instruction mapping, semantic binding or repair"};
}
const paths=process.argv.slice(2);if(paths.length!==4)throw Error("Use shape.json editor.json source.json prior.json");const result=auditShape(...paths.map(p=>JSON.parse(readFileSync(p,"utf8"))));console.log(JSON.stringify(result,null,2));if(!result.admitted)process.exitCode=1;
