"""Verify the seven original landscape material joins, including same-named terrain shaders."""
import json
import sys
from pathlib import Path
from UnityPy.files import SerializedFile
from UnityPy.streams import EndianBinaryReader
from scripts.b05_verify_material_texenv_bindings import _trace_export, _trace_source, exported_texenvs, _slot
from scripts.t3_audit_exported_material_programs import _material_refs
from scripts.gt_install_original_particle108 import read_bounded, GUID

# owner, original Material, original Shader48, diffuse/normal arrays or grass alpha texture
ROWS=(
    ("sharedassets1.assets",13,718,950,951),
    ("sharedassets1.assets",14,724,952,953),
    ("sharedassets29.assets",2,576,590,591),
    ("sharedassets35.assets",3,939,1006,1007),
    ("resources.assets",87,854,251),
    ("resources.assets",88,854,375),
    ("resources.assets",89,854,337),
)


def need(condition,reason):
    if not condition: raise ValueError(reason)


def original(data):
    joins=[]
    for owner in sorted({r[0] for r in ROWS}):
        with (data/owner).open("rb") as stream:
            objects=SerializedFile(EndianBinaryReader(stream)).objects
            for file,mat,shader,*ids in ROWS:
                if file!=owner: continue
                need(objects[mat].type.name=="Material" and objects[shader].type.name=="Shader","source_types")
                m=objects[mat].read_typetree()
                def local(ptr,pid):
                    need(ptr["m_FileID"]==0 and ptr["m_PathID"]==pid,"source_pointer")
                local(m["m_Shader"],shader)
                env=m["m_SavedProperties"]["m_TexEnvs"]
                props=("_TextureSample0",) if shader==854 else ("_Diffuse","_NormalSAO")
                slots={}
                for prop,pid in zip(props,ids,strict=True):
                    item,=[v for k,v in env if k==prop]
                    local(item["m_Texture"],pid)
                    need(objects[pid].type.name==("Texture2D" if shader==854 else "Texture2DArray"),"texture_type")
                    slots[prop]=(owner,pid)
                joins.append(((owner,mat),(owner,shader),slots))
    return joins


def compare(joins,targets,materials,shaders):
    seen=set()
    for mat,shader,slots in joins:
        key=targets[mat][:2]
        need(key not in seen and shaders[key][:2]==targets[shader][:2],"material_shader_drift")
        seen.add(key)
        for prop,source in slots.items():
            ptr,_=_slot(materials[key][prop])
            need(tuple(ptr)==targets[source],"material_texture_drift")
    need(len(seen)==7 and len({targets[s] for _,s,_ in joins})==5,"shader_alias")


def verify(root):
    project=root/"project/ExportedProject"
    assets=project/"Assets"
    trace=json.loads(read_bounded(root/"private-export-lineage.json",40_000_000))
    joins=original(root/"gt-native-remaining-original/Raft_Data")
    wanted={}
    for mat,shader,slots in joins:
        wanted[mat]=21
        wanted[shader]=48
        for key in slots.values(): wanted[key]=28 if shader[1]==854 else 187
    targets={}
    for row in trace["objects"]:
        if row.get("class_id") not in (21,48,28,187): continue
        key=_trace_source(row)
        if key not in wanted: continue
        need(row["class_id"]==wanted[key] and key not in targets,"trace_collision")
        targets[key]=_trace_export(row)
    need(targets.keys()==wanted.keys() and len(set(targets.values()))==len(targets),"trace_scope")
    materials=exported_texenvs(project)
    by_guid={targets[m][1] for m,_,_ in joins}
    shaders={}
    for meta in assets.rglob("*.mat.meta"):
        guids=GUID.findall(read_bounded(meta,8*1024*1024).decode("utf-8-sig"))
        if len(guids)!=1 or guids[0].lower() not in by_guid: continue
        key=(2100000,guids[0].lower())
        need(key not in shaders,"duplicate_material")
        shaders[key],=_material_refs([meta.with_suffix("")])
    compare(joins,targets,materials,shaders)
    print("LANDSCAPE_JOIN_PASS materials=7 shader_guids=5 arrays=8 grass_textures=3")


if __name__=="__main__":
    verify(Path(sys.argv[1]))
