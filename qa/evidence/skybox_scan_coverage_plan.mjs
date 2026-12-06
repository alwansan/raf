// Aggregate-only suggested quotas for a second, disjoint bounded scan.
// Not an actual owner-object selector. Previous exact selection must be
// independently replayed; no offset pagination guessed from class counts.
// Texture metadata access requires a separately bounded parser; never load streams.
import fs from "node:fs";
function plan(scan,limit=16000){
 const need=(x,l)=>{if(!x)throw Error(l)},int=x=>Number.isSafeInteger(x)&&x>=0;
 need(scan&&scan.headers&&scan.body_states&&int(limit)&&limit<=16000,"input");
 const counts={};for(const [k,v] of Object.entries(scan.headers)){need(int(v),"header");counts[k]={headers:v,decoded:0,unadmitted:0}}
 for(const [key,v] of Object.entries(scan.body_states)){const [k,s,...rest]=key.split(":");need(Object.hasOwn(counts,k)&&!rest.length&&int(v)&&["decoded","budget_unadmitted"].includes(s),"state");counts[k][s==="decoded"?"decoded":"unadmitted"]+=v}
 need(Object.values(counts).every(c=>c.headers===c.decoded+c.unadmitted),"partition");
 const priorities=["RenderSettings","LightingSettings","ReflectionProbe","LightingDataAsset","Cubemap","Texture2D","Texture2DArray","Texture3D","RenderTexture","Material","MonoBehaviour"];
 need(Object.keys(counts).every(k=>priorities.includes(k)),"unknown_class");
 let remaining=limit;
 const rows=priorities.filter(k=>Object.hasOwn(counts,k)).map(k=>{const c=counts[k];const budget=Math.min(remaining,c.unadmitted);remaining-=budget;return {class:k,header_count:c.headers,previously_decoded:c.decoded,previously_unadmitted:c.unadmitted,next_attempt_quota:budget,uncovered_if_all_new_attempts_decoded:c.unadmitted-budget}});
 return {classification:"PROPOSED_CLASS_QUOTAS_ONLY",attempt_cap:limit,planned_attempts:limit-remaining,unallocated:remaining,rows,assumes_exact_previous_attempt_set_replay:true,requires_same_authenticated_owner_map:true,requires_body_size_and_byte_budget:true,actual_scan_completed:false,metadata_only_texture_access_required:true,texture_streams_allowed:false,ownership_verified:false};
}
function tests(scan){
 const a=plan(scan),rows=a.rows;let n=0;
 const chk=x=>{if(!x)throw Error("control");n++};
 chk(a.planned_attempts===16000&&a.unallocated===0);
 chk(rows.find(x=>x.class==="Cubemap").next_attempt_quota===30);
 chk(rows.find(x=>x.class==="Texture2D").next_attempt_quota===4050);
 chk(rows.find(x=>x.class==="Texture2DArray").next_attempt_quota===9);
 chk(rows.find(x=>x.class==="RenderSettings").next_attempt_quota===39);
 chk(rows.find(x=>x.class==="Material").next_attempt_quota===0);
 chk(rows.find(x=>x.class==="MonoBehaviour").next_attempt_quota===11828);
 chk(plan(scan,0).planned_attempts===0);
 chk(plan(scan,10).rows[0].next_attempt_quota===10);
 chk(!a.actual_scan_completed&&!a.ownership_verified&&!a.texture_streams_allowed);
 for(const mutate of [s=>s.headers.Cubemap++,s=>s.body_states["Ghost:decoded"]=1,s=>s.headers.Cubemap=-1,s=>{s.headers.Other=1;s.body_states["Other:budget_unadmitted"]=1}]){const s=JSON.parse(JSON.stringify(scan));mutate(s);let reject=false;try{plan(s)}catch{reject=true}chk(reject)}
 return n;
}
const a=process.argv.slice(2),t=a[0]==="--controls",p=t?a.slice(1):a;if(p.length!==1)throw Error("usage: [--controls] receipt.json");const s=JSON.parse(fs.readFileSync(p[0],"utf8")).observation.scan;console.log(JSON.stringify(t?{controls:tests(s)}:plan(s)));
