// Official aggregate and pinned source-text audit only; authenticate run/artifact metadata separately.
import {readFileSync} from "node:fs";
function audit(w,p,f,source){
 const ck=(x,m)=>{if(!x)throw Error(m)},eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),n=s=>s.replace(/\s/g,"");
 ck(w.status==="OBSERVED_COLOR_FIELD_WRITERS"&&w.phase==="complete"&&w.measurement_complete===true&&w.ordinal===4,"writer status");
 for(const k of ["XAPK","game_runtime","physical_phone","original_managed_execution_verified","original_payload_exported","original_runtime_numeric_value_verified","original_scene_repair_verified","white_mesh_repair_verified"])ck(w[k]===false,k);
 ck(f.status==="INCONCLUSIVE"&&f.failure_type==="FileNotFoundError"&&f.phase==="history","failure");
 ck(p.status==="OBSERVED_COLOR_PROVIDER_FORMULA"&&p.ordinal===4&&p.formula.exact_provider_and_argument_expression===true,"prior formula");
 const a=w.writer_provenance;ck(a.original_runtime_values_admitted===false&&a.total_direct_writer_sites===9&&a.exact_writer_expressions===7&&a.distinct_additional_fields===11&&a.distinct_call_declarations===7&&eq(a.constructor_constant_candidate_fields,[0,2]),"population");
 ck(eq(a.primary_fields.map(x=>[x.anonymous_field,x.field_type,x.writer_sites.length,x.exact_writer_expressions]),[[0,"color",4,3],[1,"float",1,1],[2,"float",4,3]]),"primary fields");
 for(const x of a.primary_fields){const old=p.formula.caller_field_provenance[x.anonymous_field];ck(x.writer_sites.length===old.store_sites&&x.writer_sites.filter(s=>s.constructor).length===old.constructor_stores&&x.writer_sites.filter(s=>s.named_lifecycle).length===old.named_lifecycle_stores&&x.writer_sites.filter(s=>s.bounded_expression_exact).length===x.exact_writer_expressions,"prior writer partition");ck(x.writer_sites.every(s=>s.bounded_expression_exact===(s.expression!==null)),"unexpanded boundary")}
 const [c,t,k]=a.primary_fields.map(x=>x.writer_sites);
 ck(eq(c[1].expression,["call",1,"color","UnityEngine.Color::get_black","direct",true,true,false])&&eq(c[3].expression,["call",2,"color","UnityEngine.Color::get_white","direct",true,true,false])&&c[3].constant_constructor_candidate===true&&c[2].expression===null,"color candidates");
 ck(eq(t[0].expression,["call",3,"curve","UnityEngine.AnimationCurve::Evaluate","virtual",true,false,true,["field",7,"other",["call",4,"other_system","other","virtual",false,false,false,["field",8,"other",["this"]],["field",9,"int",["this"]]]],["call",5,"math","UnityEngine.Mathf::Clamp01","direct",true,true,false,["field",10,"float",["this"]]]]),"curve expression and virtual boundary");
 ck(k[2].expression===null&&eq(k[1].expression,["f32","literal"])&&eq(k[3].expression,["f32","literal"])&&k[3].constant_constructor_candidate===true,"float candidates");
 ck(eq(a.additional_dependency_fields.map(x=>[x.anonymous_field,x.store_sites,x.metadata_serialization_candidate]),[[3,1,true],[4,1,true],[5,3,true],[6,1,true],[7,0,true],[8,1,true],[9,2,false],[10,2,false],[11,1,true],[12,1,true],[13,1,true]]),"additional field census");
 const time=a.additional_dependency_fields.find(x=>x.anonymous_field===10);ck(time.writer_expression_counts.api_time===1&&time.named_lifecycle_stores===2&&time.distinct_finite_literal_values===1,"time-related field");
 ck(n(source).includes('defcapture(raw):')&&n(source).includes('box["writer_rows"]=parse_rows((d/"events.tsv.color-writers.tsv").read_text())')&&n(source).includes('box["dependency_fields"]=fields.parse((d/"events.tsv.color-writer-fields.tsv").read_text())[1]')&&n(source).includes('box["writers"]=summarize(row,field_map,box["writer_rows"],box["dependency_fields"],expected)')&&n(source).includes("self.assertFalse(d.exists())"),"sidecar lifetime correction");
 return {classification:"STATIC_WRITER_EXPRESSION_RECOVERY_7_OF_9_NOT_RUNTIME_VALUES",directWriters:9,exactExpressions:7,unresolvedExpressions:2,additionalFields:11,constantConstructorCandidateFields:[0,2],runtimeValuesVerified:false};
}
const args=process.argv.slice(2);if(args.length!==4)throw Error("usage: node audit_wm01_color_writer_lifetime.mjs writers.json formula.json failure.json writer.py");
console.log(JSON.stringify(audit(...args.map((p,i)=>i<3?JSON.parse(readFileSync(p,"utf8")):readFileSync(p,"utf8"))),null,2));
