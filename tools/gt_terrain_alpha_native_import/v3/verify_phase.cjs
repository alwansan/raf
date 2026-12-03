"use strict";
// Supplemental fixed phase partition; never replaces the original binary/source verification.
function need(x){if(!x)throw Error("phase_receipt_rejected")}

function validate(r,run,hash){
  need(r&&r.run_id===run&&r.input_sha256===hash&&r.private_guard===true&&r.cleanup_exact===true&&r.unity_version==="2021.3.45f2"&&r.backend==="Vulkan"&&r.status==="OBSERVED_STANDALONE_ALPHA"&&r.production_integration===false&&r.original_terrain_links_loaded===false);
  need(/^[0-9]+-[0-9]+-[0-9a-f]{40}$/.test(run)&&/^[0-9a-f]{64}$/.test(hash));
  need(Array.isArray(r.items)&&r.items.length===66);
  const phases={import_rejected:["serialization_text","write_asset","write_meta","import_call","asset_hash","meta_hash"],public_metadata_rejected:["public_observe"],save_rejected:["serialization_binary","force_save","reload","saved_public_observe","saved_meta_hash","saved_read","saved_write"],saved:["complete"],cleanup_rejected:["cleanup"]};
  const counts={};let publicExact=0;
  for(let i=0;i<66;i++){
    const row=r.items[i];need(row&&row.index===i&&typeof row.public_exact==="boolean"&&Object.prototype.hasOwnProperty.call(phases,row.state)&&phases[row.state].includes(row.phase));
    if(row.state==="saved"||row.state==="save_rejected")need(row.public_exact===true);
    if(row.state==="import_rejected"||row.state==="public_metadata_rejected")need(row.public_exact===false);
    counts[row.phase]=(counts[row.phase]||0)+1;
    publicExact+=Number(row.public_exact);
  }
  need(Object.values(counts).reduce((a,b)=>a+b,0)===66);
  return {status:"OBSERVED_FIXED_IMPORT_PHASE_PARTITION",rows:66,phase_counts:counts,public_exact_before_save:publicExact,diagnostic_only:true,production_integration:false,device:false,XAPK:false}
}

function controls(){
 const run="1-1-"+"a".repeat(40),hash="b".repeat(64);
 function f(){return {run_id:run,input_sha256:hash,private_guard:true,cleanup_exact:true,unity_version:"2021.3.45f2",backend:"Vulkan",status:"OBSERVED_STANDALONE_ALPHA",production_integration:false,original_terrain_links_loaded:false,items:Array.from({length:66},(_,i)=>({index:i,state:"saved",phase:"complete",public_exact:true}))}}
 let n=0;function ok(x){need(x);n++}function bad(change){let r=f();change(r);let reject=false;try{validate(r,run,hash)}catch(e){reject=e.message==="phase_receipt_rejected"}ok(reject)}
 ok(validate(f(),run,hash).phase_counts.complete===66);
 const r=f();Object.assign(r.items[0],{state:"import_rejected",phase:"asset_hash",public_exact:false});Object.assign(r.items[1],{state:"save_rejected",phase:"saved_meta_hash"});Object.assign(r.items[2],{state:"public_metadata_rejected",phase:"public_observe",public_exact:false});const q=validate(r,run,hash);ok(q.phase_counts.asset_hash===1&&q.phase_counts.saved_meta_hash===1&&q.phase_counts.public_observe===1&&q.phase_counts.complete===63&&q.public_exact_before_save===64);
 bad(x=>x.items.pop());bad(x=>x.items[1].index=0);bad(x=>x.items[0].phase="private path");bad(x=>x.items[0].phase="asset_hash");bad(x=>x.items[0].public_exact=false);bad(x=>Object.assign(x.items[0],{state:"import_rejected",phase:"asset_hash"}));bad(x=>x.run_id="different");bad(x=>x.input_sha256="c".repeat(64));bad(x=>x.private_guard=false);bad(x=>x.cleanup_exact=false);bad(x=>x.production_integration=true);bad(x=>x.original_terrain_links_loaded=true);
 return n
}
if(require.main===module){
 const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
 function read(p,max){const s=fs.lstatSync(p);need(s.isFile()&&!s.isSymbolicLink()&&s.size>0&&s.size<=max);return fs.readFileSync(p)}
 try{
   if(process.argv.length===3&&process.argv[2]==="--self-test")console.log("PASS phase controls "+controls());
   else{
     need(process.argv.length===4);
     const d=process.argv[2],run=process.argv[3];
     need(read(path.join(d,"editor-output-private"),512).toString("utf8").trim()===run);
     const hash=crypto.createHash("sha256").update(read(path.join(d,"input.json"),262144)).digest("hex");
     const q=validate(JSON.parse(read(path.join(d,"receipt.json"),262144).toString("utf8")),run,hash);
     console.log("GT_ALPHA_NATIVE_V3_PHASES "+JSON.stringify(q));
   }
 }catch{console.error("INCONCLUSIVE_FIXED_IMPORT_PHASE_PARTITION");process.exitCode=2}
}
module.exports={validate,controls};
