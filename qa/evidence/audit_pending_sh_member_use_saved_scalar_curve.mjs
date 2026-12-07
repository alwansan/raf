// Prepared independent safe aggregate gates. Fixtures are authored, never actual run observations. Authenticate terminal job/step and artifact separately.
function eq(a,b){const n=x=>Array.isArray(x)?x.map(n):x!==null&&typeof x==="object"?Object.fromEntries(Object.keys(x).sort().map(k=>[k,n(x[k])])):x;return JSON.stringify(n(a))===JSON.stringify(n(b))}
function need(x,m){if(!x)throw Error(m)}
const cats=["dead_end","direct_output_store","direct_local_store","other_store","control_use","return_use","unsupported_use","budget_or_cycle"];
const scalar=["candidate_members","cpu_traced_loads","unity_traced_loads","unsupported_load_member_pairs","zero_load_member_pairs","differing_load_multisets","equal_use_signature_multisets","differing_use_signature_multisets"];
const flags=["runtime_binding_verified","output_causality_verified","negative_absence_proven"];
function auditUseRow(q,l){
  need(eq(Object.keys(q).sort(),[...scalar,...flags,"terminal_categories","cpu_terminal_presence","unity_terminal_presence"].sort()),"use schema");
  for(const k of scalar)need(Number.isInteger(q[k])&&q[k]>=0&&q[k]<=500000,k);
  for(const k of flags)need(q[k]===false,k);
  need(eq(q.terminal_categories,cats),"term labels");
  need(q.candidate_members===l.candidate_members&&q.unsupported_load_member_pairs===l.unsupported_member_pairs&&q.zero_load_member_pairs===l.equal_zero_access_multisets&&q.differing_load_multisets===l.differing_access_multisets&&q.equal_use_signature_multisets+q.differing_use_signature_multisets===l.equal_nonzero_access_multisets,"load partition");
  need(scalar.slice(3).reduce((n,k)=>n+q[k],0)===q.candidate_members,"use partition");
  for(const side of ["cpu","unity"]){
    const n=q[side+"_traced_loads"],r=q[side+"_terminal_presence"];
    need(n<=l[side+"_exact_access_loads"]&&Array.isArray(r)&&r.length===cats.length&&r.every(x=>Number.isInteger(x)&&x>=0&&x<=n)&&r.reduce((a,b)=>a+b,0)>=n,"terminal bounds "+side);
    if(l.differing_access_multisets===0)need(n===l[side+"_exact_access_loads"],"trace total "+side);
  }
  need(q.cpu_traced_loads===q.unity_traced_loads&&q.cpu_traced_loads>=q.equal_use_signature_multisets+q.differing_use_signature_multisets,"paired load total");
  // Additional necessary invariant: all signatures equal implies equal terminal marginals.
  if(q.differing_use_signature_multisets===0)need(eq(q.cpu_terminal_presence,q.unity_terminal_presence),"equal signature margins");
  return q;
}
function totals(rows){
  const r=Object.fromEntries(scalar.map(k=>[k,rows.reduce((n,x)=>n+x[k],0)]));
  for(const s of ["cpu","unity"])r[s+"_terminal_presence"]=cats.map((_,i)=>rows.reduce((n,x)=>n+x[s+"_terminal_presence"][i],0));
  r.terminal_categories=cats.slice();for(const k of flags)r[k]=false;return r;
}
export function auditSH(q,p){
  need(p.status==="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_LOAD_DIAGNOSTIC"&&p.stage_reports.length===8&&p.admitted_layout_stages===0&&p.unsupported_layout_stages===8&&p.paired_member_load_totals.candidate_members===28&&p.paired_member_load_totals.equal_nonzero_access_multisets===14&&p.paired_member_load_totals.cpu_exact_access_loads===54&&p.paired_member_load_totals.unity_exact_access_loads===54,"prior anchor");
  need(q.status==="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_USE_DIAGNOSTIC"&&q.prior_member_load_exact_replay===true&&q.paired_member_use_stage_pairs===8&&q.output_causality_verified===false&&q.stage_reports.length===8,"new scope");
  let key=r=>JSON.stringify([r.arm,r.mask,r.stage]),map=new Map(p.stage_reports.map(r=>[key(r),r])),seen=new Set(),oldRows=[],uses=[];
  for(const r of q.stage_reports){let k=key(r),old=map.get(k);need(old&&!seen.has(k),"stage identity");seen.add(k);let {paired_member_use_diagnostic:u,...o}=r;need(eq(o,old),"stage prior exact");uses.push(auditUseRow(u,old.paired_member_load_diagnostic));oldRows.push(o)}
  let {prior_member_load_exact_replay,paired_member_use_stage_pairs,paired_member_use_totals,output_causality_verified,...rest}=q;rest.status=p.status;rest.stage_reports=p.stage_reports;need(eq(rest,p),"whole prior exact replay");
  need(eq(paired_member_use_totals,totals(uses)),"aggregate replay");auditUseRow(paired_member_use_totals,p.paired_member_load_totals);
  return {stages:8,loads_per_side:54,equal_nonzero_pairs:paired_member_use_totals.equal_use_signature_multisets,differing_nonzero_pairs:paired_member_use_totals.differing_use_signature_multisets,full_layout_admitted:0,output_causality_verified:false};
}
export function auditWM(q,editor,primary,android){
  need(editor.status==="OBSERVED_SAVED_TIME_EDITOR_EVALUATION"&&editor.curve_results_equal===true&&editor.finite_float_lanes===10&&editor.actual_time_inputs_verified===false,"prior editor");
  need(primary.status==="OBSERVED_COLOR_PRIMARY_SAVED_FIELDS"&&primary.exact_saved_primary_field_candidates===2&&primary.cross_root_comparison.some(x=>x.field==="B_scalar"&&x.both_exact===true&&x.exact_bits_equal===true),"prior B");
  need(android.status==="OBSERVED_SAVED_TIME_ANDROID"&&android.editor_android_saved_time_evaluation_exact===true&&android.editor_android_samples.all_sample_bits_exact===true&&android.clean_exit===true,"prior Android");
  need(q.status==="OBSERVED_SAVED_SCALAR_CURVE_COMPARISON"&&q.phase==="complete","WM terminal");
  for(const k of ["measurement_complete","original_primary_saved_field_receipt_reproduced","original_saved_time_editor_receipt_reproduced","original_android_saved_time_receipt_checked","saved_scalar_exact_both_roots"])need(q[k]===true,k);
  for(const k of ["XAPK","game_runtime","original_payload_exported","physical_phone","white_mesh_repair_verified","actual_time_inputs_verified","actual_branch_selection_verified","actual_android_player","actual_curve_writer_value_verified","original_scene_selected","original_runtime_numeric_value_verified","original_managed_execution_verified","original_scene_repair_verified"])need(q[k]===false,k);
  let c=q.curve_comparison,r=c.candidate_rows;
  need(c.selected_curve_candidates_bit_equal===true&&Array.isArray(r)&&r.length===2,"curve equality");
  for(let i=0;i<2;i++)need(r[i].candidate_ordinal===i&&typeof r[i].saved_scalar_bit_equal==="boolean"&&typeof r[i].saved_scalar_numeric_equal==="boolean"&&(!r[i].saved_scalar_bit_equal||r[i].saved_scalar_numeric_equal),"row "+i);
  need(r[0].saved_scalar_bit_equal===r[1].saved_scalar_bit_equal&&r[0].saved_scalar_numeric_equal===r[1].saved_scalar_numeric_equal,"equal candidate implications");
  need(c.bit_equal_count===r.filter(x=>x.saved_scalar_bit_equal).length&&c.numeric_equal_count===r.filter(x=>x.saved_scalar_numeric_equal).length,"count reconciliation");
  return {bit_equal_count:c.bit_equal_count,numeric_equal_count:c.numeric_equal_count,same_saved_candidates:true,new_android_player:false,actual_writer_verified:false};
}
