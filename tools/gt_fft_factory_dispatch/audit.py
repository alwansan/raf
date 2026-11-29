"""Compose original nested factory with original managed float dispatch.
Only patch a disposable copy of the authored harness; prior CI stays unchanged.
"""
import argparse
import json
import re
import shutil
from pathlib import Path
from tools.gt_fft_original_dispatch import audit as prior
need=prior.need
sha=prior.sha
write=prior.write_json
PATCHES=[
  [
    "public bool padding_control_executed,output_format_exact;",
    "public bool padding_control_executed,output_format_exact;\n        public bool original_factory_returned,factory_original_getters_matched,factory_input_fields_unchanged;"
  ],
  [
    "public int started_cases,il_methods_scanned",
    "public bool factory_base_virtual_slot_verified;\n        public int started_cases,il_methods_scanned"
  ],
  [
    "            Need(SystemInfo.supportsAsyncGPUReadback);\n            foreach(var c in e.cases){",
    "            Need(SystemInfo.supportsAsyncGPUReadback);\n            r.failure_step=\"factory_bridge_plan\";\n            var bridge=new GTFFTFactoryBridge(root,asm,t,e.assembly_sha);\n            var virtualSlot=dispatch.GetBaseDefinition();\n            r.factory_base_virtual_slot_verified=dispatch.IsVirtual&&virtualSlot.IsVirtual&&virtualSlot.DeclaringType==t.BaseType&&virtualSlot.ReturnType==typeof(void)&&\n                virtualSlot.GetParameters().Select(p=>p.ParameterType).SequenceEqual(dispatch.GetParameters().Select(p=>p.ParameterType));\n            Need(r.factory_base_virtual_slot_verified);\n            foreach(var c in e.cases){"
  ],
  [
    "                r.failure_step=\"original_constructor\";r.started_cases++;Save(root,r);\n                // Only the exact original constructor, with bounded synthetic inputs.\n                object o=ctor.Invoke(new object[]{shader,c.resolution,c.third,c.fourth});",
    "                r.failure_step=\"original_factory\";r.started_cases++;Save(root,r);\n                object o=bridge.Create(shader,c.resolution,c.third,c.fourth,out bool gettersMatched,out bool fieldsUnchanged);"
  ],
  [
    "var v=new Case{resolution=c.resolution,third=c.third,fourth=c.fourth,",
    "var v=new Case{original_factory_returned=true,factory_original_getters_matched=gettersMatched,factory_input_fields_unchanged=fieldsUnchanged,resolution=c.resolution,third=c.third,fourth=c.fourth,"
  ],
  [
    "ExecuteOriginalPair(t,asm,o,dispatch,tableProducer,e,shader,v,r,root);",
    "ExecuteOriginalPair(t,asm,o,virtualSlot,tableProducer,e,shader,v,r,root);"
  ]
]

def patch(source):
    for old,new in PATCHES:
        need(source.count(old)==1,"dispatch_patch_anchor")
        source=source.replace(old,new,1)
    need("ctor.Invoke(new object[]{shader,c.resolution,c.third,c.fourth})" not in source,"direct_constructor_remaining")
    return source

def stage(dest,plan,dispatch_stage,run_id):
    p=json.loads(dispatch_stage.read_text())
    need(p["status"]=="STAGED_ORIGINAL_DISPATCH" and p["run_id"]==run_id and p["diagnostic_format"] in ("RGFloat","ARGBFloat"),"dispatch_stage")
    config=json.loads(plan.read_text())
    need(config["assembly_sha256"]==p["assembly_sha256"],"plan_assembly")
    keys=("factory_token","shader_token","settings_token","resolution_token","precision_token","force_owner_token","force_candidate_token","resolution_getter_token","precision_getter_token")
    need(all(type(config[k]) is int and config[k]>0 for k in keys),"plan_tokens")
    need(sha(dest/"original-constructor-private.json")==p["expected_sha256"],"expected_pin")
    target=dest/"factory-plan-private.json";shutil.copyfile(plan,target)
    script=dest/"Assets/Editor/GTFFTOriginalDispatch.cs"
    base=sha(script);script.write_text(patch(script.read_text()),encoding="utf-8")
    bridge=dest/"Assets/Editor/GTFFTFactoryBridge.cs"
    shutil.copyfile(Path(__file__).with_name("GTFFTFactoryBridge.cs"),bridge)
    return dict(status="STAGED_FACTORY_DISPATCH",run_id=run_id,prior_dispatch_stage=p,private_plan_sha256=sha(target),
                base_dispatch_harness_sha256=base,combined_dispatch_harness_sha256=sha(script),bridge_sha256=sha(bridge),
                fixture_without_original_object_constructors=True,original_scene_loaded=False,water_rendering_verified=False,android_device=False,production=False,XAPK=False)

