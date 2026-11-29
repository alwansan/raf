"""Unity native Vulkan plugin test of exact previously verified GLSL Half modules."""
import argparse
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path
from tools.gt_fft_glsl_numeric import audit as prev

need=prev.need
digest=prev.digest
g=prev.g
n=prev.n
t=prev.t
typed=prev.typed
PIN="b6f518a38ef91cc528fba099f93f40b967574329"
RECEIPT=Path("clients/GT/sessions/20261129-fft-original-dispatch/glsl-numeric-actual-46199728057.json")
def load_pin():
    raw=RECEIPT.read_bytes()
    need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==PIN,"numeric_receipt_pin")
    j=json.loads(raw)
    need(j["run"]==46199728057 and j["conclusion"]=="success" and j["receipt"]["exact_cases"]==8,"numeric_receipt")
    return j["receipt"]
def barrier_layer(source):
    patches = (
        ("struct Device {", "// Observe only exact command-buffer-local barriers for color mip0/layer0.\n// Fail closed if recording state is unknown; never assume global queue order.\nstruct BarrierEvidence {\n    VkImageLayout oldLayout{},newLayout{};\n    VkPipelineStageFlags dstStage{};\n    VkAccessFlags dstAccess{};\n    bool covers=false;\n    uint32_t srcFamily=0,dstFamily=0;\n};\nbool covers_color0(const VkImageSubresourceRange& r){\n    return (r.aspectMask&VK_IMAGE_ASPECT_COLOR_BIT)&&r.baseMipLevel==0&&r.levelCount!=0&&r.baseArrayLayer==0&&r.layerCount!=0;\n}\nbool barrier_matches(const BarrierEvidence& e,VkImageLayout layout,VkAccessFlags access){\n    return e.covers&&e.oldLayout!=VK_IMAGE_LAYOUT_UNDEFINED&&e.newLayout==layout&&\n        (e.dstStage&(VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT|VK_PIPELINE_STAGE_ALL_COMMANDS_BIT))&&\n        (e.dstAccess&access)==access&&e.srcFamily==e.dstFamily;\n}\n\nstruct Device {"),
        ("    std::unordered_map<VkCommandBuffer,VkPipeline> bound;", "    std::unordered_map<VkCommandBuffer,VkPipeline> bound;\n    std::unordered_map<VkCommandBuffer,std::unordered_map<VkImage,BarrierEvidence>> barriers;"),
        ('"vkCmdBindPipeline","vkCmdDispatch"};', '"vkCmdBindPipeline","vkCmdDispatch","vkCmdPipelineBarrier"};'),
        ("d->bound.erase(c);}", "d->bound.erase(c);d->barriers.erase(c);}"),
        ("for(uint32_t j=0;j<n;j++)d->bound.erase(c[j]);", "for(uint32_t j=0;j<n;j++){d->bound.erase(c[j]);d->barriers.erase(c[j]);}"),
        ("VKAPI_ATTR void VKAPI_CALL bind_pipeline(", "VKAPI_ATTR void VKAPI_CALL pipeline_barrier(VkCommandBuffer c,VkPipelineStageFlags src,VkPipelineStageFlags dst,VkDependencyFlags flags,\n    uint32_t memCount,const VkMemoryBarrier* mem,uint32_t bufferCount,const VkBufferMemoryBarrier* buffers,\n    uint32_t imageCount,const VkImageMemoryBarrier* images){\n    auto d=dev(c);if(!d)return;\n    downstream<PFN_vkCmdPipelineBarrier>(d,\"vkCmdPipelineBarrier\")(c,src,dst,flags,memCount,mem,bufferCount,buffers,imageCount,images);\n    if(!images||imageCount==0)return;\n    std::lock_guard<std::mutex> lock(mu);\n    auto it=d->barriers.find(c);\n    if(it==d->barriers.end()){\n        if(d->barriers.size()>=4096)return;\n        it=d->barriers.emplace(c,std::unordered_map<VkImage,BarrierEvidence>{}).first;\n    }\n    for(uint32_t j=0;j<imageCount;j++){\n        const auto& b=images[j];if(!b.image||!covers_color0(b.subresourceRange))continue;\n        if(it->second.size()>=4096&&!it->second.count(b.image))continue;\n        it->second[b.image]={b.oldLayout,b.newLayout,dst,b.dstAccessMask,true,b.srcQueueFamilyIndex,b.dstQueueFamilyIndex};\n    }\n}\nVKAPI_ATTR void VKAPI_CALL bind_pipeline("),
        ('    HOOK("vkCmdDispatch",dispatch);', '    HOOK("vkCmdDispatch",dispatch);\n    HOOK("vkCmdPipelineBarrier",pipeline_barrier);'),
    )
    for old,new in patches:
        need(source.count(old)==1,"barrier_observer_anchor")
        source=source.replace(old,new,1)
    return source+"\nextern \"C\" __attribute__((visibility(\"default\"))) int GTFFTBarrierEvidence(VkCommandBuffer cmd,VkImage image,int* values,int count){\n    if(!cmd||!image||!values||count!=8)return 0;\n    auto d=dev(cmd);if(!d)return 0;\n    std::lock_guard<std::mutex> lock(mu);\n    auto c=d->barriers.find(cmd);if(c==d->barriers.end())return 0;\n    auto i=c->second.find(image);if(i==c->second.end())return 0;\n    const auto& b=i->second;\n    const int out[]={1,int(b.oldLayout),int(b.newLayout),int(b.dstStage),int(b.dstAccess),b.covers?1:0,b.srcFamily==b.dstFamily?1:0,\n        barrier_matches(b,b.newLayout,b.dstAccess)?1:0};\n    std::memcpy(values,out,sizeof(out));return 1;\n}\nextern \"C\" __attribute__((visibility(\"default\"))) int GTFFTBarrierSelfTest(){\n    VkImageSubresourceRange range{VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};\n    if(!covers_color0(range))return 1;\n    range.baseMipLevel=1;if(covers_color0(range))return 2;\n    BarrierEvidence e{VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_ACCESS_SHADER_READ_BIT,true,VK_QUEUE_FAMILY_IGNORED,VK_QUEUE_FAMILY_IGNORED};\n    if(!barrier_matches(e,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_SHADER_READ_BIT))return 3;\n    if(barrier_matches(e,VK_IMAGE_LAYOUT_GENERAL,VK_ACCESS_SHADER_READ_BIT))return 4;\n    if(barrier_matches(e,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,VK_ACCESS_SHADER_WRITE_BIT))return 5;\n    e.oldLayout=VK_IMAGE_LAYOUT_UNDEFINED;if(barrier_matches(e,e.newLayout,e.dstAccess))return 6;\n    e.oldLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;e.dstStage=VK_PIPELINE_STAGE_TRANSFER_BIT;if(barrier_matches(e,e.newLayout,e.dstAccess))return 7;\n    e.dstStage=VK_PIPELINE_STAGE_ALL_COMMANDS_BIT;e.dstFamily=1;if(barrier_matches(e,e.newLayout,e.dstAccess))return 8;\n    return 0;\n}\n"

