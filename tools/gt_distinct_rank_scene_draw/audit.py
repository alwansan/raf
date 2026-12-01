"""Two original active rank2 scene consumers, source PNG/native/PNG.

Private full scene YAML/meta and single exact mesh, real material and recovered
candidate only. No player/scripts, forced target activation, substituted mesh,
keyword toggles, dummy shader, screenshots or original identifiers published.
Diagnostic camera/light isolate the actual renderer; NOT original game lighting.
"""
import argparse,json,math,re,struct
from pathlib import Path
from tools.gt_distinct_rank_material_admission import audit as adm
from tools.gt_distinct_rank_admission_probe import audit as probe
from tools.gt_distinct_rank_mip_import import audit as mip
from tools.gt_distinct_active_rank_recovery import audit as prior
from tools.gt_top_engine_mip_import import audit as base
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources
from tools.gt_original_light_hierarchy.audit import Graph,local,flag,vec,qnorm
from scripts import gt_verify_original_mesh_export as geo
from scripts.gt_zip2_payloads import manifest
HERE=Path(__file__).parent
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46578764931.json")
GEOMETRY=HISTORY.with_name("actual-46537584461.json")
PHASES=("entry","environment","guard","shader_import","stage","draw_A","native_B","draw_B","rollback_A","draw_restored","complete")
STATES=("A","B","restored")
FRAMES=("clear","source","repeat")
SIZE=128
VIEWS=2
STATUS="OBSERVED_DISTINCT_RANK2_ORIGINAL_SCENE_NATIVE_ABA_DRAW"
need=base.need

def history():
    h=json.loads(HISTORY.read_text());r=h["actual_report"]
    need(h["run"]==46578764931 and h["head"]=="2d4ff04694c2e3023f4145f25d2e2d51053ee464"
         and h["conclusion"]==h["plan_conclusion"]==h["runner_conclusion"]==h["documentation_plan_conclusion"]=="success"
         and h["nine_original_candidate_and_observer_controls_success"] is True and r["status"]==adm.STATUS
         and r["child_exit"]==r["unity_step_exit"]==0 and r["checkpoints"]==list(probe.PHASES)
         and r["unity_shader_import_verified"] is True and r["original_material_runtime_pointer_verified"] is True
         and r["all_source_variants_registered"] is True and r["native_raw_guid_sampler_exact"]==3
         and all(adm.accepted_row(r["material_"+k]) for k in ("a","b","restored"))
         and r["protected_export_bytes_unchanged"] is True and r["rollback_files_exact"] is True
         and r["original_renderer_draw_verified"] is False,"prior_admission")
    g=json.loads(GEOMETRY.read_text());p=g["actual_report"]
    need(g["run"]==46537584461 and g["head"]=="1db0abd5f48420ec979d0cf15b2dc5565594b18a"
         and p["exact_mesh_geometry_graphs"]==p["selected_graphs"]==2 and p["distinct_meshes"]==1
         and p["source_mesh_geometry_bytes_verified"] is True
         and all(x["mesh"]["status"]=="MATCH" and x["mesh"]["geometry_fields_compared"]==10 for x in p["payload_observations"]),"prior_mesh_geometry")

def mul(a,b):
    return [sum(a[4*i+k]*b[4*k+j] for k in range(4)) for i in range(4) for j in range(4)]

def matrix(d):
    p=vec(d["m_LocalPosition"],("x","y","z"));s=vec(d["m_LocalScale"],("x","y","z"))
    x,y,z,w=qnorm(vec(d["m_LocalRotation"],("x","y","z","w")))
    need(all(abs(v)>1e-12 for v in s),"source_world_degenerate")
    rows=((1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)),(2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)),(2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)))
    return [v for i,row in enumerate(rows) for v in [*(row[j]*s[j] for j in range(3)),p[i]]]+[0,0,0,1]

def world(chain):
    need(1<=len(chain)<=256 and all(row[0] is True for row in chain),"source_hierarchy_inactive")
    m=[float(i%5==0) for i in range(16)]
    for _,_,d in reversed(chain):m=mul(m,matrix(d))
    need(all(math.isfinite(x) for x in m),"source_world_degenerate")
    return m

