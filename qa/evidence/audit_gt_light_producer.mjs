// Bounded aggregate-only IL producer audit; no actual argument values or runtime claims.
import {readFileSync} from 'node:fs';
function auditProducer(d,p){
 const old=p.observed??{},eq=(x,y)=>JSON.stringify(x)===JSON.stringify(y),nat=x=>Number.isSafeInteger(x)&&x>=0,keys=["producer_boundary_partition","producer_direct_partition","producer_terminal_partition","producer_local_trace_partition"],sum=a=>a.reduce((n,x)=>n+x,0),sizes=[4,10,10,5];
 const checks={
 lineage:p.run===47592632172&&p.head==="3423f3a297d632040dfdf49c2dee3bf8dac796ba"&&p.conclusion==="success"&&p.cleanup_pass===true&&eq(p.authenticated_providers_before_after,[151,151]),
 replay:Object.keys(old).filter(k=>k!=="status").every(k=>eq(old[k],d[k]))&&Object.keys(d).length===Object.keys(old).length+4&&d.status==="OBSERVED_STATIC_MANAGED_LIGHT_ARGUMENT_PRODUCER_PARTITION",
 scope:["method_signature_resolution_verified","runtime_reachability_verified","scene_association_verified","actual_sh_values_verified","production","device","XAPK"].every(k=>d[k]===false),
 partitions:keys.every((k,i)=>d[k]?.length===2&&d[k].every((r,j)=>r.length===sizes[i]&&r.every(nat)&&sum(r)===[4,7][j])),
 relation:keys.every(k=>Array.isArray(d[k]))&&[0,1].every(i=>{const b=d[keys[0]][i],a=d[keys[1]][i],t=d[keys[2]][i],l=d[keys[3]][i];return b[3]===sum(a)&&a[8]===sum(l.slice(1))&&l[0]===sum(a)-a[8]&&t[8]===0&&t[0]===a[0]+l[2]+l[3]+l[4]&&t.slice(1).every((n,j)=>j===7||n>=a[j+1])&&sum(t.slice(1))-sum(a.slice(1))+a[8]===l[1]}),
 observed:eq(d.producer_boundary_partition,[[0,0,0,4],[0,0,0,7]])&&eq(d.producer_direct_partition,[[0,0,0,0,0,1,3,0,0,0],[0,1,1,0,0,4,0,0,1,0]])&&eq(d.producer_terminal_partition,[[0,0,0,0,0,1,3,0,0,0],[1,1,1,0,0,4,0,0,0,0]])&&eq(d.producer_local_trace_partition,[[4,0,0,0,0],[6,0,1,0,0]])
 };return{checks,admitted:Object.values(checks).every(Boolean),literalValuesAdmitted:false,runtimeReachabilityAdmitted:false,productionAdmitted:false};
}
const a=process.argv.slice(2);if(a.length!==2)throw Error('Usage: node audit_gt_light_producer.mjs actual.json prior.json');const q=auditProducer(...a.map(p=>JSON.parse(readFileSync(p,'utf8'))));console.log(JSON.stringify(q,null,2));if(!q.admitted)process.exitCode=1;
