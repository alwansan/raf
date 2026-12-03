"use strict";
// Source-free authored fixture receipt only; never admits original assets.
function requireThat(ok){if(!ok)throw new Error("receipt_rejected")}

function exactKeys(x,keys){requireThat(x!==null&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.prototype.hasOwnProperty.call(x,k)))}

function validate(receipt,run){
  const top=["run_id","status","unity_version","backend","private_guard","baseline_text","baseline_identity","cleanup_exact","original_inputs","production_integration","rows"];
  const rowKeys=["force_binary","adapter_meta","copied_pair_exact","import_returned","asset_exact","meta_exact","public_identity","raw_payload","cleanup_exact","first_state"];
  exactKeys(receipt,top);
  requireThat(typeof run==="string"&&/^[0-9]+-[0-9]+-[0-9a-f]{40}$/.test(run)&&receipt.run_id===run);
  requireThat(receipt.status==="OBSERVED_AUTHORED_IMPORT_DIAGNOSTIC"&&receipt.unity_version==="2021.3.45f2"&&receipt.backend==="Vulkan");
  for(const k of ["private_guard","baseline_text","baseline_identity","cleanup_exact"])requireThat(receipt[k]===true);
  for(const k of ["original_inputs","production_integration"])requireThat(receipt[k]===false);
  requireThat(Array.isArray(receipt.rows)&&receipt.rows.length===4);
  const cases=[];
  for(let i=0;i<4;i++){
    const r=receipt.rows[i];exactKeys(r,rowKeys);
    for(const k of rowKeys.slice(0,-1))requireThat(typeof r[k]==="boolean");
    requireThat(r.force_binary===Boolean(i&2)&&r.adapter_meta===Boolean(i&1)&&r.cleanup_exact);
    if(!r.import_returned){
      requireThat(!r.asset_exact&&!r.meta_exact&&!r.public_identity&&!r.raw_payload);
      requireThat(r.copied_pair_exact?r.first_state==="import_call":["guid_collision","prepare_meta","write_asset","write_meta","preimport_pair"].includes(r.first_state));
    }else{
      requireThat(r.copied_pair_exact);
      const first=!r.asset_exact?"asset_hash":!r.meta_exact?"meta_hash":!r.public_identity?"public_identity":!r.raw_payload?"raw_payload":"observed_exact";
      requireThat(r.first_state===first);
    }
    cases.push({force_binary:r.force_binary,adapter_meta:r.adapter_meta,first_state:r.first_state,asset_exact:r.asset_exact,meta_exact:r.meta_exact,public_identity:r.public_identity,raw_payload:r.raw_payload});
  }
  return {status:"OBSERVED_AUTHORED_IMPORT_DIAGNOSTIC",diagnostic_complete:true,cases,exact_case_count:cases.filter(x=>x.first_state==="observed_exact").length,original_failure_predicate_proven:false,original_inputs:false,production_integration:false,device:false,XAPK:false};
}

function controls(){
  const run="1-1-"+"a".repeat(40);
  function fixture(){return {run_id:run,status:"OBSERVED_AUTHORED_IMPORT_DIAGNOSTIC",unity_version:"2021.3.45f2",backend:"Vulkan",private_guard:true,baseline_text:true,baseline_identity:true,cleanup_exact:true,original_inputs:false,production_integration:false,rows:Array.from({length:4},(_,i)=>({force_binary:Boolean(i&2),adapter_meta:Boolean(i&1),copied_pair_exact:true,import_returned:true,asset_exact:true,meta_exact:true,public_identity:true,raw_payload:true,cleanup_exact:true,first_state:"observed_exact"}))}}
  let n=0;function check(x){requireThat(x);n++}function bad(change){let f=fixture();change(f);let rejected=false;try{validate(f,run)}catch(e){rejected=e.message==="receipt_rejected"}check(rejected)}
  check(validate(fixture(),run).exact_case_count===4);
  let f=fixture();Object.assign(f.rows[0],{asset_exact:false,meta_exact:false,first_state:"asset_hash"});let q=validate(f,run);check(q.exact_case_count===3&&q.cases[0].public_identity&&q.cases[0].raw_payload&&!q.original_failure_predicate_proven);
  f=fixture();Object.assign(f.rows[1],{import_returned:false,asset_exact:false,meta_exact:false,public_identity:false,raw_payload:false,first_state:"import_call"});check(validate(f,run).cases[1].first_state==="import_call");
  bad(x=>x.rows.pop());bad(x=>x.rows.reverse());bad(x=>x.rows[0].first_state="asset_hash");bad(x=>x.rows[0].meta_exact=false);bad(x=>x.rows[0].cleanup_exact=false);bad(x=>x.private_guard=false);bad(x=>x.original_inputs=true);bad(x=>x.run_id="different");bad(x=>x.rows[0].asset_exact=1);bad(x=>x.rows[0].private_path="not allowed");bad(x=>x.rows[0].import_returned=false);bad(x=>x.rows[0].copied_pair_exact=false);bad(x=>x.status="PASS_ORIGINAL");
  return n;
}
if(require.main===module){
  const fs=require("node:fs");
  try{
    if(process.argv.length===3&&process.argv[2]==="--self-test"){console.log("PASS source-free controls "+controls());}
    else{
      requireThat(process.argv.length===4);
      const s=fs.lstatSync(process.argv[2]);requireThat(s.isFile()&&!s.isSymbolicLink()&&s.size>0&&s.size<=65536);
      const q=validate(JSON.parse(fs.readFileSync(process.argv[2],"utf8")),process.argv[3]);
      console.log(JSON.stringify(q));
    }
  }catch{console.error("INCONCLUSIVE_AUTHORED_IMPORT_DIAGNOSTIC");process.exitCode=2;}
}
module.exports={validate,controls};
