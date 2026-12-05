// Count-only independent audit of 18 renderer contexts. Not original frame proof.
import {readFileSync} from 'node:fs';
function need(x,m){if(!x)throw Error(m)}

function fullAudit(q,prior){
 const uint=(x,max=4096)=>Number.isInteger(x)&&x>=0&&x<=max;
 const boolean=x=>typeof x==="boolean";
 const hist=x=>!!x&&["rgb","black","white","gray","chromatic","magenta"].every(k=>uint(x[k]))&&uint(x.nonfinite,16384)&&x.rgb===x.black+x.white+x.gray+x.chromatic&&x.magenta===0&&x.nonfinite===0;
 const flags=["propertiesExact","selectorExact","geometryExact","restoreExact","completed","lightRestoreExact"];
 const diffs=["isolatedRgbChangedA","isolatedRgbChangedB","isolatedRgbaChangedA","isolatedRgbaChangedB"];
 const fields=["lightRgbChanged","baselineRgbChanged","geometryPixels","coveredA","coveredB","outsideGeometry"];
 const count={visited:0,valid:0,not_visited:0,chromatic:0,light_response:0,direct_baseline_exact:0,exact_rgba_both_lights:0,alpha_only_difference:0,rgb_difference:0,unproved:0};
 const iso={mesh_exact:0,shaders_exact:0,valid_contexts:0,chromatic_contexts:0,light_response_contexts:0,original_direct_isolation_exact:0,not_visited:0};
 const partition=(reported,calc)=>!!reported&&Object.keys(reported).every(k=>Object.hasOwn(calc,k))&&Object.keys(calc).every(k=>(reported[k]??0)===calc[k]);
 need(q.status==="OBSERVED_PRIORITY_NATIVE_RENDERER_CONTEXT"&&q.phase==="complete","status");
 need(q.original_pass_mode==="forward_base_spelling_variant"&&q.alternate_pass_mode==="forward_base","tag scope");
 need(Array.isArray(q.context_rows)&&q.context_rows.length<=3,"row scope");
 for(const k of ["original_runtime_keyword_route_verified","original_scene_lighting_verified","actual_original_color_equivalence_verified","actual_android_rendering_verified","production","device","XAPK"])need(q[k]===false,"scope "+k);
 need(boolean(q.all_context_controls_exact)&&boolean(q.full_wrapper_comparison_complete)&&boolean(q.all_three_isolated_explicit_math_draw_witnesses_exact),"gate flags");
 if(prior){
   need(prior.all_context_controls_exact===true&&prior.context_rows.length===3&&prior.original_pass_mode===q.original_pass_mode&&prior.alternate_pass_mode===q.alternate_pass_mode,"prior scope");
 }
 let replayed=0,rows=[];
 for(const [i,r] of q.context_rows.entries()){
   need(r.witness===i&&boolean(r.mesh_exact)&&boolean(r.shaders_exact)&&Array.isArray(r.contexts)&&r.contexts.length<=6,"witness");
   iso.mesh_exact+=+r.mesh_exact;iso.shaders_exact+=+r.shaders_exact;
   iso.not_visited+=Math.max(0,4-r.contexts.length);count.not_visited+=2-Math.max(0,r.contexts.length-4);
   const validFlags=[];
   for(const [j,v] of r.contexts.entries()){
     need(v.arm===Math.floor(j/2)&&v.context===j%2&&uint(v.frames,5)&&boolean(v.valid)&&boolean(v.baselineExact)&&boolean(v.isolatedComparisonObserved)&&flags.every(k=>boolean(v[k]))&&fields.every(k=>uint(v[k])),"case");
     if(v.baselineExact)need(v.baselineRgbChanged===0,"baseline contradiction");
     const valid=!!(v.completed&&v.frames===5&&flags.every(k=>v[k])&&v.geometryPixels>0&&v.outsideGeometry===0&&hist(v.a)&&hist(v.b)&&v.coveredA<=v.a.rgb&&v.coveredB<=v.b.rgb);
     need(v.valid===valid,"valid flag");
     if(valid)need(v.coveredA===v.a.rgb&&v.coveredB===v.b.rgb&&Math.max(v.coveredA,v.coveredB)<=v.geometryPixels,"geometry containment");
     validFlags.push(valid);
     if(j<4){
       need(!v.isolatedComparisonObserved,"unexpected isolated comparison");
       if(prior){const old=prior.context_rows[i].contexts[j];need(!!old,"prior row");if(Object.keys(old).every(k=>JSON.stringify(old[k])===JSON.stringify(v[k])))replayed++}
       if(valid){iso.valid_contexts++;iso.chromatic_contexts+=+(v.a.chromatic>0||v.b.chromatic>0);iso.light_response_contexts+=+(v.lightRgbChanged>0);if(j===0)iso.original_direct_isolation_exact+=+v.baselineExact}
       continue;
     }
     need(diffs.every(k=>uint(v[k]))&&v.isolatedRgbChangedA<=v.isolatedRgbaChangedA&&v.isolatedRgbChangedB<=v.isolatedRgbaChangedB,"delta bounds");
     const comparison=!(valid&&validFlags[v.context]&&v.isolatedComparisonObserved)?"unproved":diffs.every(k=>v[k]===0)?"exact_rgba_both_lights":v.isolatedRgbChangedA||v.isolatedRgbChangedB?"rgb_difference":"alpha_only_difference";
     need(v.full_wrapper_comparison===comparison,"comparison class");
     count.visited++;count.valid+=+valid;count[comparison]++;
     if(valid){count.chromatic+=+(v.a.chromatic>0||v.b.chromatic>0);count.light_response+=+(v.lightRgbChanged>0);if(v.context===0)count.direct_baseline_exact+=+v.baselineExact}
     rows.push({witness:i,context:v.context,comparison,valid,chromaA:valid?v.a.chromatic:null,chromaB:valid?v.b.chromatic:null,rgbaDeltaA:v.isolatedRgbaChangedA,rgbaDeltaB:v.isolatedRgbaChangedB,rgbDeltaA:v.isolatedRgbChangedA,rgbDeltaB:v.isolatedRgbChangedB});
   }
 }
 iso.not_visited+=4*(3-q.context_rows.length);count.not_visited+=2*(3-q.context_rows.length);
 need(partition(q.context_counts,iso)&&partition(q.full_wrapper_counts,count),"aggregate counts");
 const base=q.all_three_isolated_explicit_math_draw_witnesses_exact&&iso.mesh_exact===3&&iso.shaders_exact===3&&iso.original_direct_isolation_exact===3&&iso.valid_contexts===12;
 const complete=base&&count.valid===6&&count.direct_baseline_exact===3&&count.unproved===0;
 need(q.all_context_controls_exact===base&&q.full_wrapper_comparison_complete===complete,"completion claim");
 return {isolatedControlsAdmitted:base,fullComparisonAdmitted:complete,fullWrapperAllComparedRgbaExact:complete&&count.exact_rgba_both_lights===6,fullWrapperColorObserved:count.chromatic>0,priorRowsExactlyReplayed:prior?replayed:null,isolatedCounts:iso,fullCounts:count,rows};
}

