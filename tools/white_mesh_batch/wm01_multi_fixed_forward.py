"""Select three explicit original ForwardBase pairs for a private draw candidate.
The material-saved keyword projection selects an eligible diagnostic pair;
it is NOT Unity runtime route selection. No authored shader body fallback.
"""
import copy,hashlib,json,re,unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_recovered_shadow_routes as base
from tools.white_mesh_batch import wm01_shadow_adapter_groups as audit
from tools.white_mesh_batch import wm01_multi_material_assembly as assembly
from tools.white_mesh_batch import wm01_direct_multi_unity_material_routes as prior
from tools.white_mesh_batch import wm01_direct_multi_route_layout as route
P=base.P;need=assembly.need
def history():
    assembly.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47474528341.json").read_text());s=a["stage"];q=a["observation"]
    need(a["run"]==47474528341 and a["job"]==145530724508 and a["head"]=="f262c5f7000b50334a631c180afce071ca50fc0e" and a["conclusion"]=="success" and a["authored_controls"]==4 and a["artifact"]["id"]==15913825808)
    need(s["source_owners_rehashed"] is True and s["multi_assembly_packet_ready"] is True and q["status"]=="OBSERVED_MULTI_MATERIAL_ASSEMBLY" and q["container_exact_address_matches"]==17 and q["texture_rows_exact"]==10 and q["material_rows_exact"]==3 and q["uv_slots_exact"]==27 and q["geometry"]["normalized_geometry_exact"] is True and q["prefab"]["ordered_material_pointers_exact"]==[True]*3 and q["original_shader_programs_installed"] is False)
def collect(tree):
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from scripts.w1_recover_depth_passes import stage_variants,variant_key,linked_program
    parsed=tree["m_ParsedForm"];tables=[records(s) for platform,s in decoded_platforms(tree) if platform==4];need(len(tables)==1);table=tables[0]
    passes=[(s,p) for s in parsed["m_SubShaders"] for p in s["m_Passes"]];sub,p=passes[0]
    need(p["m_Type"]==0 and [v.casefold() for k,v in p["m_State"]["m_Tags"]["tags"] if k.casefold()=="lightmode"]==["forwardbase"])
    distinct={};maps=[]
    for stage,field in ((1,"progVertex"),(0,"progFragment")):
        prog=p[field];mapping={}
        for bucket,ordinal,meta in stage_variants(prog):
            key=(bucket,variant_key(meta));need(key not in mapping)
            code,_=linked_program(meta,table,stage);ident=(stage,hashlib.sha256(code).hexdigest())
            need(type(code) is bytes and 0<len(code)<=base.domain.programs.MAX_PROGRAM_BYTES)
            distinct[ident]=code
            need(type(bucket) is int and 0<=bucket<len(prog["m_ParameterBlobIndices"]) and 0<=ordinal<len(prog["m_ParameterBlobIndices"][bucket]))
            idx=prog["m_ParameterBlobIndices"][bucket][ordinal];need(type(idx) is int and 0<=idx<len(table))
            mapping[key]=dict(ident=ident,parameter_index=idx)
        maps.append(mapping)
    v,f=maps;paired=sorted(v.keys()&f.keys(),key=repr);need(bool(paired))
    return parsed,sub,p,table,distinct,v,f,paired
def choose(parsed,paired,wants,*,nonbaseline):
    names=parsed["m_KeywordNames"];scope=set().union(*wants)
    observed=[{names[i] for i in route.keyword_key(k,len(names))} for k in paired]
    choices=[]
    for want in wants:
        eligible=[i for i,k in enumerate(observed) if k&scope==want and (i!=0 or not nonbaseline)]
        need(bool(eligible));choices.append(min(eligible,key=lambda i:(len(observed[i]),i)))
    need(len(set(choices))==len(choices))
    return choices
def fixed_shader(parsed,sub,p,slot,program,want):
    from scripts.w1_depth_shaderlab import tags,render_state
    props=parsed["m_PropInfo"]["m_Props"];need(len(props)==(16 if slot==0 else 27))
    flags=dict(zip(parsed["m_KeywordNames"],parsed["m_KeywordFlags"],strict=True))
    need(all(n in flags and flags[n] in (0,1) and re.fullmatch(r"[A-Za-z_]\w*",n) for n in want))
    decl=["#pragma "+("multi_compile_local" if flags[n]==1 else "multi_compile")+" __ "+n for n in sorted(want)]
    # Keep the exact selected body independent of keyword macros; this shader
    # is explicitly a fixed-route test, never a production route router.
    needle="#pragma use_dxc vulkan";need(program.count(needle)==1)
    program=program.replace(needle,"\n".join([needle,*decl]),1)
    state=copy.deepcopy(p["m_State"]);need(state["m_LOD"] in (0,sub["m_LOD"]));state["m_LOD"]=0
    name=f"Hidden/WM01/FixedForwardSlot{slot}"
    raw=("\n".join(["// source-derived FIXED ROUTE diagnostic only",f'Shader "{name}" {{',"Properties {",*[assembly.repair.serialize_row(parsed,x) for x in props],"}","SubShader {","LOD "+str(sub["m_LOD"]),tags(sub["m_Tags"]),"Pass {",render_state(state,allow_selective_color_mask=True),program,"}","}","}"])+"\n").encode()
    return raw,dict(ordinal=slot,name=name,sha256=assembly.layout.digest(raw),properties=props,source_pass=0,expected_lod=sub["m_LOD"],expected_pass_type=p["m_Type"],saved_keywords=sorted(want),declared_keyword_flags={n:flags[n] for n in want})
