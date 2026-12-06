// Independent aggregate-only audit. Authenticate official job/head/upload and pinned prior receipt separately.
// No original values, getter execution, scene or GPU evidence.
import {readFileSync} from "node:fs";
function audit(cur,prev,counts){
 const ck=(x,m)=>{if(!x)throw Error(m)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 ck(cur.status==="OBSERVED_STATIC_MANAGED_LIGHT_REFERENCE_PROVENANCE_PARTITION"&&cur.providers_read===151,"provider census");
 for(const k of ["XAPK","device","production","actual_sh_values_verified","scene_association_verified","runtime_reachability_verified"])ck(cur[k]===false,k);
 const {palette_getters_diagnostic:g,...rest}=cur;ck(eq(rest,prev),"prior replay");
 ck(counts.length===23&&counts.reduce((a,b)=>a+b,0)===385&&counts.at(-1)===71,"controls");
 ck(g.distinct_method_defs===5&&g.distinct_owner_defs===1&&g.distinct_root_fields===0&&g.distinct_terminal_fields===0&&g.sites.length===5,"identity census");
 const slots=prev.dynamic_palette_diagnostic.roots[0].constructors[0].slots;
 ck(slots.length===5&&eq(g.sites.map(s=>s.slot),[0,1,2,3,4]),"slot order");
 for(const [i,s] of g.sites.entries()){
  const p=slots[i],x=s.getter;
  ck(s.focus===p.focus&&s.type===p.type&&p.instance===2&&p.parameters===0&&p.match===2,"prior typed operand");
  ck(x.admission===3&&x.body===2&&x.call_kind===1&&x.receiver===2&&x.returns===1&&x.branches===0&&x.exact_branches===0,"raw getter admission");
  ck(x.unresolved===1&&x.field_paths.length===0,"unresolved return retained");
  ck(x.other_kinds.length===10&&x.other_kinds.every((v,k)=>v===(k===(i<3?6:9)?1:0)),"producer partition");
 }
 return {classification:"FIVE_EXACT_STATIC_GETTER_BODIES_ALL_RETURN_VALUES_UNRESOLVED",controls:385,providers:151,exactGetterDefinitions:5,ownerDefinitions:1,callReturnProducerSites:3,otherReturnProducerSites:2,unresolved:5};
}
const args=process.argv.slice(2);if(args.length!==3)throw Error("usage: node audit_gt_palette_getter_bodies.mjs official.json prior-observed.json control-counts.json");
console.log(JSON.stringify(audit(...args.map(p=>JSON.parse(readFileSync(p,"utf8")))),null,2));
