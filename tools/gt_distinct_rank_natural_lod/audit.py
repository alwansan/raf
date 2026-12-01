"""One remaining rank2 case: natural camera LOD selection, no ForceLOD.

Authenticate original LODGroup membership, thresholds, transform, size and
reference point from the pinned scene, then rejoin all group MeshRenderer
members through the same-instance trace. Observe original group unchanged
in Unity. Change ONLY diagnostic orthographic camera size across bands,
not the group, its activation, source material, shader, mesh or keywords.
PNG/native/PNG and near/target/near controls. No original game lighting,
actual game LOD quality or Android claim; diagnostic failure stays visible.
"""
import argparse,contextlib,json,math,re,struct
from pathlib import Path
from tools.gt_distinct_rank_visibility_probe import audit as vis
from tools.gt_distinct_rank_expanded_cohort import audit as exp
from tools.gt_distinct_rank_scene_draw import audit as draw
from tools.gt_distinct_rank_material_admission import audit as adm
from tools.gt_distinct_rank_admission_probe import audit as probe
from tools.gt_distinct_rank_mip_import import audit as mip
from tools.gt_top_engine_mip_import import audit as base
from tools.gt_top_original_renderer import probe as graph
from tools.gt_original_light_hierarchy.audit import Graph,local,flag,vec
HERE=Path(__file__).parent
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46586263006.json")
TARGET=0
VIEWS=8
PHASES=vis.PHASES
FLAGS=vis.FLAGS+("lod_source_exact","lod_unchanged","quality_unchanged")
STATUS="OBSERVED_RANK2_NATURAL_LOD_CAMERA_DIAGNOSTIC"
need=base.need
once=vis.once

def history():
    d=json.loads(HISTORY.read_text());r=d["actual_report"]
    need(d["run"]==46586263006 and d["head"]=="8632dcf621af8f92b6cebd105f9ddb501b1435a1"
         and d["conclusion"]==d["plan_conclusion"]==d["runner_conclusion"]==d["documentation_plan_conclusion"]=="success"
         and d["six_controls_success"] is True and r["status"]==vis.STATUS and r["child_exit"]==r["unity_step_exit"]==0
         and r["checkpoints"]==list(vis.PHASES) and r["actual_captures"]==84 and r["actual_views"]==8
         and r["actual_light_controls"]==3 and r["prior_native_baseline_reproduced_views"]==4
         and r["protected_export_bytes_unchanged"] is True and r["rollback_files_exact"] is True and r["shader_errors"]==0
         and r["all_prior_strict_views_accepted"] is False and r["white_mesh_repair_verified"] is False
         and all(adm.accepted_row(r["material_"+k]) for k in ("a","b","restored")),"prior_visibility")
    z=[v for v in r["views"] if v["graph"]==TARGET]
    need(len(z)==4 and all(v[st]["contribution"]==0 for v in z for st in draw.STATES)
         and all(v["exact_repeat"] and v["exact_pixel_rollback"] for v in z),"prior_invisible")
    z=[row for row in r["scene_rows"] if row["graph"]==TARGET]
    need(len(z)==3 and all(len(row["visibility"])==4 and all(v["triangles"]==142 and v["projected_candidates"]==142
         and v["lod_memberships"]==v["lod_enabled_memberships"]==1 and v["lod_level0_memberships"]==0
         and v["bounds_intersects"] and not(v["force_off"] or v["shadow_only"] or v["property_block"]) for v in row["visibility"]) for row in z),"prior_lod")
    light=[v for v in r["light_controls"] if v["graph"]==5]
    need(len(light)==1 and light[0]["view"]==1 and light[0]["alternate"]["chromatic"]==light[0]["light_direction_different_pixels"]==1475
         and light[0]["light_rollback_exact"] is True,"prior_light")
    return r

def bits(v):
    need(type(v) in (int,float) and math.isfinite(v),"lod_number")
    return base.signed_binary32_transport(struct.unpack("<I",struct.pack("<f",v))[0])

def levels(raw,resolve,target):
    need(type(raw) is list and 2<=len(raw)<=8,"lod_levels")
    rows=[];hit=[];last=2.
    for i,x in enumerate(raw):
        h=x["screenRelativeHeight"];w=x["fadeTransitionWidth"];rb=x["renderers"]
        need(type(h) in (float,int) and math.isfinite(h) and 0<=h<=1 and h<last
             and type(w) in (float,int) and math.isfinite(w) and 0<=w<=1 and type(rb) is list and 0<len(rb)<=512,"lod_thresholds")
        last=h
        ids=[resolve(v["renderer"]) for v in rb]
        need(len(ids)==len(set(ids)),"lod_duplicate_renderer")
        if target in ids:hit.append(i)
        rows.append(dict(height_bits=bits(h),fade_bits=bits(w),member_ids=sorted(ids)))
    need(len(hit)==1 and hit[0]>0,"lod_target_level")
    return rows,hit[0]

