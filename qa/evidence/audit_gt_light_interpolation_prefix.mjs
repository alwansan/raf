// Independent aggregate audit; renderer expression shape is not live binding.
import fs from "node:fs";
const need=(x,k)=>{if(!x)throw Error(k)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),sum=a=>a.reduce((s,v)=>s+v,0);
function audit(r,p,o){
 need(r.run===47641488814&&r.job===146056663183&&r.head==="80632c97b8528d931116becd680634d9d3322296"&&r.conclusion==="success"&&r.cleanup_pass===true&&eq(r.authenticated_providers_before_after,[151,151]),"three_receipt");
 need(p.run===47640707635&&p.conclusion==="success"&&sum(r.controls_passed)===301&&sum(p.controls_passed)===296&&eq(r.controls_passed.slice(0,-1),p.controls_passed.slice(0,-1)),"prior_controls");
 const {scalar_partition_diagnostic:d,...rest}=r.observed;
 const {scalar_partition_diagnostic:old,...prev}=p.observed;
 need(eq(rest,prev)&&eq(d.groups[1],old.groups[1]),"exact_prior_replay");
 const a=d.groups[0],b=old.groups[0];
 need(eq(a,{...b,caller_outcomes:[0,0,0,1],synthetic_cases:2197,synthetic_pass:2197})&&b.synthetic_cases===0&&eq(b.caller_outcomes,[0,1,0,0])&&a.caller_argument_slots===3&&a.caller_nodes===8&&a.caller_instructions===8&&a.synthetic_cases===13**3&&eq(a.partition_return_symbols,[2,1,1,1,1,3,1]),"three_slot_admission");
 const {renderer_contract_diagnostic:c,...replayed}=o;
 need(eq(replayed,r.observed),"exact_three_slot_replay");
 need(["XAPK","actual_sh_values_verified","device","method_signature_resolution_verified","production","runtime_reachability_verified","scene_association_verified"].every(k=>o[k]===false)&&o.providers_read===151,"scope");
 need(c.groups.length===2&&eq(c.groups[0],{matched_channels:1,prefix:[1,0,0,0,0,0],shape:[0,1,0,0]})&&eq(c.groups[1],{matched_channels:4,prefix:[4,1,1,1,0,0],shape:[0,0,1,0]}),"renderer_shape_prefix");
 // prefix columns: instructions, calls, argument stores, slot2 stores, address loads, branches.
 return {classification:"ORDERED_INTERPOLATION_SUFFIX_SHAPES_ONLY",synthetic_scalar_triples:2197,synthetic_scalar_matches:2197,scalar_channels:1,vector_channels:4,vector_prefix_calls:1,vector_prefix_argument_stores:1,vector_prefix_slot2_stores:1,prefix_value_semantics_verified:false,live_renderer_inputs_verified:false,actual_sh_values_verified:false};
}
function controls(r,p,o){
 let n=0;audit(r,p,o);n++;
 const bad=fn=>{const a=[r,p,o].map(x=>JSON.parse(JSON.stringify(x)));fn(...a);let f=false;try{audit(...a)}catch{f=true}need(f,"negative");n++};
 bad(a=>a.observed.scalar_partition_diagnostic.groups[0].synthetic_pass--);
 bad(a=>a.observed.scalar_partition_diagnostic.groups[0].caller_argument_slots=2);
 bad(a=>a.observed.scalar_partition_diagnostic.groups[0].caller_nodes--);
 bad(a=>a.authenticated_providers_before_after[1]--);
 bad((a,b)=>b.observed.methods--);
 bad((a,b,c)=>c.renderer_contract_diagnostic.groups[1].prefix[3]=0);
 bad((a,b,c)=>c.renderer_contract_diagnostic.groups[1].prefix[1]=0);
 bad((a,b,c)=>c.renderer_contract_diagnostic.groups[1].matched_channels=3);
 bad((a,b,c)=>c.renderer_contract_diagnostic.groups[0].shape=[0,0,1,0]);
 bad((a,b,c)=>c.runtime_reachability_verified=true);
 bad((a,b,c)=>c.actual_sh_values_verified=true);
 bad((a,b,c)=>c.scalar_partition_diagnostic.groups[0].synthetic_cases--);
 return n;
}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;
if(files.length!==3)throw Error("usage: [--controls] three-receipt.json two-slot-prior-receipt.json renderer-official-observation.json");
const [r,p,o]=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));
console.log(JSON.stringify(test?{controls:controls(r,p,o)}:audit(r,p,o)));
