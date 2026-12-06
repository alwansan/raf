// Read-only proposal: preserve both logical ledgers while replacing one shared
// shard reference. Does not write GT or disable any validator.
import fs from "node:fs";
const need=(x,k)=>{if(!x)throw Error(k)};
const can=x=>Array.isArray(x)?"["+x.map(can).join(",")+"]":x&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+can(x[k])).join(",")+"}":JSON.stringify(x);
const eq=(a,b)=>can(a)===can(b),json=x=>JSON.stringify(x,null,2)+"\n";
function utf8(s){const a=[];for(const ch of s){const u=ch.codePointAt(0);if(u<128)a.push(u);else if(u<2048)a.push(192|(u>>6),128|(u&63));else if(u<65536)a.push(224|(u>>12),128|((u>>6)&63),128|(u&63));else a.push(240|(u>>18),128|((u>>12)&63),128|((u>>6)&63),128|(u&63))}return a;}
const bytes=s=>utf8(s).length,rol=(x,n)=>(x<<n)|(x>>>(32-n));
function sha1(a){
 a=a.slice();const bits=a.length*8;a.push(128);while(a.length%64!==56)a.push(0);for(let i=7;i>=0;i--)a.push(i>=4?Math.floor(bits/2**(i*8))&255:(bits>>>(i*8))&255);
 const h=[0x67452301,0xefcdab89,0x98badcfe,0x10325476,0xc3d2e1f0],w=new Int32Array(80);
 for(let i=0;i<a.length;i+=64){for(let j=0;j<16;j++){const k=i+j*4;w[j]=(a[k]<<24)|(a[k+1]<<16)|(a[k+2]<<8)|a[k+3]}for(let j=16;j<80;j++)w[j]=rol(w[j-3]^w[j-8]^w[j-14]^w[j-16],1);
 let [A,B,C,D,E]=h;for(let j=0;j<80;j++){let f,k;if(j<20){f=(B&C)|(~B&D);k=0x5a827999}else if(j<40){f=B^C^D;k=0x6ed9eba1}else if(j<60){f=(B&C)|(B&D)|(C&D);k=0x8f1bbcdc}else{f=B^C^D;k=0xca62c1d6}const t=(rol(A,5)+f+E+k+w[j])|0;E=D;D=C;C=rol(B,30);B=A;A=t}for(let j=0;j<5;j++)h[j]=(h[j]+[A,B,C,D,E][j])|0}
 return h.map(x=>(x>>>0).toString(16).padStart(8,"0")).join("");
}
const blob=s=>sha1(utf8("blob "+bytes(s)+"\0"+s)),clone=x=>JSON.parse(JSON.stringify(x)),MAX=262144,TARGET=196608;
function propose(planRaw,stateRaw,partRaw){
 need(sha1(utf8("abc"))==="a9993e364706816aba3e25717850c26c9cd0d89d","sha1_control");
 const p=JSON.parse(planRaw),s=JSON.parse(stateRaw),old=JSON.parse(partRaw),oldPath="ledger/20261129-common-07.json",newPath="ledger/20261206-common-04.json";
 need(blob(planRaw)==="cf745d31122713311aa15a29252f056f2f31d403"&&blob(stateRaw)==="04d5408e31e2d00e873fe8ddc57c0181b2348478"&&blob(partRaw)==="6bde95421b03053bc5c509720064cc9056b6bae2","exact_failed_head_inputs");
 need(bytes(planRaw)>MAX&&bytes(stateRaw)>MAX&&p.ledger_parts.length===32&&s.ledger_parts.length===32,"initial_size");
 const manifests=[p.ledger_parts,s.ledger_parts],entries=manifests.map(a=>a.find(x=>x.path===oldPath));
 need(entries.every(x=>x&&x.blob_sha===blob(partRaw)&&eq(x.keys,Object.keys(old).sort()))&&eq(entries[0],entries[1]),"authenticated_shared_shard");
 const allKeys=manifests.map(a=>new Set(a.flatMap(x=>x.keys)));
 for(let i=0;i<2;i++){const a=manifests[i],doc=[p,s][i];need(a.length===new Set(a.map(x=>x.path)).size&&a.every(x=>x.path!==newPath)&&allKeys[i].size===a.reduce((n,x)=>n+x.keys.length,0)&&Object.keys(doc).every(k=>!allKeys[i].has(k)),"manifest_key_disjointness")}
 const candidates=Object.keys(p).filter(k=>k.startsWith("latest_")&&Object.hasOwn(s,k)&&eq(p[k],s[k])).sort((a,b)=>bytes(json({[b]:p[b]}))-bytes(json({[a]:p[a]}))||(a<b?-1:a>b?1:0));
 const out=[clone(p),clone(s)],shard=clone(old),moved=[];
 const update=()=>{const keys=Object.keys(shard).sort(),raw=json(shard);for(let i=0;i<2;i++)out[i].ledger_parts=manifests[i].map(x=>x.path===oldPath?{path:newPath,blob_sha:"0".repeat(40),keys}:x);return raw};
 let raw=update();for(const k of candidates){if(out.every(x=>bytes(json(x))<=TARGET))break;need(!Object.hasOwn(shard,k),"collision");shard[k]=p[k];delete out[0][k];delete out[1][k];moved.push(k);raw=update();}
 need(moved.length>0&&out.every(x=>bytes(json(x))<=TARGET)&&bytes(raw)<=MAX,"repacked_bounds");
 const digest=blob(raw);for(const d of out)d.ledger_parts.find(x=>x.path===newPath).blob_sha=digest;
 for(let i=0;i<2;i++){const before=[p,s][i],after=out[i],b=clone(before),a=clone(after);delete b.ledger_parts;delete a.ledger_parts;need(eq({...b,...old},{...a,...shard}),"lossless_selected_merge");need(after.ledger_parts.length===32&&eq(before.ledger_parts.filter(x=>x.path!==oldPath),after.ledger_parts.filter(x=>x.path!==newPath)),"unchanged_other_parts");need(Object.keys(shard).every(k=>!Object.hasOwn(a,k)),"no_root_overlap");}
 return {classification:"LOSSLESS_IN_MEMORY_SELECTED_SHARD_REPACK_PROPOSAL",original_plan_bytes:bytes(planRaw),original_state_bytes:bytes(stateRaw),original_shard_bytes:bytes(partRaw),parts_before_after:[32,32],moved_common_keys:moved.length,proposed_plan_bytes:bytes(json(out[0])),proposed_state_bytes:bytes(json(out[1])),proposed_shard_bytes:bytes(raw),old_path:oldPath,new_path:newPath,new_shard_blob:digest,other_shard_refs_unchanged:31,full_python_gate_executed:false,gt_written:false};
}
function wmAudit(r,p,o,priorOfficial,stages){
 need(r.run_id===47648810971&&r.job_id===146079885558&&r.head_sha==="2cf3bc7275f0608bf3d3ea3bdf267f8f60b90443"&&r.conclusion==="success"&&r.cleanup.job_step==="success"&&eq(r.observation,o),"wm_receipt");
 need(p.run_id===47647916578&&p.conclusion==="success"&&eq(p.observation,priorOfficial)&&p.observation.descriptor_encoding_calibrated===false&&stages.length===2&&eq(stages[0],stages[1]),"wm_prior");
 need(o.status==="OBSERVED_SKYBOX_UNIFORM_BLOCK_LAYOUT"&&o.measurement_complete===true&&["actual_uniform_delivery_verified","authored_structural_calibration_exact","exact_source_buffer_layout_verified","game_runtime","original_numeric_values_verified","original_payload_exported","physical_phone","white_mesh_repair_verified","XAPK"].every(k=>o[k]===false)&&o.independently_calibrated_encoding_candidates.length===0,"wm_scope");
 const ec=Object.keys(p.observation.authored_calibration_counts).sort();const checkEncoding=x=>eq(Object.keys(x).sort(),ec)&&Object.values(x).every(v=>eq(v,{exact_groups:0,observed_groups:1}));
 need(o.authored_group_rows.length===3&&o.authored_group_rows.every(x=>x.all_exact===false&&x.expected===7&&x.unique_stage_load_matches===4&&checkEncoding(x.encoding_counts)&&eq(x.counts,{binding_unique:2,group_no_full_candidate:1,groups:2,individual_rows_with_shape_offset_candidate:6,rows:7,unique_structural_groups:1,unique_structural_rows:4})),"authored_layout");
 need(o.source_group_rows.length===3&&o.source_group_rows.every(x=>checkEncoding(x.encoding_census)&&eq(x.group_census,{binding_unique:7,group_no_full_candidate:3,groups:7,individual_rows_with_shape_offset_candidate:5,rows:45,unanchored_or_mixed:2,unique_structural_groups:1,unique_structural_rows:1,unsupported_or_nested_group:1})&&eq(x.stage_candidates,{fragment:{authored_layout_calibration_unproved:29,original_named_rows:30,unsupported_source_shape:1},vertex:{authored_layout_calibration_unproved:15,original_named_rows:15}})),"source_refusal");
 return {classification:"PARTIAL_STRUCTURAL_CALIBRATION_SOURCE_MAPPING_UNADMITTED",authored_matches:4,authored_expected:7,authored_individual_shape_offset_candidates:6,source_rows:45,source_structural_candidates:1,source_admitted_rows:0,source_encoding_candidates:0};
}
function controls(a){wmAudit(...a);let n=1;const bad=fn=>{const b=clone(a);fn(b);let f=false;try{wmAudit(...b)}catch{f=true}need(f,"negative");n++};const both=(b,f)=>{f(b[2]);b[0].observation=b[2]};
 bad(b=>b[0].job_id++);bad(b=>b[3].descriptor_encoding_calibrated=true);bad(b=>b[4][1][0].saved_float_rows++);
 bad(b=>both(b,o=>o.authored_structural_calibration_exact=true));bad(b=>both(b,o=>o.authored_group_rows[0].unique_stage_load_matches=7));bad(b=>both(b,o=>o.source_group_rows[0].group_census.unique_structural_rows=45));bad(b=>both(b,o=>o.source_group_rows[0].stage_candidates.vertex.authored_layout_calibration_unproved=0));bad(b=>both(b,o=>o.independently_calibrated_encoding_candidates=["binding"]));bad(b=>both(b,o=>o.actual_uniform_delivery_verified=true));return n;
}
const args=process.argv.slice(2);
if(args[0]==="--ledger"){if(args.length!==4)throw Error("usage: --ledger plan.json state.json shared-shard.json");console.log(JSON.stringify(propose(...args.slice(1).map(f=>fs.readFileSync(f,"utf8")))));}
else {const test=args[0]==="--controls",files=test?args.slice(1):args;if(files.length!==5)throw Error("usage: [--controls] current-receipt.json prior-receipt.json official-current.json official-prior.json two-official-stage-layout-pairs.json");const a=files.map(f=>JSON.parse(fs.readFileSync(f,"utf8")));console.log(JSON.stringify(test?{controls:controls(a)}:wmAudit(...a)));}
