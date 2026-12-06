// Pinned source/aggregate contract, not original runtime state. Verify official job/attempt, build, transport, artifact and source pins separately.
// Optional fifth JSON is completed fragment-provider result; its admission is aggregate-only.
import {readFileSync} from "node:fs";
function audit(p,v,py,cs,runtime=null) {
 const ck=(x,m)=>{if(!x)throw Error(m)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 ck(p.status==="OBSERVED_SCALAR_VALUE_PROVENANCE"&&p.all_scalar_names_exact_owner_setter===true&&p.actual_numeric_values_verified===false,"static provenance");
 ck(v.status==="OBSERVED_VERTEX_SINGLETON_ANDROID"&&v.conditional_vertex_contrasts_admitted===true&&v.actual_guest_renderer===true&&v.original_numeric_values_verified===false,"prior guest");
 const vr=v.perturbation.rows;
 ck(vr.baseline.finite_nonblack===0&&vr.fragment_only.finite_nonblack===4&&vr.add_v0.finite_nonblack===192&&vr.drop_v0.finite_nonblack===4&&v.perturbation.baseline_rollback_exact===true&&v.perturbation.full_repeat_exact===true,"prior vertex context");
 const rows=p.provenance.anonymous_rows, groups={fields:[],methods:[],literals:[],other:[]};
 ck(rows.length===33&&new Set(rows.map(x=>x.ordinal)).size===33&&rows.every(x=>Number.isInteger(x.ordinal)&&x.ordinal>=0&&x.ordinal<40),"ordinal census");
 ck(eq(rows.filter(x=>x.group==="vertex_only").map(x=>x.ordinal),[2,6,7,37])&&rows.filter(x=>x.group==="shared").length===1,"vertex/shared partition");
 for(const x of rows.filter(x=>x.group==="fragment_only")){
  const k=Object.keys(x.operand_kinds).sort().join(",");
  groups[k==="direct_this_field"?"fields":k==="method_result"?"methods":k==="literal_f32"&&x.unique_finite_f32_literal===true?"literals":"other"].push(x.ordinal);
 }
 ck(eq(groups,{fields:[3,8,9,10,12,14,15,16,17,19,22,27,32,34,35],methods:[0,1,4,5,13,18,31,33],literals:[24,25,26],other:[11,29]}),"pinned provenance partition");
 const labels=["baseline","vertex2_only","full","add_fields","add_methods","add_literals","add_other","drop_fields","drop_methods","drop_literals","drop_other","baseline_rollback","full_repeat"], masks=[0,1,31,3,5,9,17,29,27,23,15,0,31];
 const norm=s=>s.replace(/\s/g,"");
 ck(norm(py).includes(`LABELS=(${labels.map(x=>JSON.stringify(x)).join(",")})`)&&norm(cs).includes(`PerturbLabels={${labels.map(x=>JSON.stringify(x)).join(",")}}`),"arm labels");
 ck(norm(py).includes(`MASKS=(${masks.join(",")})`)&&norm(cs).includes(`PerturbMasks={${masks.join(",")}}`),"arm masks");
 ck(norm(py).includes('x["group"]=1ifi==2elsegroups.get(i,0)')&&norm(py).includes('{0:11,1:1,2:15,4:8,8:3,16:2}'),"host group assignment");
 for(const [bit,n] of [[0,4],[1,1],[2,15],[4,8],[8,3],[16,2]])ck(norm(cs).includes(`p.items.Count(x=>x.kind=="scalar_vector"&&x.group==${bit})==${n}`),"guest population "+bit);
 ck(cs.includes("on?PerturbVector(i)")&&cs.includes("on?PerturbVector(i).x"),"synthetic value assignment");
 const out={classification:"PINNED_FRAGMENT_PROVIDER_CONTRACT_ONLY",groups,armMasks:masks,originalValuesVerified:false,runtimeResultAdmitted:false};
 if(runtime===null)return out;
 for(const k of ["game_runtime","physical_phone","XAPK","original_numeric_values_verified","original_game_repair_verified","original_payload_exported","white_mesh_repair_verified","source_program_uniform_delivery_verified","source_program_arithmetic_equivalence_verified"])ck(runtime[k]===false,k);
 for(const k of ["actual_guest_renderer","clean_exit","measurement_complete","perturb_restore_exact","conditional_fragment_provider_contrasts_admitted","singleton_count_reproduced"])ck(runtime[k]===true,k);
 ck(runtime.status==="OBSERVED_FRAGMENT_PROVIDER_PARTITION_ANDROID"&&runtime.perturb_source_names===40&&runtime.candidate_native_uploads_exact===5&&runtime.candidate_native_slices_exact===24,"runtime header");
 const q=runtime.perturbation,r=q.rows;
 ck(q.pixels_per_arm===384&&q.baseline_rollback_exact===true&&q.full_repeat_exact===true&&Object.keys(r).length===13,"repeat gates");
 for(const l of labels){const x=r[l];ck(x&&x.finite===384&&x.dual_clear_independent===384&&x.repeat_exact===true&&Number.isInteger(x.finite_nonblack)&&x.finite_nonblack>=0&&x.finite_nonblack<=384&&x.finite_nonblack===x.new_finite_nonblack&&x.finite_changed_from_baseline===x.finite_nonblack,"arm "+l)}
 ck(r.baseline.finite_nonblack===0&&r.baseline_rollback.finite_nonblack===0&&r.full.finite_nonblack===192&&r.full_repeat.finite_nonblack===192,"count replay");
 const names=Object.keys(groups),c=q.fragment_provider_comparisons;
 ck(eq(c.map(x=>x.group),names),"contrast groups");
 for(const x of c)for(const [k,l,h] of [["add_vs_vertex","vertex2_only","add_"+x.group],["drop_vs_full","full","drop_"+x.group],["add_vs_full","full","add_"+x.group]]){
   const z=x[k],a=r[l].finite_nonblack,b=r[h].finite_nonblack;
   ck(typeof z.exact_all_bytes==="boolean"&&Number.isInteger(z.finite_changed)&&z.finite_changed>=Math.abs(a-b)&&z.finite_changed<=Math.min(384,a+b)&&(!z.exact_all_bytes||z.finite_changed===0),"contrast bounds "+x.group+" "+k);
 }
 return {...out,classification:"CONDITIONAL_SYNTHETIC_FRAGMENT_PROVIDER_AGGREGATES_ONLY",runtimeResultAdmitted:true,nonblack:Object.fromEntries(labels.map(l=>[l,r[l].finite_nonblack])),contrasts:c};
}
const args=process.argv.slice(2);if(args.length!==4&&args.length!==5)throw Error("usage: node audit_wm01_fragment_provider_contract.mjs provenance.json singleton.json host.py guest.cs [fragment-result.json]");
const inputs=args.map((p,i)=>i===2||i===3?readFileSync(p,"utf8"):JSON.parse(readFileSync(p,"utf8")));
console.log(JSON.stringify(audit(...inputs),null,2));
