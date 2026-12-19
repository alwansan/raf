"""Recover five exact water programs. No exported project mutation."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from UnityPy.files import SerializedFile
from UnityPy.streams import EndianBinaryReader
from scripts import gt_water_displacement_routes as displacement
from tools.gt_skybox_shader_wrapper import wrapper
from tools.gt_skybox_compiler_control.control import decode_bundle, remove_dxc
from tools.gt_skybox_source_register_join import audit as linkage
from tools.gt_skybox_offset_differential import audit as isolated

# Original Shader48 object fingerprints, then the authored property population.
TARGETS = {
    853: ("547f597cb8fc29e0bf24d0d0ff7fe8e82d67b4397476ab12567eb41a846a84a0", 0),
    855: ("3f8dbb7b3176b001d9a2c94460e958c21de37f71992f2d5e9917337c498fd1fe", 2),
    865: (displacement.OBJECT_SHA, 6),
    884: ("4e5cc30861d3fc02365d63e966fca59b27f5f4722bd7bf4c4fceb514fad403de", 10),
    887: ("e0a268ebf7de10686788c2e19f829fd7977c40b0df1768b736f12f077aeec9f2", 3),
}
OWNER = "87493249f1adfc0c5eb8b82e4e199e208cd2c95eabe9796cab82116c4838595c"

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def source(obj, number):
    digest, count = TARGETS[number]
    need(obj.type.name == "Shader" and obj.path_id == number and
         hashlib.sha256(obj.get_raw_data()).hexdigest() == digest, "object_identity")
    tree = obj.read_typetree()
    parsed = tree["m_ParsedForm"]
    need(len(parsed["m_PropInfo"]["m_Props"]) == count, "property_count")
    need(len(parsed["m_SubShaders"]) == 1 and
         len(parsed["m_SubShaders"][0]["m_Passes"]) == 1, "pass_count")
    return tree

def failure(err):
    text = str(err)
    return text if re.fullmatch(r"[a-z0-9_]{1,90}", text) else type(err).__name__

def recover(tree, private, report, number):
    dual = number == 865
    w=wrapper
    parsed=tree["m_ParsedForm"]
    table,=[w.records(x) for platform,x in w.decoded_platforms(tree) if platform==4]
    pairs,orphans,passes,programs=w.enumerate_all(parsed,table,variants=w.stage_variants,
        permutation=w.variant_key,linker=w.linked_program,topology=(1,2 if dual else 1,0,2))
    routes,_=w.keyword_routes(parsed,pairs,orphans,passes)
    masks = [[[]]]
    if dual:
        displacement.check_routes(parsed,pairs)
        route, = routes
        masks = [[r["enabled"] for r in route["routes"]]]
        need(masks == [[[],[displacement.KEY]]] and not orphans,"displacement_routes")
        # The authenticated second route shares both parameter records and
        # programs. Generate the common body once and compile both selections.
        pairs = pairs[:1]
    else:
        w.single_route(routes)
    layout,_=w.shaderlab_layout(parsed,passes,expected_property_count=len(parsed["m_PropInfo"]["m_Props"]),
                              allow_original_per_renderer_and_drawer=dual,allow_next23b_texture_hdr_flags=True)
    body,proof=recover_pair(pairs,orphans,passes,programs,table,private,report)
    # Unity 2021 DXC emitted an invalid image coordinate for simulation.
    # Use Unity's default Vulkan compiler without changing the sampling code.
    shader=remove_dxc(w.attach(layout,body).encode()).decode()
    if dual:
        shader = shader.replace("HLSLPROGRAM\n","HLSLPROGRAM\n#pragma multi_compile __ "+displacement.KEY+"\n",1)
    w.verify_entrypoints(shader,private,routes=masks)
    return shader,dict(entrypoints=2*len(masks[0]),**proof)

def recover_pair(pairs,orphans,passes,programs,table,private,report,*,bind_pair=wrapper.stage_parameter_records):
    """Translate one original pair including its own variant parameter overrides."""
    w=wrapper
    need(len(pairs)==1 and not orphans and len(programs)==2,"single_linked_pair")
    report["phase"]="translation"
    dirs={}
    for i,(key,item) in enumerate(programs.items()):
        folder=private/("program-%03d"%i)
        folder.mkdir()
        dirs[key]=folder.name
        q=w.translate(item["source_code"],item["stage"],folder)
        need(all(q[k] for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"translation")
    report["phase"]="bindings"
    bind_pair(pairs,orphans,passes,table,private,dirs)
    named=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
    need([row["stage"] for row in named]==[1,0],"stage_order")
    layouts=[r["source_constant_buffer_layouts"] for r in named]
    sources=[]
    bases=[]
    for i,(stage,filename) in enumerate((("vs","mesh-input-bound"),("fs","named-constant-buffers"))):
        d=private/("bound-stage-%03d"%i)
        code=(d/(filename+".hlsl")).read_text()
        code=w.unity_varying_semantics(w.pin_varying_locations(code,1-i))
        code,n=re.subn(r"\bmain(?=\s*\()", "gt_"+stage+"_main", code)
        need(n==1,"entrypoint")
        sources.append(w.unity_resource_bindings(code,stage))
        bases.append(w.read_reflection(d/"varying-bound.spv"))
    # Unity strips vk::location. A D3D varying after SV_POSITION can be
    # renumbered. Require the exact producer and consumer registers to move
    # together with identical types; never infer identity from types alone.
    report["phase"]="interfaces"
    original_v=linkage.reflected_registers(bases[0],"outputs","o")
    original_f=linkage.reflected_registers(bases[1],"inputs","v")
    need(all(k==loc for stage in (original_v,original_f) for k,(_,loc) in stage.items()),"reference_locations")
    mesh=w.read_reflection(private/"bound-stage-000/mesh-input-bound.spv")
    body=isolated.isolated_body(*sources)
    hlsl=private/"paired.hlsl"
    hlsl.write_text(body)
    final=[]
    offsets=0
    for i,(stage,suffix,macro,entry) in enumerate(isolated.STAGES):
        report["phase"]="final_"+stage
        result=isolated.compile_entry(hlsl,private/(stage+".spv"),suffix,entry,macro)
        offsets+=w.verify_final_offsets(result,layouts[i],stage)
        need(isolated.resource_parity(result,bases[i])==len(named[i]["source_texture_sampler_bindings"]),
             "resource_parity")
        final.append(result)
    report["phase"]="register_join"
    joined=linkage.join(linkage.reflected_registers(final[0],"outputs","o"),
                        linkage.reflected_registers(final[1],"inputs","v"),original_v,original_f)
    need(joined["all_original_registers_linked"],"register_mismatch")
    need(w.interface(final[0],"inputs")==w.interface(mesh,"inputs"),"mesh_input_mismatch")
    need(w.interface(final[1],"outputs")==w.interface(bases[1],"outputs"),"fragment_output_mismatch")
    return body,dict(offsets=offsets,linked=len(original_f),
                     locations_preserved=joined["absolute_original_vulkan_locations_preserved"])

def build_one(tree, private, number):
    private.mkdir(mode=0o700)
    report = {}
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return recover(tree,private,report,number)
    except Exception as err:
        print("WATER_RECOVERY_BLOCKED", private.name, report.get("phase","init"),failure(err),flush=True)
        raise

def stage(owner, project):
    with owner.open("rb") as f:
        need(hashlib.file_digest(f,"sha256").hexdigest()==OWNER,"owner_sha")
        f.seek(0)
        data=SerializedFile(EndianBinaryReader(f))
        need(str(data.unity_version)=="2021.3.45f2","version")
        rows=[]
        for number, (_, count) in TARGETS.items():
            tree=source(data.objects[number],number)
            try:
                shader, proof=build_one(tree,project/("input%d"%number),number)
            except Exception:
                continue
            path="Assets/w%d.shader"%number
            raw=shader.encode("utf-8")
            (project/path).write_bytes(raw)
            rows.append(dict(path=path,id=number,properties=count,sha=hashlib.sha256(raw).hexdigest(),
                             name=tree["m_ParsedForm"]["m_Name"]))
            print("WATER_HOST_VALIDATED",number,json.dumps(proof,sort_keys=True),flush=True)
        (project/"request.json").write_text(json.dumps(dict(rows=rows)))
        print("WATER_STAGE",len(rows),"of",len(TARGETS),flush=True)
        need(rows,"no_admitted_programs")

def verify(project,decoder):
    rows=json.loads((project/"request.json").read_text())["rows"]
    need(len({r["id"] for r in rows})==len(rows),"duplicate_source")
    verified=[]
    for row in rows:
        number=row["id"]
        need(row["properties"]==TARGETS[number][1] and row["path"]=="Assets/w%d.shader"%number and
             hashlib.sha256((project/row["path"]).read_bytes()).hexdigest()==row["sha"],"asset_drift")
        try:
            verify_program = displacement.verify_bundle if number == 865 else decode_bundle
            proof=verify_program(project/"private"/("water%d"%number),row["name"],decoder)
            need(proof["execution_models"]==[0,4] and proof["all_referenced_spirv_validated"],"spirv")
            print("WATER_ANDROID_VERIFIED",number,row["sha"],json.dumps(proof,sort_keys=True))
            verified.append(number)
        except Exception as err:
            print("WATER_ANDROID_BLOCKED",number,failure(err))
    print("WATER_SUMMARY",json.dumps(dict(compiled=verified,expected=len(TARGETS),
          production=False,device_pixels=False)))
    need(set(verified)==set(TARGETS),"incomplete_android_batch")

if __name__=="__main__":
    cmd,a,b=sys.argv[1:]
    if cmd=="stage": stage(Path(a),Path(b))
    elif cmd=="verify": verify(Path(a),Path(b))
    else: raise SystemExit(2)
