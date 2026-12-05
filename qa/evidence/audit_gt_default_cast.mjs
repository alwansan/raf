// Observed authenticated lexical cast/constructor candidate aggregate only.
import {readFileSync} from "node:fs";
function auditCast(d,e,z,p){
 const r=d.observed,old=p.actual,eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),one=(n,i)=>Array.from({length:n},(_,j)=>j===i?1:0),zero=(n)=>Array(n).fill(0);
 const checks={
 scope:d.status==="OBSERVED_AUTHENTICATED_CS0246_DEFAULT_CAST_METADATA"&&d.prior_shape_aggregate_reproduced===true&&["XAPK","device","production","original_destination_identity_verified","exact_cross_run_site_identity_verified"].every(k=>d[k]===false)&&r.lexical_metadata_candidates_only===true&&r.semantic_binding_verified===false&&r.exact_instruction_mapping_verified===false,
 prior:p.run===47552145928&&p.conclusion==="success"&&old.status==="PASS_AUTHENTICATED_CS0246_DEFAULT_SHAPE"&&old.authenticated_sites===2&&old.observed.immediate_shapes[16]===2&&old.observed.outer_shapes[1]===2,
 source:z.original_resources_verified===134&&z.source_verified_bytes===7532909297&&z.original_payload_sha256_and_size_verified===true&&e.status==="BLOCKED_ORIGINAL_SCRIPT_EDITOR_IDENTITY"&&e.compilation_failed_observed===true&&e.cs0246_owner_authenticated_token_sites===2&&e.cs0246_metadata_readable_providers===151&&e.projected_code_drift_files===0,
 population:d.authenticated_sites===2&&r.sites===2&&r.unique_methods_with_body===2&&r.parse_errors===0&&r.missing_sites===0&&r.rows.length===2,
 call:r.rows.length===2&&r.rows.every((x,i)=>x.kind===2&&x.target_kind===i+1&&x.call_candidates===1&&x.distinct_call_signatures===1&&x.last_argument_candidates===1&&eq(x.call_parameter_kinds,one(6,0))&&eq(x.call_adjacent_predecessors,one(8,7))&&eq(x.call_target_relations,one(4,1-i))),
 no_conversion:r.rows.length===2&&r.rows.every(x=>["missing_name_parameter_matches","conversion_operator_candidates","conversion_missing_name_input_matches","type_conversion_operands","type_conversion_missing_name_matches","numeric_conversion_instructions"].every(k=>x[k]===0)&&eq(x.conversion_input_kinds,zero(6))&&eq(x.conversion_return_relations,zero(4))&&eq(x.type_conversion_target_relations,zero(4)))
 };return {checks,admitted:Object.values(checks).every(Boolean),scope:"lexical base-constructor candidate census only; no exact IL mapping, argument stack flow, recovered missing type or script repair"};
}
const paths=process.argv.slice(2);if(paths.length!==4)throw Error("Use cast.json editor.json source.json prior.json");const r=auditCast(...paths.map(p=>JSON.parse(readFileSync(p,"utf8"))));console.log(JSON.stringify(r,null,2));if(!r.admitted)process.exitCode=1;
