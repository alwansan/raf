// Aggregate-only independent audit of four pinned GT managed-light receipts. No runtime binding or values admitted.
import {readFileSync} from 'node:fs';
function auditLightMetadata(f,d,s,r){
 const [a,b,c,e]=[f,d,s,r].map(x=>x.observed??{}), sum=x=>x.reduce((u,v)=>u+v,0),eq=(x,y)=>JSON.stringify(x)===JSON.stringify(y),nat=(x)=>Number.isSafeInteger(x)&&x>=0;
 const vec=(x,n,t)=>Array.isArray(x)&&x.length===n&&x.every(nat)&&sum(x)===t;
 const zeros=(n,i,v)=>Array.from({length:n},(_,j)=>j===i?v:0);
 const replay=(x,y)=>Object.keys(x).filter(k=>k!=="status").every(k=>eq(x[k],y[k]));
 const counts=[b.exact_declaring_type_call_sites?.[1],b.exact_declaring_type_call_sites?.[2]],slots=counts.flatMap((_,i)=>[b.mismatch_dimensions?.[i]?.[3],b.mismatch_dimensions?.[i]?.[9]]);
 const flags=["actual_sh_values_verified","device","XAPK","method_signature_resolution_verified","production","runtime_reachability_verified","scene_association_verified"];
 const checks={
  identities:[f.run,d.run,s.run,r.run].join(",")==="47578216128,47586376620,47587300069,47588158333"&&d.prior_run===f.run&&s.prior_run===d.run&&r.prior_run===s.run&&[f,d,s,r].every(q=>q.conclusion==="success"&&q.all_gates_open===true&&q.production===false&&q.device===false&&q.XAPK===false)&&[d,s,r].every((q,i)=>eq(q.authenticated_providers_before_after,[151,151])&&q.cleanup_pass===true&&sum(q.controls_passed)===[46,62,78][i]),
  replay:replay(a,b)&&replay(b,c)&&replay(c,e)&&eq([a.status,b.status,c.status,e.status],["OBSERVED_STATIC_MANAGED_LIGHT_FOCUS_SIGNATURE_CANDIDATES","OBSERVED_STATIC_MANAGED_LIGHT_SIGNATURE_DIFFERENCES","OBSERVED_STATIC_MANAGED_LIGHT_SCOPE_IDENTITIES","OBSERVED_STATIC_MANAGED_LIGHT_RAW_SIGNATURE_FORMS"]),
  focus:[a,b,c,e].every(q=>flags.every(k=>q[k]===false))&&a.providers_read===151&&a.game_assemblies_scanned===1&&a.methods===19512&&a.bodies===19118&&a.instructions===491490&&vec(a.exact_declaring_type_call_sites,10,327)&&eq(counts,[4,7])&&vec(b.focus_name_counts,10,11)&&sum(b.focus_name_counts.slice(0,6))===counts[0]&&sum(b.focus_name_counts.slice(6))===counts[1]&&eq(b.unresolved_declaring_type_call_sites,Array(10).fill(0))&&eq(b.same_name_definition_counts,Array(10).fill(1))&&counts.every((n,i)=>eq(b.focus_signature_partition[i],zeros(5,1,n))&&eq(b.unique_name_diagnosis_partition[i],zeros(5,4,n))&&eq(b.unique_name_property_partition[i],[0,n])&&vec(b.focus_previous_opcode_partition[i],9,n)),
  dimensions:counts.every((n,i)=>{const x=b.mismatch_dimensions[i],h=b.mismatch_cardinality[i];return x.length===10&&x.every(nat)&&x[3]===n&&x[9]<=n&&x.every((v,j)=>j===3||j===9||v===0)&&vec(h,10,n)&&h[0]===n-x[9]&&h[1]===x[9]&&h.slice(2).every(v=>v===0)&&sum(x)===h.reduce((t,v,j)=>t+v*(j+1),0)}),
  scope:eq(slots,[4,1,7,2])&&["scope_identity_mask_histogram","scope_reference_resolution","scope_definition_resolution","scope_endpoint_partition"].every(k=>c[k]?.length===4)&&slots.every((n,i)=>eq(c.scope_identity_mask_histogram[i],zeros(17,11,n))&&eq(c.scope_reference_resolution[i],zeros(6,1,n))&&eq(c.scope_definition_resolution[i],zeros(6,2,n))&&eq(c.scope_endpoint_partition[i],zeros(5,2,n))),
  raw:e.raw_signature_pair_support?.length===2&&e.raw_scope_slot_partition?.length===4&&counts.every((n,i)=>eq(e.raw_signature_pair_support[i],zeros(4,0,n)))&&slots.every((n,i)=>eq(e.raw_scope_slot_partition[i],zeros(5,0,n)))
 };
 const admitted=Object.values(checks).every(Boolean);return{checks,admitted,strictMethodIdentityAdmitted:false,runtimeBindingAdmitted:false,originalLightValuesAdmitted:false,scopeSlots:admitted?sum(slots):null,rawSupportedPairs:admitted?sum(counts):null};
}
const paths=process.argv.slice(2);if(paths.length!==4)throw Error('Usage: node audit_gt_managed_light_metadata.mjs focus.json difference.json scope.json raw.json');const out=auditLightMetadata(...paths.map(p=>JSON.parse(readFileSync(p,'utf8'))));console.log(JSON.stringify(out,null,2));if(!out.admitted)process.exitCode=1;
