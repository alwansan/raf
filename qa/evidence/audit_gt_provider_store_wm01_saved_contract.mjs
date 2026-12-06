// Static aggregate and source-text contract only; authenticate runs/source/artifacts separately.
import {readFileSync} from "node:fs";
function audit(g,prior,counts,p,j,py,cs){
 const ck=(x,m)=>{if(!x)throw Error(m)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),norm=s=>s.replace(/\s/g,"");
 const {palette_provider_stores_diagnostic:d,...rest}=g;ck(eq(rest,prior),"prior aggregate");
 ck(g.providers_read===151&&counts.length===23&&counts.reduce((a,b)=>a+b,0)===419&&counts.at(-1)===105,"controls");
 for(const k of ["XAPK","device","production","actual_sh_values_verified","scene_association_verified","runtime_reachability_verified"])ck(g[k]===false,k);
 ck(d.target_fields===3&&d.roots.length===1&&d.roots[0].id===1,"root identity");
 const c=d.roots[0].census;ck(c.methods===19512&&c.bodies===19118&&c.refs===8&&c.reads===7&&c.stores.length===1&&c.addresses===0&&c.other===0&&c.rejected===0&&c.unresolved_member_refs===0,"module census");
 const a=c.descriptor;ck(a.serialization===4&&a.field_type_base===4&&a.owner_base===1&&a.assignments.methods===12&&a.assignments.stores===1&&a.assignments.reads===7&&eq(a.assignments.lifecycle,[1,0,0,0,0,0]),"root descriptor");
 const s=c.stores[0];ck(s.endpoint===1&&s.body===2&&s.parameters===0&&s.receiver===2&&s.lifecycle===0&&s.same_declaring_type===true&&s.detail.kind===7&&s.detail.typed===2&&s.description.local_endpoint===2&&s.ctor_map===1&&eq(s.mapped_slots,[0,0,0])&&s.inputs.length===0&&s.returns.length===0,"constructor boundary");
 ck(prior.palette_owner_binding_diagnostic.fields.length===3&&prior.palette_owner_binding_diagnostic.upstream[0].arguments[1].path.serialization[4]===1,"prior root shape");
 ck(p.status==="OBSERVED_SCALAR_VALUE_PROVENANCE"&&eq(p.provenance.anonymous_rows.filter(x=>x.saved).map(x=>[x.ordinal,x.dimension]),[[3,4],[4,4]]),"saved ordinals");
 ck(j.status==="OBSERVED_SOURCE_CANDIDATE_JOINT_ANDROID"&&j.source_candidate_joint_contrasts_admitted===true&&j.original_runtime_field_value_verified===false&&j.perturbation.rows.constructor_saved_rgba.finite_nonblack===192,"joint reference");
 const labels=["baseline","constructor_only","saved_3_only","saved_4_only","saved_pair_only","constructor_saved_3","constructor_saved_4","constructor_saved_pair","constructor_synthetic_fragment","baseline_rollback","constructor_saved_3_repeat","constructor_saved_4_repeat","constructor_saved_pair_repeat"],masks=[0,33,64,128,192,97,161,225,63,0,97,161,225];
 ck(norm(py).includes(`LABELS=(${labels.map(x=>JSON.stringify(x)).join(",")})`)&&norm(cs).includes(`PerturbLabels={${labels.map(x=>JSON.stringify(x)).join(",")}}`),"arm labels");
 ck(norm(py).includes(`MASKS=(${masks.join(",")})`)&&norm(cs).includes(`PerturbMasks={${masks.join(",")}}`),"arm masks");
 ck(norm(cs).includes('n.kind=="saved_rgba_candidate"&&((i==3&&(mask&64)!=0)||(i==4&&(mask&128)!=0))')&&norm(cs).includes('if(i==2&&(mask&32)!=0)returnFromBits(p.constructor_bits)'),"exact overrides");
 ck(norm(py).includes('=={items[3]["property"],items[4]["property"]}')&&norm(cs).includes("Need(exact.ContainsKey(3)&&exact.ContainsKey(4)"),"private identity join");
 ck(masks.filter((_,i)=>[5,6,7,10,11,12].includes(i)).every(x=>(x&30)===0),"no synthetic fragments");
 return {classification:["STATIC_PROVIDER_PARAMETERLESS_CONSTRUCTION_NOT_INITIAL_VALUES","PINNED_SAVED_COLOR_SINGLETON_CONTRACT_ONLY"],GTControls:419,observedRootStores:1,observedRootReads:7,constructorParameters:0,unmappedSlots:3,armMasks:masks,originalSceneValueVerified:false};
}
const args=process.argv.slice(2);if(args.length!==7)throw Error("usage: node audit_gt_provider_store_wm01_saved_contract.mjs gt.json gt-prior.json gt-controls.json scalar.json joint.json saved.py saved.cs");
console.log(JSON.stringify(audit(...args.map((p,i)=>i<5?JSON.parse(readFileSync(p,"utf8")):readFileSync(p,"utf8"))),null,2));
