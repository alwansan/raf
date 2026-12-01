"""Exact expanded source-to-export cohort, private Native scene consumer.

Reauthenticate only the two extra serialized Mesh owners, one mesh stream,
and the already proved three textures. Verify 92 active source/export links,
12 unique geometry contracts, then actual native B in the same export; draw
11 newly covered meshes with diagnostic controls. Restore PNG/material and
all copied scene/mesh/meta bytes. No gameplay, original lighting or Android.
"""
import argparse,contextlib,json,re,struct,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_distinct_rank_owner_closure import audit as owners
from tools.gt_distinct_rank_scene_draw import audit as draw
from tools.gt_distinct_rank_material_admission import audit as adm
from tools.gt_distinct_rank_admission_probe import audit as probe
from tools.gt_distinct_rank_texture_closure import audit as closure
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_distinct_rank_mip_import import audit as mip
from tools.gt_top_engine_mip_import import audit as base
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import prestage,probe as resources
from tools.gt_active_dummy_graphs import audit as active,trace_contract
from tools.gt_original_light_hierarchy.audit import Graph
from scripts import gt_verify_original_mesh_export as geo
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.restore_builtin_shaders import exported_shader_identity
HERE=Path(__file__).parent
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46582394632.json")
PREP="OBSERVED_RANK2_ALL_ACTIVE_SOURCE_GEOMETRY"
STATUS="OBSERVED_RANK2_EXPANDED_NATIVE_SCENE_COHORT"
PHASES=("entry","environment","guard","stage","native_B","census_B","draw_B","rollback_A","census_A","complete")
need=base.need

def history():
    h=json.loads(HISTORY.read_text());r=h["actual_report"]
    need(h["run"]==46582394632 and h["head"]=="f14c84707fc96a9d7cd8090edce2a3003cca96c8"
        and h["conclusion"]==h["plan_conclusion"]==h["runner_conclusion"]==h["documentation_plan_conclusion"]=="success"
        and h["eight_source_controls_success"] is True and r["status"]==owners.STATUS
        and r["typed_active_mesh_slots"]==92 and r["new_typed_active_mesh_slots"]==90 and r["remaining_active_slots_untyped"]==0
        and r["distinct_typed_meshes"]==12 and r["distinct_active_materials"]==1
        and r["additional_owners_authenticated"]==2 and r["additional_owner_bytes_authenticated"]==467520
        and r["distinct_unstaged_mesh_stream_providers"]==1 and r["unstaged_mesh_stream_provider_bytes"]==96576
        and r["geometry_slot_counts"]=={"source_bytes_authenticated":51,"stream_not_staged":41}
        and r["original_renderer_draw_verified"] is False,"owner_receipt")
    owners.history();draw.history();adm.history();adm.observer_history()

def geometry_bytes(v):
    # Original packed binary32 metadata and bind poses are bytes, not JSON
    # numbers: retain exact bits, including negative zero, in the commitment.
    if type(v) is bytes:return {"__private_exact_bytes__":v.hex()}
    raise TypeError("unexpected_geometry_commitment_type")

def canonical(x):return base.digest(json.dumps(x,sort_keys=True,separators=(",",":"),default=geometry_bytes,allow_nan=False).encode())

def write_input_marker(private,run):
    base.dump(private/"input.json",dict(run_id=run,scope="expanded_rank2_native_scene_cohort",
        binding_sha256=base.digest((private/"binding.json").read_bytes()),
        cohort_sha256=base.digest((private/"cohort.json").read_bytes())))

def check_input_marker(private,run):
    m=json.loads((private/"input.json").read_text())
    need(m==dict(run_id=run,scope="expanded_rank2_native_scene_cohort",
        binding_sha256=base.digest((private/"binding.json").read_bytes()),
        cohort_sha256=base.digest((private/"cohort.json").read_bytes())),"input_commitment")