def source_context(load,sk):
    owner=sk[0][1];rid=sk[0][2];fid=sk[1][2]
    need(sk[0][0]==23 and sk[1][0]==33 and sk[1][1]==owner,"source_scene_graph")
    f=load(owner);g=Graph(list(f.objects.values()))
    d=g.body(rid);go=local(d["m_GameObject"],g.table,{("GameObject",1)})
    need(local(g.body(fid)["m_GameObject"],g.table,{("GameObject",1)})==go and rid in g.ids(go) and fid in g.ids(go) and flag(d.get("m_Enabled"))[0] is True,"source_scene_graph")
    chain=g.chain(g.transform_for(go),go);layer=g.body(go).get("m_Layer")
    need(type(layer) is int and 0<=layer<=31,"source_scene_graph")
    return dict(source_world=world(chain),source_layer=layer,source_chain_depth=len(chain))

def private_blob(private,p,path,g,fid,label,max_bytes):
    meta=p.with_name(p.name+".meta")
    need(p.is_file() and not p.is_symlink() and meta.is_file() and not meta.is_symlink() and 0<p.stat().st_size<=max_bytes and 0<meta.stat().st_size<=256*1024,"blob_extent")
    raw=p.read_bytes();mb=meta.read_bytes()
    bp=label+".bytes";mp=label+".meta.bytes"
    (private/bp).write_bytes(raw);(private/mp).write_bytes(mb)
    return dict(asset_path=path,blob=bp,meta_blob=mp,sha256=base.digest(raw),meta_sha256=base.digest(mb),guid=g,file_id=fid)

