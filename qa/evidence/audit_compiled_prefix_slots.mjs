// Pending original/rebuilt operand slot receipt. Source-free synthetic checks against prior actual diagnostic only.
import {readFileSync} from 'node:fs';
function auditSlots(d,p){
 const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),rows=d.slots??[],scope=["whole_method_equivalence_verified","original_destination_script_identity_verified","original_runtime_binding_verified","production","device","XAPK"];
 function valid(items,original){
 if(items===null)return !original;
 if(!Array.isArray(items)||items.length!==4)return false;
 return items.every((s,i)=>{
 if(Object.keys(s).sort().join(",")!=="ArgRelation,ArgumentTypeExact,ExpectedTypeCategory,Kind,LiteralClass")return false;
 const {Kind:k,ArgRelation:a,LiteralClass:l,ExpectedTypeCategory:t,ArgumentTypeExact:e}=s;
 if(![k,a,l,t].every(Number.isSafeInteger)||typeof e!=="boolean")return false;
 if(i===0)return k===0&&a===1&&l===0&&t===0&&e===false;
 if(t<3||t>12||k<1||k>6)return false;
 if(original)return k===1&&a===1&&l===0&&e===true;
 if(k===1)return (a===1||a===2)&&l===0;
 if(k===6)return a===0&&l===0&&e===false;
 return a===0&&e===false&&(k===2||k===3?[1,2].includes(l):[1,2,3].includes(l));
 })&&(original||items.filter(s=>s.Kind===0||s.Kind===1).length===2&&items.filter(s=>s.Kind>=2).length===2);
 }
 const checks={
 scope:d.status==="OBSERVED_AUTHENTICATED_ORIGINAL_REBUILT_CONSTRUCTOR_PREFIX_SLOTS"&&d.authenticated_sites===2&&["same_run_loaded_assembly_pin_verified","prior_trial_reproduced","original_export_unchanged","trial_inputs_unchanged","prior_mismatch_reproduced"].every(k=>d[k]===true)&&scope.every(k=>d[k]===false)&&d.literal_compatibility_verified===false,
 prior:p.status==="OBSERVED_AUTHENTICATED_ORIGINAL_REBUILT_CONSTRUCTOR_PREFIX_DIAGNOSTIC"&&p.authenticated_sites===2&&p.same_run_loaded_assembly_pin_verified===true&&p.exact_prefix_and_base_call_sites===0&&d.exact_prefix_and_base_call_sites===0&&p.rows?.length===2&&p.diagnostics?.length===2&&eq(d.rows,p.rows)&&eq(d.diagnostics,p.diagnostics)&&p.diagnostics.every(x=>x.original.StrictDirectPrefix===true&&x.rebuilt.StrictDirectPrefix===false&&x.base_call_signature_exact===true&&eq(x.original.Categories,[0,4,0,0,0,0,0,0,0])&&eq(x.rebuilt.Categories,[0,2,0,0,2,0,0,0,0])),
 slots:rows.length===2&&rows.every(r=>Object.keys(r).sort().join(",")==="original,rebuilt"&&valid(r.original,true)&&valid(r.rebuilt,false)&&(r.rebuilt===null||eq(r.original.map(s=>s.ExpectedTypeCategory),r.rebuilt.map(s=>s.ExpectedTypeCategory)))),
 count:Number.isSafeInteger(d.classified_rebuilt_sites)&&d.classified_rebuilt_sites===rows.filter(r=>r.rebuilt!==null).length
 };
 const admitted=Object.values(checks).every(Boolean);return {checks,admitted,classifiedSites:admitted?d.classified_rebuilt_sites:null,classifiedOperands:admitted?rows.map(r=>r.rebuilt===null?null:r.rebuilt.slice(1).map((s,i)=>({argumentSlot:i+1,kind:s.Kind,relation:s.ArgRelation,literalClass:s.LiteralClass,expectedTypeCategory:s.ExpectedTypeCategory,argumentTypeExact:s.ArgumentTypeExact}))):null,literalCompatibilityAdmitted:false,wholeMethodAdmitted:false,runtimeAdmitted:false};
}
const paths=process.argv.slice(2);if(paths.length!==2)throw Error('Use slots.json prior-diagnostic.json');const r=auditSlots(...paths.map(p=>JSON.parse(readFileSync(p,'utf8'))));console.log(JSON.stringify(r,null,2));if(!r.admitted)process.exitCode=1;
