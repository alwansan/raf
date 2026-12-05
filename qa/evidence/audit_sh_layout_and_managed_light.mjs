// Actual SH layout nonadmission and static managed lighting provider evidence.
import {readFileSync} from 'node:fs';
function auditLayout(d,s,p){
 const rows=d.stage_reports??[],old=p.compiled_stage_reports??[],safe=["XAPK","device","production","actual_runtime_descriptor_values_verified","actual_runtime_module_identity_verified","direct_original_sh_consumption_verified","original_identifiers_exported","original_payload_exported","semantic_identity_verified"];
 const checks={
 scope:d.status==="OBSERVED_AUTHENTICATED_PAIRED_SH_LAYOUT_CANDIDATE_CENSUS"&&d.phase==="complete"&&d.source_unchanged===true&&d.same_exact_body_in_both_wrappers===true&&d.negative_absence_proven===false&&safe.every(k=>d[k]===false),
 staging:s.status==="STAGED_PRIORITY_PUBLIC_ENGINE_PASS0_ROUTE_PROBE"&&s.phase==="complete"&&s.source_unchanged===true&&s.same_exact_body_in_both_wrappers===true&&s.cpu_named_stage_pairs_pinned===4&&d.cpu_named_stage_pairs_pinned===4&&s.diagnostic_wrappers===2&&s.requested_masks.length===16&&s.requested_masks.every((m,i)=>m===2*i+1)&&safe.every(k=>s[k]===false),
 join:p.status==="OBSERVED_UNITY_API_PAIRED_SH_LOAD_CENSUS"&&p.full_prior_interface_routes_reproduced===16&&d.full_prior_interface_routes_reproduced===16&&old.length===8&&rows.length===8&&rows.every((r,i)=>r.arm===old[i].arm&&r.mask===old[i].mask&&r.stage===old[i].stage&&r.partition==="paired"&&r.cpu_named_sh_loads===old[i].cpu_named_sh_load_count&&r.unity_named_resource_members===old[i].unity_resource_shape.named_resource_struct_members),
 rejection:d.admitted_layout_stages===0&&d.unsupported_layout_stages===8&&rows.every(r=>r.layout_state==="unsupported_or_incomplete_layout"&&r.candidate_counts===null)
 };return {checks,admitted:Object.values(checks).every(Boolean),layoutIdentityAdmitted:false,absenceAdmitted:false,firstRejectionReasonKnown:false};
}
function auditManaged(d){
 const a=d.exact_declaring_type_call_sites??[],b=d.unresolved_declaring_type_call_sites??[],c=d.methods_with_exact_declaring_type_call_sites??[],nat=x=>Number.isSafeInteger(x)&&x>=0;
 const checks={
 scope:d.status==="OBSERVED_STATIC_MANAGED_LIGHT_PROVIDER_CANDIDATES"&&["method_signature_resolution_verified","runtime_reachability_verified","scene_association_verified","actual_sh_values_verified","production","device","XAPK"].every(k=>d[k]===false),
 population:d.providers_read===151&&d.game_assemblies_scanned===1&&d.target_type_definition_counts.length===8&&d.target_type_definition_counts.every(x=>x===1)&&nat(d.methods)&&nat(d.bodies)&&nat(d.instructions)&&d.methods===19512&&d.bodies===19118&&d.instructions===491490&&d.bodies<=d.methods&&d.instructions>=d.bodies,
 partition:a.length===10&&b.length===10&&c.length===10&&[...a,...b,...c].every(nat)&&a.every((x,i)=>c[i]<=Math.min(x,d.bodies)&&(x===0)===(c[i]===0))&&a.reduce((s,x)=>s+x,0)+b.reduce((s,x)=>s+x,0)<=d.instructions,
 pinnedObservation:JSON.stringify(a)===JSON.stringify([0,4,7,0,40,0,0,0,129,147])&&b.every(x=>x===0)&&JSON.stringify(c)===JSON.stringify([0,2,4,0,25,0,0,0,35,72])
 };const admitted=Object.values(checks).every(Boolean);return {checks,admitted,exactDeclaringTypeCallSites:admitted?a.reduce((s,x)=>s+x,0):null,methodCategoryIncidences:admitted?c.reduce((s,x)=>s+x,0):null,methodSignatureAdmitted:false,runtimeAdmitted:false};
}
const [mode,...paths]=process.argv.slice(2);const data=paths.map(p=>JSON.parse(readFileSync(p,'utf8')));let r;if(mode==='layout'&&data.length===3)r=auditLayout(...data);else if(mode==='managed'&&data.length===1)r=auditManaged(...data);else throw Error('Use layout audit.json stage.json prior.json OR managed census.json');console.log(JSON.stringify(r,null,2));if(!r.admitted)process.exitCode=1;
