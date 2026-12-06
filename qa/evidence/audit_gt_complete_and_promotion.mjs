// Independent aggregate checks: complete static lighting signatures and reusable private initializer installation; no runtime promotion.
import {readFileSync} from 'node:fs';
function auditComplete(d,s,p,l,sf,sk){
 const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),o=d.observed??{},old=p.observed??{},flags=["production","device","XAPK"],safe=(x,ks)=>ks.every(k=>x?.[k]===false),controls=[16,14,16,16,16,21];
 const check={
 lineage:d.status==="ACTUAL_STATIC_MANAGED_LIGHT_COMPLETE_SIGNATURE_CANDIDATES"&&d.run===47592632172&&d.job===145902282217&&d.head==="3423f3a297d632040dfdf49c2dee3bf8dac796ba"&&d.artifact===15963780640&&d.conclusion==="success"&&d.prior_original_run===p.run&&p.run===47588158333&&p.conclusion==="success"&&d.source_free_run===s.run&&s.run===47592541455&&s.conclusion==="success"&&s.head==="623e0c3f625668ba856dd64744321eefeef074a2"&&s.scanner_blob==="8674bdfc2cae4a063d49db2575522392355fca5e",
 controls:eq(d.controls_passed,controls)&&eq(s.controls_passed,controls)&&eq(d.authenticated_providers_before_after,[151,151])&&d.cleanup_pass===true&&s.source_free===true&&s.actual_original_observed===false&&s.strict_gate_unchanged===true&&["rawOk","ownerOk","paramOk","assemblyOk","complete","scopeMatches","keyEqual"].every(k=>s.synthetic_checks[k]===true&&sf?.[k]===true)&&sk?.ownerScopeKind==="AssemblyNameReference"&&sk.parameterScopeKind==="AssemblyNameReference"&&sk.rawParameterScopeKind==="AssemblyReference"&&sk.rawOwnerScopeKind==="TypeReference"&&sk.rawScopeIsNil===false&&sk.assemblyReferenceCount===2&&sf.rawScopeToken===sf.cecilScopeToken&&sf.rawVersion===sf.cecilVersion&&sf.rawCulture===sf.cecilCulture&&sf.rawFlags===sf.cecilFlags&&sf.rawKeyLength===sf.cecilKeyLength,
 replay:eq(o,l)&&Object.keys(old).filter(k=>k!=="status").every(k=>eq(old[k],o[k]))&&Object.keys(o).length===Object.keys(old).length+2&&o.status==="OBSERVED_STATIC_MANAGED_LIGHT_COMPLETE_SIGNATURE_CANDIDATES",
 partition:eq(o.complete_signature_candidate_partition,[[4,0,0,0],[7,0,0,0]])&&eq(o.complete_signature_slot_partition,[[4,0,0,0,0],[1,3,0,0,0],[7,0,0,0,0],[2,5,0,0,0]])&&o.complete_signature_slot_partition.every((r,i)=>r[0]===o.raw_scope_slot_partition[i][0]&&r.reduce((a,b)=>a+b,0)===[4,4,7,7][i])&&eq(o.focus_signature_partition,[[0,4,0,0,0],[0,7,0,0,0]]),
 scope:[d,s,p].every(x=>safe(x,flags)&&x.all_gates_open===true)&&safe(o,[...flags,"actual_sh_values_verified","method_signature_resolution_verified","runtime_reachability_verified","scene_association_verified"])
 };return {check,admitted:Object.values(check).every(Boolean),strictIdentity:false,runtimeBinding:false,originalValues:false};
}
function auditPromotion(a,v,t,g){
 const eq=(x,y)=>JSON.stringify(x)===JSON.stringify(y),all=(x,k,v)=>k.every(k=>x?.[k]===v);
 const base=Object.keys(g.prepared).filter(k=>k!=="status");
 const checks={prior:g.run===47589069017&&g.conclusion==="success"&&g.observed.original_compiled_prefix_parity_verified===true&&g.observed.exact_prefix_and_base_call_sites===2&&g.observed.whole_method_equivalence_verified===false,
 prepare:a?.status==="PREPARED_PRIVATE_PINNED_INITIALIZER_PROMOTION"&&base.every(k=>eq(a[k],g.prepared[k]))&&all(a,["deterministic_double_generation","atomic_install_observed","idempotent_install_observed","source_meta_pin_verified"],true),
 trial:eq(t,g.trial),
 compiled:eq(v,g.observed)&&v.exact_prefix_and_base_call_sites===2&&v.original_compiled_prefix_parity_verified===true&&all(v,["whole_method_equivalence_verified","original_runtime_binding_verified","original_destination_script_identity_verified","production","device","XAPK"],false)};
 return {checks,admitted:Object.values(checks).every(Boolean),productionAdmitted:false};
}
const [mode,...paths]=process.argv.slice(2),args=paths.map(p=>JSON.parse(readFileSync(p,'utf8')));const q=mode==='light'&&args.length===6?auditComplete(...args):mode==='promotion'&&args.length===4?auditPromotion(...args):null;if(!q)throw Error('Usage: light actual.json source-free.json prior.json official.json synthetic-checks.json synthetic-scope.json OR promotion prepare.json compiled.json trial.json prior.json');console.log(JSON.stringify(q,null,2));if(!q.admitted)process.exitCode=1;
