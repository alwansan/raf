"""Recover the ten authenticated four-pass surfaces with 41 original vertex routes."""
import hashlib
import re
from scripts.gt_original_921_shaderlab import TOP_LEVEL, ordered_buffer
import json
from pathlib import Path
import sys
from tools.gt_water_single_routes import recover as batch
from scripts.gt_original_921_keyword_routes import routed_stage
from scripts.gt_runtime_keyword_contract import strict_engine_router

need=batch.need
w=batch.wrapper
from scripts.gt_particle_source_pairs import paired_blocks
from scripts.gt_surface_cube import forward_add
TARGETS={
    2409:(0,"1e3d286e438625a89a73b8517034b927d3a16559c0adcf30f9e230abce9301e7",8),
    2410:(0,"5f6faa9db2c85c356d3e8d3669e3f1765a5cde949d25ed828d093e283e3d6635",13),
    2415:(0,"b397791afe9084c8c1714314b0e382a44f35a9c9c59fb3f9c33a9876c4941c46",11),
    2421:(0,"17922fb3fc69961fb3a679a106438d7da683d63e1f30b9992a944e21c15d8b61",11),
    2438:(0,"3f41049d158bd57f098c928728c842a128a7892ebbf19ecf7e51b9bd8c108bd8",9),
    2441:(0,"5d5828987254a26f15988497ae30242f69efa1defb9db1942f8acac39d2caa84",9),
    2443:(0,"92c96b4646c000806e2cfc0934615b1c5c7095ccdaf3d122f39f9aff057f294b",21),
    721:(1,"c57a30b9763dd1cd8352d149ccf181bc8a096e1990fbcaab8fd0ad5eb9dc97c8",15),
    231:(6,"d9405d57d80e7daffb314a54cb84e876043983e936f45d3131b1e7c3d891ae88",16),
    106:(8,"58b3b2e58202f7d088f8b5c291e9e49f043a94a84fd317cf05e6d22e0838cdac",14),
}
MODES=("ForwardBase","ForwardAdd","Deferred","ShadowCaster")
COUNTS=(16,13,8,4)
LIGHTS={"POINT","DIRECTIONAL","SPOT","POINT_COOKIE","DIRECTIONAL_COOKIE"}


def expected_lights():
    masks={frozenset([light]) for light in LIGHTS}
    for light in LIGHTS:
        shadow="SHADOWS_SCREEN" if "DIRECTIONAL" in light else "SHADOWS_DEPTH" if light=="SPOT" else "SHADOWS_CUBE"
        masks.add(frozenset([light,shadow]))
        if shadow!="SHADOWS_SCREEN":
            masks.add(frozenset([light,shadow,"SHADOWS_SOFT"]))
    return masks


def spec(number,targets):
    row=targets[number]
    if len(row)==3 and row==TARGETS.get(number):
        return (*row,(4,33,8,58),COUNTS)
    return row