def recover(tree,slots,wants,root,out):
    from scripts.w1_recover_graphics_programs import translate
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    parsed,sub,p,table,distinct,v,f,paired=collect(tree)
    # Use the same deterministic nonbaseline selection as the previously
    # built material-projection sample for the two additional materials.
    choices=choose(parsed,paired,wants,nonbaseline=slots[0]!=0)
    from tools.white_mesh_batch.active_scene_distinct_shader import COUNTS
    need(len(paired)==(80 if slots[0]!=0 else COUNTS[0]))
    results=[]
    for slot,want,j in zip(slots,wants,choices,strict=True):
        k=paired[j];vr,fr=v[k],f[k];work=root/f"fixed-forward-{slot}";work.mkdir(mode=0o700)
        dirs={ident:work/f"program-{i}" for i,ident in enumerate(sorted({vr["ident"],fr["ident"]}))}
        for ident,folder in dirs.items():
            _,flags=base.domain.programs.translate_one((ident,distinct[ident]),folder,translate);need(all(flags))
        layouts={}
        for i in {vr["parameter_index"],fr["parameter_index"]}:
            d={};parse_parameter_blob(table[i][1],private_layout=d);layouts[i]=d
        bound=work/"bound";bound.mkdir(mode=0o700)
        a=base.param.stage_result((0,0,1,k,vr,p),layouts,dirs,bound);b=base.param.stage_result((1,0,0,k,fr,p),layouts,dirs,bound)
        need(a["accepted"] and b["accepted"] and base.param.pair_result(vr,fr,a,b,dirs,bound)["accepted"])
        composed=work/"composed";composed.mkdir(mode=0o700)
        c=base.compose.combined_pair((0,(0,vr,fr,a,b)),dirs,bound,composed,pinned_varyings=True)
        need(base.pinned.exact_interstage(c) and all(c[z] for z in ("vertex_io_locations_exact","fragment_io_locations_exact","vertex_resource_names_types_exact","fragment_resource_names_types_exact")))
        folder=composed/"pair-0000";program=base.sample.program((folder/"combined.hlsl").read_text())
        raw,row=fixed_shader(parsed,sub,p,slot,program,want)
        (P/f"layout{slot}.shader").write_bytes(raw)
        row["modules"]={str(model):audit.signature(folder/(suffix+".spv")) for model,suffix in ((0,"vert"),(4,"frag"))}
        results.append(row)
        out.setdefault("fixed_forward_route_selection",[]).append(dict(slot=slot,pass_ordinal=0,eligible_domain_pairs=len(paired),selected_ordinal=j,selected_enabled_keyword_count=len(route.keyword_key(k,len(parsed["m_KeywordNames"]))),saved_keyword_count=len(want),offline_both_stages_exact=True))
    return results
def capture(a,root,paths,records,rows,materials,shader,out):
    import UnityPy
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from tools.white_mesh_batch import wm01_direct_multi_closure as closure
    assembly.capture(a,root,paths,records,rows,materials,shader,out)
    q=P/"direct-native";packet=json.loads((q/"materials.json").read_text());refs=[tuple(x) for x in closure.select_multi(rows,materials)["material_refs"]]
    files={}
    def file(n):
        if n not in files:files[n]=UnityPy.load(str(paths[n])).file
        return files[n]
    keys=[]
    for k in refs:
        t=file(k[0]).objects[k[1]].read_typetree();keys.append(resolve_pointer(k[0],[x.path for x in file(k[0]).externals],t["m_Shader"]))
    need(keys[0]==shader and keys[1]==keys[2]!=keys[0])
    m=packet["materials"];desc=[]
    for slots,key in (([0],keys[0]),([1,2],keys[1])):
        obj=file(key[0]).objects[key[1]];need(obj.type.name=="Shader")
        desc.extend(recover(obj.read_typetree(),slots,[set(m[i]["keywords"]) for i in slots],root,out))
    need([x["ordinal"] for x in desc]==[0,1,2])
    for i,raw,name in ((3,audit.cal.authored_shader("dxc"),"Hidden/WM01/BindingCalibration/dxc"),(4,audit.shared.source("dxc"),"Hidden/WM01/SharedSampler/dxc")):
        (P/f"layout{i}.shader").write_bytes(raw)
        desc.append(dict(ordinal=i,name=name,sha256=assembly.layout.digest(raw),properties=[],control=True))
    p=json.loads((P/"assembly.json").read_text());p["shaders"]=desc;p["fixed_forward_diagnostic_only"]=True
    (P/"assembly.json").write_text(json.dumps(p,sort_keys=True)+"\n")
    out.update(fixed_forward_candidates=3,fixed_forward_offline_exact=3,fixed_forward_controls=2,multi_assembly_authored_layout_only=False,fixed_forward_engine_route_selected=False)
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_no_fallback(self):
        # Source selection must not accept an absent material projection.
        from unittest.mock import patch
        with patch.object(route,"keyword_key",return_value=()):
            with self.assertRaises(ValueError):choose({"m_KeywordNames":["X"]},["a"],[{"X"}],nonbaseline=False)
    def test_choose(self):
        from unittest.mock import patch
        with patch.object(route,"keyword_key",side_effect=lambda k,n:k):
            self.assertEqual(choose({"m_KeywordNames":["A","B"]},[(),(0,1),(0,)], [{"A"}],nonbaseline=True),[2])
