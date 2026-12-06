// Read-only audit of exact managed initializer endpoints, not runtime values.
import fs from "node:fs";
const need=(v,k)=>{if(!v)throw Error(k)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),sum=a=>a.reduce((s,v)=>s+v,0);
function audit(a){
 const [g,p,checks]=a;
 need(p.run===47652413704&&p.job===146091235036&&p.conclusion==="success"&&p.cleanup_pass===true&&sum(p.controls_passed)===354,"prior_receipt");
 const {target_initializers_diagnostic:d,...rest}=g;
 need(eq(rest,p.observed)&&g.providers_read===151&&["XAPK","actual_sh_values_verified","device","method_signature_resolution_verified","production","runtime_reachability_verified","scene_association_verified"].every(k=>g[k]===false),"replay_scope");
 need(checks.length===23&&sum(checks)===359&&checks.at(-1)===45,"authored_controls");
 need(p.observed.target_assignments_diagnostic.roots.length===2&&p.observed.target_assignments_diagnostic.roots.every(x=>x.assignments.stores===1),"prior_roots");
 const mapping=admission=>({admission,distinct_slots:0,duplicate_slots:0,exact_slots:0,other_stores:0,parameters:0,stores:0});
 const inp=(kind,role)=>({argument:0,color_constant_shape:0,kind,role,typed:2});
 const ctor={admission:2,constructor_mapping:mapping(1),endpoint_body:2,endpoint_parameters:0,inputs:[],producer:1,return_newobj:0,return_other:0,return_sites:0,return_typed:0,return_unknown:0,returned_constructors:[],stores:1};
 const call={admission:2,constructor_mapping:mapping(0),endpoint_body:2,endpoint_parameters:3,inputs:[inp(6,11),inp(5,1),inp(6,5)],producer:2,return_newobj:0,return_other:2,return_sites:2,return_typed:1,return_unknown:0,returned_constructors:[],stores:1};
 need(eq(d,{roots:[ctor,call]}),"initializer_partition");
 return {classification:"TWO_EXACT_ROOT_INITIALIZER_ENDPOINTS_RETURN_VALUES_UNRESOLVED",root_endpoints:2,constructor_endpoints:1,call_endpoints:1,typed_call_inputs:3,return_sites:2,typed_return_sites:1,direct_returned_constructors:0,constructor_target_stores_in_direct_endpoint:0,live_values_verified:false};
}
function controls(a){audit(a);let n=1;const bad=f=>{const b=JSON.parse(JSON.stringify(a));f(b);let fail=false;try{audit(b)}catch{fail=true}need(fail,"negative");n++};const roots=b=>b[0].target_initializers_diagnostic.roots;
 bad(b=>b[1].job++);bad(b=>b[0].runtime_reachability_verified=true);bad(b=>b[2][22]--);bad(b=>roots(b)[0].constructor_mapping.admission=2);bad(b=>roots(b)[0].constructor_mapping.stores=3);bad(b=>roots(b)[1].inputs[0].typed=1);bad(b=>roots(b)[1].return_typed=2);bad(b=>roots(b)[1].return_newobj=1);bad(b=>roots(b)[1].return_unknown=1);bad(b=>roots(b)[1].admission=1);return n;}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;
if(files.length!==3)throw Error("usage: [--controls] gt-official.json prior-assignments-receipt.json authored-control-counts.json");
const a=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));console.log(JSON.stringify(test?{controls:controls(a)}:audit(a)));
