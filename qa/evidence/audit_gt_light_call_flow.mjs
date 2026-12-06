// Exact receipt comparison; raw local operand kind and structural origin are not strict resolution or runtime values.
import fs from "node:fs";
function audit(r,p){
 const need=(x,l)=>{if(!x)throw Error(l)},sum=a=>a.reduce((x,y)=>x+y,0),nat=x=>Number.isSafeInteger(x)&&x>=0;
 const canon=x=>Array.isArray(x)?`[${x.map(canon).join(",")}]`:x&&typeof x==="object"?`{${Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canon(x[k])).join(",")}}`:JSON.stringify(x);
 const eq=(a,b)=>canon(a)===canon(b),vector=(a,n)=>Array.isArray(a)&&a.length===n&&a.every(nat);
 need(r.run===47629892280&&r.job===146019770552&&r.head==="326558d59f35bef3c93eb57ede9728c44b674521"&&r.conclusion==="success"&&r.status==="ACTUAL_BOUNDED_ORIGINAL_CALL_OPERAND_AND_FLOW_CENSUS_PASS"&&r.actual_observed===true&&r.cleanup_pass===true&&r.exact_prior_aggregate_replayed===true,"receipt");
 need(p.run===47614310866&&p.conclusion==="success"&&r.prior_receipt_blob==="b73a8bfe46fe4ab7d68c71faef541da47a802104","prior");
 need(eq(r.authenticated_providers_before_after,[151,151])&&eq(r.controls_passed,[16,14,16,16,16,21,20,16,16,16,16,14,13,7,12])&&sum(r.controls_passed)===229,"controls_providers");
 const {call_flow_diagnostic:f,...old}=r.observed;
 need(eq(old,p.observed)&&old.providers_read===151,"prior_aggregate");
 need(["method_signature_resolution_verified","runtime_reachability_verified","actual_sh_values_verified","production","device","XAPK"].every(k=>r[k]===false&&old[k]===false)&&old.scene_association_verified===false,"scope");
 const b=old.call_body_diagnostic;need(b.distinct_definitions===2&&Array.isArray(f.groups)&&f.groups.length===2&&eq(b.body_outcomes,[[0,0,1],[0,0,1]]),"body");
 let calls=0,fields=0,slots=0,unknownReturns=0;const categories=Array(10).fill(0);
 for(let i=0;i<2;i++){
  const q=f.groups[i],c=b.body_counts[i];
  need(vector(c,9)&&Array.isArray(q.raw)&&q.raw.length===2&&q.raw.every(x=>vector(x,3))&&Array.isArray(q.scope)&&q.scope.length===2&&q.scope.every(x=>vector(x,5)),"shape");
  for(let j=0;j<2;j++)need(sum(q.raw[j])===c[5+j]&&sum(q.scope[j])===c[5+j]&&q.raw[j][2]===c[5+j]&&q.scope[j][1]===c[5+j],"raw_scope_body");
  need(vector(q.return_outcomes,6)&&vector(q.argument_outcomes,6)&&vector(q.return_categories,10)&&vector(q.argument_categories,10)&&nat(q.input_slots)&&q.unsupported_call_input_shapes===0,"flow_shape");
  need(sum(q.return_outcomes)===c[4]&&sum(q.argument_outcomes)===q.input_slots&&q.argument_outcomes[3]===q.input_slots&&sum(q.argument_categories)===q.input_slots,"stack_partition");
  need(q.return_outcomes[5]===c[4]&&sum(q.return_categories)===0&&q.return_states===1&&nat(q.argument_states)&&q.argument_states<=2048*q.input_slots,"unknown_returns");
  calls+=c[5];fields+=c[6];slots+=q.input_slots;unknownReturns+=q.return_outcomes[5];q.argument_categories.forEach((v,j)=>categories[j]+=v);
 }
 need(calls===3&&fields===12&&slots===6&&unknownReturns===2&&eq(categories,[0,0,0,0,2,0,0,0,0,4]),"totals");
 return {classification:"BOUNDED_STATIC_LOCAL_OPERAND_FLOW_ONLY",definitions:2,local_methoddef_calls:calls,local_fielddef_instructions:fields,structural_call_input_slots:slots,argument_origin_slots:categories[4],other_fixed_one_value_slots:categories[9],unknown_return_traces:unknownReturns,strict_method_resolution_verified:false,actual_return_values_verified:false,runtime_reachability_verified:false,actual_sh_values_verified:false,game_repair_verified:false};
}
function controls(r,p){let n=0;if(audit(r,p).unknown_return_traces!==2)throw Error("positive");n++;const bad=fn=>{const x=JSON.parse(JSON.stringify(r)),y=JSON.parse(JSON.stringify(p));fn(x,y);let fail=false;try{audit(x,y)}catch{fail=true}if(!fail)throw Error("negative");n++};bad(x=>x.observed.call_flow_diagnostic.groups[0].raw[0][2]++);bad(x=>x.observed.call_flow_diagnostic.groups[1].scope[1][1]--);bad(x=>x.observed.call_flow_diagnostic.groups[1].input_slots++);bad(x=>x.observed.call_flow_diagnostic.groups[0].return_outcomes=[0,0,0,1,0,0]);bad(x=>x.observed.call_flow_diagnostic.groups[1].argument_categories[9]--);bad(x=>x.observed.call_flow_diagnostic.groups[1].unsupported_call_input_shapes=1);bad(x=>x.observed.call_flow_diagnostic.groups[1].return_categories[2]=1);bad(x=>x.observed.call_body_diagnostic.body_counts[0][5]++);bad(x=>x.authenticated_providers_before_after[1]--);bad(x=>x.controls_passed.pop());bad(x=>x.actual_sh_values_verified=true);bad(x=>x.observed.runtime_reachability_verified=true);bad((x,y)=>y.observed.bodies--);bad(x=>x.cleanup_pass=false);return n;}
const a=process.argv.slice(2),t=a[0]==="--controls",p=t?a.slice(1):a;if(p.length!==2)throw Error("usage: [--controls] receipt.json prior.json");const [r,prior]=p.map(x=>JSON.parse(fs.readFileSync(x,"utf8")));console.log(JSON.stringify(t?{controls:controls(r,prior)}:audit(r,prior)));
