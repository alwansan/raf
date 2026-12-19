"""Replay each forward route independently, including its source parameter blob."""
import hashlib
import re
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


def share_matrix(body,index):
    # The exact two fog variants use byte offsets 608 and 624 respectively.
    decl="column_major float4x4 _Azure_UpMatrix : packoffset(c%d.x);"%(38+index)
    vs,fs=batch.linkage.split_body(body)
    need(all(stage.count(decl)==1 and stage.count("_Azure_UpMatrix")>1 for stage in (vs,fs)),
         "fog_matrix_declarations")
    common="cbuffer GTSharedFogMatrix {\n"+decl+"\n};\n"
    return common+batch.isolated.isolated_body(vs.replace(decl,""),fs.replace(decl,""))


def graph_registers(raw,buffers):
    from scripts.gt_original_921_cb_layout import BLOCK
    from scripts.gt_original_921_cb_hlsl import prove_original_typed_padding_is_unread
    block,=BLOCK.finditer(raw)
    buf,=buffers
    slot=int(block[2])
    need(slot==buf["source_slot"] and int(block[3])==520,"graph_register_span")
    array=re.search(r"\b(cb\d+_0(?:_\d+)?_m0)\[",block[0])[1]
    pads={i for i in range(32,2080) if i%4 and i!=2077}
    lanes=buf["original_named_lanes"]
    need(len(lanes)==2080 and {i for i in range(32,2080) if lanes[i] is None}==pads,
         "graph_padding_layout")
    need(prove_original_typed_padding_is_unread(raw[block.end():],array,pads)>0,"graph_no_reads")
    # Use the legacy full-span path. Its optional array-padding mode
    # overwrites the register count with the last member's array length.
    code=w.rebind_constant_buffers(raw,buffers)
    need(code.count("case ")==520,"graph_missing_registers")
    stem="raft921_cb%d_pad"%slot
    def remove(m):
        return "" if int(m[1]) in pads else m[0]
    code=re.sub(r"(?m)^float "+stem+r"(\d+) : packoffset\([^)]+\);\n",remove,code)
    def zero(m):
        return "0.0" if int(m[1]) in pads else m[0]
    return re.sub(r"\b"+stem+r"(\d+)\b",zero,code)


def compact_graph_reads(code):
    # The translator emits a switch per DXBC register. Compress only the
    # 512 scalar array elements after proving all 2048 lanes individually.
    # The final y lane is a real field, not anonymous padding.
    cases=[]
    for i in range(512):
        y="GraphValues_Length" if i==511 else "0.0"
        cases.append("case %d: return float4(GraphValues[%d], %s, 0.0, 0.0);"%(i+8,i,y))
    old="\n".join(cases)
    start="switch (index) {"
    need(code.count(start)==1 and code.count(old)==1,"array_read_shape")
    compact="""if (index >= 8u && index < 520u) {
    return float4(GraphValues[index-8u], index==519u ? GraphValues_Length : 0.0, 0.0, 0.0);
}
"""
    result=code.replace(old,"").replace(start,compact+start)
    need(result.count("GraphValues[index-8u]")==1 and
         result.replace(compact,"")==code.replace(old,""),"array_read_replay")
    return result


def split_array(code,buffers):
    # D3D packs the length at c519.y, within the final scalar-array stride.
    # Vulkan forbids any member in that stride. Give the original array a
    # separate named block; retain all read expressions and original offsets.
    original,=buffers
    array,=[m for m in original["members"] if m["name"]=="GraphValues"]
    length,=[m for m in original["members"] if m["name"]=="GraphValues_Length"]
    need(original["name"]=="$Globals" and array["index"]==128 and array["array_size"]==512
         and array["columns"]==1 and length["index"]==8308,"graph_layout")
    decl="float GraphValues[512] : packoffset(c8.x);"
    need(code.count(decl)==1 and "GTGraphArray" not in code,"graph_declaration")
    slot=max(map(int,re.findall(r"register\([bstu](\d+)\)",code)))+1
    block="cbuffer GTGraphArray : register(b%d) {\n%s\n};\n"%(slot,decl)
    buffers[0]=dict(original,members=[m for m in original["members"] if m!=array])
    buffers.append(dict(original,name="GTGraphArray",members=[array],structs=[],translated_binding=slot))
    return block+code.replace(decl,"")


def graph_bind(pairs,orphans,passes,table,private,dirs):
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    from scripts.b25_foam_cb_namebridge import original_name_registry
    from scripts.gt_original_921_cb_layout import bind_constant_buffers,constant_buffer_lanes
    from scripts.gt_original_921_cb_hlsl import verify_named_constant_buffers
    from scripts.gt_original_921_resource_rebind import verify_rebound_resources
    from scripts.gt_original_921_semantics import verify_vertex_inputs,verify_varyings,verify_vulkan_varying_pair
    from scripts.gt_resource_register_contract import texture_sampler_bindings
    pair,=pairs
    shader_pass,=passes
    names=original_name_registry(shader_pass["original_name_indices"])
    rows=[]
    dxbc=[]
    for i,role in enumerate(("vs","fs")):
        row=pair[role]
        program=shader_pass["original_vertex_program" if i==0 else "original_fragment_program"]
        index=program["m_ParameterBlobIndices"][row["player_bucket"]][row["bucket_ordinal"]]
        need(0<=index<len(table),"parameter_index")
        layout={}
        parse_parameter_blob(table[index][1],private_layout=layout)
        folder=private/dirs[row["program_ref"]]
        dxbc.append((folder/"source.dxbc").read_bytes())
        raw=(folder/"private.hlsl").read_text()
        common=program["m_CommonParameters"]
        bindings=texture_sampler_bindings(raw,common,names,layout["resources"])
        bound=private/("bound-stage-%03d"%i)
        verify_rebound_resources(folder,1-i,bindings,bound)
        buffers=bind_constant_buffers(raw,common,names,layout)
        for buffer in buffers:
            buffer["original_named_lanes"]=constant_buffer_lanes(buffer)
        if i==0:
            verify_named_constant_buffers(bound,1,buffers)
            verify_vertex_inputs(bound,folder)
        else:
            code=graph_registers((bound/"resource-bound.hlsl").read_text(),buffers)
            code=compact_graph_reads(code)
            target=bound/"named-constant-buffers.hlsl"
            target.write_text(split_array(code,buffers))
            spv=target.with_suffix(".spv")
            need(w.command(["glslangValidator","-V","-D","-S","frag","-e","main","-o",str(spv),str(target)])
                 and w.command(["spirv-val","--target-env","vulkan1.1",str(spv)]),"graph_array_invalid")
            need(w.verify_offsets(w.read_reflection(spv),buffers)==8,"graph_offsets")
        rows.append(dict(stage=1-i,source_texture_sampler_bindings=bindings,source_constant_buffer_layouts=buffers))
    verify_varyings(*dxbc)
    verify_vulkan_varying_pair(private/"bound-stage-000",private/"bound-stage-001")
    (private/"original-private-parameter-records.json").write_text(json.dumps(dict(stage_records=rows)))


def build(data,number,private,report):
    name,layout,masks,pairs,passes,programs,table=plan(data,number)
    bodies=[]
    for index,pair in enumerate(pairs):
        folder=private/str(index)
        folder.mkdir(parents=True)
        selected={pair[k]["program_ref"]:programs[pair[k]["program_ref"]] for k in ("vs","fs")}
        body,proof=batch.recover_pair([pair],[],passes,selected,table,folder,report,
            bind_pair=graph_bind if number==727 else w.stage_parameter_records)
        if number==12: body=share_matrix(body,index)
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
