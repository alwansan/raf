"""Scoped descriptor-coordinate calibration, same Standalone Vulkan compiler.
Authored sources only; project-local observations, not a global packing claim.
A projection must predict BOTH set and binding and match all independent
typed member offsets and sampled image/sampler pairs in both authored cases.
No raw metadata coordinates or original identifiers are published.
"""
import hashlib,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.gt_fire34_program_routes.audit import need
from tools.gt_skybox_binding_calibration.probe import CASES,MEMBERS,TEXTURES,shader,sampled_pairs
from tools.gt_skybox_actual_abi import metadata_bridge as bridge
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.w1_recover_depth_passes import stage_variants
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.gt_verify_921_shader_bundle import unity_vulkan_modules,spirv_execution_models
from scripts.t3_spirv_interface_name_drift import read_reflection

SAFE={"compiler_calibration_identity","compiler_calibration_coverage","compiler_calibration_no_complete_coordinate_view",
      "compiler_calibration_negative","compiler_calibration_ambiguous_coordinate","compiler_calibration_descriptor"}

# Predeclared finite bit-field projections, not a fitted per-resource rule.
# Binding width 8 or 16; set at disjoint higher offsets with width 2/4/8/16.
VIEWS=((0,0,0),)+tuple((b,s,w) for b in (8,16) for s in (8,12,16,20,24,28)
                      for w in (2,4,8,16) if s>=b and s+w<=32)
def coordinate(index,view):
    need(type(index) is int and 0<=index<1<<32 and view in VIEWS,"compiler_calibration_descriptor")
    b,s,w=view
    if b==0:return (0,index)
    return ((index>>s)&((1<<w)-1),index&((1<<b)-1))

def exact_coordinate(index,actual,views):
    need(bool(views) and all(v in VIEWS for v in views),"compiler_calibration_no_complete_coordinate_view")
    return all(coordinate(index,v)==actual for v in views)

def match(row,view):
    metadata,slots,pairs,stage=row
    def select(kind,index):
        if type(index) is not int or not 0<=index<1<<32:return []
        coord=coordinate(index,view)
        return [s for s in slots if s["kind"]==kind and (s["set"],s["binding"])==coord]
    members=set()
    for name,typ in MEMBERS[stage].items():
        hits=[]
        for owner,g in metadata["groups"].items():
            if name not in g["members"] or owner not in metadata["buffers"]:continue
            offset=g["members"][name]
            for slot in select("ubos",metadata["buffers"][owner]):
                for m in slot["members"]:
                    if m.get("offset")==offset and m.get("type")==typ and not m.get("array"):
                        hits.append((slot["set"],slot["binding"],offset))
        if len(hits)!=1 or hits[0] in members:return False
        members.add(hits[0])
    known=TEXTURES if stage=="fs" else {}
    found=set()
    for name,typ in known.items():
        pair=metadata["textures"].get(name)
        if pair is None:return False
        image=[s for s in select("separate_images",pair[0]) if s["type"]==typ and not s["array"]]
        sampler=[s for s in select("separate_samplers",pair[1]) if s["type"]=="sampler" and not s["array"]]
        if len(image)!=1 or len(sampler)!=1:return False
        i,j=image[0],sampler[0]
        key=((i["set"],i["binding"]),(j["set"],j["binding"]))
        if key in found:return False
        found.add(key)
    return found==pairs and len(found)==len(known)

def surviving(rows):
    need(rows and {r[3] for r in rows}=={"vs","fs"},"compiler_calibration_coverage")
    return tuple(v for v in VIEWS if all(match(r,v) for r in rows))

