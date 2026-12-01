// Reproduce the anonymous provider-size constraint from the exact pinned manifest
// and the extracted safe prestage member of Actions artifact 15500957080.
// Usage: node reproduce_b46_provider_scope.mjs RAFT_FILE_MANIFEST.tsv gt-shared-texture-prestage-safe.json
// No game assets, identifiers, provider names, export, or candidate acquisition.
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';

function analyze(manifestText,prep){
  const need=(ok,code)=>{if(!ok)throw Error(code)};
  need(prep.status==="OBSERVED_SHARED_TEXTURE_EXPORT_INPUT_SCOPE"&&prep.phase==="complete"&&prep.additional_source_bytes===2413553920&&prep.source_materials===14&&prep.source_targets===42&&prep.new_targets===39&&prep.texture_stream_providers===3&&prep.mesh_streams_staged_for_export===1&&prep.production===false&&prep.original_payload_exported===false,"prestage_receipt_drift");
  const lines=manifestText.trimEnd().split(/\r?\n/),header=lines.shift(),seen=new Set();
  need(header==="kind\tbytes\tsha256\tmode\trelative_path_under_Raft","manifest_header");
  const rows=lines.map(line=>{const r=line.split("\t");need(r.length===5&&/^\d+$/.test(r[1])&&/^[a-f0-9]{64}$/.test(r[2])&&!seen.has(r[4]),"manifest_row");seen.add(r[4]);const n=Number(r[1]);need(Number.isSafeInteger(n)&&n>=0,"manifest_size");return {path:r[4],size:n}});
  const streams=rows.filter(r=>/^Raft_Data\/[A-Za-z0-9_.-]+\.(?:resS|resource)$/.test(r.path));
  const cap=256*1024**2,total=prep.additional_source_bytes,extraOwners=467520,mesh=96576;
  need(streams.some(r=>r.size===mesh),"mesh_provider_size_not_present");
  let matches=[];
  for(let i=0;i<streams.length;i++)for(let j=i+1;j<streams.length;j++)for(let k=j+1;k<streams.length;k++){
    const entries=[streams[i],streams[j],streams[k]],sum=entries.reduce((n,r)=>n+r.size,0);
    // population() sums the union of texture and mesh streams plus extra owners.
    // Check both cases: the mesh is distinct or already one of three textures.
    if(sum===total-extraOwners-mesh&&streams.some(r=>r.size===mesh&&!entries.includes(r)))matches.push({overlap:false,entries});
    if(sum===total-extraOwners&&entries.some(r=>r.size===mesh))matches.push({overlap:true,entries});
  }
  need(matches.length===1,"nonunique_provider_size_scope");
  const sizes=matches[0].entries.map(r=>r.size).sort((a,b)=>a-b);
  return {status:"OBSERVED_MANIFEST_SIZE_CONSTRAINT",manifest_rows:rows.length,stream_records:streams.length,manifest_streams_within_cap:streams.filter(r=>r.size<=cap).length,manifest_streams_over_cap:streams.filter(r=>r.size>cap).length,additional_source_bytes:total,extra_serialized_owner_bytes:extraOwners,mesh_provider_bytes:mesh,texture_provider_count:3,provider_cap_bytes:cap,consistent_provider_triples:matches.length,consistent_mesh_overlap_triples:matches.filter(m=>m.overlap).length,texture_provider_sizes_bytes:sizes,staged_texture_providers_within_cap:sizes.filter(n=>n<=cap).length,staged_texture_providers_over_cap:sizes.filter(n=>n>cap).length,missing_target_to_provider_mapping_observed:false,exact_rejection_reasons_observed:false,source_payload_acquired:false,export_replayed:false,unity_executed:false,production:false,XAPK:false};
}

if(process.argv.length!==4)throw Error('expected manifest and safe prestage JSON');
const manifest=readFileSync(process.argv[2]),report=readFileSync(process.argv[3]);
const blob=createHash('sha1').update('blob '+manifest.length+'\0').update(manifest).digest('hex');
if(blob!=='4201fda426d80caba36c275ceaddb440b05c5b4e')throw Error('pinned manifest git blob drift');
if(createHash('sha256').update(report).digest('hex')!=='59d5d8d9996b62ee45956b4fdfa60fcc85250c1727f71c0581147e9b18672f7d')throw Error('prestage member digest drift');
console.log(JSON.stringify(analyze(manifest.toString('utf8'),JSON.parse(report.toString('utf8'))),null,2));
