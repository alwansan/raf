// Aggregate-only, input {actual,prior} from exact official log markers.
import fs from 'node:fs';
function equal(a,b){if(a===b)return true;if(!a||!b||typeof a!=="object"||typeof b!=="object"||Array.isArray(a)!==Array.isArray(b))return false;const ka=Object.keys(a).sort(),kb=Object.keys(b).sort();return ka.length===kb.length&&ka.every((k,i)=>k===kb[i]&&equal(a[k],b[k]));}
function need(v,m){if(!v)throw Error(m)}
function audit(q,p){
 const field="paired_member_private_store_diagnostic",old="paired_member_local_memory_diagnostic";
 need(q.status==="OBSERVED_AUTHENTICATED_SH_PAIRED_MEMBER_PRIVATE_STORE_DIAGNOSTIC"&&q.phase==="complete"&&q.prior_member_local_memory_exact_replay===true&&q.paired_member_private_store_stage_pairs===8&&q.stage_reports.length===8,"terminal");
 const replay={...q,status:p.status,stage_reports:q.stage_reports.map(x=>Object.fromEntries(Object.entries(x).filter(([k])=>k!==field)))};
 for(const k of ["prior_member_local_memory_exact_replay","paired_member_private_store_stage_pairs","paired_member_private_store_totals"])delete replay[k];
 need(equal(replay,p),"complete prior replay");
 const totals=q.paired_member_private_store_totals,root=["private_direct_global","function_direct_uninitialized","function_direct_initialized","variable_invalid_storage_type_or_shape","unresolved_pointer"],edge=["private_same_block_candidate","private_invalid_type_scope","private_pointer_escape_or_other_use","private_cross_function","private_no_load_before_overwrite","private_cross_block_only","private_unsupported_barrier"];
 const counts=["candidate_members","compared_member_pairs","cpu_traced_loads","unity_traced_loads","equal_private_signature_multisets","differing_private_signature_multisets"],flags=["component_survival_verified","control_feasibility_verified","output_causality_verified","runtime_binding_verified","semantic_identity_verified"],uint=(n,max)=>Number.isInteger(n)&&n>=0&&n<=max;
 const recomputed={};
 for(const k of counts)recomputed[k]=0;
 for(const side of ["cpu","unity"]){for(const [k,n] of [["root",5],["edge",7],["memory",8],["terminal",8]])recomputed[side+"_"+k+"_presence"]=Array(n).fill(0);for(const k of ["store","candidate_reload"])recomputed[side+"_"+k+"_occurrences"]=0;}
 for(const r of q.stage_reports){
  const z=r[field],o=r[old];
  need(equal(z.root_categories,root)&&equal(z.private_edge_categories,edge)&&flags.every(k=>z[k]===false)&&counts.every(k=>uint(z[k],500000)),"row schema");
  need(z.candidate_members===o.candidate_members&&z.compared_member_pairs===o.compared_member_pairs&&z.equal_private_signature_multisets+z.differing_private_signature_multisets===z.compared_member_pairs,"row partition");
  for(const side of ["cpu","unity"]){
   const n=z[side+"_traced_loads"],t=z[side+"_terminal_presence"],m=z[side+"_memory_presence"],rp=z[side+"_root_presence"],ep=z[side+"_edge_presence"],s=z[side+"_store_occurrences"],l=z[side+"_candidate_reload_occurrences"];
   need(n===o[side+"_traced_loads"]&&equal(t,o[side+"_terminal_presence"])&&equal(m,o[side+"_memory_presence"]),"prior row trace");
   need(rp.length===5&&ep.length===7&&rp.every(v=>uint(v,t[2]))&&ep.every(v=>uint(v,rp[0]))&&rp.reduce((s,v)=>s+v,0)>=t[2]&&ep.reduce((s,v)=>s+v,0)>=rp[0],"presence bounds");
   need(uint(s,10000000)&&s>=t[2]&&uint(l,10000000)&&l>=ep[0]&&(l===0)===(ep[0]===0),"occurrence bounds");
   const expected=r.mask===19||side==="unity"?[0,0]:r.stage==="vertex"?[15,0]:[0,12];
   need(equal([ep[0],ep[2]],expected)&&ep.every((v,i)=>i===0||i===2||v===0)&&rp[0]===expected[0]+expected[1]&&rp.slice(1).every(v=>v===0)&&s===rp[0]&&l===ep[0],"observed stage split");
   for(const [k,v] of [["root",rp],["edge",ep],["memory",m],["terminal",t]])v.forEach((v,i)=>recomputed[side+"_"+k+"_presence"][i]+=v);
   recomputed[side+"_store_occurrences"]+=s;recomputed[side+"_candidate_reload_occurrences"]+=l;
  }
  for(const k of counts)recomputed[k]+=z[k];
 }
 need(Object.entries(recomputed).every(([k,v])=>equal(totals[k],v))&&equal(totals.root_categories,root)&&equal(totals.private_edge_categories,edge)&&flags.every(k=>totals[k]===false),"total recomputation");
 need(totals.candidate_members===28&&totals.compared_member_pairs===14&&totals.cpu_traced_loads===54&&totals.unity_traced_loads===54&&totals.equal_private_signature_multisets===0&&totals.differing_private_signature_multisets===14&&totals.cpu_store_occurrences===54&&totals.cpu_candidate_reload_occurrences===30&&equal(totals.cpu_root_presence,[54,0,0,0,0])&&equal(totals.cpu_edge_presence,[30,0,24,0,0,0,0]),"actual aggregate");
 need(q.admitted_layout_stages===0&&q.unsupported_layout_stages===8&&q.diagnostic_only===true&&["production","device","XAPK","component_survival_verified","runtime_binding_verified","output_causality_verified","semantic_identity_verified","actual_runtime_module_identity_verified","actual_runtime_descriptor_values_verified","direct_original_sh_consumption_verified"].every(k=>q[k]===false),"claim boundaries");return true;
}
const {actual,prior}=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));audit(actual,prior);console.log('PASS: pinned eight-row Private store aggregate and exact prior replay');
