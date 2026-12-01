"""Actual original exported Dummy vs admitted shader, unchanged PNG material.
Only private original-scene captures. The optional marker is an instrumented
ForwardBase diagnostic, never proof of exact unmodified game runtime selection.
"""
import argparse,contextlib,json,math,re,struct
from pathlib import Path
from tools.gt_distinct_rank_natural_lod import audit as lod
from tools.gt_rank2_adapter_editor import audit as adapter
from scripts.restore_builtin_shaders import exported_shader_identity

HERE=Path(__file__).parent
exp,draw,mip,base,probe,vis=lod.exp,lod.draw,lod.mip,lod.base,lod.probe,lod.vis
need=base.need
HISTORY=adapter.ROOT/"clients/GT/sessions/20261129-top-material-engine-context/actual-46629156136.json"
LOD_HISTORY=HISTORY.with_name("actual-46587605386.json")
PHASES=("A","B","restored")
STATUS="OBSERVED_RANK2_WHITE_BASELINE_SHADER_ABA"
FIELDS=("scene_identity","renderer_identity","filter_identity","owner_identity","natural_active","world_exact",
        "layer_exact","mesh_identity","mesh_bytes_exact","material_identity","links_unassigned",
        "component_restored","isolation_restored","disk_scene_exact","forward_path",
        "lod_source_exact","lod_unchanged","quality_unchanged")
CANDIDATE=adapter.CANDIDATE
def history():
    h=adapter.load(HISTORY);r=h["actual_report"]
    need(h["run"]==46629156136 and h["job"]==142578771919
         and h["head"]=="27feae7cdf7b8ce989925f25c7cc3966ca43ef2f"
         and h["conclusion"]==h["plan_guard_conclusion"]==h["checkpoint_plan_conclusion"]=="success"
         and h["controls_passed"]==13 and r["status"]=="OBSERVED_RANK2_ADAPTER_EDITOR_LIFECYCLE"
         and r["editor_child_exit"]==r["shaderErrors"]==0 and r["registeredRoutes"]==33
         and r["adapter_editor_compiled"] is True and r["scope_lifecycle_verified"] is True
         and r["exact_input_commitments"] is True and r["production_native_wiring"] is False
         and r["white_mesh_repair_verified"] is False,"adapter_history")
    d=adapter.load(LOD_HISTORY);v=d["actual_report"]
    need(d["run"]==46587605386 and d["conclusion"]=="success" and v["status"]==lod.STATUS
         and v["native_target_band_chromatic_directions"]==v["natural_size_switch_directions"]==2
         and v["target_lod_level"]==1 and v["camera_rollback_exact"] is True
         and v["white_mesh_repair_verified"] is False,"lod_history")
def marker_color(i):
    need(type(i) is int and 0<=i<8,"marker_ordinal")
    return ((i+1)/16,.875,.375)
