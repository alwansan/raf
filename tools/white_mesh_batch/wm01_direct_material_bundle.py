"""Source-derived material packet with independent compiled-object verification.
Only source values and typed native pointer routes; no same-export claim.
"""
import json,math,struct
from pathlib import Path
from tools.white_mesh_batch import wm01_direct_source_cohort as direct
from tools.white_mesh_batch import wm01_direct_native_bundle as native
from tools.white_mesh_batch.bundle_material_refs import bundle_texenvs,signed_pptr,uv_bits,exact_local

def native_history():
    direct.android_shader_history()
    from tools.white_mesh_batch.wm01_direct_shader_bundle import stage_gate
    a=json.loads(Path("clients/WHITE_MESH/actual-47389644695.json").read_text());o=a["observation"]
    direct.need(a["run"]==47389644695 and a["job"]==145239236724 and a["head"]=="5fb646ab42b3ace418215fedc9f5c5da45582609" and a["conclusion"]=="success" and a["authored_controls"]==18 and a["artifact"]["id"]==15870815413
        and o["status"]=="OBSERVED_WM01_INDEPENDENT_SOURCE_ANDROID_NATIVE_BUNDLE" and o["android_shader_bundle_verified"] is True and o["source_native_texture_bundle_verified"] is True
        and o["native_texture_rows_exact"]==12 and o["compressed_mip_levels_exact"]==134 and o["native_raw_bytes_exact"]==17476520
        and len(o["native_texture_observations"])==12 and all(x["geometry_exact"] is True and x["sampler_exact"] is True and x["all_compressed_mips_exact"] is True for x in o["native_texture_observations"])
        and all(o[k] is False for k in ("same_export_identity_verified","original_material_bundle_verified","original_mesh_bundle_verified","android_runtime_draw_verified","game_runtime","XAPK")),"direct_native_history")
    stage_gate(a["stage"],"47389644695-1")

def signed_bits(v):
    direct.need(type(v) in (int,float) and math.isfinite(v),"direct_material_source_schema")
    return struct.unpack("<i",struct.pack("<f",v))[0]

def numeric(t):
    from tools.gt_distinct_rank_candidate import audit as candidate
    p=candidate.prior;v=t["m_SavedProperties"]
    direct.need(type(v) is dict and {"m_Colors","m_Floats","m_Ints"}<=set(v),"direct_material_source_schema")
    return dict(colors=[dict(name=k,bits=[signed_bits(c) for c in vs]) for k,vs in sorted(candidate.normalize_colors(v["m_Colors"]).items())],
        floats=[dict(name=k,bits=struct.unpack("<i",x)[0]) for k,x in sorted(p.scalar_map(v["m_Floats"],False,False).items())],
        ints=[dict(name=k,value=x) for k,x in sorted(p.scalar_map(v["m_Ints"],False,True).items())])

def state(t):
    # These exact scalar material states are part of the diagnostic packet.
    # Tags, disabled passes, and other serialization metadata are NOT claimed.
    fields=("m_CustomRenderQueue","m_LightmapFlags","m_EnableInstancingVariants","m_DoubleSidedGI")
    direct.need(all(k in t and type(t[k]) in (int,bool) for k in fields),"direct_material_source_schema")
    q,l,i,d=(t[k] for k in fields)
    direct.need(type(q) is int and -1<=q<=5000 and type(l) is int and 0<=l<=7 and i in (0,1) and d in (0,1),"direct_material_source_schema")
    return dict(custom_queue=q,lightmap_flags=l,instancing=bool(i),double_sided_gi=bool(d))

def source_row(t,owner,ext,slots):
    from scripts.w1_probe_original_shader_links import resolve_pointer
    from tools.gt_top_original_renderer import probe
    rows=[]
    for name,((fid,pid),uv) in sorted(slots.items()):
        target=resolve_pointer(owner,ext,{"m_FileID":fid,"m_PathID":pid}) if pid else None
        direct.need((pid!=0)==(target is not None) and (pid!=0 or fid==0),"direct_material_source_schema")
        rows.append(dict(name=name,target=target,uv_bits=uv_bits(uv)))
    return dict(slots=rows,keywords=sorted(probe.keywords(t)),**numeric(t),**state(t))

def packet_gate(q,run,candidate_sha):
    direct.need(q["run_id"]==run and q["candidate_sha256"]==candidate_sha and len(q["materials"])==5,"direct_material_packet")
    rows=q["materials"];slots=[s for x in rows for s in x["slots"]]
    direct.need(len(slots)==45 and sum(s["texture"]==-1 for s in slots)==16
        and {s["texture"] for s in slots if s["texture"]!=-1}==set(range(12))
        and all(type(s["texture"]) is int and -1<=s["texture"]<12 and len(s["uv_bits"])==4 and all(type(b) is int and -2**31<=b<2**31 for b in s["uv_bits"]) for s in slots),"direct_material_packet")
    for x in rows:
        direct.need(len(x["slots"])==9 and all(len(z)==len({s["name"] for s in z}) for z in (x["slots"],x["colors"],x["floats"],x["ints"]))
            and x["keywords"]==sorted(set(x["keywords"])),"direct_material_packet")

