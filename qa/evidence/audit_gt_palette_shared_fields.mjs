// Static aggregate-only check. Authenticate official run, source blobs and artifact metadata separately.
import {readFileSync} from "node:fs";
function audit(cur,prior,counts){
 const ck=(x,m)=>{if(!x)throw Error(m)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const {palette_fields_diagnostic:d,...rest}=cur;ck(eq(rest,prior),"prior aggregate");
 ck(cur.providers_read===151&&cur.status==="OBSERVED_STATIC_MANAGED_LIGHT_REFERENCE_PROVENANCE_PARTITION","provider status");
 for(const k of ["XAPK","device","production","actual_sh_values_verified","scene_association_verified","runtime_reachability_verified"])ck(cur[k]===false,k);
 ck(counts.length===23&&counts.reduce((a,b)=>a+b,0)===397&&counts.at(-1)===83,"controls");
 ck(d.fields.length===7&&d.sites.length===5&&eq(d.fields.map(f=>f.id),[1,2,3,4,5,6,7]),"identity count");
 const terminals=[2,4,5,6,7];
 for(const [i,s] of d.sites.entries()){
  const old=prior.palette_expressions_diagnostic.sites[i],c=i<3,t=c?4:3;
  ck(s.slot===i&&s.focus===old.focus&&s.type===t&&s.returns.length===1,"site join");
  const r=s.returns[0];ck(r.color_operation===(c?1:0)&&eq(r.fields,[{depth:2,root:1,terminal:terminals[i],type:t},{depth:1,root:3,terminal:3,type:3}]),"shared roots and distinct terminals");
 }
 for(const f of d.fields){
  const x=f.descriptor,a=x.assignments,root=f.id===1,scale=f.id===3,read=root||scale?5:0;
  ck(x.serialization===2&&x.owner_base===4&&x.type_class===(root?3:[2,4,5].includes(f.id)?2:1)&&x.field_type_base===(root?4:0),"field shape");
  ck(a.stores===1&&a.reads===read&&a.references===read+1&&a.methods===(read?7:2)&&a.bodies===a.methods&&a.unbounded_bodies===0&&a.addresses===0&&a.other===0&&a.rejected===0,"declaring-owner census");
  ck(eq(a.lifecycle,[1,0,0,0,0,0])&&eq(a.receiver,[0,0,1,0])&&eq(a.types,[0,0,1,0]),"constructor store");
  ck(a.kinds.length===10&&a.kinds.every((v,i)=>v===(i===(root?7:4)?1:0)),"source kind");
 }
 return {classification:"STATIC_SHARED_PALETTE_SCALE_AND_FIVE_DISTINCT_NESTED_FIELDS",providers:151,controls:397,distinctFieldDefinitions:7,sharedRoot:1,sharedScale:3,distinctTerminals:5,constructorStoresInDeclaringOwners:7};
}
const args=process.argv.slice(2);if(args.length!==3)throw Error("usage: node audit_gt_palette_shared_fields.mjs official.json prior-observed.json control-counts.json");
console.log(JSON.stringify(audit(...args.map(p=>JSON.parse(readFileSync(p,"utf8")))),null,2));