def instrument(raw):
    """Alter ONLY RGB at the final ForwardBase fragment output in each route.
    Strict top-level predicates/branch count and exact single float4 target0.
    If a new generated shape is unsupported, do not substitute or guess.
    """
    text=raw.decode("utf-8")
    blocks=list(re.finditer(r"(?ms)^HLSLPROGRAM\n(.*?)^ENDHLSL$",text))
    need(len(blocks)==4,"marker_passes")
    m=blocks[0];block=m[1]
    branches=[];depth=0
    for match in re.finditer(r"(?m)^#(if|ifdef|ifndef|elif|else|endif)\b([^\n]*)$",block):
        kind=match[1]
        if kind in ("if","ifdef","ifndef"):
            if depth==0:
                need(kind=="if" and re.fullmatch(r" (?:!?defined\([A-Za-z_]\w*\))(?: && !?defined\([A-Za-z_]\w*\))*",match[2]),"marker_predicate")
                branches.append(match)
            depth+=1
        elif kind=="endif":
            depth-=1
            need(depth>=0,"marker_depth")
        elif depth==1:
            branches.append(match)
    need(depth==0 and len(branches)==9 and [x[1] for x in branches]==["if"]+["elif"]*7+["else"]
         and "#error Unmapped_original_keyword_set" in block[branches[-1].end():],"marker_branches")
    pieces=[];start=0
    for i in range(8):
        p,q=branches[i].end(),branches[i+1].start()
        part=block[p:q]
        st=re.findall(r"\bstruct\s+gt_fs_SPIRV_Cross_Output\s*\{([^{}]*)\}",part)
        need(len(st)==1,"marker_output")
        fields=re.findall(r"\bfloat4\s+([A-Za-z_]\w*)\s*:\s*SV_Target0\b",st[0],re.I)
        need(len(fields)==1,"marker_output")
        entry=list(re.finditer(r"\bgt_fs_SPIRV_Cross_Output\s+gt_fs_main\s*\([^{}]*\)\s*\{",part))
        need(len(entry)==1,"marker_entry")
        # The generated fragment entry is the final function in each branch.
        end=list(re.finditer(r"\breturn\s+([A-Za-z_]\w*)\s*;",part[entry[0].end():]))
        need(len(end)==1 and re.fullmatch(r"\s*\}\s*",part[entry[0].end()+end[0].end():]),"marker_return")
        var=end[0][1];point=entry[0].end()+end[0].start()
        need(re.search(r"\bgt_fs_SPIRV_Cross_Output\s+"+re.escape(var)+r"\s*;",part[entry[0].end():point]),"marker_output_local")
        rgb=", ".join(str(x) for x in marker_color(i))
        insertion=f"{var}.{fields[0]}.rgb = float3({rgb});\n    "
        pieces.extend((block[start:p],part[:point],insertion,part[point:]))
        start=q
    pieces.append(block[start:])
    result="".join(pieces)
    need(result.count("#error Unmapped_original_keyword_set")==1,"marker_guard")
    return (text[:m.start(1)]+result+text[m.end(1):]).encode("utf-8")
def sources(scene,cohort):
    once=vis.once
    scene=once(scene,"   public List<RankLodView> lod_views=new List<RankLodView>();",
       "   public List<RankLodView> lod_views=new List<RankLodView>();\n   public List<string> context_sha=new List<string>();")
    scene=once(scene,'if(rend.sharedMaterials.Length!=1||rend.sharedMaterial!=mat||mf.sharedMesh!=mesh||mat.shader!=sh||!mat.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(cfg.saved_keywords))return false;',
       '''if(rend.sharedMaterials.Length!=1||rend.sharedMaterial!=mat||mf.sharedMesh!=mesh||mat.shader!=sh)return false;
   // A is the genuine exported Dummy, which need not declare the original
   // properties/keywords. Require disk Material bytes and object identity
   // in every phase; exact runtime properties/keywords only on candidate.
   if(WhiteDummy)return RankId(mat,cfg.material)&&RankId(sh,cfg.shader);
   if(!mat.shaderKeywords.OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(cfg.saved_keywords))return false;''')
    scene=once(scene,"&&r.mesh_bytes_exact&&r.keywords_exact&&r.links_unassigned);",
       "&&r.mesh_bytes_exact&&(WhiteDummy||r.keywords_exact)&&r.links_unassigned);")
    start="       var lv=lod.GetLODs();int target=lc.target_level;"
    end="     }finally{\n       rend.enabled=true;"
    i=scene.index(start);j=scene.index(end,i)
    scene=scene[:i]+(HERE/"FixedViews.inc.cs").read_text()+"\n"+scene[j:]
    scene=once(scene,"Need(r.visibility.Count==8&&r.lod_views.Count==8&&r.captures==24",
      "Need(r.visibility.Count==2&&r.lod_views.Count==2&&r.context_sha.Count==2&&r.captures==6")
    cohort=once(cohort," public static void Run(){"," public static void UnusedNaturalLodRun(){")
    return scene,cohort