def plan(data,number,targets=TARGETS):
    file,digest,props,topology,counts=spec(number,targets)
    owner="sharedassets%d.assets"%file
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
          allow_out_of_range_defaults=number in (2415,2443,2406,2412,2427,722,938,879),allow_original_per_renderer_and_drawer=True,allow_next23b_texture_hdr_flags=True)
    terrain=number in (718,724,576,939)
    if terrain:
        arrays={x["m_Name"] for x in parsed["m_PropInfo"]["m_Props"]
                if x["m_Type"]==4 and x["m_DefTexture"]["m_TexDim"]==5}
        need(arrays=={"_Diffuse","_NormalSAO"},"terrain_array_properties")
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
        mode="ShadowCaster" if number==729 and index==2 else MODES[index]
        tags=dict(ps["m_State"]["m_Tags"]["tags"])
        if number==2406 and index==2:
            need("LIGHTMODE" not in tags,"unexpected_lightmode")
        else:
            need(tags["LIGHTMODE"]==mode.upper(),"source_mode")
        rows=[]
        for pair in pairs:
            if pair["pass"]!=index: continue
            keys=mask(pair["vs"])
            if index==0:
                need("DIRECTIONAL" in keys,"base_direction")
                keys=keys-{"DIRECTIONAL"}
            if mode=="ShadowCaster":
                # Unity injects this pass macro; it is not a switchable variant.
                fixed="UNITY_PASS_SHADOWCASTER"
                need((fixed in keys)==(number in (2443,721,231,2406,2427,938,879,729)),"shadow_pass_macro")
                keys=keys-{fixed}
            rows.append((tuple(sorted(keys)),pair))
        keys=[k for k,_ in rows]
        need(len(keys)==len(set(keys)),"duplicate_mask")
        if terrain and index in (1,3):
            base=expected_lights() if index==1 else {frozenset([k]) for k in ("SHADOWS_DEPTH","SHADOWS_CUBE")}
            expected={light.union(inst,alpha) for light in base for inst in ([],["INSTANCING_ON"])
                      for alpha in ([],["_ALPHATEST_ON"])}
            need(set(map(frozenset,keys))==expected,"terrain_light_masks")
        elif index==0 and counts[0]==6:
            expected={frozenset(probe+extra) for probe in ([],["LIGHTPROBE_SH"],["LIGHTPROBE_SH","VERTEXLIGHT_ON"])
                      for extra in ([],["INSTANCING_ON"])}
            need(set(map(frozenset,keys))==expected,"sparse_light_masks")
        elif index==1:
            lights=expected_lights() if counts[1]==13 else {frozenset([light]) for light in LIGHTS}
            need(set(map(frozenset,keys))==lights,"forward_add_lights")
        elif mode=="ShadowCaster":
            expected={frozenset([shadow]+extra) for shadow in ("SHADOWS_DEPTH","SHADOWS_CUBE")
                      for extra in (([],["INSTANCING_ON"]) if counts[index]==4 else ([],))}
            need(set(map(frozenset,keys))==expected,"shadow_routes")
        else:
            strict_engine_router(keys,{n:"check" for n in range(len(keys))})
        result.append(rows)
    need(tuple(map(len,result))==counts,"source_counts")
    return layout,result,passes,programs,table,parsed["m_Name"]


def recover(data,number,root,report,targets=TARGETS):
    layout,groups,passes,programs,table,name=plan(data,number,targets)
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
            try:
                align=False
                batch.recover_pair([pair],[],passes,selected,table,folder,report)
            except ValueError as exc:
                if str(exc)!="register_mismatch": raise
                align=True
            report["phase"]="paired_blocks"
            bodies[ordinal]=paired_blocks(folder,selected[pair["vs"]["program_ref"]]["source_code"],align,
                                          combined=index==1 and len(keys) in (13,52))
            if index==1 and len(keys) in (13,52):
                report["phase"]="cube_canonical"
                bodies[ordinal]=forward_add(bodies[ordinal],keys[ordinal],folder)
        sparse=index==0 and len(keys)==6
        shadow=index==3 or (number==729 and index==2)
        if index==1 or shadow or sparse:
            if sparse:
                pragmas=["#pragma multi_compile __ LIGHTPROBE_SH","#pragma multi_compile __ VERTEXLIGHT_ON",
                         "#pragma multi_compile_instancing"]
            elif shadow:
                pragmas=["#pragma multi_compile SHADOWS_DEPTH SHADOWS_CUBE"]
                if len(keys)==4: pragmas.append("#pragma multi_compile_instancing")
            else:
                pragmas=["#pragma multi_compile_fwdadd_fullshadows" if len(keys) in (13,52) else
                         "#pragma multi_compile "+" ".join(sorted(LIGHTS))]
            if number in (718,724,576,939):
                pragmas.extend(["#pragma multi_compile_instancing","#pragma multi_compile __ _ALPHATEST_ON"])
            names=sorted(set().union(*keys))
            body=routed_stage([dict(enabled=k,program=i) for i,k in enumerate(keys)],names,bodies)
        else:
            pragmas,body=strict_engine_router(keys,bodies)
        program=w.attach(w.MARKER,"\n".join([*pragmas,body]))
        if index==1 and len(keys) in (13,52):
            need(program.count("#pragma use_dxc vulkan")==1,"cube_dxc_pragma")
            print("SURFACE_DXC_FORWARD_ADD",number,len(keys),flush=True)
        else:
            program=batch.remove_dxc(program.encode()).decode()
        code+=program+blocks[index+1]
        all_keys.append(keys)
    report["phase"]="final"
    w.verify_entrypoints(code,root,routes=all_keys)
    print("SURFACE_HOST",number,"routes",[len(x) for x in all_keys],"sha",hashlib.sha256(code.encode()).hexdigest())
    return code,name,all_keys


