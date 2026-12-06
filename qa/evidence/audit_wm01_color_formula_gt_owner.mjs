// Static official aggregate-only verifier. Authenticate source, run and artifact metadata separately.
import {readFileSync} from "node:fs";
function audit(w,m,g,prior,counts){
 const ck=(x,msg)=>{if(!x)throw Error(msg)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 ck(w.status==="OBSERVED_COLOR_PROVIDER_FORMULA"&&w.ordinal===4&&w.measurement_complete===true,"formula header");
 for(const k of ["XAPK","game_runtime","physical_phone","original_managed_execution_verified","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","white_mesh_repair_verified"])ck(w[k]===false,k);
 const f=w.formula;ck(f.exact_provider_and_argument_expression===true&&f.original_constructor_or_runtime_values_admitted===false&&f.distinct_caller_fields===3,"formula scope");
 ck(eq(f.provider_expression,["color",...["r","g","b","a"].map(c=>["mul",["channel",c,["arg",0]],["arg",1]])]),"four channels");
 ck(eq(f.caller_argument_shapes,[["field",0,"color",["this"]],["add",["f32","literal"],["mul",["field",1,"float",["this"]],["field",2,"float",["this"]]]]]),"caller ordered expression");
 ck(eq(f.provider_operation_counts,{arg:8,channel:4,color:1,mul:4})&&eq(f.caller_operation_counts,{add:1,f32:1,field:3,mul:1,this:3}),"operation counts");
 ck(eq(f.caller_field_provenance.map(a=>[a.anonymous_field,a.field_type,a.store_sites,a.distinct_writer_methods,a.constructor_stores,a.named_lifecycle_stores,a.metadata_serialization_candidate,a.distinct_finite_literal_values]),[[0,"color",4,3,1,1,true,0],[1,"float",1,1,0,1,false,0],[2,"float",4,3,1,1,true,2]]),"field provenance");
 ck(f.caller_field_provenance.every(a=>a.definition_count===1&&a.address_sites===0&&a.this_receiver_stores===a.store_sites&&a.all_direct_stores_same_finite_literal_candidate===false&&a.sole_observed_constructor_literal_candidate===false),"field limitations");
 const p=m.method_provenance.rows.find(a=>a.ordinal===4);ck(m.status==="OBSERVED_FRAGMENT_METHOD_PROVIDERS"&&p.return_type==="color"&&p.explicit_argument_sites===2&&p.setter_sites===1&&m.actual_numeric_values_verified===false,"provider join");
 const {palette_owner_binding_diagnostic:d,...rest}=g;ck(eq(rest,prior),"prior aggregate");
 ck(g.providers_read===151&&g.status==="OBSERVED_STATIC_MANAGED_LIGHT_REFERENCE_PROVENANCE_PARTITION"&&counts.length===23&&counts.reduce((a,b)=>a+b,0)===414&&counts.at(-1)===100,"controls");
 for(const k of ["actual_sh_values_verified","scene_association_verified","runtime_reachability_verified","device","production","XAPK"])ck(g[k]===false,k);
 ck(eq(d.callers,[{cfg_preflight:2,has_this:true,id:1,owner_base:1,parameter_types:[5,11,3],parameters:3}]),"EH caller");
 ck(d.sites.length===2&&d.sites[0].caller===1&&d.sites[0].form===2&&d.sites[1].caller===1&&d.sites[1].form===1,"call sites");
 ck(eq(d.sites[0].inputs.map(a=>[a.slot,a.argument,a.root,a.terminal,a.path.outcome,a.path.depth]),[[3,0,0,0,1,2],[4,0,0,0,1,2]]),"unresolved nested paths");
 ck(eq(d.sites[1].inputs.map(a=>[a.slot,a.argument,a.argument_owner_base,a.argument_serializable,a.root,a.terminal,a.path.outcome,a.path.depth]),[0,1,2].map(i=>[i,3,4,true,i+1,i+1,2,1])),"bound fields");
 ck(d.fields.length===3&&d.fields.every((a,i)=>a.id===i+1&&a.descriptor.serialization===2&&a.descriptor.type_class===2&&a.descriptor.assignments.stores===1&&a.descriptor.assignments.reads===0&&eq(a.descriptor.assignments.lifecycle,[1,0,0,0,0,0])),"field owners");
 ck(d.unresolved_member_refs===0&&d.upstream.length===1&&d.upstream[0].exact===true&&d.upstream[0].callee===1&&eq(d.upstream[0].arguments.map(a=>[a.slot,a.detail.kind,a.detail.role,a.detail.typed]),[[0,6,11,2],[1,5,1,2],[2,6,5,2]])&&d.upstream[0].arguments[1].path.outcome===2,"upstream binding");
 return {classification:["STATIC_COLOR_RGBA_TIMES_AFFINE_FIELD_FACTOR","GT_EH_PREFLIGHT_AND_THREE_SERIALIZABLE_ARGUMENT_FIELDS"],formulaFields:3,observedStores:9,GTControls:414,GTCompletedCFG:0};
}
const args=process.argv.slice(2);if(args.length!==5)throw Error("usage: node audit_wm01_color_formula_gt_owner.mjs formula.json method.json gt.json gt-prior.json gt-controls.json");
console.log(JSON.stringify(audit(...args.map(p=>JSON.parse(readFileSync(p,"utf8")))),null,2));