function fixture(){
 const h={rgb:100,black:100,white:0,gray:0,chromatic:0,magenta:0,nonfinite:0};
 return {status:"OBSERVED_PRIORITY_NATIVE_RENDERER_CONTEXT",phase:"complete",original_pass_mode:"forward_base_spelling_variant",alternate_pass_mode:"forward_base",all_context_controls_exact:true,all_three_isolated_explicit_math_draw_witnesses_exact:true,full_wrapper_comparison_complete:true,original_runtime_keyword_route_verified:false,original_scene_lighting_verified:false,actual_original_color_equivalence_verified:false,actual_android_rendering_verified:false,production:false,device:false,XAPK:false,context_counts:{mesh_exact:3,shaders_exact:3,valid_contexts:12,chromatic_contexts:0,light_response_contexts:0,original_direct_isolation_exact:3,not_visited:0},full_wrapper_counts:{visited:6,valid:6,not_visited:0,exact_rgba_both_lights:6,direct_baseline_exact:3,chromatic:0,light_response:0},context_rows:Array.from({length:3},(_,i)=>({witness:i,mesh_exact:true,shaders_exact:true,contexts:Array.from({length:6},(_,j)=>({arm:Math.floor(j/2),context:j%2,frames:5,valid:true,propertiesExact:true,selectorExact:true,geometryExact:true,restoreExact:true,baselineExact:true,completed:true,lightRestoreExact:true,lightRgbChanged:0,baselineRgbChanged:0,geometryPixels:100,coveredA:100,coveredB:100,outsideGeometry:0,a:{...h},b:{...h},isolatedComparisonObserved:j>=4,isolatedRgbChangedA:0,isolatedRgbChangedB:0,isolatedRgbaChangedA:0,isolatedRgbaChangedB:0,...(j>=4?{full_wrapper_comparison:"exact_rgba_both_lights"}:{})}))}))};
}