def stage(a,out):
    history();q={};lod.stage(a,q)
    need(q["status"]=="PREPARED_ONLY" and q["target_lod_level"]==1,"same_export_lod")
    cfg=adapter.load(a.private/"binding.json");sp=adapter.load(a.private/"cohort.json")
    need(cfg["run_id"]==sp["run_id"]==a.run_id and sp["graphs"][0]["graph_index"]==0,"scene_binding")
    shader=cfg["shader"];raw=adapter.read(a.private/shader["blob"])
    need(adapter.digest(raw)==shader["sha256"]==CANDIDATE,"candidate_identity")
    dummy,meta=adapter.shader_input(a.project,shader["guid"])
    need(b"//DummyShaderTextExporter" in dummy and b"//DummyShaderTextExporter" not in raw
         and exported_shader_identity(dummy.decode("utf-8-sig"))==exported_shader_identity(raw.decode("utf-8")) is not None
         and meta==adapter.read(a.private/shader["meta_blob"]),"dummy_identity")
    adapter.write(a.private/"dummy.bytes",dummy)
    w=dict(run_id=a.run_id,dummy_sha=adapter.digest(dummy),candidate_sha=CANDIDATE,marker_sha="",
           binding_sha=adapter.digest(adapter.read(a.private/"binding.json")),
           cohort_sha=adapter.digest(adapter.read(a.private/"cohort.json")))
    marker_reason=""
    try:
        marker=instrument(raw)
        need(marker!=raw,"marker_identity")
        adapter.write(a.private/"marker.bytes",marker)
        w["marker_sha"]=adapter.digest(marker)
    except Exception as e:
        reason=str(e)
        marker_reason=reason if reason in MARKER_SAFE else "unsupported_marker_shape"
    adapter.write(a.private/"white.json",(json.dumps(w,sort_keys=True)+"\n").encode())
    ed=a.unity_project/"Assets/Editor"
    scene,cohort=sources((ed/"Rank2SceneDraw.cs").read_text(),(ed/"Rank2ExpandedCohort.cs").read_text())
    (ed/"Rank2SceneDraw.cs").write_text(scene);(ed/"Rank2ExpandedCohort.cs").write_text(cohort)
    (ed/"Rank2WhiteBaseline.cs").write_bytes((HERE/"Rank2WhiteBaseline.cs").read_bytes())
    out.update(q,status="PREPARED_WHITE_BASELINE_SCENE",phase="complete",admitted_shader_sha_exact=True,
       exact_exported_dummy_admitted=True,marker_prepared=bool(w["marker_sha"]),marker_prepare_reason=marker_reason,
       planned_views=2,planned_captures=30 if w["marker_sha"] else 18,source_texture_conversion_planned=False,
       fixed_diagnostic_camera_light_lod=True)
def frames(private,state,view):
    result={k:draw.read_frame(private/f"scene-0-{state}-{view}-{k}.f32") for k in draw.FRAMES}
    need(result["source"][0]==result["repeat"][0],"repeat_pixels")
    return result
def white(p):
    return min(p[:3])>=.9 and max(p[:3])-min(p[:3])<=.02
def chroma(p):
    return max(p[:3])-min(p[:3])>.015 and max(p[:3])>.025
def pixel_metrics(a,b,restored):
    need(a["clear"][0]==b["clear"][0]==restored["clear"][0],"clear_drift")
    need(a["source"][0]==restored["source"][0],"pixel_rollback")
    x,y=a["source"][1],b["source"][1]
    am=draw.delta(a["clear"][1],x);bm=draw.delta(b["clear"][1],y);diff=draw.delta(x,y)
    aw=[m and white(p) for m,p in zip(am,x,strict=True)]
    colored=sum(w and hit and d and chroma(p) for w,hit,d,p in zip(aw,bm,diff,y,strict=True))
    ac=sum(am);bc=sum(bm);nw=sum(aw)
    baseline=nw>=8 and nw*10>=ac*9
    metrics=draw.color_metrics(b["clear"][1],y)
    return dict(a_contribution=ac,b_contribution=bc,a_white=nw,b_chromatic=metrics["chromatic"],
        b_magenta_like=metrics["error_magenta_like"],changed_pixels=sum(diff),
        white_to_chromatic_same_pixels=colored,white_baseline_observed=baseline,
        shader_only_white_to_color_observed=baseline and colored>=8 and metrics["error_magenta_like"]==0,
        exact_clear_repeat_and_pixel_rollback=True)
