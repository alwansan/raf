// Actual static focused lighting signature census, joined to earlier authenticated census.
import {readFileSync} from 'node:fs';
function auditFocus(d,p){
 const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),nat=x=>Number.isSafeInteger(x)&&x>=0,sum=a=>a.reduce((s,x)=>s+x,0),names=d.focus_name_counts??[],sig=d.focus_signature_partition??[],op=d.focus_previous_opcode_partition??[],counts=[p.exact_declaring_type_call_sites?.[1],p.exact_declaring_type_call_sites?.[2]],scope=["method_signature_resolution_verified","runtime_reachability_verified","scene_association_verified","actual_sh_values_verified","production","device","XAPK"];
 const checks={
 scope:d.status==="OBSERVED_STATIC_MANAGED_LIGHT_FOCUS_SIGNATURE_CANDIDATES"&&p.status==="OBSERVED_STATIC_MANAGED_LIGHT_PROVIDER_CANDIDATES"&&scope.every(k=>d[k]===false&&p[k]===false),
 prior:["providers_read","game_assemblies_scanned","methods","bodies","instructions","target_type_definition_counts","exact_declaring_type_call_sites","unresolved_declaring_type_call_sites","methods_with_exact_declaring_type_call_sites"].every(k=>eq(d[k],p[k]))&&d.providers_read===151&&counts[0]===4&&counts[1]===7,
 population:names.length===10&&names.every(nat)&&sum(names.slice(0,6))===counts[0]&&sum(names.slice(6))===counts[1],
 partitions:sig.length===2&&op.length===2&&sig.every((a,i)=>a.length===5&&a.every(nat)&&sum(a)===counts[i])&&op.every((a,i)=>a.length===9&&a.every(nat)&&sum(a)===counts[i]),
 observed: eq(sig,[[0,4,0,0,0],[0,7,0,0,0]])&&eq(names,[0,1,0,1,1,1,0,2,2,3])&&eq(op,[[0,0,0,0,0,0,1,3,0],[0,1,1,0,1,0,4,0,0]])
 };const admitted=Object.values(checks).every(Boolean);return {checks,admitted,focusCalls:admitted?sum(counts):null,unmatchedSignatureKeys:admitted?sig.reduce((s,a)=>s+a[1],0):null,exactPropertySignatures:admitted?sig.reduce((s,a)=>s+a[4],0):null,previousOpcodeIsArgumentProven:false,runtimeAdmitted:false};
}
const paths=process.argv.slice(2);if(paths.length!==2)throw Error('Use focus.json prior-census.json');const r=auditFocus(...paths.map(p=>JSON.parse(readFileSync(p,'utf8'))));console.log(JSON.stringify(r,null,2));if(!r.admitted)process.exitCode=1;
