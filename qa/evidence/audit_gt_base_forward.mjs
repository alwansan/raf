// Observed direct forwarding aggregate, not original semantic binding or a compiler repair.
import {readFileSync} from 'node:fs';
function auditForward(d,p){
 const r=d.observed,old=p.observed,eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),flags=["direct_parameter_load","exact_base_slot","exact_parameter_type","full_prefix_argument_types_exact","no_parameter_write","receiver_is_this","source_cast_target_matches","source_parameter_name_exact","source_parameter_type_syntax_exact","source_parameter_unmodified","stack_height_exact","straight_line_prefix","unique_base_call"];
 const checks={
 scope:d.status==="OBSERVED_AUTHENTICATED_CS0246_BASE_DIRECT_FORWARDING"&&["prior_cast_aggregate_reproduced","prior_generic_aggregate_reproduced","prior_shape_aggregate_reproduced"].every(k=>d[k]===true)&&["XAPK","device","production","original_destination_identity_verified","exact_cross_run_site_identity_verified"].every(k=>d[k]===false)&&["semantic_binding_verified","exact_instruction_mapping_verified","stack_provenance_verified"].every(k=>r[k]===false),
 prior:p.status==="OBSERVED_AUTHENTICATED_CS0246_BASE_GENERIC_SLOT_METADATA"&&p.authenticated_sites===2&&old.rows.length===2&&r.rows.length===2&&r.rows.every((x,i)=>eq(x.cast,old.rows[i].cast)&&eq(x.generic,old.rows[i].generic)),
 population:d.authenticated_sites===2&&r.sites===2&&r.unique_methods_with_body===2&&r.admitted_forwarding_sites===2&&r.rows.length===2,
 prefix:r.rows.every(({forward:f})=>f.status===5&&f.base_argument_count===3&&f.parameter_count===3&&f.loaded_parameter_index===2&&f.prefix_instruction_count===4&&flags.every(k=>f[k]===true)),
 relations:r.rows.every(({forward:f,generic:g},i)=>f.loaded_parameter_category===[6,10][i]&&f.source_parameter_relation===[2,3][i]&&f.loaded_parameter_category===g.substituted_type_category&&f.source_parameter_relation===g.substituted_target_relation)
 };return {checks,admitted:Object.values(checks).every(Boolean),semanticRepairAdmitted:false};
}
const paths=process.argv.slice(2);if(paths.length!==2)throw Error('Use forwarding.json prior-generic.json');const r=auditForward(...paths.map(p=>JSON.parse(readFileSync(p,'utf8'))));console.log(JSON.stringify(r,null,2));if(!r.admitted)process.exitCode=1;