def inspect(path,case,decoder):
    import UnityPy
    ts=[o.read_typetree() for o in UnityPy.load(str(path)).objects if o.type.name=="Shader"]
    need(len(ts)==1,"compiler_calibration_identity")
    t=ts[0];parsed=t["m_ParsedForm"]
    need(parsed["m_Name"]=="Hidden/GTStageProbe/"+case and list(t["platforms"])==[18],"compiler_calibration_identity")
    [(platform,parts)]=list(decoded_platforms(t));need(platform==18,"compiler_calibration_identity")
    entries=records(parts);sub,=parsed["m_SubShaders"];p,=sub["m_Passes"]
    names=original_name_registry(p["m_NameIndices"])
    result=[];seen={}
    with TemporaryDirectory(prefix="gt-fire34-calibration-",dir=path.parent) as temp:
        temp=Path(temp)
        def decode(idx):
            if idx in seen:return seen[idx]
            need(type(idx) is int and 0<=idx<len(entries),"compiler_calibration_identity")
            models={}
            for i,raw in enumerate(unity_vulkan_modules(entries[idx][1])):
                if raw[:4]==b"LOMS":raw=subprocess.run([str(decoder)],input=raw,capture_output=True,timeout=15,check=True).stdout
                mm=spirv_execution_models(raw);need(len(mm)==1 and mm<={0,4},"compiler_calibration_identity")
                model=next(iter(mm));need(model not in models,"compiler_calibration_identity")
                spv=temp/f"{idx}-{i}.spv";spv.write_bytes(raw)
                subprocess.run(["spirv-val","--target-env","vulkan1.1",str(spv)],capture_output=True,timeout=15,check=True)
                models[model]=(bridge.reflected_slots(read_reflection(spv)),sampled_pairs(raw))
            seen[idx]=models;return models
        vertex=p["progVertex"];fragment=p["progFragment"]
        if not stage_variants(fragment):fragment=vertex
        for stage,table,model in (("vs",vertex,0),("fs",fragment,4)):
            rows=stage_variants(table);need(bool(rows),"compiler_calibration_coverage")
            for row in rows:
                need(all(not row[2].get(k,[]) for k in ("m_KeywordIndices","m_GlobalKeywordIndices","m_LocalKeywordIndices")),"compiler_calibration_identity")
                slots,pairs=decode(row[2]["m_BlobIndex"])[model]
                metadata=bridge.full_metadata(table,row,entries,names)
                result.append((metadata,slots,pairs,stage))
    return result

def verify(private,packet,editor,decoder,out):
    need([x["name"] for x in packet["calibrations"]]==[x["name"] for x in editor["calibrations"]]==list(CASES),"compiler_calibration_identity")
    rows=[];counts=[]
    for p,r in zip(packet["calibrations"],editor["calibrations"]):
        name=p["name"];src=private/(name+".shader");bundle=private/"bundles"/name/"probe"
        need(src.read_text()==shader(name) and hashlib.sha256(src.read_bytes()).hexdigest()==p["sha"]==r["sourceSha"]
             and r["built"] is True and r["errors"]==0 and 0<bundle.stat().st_size<=16*1024*1024
             and hashlib.sha256(bundle.read_bytes()).hexdigest()==r["bundleSha"],"compiler_calibration_identity")
        case=inspect(bundle,name,decoder)
        need({x[3] for x in case}=={"vs","fs"},"compiler_calibration_coverage")
        counts.append(len(case));rows.extend(case)
    views=surviving(rows)
    out.update(calibration_case_count=len(counts),calibration_stage_rows=sum(counts),
               calibration_numeric_members=sum(len(MEMBERS[x[3]]) for x in rows),
               calibration_sample_pairs=sum(len(TEXTURES) for x in rows if x[3]=="fs"),
               calibration_complete_coordinate_views=len(views),global_index_packing_rule_proven=False)
    # Independently used sample pairs are required; deleting one from a real
    # authored row must make every surviving projection fail.
    need(bool(views),"compiler_calibration_no_complete_coordinate_view")
    row=next(x for x in rows if x[3]=="fs" and x[2])
    altered=(row[0],row[1],set(list(row[2])[1:]),row[3])
    need(all(not match(altered,v) for v in views),"compiler_calibration_negative")
    out.update(calibration_actual_pair_negative_rejected=True,calibration_full_coordinates_observed=True)
    return views