def source_contract(a,sp):
    src,sh,mat,tree,rows,groups,pins,old=exp.census(a)
    need(exp.choose_reps(rows,old)==sp["representatives"] and TARGET in sp["representatives"],"target_rejoin")
    k=rows[TARGET];scene=k[0][1];rid=k[0][2];f=src.file(scene)
    g=Graph(list(f.objects.values()))
    hits=[]
    for ident,o in g.table.items():
        if o.type.name!="LODGroup":continue
        body=g.body(ident);raw=body.get("m_LODs")
        need(type(raw) is list,"lod_levels")
        # Identify by the exact local source renderer PPtr; then validate
        # every renderer pointer in that group's levels against the trace.
        if any(v["renderer"].get("m_FileID")==0 and v["renderer"].get("m_PathID")==rid
               for x in raw for v in x["renderers"]):hits.append((ident,body))
    need(len(hits)==1,"lod_group_population")
    ident,t=hits[0];go=local(t["m_GameObject"],g.table,{("GameObject",1)})
    need(ident in g.ids(go) and flag(t.get("m_Enabled"))[0] is True,"lod_enabled")
    chain=g.chain(g.transform_for(go),go);world=draw.world(chain)
    w,b,rt=[json.loads(x.read_text()) for x in (a.w1,a.b02,a.renderer_trace)]
    exp.trace_contract.check(w,b,rt);rr=graph.trace_map(rt,{23,33,43})
    sb=sp["scenes"][sp["graphs"][TARGET]["scene_index"]];guid=sb["guid"]
    def resolve(ptr):
        source_id=local(ptr,g.table,{("MeshRenderer",23)})
        key=graph.native_key(rr[(23,scene,source_id)])
        need(key[0]==guid,"lod_renderer_scene")
        return str(key[1])
    target=resolve(dict(m_FileID=0,m_PathID=rid))
    need(target==sp["graphs"][TARGET]["renderer_id"],"target_rejoin")
    lv,idx=levels(t["m_LODs"],resolve,target)
    size=t["m_Size"];ref=vec(t["m_LocalReferencePoint"],("x","y","z"))
    need(type(size) in (int,float) and math.isfinite(size) and 0<size<=1e5,"lod_size")
    fm=t["m_FadeMode"];anim=flag(t.get("m_AnimateCrossFading"))[0]
    need(type(fm) is int and fm in (0,1,2) and anim is not None,"lod_fade_schema")
    return dict(target_level=idx,levels=lv,size_bits=bits(size),reference_bits=[bits(x) for x in ref],
                world=world,fade_mode=fm,animate_cross_fading=anim)