def census(a):
    p={};counts={}
    report=owners.original.load_original(a.original,a.manifest,private_slot_counts=counts,private_source_graph=p)
    sh=owners.variants.select_scene_shader(counts,report,"vegetation",get_tree=owners.variants.authenticated_shader_reader(a.original))
    pins=dict(owners.PIN);pins.update({k:owners.SHADER_OWNERS[k] for k in (*owners.original.SHADER_OWNERS_SELECTED,"globalgamemanagers.assets")})
    src=closure.SelectedSource(a);states=Counter();groups=defaultdict(list);rows=[]
    edges=[e for e in p["edges"] if p["materials"].get(e[3])==sh]
    need(len(edges)==121,"source_population")
    for scene in owners.PIN:
        es=[e for e in edges if e[0]==scene]
        if not es:continue
        file=src.file(scene);g=Graph(list(file.objects.values()));ext=[x.path for x in file.externals]
        for _,rid,cls,mat in es:
            state,owner=active.context(g,rid);states[state]+=1
            if state!="active":continue
            need(cls=="MeshRenderer","source_population")
            k=owners.typed_keys(g,scene,owner,rid,mat,ext)
            groups[k[3][1]].append(k);rows.append(k)
        src.cache.pop(scene,None)
    rows.sort()
    need(states=={"active":92,"hierarchy_inactive":29} and len(rows)==len({k[0] for k in rows})==92
         and len({k[2] for k in rows})==1 and len({k[3] for k in rows})==12
         and sum(len(v) for o,v in groups.items() if o in pins)==2,"source_population")
    old={k[3] for k in rows if k[3][1] in pins};need(len(old)==1,"old_mesh_population")
    mat=rows[0][2][1:]
    return src,sh,mat,p["material_trees"][mat],rows,groups,pins,next(iter(old))

def selected_providers(src,groups,pins):
    selected=owners.selection(owners.owner_plan(groups,pins,src.records))
    more=[(o,rec) for o,_,rec,state in selected if state=="selected"]
    need(len(selected)==3 and len(more)==2 and sum(x[1][1] for x in more)==467520
        and all(s in ("selected","base") for _,_,_,s in selected),"owner_plan_drift")
    return more

def geometry(a,src,rows,*,acquire):
    meshes=sorted({k[3] for k in rows})
    trees={};streams={};stream_meshes=set()
    for k in meshes:
        t=src.obj(k[1:],"Mesh").read_typetree()
        name,off,n=geo.source_stream_descriptor(t["m_StreamData"])
        if n:
            rec=src.records.get(prestage.exact_rel(name))
            need(rec is not None and off+n<=rec[1],"mesh_stream_extent")
            streams[name]=rec
            stream_meshes.add(k)
        trees[k]=t
    need(len(streams)==1 and sum(v[1] for v in streams.values())==96576
         and len(stream_meshes)==5 and sum(k[3] in stream_meshes for k in rows)==41,"mesh_stream_drift")
    if acquire:
        for name in streams:src.acquire(name)
    result={}
    for k,t in trees.items():
        g=geo.source_geometry(t,a.original/"Raft_Data",src.records,set())
        need(len(g)==10 and g["vertex_count"]>0 and g["vertex_buffer"][0]>0 and g["index_buffer"][0]>0,"source_mesh_geometry")
        result[k]=g
    return result

def textures(a,src,mat,tree,*,acquire):
    out=[]
    for i,k in enumerate(sorted(closure.texture_targets(src,mat,tree))):
        t,tex,raw,storage=closure.payload(a,src,k,acquire=acquire)
        fmt=t["m_TextureFormat"];w=t["m_Width"];h=t["m_Height"];n=t["m_MipCount"]
        route=base.route(fmt,t.get("m_LightmapFormat"),t.get("m_ColorSpace"))
        need((w,h,n,fmt)==(1024,1024,11,12) and len(raw)==1398128
             and t.get("m_MipsStripped",0) in (None,0) and t.get("m_TextureDimension")==2 and t.get("m_ImageCount")==1
             and route in ("bc3_color","bc3_normal"),"texture_source_chain")
        out.append((k,t,raw,route))
    need(sorted(x[3] for x in out)==["bc3_color","bc3_color","bc3_normal"],"texture_source_chain")
    return out

def commitment(sh,mat,rows,old,geoms,tex):
    return dict(schema=1,shader=list(sh),material=list(mat),rows=[[list(x) for x in k] for k in rows],old_mesh=list(old),
        geometry=[dict(key=list(k),digest=canonical(geoms[k])) for k in sorted(geoms)],
        texture=[dict(key=list(k),digest=base.digest(raw),route=route) for k,t,raw,route in tex])