function selfTest(){
 let tests=[];const v=q=>q.context_rows[0].contexts[5];
 const run=(name,mut,pred)=>{let q=fixture();mut(q);try{tests.push({name,pass:pred(fullAudit(q))})}catch(e){tests.push({name,pass:false,error:e.message})}};
 const reject=(name,mut)=>{let q=fixture();mut(q);try{fullAudit(q);tests.push({name,pass:false})}catch{tests.push({name,pass:true})}};
 run("complete all equal",()=>{},r=>r.fullWrapperAllComparedRgbaExact&&!r.fullWrapperColorObserved);
 run("RGB difference is complete comparison not parity",q=>{v(q).isolatedRgbChangedB=v(q).isolatedRgbaChangedB=2;v(q).full_wrapper_comparison="rgb_difference";q.full_wrapper_counts.exact_rgba_both_lights=5;q.full_wrapper_counts.rgb_difference=1},r=>r.fullComparisonAdmitted&&!r.fullWrapperAllComparedRgbaExact);
 run("alpha only",q=>{v(q).isolatedRgbaChangedA=2;v(q).full_wrapper_comparison="alpha_only_difference";q.full_wrapper_counts.exact_rgba_both_lights=5;q.full_wrapper_counts.alpha_only_difference=1},r=>r.fullComparisonAdmitted&&!r.fullWrapperAllComparedRgbaExact);
 run("unproved comparison",q=>{v(q).isolatedComparisonObserved=false;v(q).full_wrapper_comparison="unproved";q.full_wrapper_counts.exact_rgba_both_lights=5;q.full_wrapper_counts.unproved=1;q.full_wrapper_comparison_complete=false},r=>!r.fullComparisonAdmitted&&r.fullCounts.valid===6);
 run("unvisited full case",q=>{q.context_rows[0].contexts.pop();q.full_wrapper_counts.visited=q.full_wrapper_counts.valid=q.full_wrapper_counts.exact_rgba_both_lights=5;q.full_wrapper_counts.not_visited=1;q.full_wrapper_comparison_complete=false},r=>!r.fullComparisonAdmitted&&r.fullCounts.not_visited===1);
 run("color in full wrapper not parity",q=>{v(q).a.black=0;v(q).a.chromatic=100;q.full_wrapper_counts.chromatic=1;v(q).isolatedRgbChangedA=v(q).isolatedRgbaChangedA=100;v(q).full_wrapper_comparison="rgb_difference";q.full_wrapper_counts.exact_rgba_both_lights=5;q.full_wrapper_counts.rgb_difference=1},r=>r.fullWrapperColorObserved&&!r.fullWrapperAllComparedRgbaExact);
 reject("RGB exceeds RGBA",q=>{v(q).isolatedRgbChangedA=1});
 reject("false classification",q=>{v(q).full_wrapper_comparison="alpha_only_difference"});
 reject("false completeness",q=>{q.full_wrapper_comparison_complete=false});
 reject("geometry drift",q=>{v(q).coveredA=99});
 reject("unsafe original game claim",q=>{q.original_scene_lighting_verified=true});
 reject("incorrect order",q=>{v(q).context=0});
 reject("unexpected isolated comparison",q=>{q.context_rows[0].contexts[0].isolatedComparisonObserved=true});
 reject("count inflation",q=>{q.full_wrapper_counts.valid=7});
 return tests;
}
const [arg,old]=process.argv.slice(2);if(arg==='--self-test'){const t=selfTest();console.log(JSON.stringify(t,null,2));if(t.some(x=>!x.pass))process.exitCode=2;}else{try{const q=JSON.parse(readFileSync(arg,'utf8'));const p=old?JSON.parse(readFileSync(old,'utf8')):null;console.log(JSON.stringify(fullAudit(q.observed??q,p?.observed??p),null,2));}catch(e){console.error(e.message);process.exitCode=2;}}
