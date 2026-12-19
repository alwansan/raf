"""Check complete source branches, including VERTEXLIGHT_ON vertex-only rows."""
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
    return layout,result,passes,programs,table,parsed["m_Name"]


def paired_blocks(folder,dxbc,align,*,combined=False):
    # Reconstruct shared members by original offsets before generating padding.
    # Do not merge layouts between passes or keyword permutations.
    named=json.loads((folder/"original-private-parameter-records.json").read_text())["stage_records"]
    layouts=[row["source_constant_buffer_layouts"] for row in named]
    common=set(b["name"] for b in layouts[0]) & set(b["name"] for b in layouts[1])
    if "$Globals" in common:
        for stage in layouts:
            for b in stage:
                if b["name"]=="$Globals":
                    b["name"]="GTParticleGlobals"
        common.remove("$Globals")
        common.add("GTParticleGlobals")
    layouts=w.paired_uniform_layouts(named)
    sources=[]
    definitions={}
    shared_types={}
    for i,stage in enumerate(("vs","fs")):
        raw=(folder/("bound-stage-%03d/resource-bound.hlsl"%i)).read_text()
        code=w.rebind_constant_buffers(raw,layouts[i])
        if i==0:
            code,_=w.restore_vertex_inputs(code,dxbc)
        code=w.unity_varying_semantics(w.pin_varying_locations(code,1-i))
        code,n=re.subn(r"\bmain(?=\s*\()", "gt_"+stage+"_main",code)
        need(n==1,"paired_entry")
        code=w.unity_resource_bindings(code,stage)
        # A common instancing buffer may use different DXBC slots in
        # the two stages. Hoist the exact matching structure before its
        # cbuffer and normalize only translator-generated identifiers.
        for block in layouts[i]:
            if block["name"] not in common: continue
            for index,record in enumerate(block["structs"]):
                stem="gt_%s_raft921_cb%d"%(stage,block["source_slot"])
                old=stem+"_type%d"%index
                new="GTShared_%s_%d"%(block["name"],index)
                match,=[m for m in TOP_LEVEL.finditer(code) if m["kind"]=="struct" and m["name"]==old]
                definition=match[0].replace(old,new).replace(stem+"_pad",new+"_pad")
                need(shared_types.setdefault(new,definition)==definition,"shared_struct_layout")
                code=code[:match.start()]+code[match.end():]
                code,n=re.subn(r"\b"+old+r"\b",new,code)
                need(n==1,"shared_struct_reference")
                for lane in range(record["size"]//4):
                    code=code.replace("."+stem+"_pad"+str(lane), "."+new+"_pad"+str(lane))
        def extract(m):
            if m["kind"]!="cbuffer" or m["name"] not in common: return m[0]
            definitions.setdefault(m["name"],[]).append(m["body"])
            return ""
        sources.append(TOP_LEVEL.sub(extract,code))
    need(set(definitions)==common,"missing_shared_blocks")
    shared=[shared_types[k] for k in sorted(shared_types)]
    for name,blocks in sorted(definitions.items()):
        need(len(blocks)==2,"duplicate_shared_block")
        fields=sorted({line for block in blocks for line in block.splitlines() if line.strip()})
        need(all("packoffset(" in field for field in fields),"unmapped_shared_member")
        shared.append(ordered_buffer("cbuffer "+name+" {\n"+"\n".join(fields)+"\n};"))
    vs,fs=sources
    ref=[w.read_reflection(folder/("bound-stage-%03d/varying-bound.spv"%i)) for i in range(2)]
    regs=batch.linkage.reflected_registers
    ov,of=regs(ref[0],"outputs","o"),regs(ref[1],"inputs","v")
    if align:
        fs,added=batch.linkage.align_fragment(vs,fs,ov,of)
        need(added>0,"alignment_no_change")
    if combined:
        # Unity 2021's DXC front end preprocesses both entries together,
        # before either SHADER_STAGE macro has been defined.
        from scripts.gt_original_921_shaderlab import combine_stages
        stages=combine_stages(vs,fs)
        need("GT_SKYBOX_STAGE_SELECTION" not in stages,"combined_stage_guard")
    else:
        stages=batch.isolated.isolated_body(vs,fs)
    body="\n".join([*shared,stages])
    source=folder/"aligned.hlsl"
    source.write_text(body)
    final=[]
    for i,(stage,suffix,macro,entry) in enumerate(batch.isolated.STAGES):
        actual=batch.isolated.compile_entry(source,folder/("aligned-"+stage+".spv"),suffix,entry,macro)
        w.verify_final_offsets(actual,layouts[i],stage)
        need(batch.isolated.resource_parity(actual,ref[i])==len(named[i]["source_texture_sampler_bindings"]),
             "aligned_resource_drift")
        final.append(actual)
    mesh=w.read_reflection(folder/"bound-stage-000/mesh-input-bound.spv")
    need(w.interface(final[0],"inputs")==w.interface(mesh,"inputs") and
         w.interface(final[1],"outputs")==w.interface(ref[1],"outputs"),"aligned_endpoint_drift")
    def stage_regs(index,side,prefix):
        if not combined: return regs(final[index],side,prefix)
        tag="gt_vs_" if index==0 else "gt_fs_"
        rows=[dict(row,name=re.sub(r"(^|\.)"+tag+r"(?="+prefix+r"[0-9]+$)",r"\1",row["name"]))
              for row in final[index].get(side,[])]
        return regs({side:rows},side,prefix)
    joined=batch.linkage.join(stage_regs(0,"outputs","o"),stage_regs(1,"inputs","v"),ov,of)
    need(joined["all_original_registers_linked"],"aligned_register_mismatch")
    if align: print("PARTICLE_REGISTER_REJOIN",len(of),added)
    return body


def recover(data,number,root,report):
    layout,groups,passes,programs,table,name=plan(data,number)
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
            bodies[ordinal]=paired_blocks(folder,selected[pair["vs"]["program_ref"]]["source_code"],align)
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
    return code,name,all_keys


def stage(data,root):
    rows=[]
    for number in TARGETS:
        report={"phase":"plan"}
        folder=root/str(number)
        folder.mkdir(parents=True)
        try:
            code,name,keys=recover(data,number,folder,report)
        except Exception as err:
            print("PARTICLE_BLOCKED",number,report,batch.failure(err))
            continue
        path="Assets/w%d.shader"%number
        (root/path).write_bytes(code.encode())
        rows.append(dict(id=number,name=name,path=path,properties=TARGETS[number][3],
                         passes=len(keys),sha=hashlib.sha256(code.encode()).hexdigest(),keys=keys))
    (root/"request.json").write_text(json.dumps(dict(rows=rows)))
    need(rows,"particle_batch_empty")


def verify(root,decoder):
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
            need(counts=={574:(4,5,4),2452:(8,5)}[number],"route_population")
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
            print("PARTICLE_ANDROID",number,counts,row["sha"])
            passed.append(number)
        except Exception as err:
            print("PARTICLE_ANDROID_BLOCKED",number,batch.failure(err))
    need(sorted(passed)==sorted(TARGETS),"particle_batch_incomplete")


if __name__=="__main__":
    cmd,a,b=sys.argv[1:]
    if cmd=="stage": stage(Path(a),Path(b))
    elif cmd=="verify": verify(Path(a),Path(b))
    else: raise SystemExit(2)