def prepare(a,out):
    history();need(not a.plan.exists() and not a.plan.is_symlink(),"fresh_private_plan")
    out["phase"]="source_owner_closure"
    src,sh,mat,tree,rows,groups,pins,old=census(a)
    more=selected_providers(src,groups,pins)
    for o,rec in more:src.acquire(o)
    out.update(source_active_slots=92,source_unique_meshes=12,additional_mesh_owner_bytes=467520,additional_mesh_owners=2)
    out["phase"]="source_mesh_stream_closure"
    geoms=geometry(a,src,rows,acquire=True)
    out.update(source_meshes_geometry_authenticated=12,source_active_geometry_slots=92,additional_mesh_stream_bytes=96576,additional_mesh_stream_providers=1)
    out["phase"]="reauthenticate_previous_texture_chains"
    tex=textures(a,src,mat,tree,acquire=True)
    p=commitment(sh,mat,rows,old,geoms,tex)
    with a.plan.open("x",encoding="utf8") as file:json.dump(p,file,sort_keys=True)
    out.update(status=PREP,phase="complete",source_texture_chains=3,all_active_mesh_source_bytes_verified=True,texture_top_or_gpu_experiment_replayed=False)

def check_trace(a,sh,mat,rows,tree,out):
    w,b,r=[json.loads(p.read_text()) for p in (a.w1,a.b02,a.renderer_trace)]
    trace_contract.check(w,b,r)
    mt=graph.trace_map(w,{21,48});rr=graph.trace_map(r,{23,33,43});tx=graph.trace_map(b,{28})
    sf,sg,kind=mt[(48,*sh)];need(sf==4800000 and kind=="3","shader_trace")
    mk=graph.native_key(mt[(21,*mat)])
    cases=[];missing=0
    for k in rows:
        if not all(k[i] in (rr if i!=2 else mt) for i in range(4)):
            missing+=1;continue
        ek=tuple(graph.native_key((rr if i!=2 else mt)[k[i]]) for i in range(4))
        cases.append((2,k[0][1:],ek,tree,sg))
    good,bad=active.join_exact_candidates(a.project,cases)
    out.update(same_export_instance_verified=True,trace_linked_active_slots=len(cases),trace_missing_active_slots=missing,
        same_export_exact_active_slots=len(good),same_export_bad_active_slots=sum(bad.values()))
    need(len(cases)==len(good)==92 and not missing and not bad and len({x[2][0] for x in cases})==92,"same_export_graphs")
    mapped={x[1]:x[2] for x in cases}
    need(all(k[2]==mk for k in mapped.values()) and len({k[3] for k in mapped.values()})==12,"export_population")
    return mapped,mk,sg,sf,tx

