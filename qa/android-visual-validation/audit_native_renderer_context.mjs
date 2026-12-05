// Independent aggregate audit; no original source or frames accessed.
// Usage: node audit_native_renderer_context.mjs --self-test | actual.json
import {readFileSync} from 'node:fs';
function need(x,m){if(!x)throw new Error(m)}

function modePair(original,alternate){return ["untagged","forward_base","forward_base_spelling_variant","other_source_tag"].includes(original)&&alternate===(original==="forward_base"?"untagged":"forward_base")}

function audit(q){
 const uint=(x,max=4096)=>Number.isInteger(x)&&x>=0&&x<=max;
 const bool=x=>typeof x==="boolean";
 const hist=h=>h!==null&&typeof h==="object"&&["rgb","black","white","gray","chromatic","magenta"].every(k=>uint(h[k]))&&uint(h.nonfinite,16384)&&h.rgb===h.black+h.white+h.gray+h.chromatic&&h.magenta<=h.chromatic;
 const flags=["propertiesExact","selectorExact","geometryExact","restoreExact","baselineExact","completed","lightRestoreExact"];
 const fields=["lightRgbChanged","baselineRgbChanged","geometryPixels","coveredA","coveredB","outsideGeometry"];
 need(q.status==="OBSERVED_PRIORITY_NATIVE_RENDERER_CONTEXT"&&q.phase==="complete","status");
 need(modePair(q.original_pass_mode,q.alternate_pass_mode),"pass mode pair");
 need(["all_context_controls_exact","all_three_isolated_explicit_math_draw_witnesses_exact"].every(k=>bool(q[k])),"scope flags");
 for(const k of ["original_runtime_keyword_route_verified","original_scene_lighting_verified","actual_original_color_equivalence_verified","actual_android_rendering_verified","production","device","XAPK"])need(q[k]===false,"scope:"+k);
 need(Array.isArray(q.context_rows)&&q.context_rows.length<=3,"rows");
 const count={mesh_exact:0,shaders_exact:0,valid_contexts:0,chromatic_contexts:0,light_response_contexts:0,original_direct_isolation_exact:0,not_visited:0};
 const rows=[];
 for(const [i,r] of q.context_rows.entries()){
  need(r.witness===i&&bool(r.mesh_exact)&&bool(r.shaders_exact)&&Array.isArray(r.contexts)&&r.contexts.length<=4,"witness");
  count.mesh_exact+=+r.mesh_exact;count.shaders_exact+=+r.shaders_exact;count.not_visited+=4-r.contexts.length;
  for(const [j,v] of r.contexts.entries()){
   need(v.arm===Math.floor(j/2)&&v.context===j%2&&uint(v.frames,5)&&bool(v.valid)&&flags.every(k=>bool(v[k]))&&fields.every(k=>uint(v[k])),"case schema");
   need(v.a===null||hist(v.a),"hist A");need(v.b===null||hist(v.b),"hist B");
   if(v.baselineExact)need(v.baselineRgbChanged===0,"baseline contradiction");
   const valid=v.completed&&v.frames===5&&flags.filter(k=>k!=="baselineExact").every(k=>v[k])&&v.geometryPixels>0&&v.outsideGeometry===0&&hist(v.a)&&hist(v.b)&&v.a.magenta===0&&v.b.magenta===0&&v.a.nonfinite===0&&v.b.nonfinite===0&&v.coveredA<=v.a.rgb&&v.coveredB<=v.b.rgb;
   need(v.valid===valid,"producer valid flag");
   if(!valid)continue;
   need(v.coveredA===v.a.rgb&&v.coveredB===v.b.rgb&&Math.max(v.coveredA,v.coveredB)<=v.geometryPixels,"geometry containment contradiction");
   count.valid_contexts++;
   count.chromatic_contexts+=+(v.a.chromatic>0||v.b.chromatic>0);
   count.light_response_contexts+=+(v.lightRgbChanged>0);
   if(j===0)count.original_direct_isolation_exact+=+v.baselineExact;
   rows.push({witness:i,arm:v.arm,context:v.context,coveredA:v.coveredA,coveredB:v.coveredB,nearBlackA:v.a.black,nearBlackB:v.b.black,chromaticA:v.a.chromatic,chromaticB:v.b.chromatic,lightRgbChanged:v.lightRgbChanged,coveredLightRgbLower:Math.max(0,v.lightRgbChanged-(4096-v.geometryPixels)),baselineRgbChanged:v.baselineRgbChanged,baselineExact:v.baselineExact});
  }
 }
 count.not_visited+=4*(3-q.context_rows.length);
 need(q.context_counts&&Object.keys(q.context_counts).every(k=>Object.hasOwn(count,k))&&Object.keys(count).every(k=>(q.context_counts[k]??0)===count[k]),"count totals");
 const full=q.all_three_isolated_explicit_math_draw_witnesses_exact&&count.mesh_exact===3&&count.shaders_exact===3&&count.original_direct_isolation_exact===3&&count.valid_contexts===12;
 need(q.all_context_controls_exact===full,"full diagnostic gate");
 return {fullControlsAdmitted:full,chromaticResponseObserved:count.chromatic_contexts>0,lightResponseObserved:count.light_response_contexts>0,guaranteedCoveredLightResponseRows:rows.filter(r=>r.coveredLightRgbLower>0).length,counts:count,rows};
}