def sources(scene,cohort):
    # Use the exact preceding proven projection observer; replace only its
    # view/light loop with the natural camera size protocol.
    scene,cohort=vis.sources(scene,cohort)
    scene=once(scene,"   public Blob mesh;public Blob[] scenes;public RankSceneGraph[] graphs;",
                "   public Blob mesh;public Blob[] scenes;public RankSceneGraph[] graphs;public RankLodContract lod_contract;")
    scene=once(scene,"   public List<RankVisibilityView> visibility=new List<RankVisibilityView>();",
                """   public List<RankVisibilityView> visibility=new List<RankVisibilityView>();
   public List<RankLodView> lod_views=new List<RankLodView>();
   public bool lod_source_exact,lod_unchanged,quality_unchanged;""")
    scene=once(scene," static void RSceneOne(RankInput",(HERE/"NaturalLod.inc.cs").read_text()+"\n static void RSceneOne(RankInput")
    scene=once(scene,"     string oldR=EditorJsonUtility.ToJson(rend)","""     var lc=sp.lod_contract;Need(lc!=null);
     var lod=RankFindLod(roots,rend,sb.guid,lc);r.lod_source_exact=true;
     var lodJson=EditorJsonUtility.ToJson(lod);float oldBias=QualitySettings.lodBias;int oldMaxLod=QualitySettings.maximumLODLevel;
     string oldR=EditorJsonUtility.ToJson(rend)""")
    start="       Vector3[] views={new Vector3(1,1,-2),new Vector3(-2,1,1),new Vector3(-1,-1,2),new Vector3(2,-1,-1)};"
    end="     }finally{\n       rend.enabled=true;"
    i=scene.index(start);j=scene.index(end,i)
    scene=scene[:i]+(HERE/"CameraLoop.inc.cs").read_text()+"\n"+scene[j:]
    scene=once(scene,"       r.isolation_restored=checks.All(q=>q());","""       r.isolation_restored=checks.All(q=>q());
       r.lod_unchanged=EditorJsonUtility.ToJson(lod)==lodJson&&RankCheckLod(lod,rend,sb.guid,lc);
       r.quality_unchanged=Bits(QualitySettings.lodBias)==Bits(oldBias)&&QualitySettings.maximumLODLevel==oldMaxLod;""")
    old='Need(r.visibility.Count==4&&r.captures==12+(r.state=="B"?(g.graph_index==0?8:4):0)&&r.links_unassigned'
    scene=once(scene,old,"Need(r.visibility.Count==8&&r.lod_views.Count==8&&r.captures==24&&r.lod_source_exact&&r.lod_unchanged&&r.quality_unchanged&&r.links_unassigned")
    cohort=once(cohort,"   public int[] mesh_indices,representatives;","   public int[] mesh_indices,representatives;public RankLodContract lod_contract;")
    cohort=once(cohort,"foreach(int gi in new int[]{0,5})","foreach(int gi in new int[]{0})")
    cohort=once(cohort,"m.scenes=sp.scenes;\n     var row=new RankSceneRow","m.scenes=sp.scenes;m.lod_contract=sp.lod_contract;\n     var row=new RankSceneRow")
    cohort=once(cohort,"r.rows.Count==6&&","r.rows.Count==3&&")
    return scene,cohort

def stage(a,out):
    history();q={};exp.stage(a,q)
    need(q["status"]=="PREPARED_ONLY" and q["same_export_exact_active_slots"]==92 and q["source_to_export_geometry_meshes_exact"]==12,"expanded_stage")
    sp=json.loads((a.private/"cohort.json").read_text())
    need(set(sp["representatives"])=={v["graph"] for v in vis.history()["representative_draw_rows"]},"target_rejoin")
    out.update(q,phase="authenticate_original_lod_members")
    lc=source_contract(a,sp);sp["lod_contract"]=lc
    base.dump(a.private/"cohort.json",sp);exp.write_input_marker(a.private,a.run_id);exp.check_input_marker(a.private,a.run_id)
    ed=a.unity_project/"Assets/Editor";s=ed/"Rank2SceneDraw.cs";c=ed/"Rank2ExpandedCohort.cs"
    x,y=sources(s.read_text(),c.read_text());s.write_text(x);c.write_text(y)
    out.update(status="PREPARED_ONLY",phase="complete",source_lod_group_membership_authenticated=True,
        source_lod_level_count=len(lc["levels"]),target_lod_level=lc["target_level"],
        source_lod_members_count=sum(len(x["member_ids"]) for x in lc["levels"]),planned_captures=72,
        planned_views=8,only_target_graph_ordinal=TARGET,forced_lod_selection=False,source_lod_or_quality_mutated=False)

def safe_lod(v):
    need(type(v) is dict and type(v.get("view")) is int and 0<=v["view"]<VIEWS and type(v.get("estimated_level")) is int
         and -1<=v["estimated_level"]<=7 and type(v.get("frustum_contains_candidates")) is bool
         and type(v.get("target_level_allowed_by_quality")) is bool and type(v.get("natural_group_enabled")) is bool,
         "lod_view_schema")
    return {k:v[k] for k in ("view","estimated_level","frustum_contains_candidates","target_level_allowed_by_quality","natural_group_enabled")}

def camera_rollback(private,direction,state):
    off=direction*4
    def read(v,k):return draw.read_frame(private/f"scene-0-{state}-{v}-{k}.f32")[0]
    return all(read(off+1,k)==read(off+3,k) for k in draw.FRAMES)

