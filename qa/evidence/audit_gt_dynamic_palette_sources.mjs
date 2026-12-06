// Independent aggregate-only check. Authenticate official job/head/upload and receipt separately.
// No original runtime reachability, scene association, or numeric value evidence.
import {readFileSync} from "node:fs";
function audit(current,prior,counts){
 const ck=(p,m)=>{if(!p)throw Error(m)}, eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 ck(current.status==="OBSERVED_STATIC_MANAGED_LIGHT_REFERENCE_PROVENANCE_PARTITION"&&current.providers_read===151,"status/providers");
 for(const k of ["XAPK","device","production","actual_sh_values_verified","scene_association_verified","runtime_reachability_verified"])ck(current[k]===false,k);
 const {dynamic_palette_diagnostic:d,...rest}=current;
 ck(eq(rest,prior),"exact prior replay");
 ck(counts.length===23&&counts.reduce((a,b)=>a+b,0)===379&&counts.at(-1)===65,"control counts");
 ck(d.max_depth===4&&d.max_nodes===32&&d.roots.length===1,"bounded roots");
 const r=d.roots[0];
 ck(r.admission===2&&r.body===2&&r.depth===1&&r.parameters===0&&r.receiver===3,"admitted local call");
 ck(r.returns===1&&r.origins.length===1&&r.unresolved===0&&r.nulls===0&&r.branches===0&&r.verified_branches===0&&r.children.length===0&&r.inputs.length===0,"bounded syntactic census");
 const o=r.origins[0];
 ck(o.kind===7&&o.match===2&&o.origins.length===1&&o.origins[0].local_endpoint===2&&o.origins[0].endpoint_body===2,"exact constructor origin");
 ck(r.constructors.length===1,"constructor count");
 const c=r.constructors[0],m=c.mapping;
 ck(m.admission===2&&m.parameters===5&&m.stores===3&&m.distinct_slots===3&&m.exact_slots===3&&m.duplicate_slots===0&&m.other_stores===2,"constructor mapping");
 ck(c.slots.length===5&&c.slots.every((s,i)=>s.slot===i&&s.kind===6&&s.instance===2&&s.match===2&&s.parameters===0&&s.literal===0&&s.api===0&&s.color_api===0&&s.inputs.length===0&&s.receiver?.kind===4&&s.receiver?.match===2&&s.receiver?.type===11),"dynamic input sources");
 ck(eq(c.slots.map(s=>s.focus),[3,4,5,0,0])&&eq(c.slots.map(s=>s.type),[4,4,4,3,3]),"target mapping");
 const p=prior.palette_sources_diagnostic.palettes;
 ck(p.length===1&&p[0].length===5,"prior palette");
 ck(p[0].every((s,i)=>s.slot===i&&s.match===2&&s.focus===c.slots[i].focus&&s.type===c.slots[i].type),"palette role alignment");
 ck(p[0].slice(0,3).every(s=>s.api===5&&s.color_api===1&&s.instance===1&&s.kind===6)&&p[0].slice(3).every(s=>s.kind===2&&s.literal===3),"prior default sources");
 return {classification:"STATIC_ALTERNATE_PALETTE_CONSTRUCTOR_SOURCES_ONLY",controls:379,providers:151,dynamicGetterCandidates:5,mappedColorTargets:3,otherConstructorStores:2};
}
const args=process.argv.slice(2);if(args.length!==3)throw Error("usage: node audit_gt_dynamic_palette_sources.mjs official.json prior-observed.json control-counts.json");
console.log(JSON.stringify(audit(...args.map(p=>JSON.parse(readFileSync(p,"utf8")))),null,2));