function fixture(){
 const h={rgb:100,black:100,white:0,gray:0,chromatic:0,magenta:0,nonfinite:0};
 return {status:"OBSERVED_PRIORITY_NATIVE_RENDERER_CONTEXT",phase:"complete",original_pass_mode:"untagged",alternate_pass_mode:"forward_base",all_context_controls_exact:true,all_three_isolated_explicit_math_draw_witnesses_exact:true,original_runtime_keyword_route_verified:false,original_scene_lighting_verified:false,actual_original_color_equivalence_verified:false,actual_android_rendering_verified:false,production:false,device:false,XAPK:false,context_counts:{mesh_exact:3,shaders_exact:3,valid_contexts:12,chromatic_contexts:0,light_response_contexts:0,original_direct_isolation_exact:3,not_visited:0},context_rows:Array.from({length:3},(_,i)=>({witness:i,mesh_exact:true,shaders_exact:true,contexts:Array.from({length:4},(_,j)=>({arm:Math.floor(j/2),context:j%2,frames:5,valid:true,propertiesExact:true,selectorExact:true,geometryExact:true,restoreExact:true,baselineExact:true,completed:true,lightRestoreExact:true,lightRgbChanged:0,baselineRgbChanged:0,geometryPixels:100,coveredA:100,coveredB:100,outsideGeometry:0,a:{...h},b:{...h}}))}))};
}

function selfTest(){
 let tests=[];
 function run(name,mut,pred){const q=fixture();mut(q);try{const r=audit(q);tests.push({name,pass:pred(r)});}catch(e){tests.push({name,pass:false,error:e.message});}}
 function reject(name,mut){const q=fixture();mut(q);try{audit(q);tests.push({name,pass:false});}catch(e){tests.push({name,pass:true});}}
 const v=q=>q.context_rows[0].contexts[0];
 run("black only fully controlled",()=>{},r=>r.fullControlsAdmitted&&!r.chromaticResponseObserved&&!r.lightResponseObserved);
 run("chromatic but covered light change not localized",q=>{v(q).b.black=0;v(q).b.chromatic=100;v(q).lightRgbChanged=100;q.context_counts.chromatic_contexts=1;q.context_counts.light_response_contexts=1;},r=>r.chromaticResponseObserved&&r.lightResponseObserved&&r.guaranteedCoveredLightResponseRows===0);
 run("guaranteed covered light change",q=>{v(q).geometryPixels=4096;v(q).lightRgbChanged=100;q.context_counts.light_response_contexts=1;},r=>r.guaranteedCoveredLightResponseRows===1);
 run("valid zero coverage",q=>{v(q).a.rgb=v(q).a.black=v(q).coveredA=0;v(q).b.rgb=v(q).b.black=v(q).coveredB=0;},r=>r.fullControlsAdmitted&&!r.chromaticResponseObserved);
 run("incomplete rows retained",q=>{q.context_rows.pop();q.context_counts.mesh_exact=2;q.context_counts.shaders_exact=2;q.context_counts.valid_contexts=8;q.context_counts.original_direct_isolation_exact=2;q.context_counts.not_visited=4;q.all_context_controls_exact=false;},r=>!r.fullControlsAdmitted&&r.counts.not_visited===4);
 run("baseline alpha-only difference permitted",q=>{v(q).baselineExact=false;q.context_counts.original_direct_isolation_exact=2;q.all_context_controls_exact=false;},r=>!r.fullControlsAdmitted);
 reject("false full flag",q=>{q.all_context_controls_exact=false});
 reject("false original scene claim",q=>{q.original_scene_lighting_verified=true});
 reject("coverage outside geometry concealed",q=>{v(q).coveredA=99});
 reject("coverage exceeds geometry",q=>{v(q).geometryPixels=99});
 reject("histogram arithmetic",q=>{v(q).a.black=99});
 reject("nonfinite accepted",q=>{v(q).a.nonfinite=1});
 reject("baseline flag contradiction",q=>{v(q).baselineRgbChanged=1});
 reject("duplicate or reordered case",q=>{q.context_rows[0].contexts[1].context=0});
 reject("count inflation",q=>{q.context_counts.light_response_contexts=1});
 reject("outside geometry accepted",q=>{v(q).outsideGeometry=1});
 reject("rollback false",q=>{v(q).restoreExact=false});
 run("canonical source tag",q=>{q.original_pass_mode="forward_base";q.alternate_pass_mode="untagged";},r=>r.fullControlsAdmitted);
 run("literal spelling variant",q=>{q.original_pass_mode="forward_base_spelling_variant";},r=>r.fullControlsAdmitted);
 run("other literal source tag",q=>{q.original_pass_mode="other_source_tag";},r=>r.fullControlsAdmitted);
 reject("wrong canonical alternate",q=>{q.original_pass_mode="forward_base";});
 reject("wrong other alternate",q=>{q.original_pass_mode="other_source_tag";q.alternate_pass_mode="untagged";});
 reject("unknown source tag class",q=>{q.original_pass_mode="unknown";});
 reject("missing alternate mode",q=>{delete q.alternate_pass_mode;});
 reject("wrong spelling alternate",q=>{q.original_pass_mode="forward_base_spelling_variant";q.alternate_pass_mode="untagged";});
 return tests;
}
const arg=process.argv[2];
if(arg==='--self-test'){const t=selfTest();console.log(JSON.stringify(t,null,2));if(t.some(x=>!x.pass))process.exitCode=2;}else{try{console.log(JSON.stringify(audit(JSON.parse(readFileSync(arg,'utf8'))),null,2));}catch(e){console.error(e.message);process.exitCode=2;}}