def stage(data,root,targets=TARGETS):
    rows=[]
    for number in targets:
        report={"phase":"plan"}
        folder=root/str(number)
        folder.mkdir(parents=True)
        try:
            code,name,keys=recover(data,number,folder,report,targets)
        except Exception as err:
            print("SURFACE_BLOCKED",number,report,batch.failure(err))
            continue
        path="Assets/w%d.shader"%number
        (root/path).write_bytes(code.encode())
        rows.append(dict(id=number,name=name,path=path,properties=targets[number][2],
                         passes=len(keys),sha=hashlib.sha256(code.encode()).hexdigest(),keys=keys))
    (root/"request.json").write_text(json.dumps(dict(rows=rows)))
    need(rows,"surface_batch_empty")


def verify(root,decoder,targets=TARGETS):
    import UnityPy
    import subprocess
    from scripts.gt_verify_921_shader_bundle import verify_routes,unity_vulkan_modules
    rows=json.loads((root/"request.json").read_text())["rows"]
    passed=[]
    for row in rows:
        number=row["id"]
        try:
            need(hashlib.sha256((root/row["path"]).read_bytes()).hexdigest()==row["sha"],"asset_drift")
            tree,=[o.read_typetree() for o in UnityPy.load(str(root/"private"/("water%d"%number))).objects
                   if o.type.name=="Shader"]
            parsed=tree["m_ParsedForm"]
            need(parsed["m_Name"]==row["name"] and list(tree["platforms"])==[18],"shader_identity")
            table,=[w.records(parts) for platform,parts in w.decoded_platforms(tree) if platform==18]
            keys=[set(map(frozenset,group)) for group in row["keys"]]
            counts=tuple(map(len,keys))
            need(counts==spec(number,targets)[4],"route_population")
            verify_routes(parsed,table,engine_routes=keys,smolv_decoder=str(decoder),
                          expected_counts=counts,strict_engine=True)
            indices={item["m_BlobIndex"] for ps in parsed["m_SubShaders"][0]["m_Passes"]
                     for role in ("progVertex","progFragment") for _,_,item in w.stage_variants(ps[role])}
            for i in indices:
                for module in unity_vulkan_modules(table[i][1]):
                    if module[:4]==b"LOMS":
                        module=subprocess.run([str(decoder)],input=module,check=True,capture_output=True,timeout=15).stdout
                    subprocess.run(["spirv-val","--target-env","vulkan1.1","-"],input=module,
                                   check=True,capture_output=True,timeout=20)
            print("SURFACE_ANDROID",number,counts,row["sha"])
            passed.append(number)
        except Exception as err:
            detail=str(err)
            if not re.fullmatch(r"original_[a-zA-Z0-9_ =]+",detail): detail=batch.failure(err)
            print("SURFACE_ANDROID_BLOCKED",number,detail,flush=True)
    need(sorted(passed)==sorted(targets),"surface_batch_incomplete")


if __name__=="__main__":
    cmd,a,b=sys.argv[1:]
    if cmd=="stage": stage(Path(a),Path(b))
    elif cmd=="verify": verify(Path(a),Path(b))
    else: raise SystemExit(2)
