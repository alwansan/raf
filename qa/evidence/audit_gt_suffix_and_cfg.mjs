// Aggregate-only diagnostics: normalized post-constructor suffix and static CFG reaching stores. No production admission.
import {readFileSync} from 'node:fs';
function auditSuffix(d,p){
 const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),old=p.compiled_parity??{},rows=d.suffix??[],fields=["OriginalInstructions","RebuiltInstructions","OriginalNonNops","RebuiltNonNops","OriginalLocals","RebuiltLocals","OriginalInitLocals","RebuiltInitLocals","Outcome"],scope=["whole_method_equivalence_verified","original_destination_script_identity_verified","original_runtime_binding_verified","literal_compatibility_verified","production","device","XAPK"];
 const checks={
 lineage:p.run===47591825688&&p.head==="e43f415ef06845d4dd89be6c3ffd85d92983edea"&&p.conclusion==="success"&&p.installer_controls_passed===15&&old.exact_prefix_and_base_call_sites===2&&old.original_compiled_prefix_parity_verified===true,
 replay:Object.keys(old).filter(k=>k!=="status").every(k=>eq(d[k],old[k]))&&Object.keys(d).length===Object.keys(old).length+3&&d.status==="OBSERVED_AUTHENTICATED_CONSTRUCTOR_SUFFIX_DIAGNOSTIC"&&d.strict_prefix_replayed===true,
 scope:scope.every(k=>d[k]===false)&&d.same_run_loaded_assembly_pin_verified===true&&d.original_export_unchanged===true&&d.trial_inputs_unchanged===true,
 suffix:rows.length===2&&rows.every(r=>Object.keys(r).length===fields.length&&fields.every(k=>Object.hasOwn(r,k))&&["Original","Rebuilt"].every(k=>r[k+"Instructions"]===1&&r[k+"NonNops"]===1&&r[k+"Locals"]===0&&r[k+"InitLocals"]===false)&&r.Outcome===5),
 partition:eq(d.suffix_outcome_counts,[0,0,0,0,0,2])&&d.suffix_outcome_counts.every((n,i)=>n===rows.filter(r=>r.Outcome===i).length)
 };return{checks,admitted:Object.values(checks).every(Boolean),wholeMethodAdmitted:false,runtimeAdmitted:false,productionAdmitted:false};
}
function auditCfg(d,p){
 const old=p.observed??{},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),nat=x=>Number.isSafeInteger(x)&&x>=0,sum=a=>a.reduce((n,x)=>n+x,0),out=d.cfg_outcome_partition??[],store=d.cfg_reaching_store_counts??[],orig=d.cfg_store_origin_partition??[],entry=d.cfg_entry_path_counts??[];
 const checks={
 lineage:p.run===47594324374&&p.head==="3e49bc330cdfe1ec9e8a7b92470a902d6d5f12ba"&&p.conclusion==="success"&&p.cleanup_pass===true&&eq(p.authenticated_providers_before_after,[151,151])&&eq(old.producer_local_trace_partition,[[4,0,0,0,0],[6,0,1,0,0]]),
 replay:Object.keys(old).filter(k=>k!=="status").every(k=>eq(d[k],old[k]))&&Object.keys(d).length===Object.keys(old).length+4&&d.status==="OBSERVED_STATIC_MANAGED_LIGHT_CFG_PRODUCER_PARTITION",
 scope:["method_signature_resolution_verified","runtime_reachability_verified","scene_association_verified","actual_sh_values_verified","production","device","XAPK"].every(k=>d[k]===false),
 partition:out.length===2&&orig.length===2&&store.length===2&&entry.length===2&&[0,1].every(i=>out[i].length===8&&out[i].every(nat)&&sum(out[i])===[4,7][i]&&sum(out[i].slice(1))===old.producer_local_trace_partition[i][2]&&orig[i].length===10&&orig[i].every(nat)&&orig[i][8]===0&&nat(store[i])&&store[i]<=256*sum(out[i].slice(1))&&sum(orig[i])===store[i]&&entry[i]===out[i][3]&&(!out[i][7]||orig[i][0]>0)),
 observed:eq(out,[[4,0,0,0,0,0,0,0],[6,0,0,0,0,0,0,1]])&&eq(store,[0,4])&&eq(orig,[[0,0,0,0,0,0,0,0,0,0],[1,0,0,0,0,0,1,0,0,2]])&&eq(entry,[0,0])
 };return{checks,admitted:Object.values(checks).every(Boolean),uniqueOriginAdmitted:false,runtimeAdmitted:false,productionAdmitted:false};
}
const [mode,...paths]=process.argv.slice(2);if(paths.length!==2||!['suffix','cfg'].includes(mode))throw Error('Usage: node audit_gt_suffix_and_cfg.mjs suffix|cfg actual.json prior.json');const a=paths.map(p=>JSON.parse(readFileSync(p,'utf8'))),q=mode==='suffix'?auditSuffix(...a):auditCfg(...a);console.log(JSON.stringify(q,null,2));if(!q.admitted)process.exitCode=1;