def classify(views,rows,level):
    by={v["view"]:v for v in views}
    need(set(by)==set(range(8)),"lod_view_population")
    for s in draw.STATES:
        row=rows[s];rv=row["lod_views"]
        need(len(rv)==8 and [x["view"] for x in rv]==list(range(8)),"lod_view_population")
        need(all(x["target_level_allowed_by_quality"] and x["natural_group_enabled"] for x in rv),"lod_quality")
        for d in range(2):
            k=4*d
            need(rv[k+1]["estimated_level"]==rv[k+3]["estimated_level"]==level-1 and rv[k+2]["estimated_level"]==level,"lod_camera_band")
    result=[]
    for d in range(2):
        k=4*d
        states={}
        for s in draw.STATES:
            # Both adjacent contexts use the same near camera size; the
            # middle context targets the source level's natural band.
            near=by[k+1][s];target=by[k+2][s];back=by[k+3][s]
            states[s]=dict(near_contribution=near["contribution"],target_contribution=target["contribution"],
                target_chromatic=target["chromatic"],near_restored_contribution=back["contribution"],
                all_three_contexts_have_projected_candidates=all(rows[s]["lod_views"][i]["frustum_contains_candidates"] for i in (k+1,k+2,k+3)),
                natural_size_switch_observed=all(rows[s]["lod_views"][i]["frustum_contains_candidates"] for i in (k+1,k+2,k+3))
                    and near["contribution"]==back["contribution"]==0 and target["contribution"]>0)
        result.append(dict(direction=d,states=states))
    return result