def mesh_row(src):
    n=src["vertex_count"];vb,vs=src["vertex_buffer"];ib,ix=src["index_buffer"]
    streams={c[0] for c in src["vertex_channels"] if c[3]}
    need(n>0 and vb>0 and vb%n==0 and ib>0 and len(src["submesh_ranges"])==1
        and src["submesh_ranges"][0][2]==0 and streams=={0} and src["index_format"] in (0,1),"mesh_descriptor")
    return dict(vertex_count=n,vertex_bytes=vb,vertex_sha=vs,index_bytes=ib,index_sha=ix,index_format=src["index_format"],mesh_stride=vb//n)

def choose_reps(rows,old):
    first={}
    for i,k in enumerate(rows):first.setdefault(k[3],i)
    need(len(first)==12 and old in first,"representative_population")
    return [first[k] for k in sorted(first) if k!=old]

def stage(a,out):
    history()
    need(not a.private.exists() and not a.unity_project.exists(),"fresh_private_project")
    pre=json.loads(a.pre_receipt.read_text())
    need(pre["status"]==PREP and pre["source_meshes_geometry_authenticated"]==12 and pre["source_active_geometry_slots"]==92,"source_prestage")
    src,sh,mat,tree,rows,groups,pins,old=census(a)
    selected_providers(src,groups,pins)
    geoms=geometry(a,src,rows,acquire=False);tex=textures(a,src,mat,tree,acquire=False)
    need(commitment(sh,mat,rows,old,geoms,tex)==json.loads(a.plan.read_text()),"source_commitment")
    out["phase"]="same_export_active_graphs"
    mapped,mk,sg,sf,tx=check_trace(a,sh,mat,rows,tree,out)
    guids={sg,mk[0]}|{k[0] for v in mapped.values() for k in v}
    links={}
    idx=resources.file_index(a.project,guids);need(set(idx)==guids,"export_population")
    mp=idx[mk[0]][0];sp=idx[sg][0]
    need(mp.suffix==".mat" and sp.suffix==".shader","export_population")
    exp=candidate.typed_material(resources.document(mp,mk[1],21))
    saved=sorted(graph.keywords(tree))
    need(saved==sorted(graph.keywords(exp)) and all(x["status"]=="MATCH" for x in candidate.value_observations(tree,exp).values()),"material_values")
    orig=normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"]);actual=normalize_texenvs(exp["m_SavedProperties"]["m_TexEnvs"],exported=True)
    need(set(orig)==set(actual) and len(orig)==4,"texture_links")
    for name in sorted(orig):
        z=resources.check_texture_slot(orig[name],actual[name],mat[0],mk[0],src.resolve,tx)
        if z is not None:
            k,ptr,kind=z;need(k not in links and ptr[1]==2800000 and kind==3,"texture_links");links[k]=ptr
    need(set(links)=={x[0] for x in tex} and len({x[0] for x in links.values()})==3,"texture_links")
    guids.update(x[0] for x in links.values())
    idx=resources.file_index(a.project,guids);need(set(idx)==guids,"export_population")
    out["phase"]="same_export_geometry"
    meshmap={}
    for k in rows:
        xk=mapped[k[0][1:]][3]
        need(meshmap.setdefault(k[3],xk)==xk,"mesh_alias")
    need(len(meshmap)==len(set(meshmap.values()))==12,"mesh_alias")
    diffs=Counter();matches=0;descriptors={};descriptor_blocks=0
    for k,xk in sorted(meshmap.items()):
        path=idx[xk[0]][0]
        need(path.suffix==".asset","mesh_storage")
        diff,_=geo.compare_geometry(geoms[k],geo.export_geometry(path,xk[1]))
        if diff:diffs.update(diff)
        else:matches+=1
        try:descriptors[k]=mesh_row(geoms[k])
        except base.Failure:descriptor_blocks+=1
    out.update(source_to_export_geometry_meshes_exact=matches,source_to_export_geometry_slots_exact=sum(k[3] in descriptors for k in rows) if matches==12 else None,
        geometry_mismatch_fields=dict(diffs),runtime_mesh_descriptor_blocks=descriptor_blocks,
        all_active_export_graphs_exact=True,material_values_and_uv_exact=True)
    need(matches==12 and not diffs and descriptor_blocks==0,"mesh_export_geometry")
    out["phase"]="prepare_private_candidate_and_scene_cohort"
    a.private.mkdir(mode=0o700);ed=a.unity_project/"Assets/Editor";ed.mkdir(parents=True)
    b,c=probe.observer_sources()
    (ed/"MipImportValidation.cs").write_text(b)
    need(c.count("public static void Run(){")==1,"editor_anchor")
    (ed/"Rank2MaterialAdmission.cs").write_text(c.replace("public static void Run(){","public static void UnusedRankAdmissionRun(){"))
    s=(draw.HERE/"Rank2SceneDraw.cs").read_text();need(s.count("public static void Run(){")==1,"editor_anchor")
    (ed/"Rank2SceneDraw.cs").write_text(s.replace("public static void Run(){","public static void UnusedRankSceneRun(){"))
    (ed/"Rank2ExpandedCohort.cs").write_bytes((HERE/"Rank2ExpandedCohort.cs").read_bytes())
    for rel,data in {"Packages/manifest.json":b'{"dependencies":{}}\n',"ProjectSettings/ProjectVersion.txt":b"m_EditorVersion: 2021.3.45f2\n",
        "ProjectSettings/ProjectSettings.asset":b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!129 &1\nPlayerSettings:\n  m_ObjectHideFlags: 0\n  serializedVersion: 26\n  companyName: GTValidation\n  productName: GTExpandedRank2\n  m_ActiveColorSpace: 1\n"}.items():
        p=a.unity_project/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    snapshot=mip.protect(a.project,[p for path,_ in idx.values() for p in (path,path.with_name(path.name+".meta"))])
    cfg=dict(run_id=a.run_id,items=[],slots=[],saved_keywords=saved,protected=snapshot)
    labels={}
    for i,(k,t,raw,route) in enumerate(tex):
        guid,fid=links[k];path,meta=idx[guid];need(path.suffix.lower()==".png" and len(re.findall(r"(?m)^TextureImporter:[ \t]*$",meta))==1,"texture_storage")
        png=path.read_bytes();mb=path.with_name(path.name+".meta").read_bytes()
        label=mip.LABELS[i];labels[guid]=label;names=(label+".raw",label+".png.bytes",label+".meta.bytes")
        for name,buf in zip(names,(raw,png,mb),strict=True):(a.private/name).write_bytes(buf)
        cfg["items"].append(dict(label=label,format=12,width=1024,height=1024,mips=11,srgb=t["m_ColorSpace"]==1,
            raw_file=names[0],raw_sha256=base.digest(raw),png_file=names[1],meta_file=names[2],
            png_sha256=base.digest(png),meta_sha256=base.digest(mb),asset_path="Assets/GTSource/%d/"%i+path.name,
            guid=guid,file_id=fid,source_sampler=base.source_sampler(t),material_link_enabled=False,levels=[]))
    for name,(ptr,uv) in sorted(actual.items()):
        fid,guid,kind=ptr
        if not fid:need(guid=="0"*32 and kind==0,"texture_links")
        else:need(fid==2800000 and kind==3 and guid in labels,"texture_links")
        cfg["slots"].append(dict(name=name,label=labels.get(guid,""),is_null=fid==0,uv_bits=adm.uv_bits(uv)))
    with tempfile.TemporaryDirectory(prefix="gt-rank2-expanded-",dir=a.out.parent) as tmp:
        raw,passes=adm.recover(a,sh,src.file,Path(tmp),out)
    old_shader=sp.read_bytes().decode("utf-8-sig")
    need("//DummyShaderTextExporter" in old_shader and "//DummyShaderTextExporter" not in raw.decode()
        and exported_shader_identity(old_shader)==exported_shader_identity(raw.decode()) is not None,"shader_name")
    cfg["passes"]=passes;cfg["shader"]=adm.blob(a.private,sp,"Assets/GTLink/Shader/"+sp.name,sg,sf,"candidate",raw)
    cfg["material"]=adm.blob(a.private,mp,"Assets/GTLink/Material/"+mp.name,mk[0],mk[1],"original-material")
    fixed=adm.patch_three(mp.read_bytes(),list(labels))
    cfg["fixed_sha256"]=base.digest(fixed);(a.private/"native-material.bytes").write_bytes(fixed)
    base.dump(a.private/"binding.json",cfg)
    spc=dict(run_id=a.run_id,meshes=[],scenes=[],graphs=[],mesh_indices=[],representatives=choose_reps(rows,old))
    mesh_indices={}
    for i,(k,xk) in enumerate(sorted(meshmap.items())):
        mesh_indices[k]=i
        path=idx[xk[0]][0]
        # Physical GUID may not alias another native Mesh asset.
        need(sum(v[0]==xk[0] for v in meshmap.values())==1,"mesh_asset_alias")
        spc["meshes"].append(dict(mesh=draw.private_blob(a.private,path,f"Assets/GTLink/Mesh/Mesh{i}.asset",xk[0],xk[1],f"mesh-{i}",64*1024*1024),**descriptors[k]))
    wanted={}
    for v in mapped.values():
        rk,fk,_,_=v;need(rk[0]==fk[0],"scene_graph");wanted.setdefault(rk[0],set()).update((rk[1],fk[1]))
    docs=graph.actual_docs(a.project,wanted);scene_indices={}
    for i,k in enumerate(rows):
        rk,fk,_,_=mapped[k[0][1:]];rd=docs[rk][1];fd=docs[fk][1]
        owner=graph.actual_key(rd["m_GameObject"],rk[0])
        need(owner==graph.actual_key(fd["m_GameObject"],fk[0]) and owner[0]==rk[0],"scene_graph")
        if rk[0] not in scene_indices:
            path=idx[rk[0]][0];need(path.suffix==".unity","scene_graph")
            j=len(spc["scenes"]);scene_indices[rk[0]]=j
            spc["scenes"].append(draw.private_blob(a.private,path,f"Assets/GTLink/Scene/Scene{j}.unity",rk[0],0,f"scene-{j}",128*1024*1024))
        spc["graphs"].append(dict(graph_index=i,scene_index=scene_indices[rk[0]],renderer_id=str(rk[1]),filter_id=str(fk[1]),owner_id=str(owner[1]),**draw.source_context(src.file,k)))
        spc["mesh_indices"].append(mesh_indices[k[3]])
    need(1<=len(spc["scenes"])<=6 and len(spc["graphs"])==92 and len(spc["representatives"])==11,"scene_population")
    base.dump(a.private/"cohort.json",spc)
    write_input_marker(a.private,a.run_id);check_input_marker(a.private,a.run_id)
    need(mip.protection_matches(a.project,snapshot),"protected_export_changed")
    out.update(status="PREPARED_ONLY",phase="complete",same_export_exact_active_slots=92,source_to_export_geometry_meshes_exact=12,
        source_to_export_geometry_slots_exact=92,source_scenes=len(spc["scenes"]),planned_new_mesh_representative_draws=11,
        planned_captures=66,source_texture_chains=3,protected_export_files=len(snapshot),native_conversion_private_only=True)

def checkpoints(private,run):
    found=[]
    for p in PHASES:
        f=private/("checkpoint-cohort-"+p)
        if f.is_file():
            need(f.stat().st_size<=256 and f.read_text()==run+"\ncohort-"+p+"\n","checkpoint_run")
            found.append(p)
    regular=tuple(p for p in found if p!="rollback_A")
    seq=tuple(p for p in PHASES if p!="rollback_A")
    need(regular==seq[:len(regular)] and ("rollback_A" not in found or "native_B" in found) and ("census_A" not in found or "rollback_A" in found),"checkpoint_order")
    return found

def view(private,g,v):
    frames={k:draw.read_frame(private/f"scene-{g}-B-{v}-{k}.f32") for k in draw.FRAMES}
    need(frames["source"][0]==frames["repeat"][0],"pixel_repeat")
    q=draw.color_metrics(frames["clear"][1],frames["source"][1])
    return dict(graph=g,view=v,**q,exact_repeat=True)

def verify(a,out):
    history();out["phase"]="receipt";out.update(probe.log_categories(a.private))
    # New observer coordinates only, never raw logs or original names.
    errs=[]
    for name in ("editor.log","editor-stdout.log"):
        f=a.private/name
        if f.is_file():
            with f.open(encoding="utf8",errors="replace") as log:
                for l in log:
                    for x,y,c in re.findall(r"Rank2ExpandedCohort\.cs\((\d{1,5}),(\d{1,5})\):\s*error\s+(CS\d{4})\b",l):
                        row=dict(file="Rank2ExpandedCohort.cs",line=int(x),column=int(y),code=c)
                        if row not in errs and len(errs)<32:errs.append(row)
    out["cohort_compiler_locations"]=errs
    f=a.private/"editor-exit-code";child=None
    if f.is_file():
        v=f.read_text().strip();need(re.fullmatch(r"\d{1,3}",v) is not None and 0<=int(v)<=255,"child_exit");child=int(v)
    cp=checkpoints(a.private,a.run_id);out.update(child_exit=child,unity_step_exit=a.exit_code,checkpoints=cp,method_entered="entry" in cp)
    state=base.private_receipt_state(a.private,a.run_id);out.update(state)
    check_input_marker(a.private,a.run_id)
    cfg=json.loads((a.private/"binding.json").read_text());sp=json.loads((a.private/"cohort.json").read_text())
    need(cfg["run_id"]==sp["run_id"]==a.run_id,"receipt_run")
    out["protected_export_bytes_unchanged"]=mip.protection_matches(a.project,cfg["protected"])
    need(out["protected_export_bytes_unchanged"],"protected_export_changed")
    need(state["receipt_readiness"]=="ready_for_receipt_validation","editor_receipt")
    r=json.loads((a.private/"receipt.json").read_text())
    need(r.get("run_id")==a.run_id and r.get("private_guard") is True and r.get("backend")=="Vulkan" and r.get("unity_version")=="2021.3.45f2","receipt_run")
    if r.get("phase") in (*PHASES,"start"):out["editor_phase"]=r["phase"]
    if r.get("failure_category") in ("InvalidOperationException","ArgumentException","IOException","FileNotFoundException","NullReferenceException","UnityException","MissingReferenceException","IndexOutOfRangeException"):out["editor_failure_category"]=r["failure_category"]
    for k,limit in (("native_exact",3),("native_graphs",92),("native_meshes",12),("restored_graphs",92),("restored_meshes",12),("shader_errors",10000)):
        out[k]=r.get(k) if type(r.get(k)) is int and r[k] in range(limit+1) else None
    out.update(shader_identity=r.get("shader_identity") is True,shader_supported=r.get("shader_supported") is True,
        exact_A=adm.accepted_row(r.get("a")),exact_B=adm.accepted_row(r.get("b")),exact_A_restored=adm.accepted_row(r.get("restored")),
        rollback_files_exact=r.get("rollback_files_exact") is True)
    adm.safe_material_rows(r,out)
    flags=("scene_identity","renderer_identity","filter_identity","owner_identity","natural_active","world_exact","layer_exact","mesh_identity","mesh_bytes_exact","material_identity","keywords_exact","links_unassigned","component_restored","isolation_restored","disk_scene_exact","forward_path")
    rows=[]
    for row in r.get("rows",[])[:11]:
        g=row.get("graph_index")
        if type(g) is not int or g not in sp["representatives"] or row.get("state")!="B":break
        rows.append(dict(graph=g,captures=row.get("captures") if type(row.get("captures")) is int and row["captures"] in range(7) else None,**{k:row.get(k) is True for k in flags}))
    views=[]
    for g in sp["representatives"]:
        for v in range(2):
            try:views.append(view(a.private,g,v))
            except (ValueError,TypeError,OSError):pass
    out.update(representative_draw_rows=rows,views=views,actual_new_mesh_draws=sum(all(x[k] for k in flags) and x["captures"]==6 for x in rows),
        actual_captures=sum(x["captures"] or 0 for x in rows),actual_views=len(views))
    need(child==a.exit_code==0 and tuple(cp)==PHASES and r.get("status")=="OBSERVED" and out["shader_identity"] and out["shader_supported"] and out["shader_errors"]==0,"editor_completion")
    need(out["native_exact"]==3 and out["native_graphs"]==out["restored_graphs"]==92
        and out["native_meshes"]==out["restored_meshes"]==12 and out["exact_A"] and out["exact_B"] and out["exact_A_restored"] and out["rollback_files_exact"],"native_cohort")
    disk_spec=dict(mesh=sp["meshes"][0]["mesh"],scenes=sp["scenes"])
    draw.disk(a,cfg,disk_spec)
    for m in sp["meshes"][1:]:
        x=m["mesh"];p=a.unity_project/x["asset_path"]
        need(base.digest(p.read_bytes())==x["sha256"] and base.digest(p.with_name(p.name+".meta").read_bytes())==x["meta_sha256"],"disk_rollback")
    need(out["actual_new_mesh_draws"]==11 and out["actual_captures"]==66 and len(views)==22
         and len({x["graph"] for x in rows})==11 and all(v["contribution"]>0 and v["chromatic"]>0 and v["error_magenta_like"]==0 for v in views),"representative_draw")
    out.update(status=STATUS,phase="complete",original_renderer_draw_verified=True,all_active_native_scene_links_verified=True,
        original_geometry_runtime_bytes_verified=True,new_distinct_mesh_draws_verified=11,original_scene_dependency_closure_verified=False,
        original_game_runtime_verified=False,white_mesh_repair_verified=False,production=False)

SAFE={"input_commitment","owner_receipt","source_population","old_mesh_population","owner_plan_drift","mesh_stream_extent","mesh_stream_drift","source_mesh_geometry","texture_source_chain","fresh_private_plan","shader_trace","same_export_graphs","export_population","mesh_descriptor","representative_population","fresh_private_project","source_prestage","source_commitment","material_values","texture_links","mesh_alias","mesh_storage","mesh_export_geometry","editor_anchor","texture_storage","shader_name","mesh_asset_alias","scene_graph","scene_population","protected_export_changed","checkpoint_run","checkpoint_order","child_exit","receipt_run","editor_receipt","pixel_repeat","editor_completion","native_cohort","disk_rollback","representative_draw"}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","stage","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","pre-receipt","unity-project","private","out"):
        p.add_argument("--"+k,type=Path,required=k=="out")
    p.add_argument("--run-id",default="");p.add_argument("--exit-code",type=int,default=0);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_renderer_draw_verified=False,original_game_runtime_verified=False,
        white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.out.parent/("gt-expanded-"+a.mode+"-private.log")).open("w") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            {"prepare":prepare,"stage":stage,"verify":verify}[a.mode](a,out)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    base.dump(a.out,out);print("GT_DISTINCT_RANK_EXPANDED_COHORT "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (PREP,"PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
