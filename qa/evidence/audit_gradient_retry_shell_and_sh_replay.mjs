// Audit of producer retry shell syntax and safe failure-token policy; no private payloads.
import {readFileSync} from 'node:fs';
function marker(log,name){const p=" "+name+" ";const x=log.split(/\r?\n/).filter(l=>l.includes(p+"{")&&!l.includes("\u001b"));if(x.length!==1)throw Error("marker "+name);return JSON.parse(x[0].slice(x[0].indexOf(p)+p.length));}
export function audit(log,jobs,arts,workflow,gradient,sh,prior,rejected,priorLog,rejectedLog){
 const need=(v,m)=>{if(!v)throw Error(m)},norm=v=>Array.isArray(v)?v.map(norm):v&&typeof v==="object"?Object.fromEntries(Object.keys(v).sort().map(k=>[k,norm(v[k])])):v,eq=(a,b)=>JSON.stringify(norm(a))===JSON.stringify(norm(b)),actual=s=>log.split(/\r?\n/).filter(x=>!x.includes("\u001b")&&/^\d{4}-\d\d-\d\dT\S+Z /.test(x)&&x.slice(x.indexOf("Z ")+2)===s).length===1;
 const j=jobs[0];need(jobs.length===1&&j.id===147079316148&&j.status==="completed"&&j.conclusion==="failure"&&j.steps.length===40&&j.steps.filter(s=>s.conclusion==="success").length===25&&j.steps.filter(s=>s.conclusion==="failure").length===1&&j.steps.filter(s=>s.conclusion==="skipped").length===14&&j.steps.find(s=>s.conclusion==="failure").name==="Audit original typed inbound pointers to 17 authenticated scalar Gradient assets"&&arts.length===0,"job");
 for(const m of ["GT_GRADIENT_SCALAR_SCENE_EXPORT_SELFTEST_PASS=15","GT_GRADIENT_SERIALIZED_EXACT_REPLAY_PASS","GT_MANAGED_LIGHT_PROVIDER_PRIVATE_CLEANUP_PASS","##[error]Process completed with exit code 2."])need(actual(m),"marker "+m);
 const errors=log.split(/\r?\n/).filter(x=>!x.includes("\u001b")&&x.includes("unexpected EOF while looking for matching"));
 need(errors.length===1&&errors[0].includes("matching `''"),"shell syntax rejection");
 need(!log.split(/\r?\n/).some(x=>!x.includes("\u001b")&&/ GT_GRADIENT_SCALAR_(?:REFERENCE_(?:INCONCLUSIVE|EXACT_REPLAY_PASS|CENSUS)|SCENE_EXPORT_CENSUS|SCENE_JOIN_FAILURE=)/.test(x)),"no Python reference execution marker");
 const lines=workflow.split("\n").filter(x=>x.includes("|| { grep -E")&&x.includes("GT_GRADIENT_SCALAR_SCENE_JOIN_FAILURE"));
 need(lines.length===2&&lines.every(x=>(x.match(/'/g)||[]).length===1&&x.includes('|ValueError|other) "$RUNNER_TEMP/')),"both unclosed patterns");
 need(lines[0].includes("--private-refs")&&lines[1].includes("--export-join"),"two call sites");
 const codes=gradient.match(/FAILURE_CODES=frozenset\(\[(.*)\]\)/);need(codes,"allowlist");
 const allow=[...JSON.parse("["+codes[1]+"]"),"TypeError","KeyError","IndexError","AttributeError","FileNotFoundError","PermissionError","RuntimeError","ValueError","other"];
 need(new Set(allow).size===allow.length&&allow.every(x=>/^[A-Za-z_]+$/.test(x)),"safe tokens");
 const expected="^GT_GRADIENT_SCALAR_SCENE_JOIN_FAILURE=("+allow.join("|")+")";
 need(lines.every(x=>x.includes("grep -E '"+expected+' "')),"producer pattern exactly allowlisted");
 const fixed=lines.map(x=>x.replace(expected+' "',()=>expected+"$' \""));need(fixed.every(x=>(x.match(/'/g)||[]).length===2&&x.includes(expected+"$' \"")),"balanced proposed fix");
 const re=new RegExp(expected+"$");
 for(const v of allow)need(re.test("GT_GRADIENT_SCALAR_SCENE_JOIN_FAILURE="+v),"allowlist match");
 const negative=["GT_GRADIENT_SCALAR_SCENE_JOIN_FAILURE=ValueError private","GT_GRADIENT_SCALAR_SCENE_JOIN_FAILURE=other_secret","prefix GT_GRADIENT_SCALAR_SCENE_JOIN_FAILURE=ValueError","GT_GRADIENT_SCALAR_SCENE_JOIN_FAILURE=secret","GT_GRADIENT_SCALAR_SCENE_JOIN_FAILURE=ValueError/hidden"];
 need(negative.every(x=>!re.test(x)),"suffix/prefix leak rejection");
 need(gradient.includes('owner_paths={x:a.scratch/')&&gradient.includes('p=owner_paths[x];safe(p);')&&gradient.includes('field_paths=typed_node_matches(node,tree,ids,pid)')&&!/^\s+paths=typed_node_matches/m.test(gradient),"scope correction");
 need(prior.run===47931413737&&rejected.run===47943399969&&rejected.conclusion==="failure"&&eq(prior.observed,marker(priorLog,"GT_SH_LAYOUT_AUDIT"))&&eq(rejected.rejected_observation,marker(rejectedLog,"GT_SH_LAYOUT_AUDIT")),"exact receipts");
 const d=sh.match(/^\s*derived=\((.*)\)$/m);need(d,"SH replay");const keys=JSON.parse("["+d[1]+"]");need(keys.includes("prior_member_insert_exact_replay")&&sh.includes('need(replay==previous,"memory_full_prior_replay")'),"SH strict correction");
 const r={...rejected.rejected_observation};need(r.rejection==="private_contract_unproved","SH rejected scope");delete r.rejection;r.stage_reports=r.stage_reports.map(x=>{const y={...x};delete y.paired_member_local_memory_diagnostic;return y});for(const k of keys)r[k]=prior.observed[k];need(eq(r,prior.observed),"corrected full replay counterfactual");
 return {gradient_retry_executed:false,unclosed_shell_patterns:2,allowlisted_failure_tokens:allow.length,unsafe_suffix_prefix_rejected:negative.length,owner_map_scope_corrected:true,sh_corrected_full_replay:true,sh_actual_rerun_admitted:false};
}
if(process.argv.length===12){const a=process.argv.slice(2),read=f=>readFileSync(f,'utf8'),json=f=>JSON.parse(read(f));console.log(JSON.stringify(audit(read(a[0]),json(a[1]).jobs,json(a[2]).artifacts,...a.slice(3,6).map(read),json(a[6]),json(a[7]),read(a[8]),read(a[9])),null,2));}