def verify(dest,s,outcome,run_id):
    r=dict(status="INCONCLUSIVE",run_id=run_id,original_factory_dispatch_cases_verified=0,original_scene_loaded=False,water_rendering_verified=False,android_device=False,production=False,XAPK=False)
    try:
        need(s["status"]=="STAGED_FACTORY_DISPATCH" and s["run_id"]==run_id,"stage")
        need(sha(dest/"factory-plan-private.json")==s["private_plan_sha256"] and sha(dest/"Assets/Editor/GTFFTOriginalDispatch.cs")==s["combined_dispatch_harness_sha256"] and
             sha(dest/"Assets/Editor/GTFFTFactoryBridge.cs")==s["bridge_sha256"],"bridge_stage_changed")
        r["dispatch_result"]=j=prior.verify(dest,s["prior_dispatch_stage"],outcome,run_id)
        need(j["status"]=="OBSERVED_ORIGINAL_MANAGED_DISPATCH","original_dispatch_result")
        e=j["editor_receipt"]
        need(e["factory_base_virtual_slot_verified"],"virtual_slot")
        rows=e["cases"]
        need(len(rows)==5 and all(all(row[k] is True for k in ("original_factory_returned","factory_original_getters_matched","factory_input_fields_unchanged")) for row in rows),"factory_result_identity")
        r.update(status="OBSERVED_ORIGINAL_FACTORY_VIRTUAL_DISPATCH",original_factory_dispatch_cases_verified=5,
                 diagnostic_format=j["diagnostic_format"],verified_final_pixels=j["verified_final_pixels"],original_base_virtual_slot_verified=True,
                 original_factory_objects_used_for_gpu_dispatch=True,actual_half_storage_or_dispatch_verified=False,
                 original_scene_loaded=False,original_water_caller_executed=False,fixture_without_original_object_constructors=True)
    except Exception as ex:
        r["failure_type"]=type(ex).__name__
        if isinstance(ex,ValueError) and re.fullmatch(r"[a-z_]+",str(ex)):r["failure_reason"]=str(ex)
    return r

def main():
    p=argparse.ArgumentParser();p.add_argument("action",choices=("stage","verify"))
    for key in ("dest","plan","dispatch-stage","stage-report","out"):p.add_argument("--"+key,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--outcome",default="")
    a=p.parse_args()
    try:
        r=stage(a.dest,a.plan,a.dispatch_stage,a.run_id) if a.action=="stage" else verify(a.dest,json.loads(a.stage_report.read_text()),a.outcome,a.run_id)
    except Exception as ex:
        r=dict(status="INCONCLUSIVE",failure_type=type(ex).__name__)
        if isinstance(ex,ValueError) and re.fullmatch(r"[a-z_]+",str(ex)):r["failure_reason"]=str(ex)
    write(a.out,r);print("GT_FFT_FACTORY_DISPATCH_"+a.action.upper()+" "+json.dumps(r,sort_keys=True))
    return 0 if r["status"] in ("STAGED_FACTORY_DISPATCH","OBSERVED_ORIGINAL_FACTORY_VIRTUAL_DISPATCH") else 2
if __name__=="__main__":raise SystemExit(main())