def verify(a,out):
    history();out["phase"]="receipt";out.update(probe.log_categories(a.private))
    errs=[]
    for name in ("editor.log","editor-stdout.log"):
        p=a.private/name
        if p.is_file():
            with p.open(encoding="utf8",errors="replace") as log:
                for l in log:
                    for f,x,y,c in re.findall(r"\b(Rank2SceneDraw\.cs|Rank2ExpandedCohort\.cs)\((\d{1,5}),(\d{1,5})\):\s*error\s+(CS\d{4})\b",l):
                        row=dict(file=f,line=int(x),column=int(y),code=c)
                        if row not in errs and len(errs)<32:errs.append(row)
    out["lod_observer_compiler_locations"]=errs
    p=a.private/"editor-exit-code";child=None
    if p.is_file():
        v=p.read_text().strip();need(re.fullmatch(r"\d{1,3}",v) is not None and 0<=int(v)<=255,"child_exit");child=int(v)
    cp=vis.checkpoints(a.private,a.run_id);out.update(child_exit=child,unity_step_exit=a.exit_code,checkpoints=cp,method_entered="entry" in cp)
    state=base.private_receipt_state(a.private,a.run_id);out.update(state)
    exp.check_input_marker(a.private,a.run_id)
    cfg=json.loads((a.private/"binding.json").read_text());sp=json.loads((a.private/"cohort.json").read_text())
    out["protected_export_bytes_unchanged"]=mip.protection_matches(a.project,cfg["protected"])
    need(out["protected_export_bytes_unchanged"],"protected_export_changed")
    need(state["receipt_readiness"]=="ready_for_receipt_validation","editor_receipt")
    r=json.loads((a.private/"receipt.json").read_text())
    need(r.get("run_id")==a.run_id and r.get("private_guard") is True and r.get("backend")=="Vulkan" and r.get("unity_version")=="2021.3.45f2","receipt_run")
    if r.get("phase") in (*PHASES,"start"):out["editor_phase"]=r["phase"]
    if r.get("failure_category") in ("InvalidOperationException","ArgumentException","IOException","FileNotFoundException","NullReferenceException","UnityException","MissingReferenceException","IndexOutOfRangeException"):out["editor_failure_category"]=r["failure_category"]
    out.update(shader_identity=r.get("shader_identity") is True,shader_supported=r.get("shader_supported") is True,
        shader_errors=r.get("shader_errors") if type(r.get("shader_errors")) is int and 0<=r["shader_errors"]<=10000 else None,
        native_exact=r.get("native_exact") if type(r.get("native_exact")) is int and 0<=r["native_exact"]<=3 else None,
        exact_A=adm.accepted_row(r.get("a")),exact_B=adm.accepted_row(r.get("b")),exact_A_restored=adm.accepted_row(r.get("restored")),
        rollback_files_exact=r.get("rollback_files_exact") is True)
    adm.safe_material_rows(r,out)
    rows=[]
    for x in r.get("rows",[])[:3]:
        if x.get("graph_index")!=0 or x.get("state") not in draw.STATES:break
        y=dict(graph=0,state=x["state"],captures=x.get("captures") if type(x.get("captures")) is int and 0<=x["captures"]<=24 else None,**{k:x.get(k) is True for k in FLAGS})
        # vis.safe_projection restricts view index to <4. Preserve its exact
        # accounting checks on a locally normalized index, then restore it.
        y["visibility"]=[]
        for v in x.get("visibility",[])[:8]:
            i=v.get("view");need(type(i) is int and 0<=i<8,"lod_view_schema")
            v2=vis.safe_projection(dict(v,view=i%4));v2["view"]=i;y["visibility"].append(v2)
        y["lod_views"]=[safe_lod(v) for v in x.get("lod_views",[])[:8]]
        rows.append(y)
    out["scene_rows"]=rows;out["actual_captures"]=sum(x["captures"] or 0 for x in rows)
    views=[]
    for v in range(VIEWS):
        try:views.append(draw.frame_metrics(a.private,0,v))
        except (OSError,ValueError,TypeError):pass
    out.update(views=views,actual_views=len(views))
    need(child==a.exit_code==0 and tuple(cp)==PHASES and r.get("status")=="OBSERVED" and out["shader_identity"] and out["shader_supported"] and out["shader_errors"]==0,"editor_completion")
    need(out["native_exact"]==3 and out["exact_A"] and out["exact_B"] and out["exact_A_restored"] and out["rollback_files_exact"],"material_aba")
    need(len(rows)==3 and {v["state"] for v in rows}==set(draw.STATES)
         and all(all(x[k] for k in FLAGS) and x["captures"]==24 and len(x["visibility"])==8 and len(x["lod_views"])==8 for x in rows)
         and out["actual_captures"]==72 and len(views)==8,"target_rows")
    by={v["state"]:v for v in rows}
    need(by["A"]["visibility"]==by["B"]["visibility"]==by["restored"]["visibility"]
         and by["A"]["lod_views"]==by["B"]["lod_views"]==by["restored"]["lod_views"],"projection_drift")
    need(all(camera_rollback(a.private,d,s) for d in range(2) for s in draw.STATES),"camera_rollback")
    need(all(v[s]["error_magenta_like"]==0 for v in views for s in draw.STATES),"magenta_like")
    level=sp["lod_contract"]["target_level"];result=classify(views,by,level)
    draw.disk(a,cfg,dict(mesh=sp["meshes"][0]["mesh"],scenes=sp["scenes"]))
    for m in sp["meshes"][1:]:
        x=m["mesh"];p=a.unity_project/x["asset_path"]
        need(base.digest(p.read_bytes())==x["sha256"] and base.digest(p.with_name(p.name+".meta").read_bytes())==x["meta_sha256"],"disk_rollback")
    out.update(status=STATUS,phase="complete",target_lod_level=level,source_lod_runtime_contract_exact=True,
        natural_camera_band_observations=result,natural_size_switch_directions=sum(all(x["states"][s]["natural_size_switch_observed"] for s in draw.STATES) for x in result),
        native_target_band_chromatic_directions=sum(x["states"]["B"]["target_chromatic"]>0 for x in result),
        prior_invisible_baseline_reproduced_views=sum(v["view"] in (0,4) and all(v[s]["contribution"]==0 for s in draw.STATES) for v in views),
        camera_rollback_exact=True,source_lod_or_quality_mutated=False,forced_lod_selection=False,
        all_prior_strict_views_accepted=False,white_mesh_repair_verified=False,original_game_runtime_verified=False,production=False)

SAFE={"prior_visibility","prior_invisible","prior_lod","prior_light","lod_number","lod_levels","lod_thresholds","lod_duplicate_renderer","lod_target_level","target_rejoin","lod_group_population","lod_enabled","lod_renderer_scene","lod_size","lod_fade_schema","expanded_stage","lod_view_schema","lod_view_population","lod_quality","lod_camera_band","camera_rollback"}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","stage","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","pre-receipt","unity-project","private","out"):
        p.add_argument("--"+k,type=Path,required=k=="out")
    p.add_argument("--run-id",default="");p.add_argument("--exit-code",type=int,default=0);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_renderer_draw_verified=False,original_game_runtime_verified=False,
        white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        history()
        with (a.out.parent/("gt-natural-lod-"+a.mode+"-private.log")).open("w") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            {"prepare":exp.prepare,"stage":stage,"verify":verify}[a.mode](a,out)
    except Exception as e:out.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE|vis.SAFE|exp.SAFE else "private_failure")
    base.dump(a.out,out);print("GT_DISTINCT_RANK_NATURAL_LOD "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (exp.PREP,"PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
