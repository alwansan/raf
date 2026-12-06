// Historical static return-local diagnostic only; not semantic return values.
// Pinned Kind() mapping blob 62f9b6a7dff76d659ffbe3cc94005ec48b15c325.
import fs from "node:fs";
function audit(r,p){
 const need=(x,l)=>{if(!x)throw Error(l)},sum=a=>a.reduce((x,y)=>x+y,0);
 const canon=x=>Array.isArray(x)?`[${x.map(canon).join(",")}]`:x&&typeof x==="object"?`{${Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canon(x[k])).join(",")}}`:JSON.stringify(x);
 const eq=(a,b)=>canon(a)===canon(b);
 need(r.run===47631679420&&r.job===146025439727&&r.head==="ed6376bfdf24b0d37e6fcc40b7b89a6446672288"&&r.conclusion==="success"&&r.actual_observed===true&&r.cleanup_pass===true&&r.exact_prior_aggregate_replayed===true,"receipt");
 need(p.run===47629892280&&p.conclusion==="success"&&r.prior_receipt_blob==="150a145f2c140c63d1ae411b41344c5044d62797","prior");
 need(eq(r.authenticated_providers_before_after,[151,151])&&eq(r.controls_passed,[...p.controls_passed,11])&&sum(r.controls_passed)===240,"controls");
 const {return_local_diagnostic:d,...old}=r.observed;
 need(eq(old,p.observed),"prior_replay");
 need(["method_signature_resolution_verified","runtime_reachability_verified","actual_sh_values_verified","production","device","XAPK"].every(k=>r[k]===false&&old[k]===false)&&old.scene_association_verified===false,"scope");
 need(d.groups.length===2&&old.call_flow_diagnostic.groups.length===2,"groups");
 let slots=0,stores=0;
 for(let i=0;i<2;i++){
   const q=d.groups[i],prev=old.call_flow_diagnostic.groups[i];
   need(prev.return_outcomes[5]===1&&eq(q.site_partition,[0,0,0,0,1,0])&&sum(q.site_partition)===prev.return_outcomes[5],"unknown_return");
   need(q.direct_stores===1&&q.reaching_stores===1&&q.entry_paths===0&&q.address_sites===0&&eq(q.address_use_partition,Array(8).fill(0)),"local_counts");
   need(eq(q.inblock_local_partition,[0,0,1,0,0])&&eq(q.cfg_outcomes,[0,0,0,0,1,0,0,0]),"cfg");
   // Kind() at the exact pinned ArgumentProducers.cs: 6 Call/Callvirt, 7 Newobj, 9 other.
   const c=Array(10).fill(0);c[i===0?9:7]=1;
   need(eq(q.reaching_store_categories,c)&&sum(q.reaching_store_categories)===q.reaching_stores,"producer");
   slots+=q.site_partition[4];stores+=q.reaching_stores;
 }
 return {classification:"BOUNDED_STATIC_RETURN_LOCAL_STORE_ORIGINS_ONLY",unknown_returns_reexamined:2,exact_local_sites:slots,reaching_stores:stores,address_exposed_sites:0,entry_paths:0,construction_origin_stores:1,call_result_origin_stores:0,other_fixed_one_value_stores:1,constructor_identity_verified:false,actual_return_values_verified:false,runtime_reachability_verified:false,actual_sh_values_verified:false,game_repair_verified:false};
}
function controls(r,p){
 let n=0;if(audit(r,p).construction_origin_stores!==1)throw Error("positive");n++;
 const bad=fn=>{const x=JSON.parse(JSON.stringify(r)),y=JSON.parse(JSON.stringify(p));fn(x,y);let fail=false;try{audit(x,y)}catch{fail=true}if(!fail)throw Error("negative");n++};
 bad(x=>x.observed.return_local_diagnostic.groups[0].address_sites=1);bad(x=>x.observed.return_local_diagnostic.groups[1].direct_stores=2);bad(x=>x.observed.return_local_diagnostic.groups[0].entry_paths=1);bad(x=>x.observed.return_local_diagnostic.groups[1].reaching_stores=0);bad(x=>x.observed.return_local_diagnostic.groups[0].reaching_store_categories[9]=0);bad(x=>x.observed.return_local_diagnostic.groups[1].reaching_store_categories=[0,0,0,0,0,0,1,0,0,0]);bad(x=>x.observed.return_local_diagnostic.groups[1].cfg_outcomes[4]=0);bad(x=>x.observed.return_local_diagnostic.groups[0].site_partition=[0,0,0,0,0,1]);bad(x=>x.observed.call_flow_diagnostic.groups[0].return_outcomes[5]=0);bad(x=>x.actual_sh_values_verified=true);bad(x=>x.observed.runtime_reachability_verified=true);bad(x=>x.controls_passed.pop());bad(x=>x.cleanup_pass=false);return n;
}
const a=process.argv.slice(2),t=a[0]==="--controls",p=t?a.slice(1):a;if(p.length!==2)throw Error("usage: [--controls] receipt.json prior.json");const [r,prior]=p.map(x=>JSON.parse(fs.readFileSync(x,"utf8")));console.log(JSON.stringify(t?{controls:controls(r,prior)}:audit(r,prior)));