def stage_materials(q,rows,targets,run,out):
    p=Path("gt-rank2-bundle-project")
    for x in rows:
        for s in x["slots"]:
            target=s.pop("target");s["texture"]=-1 if target is None else targets.index(target)
    packet=dict(run_id=run,candidate_sha256=native.sha(q.parent/"candidate.shader"),materials=rows)
    packet_gate(packet,run,packet["candidate_sha256"])
    (q/"materials.json").write_text(json.dumps(packet,sort_keys=True)+"\n")
    path=p/"Assets/Editor/Rank2BundleShaderValidation.cs";s=path.read_text()
    old="var nativePaths=DirectNativeTextures.Stage(privateRoot,result.runId,result.candidateSha256);"
    direct.need(s.count(old)==1,"direct_material_packet")
    s=s.replace(old,old+"\n                var materialPaths=DirectSourceMaterials.Stage(privateRoot,result.runId,result.candidateSha256,shader,nativePaths);")
    old=".Concat(nativePaths).ToArray()";direct.need(s.count(old)==1,"direct_material_packet")
    s=s.replace(old,".Concat(nativePaths).Concat(materialPaths).ToArray()")
    old='.Concat(Enumerable.Range(0,12).Select(i=>"wm01_native"+i)).ToArray()';direct.need(s.count(old)==1,"direct_material_packet")
    s=s.replace(old,'.Concat(Enumerable.Range(0,12).Select(i=>"wm01_native"+i)).Concat(Enumerable.Range(0,5).Select(i=>"wm01_material"+i)).ToArray()')
    path.write_text(s);(p/"Assets/Editor/DirectSourceMaterials.cs").write_bytes(Path(__file__).with_name("Wm01DirectSourceMaterials.cs").read_bytes())
    out.update(source_material_stage_ready=True,source_material_stage_rows=5,source_material_stage_slots=45,
        source_material_numeric_counts={k:sum(len(x[k]) for x in rows) for k in ("colors","floats","ints")})

def verify_materials(a,stage,out,assets):
    from tools.gt_top_original_renderer import probe
    q=a.bundle_private/"direct-native";packet=json.loads((q/"materials.json").read_text())
    packet_gate(packet,a.run_id,native.sha(a.bundle_private/"candidate.shader"))
    direct.need(stage["source_material_stage_ready"] is True and stage["source_material_stage_rows"]==5 and stage["source_material_stage_slots"]==45,"direct_material_stage")
    rows=[];out["source_material_observations"]=rows
    for i,x in enumerate(packet["materials"]):
        obj=assets[f"wm01_material{i}"];t=obj.read_typetree();saved=bundle_texenvs(t["m_SavedProperties"]["m_TexEnvs"])
        expected={s["name"]:s for s in x["slots"]}
        sh=exact_local(obj,signed_pptr(t["m_Shader"]),assets["wm01_shader"])
        keys=set(saved)==set(expected);nonnull=null=uv=0
        for k in set(saved)&set(expected):
            ptr,transform=saved[k];s=expected[k];uv+=uv_bits(transform)==s["uv_bits"]
            if s["texture"]==-1:null+=ptr==(0,0)
            else:nonnull+=exact_local(obj,ptr,assets[f"wm01_native{s['texture']}"])
        nums=numeric(t);nums_exact=all(nums[k]==x[k] for k in nums)
        st=state(t);state_exact=all(st[k]==x[k] for k in st)
        kw=sorted(probe.keywords(t))==x["keywords"]
        rows.append(dict(ordinal=i,shader_exact=sh,slot_keys_exact=keys,nonnull_exact=nonnull,null_exact=null,uv_exact=uv,numeric_exact=nums_exact,keywords_exact=kw,scalar_state_exact=state_exact,
            accepted=sh and keys and uv==nonnull+null==len(expected)==len(saved) and nums_exact and kw and state_exact))
    direct.need(len(rows)==5 and all(x["accepted"] for x in rows) and sum(x["nonnull_exact"] for x in rows)==29 and sum(x["null_exact"] for x in rows)==16 and sum(x["uv_exact"] for x in rows)==45,"direct_material_bundle")
    out.update(source_derived_material_bundle_verified=True,source_material_rows_exact=5,source_material_nonnull_edges_exact=29,source_material_null_edges_exact=16,source_material_uv_slots_exact=45,source_material_saved_numeric_and_keywords_exact=True,
        source_material_selected_scalar_state_exact=True,full_original_material_serialization_exact=False)
