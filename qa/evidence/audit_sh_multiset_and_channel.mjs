// Pending multiset/channel receipts. Synthetic fixtures are not actual results.
import {readFileSync} from 'node:fs';
function auditMultiset(d,p){
 const rows=d.stage_reports??[],old=p.stage_reports??[],eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),nat=(x,n)=>Number.isSafeInteger(x)&&x>=0&&x<=n;
 const falseFlags=["XAPK","device","production","actual_runtime_descriptor_values_verified","actual_runtime_module_identity_verified","direct_original_sh_consumption_verified","original_identifiers_exported","original_payload_exported","semantic_identity_verified","negative_absence_proven"];
 function counts(c,r){
  const keys=["named_uniform_roots","anonymous_uniform_roots","unique_layout_candidates","ambiguous_layout_groups","ambiguous_named_roots","ambiguous_anonymous_roots","unmatched_named_roots","unmatched_anonymous_roots","unique_named_sh_member_candidates","named_sh_member_occurrences"];
  if(!c||!keys.every(k=>nat(c[k],k.includes("member")?1048576:256)))return false;
  const g=c.ambiguous_layout_groups,l=c.ambiguous_named_roots,h=c.ambiguous_anonymous_roots,u=c.unique_layout_candidates;
  return c.named_uniform_roots===r.cpu_descriptor_census.uniform_roots&&c.anonymous_uniform_roots===r.unity_descriptor_census.uniform_roots&&u+l+c.unmatched_named_roots===c.named_uniform_roots&&u+h+c.unmatched_anonymous_roots===c.anonymous_uniform_roots&&g<=Math.min(l,h)&&(g===0?l===0&&h===0:l+h>=3*g)&&c.unique_named_sh_member_candidates<=c.named_sh_member_occurrences&&(u>0||c.unique_named_sh_member_candidates===0)&&["descriptor_identity_compared","semantic_identity_verified","runtime_binding_verified"].every(k=>c[k]===false);
 }
 const checks={
 scope:d.status==="OBSERVED_AUTHENTICATED_SH_DESCRIPTOR_INDEPENDENT_LAYOUT_CANDIDATES"&&d.phase==="complete"&&d.source_unchanged===true&&d.same_exact_body_in_both_wrappers===true&&d.cpu_named_stage_pairs_pinned===4&&d.full_prior_interface_routes_reproduced===16&&d.prior_collision_reproduced===true&&d.full_layout_gate_unchanged===true&&d.diagnostic_only===true&&d.temporary_disassembly_keys_only===true&&d.admitted_layout_stages===0&&d.unsupported_layout_stages===8&&falseFlags.every(k=>d[k]===false),
 prior:p.status==="OBSERVED_AUTHENTICATED_SH_DESCRIPTOR_COLLISION_CENSUS"&&p.collision_stage_pairs===8&&p.admitted_layout_stages===0&&p.unsupported_layout_stages===8&&rows.length===8&&old.length===8&&rows.every((r,i)=>{const {descriptor_independent_diagnostic,...base}=r;return eq(base,old[i])&&r.candidate_counts===null&&r.cpu_descriptor_census?.collision_groups===1&&r.unity_descriptor_census?.collision_groups===0}),
 partitions:rows.length===8&&rows.every(r=>{const x=r.descriptor_independent_diagnostic;if(!x)return false;return x.state==="temporary_key_full_layout_candidates"?x.reason==="none"&&counts(x.counts,r):x.state==="unsupported_or_incomplete"&&typeof x.reason==="string"&&x.reason!=="none"&&x.counts===null;}),
 totals:nat(d.diagnostic_candidate_stage_pairs,8)&&d.diagnostic_candidate_stage_pairs===rows.filter(r=>r.descriptor_independent_diagnostic?.counts!=null).length
 };
 const admitted=Object.values(checks).every(Boolean);return {checks,admitted,diagnosticStagePairs:admitted?d.diagnostic_candidate_stage_pairs:null,structuralCandidates:admitted?rows.map(r=>({arm:r.arm,mask:r.mask,stage:r.stage,...r.descriptor_independent_diagnostic})):null,descriptorIdentityAdmitted:false,semanticIdentityAdmitted:false,runtimeAdmitted:false};
}
function auditChannel(d,p){
 const a=d.payload_audit??{},r=d.raster??{},views=r.views??[],prior=p.views??[],nat=(x,n)=>Number.isSafeInteger(x)&&x>=0&&x<=n,scope=["game_runtime","physical_phone","original_lighting_verified","original_encoding_verified","shader_channel_consumption_proven","white_mesh_repair_verified","original_payload_exported","XAPK"];
 function metric(m){
 if(!m)return false;
 const N=16384,b=m.baseline_union,v=m.variant_union,i=m.intersection,l=m.lost,g=m.gained;
 return m.pixels===N&&[b,v,i,l,g].every(x=>nat(x,N))&&b===i+l&&v===i+g&&b+g<=N&&m.dual_background_rgb_union_mask_equal===(l===0&&g===0)&&m.exact_rollback===true&&m.repeat_exact===true&&["shader_channel_consumption_proven","original_lighting_verified","game_runtime"].every(k=>m[k]===false)&&["black","white"].every(bg=>{
 const c=m["changed_rgb_"+bg],alpha=m["changed_alpha_"+bg],s=m["max_rgb_error_sum_"+bg],t=m["max_rgb_error_gt32_"+bg];
 return nat(c,b+g)&&nat(alpha,N)&&nat(t,c)&&nat(s,255*N)&&s>=c+32*t&&s<=32*c+223*t;
 })&&l+g<=m.changed_rgb_black+m.changed_rgb_white;
 }
 const checks={
 scope:d.status==="OBSERVED_CASE2_ISOLATED_NORMAL_CHANNEL"&&d.phase==="complete"&&d.case_index===2&&["R","G","B","A"].includes(d.channel)&&scope.every(k=>d[k]===false),
 payload:a.channel===d.channel&&a.levels===11&&a.bytes===5592404&&a.changed_target_texels===1398101&&a.unchanged_other_channel_bytes===4194303&&a.exact_single_channel_inversion===true&&a.rows?.length===11&&a.rows.every((x,i)=>{const w=1024>>i;return x.mip===i&&x.width===w&&x.height===w&&x.changed_target_texels===w*w&&x.unchanged_other_channel_bytes===3*w*w}),
 paired:d.layer_off_on_frames_exact===64&&["receipt_pair_exact","both_clean_exit","four_inputs_exact","same_native_object_verified","historical_baselines_exact","all_same_module_pair","static_named_sample_sites_exact"].every(k=>d[k]===true)&&d.exact_route_markers===8&&d.lane_ordinal===0&&d.key_ordinal===20&&["baseline","observed"].every(k=>{const q=d.guest_checkpoints?.[k];return q?.receipt_present===true&&q.phase==="complete"&&q.failed_phase===null&&q.frames_written===64&&["native_object_reused","channel_payload_isolated","native_rollback_exact"].every(x=>q[x]===true)}),
 raster:r.private_frames===64&&["frame_digests_exact","repeat_exact","native_rollback_exact"].every(k=>r[k]===true)&&["shader_channel_consumption_proven","actual_module_identity_verified","game_runtime"].every(k=>r[k]===false)&&views.length===2&&views.every((v,i)=>v.view===i&&metric(v.native_context)&&metric(v.isolated_channel_effect)&&v.etc_observable_positions===v.native_context.baseline_union&&v.native_context.variant_union===v.isolated_channel_effect.baseline_union),
 prior:p.status==="OBSERVED_TARGETED_NORMAL_BINDING_CONTRAST"&&p.case_index===2&&p.private_frames===64&&p.repeat_rollback_exact===true&&prior.length===2
 };
 const admitted=Object.values(checks).every(Boolean);return {checks,admitted,channel:admitted?d.channel:null,views:admitted?views.map(v=>({view:v.view,...v.isolated_channel_effect})):null,historicalContextAggregatesEqual:admitted&&views.every((v,i)=>{const old=prior[i].comparisons[0],m=v.native_context;return m.baseline_union===old.coverage.baseline_union&&m.variant_union===old.coverage.candidate_union&&m.changed_rgb_black===old.changed_rgb_positions&&m.max_rgb_error_sum_black===old.max_rgb_error_sum&&m.max_rgb_error_gt32_black===old.max_rgb_error_gt32_positions}),directChannelConsumptionAdmitted:false,encodingPromotionAdmitted:false,gameRepairAdmitted:false};
}
const [mode,...paths]=process.argv.slice(2);const data=paths.map(p=>JSON.parse(readFileSync(p,'utf8')));let r;if(mode==='multiset'&&data.length===2)r=auditMultiset(...data);else if(mode==='channel'&&data.length===2)r=auditChannel(...data);else throw Error('Use multiset result.json prior-collision.json OR channel result.json prior-contrast.json');console.log(JSON.stringify(r,null,2));if(!r.admitted)process.exitCode=1;