def marker_metrics(b,m,b2):
    need(b["clear"][0]==m["clear"][0]==b2["clear"][0] and b["source"][0]==b2["source"][0],"marker_candidate_rollback")
    bm=draw.delta(b["clear"][1],b["source"][1]);mm=draw.delta(m["clear"][1],m["source"][1])
    diff=draw.delta(b["source"][1],m["source"][1])
    hits=[0]*8
    for a,hit,d,p in zip(bm,mm,diff,m["source"][1],strict=True):
        if not(a and hit and d):continue
        for i in range(8):
            if all(abs(x-y)<=1e-4 for x,y in zip(p[:3],marker_color(i),strict=True)):hits[i]+=1
    selected=[i for i,n in enumerate(hits) if n>0]
    return dict(marker_route_pixel_counts=hits,marker_route_observed=len(selected)==1 and hits[selected[0]]>=8,
        marker_route_ordinal=selected[0] if len(selected)==1 and hits[selected[0]]>=8 else None,
        candidate_pixels_restored_exact=True)
def disk(a,cfg,sp,w):
    # The last phase must be original Dummy, not the admitted or marker bytes.
    shader=dict(cfg["shader"],sha256=w["dummy_sha"])
    draw.disk(a,dict(cfg,shader=shader),dict(mesh=sp["meshes"][0]["mesh"],scenes=sp["scenes"]))
    for m in sp["meshes"][1:]:
        x=m["mesh"];p=a.unity_project/x["asset_path"]
        need(adapter.digest(adapter.read(p))==x["sha256"] and adapter.digest(adapter.read(p.with_name(p.name+".meta")))==x["meta_sha256"],"disk_rollback")
