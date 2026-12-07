// Aggregate-only audit of ledger consolidation and WM transport failure. API blob IDs authenticated separately.
// CLI arguments: BEFORE_PLAN BEFORE_STATE AFTER_PLAN AFTER_STATE REPAIR_RECEIPT NEW_SHARD_JSON_WITH_SHA OLD_SHARDS_JSON_WITH_SHA GT_LOG WM_LOG
import {readFileSync} from 'node:fs';
function need(x,m){if(!x)throw Error(m)}

function canonical(x){return Array.isArray(x)?x.map(canonical):x&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x}

function eq(a,b){return JSON.stringify(canonical(a))===JSON.stringify(canonical(b))}

function bytes(s){return encodeURIComponent(s).replace(/%[0-9A-F]{2}/g,"x").length}

function marker(log,name){const r=log.split("\n").filter(x=>x.includes(name+" {"));need(r.length===1,"marker "+name);return JSON.parse(r[0].slice(r[0].indexOf(name+" {")+name.length+1))}

function audit(before,after,receipt,shard,old,gt,wm){
 const p=receipt;need(p.base==="da614577b73c8a19bee0cb8d236f3957fba42480"&&p.failed_guard_run===47875000596&&p.original_max_json_bytes===262144&&p.original_max_manifest_parts===32&&p.old_manifest_parts===32&&p.new_manifest_parts===27&&p.merged_old_parts.length===6&&p.moved_live_keys.length===9&&p.guard_code_unchanged===true&&p.acceptance_rules_unchanged===true,"repair scope");
 need(eq(gt,{device_proof_workstreams:0,milestones:6,native_build_latest_result_unverified:true,original_source_sha_pinned:true,owner_device_water_error_count:42229,remaining_postvendor_dummy_material_docs:770,source_owner_count:82,status:"GT_SOURCE_BACKED_RESTORATION_LEDGER_VALID",workstreams:12}),"actual ledger validation");
 need(eq(wm,{XAPK:false,failure_reason:"private_failure",failure_type:"ValueError",game_runtime:false,original_payload_exported:false,phase:"adapt_authored_native_json_structure",physical_phone:false,status:"INCONCLUSIVE",transport_census:{},white_mesh_repair_verified:false}),"WM stage failure no result");
 const combined={};for(let i=0;i<6;i++){const d=p.merged_old_parts[i],o=old[i];need(o.sha===d.blob_sha&&Object.keys(o.value).length===d.keys,"old archive pin");for(const [k,v] of Object.entries(o.value)){need(!Object.hasOwn(combined,k),"duplicate archived key");combined[k]=v;}}
 need(Object.keys(combined).length===17,"old key population");
 const sizes=[];
 for(let i=0;i<2;i++){
  const x=JSON.parse(before[i]),y=JSON.parse(after[i]);
  need(x.ledger_parts.length===32&&y.ledger_parts.length===27,"manifest counts");
  const remove=x.ledger_parts.filter(r=>!y.ledger_parts.some(s=>eq(r,s))),keep=x.ledger_parts.filter(r=>y.ledger_parts.some(s=>eq(r,s)));
  need(keep.length===26&&remove.length===6&&remove.every((r,j)=>r.path===p.merged_old_parts[j].path&&r.blob_sha===old[j].sha&&eq(r.keys,Object.keys(old[j].value).sort())),"retained and merged descriptors");
  need(y.ledger_parts.filter(r=>!keep.some(s=>eq(r,s))).length===1&&eq(y.ledger_parts.find(r=>r.path===p.new_part.path),p.new_part),"new descriptor");
  const expected={...combined};for(const k of p.moved_live_keys){need(Object.hasOwn(x,k)&&!Object.hasOwn(y,k)&&!Object.hasOwn(expected,k),"moved key");expected[k]=x[k]}
  need(eq(expected,shard.value)&&shard.sha===p.new_part.blob_sha&&eq(Object.keys(shard.value).sort(),p.new_part.keys),"exact merged values");
  const removed=Object.keys(x).filter(k=>!Object.hasOwn(y,k));const added=Object.keys(y).filter(k=>!Object.hasOwn(x,k));const changed=Object.keys(x).filter(k=>Object.hasOwn(y,k)&&!eq(x[k],y[k]));
  need(eq(removed.sort(),[...p.moved_live_keys].sort())&&eq(added,["latest_gt_ledger_consolidation_repair_20261207_gradient"])&&eq(changed.sort(),["latest_g6_original_managed_light_palette_gradient_original_typed_prefix_checkpoint","ledger_parts"].sort()),"root preservation");
  need(bytes(before[i])===[262504,253178][i]&&bytes(after[i])===[236222,226896][i]&&bytes(after[i])<=262144,"size bounds");
  sizes.push({before:bytes(before[i]),after:bytes(after[i]),headroom:262144-bytes(after[i])});
 }
 return {classification:"GUARD_RESTORED_ALL_26_CONSOLIDATED_KEYS_PRESERVED_WM_TRANSPORT_STAGE_INCONCLUSIVE",oldArchiveKeys:17,movedRootKeys:9,newShardKeys:26,retainedDescriptors:26,parts:27,plan:sizes[0],state:sizes[1]};
}
const a=process.argv.slice(2).map(p=>readFileSync(p,'utf8'));
console.log(JSON.stringify(audit(a.slice(0,2),a.slice(2,4),JSON.parse(a[4]),JSON.parse(a[5]),JSON.parse(a[6]),marker(a[7],'GT_RESTORATION_PLAN_CHECK'),marker(a[8],'WM01_COLOR_NATIVE_REPLAY'))));