def layer(source):
    # Reuse proven observation-only loader chaining. No capture marker or
    # shader modification; add only enabled-feature evidence per VkDevice.
    old="VkResult result=next(gpu,c,a,out);\n    if(result==VK_SUCCESS){"
    new="""bool enabled=c->pEnabledFeatures&&c->pEnabledFeatures->shaderStorageImageExtendedFormats;
    for(auto p=reinterpret_cast<const VkBaseInStructure*>(c->pNext);p;p=p->pNext)
        if(p->sType==VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2)
            enabled=reinterpret_cast<const VkPhysicalDeviceFeatures2*>(p)->features.shaderStorageImageExtendedFormats;
    VkResult result=next(gpu,c,a,out);
    if(result==VK_SUCCESS){
        const char* dir=std::getenv("GT_FFT_FEATURE_DIR");
        if(dir){
            const char flag=enabled?'1':'0';
            exclusive_write(std::string(dir)+"/device-"+std::to_string(reinterpret_cast<uintptr_t>(*out)),&flag,1);
        }"""
    need(source.count(old)==1 and "half_patch" not in source and "replacement_for" not in source,"observation_layer_anchor")
    return barrier_layer("#include <cstdint>\n"+source.replace(old,new,1))
def stage(src,managed,project,private,fmt,run_id,plugin):
    import UnityPy
    from scripts.probe_original_compute_containers import scan_blob
    from scripts.probe_fft_variant_table import correlate_original_variant_bytecode, EXPECTED_FFT_WORKGROUP_X_BY_COMPILED_SLOT
    from scripts.probe_original_fft_resource_bindings import resource_rows
    hist=prev.historical(fmt);prior=load_pin()
    need(not project.exists() and not private.exists() and plugin.is_file(),"fresh_stage")
    private.mkdir(mode=0o700);(private/"features").mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(prefix="gt-native-half-") as folder:
        root=Path(folder);p=root/"private"
        t.stage(src,managed,root/"unused",p,run_id)
        table=typed.pack_table((p/"table-half.f32").read_bytes(),True)
        need(digest(table)==prev.TABLE_SHA==prior["table_half_raw_sha256"],"table_pin")
        (private/"table.raw").write_bytes(table)
        owner=src/g.OWNER;need(g.file_sha(owner)==g.OWNER_SHA,"owner_pin")
        obj=UnityPy.load(str(owner)).file.objects[g.PATH_ID];raw=obj.get_raw_data()
        need(obj.type.name=="ComputeShader" and digest(raw)==g.ORIGINAL_OBJECT_SHA256==prior["source_object_sha256"],"object_pin")
        tree=obj.read_typetree();scanned=scan_blob(raw)["valid_dxbc_containers"];groups=EXPECTED_FFT_WORKGROUP_X_BY_COMPILED_SLOT
        need(len(scanned)==20 and len(resource_rows(tree))==20 and correlate_original_variant_bytecode(tree,scanned,groups)["authentic_compiled_variants_verified_in_original_order"]==20,"serialized_order")
        modules=[]
        for slot in prev.SLOTS:
            rec=scanned[slot];blob=raw[rec["offset_in_original_object"]:rec["offset_in_original_object"]+rec["bytes"]]
            pin=next(x for x in prior["modules"] if x["slot"]==slot)
            need(digest(blob)==rec["binary_sha256"]==pin["dxbc_sha256"] and groups[slot]==512,"dxbc_pin")
            dx=root/f"{slot}.dxbc";native=root/f"{slot}.spv";dx.write_bytes(blob)
            g.run_private(["vkd3d-compiler","-x","dxbc-tpf","-b","spirv-binary","-o",str(native),str(dx)],"vkd3d")
            g.run_private(["spirv-val","--target-env","vulkan1.1",str(native)],"native_validator")
            data=native.read_bytes();images,_=g.profile(data,512);prev.binding_contract(images,0)
            need(digest(data)==pin["native_sha256"],"native_pin")
            source=g.run_private(["spirv-cross",str(native),"--vulkan-semantics","--version","450"],"spirv_cross")
            need(digest(source)==pin["glsl_sha256"],"glsl_pin")
            out=root/f"{slot}-{fmt}.spv";compiled=prev.compile_candidate(source,fmt,out,images)
            need(compiled==pin["formats"][fmt],"exact_previous_compiler_output")
            shutil.copyfile(out,private/f"module-{slot}.spv")
            modules.append(dict(slot=slot,sha256=compiled["module_sha256"]))
    commitments=hist["oracle_commitments"];cases=[]
    for mode in ("signed","zero"):
        source=n.input_bytes(mode);need(digest(source)==commitments[f"source-{mode}.rgba32f"],"input_pin");(private/f"source-{mode}.raw").write_bytes(source)
    for first in (6,16):
        for mode in ("signed","zero"):
            cases.append(dict(first=first,mode=mode,input_sha256=commitments[f"source-{mode}.rgba32f"],p0_sha256=commitments[f"cpu-{first}-{mode}-p0.raw"],p1_sha256=commitments[f"cpu-{first}-{mode}-p1.raw"]))
    cfg=dict(run_id=run_id,format=fmt,lanes=prev.FORMATS[fmt][1],table_sha256=prev.TABLE_SHA,modules=modules,cases=cases)
    (private/"config.json").write_text(json.dumps(cfg,sort_keys=True))
    (project/"Assets/Editor").mkdir(parents=True);(project/"Assets/Plugins/x86_64").mkdir(parents=True)
    (project/"Packages").mkdir();(project/"ProjectSettings").mkdir()
    (project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    shutil.copyfile(Path(__file__).with_name("GTNativeHalf.cs"),project/"Assets/Editor/GTNativeHalf.cs")
    shutil.copyfile(plugin,project/"Assets/Plugins/x86_64/libGTFFTNative.so")
    return dict(status="STAGED_UNITY_NATIVE_HALF",run_id=run_id,format=fmt,config_sha256=g.file_sha(private/"config.json"),plugin_sha256=g.file_sha(plugin),modules=modules,table_sha256=prev.TABLE_SHA,prior_numeric_receipt_pin=PIN,original_shader_modules_unchanged=True,unity_owned_image_dispatch_verified=False,production=False,android_device=False,XAPK=False)
def verify(project,private,s,outcome,run_id):
    r=dict(status="INCONCLUSIVE",run_id=run_id,format=s.get("format",""),editor_outcome=outcome,verified_passes=0,verified_pixels=0,unity_owned_image_dispatch_verified=False,original_managed_half_dispatch_verified=False,water_rendering_verified=False,production=False,android_device=False,XAPK=False)
    try:
        need(s["status"]=="STAGED_UNITY_NATIVE_HALF" and s["run_id"]==run_id,"stage")
        need(g.file_sha(private/"config.json")==s["config_sha256"] and g.file_sha(project/"Assets/Plugins/x86_64/libGTFFTNative.so")==s["plugin_sha256"],"stage_changed")
        cfg=json.loads((private/"config.json").read_text());fmt=cfg["format"]
        for m in cfg["modules"]:need(g.file_sha(private/f"module-{m['slot']}.spv")==m["sha256"],"module_changed")
        r["native_editor_exit"]=int((private/"editor-exit-code").read_text())
        r["native_run_marker_matched"]=(private/"editor-run-marker").read_text().strip()==run_id
        j=json.loads((private/"editor-receipt.json").read_text());r["editor_receipt"]=j
        need(j["run_id"]==run_id and j["format"]==fmt and j["vulkan"] and j["plugin_event_available"],"editor_identity")
        rows=j["rows"];need(len(rows)<=4,"row_population")
        result=[]
        for row,case in zip(rows,cfg["cases"]):
            need(row["first"]==case["first"] and row["mode"]==case["mode"],"case_identity")
            if not all(row[k] for k in ("source_exact","table_exact","source_renderbuffer_copy_exact","table_renderbuffer_copy_exact","sentinel0_exact","sentinel1_exact","formats_exact")):break
            for p in (0,1):
                raw=private/f"{case['first']}-{case['mode']}-p{p}.raw"
                if not raw.is_file():break
                b=raw.read_bytes();profile=typed.profile(b,fmt)
                obs=row[f"p{p}_observations"];need(len(obs)==9,"observation_population")
                for role in range(3):
                    rb=next(x for x in obs if x["role"]==role and x["phase"]==1)
                    barrier=next(x for x in obs if x["role"]==role and x["phase"]==2)
                    need(rb["accessed"]==barrier["accessed"]==1 and rb["mismatch"]==barrier["mismatch"]==0 and barrier["route"]==2 and barrier["layout"] in (0,1 if role==2 else 5),"renderbuffer_access")
                    need(all(rb[k]==barrier[k] for k in ("format","usage","aspect","width","height","depth","type","samples","layers","mips","image_present")),"native_metadata_identity")
                evidence=row[f"p{p}_barriers"];need(len(evidence)==3,"barrier_population")
                for role,b in enumerate(evidence):
                    need(b["role"]==role and b["found"]==b["covers_color0"]==b["same_family"]==b["observer_valid"]==b["verified"]==1 and
                         b["old_layout"]!=0 and b["new_layout"]==(1 if role==2 else 5) and
                         b["dst_stage"]&(0x800|0x10000) and b["dst_access"]&(0x40 if role==2 else 0x20),"same_command_buffer_barrier_evidence")
                exact=row[f"p{p}_status"]==2 and digest(b)==row[f"p{p}_sha256"]==case[f"p{p}_sha256"] and profile["written_pixels"]==n.COUNT and profile["nonfinite_lanes"]==0
                result.append(dict(first=case["first"],mode=case["mode"],pass_index=p,sha256=digest(b),exact=exact,**profile))
                r["verified_passes"]+=int(exact);r["verified_pixels"]+=n.COUNT*int(exact)
            if not(row["input_unchanged"] and row["table_unchanged"]):break
        r["passes"]=result
        need(j["status"]=="PASS" and j["source_modules_unchanged"] and len(rows)==4 and r["verified_passes"]==8 and all(x["input_unchanged"] and x["table_unchanged"] for x in rows),"numeric_or_native_gate")
        need(rows[0]["p1_sha256"]!=rows[2]["p1_sha256"],"bank_control")
        need(outcome=="success" and r["native_editor_exit"]==0 and r["native_run_marker_matched"],"native_editor_boundary")
        r.update(status="OBSERVED_UNITY_NATIVE_HALF_TWO_PASS",unity_owned_image_dispatch_verified=True,actual_device_extended_storage_enabled=True,source_compiled_modules_executed_without_rewrite=True,bank_control=True,renderbuffer_access_verified=True,source_and_table_copied_without_conversion=True,independent_same_command_buffer_layout_barriers_verified=True)
    except Exception as ex:
        r["failure_type"]=type(ex).__name__
        if isinstance(ex,ValueError) and re.fullmatch(r"[a-z_]+",str(ex)):r["failure_reason"]=str(ex)
    return r
def main():
    p=argparse.ArgumentParser();p.add_argument("action",choices=("layer","stage","verify"))
    for key in ("source","managed","project","private","plugin","stage","out"):p.add_argument("--"+key,type=Path)
    p.add_argument("--format",choices=("RGHalf","ARGBHalf"));p.add_argument("--run-id",default="");p.add_argument("--outcome",default="")
    a=p.parse_args()
    if a.action=="layer":
        a.out.write_text(layer(a.source.read_text()));return 0
    try:r=stage(a.source,a.managed,a.project,a.private,a.format,a.run_id,a.plugin) if a.action=="stage" else verify(a.project,a.private,json.loads(a.stage.read_text()),a.outcome,a.run_id)
    except Exception as ex:
        r=dict(status="INCONCLUSIVE",run_id=a.run_id,format=a.format,failure_type=type(ex).__name__)
        if isinstance(ex,ValueError) and re.fullmatch(r"[a-z_]+",str(ex)):r["failure_reason"]=str(ex)
    a.out.write_text(json.dumps(r,sort_keys=True)+"\n");print("GT_FFT_UNITY_NATIVE_HALF_"+a.action.upper()+" "+json.dumps(r,sort_keys=True))
    return 0 if r["status"] in ("STAGED_UNITY_NATIVE_HALF","OBSERVED_UNITY_NATIVE_HALF_TWO_PASS") else 2
if __name__=="__main__":raise SystemExit(main())