def verify(a,out):
    history();out.update(probe.log_categories(a.private))
    out["phase"]="receipt"
    child=None
    if (a.private/"editor-exit-code").is_file():
        v=(a.private/"editor-exit-code").read_text().strip()
        if re.fullmatch(r"\d{1,3}",v):child=int(v)
    out["editor_child_exit"]=child
    cfg=adapter.load(a.private/"binding.json");sp=adapter.load(a.private/"cohort.json");w=adapter.load(a.private/"white.json")
    exp.check_input_marker(a.private,a.run_id)
    need(w["run_id"]==a.run_id and w["binding_sha"]==adapter.digest(adapter.read(a.private/"binding.json"))
         and w["cohort_sha"]==adapter.digest(adapter.read(a.private/"cohort.json"))
         and w["candidate_sha"]==CANDIDATE and adapter.digest(adapter.read(a.private/"dummy.bytes"))==w["dummy_sha"]
         and adapter.digest(adapter.read(a.private/cfg["shader"]["blob"]))==CANDIDATE,"input_commitment")
    if w["marker_sha"]:
        need(adapter.digest(adapter.read(a.private/"marker.bytes"))==w["marker_sha"]
             and instrument(adapter.read(a.private/cfg["shader"]["blob"]))==adapter.read(a.private/"marker.bytes"),"marker_commitment")
    out["protected_export_bytes_unchanged"]=mip.protection_matches(a.project,cfg["protected"])
    need(out["protected_export_bytes_unchanged"],"protected_export_changed")
    r=adapter.load(a.private/"receipt.json")
    need(r["run_id"]==a.run_id and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2"
         and r["private_guard"] is True and (a.private/"editor-output-private").read_text().strip()==a.run_id,"editor_identity")
    if r.get("phase") in ("entry","stage","A","B","marker","B2","restored","complete"):out["editor_phase"]=r["phase"]
    out["marker_failure_type"]=r.get("marker_failure") if r.get("marker_failure") in ("InvalidOperationException","ArgumentException","UnityException","IOException") else None
    rows={}
    for row in r.get("rows",[])[:5]:
        label=row.get("state")
        need(label in ("A","B","M","B2","restored") and label not in rows and row.get("graph_index")==0,"row_population")
        rows[label]=row
    out["complete_phase_rows"]=[k for k,v in rows.items() if all(v.get(f) is True for f in FIELDS) and v.get("captures")==6]
    for label in PHASES:
        v=rows[label]
        need(all(v.get(f) is True for f in FIELDS) and v["captures"]==6 and len(v["context_sha"])==2
             and all(re.fullmatch(r"[0-9a-f]{64}",h) for h in v["context_sha"])
             and len(v["lod_views"])==len(v["visibility"])==2 and all(x["estimated_level"]==1
                 and x["target_level_allowed_by_quality"] and x["natural_group_enabled"] for x in v["lod_views"]),"scene_row")
    def context_same(v):
        return all(v[k]==rows["A"][k] for k in ("context_sha","lod_views","visibility"))
    need(all(context_same(rows[k]) for k in PHASES),"camera_light_lod_drift")
    need(rows["B"]["keywords_exact"] is True and lod.adm.accepted_row(r["b"]),"candidate_material")
    need(r["baseline_material_disk_exact"] is True and r["rollback_files_exact"] is True,"material_or_shader_rollback")
    disk(a,cfg,sp,w)
    views=[]
    for i in range(2):
        q=pixel_metrics(*(frames(a.private,k,i) for k in PHASES));q["view"]=i;views.append(q)
    out.update(views=views,actual_captures=18,white_baseline_reproduced_views=sum(v["white_baseline_observed"] for v in views),
        shader_only_white_to_color_views=sum(v["shader_only_white_to_color_observed"] for v in views),
        original_scene_draw_verified=True,identical_diagnostic_camera_light_lod=True,exact_disk_rollback=True,
        exact_pixel_rollback=True,source_png_material_unchanged=True,admitted_shader_sha_exact=True)
    if r.get("marker_complete") is True:
        need(w["marker_sha"] and all(k in rows and context_same(rows[k]) and rows[k]["captures"]==6
             and all(rows[k].get(f) is True for f in FIELDS) and rows[k]["keywords_exact"] is True for k in ("M","B2")),"marker_context")
        markers=[marker_metrics(frames(a.private,"B",i),frames(a.private,"M",i),frames(a.private,"B2",i)) for i in range(2)]
        out.update(marker_views=markers,actual_captures=30,diagnostic_forwardbase_marker_route_observed=all(v["marker_route_observed"] for v in markers))
    need(child==a.exit_code==0 and r["status"]=="OBSERVED" and r["phase"]=="complete","editor_completion")
    out.update(status=STATUS,phase="complete")
MARKER_SAFE={"marker_passes","marker_predicate","marker_depth","marker_branches","marker_output","marker_entry","marker_return","marker_output_local","marker_guard","marker_identity"}
SAFE=MARKER_SAFE|lod.SAFE|vis.SAFE|exp.SAFE|{"adapter_history","lod_history","same_export_lod","scene_binding","candidate_identity","dummy_identity","repeat_pixels","clear_drift","pixel_rollback","marker_candidate_rollback","input_commitment","marker_commitment","protected_export_changed","editor_identity","row_population","scene_row","camera_light_lod_drift","candidate_material","material_or_shader_rollback","disk_rollback","marker_context","editor_completion"}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","stage","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","pre-receipt","unity-project","private","out"):
        p.add_argument("--"+k,type=Path,required=k=="out")
    p.add_argument("--run-id",default="");p.add_argument("--exit-code",type=int,default=0);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",production=False,android_device=False,XAPK=False,
       white_mesh_repair_verified=False,original_scene_draw_verified=False,original_game_runtime_verified=False,
       original_runtime_route_selection_verified=False,diagnostic_forwardbase_marker_route_observed=False,
       original_payload_exported=False,original_identifiers_exported=False,native_texture_install_performed=False,
       production_native_wiring=False)
    try:
        history()
        with (a.out.parent/("gt-white-"+a.mode+"-private.log")).open("w") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            {"prepare":exp.prepare,"stage":stage,"verify":verify}[a.mode](a,out)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE else "private_failure")
    base.dump(a.out,out);print("GT_RANK2_WHITE_BASELINE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (exp.PREP,"PREPARED_WHITE_BASELINE_SCENE",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
