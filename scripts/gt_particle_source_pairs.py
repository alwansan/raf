"""Check complete source branches, including VERTEXLIGHT_ON vertex-only rows."""
import hashlib
from pathlib import Path
import sys
from tools.gt_water_single_routes import recover as batch
from scripts.gt_original_921_keyword_routes import routed_stage
from scripts.gt_runtime_keyword_contract import strict_engine_router

need=batch.need
w=batch.wrapper
TARGETS={
    574: ("sharedassets29.assets","e4211746f7a4b48925744a9c8a694feb1e82a4d19d83e680a6b22d8001b395e9",(3,11,2,20),8),
    2452: ("sharedassets0.assets","62c13d1449f6373af699f2c6474baccc2bc8908f76f4527d5a72901e6763ccf7",(2,9,4,9),9),
}
MODES=("ForwardBase","ForwardAdd","Deferred")
LIGHTS={"POINT","DIRECTIONAL","SPOT","POINT_COOKIE","DIRECTIONAL_COOKIE"}


def plan(data,number):
    owner,digest,topology,props=TARGETS[number]
    with (data/owner).open("rb") as f:
        obj=batch.SerializedFile(batch.EndianBinaryReader(f)).objects[number]
        need(obj.type.name=="Shader" and hashlib.sha256(obj.get_raw_data()).hexdigest()==digest,"source_identity")
        tree=obj.read_typetree()
    parsed=tree["m_ParsedForm"]
    table,=[w.records(parts) for platform,parts in w.decoded_platforms(tree) if platform==4]
    pairs,orphans,passes,programs=w.enumerate_all(parsed,table,variants=w.stage_variants,
        permutation=w.variant_key,linker=w.linked_program,topology=topology)
    w.keyword_routes(parsed,pairs,orphans,passes)
    layout,_=w.shaderlab_layout(parsed,passes,expected_property_count=props,
          allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=True)
    names=parsed["m_KeywordNames"]
    def mask(row):
        return frozenset(names[i] for i in row["original_variant_metadata"]["m_KeywordIndices"])
    # The only projection permitted here is a unique ForwardBase fragment
    # with identical source keywords except Unity's vertex-light toggle.
    for orphan in orphans:
        vs=orphan["variant"]
        need(orphan["stage"]==1 and orphan["pass"]==orphan["subshader"]==0 and
             "VERTEXLIGHT_ON" in mask(vs),"non_vertex_light_orphan")
        fs,=[pair["fs"] for pair in pairs if pair["pass"]==0 and
             pair["fs"]["player_bucket"]==vs["player_bucket"] and
             mask(pair["fs"])==mask(vs)-{"VERTEXLIGHT_ON"} and
             "VERTEXLIGHT_ON" not in mask(pair["vs"])]
        pairs.append(dict(subshader=0,**{"pass":0},vs=vs,fs=fs))
    result=[]
    for index,ps in enumerate(parsed["m_SubShaders"][0]["m_Passes"]):
        mode=MODES[index]
        tags=dict(ps["m_State"]["m_Tags"]["tags"])
        need(tags["LIGHTMODE"]==mode.upper(),"source_mode")
        rows=[]
        for pair in pairs:
            if pair["pass"]!=index: continue
            keys=mask(pair["vs"])
            if index==0:
                need("DIRECTIONAL" in keys,"base_direction")
                keys=keys-{"DIRECTIONAL"}
            rows.append((tuple(sorted(keys)),pair))
        keys=[k for k,_ in rows]
        need(len(keys)==len(set(keys)),"duplicate_mask")
        if index==1:
            need(set(keys)=={(light,) for light in LIGHTS},"forward_add_lights")
        else:
            strict_engine_router(keys,{n:"check" for n in range(len(keys))})
        result.append(rows)
    return layout,result,passes,programs,table


def recover(data,number,root,report):
    layout,groups,passes,programs,table=plan(data,number)
    blocks=layout.split(w.MARKER)
    need(len(blocks)==len(groups)+1,"pass_slots")
    code=blocks[0]
    all_keys=[]
    for index,rows in enumerate(groups):
        keys=[k for k,_ in rows]
        bodies={}
        for ordinal,(_,pair) in enumerate(rows):
            report.update(index=index,ordinal=ordinal)
            folder=root/("%d-%d"%(index,ordinal))
            folder.mkdir()
            selected={pair[k]["program_ref"]:programs[pair[k]["program_ref"]] for k in ("vs","fs")}
            bodies[ordinal],proof=batch.recover_pair([pair],[],passes,selected,table,folder,report)
        if index==1:
            pragmas=["#pragma multi_compile "+" ".join(sorted(LIGHTS))]
            body=routed_stage([dict(enabled=k,program=i) for i,k in enumerate(keys)],sorted(LIGHTS),bodies)
        else:
            pragmas,body=strict_engine_router(keys,bodies)
        code+=batch.remove_dxc(w.attach(w.MARKER,"\n".join([*pragmas,body])).encode()).decode()+blocks[index+1]
        all_keys.append(keys)
    report["phase"]="final"
    w.verify_entrypoints(code,root,routes=all_keys)
    print("PARTICLE_HOST",number,"routes",[len(x) for x in all_keys],"sha",hashlib.sha256(code.encode()).hexdigest())
    return code


if __name__=="__main__":
    data,root=map(Path,sys.argv[1:])
    passed=[]
    for number in TARGETS:
        report={"phase":"plan"}
        folder=root/str(number)
        folder.mkdir(parents=True)
        try:
            recover(data,number,folder,report)
            passed.append(number)
        except Exception as err:
            print("PARTICLE_BLOCKED",number,report,batch.failure(err))
    need(set(passed)==set(TARGETS),"particle_batch_incomplete")
