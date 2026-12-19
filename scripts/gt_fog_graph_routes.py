"""Replay each forward route independently, including its source parameter blob."""
import hashlib
import json
import sys
from pathlib import Path
from tools.gt_water_single_routes import recover as batch
from scripts.gt_water_displacement_routes import verify_bundle
from scripts.gt_runtime_keyword_contract import strict_bundle_route_key

need = batch.need
w = batch.wrapper
TARGETS = {
    # owner, object digest, property count, active keyword, unique program count
    12: ("globalgamemanagers.assets", "e8c39f2dc3f1f12b53bd39a76c186ac8022acaf0651da4a9cd9fa5de5421c362", 1, "LUXWATER_DEFERREDFOG", 4),
    720: ("sharedassets1.assets", "7498d110ab0da919ba128be29e25dfc607e964658d156d71f842914b288d98bf", 0, None, 2),
    726: ("sharedassets1.assets", "0247ab9909eb8bb13aa021f3b6e417b1ef7d93b84d5e83a225da1bf11bdc275e", 0, None, 2),
    727: ("sharedassets1.assets", "0b0585f52d0619677694c9aef4937a5c0f1255ff0f659debee8d2b0485965a95", 8, "PIXELSNAP_ON", 3),
}


def plan(data, number):
    filename, sha, properties, keyword, count = TARGETS[number]
    with (data/filename).open("rb") as stream:
        owner=batch.SerializedFile(batch.EndianBinaryReader(stream))
        obj=owner.objects[number]
        need(str(owner.unity_version)=="2021.3.45f2" and obj.type.name=="Shader" and
             hashlib.sha256(obj.get_raw_data()).hexdigest()==sha,"shader_identity")
        tree=obj.read_typetree()
    parsed=tree["m_ParsedForm"]
    table,=[w.records(parts) for platform,parts in w.decoded_platforms(tree) if platform==4]
    masks=[[]]+([[keyword]] if keyword else [])
    pairs,orphans,passes,programs=w.enumerate_all(parsed,table,variants=w.stage_variants,
        permutation=w.variant_key,linker=w.linked_program,topology=(1,len(masks),0,count))
    routes,_=w.keyword_routes(parsed,pairs,orphans,passes)
    route,=routes
    need([x["enabled"] for x in route["routes"]]==masks and not orphans,"source_masks")
    expected=set(map(frozenset,masks))
    for pair,mask,row in zip(pairs,masks,route["routes"],strict=True):
        for stage in ("vs","fs"):
            info=pair[stage]
            key=strict_bundle_route_key(parsed["m_KeywordNames"],info["original_variant_metadata"],expected)
            need(key==frozenset(mask) and row[stage]==info["program_ref"],"source_pair_identity")
    layout,_=w.shaderlab_layout(parsed,passes,expected_property_count=properties,
        allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=True)
    return parsed["m_Name"],layout,masks,pairs,passes,programs,table


def build(data,number,private,report):
    name,layout,masks,pairs,passes,programs,table=plan(data,number)
    bodies=[]
    for index,pair in enumerate(pairs):
        folder=private/str(index)
        folder.mkdir(parents=True)
        selected={pair[k]["program_ref"]:programs[pair[k]["program_ref"]] for k in ("vs","fs")}
        body,proof=batch.recover_pair([pair],[],passes,selected,table,folder,report)
        bodies.append(body)
        print("FOG_GRAPH_PAIR",number,index,json.dumps(proof),flush=True)
    report["phase"]="paired_entrypoints"
    body=bodies[0]
    if len(masks)==2:
        key=masks[1][0]
        need(bodies[0]!=bodies[1],"distinct_route_bodies")
        body=("#pragma multi_compile __ "+key+"\n#if defined("+key+")\n"+bodies[1]+
              "\n#else\n"+bodies[0]+"\n#endif")
    shader=batch.remove_dxc(w.attach(layout,body).encode())
    w.verify_entrypoints(shader.decode(),private,routes=[masks])
    return name,shader


def stage(data,project):
    rows=[]
    for number,(_,_,props,_,_) in TARGETS.items():
        report={"phase":"source"}
        try:
            name,raw=build(data,number,project/("source%d"%number),report)
        except Exception as err:
            print("FOG_GRAPH_BLOCKED",number,report["phase"],batch.failure(err),flush=True)
            continue
        path="Assets/w%d.shader"%number
        (project/path).write_bytes(raw)
        rows.append(dict(id=number,name=name,path=path,sha=hashlib.sha256(raw).hexdigest(),properties=props))
    (project/"request.json").write_text(json.dumps(dict(rows=rows)))
    need(rows,"no_admitted_candidates")


def verify(project,decoder):
    rows=json.loads((project/"request.json").read_text())["rows"]
    verified=set()
    for row in rows:
        number=row["id"]
        key=TARGETS[number][3]
        path=project/"private"/("water%d"%number)
        need(row["path"]=="Assets/w%d.shader"%number and number not in verified and
             hashlib.sha256((project/row["path"]).read_bytes()).hexdigest()==row["sha"],"asset_drift")
        try:
            proof=(verify_bundle(path,row["name"],decoder,keyword=key) if key else
                   batch.decode_bundle(path,row["name"],decoder))
            need(proof["all_referenced_spirv_validated"] and proof["execution_models"]==[0,4],"spirv")
            print("FOG_GRAPH_ANDROID",number,row["sha"],json.dumps(proof))
            verified.add(number)
        except Exception as err:
            print("FOG_GRAPH_ANDROID_BLOCKED",number,batch.failure(err))
    need(verified==set(TARGETS),"incomplete_batch")


if __name__=="__main__":
    cmd,a,b=sys.argv[1:]
    if cmd=="stage": stage(Path(a),Path(b))
    elif cmd=="verify": verify(Path(a),Path(b))
    else: raise SystemExit(2)
