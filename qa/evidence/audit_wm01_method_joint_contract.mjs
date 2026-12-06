// Static source-text contract only; not an executed shader or runtime admission.
import {readFileSync} from "node:fs";
function audit(p,v,mp,jp,jc){
 const ck=(b,m)=>{if(!b)throw Error(m)},norm=s=>s.replace(/\s/g,""),eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 ck(p.status==="OBSERVED_SCALAR_VALUE_PROVENANCE"&&p.actual_numeric_values_verified===false,"provenance");
 const methods=p.provenance.anonymous_rows.filter(x=>x.group==="fragment_only"&&eq(Object.keys(x.operand_kinds),["method_result"])).map(x=>x.ordinal);
 ck(eq(methods,[0,1,4,5,13,18,31,33]),"method membership");
 ck(v.status==="OBSERVED_VERTEX_LITERAL_REPLAY_ANDROID"&&v.literal_candidate_contrasts_admitted===true&&v.original_runtime_field_value_verified===false&&v.perturbation.rows.constructor_candidate.finite_nonblack===192&&v.perturbation.rows.other_literal_candidate.finite_nonblack===4,"vertex candidate boundary");
 ck(norm(mp).includes("METHODS=(0,1,4,5,13,18,31,33)")&&norm(mp).includes('x["group"]=1ifi==2else(2<<METHODS.index(i))ifiinMETHODSelse0')&&norm(mp).includes("MASKS=(0,1,511,*(1|(2<<i)foriinrange(8)),0,511)"),"method mask contract");
 const labels=["baseline","constructor_only","exact_literals_only","saved_rgba_only","exact_fragment_both","constructor_literals","constructor_saved_rgba","constructor_exact_both","fragment_only","constructor_synthetic_fragment","baseline_rollback","constructor_exact_repeat","constructor_synthetic_repeat"],masks=[0,33,64,128,192,97,161,225,30,63,0,225,63];
 ck(norm(jp).includes(`LABELS=(${labels.map(x=>JSON.stringify(x)).join(",")})`)&&norm(jc).includes(`PerturbLabels={${labels.map(x=>JSON.stringify(x)).join(",")}}`),"joint labels");
 ck(norm(jp).includes(`MASKS=(${masks.join(",")})`)&&norm(jc).includes(`PerturbMasks={${masks.join(",")}}`),"joint masks");
 ck(norm(jc).includes("if(i==2&&(mask&32)!=0)returnFromBits(p.constructor_bits)")&&norm(jc).includes('n.kind=="literal_f32"&&(mask&64)!=0')&&norm(jc).includes('n.kind=="saved_rgba_candidate"&&(mask&128)!=0'),"override bits");
 ck(norm(jp).includes('{"literal_f32":3,"saved_rgba_candidate":2}')&&norm(jc).includes('exact.Values.Count(x=>x.kind=="literal_f32")==3&&exact.Values.Count(x=>x.kind=="saved_rgba_candidate")==2'),"six candidates");
 ck(norm(jc).includes("return(mask&Group(q))==0?oldv[i]")&&norm(jc).includes("Need(check(row.mask))"),"baseline and readback");
 const arms=labels.map((label,i)=>({label,mask:masks[i],constructor:!!(masks[i]&32),exactLiterals:!!(masks[i]&64),savedRGBA:!!(masks[i]&128),syntheticFragment:!!(masks[i]&30)}));
 ck(arms.filter(x=>x.label==="constructor_exact_both"||x.label==="constructor_exact_repeat").every(x=>x.constructor&&x.exactLiterals&&x.savedRGBA&&!x.syntheticFragment),"source-only mask");
 return {classification:"PREPARED_CONTRACTS_NOT_RUNTIME_RESULTS",methodOrdinals:methods,methodMasks:[0,1,511,...methods.map((_,i)=>1|(2<<i)),0,511],jointArms:arms,originalSceneValueVerified:false};
}
const args=process.argv.slice(2);if(args.length!==5)throw Error("usage: node audit_wm01_method_joint_contract.mjs provenance.json vertex-literal.json method.py joint.py joint.cs");
console.log(JSON.stringify(audit(...args.map((p,i)=>i<2?JSON.parse(readFileSync(p,"utf8")):readFileSync(p,"utf8"))),null,2));
