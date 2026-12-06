// Official aggregate and pinned source-text contract only; authenticate runs/source/artifacts separately.
import {readFileSync} from "node:fs";
function audit(g,prior,counts,saved,py,cs){
 const ck=(x,m)=>{if(!x)throw Error(m)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),n=s=>s.replace(/\s/g,"");
 const {palette_color_endpoints_diagnostic:d,...rest}=g;ck(eq(rest,prior),"prior aggregate");
 ck(g.providers_read===151&&counts.length===23&&counts.reduce((a,b)=>a+b,0)===428&&counts.at(-1)===114,"controls");
 for(const k of ["actual_sh_values_verified","scene_association_verified","runtime_reachability_verified","device","production","XAPK"])ck(g[k]===false,k);
 ck(eq(d.writers,[{cfg_preflight:5,id:1,owner_base:1,parameters:0}])&&d.sites.length===3&&d.endpoints.length===1&&d.receiver_fields.length===1,"identity inventory");
 ck(eq(d.sites.map(s=>[s.field,s.endpoint,s.receiver,s.root,s.writer,s.form,s.color_operation]),[1,2,3].map(i=>[i,1,1,1,1,2,0])),"shared endpoint");
 ck(d.sites.every(s=>eq(s.arguments.map(a=>[a.kind,a.type,a.match]),[[5,10,0],[5,2,2]])&&s.paths.every(a=>a.outcome===1)),"unresolved input paths");
 const e=d.endpoints[0];ck(e.id===1&&e.body===2&&e.has_this===true&&e.is_virtual===false&&e.owner_sealed===false&&eq(e.parameters,[10,2])&&e.return_type===4&&e.branches===1&&e.verified_branches===0&&e.virtual_calls===3&&e.returns.length===4,"endpoint body");
 ck(eq(e.expressions.map(x=>[x.kind,x.api,x.color_role,x.call_kind,x.complete,x.parameters]),[[4,10,15,2,false,1],[4,10,15,2,false,1],[4,10,15,2,false,1],[4,5,2,1,true,0]]),"gradient returns");
 ck(e.expressions.slice(0,3).every(x=>x.inputs.length===2&&x.inputs[0].complete===false&&x.inputs[1].complete===true&&x.inputs[1].type===3&&x.inputs[1].field.outcome===2&&x.inputs[1].field.receiver===2),"gradient receiver unbound");
 const r=d.receiver_fields[0];ck(r.id===1&&r.descriptor.serialization===2&&r.descriptor.assignments.reads===7&&r.descriptor.assignments.stores===0,"receiver field boundary");
 ck(saved.status==="OBSERVED_SAVED_COLOR_SINGLETON_ANDROID"&&saved.saved_color_singleton_contrasts_admitted===true&&saved.original_runtime_field_value_verified===false&&eq(saved.conditional_coverage_sufficient_saved_ordinals,[3,4]),"prior color candidates");
 const labels=["baseline","constructor_only","raw_3","color_3","raw_4","color_4","raw_pair","color_pair","color_3_repeat","color_4_repeat","raw_pair_repeat","color_pair_repeat","baseline_rollback"],m=[0,33,97,97,161,161,225,225,97,161,225,225,0],c=[0,0,0,64,0,128,0,192,64,128,0,192,0];
 ck(n(py).includes(`LABELS=(${labels.map(JSON.stringify).join(",")})`)&&n(cs).includes(`PerturbLabels={${labels.map(JSON.stringify).join(",")}}`),"labels");
 ck(n(py).includes(`MASKS=(${m.join(",")})`)&&n(cs).includes(`PerturbMasks={${m.join(",")}}`)&&n(py).includes(`COLOR_MASKS=(${c.join(",")})`)&&n(cs).includes(`ColorMasks={${c.join(",")}}`),"masks");
 ck(m.every((x,i)=>(x&30)===0&&(c[i]&x)===c[i]),"no synthetic fragment activation");
 ck(n(cs).includes("Shader.SetGlobalColor(ids[i],newColor(v.x,v.y,v.z,v.w))")&&n(cs).includes("Shader.SetGlobalVector(ids[i],desired(i,mask))"),"API contrast");
 ck(n(py).includes("raster_all_bytes_equal=views[a]==views[b]")&&n(py).includes("vector_getter_equal_lanes=")&&n(py).includes("color_getter_equal_lanes=")&&n(py).includes("color_api_vector_getter_matches_input="),"contrast outputs");
 return {classification:["STATIC_GRADIENT_ENDPOINT_THREE_RETURNS_PLUS_WHITE_NOT_SCENE_VALUES","PINNED_COLOR_VECTOR_API_CONTRAST_CONTRACT_ONLY"],GTControls:428,gradientReturnSites:3,whiteReturnSites:1,apiArms:13,originalSceneValueVerified:false};
}
const args=process.argv.slice(2);if(args.length!==6)throw Error("usage: node audit_gt_gradient_wm01_color_api.mjs gt.json gt-prior.json gt-controls.json saved.json contrast.py contrast.cs");
console.log(JSON.stringify(audit(...args.map((p,i)=>i<4?JSON.parse(readFileSync(p,"utf8")):readFileSync(p,"utf8"))),null,2));