def mesh_spec(a,load,sk,xk,path):
    obj=load(sk[3][1]).objects[sk[3][2]];need(sk[3][0]==43 and obj.type.name=="Mesh","mesh_identity")
    src=geo.source_geometry(obj.read_typetree(),a.original/"Raft_Data",manifest(a.manifest.parent),set())
    exp=geo.export_geometry(path,xk[1]);diff,zero=geo.compare_geometry(src,exp)
    n=src["vertex_count"];vb,vs=src["vertex_buffer"];ib,ix=src["index_buffer"]
    need(not diff and len(src)==10,"source_mesh_drift")
    streams={c[0] for c in src["vertex_channels"] if c[3]}
    need(n>0 and vb>0 and vb%n==0 and ib>0 and len(src["submesh_ranges"])==1 and src["submesh_ranges"][0][2]==0
        and streams=={0} and src["index_format"] in (0,1),"mesh_descriptor")
    return dict(mesh=private_blob(a.private,path,"Assets/GTLink/Mesh/Original.asset",xk[0],xk[1],"original-mesh",64*1024*1024),
        vertex_count=n,vertex_bytes=vb,vertex_sha=vs,index_bytes=ib,index_sha=ix,index_format=src["index_format"],mesh_stride=vb//n)

def stage(a,out):
    history();st={};adm.stage(a,st);need(st["status"]=="PREPARED_ONLY","admission_stage")
    out["phase"]="join_original_scenes_and_mesh"
    cfg=json.loads((a.private/"binding.json").read_text())
    _,selected,load,_=prior.selected_graphs(a,prior.history(),out)
    need(len(selected)==2 and len({x["export_keys"][3] for x in selected})==len({x["export_keys"][2] for x in selected})==1,"scene_population")
    xk=selected[0]["export_keys"][3];need(all(x["export_keys"][2]==(cfg["material"]["guid"],cfg["material"]["file_id"]) for x in selected),"material_identity")
    ids={x["export_keys"][0][0] for x in selected}|{xk[0]}
    idx=resources.file_index(a.project,ids);need(set(idx)==ids and idx[xk[0]][0].suffix==".asset","scene_population")
    spec=mesh_spec(a,load,selected[0]["source_keys"],xk,idx[xk[0]][0])
    spec.update(run_id=a.run_id,scenes=[],graphs=[],planned_captures=36)
    wanted={}
    for x in selected:
        rk,fk,mk,_=x["export_keys"]
        need(rk[0]==fk[0],"scene_owner_identity")
        wanted.setdefault(rk[0],set()).update((rk[1],fk[1]))
    docs=graph.actual_docs(a.project,wanted)
    scene_indices={}
    for i,x in enumerate(selected):
        rk,fk,mk,_=x["export_keys"];rd=docs[rk][1];fd=docs[fk][1]
        need(docs[rk][0]==23 and docs[fk][0]==33,"scene_owner_identity")
        owner=graph.actual_key(rd["m_GameObject"],rk[0])
        need(owner==graph.actual_key(fd["m_GameObject"],fk[0]) and owner[0]==rk[0],"scene_owner_identity")
        if rk[0] not in scene_indices:
            path=idx[rk[0]][0];need(path.suffix==".unity","scene_extent")
            j=len(spec["scenes"]);scene_indices[rk[0]]=j
            spec["scenes"].append(private_blob(a.private,path,f"Assets/GTLink/Scene/Original{j}.unity",rk[0],0,f"original-scene-{j}",128*1024*1024))
        ctx=source_context(load,x["source_keys"])
        spec["graphs"].append(dict(graph_index=i,scene_index=scene_indices[rk[0]],renderer_id=str(rk[1]),filter_id=str(fk[1]),owner_id=str(owner[1]),**ctx))
    need(1<=len(spec["scenes"])<=2 and len(spec["graphs"])==2,"scene_population")
    # Both blobs are exact copies of protected source export files; source
    # owner/renderer/filter IDs, world matrices and frames remain private.
    base.dump(a.private/"scene.json",spec)
    path=a.unity_project/"Assets/Editor/Rank2MaterialAdmission.cs";s=path.read_text()
    need(s.count("public static void Run(){")==1,"scene_editor_anchor")
    path.write_text(s.replace("public static void Run(){","public static void UnusedRankAdmissionRun(){"))
    (path.parent/"Rank2SceneDraw.cs").write_bytes((HERE/"Rank2SceneDraw.cs").read_bytes())
    need(mip.protection_matches(a.project,cfg["protected"]),"protected_export_changed")
    out.update(status="PREPARED_ONLY",phase="complete",source_active_graphs=2,source_exact_meshes=1,source_geometry_fields_exact=10,
        selected_source_scenes=len(spec["scenes"]),source_mesh_material_links_unchanged=True,planned_captures=36,
        source_hierarchy_world_prepared=True,diagnostic_light_camera_only=True,original_candidate_admission_history_verified=True,
        no_original_game_lighting_or_player=True,original_scene_dependency_closure_verified=False)

def checkpoints(private,run):
    found=[]
    for p in PHASES:
        path=private/("checkpoint-scene-"+p)
        if path.is_file():
            need(path.stat().st_size<=256 and path.read_text()==run+"\nscene-"+p+"\n","checkpoint_run")
            found.append(p)
    # rollback may occur after failed native_B or draw_B; no later stage
    # can claim completion without the ordered entire prefix.
    prefix=tuple(p for p in found if p!="rollback_A")
    expected=tuple(p for p in PHASES if p!="rollback_A")
    need(prefix==expected[:len(prefix)] and ("rollback_A" not in found or "native_B" in found) and ("draw_restored" not in found or "rollback_A" in found),"checkpoint_order")
    return found

def read_frame(p):
    raw=p.read_bytes();need(len(raw)==SIZE*SIZE*16,"frame_extent")
    v=list(struct.iter_unpack("<4f",raw))
    need(all(math.isfinite(x) and abs(x)<=1e6 for q in v for x in q),"frame_nonfinite")
    return raw,v

def delta(a,b,tol=1e-4):
    return [max(abs(x-y) for x,y in zip(u[:3],v[:3]))>tol for u,v in zip(a,b,strict=True)]

def color_metrics(clear,source):
    mask=delta(clear,source)
    colored=sum(m and max(p[:3])-min(p[:3])>.015 and max(p[:3])>.025 for m,p in zip(mask,source))
    magenta=sum(m and p[0]>.8 and p[1]<.15 and p[2]>.8 for m,p in zip(mask,source))
    return dict(contribution=sum(mask),chromatic=colored,error_magenta_like=magenta)

def frame_metrics(private,g,v):
    frames={}
    for state in STATES:
        for name in FRAMES:
            frames[state,name]=read_frame(private/f"scene-{g}-{state}-{v}-{name}.f32")
    q={}
    for state in STATES:
        need(frames[state,"source"][0]==frames[state,"repeat"][0],"frame_repeat")
        q[state]=color_metrics(frames[state,"clear"][1],frames[state,"source"][1])
    need(frames["A","clear"][0]==frames["B","clear"][0]==frames["restored","clear"][0],"clear_drift")
    need(frames["A","source"][0]==frames["restored","source"][0],"pixel_rollback")
    q.update(graph=g,view=v,png_native_different_pixels=sum(delta(frames["A","source"][1],frames["B","source"][1])),
        exact_repeat=True,exact_pixel_rollback=True,clear_exact=True)
    return q

def disk(a,cfg,spec):
    for x in [cfg["shader"],cfg["material"],spec["mesh"],*spec["scenes"]]:
        p=a.unity_project/x["asset_path"];m=p.with_name(p.name+".meta")
        need(p.is_file() and m.is_file() and base.digest(p.read_bytes())==x["sha256"] and base.digest(m.read_bytes())==x["meta_sha256"],"disk_rollback")
    for x in cfg["items"]:
        p=a.unity_project/x["asset_path"];m=p.with_name(p.name+".meta");n=p.with_suffix(".asset")
        need(p.is_file() and m.is_file() and base.digest(p.read_bytes())==x["png_sha256"] and base.digest(m.read_bytes())==x["meta_sha256"] and not n.exists() and not n.with_name(n.name+".meta").exists(),"disk_rollback")

def verify(a,out):
    history()
    out["phase"]="receipt"
    out.update(probe.log_categories(a.private))
    # Only allowlisted observer filename and numeric compiler coordinates.
    errs=[]
    for n in ("editor.log","editor-stdout.log"):
        p=a.private/n
        if p.is_file():
            with p.open(encoding="utf8",errors="replace") as log:
                for l in log:
                    for x,y,c in re.findall(r"Rank2SceneDraw\.cs\((\d{1,5}),(\d{1,5})\):\s*error\s+(CS\d{4})\b",l):
                        row=dict(file="Rank2SceneDraw.cs",line=int(x),column=int(y),code=c)
                        if row not in errs and len(errs)<32:errs.append(row)
    out["scene_observer_compiler_locations"]=errs
    p=a.private/"editor-exit-code";child=None
    if p.is_file():
        v=p.read_text().strip();need(re.fullmatch(r"\d{1,3}",v) is not None and 0<=int(v)<=255,"child_exit");child=int(v)
    cp=checkpoints(a.private,a.run_id)
    out.update(child_exit=child,unity_step_exit=a.exit_code,checkpoints=cp,method_entered="entry" in cp,last_checkpoint=cp[-1] if cp else None)
    state=base.private_receipt_state(a.private,a.run_id);out.update(state)
    cfg=json.loads((a.private/"binding.json").read_text());spec=json.loads((a.private/"scene.json").read_text())
    need(cfg["run_id"]==spec["run_id"]==a.run_id,"receipt_run")
    out["protected_export_bytes_unchanged"]=mip.protection_matches(a.project,cfg["protected"])
    need(out["protected_export_bytes_unchanged"],"protected_export_changed")
    need(state["receipt_readiness"]=="ready_for_receipt_validation","editor_receipt")
    r=json.loads((a.private/"receipt.json").read_text())
    need(r.get("run_id")==a.run_id and r.get("private_guard") is True and r.get("backend")=="Vulkan" and r.get("unity_version")=="2021.3.45f2","receipt_run")
    if r.get("phase") in (*PHASES,"start"):out["editor_phase"]=r["phase"]
    if r.get("failure_category") in ("InvalidOperationException","ArgumentException","IOException","FileNotFoundException","NullReferenceException","UnityException","MissingReferenceException","IndexOutOfRangeException"):out["editor_failure_category"]=r["failure_category"]
    out.update(shader_identity=r.get("shader_identity") is True,shader_supported=r.get("shader_supported") is True,shader_errors=r.get("shader_errors") if r.get("shader_errors") in range(10001) else None,
        native_exact=r.get("native_exact") if r.get("native_exact") in range(4) else None,rollback_files_exact=r.get("rollback_files_exact") is True,
        exact_A=adm.accepted_row(r.get("a")),exact_B=adm.accepted_row(r.get("b")),exact_A_restored=adm.accepted_row(r.get("restored")))
    adm.safe_material_rows(r,out)
    flags=("scene_identity","renderer_identity","filter_identity","owner_identity","natural_active","world_exact","layer_exact","mesh_identity","mesh_bytes_exact","material_identity","keywords_exact","links_unassigned","component_restored","isolation_restored","disk_scene_exact","forward_path")
    rows=[]
    for row in r.get("rows",[])[:6]:
        g=row.get("graph_index");st=row.get("state")
        if type(g) is not int or g not in range(2) or st not in STATES:break
        q=dict(graph=g,state=st,**{k:row.get(k) is True for k in flags})
        q["captures"]=row.get("captures") if type(row.get("captures")) is int and row["captures"] in range(7) else None
        rows.append(q)
    out["scene_observations"]=rows
    views=[]
    for g in range(2):
        for v in range(VIEWS):
            try:views.append(frame_metrics(a.private,g,v))
            except (OSError,ValueError,TypeError,KeyError):pass
    out.update(views=views,actual_pixel_observation_views=len(views),actual_captures=sum(x["captures"] or 0 for x in rows))
    need(a.exit_code==child==0 and r.get("status")=="OBSERVED" and tuple(cp)==PHASES and out["shader_identity"] and out["shader_supported"] and out["shader_errors"]==0,"editor_completion")
    need(out["native_exact"]==3 and out["rollback_files_exact"] and out["exact_A"] and out["exact_B"] and out["exact_A_restored"],"material_aba")
    need(len(rows)==6 and {(x["graph"],x["state"]) for x in rows}=={(g,s) for g in range(2) for s in STATES}
         and all(all(x[k] for k in flags) and x["captures"]==6 for x in rows),"scene_rows")
    disk(a,cfg,spec)
    need(len(views)==4 and all(v["B"]["contribution"]>0 and v["B"]["chromatic"]>0 for v in views),"visible_native_draw")
    out.update(status=STATUS,phase="complete",original_renderer_draw_verified=True,source_native_material_rendered=True,
        two_naturally_active_original_graphs_drawn=True,source_geometry_runtime_bytes_verified=True,
        original_scene_and_component_rollback_exact=True,source_shader_runtime_keyword_selection_verified=False,
        white_mesh_repair_verified=False,original_scene_dependency_closure_verified=False,original_game_runtime_verified=False)

SAFE={"prior_admission","prior_mesh_geometry","source_world_degenerate","source_hierarchy_inactive","source_scene_graph","blob_extent","mesh_identity","source_mesh_drift","mesh_descriptor","admission_stage","scene_population","material_identity","scene_owner_identity","scene_extent","scene_editor_anchor","protected_export_changed","checkpoint_run","checkpoint_order","child_exit","receipt_run","editor_receipt","frame_extent","frame_nonfinite","frame_repeat","clear_drift","pixel_rollback","disk_rollback","editor_completion","material_aba","scene_rows","visible_native_draw"}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","pre-receipt","unity-project","private","out"):
        p.add_argument("--"+k,type=Path,required=k in ("project","unity-project","private","out"))
    p.add_argument("--run-id",required=True);p.add_argument("--exit-code",type=int,default=0);a=p.parse_args()
    out=dict(adm.FALSE,status="INCONCLUSIVE",phase="start",original_scene_dependency_closure_verified=False,source_geometry_runtime_bytes_verified=False,source_native_material_rendered=False,original_game_runtime_verified=False)
    try:(stage if a.mode=="stage" else verify)(a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    base.dump(a.out,out);print("GT_DISTINCT_RANK_SCENE_DRAW "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in ("PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
