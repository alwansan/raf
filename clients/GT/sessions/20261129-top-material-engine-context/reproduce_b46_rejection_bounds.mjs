// Reproduce from already-published receipts and exact code blobs; no original assets.
// Usage: node clients/GT/sessions/20261129-top-material-engine-context/reproduce_b46_rejection_bounds.mjs <repo-root>
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {resolve} from "node:path";
const paths={
  "audit": "tools/gt_rank2_b46_provenance/audit.py",
  "source": "tools/gt_top_resource_closure/probe.py",
  "adapter": "tools/gt_distinct_rank_texture_closure/audit.py",
  "stream": "tools/gt_top_resource_closure/prestage.py",
  "mip": "tools/gt_top_engine_cohort_payload/mip_census.py",
  "inline": "scripts/gt_particle108_source_pixel_parity.py",
  "actual": "clients/GT/sessions/20261129-top-material-engine-context/actual-46669567547.json",
  "scope": "clients/GT/sessions/20261129-top-material-engine-context/b46-provider-scope-46669567547.json"
};
const expected={
  "audit": "e5123e3b215498fa7acd07b5d87445bafdd15620",
  "source": "7c6930b6cfd6560f89def401652edd1d6a33ae33",
  "adapter": "7e9489d723ebf12966ee22f0a4580551498efb90",
  "stream": "56961dbb6cc07a02e012ec5f4e05c6a169f674b1",
  "mip": "3f7294e303457685a84050ffffcd7b2a2a9d64bc",
  "inline": "7cc1c8069cb76038ea40c7222719fcb2f8bc9537",
  "actual": "eeadd698a451d3d56072647e600ee5b1ef209f87",
  "scope": "025544f953ff12d2f951cd576970373d5e869501"
};
function derive(input){
 const need=(v,why)=>{if(!v)throw Error(why)};
 const a=JSON.parse(input.actual),s=JSON.parse(input.scope),r=a.actual_report,p=s.analysis;
 need(a.run===46669567547&&a.job===142720755518&&a.artifact.zip_independently_inspected===true&&a.artifact.zip_digest_verified===true,"actual_receipt");
 need(s.run===a.run&&s.artifact.zip_digest_matched_actions===true&&p.consistent_provider_triples===1&&p.missing_target_to_provider_mapping_observed===false,"scope_receipt");
 need(r.same_export_trace_verified===true&&r.missing_multiset_unchanged===true&&r.full_export_b46_pass===false&&r.full_export_b46_error==="missing_texture_guid"&&r.guard_relaxed===false,"B46_state");
 const n=r.exact_source_linked_texture2d_candidates,other=r.target_classes.exportable_other_texture;
 need(n===283&&other===4&&r.target_classes.exportable_texture2d===n&&Object.keys(r.target_classes).length===2&&n+other===r.baseline.missing_distinct_typed_targets,"population");
 need(r.slot_classes.exportable_texture2d===559&&r.slot_classes.exportable_other_texture===4&&r.source_slot_exact_by_class.exportable_texture2d===559&&r.source_slot_exact_by_class.exportable_other_texture===4&&r.baseline.missing_slots===563,"exact_slot_joins");
 need(r.eligible_bounded_source_payload_candidates===0&&r.unavailable_or_unsupported_candidates===n&&r.authenticated_candidate_payloads===0&&r.first_recoverable_source_class===null&&!Object.hasOwn(r,"candidate_payload_inconclusive"),"no_eligible_payload");
 const extract=(t,name)=>{const start=t.indexOf("def "+name+"(");need(start>=0,"missing_function_"+name);const end=t.slice(start+1).search(/\n(?:def |class )/);return end<0?t.slice(start):t.slice(start,start+end+1)};
 const q=extract(input.audit,"candidate_probe"),join=extract(input.audit,"prove_slot"),c=extract(input.audit,"classify"),ad=extract(input.adapter,"source_adapter"),lay=extract(input.mip,"layout"),sp=extract(input.stream,"stream_name");
 const ordered=['src.obj(key,"Texture2D")','obj.read_typetree(check_read=False)','closure.source_adapter(tree,obj)','"candidate_shape"','mip.layout(','"candidate_layout"','if stream:','"candidate_provider"','else:need(len(tex.image_data)==n,"candidate_inline")','choices.append(','except Exception:unavailable+=1','if not choices:return result','closure.payload(a,src,key,acquire=False)','closure.source_mip_observation(tree,raw)'];
 let i=-1;for(const token of ordered){let j=q.indexOf(token,i+1);need(j>i,"probe_order_"+token);i=j}
 need(join.includes('src.resolve(owner,{"m_FileID":ofid,"m_PathID":opid})==row_source(trace_row)')&&!join.includes('src.obj(row_source(trace_row)')&&c.includes('exact==sum(n for _,n in refs) and r["class_id"]==28'),"join_is_pointer_not_texture_payload");
 need(input.source.includes('"original_serialized_owner_outside_staging"')&&input.source.includes('"source_owner_SHA_drift"')&&input.source.includes('"wrong_original_object_class"'),"source_object_checks");
 need(ad.includes('"inline_payload_type"')&&ad.includes('"inline_payload_extent"')&&ad.includes('"invalid_typed_resource_descriptor"')&&ad.includes('"invalid_source_texture_metadata"'),"adapter_checks");
 need(sp.includes('"invalid_resource_extent"')&&sp.includes('"ambiguous_empty_resource_extent"')&&sp.includes('"invalid_resource_path"')&&sp.includes('"invalid_resource_basename"'),"stream_checks");
 need(input.audit.includes("MAX_PAYLOAD=32*1024**2")&&input.audit.includes("MAX_PROVIDER=256*1024**2")&&input.inline.includes("MAX_PAYLOAD = 256 * 1024 * 1024")&&q.includes("0<n<=MAX_PAYLOAD")&&q.includes("tex.m_TextureDimension==2")&&q.includes("tex.m_ImageCount==1")&&q.includes('tree.get("m_MipsStripped",0) in (0,None)'),"shape_checks");
 need(input.mip.includes('FORMATS={10:(8,b"DXT1"),12:(16,b"DXT5")}')&&input.mip.includes("MAX_CAPTURE=512*1024*1024")&&lay.includes("0<w<=16384 and 0<h<=16384")&&lay.includes("0<mips<=max(w,h).bit_length()")&&lay.includes('"source_mip_extent_budget"'),"codec_checks");
 need(q.includes("sum(x[3] for x in layout)==n")&&q.includes("rec is not None and p.is_file() and not p.is_symlink() and rec[1]<=MAX_PROVIDER")&&q.includes("not tex.image_data and tex.m_StreamData.size==n")&&q.includes("tex.m_StreamData.offset+n<=rec[1]"),"range_checks");
 need(p.staged_texture_providers_within_cap===1&&p.staged_texture_providers_over_cap===2&&p.provider_cap_bytes===268435456,"scope_caps");
 const cats=[
 ["source_owner_or_object_lookup","Serialized owner present and pinned SHA; correct typed object at PathID. Exact Material pointer join alone does not prove texture-object read."],
 ["texture_typetree_read","Read serialized Texture2D typetree."],
 ["inline_or_stream_descriptor","Inline byte type/extent; stream descriptor shape, path grammar, offsets, integer fields. Adapter may inspect inline bytes."],
 ["candidate_shape","Complete image size 1..32 MiB, 2D, one image, no stripped mips."],
 ["codec_or_mip_descriptor","DXT1/DXT5 only; width/height 1..16384, valid mip count, bounded BC layout."],
 ["declared_layout_length","Calculated BC chain length equals declared complete size."],
 ["stream_manifest_record","Exact provider manifest entry exists."],
 ["stream_local_availability","Staged provider is a regular file and not symlink."],
 ["stream_provider_cap","Whole staged provider at most 256 MiB."],
 ["stream_storage_or_extent","No conflicting inline bytes, stream size equals complete size, byte range within pinned file."],
 ["inline_length","Inline bytes exactly match declared size when no stream."],
 ["other_pre_admission_exception","Any other exception before choices.append; original catch suppresses detailed exceptions."]
 ];
 return {status:"BOUNDED_FIRST_FAILURE_PARTITION_NOT_MEASURED",total_missing_targets:n+other,all_exact_source_linked_slots:563,texture2d_targets:n,other_texture_class_targets:other,other_class_slots:4,other_classes_not_admitted_by_design:true,eligible_candidates:0,pre_admission_rejections:n,exact_first_failure_counts_available:false,first_failure_categories:cats.map(([category,condition])=>({category,condition,minimum:0,maximum:n,observed_count:null})),joint_constraint:"Each rejected Texture2D contributes one first-failure category; sum=283. Bounds are not measured counts.",post_admission_closure_payload_calls:0,post_admission_bc_decoder_calls:0,post_admission_payload_failure_count:0,missing_target_to_provider_mapping_observed:false,staged_provider_size_eligible:1,staged_provider_size_ineligible:2,provider_size_excluded_target_bounds:[0,n],source_payload_acquired_by_this_analysis:false,original_export_replayed:false,guard_relaxed:false,production:false,unity_executed:false,android_device:false,XAPK:false};
}
const root=resolve(process.argv[2]||".");
const input={};
for(const [k,path] of Object.entries(paths)){
  const bytes=readFileSync(resolve(root,path));
  const sha=createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");
  if(sha!==expected[k])throw Error("blob drift "+k);
  input[k]=bytes.toString("utf8");
}
console.log(JSON.stringify(derive(input),null,2));
