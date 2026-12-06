// Safe aggregate replay: static sink association does not prove runtime values,
// live scene binding, all inputs' origins, or native engine delivery.
import fs from "node:fs";
const need=(x,k)=>{if(!x)throw Error(k)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),sum=a=>a.reduce((s,v)=>s+v,0);
function audit(p,prev,o){
 need(p.run===47643336439&&p.conclusion==="success"&&p.cleanup_pass===true&&p.prefix_binding_verified===true&&p.renderer_integration_verified===false&&sum(p.controls_passed)===314&&eq(p.authenticated_providers_before_after,[151,151])&&eq(p.observed,prev),"prior_receipt");
 const {sink_association_diagnostic:a,...rest}=o;
 need(eq(rest,prev)&&o.providers_read===151,"exact_prior_replay");
 need(["XAPK","actual_sh_values_verified","device","method_signature_resolution_verified","production","runtime_reachability_verified","scene_association_verified"].every(k=>o[k]===false),"scope");
 const expected=[
 {admission:[0,0,1],channels:[0,1,0],direct_sink:[0,1,0],flow:[[0,0,0,0,1],[0,0,1,0,0],[0,0,1,0,0]],focus:[0,0,0,0,0,0,0,0,1,0],inputs:[[0,0,0,0,0,0,0,0,1,0],[0,0,0,0,0,1,0,0,0,0],[0,0,0,0,0,0,1,0,0,0]],unique_sites:1},
 {admission:[0,0,3],channels:[3,0,0],direct_sink:[0,0,3],flow:[[0,0,3,0,0],[0,0,0,0,3],[0,0,3,0,0]],focus:[0,0,0,1,1,1,0,0,0,0],inputs:[[0,0,0,0,0,0,3,0,0,0],[0,0,0,0,0,0,0,0,3,0],[0,0,0,0,0,0,0,0,0,3]],unique_sites:3}];
 need(eq(a,{groups:expected}),"fixed_site_partition");
 for(const g of a.groups){
  const n=g.unique_sites,ad=g.admission[2];
  need(sum(g.channels)===n&&sum(g.admission)===n&&ad===n&&sum(g.direct_sink)===ad&&sum(g.focus)===ad&&g.inputs.length===3&&g.flow.length===3&&g.inputs.every(x=>sum(x)===ad)&&g.flow.every(x=>sum(x)===ad),"partition_balance");
 }
 const groups=a.groups;
 const originSlots=sum(groups.map(g=>sum(g.flow.map(x=>sum(x))))),stableCategorySlots=sum(groups.map(g=>sum(g.flow.map(x=>x[2])))),unknownSlots=sum(groups.map(g=>sum(g.flow.map(x=>x[4]))));
 need(originSlots===12&&stableCategorySlots===8&&unknownSlots===4,"origin_partition");
 return {classification:"STATIC_RENDERSETTINGS_ASSOCIATION_FOUR_SITES_INPUT_VALUES_OPEN",raw_admitted_sites:4,direct_interpolation_sink:3,indirect_sink:1,scalar_reflection_intensity:1,vector_ambient_color_sinks:3,physical_input_slot_observations:12,structurally_single_category_slots:8,unknown_category_slots:4,live_values_verified:false};
}
function controls(a){audit(...a);let n=1;const bad=fn=>{const b=JSON.parse(JSON.stringify(a));fn(b);let f=false;try{audit(...b)}catch{f=true}need(f,"negative");n++};
 bad(b=>b[0].controls_passed.pop());
 bad(b=>b[1].providers_read--);
 bad(b=>b[2].actual_sh_values_verified=true);
 bad(b=>b[2].runtime_reachability_verified=true);
 bad(b=>b[2].sink_association_diagnostic.groups[0].direct_sink=[0,0,1]);
 bad(b=>b[2].sink_association_diagnostic.groups[1].unique_sites=4);
 bad(b=>b[2].sink_association_diagnostic.groups[0].focus=[0,1,0,0,0,0,0,0,0,0]);
 bad(b=>b[2].sink_association_diagnostic.groups[1].flow[1]=[0,0,3,0,0]);
 bad(b=>b[2].sink_association_diagnostic.groups[1].inputs[2][9]=2);
 bad(b=>b[2].sink_association_diagnostic.groups[1].admission=[0,1,2]);
 bad(b=>b[2].sink_association_diagnostic.groups[1].channels=[2,1,0]);
 bad(b=>b[2].scene_association_verified=true);
 return n;
}
const args=process.argv.slice(2),test=args[0]==="--controls",files=test?args.slice(1):args;
if(files.length!==3)throw Error("usage: [--controls] gt-prefix-receipt.json gt-prefix-official.json gt-sink-official.json");
const a=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));
console.log(JSON.stringify(test?{controls:controls(a)}:audit(...a)));
