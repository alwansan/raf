"""Target only the two incomplete visual cases of expanded rank2 cohort.
Unchanged source-derived shader, mesh, material/keywords and naturally active
renderer. A/B/A PNG/native plus antipodal camera views; on three previously
failed baseline views only, diagnostic light direction A/B/A. Geometric
projection is a conservative CPU observation, not an exact GPU raster oracle.
No original scene lighting/game/Android claim, no weakening of prior gate.
"""
import argparse,contextlib,json,re
from pathlib import Path
from tools.gt_distinct_rank_expanded_cohort import audit as exp
from tools.gt_distinct_rank_scene_draw import audit as draw
from tools.gt_distinct_rank_material_admission import audit as adm
from tools.gt_distinct_rank_admission_probe import audit as probe
from tools.gt_distinct_rank_mip_import import audit as mip
from tools.gt_top_engine_mip_import import audit as base
HERE=Path(__file__).parent
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46583907514.json")
TARGETS=(0,5)
BASELINES={(0,0),(0,1),(5,1)}
VIEWS=4
PHASES=("entry","environment","guard","stage","draw_A","native_B","draw_B","rollback_A","draw_restored","complete")
STATUS="OBSERVED_RANK2_TWO_VISIBILITY_CASES_DIAGNOSTIC"
FLAGS=("scene_identity","renderer_identity","filter_identity","owner_identity","natural_active","world_exact","layer_exact","mesh_identity","mesh_bytes_exact","material_identity","keywords_exact","links_unassigned","component_restored","isolation_restored","disk_scene_exact","forward_path")
need=base.need

def history():
    d=json.loads(HISTORY.read_text());r=d["actual_report"];pre=d["source_prestage_report"]
    need(d["run"]==46583907514 and d["head"]=="e247766a375c6b718d45d0d1df075aef7bf1ac8e"
         and d["conclusion"]=="failure" and d["plan_conclusion"]==d["runner_conclusion"]==d["documentation_plan_conclusion"]=="success"
         and d["ten_controls_success"] is True and d["same_export_stage_success"] is True
         and pre["status"]==exp.PREP and pre["source_active_geometry_slots"]==92 and pre["source_meshes_geometry_authenticated"]==12
         and r["failure_reason"]=="representative_draw" and r["child_exit"]==r["unity_step_exit"]==0
         and r["checkpoints"]==list(exp.PHASES) and r["native_graphs"]==r["restored_graphs"]==92
         and r["native_meshes"]==r["restored_meshes"]==12 and r["native_exact"]==3
         and r["actual_new_mesh_draws"]==11 and r["actual_captures"]==66 and r["actual_views"]==22
         and r["shader_errors"]==0 and r["protected_export_bytes_unchanged"] is True and r["rollback_files_exact"] is True
         and all(adm.accepted_row(r["material_"+k]) for k in ("a","b","restored"))
         and all(all(x[k] is True for k in FLAGS) and x["captures"]==6 for x in r["representative_draw_rows"])
         and len({(v["graph"],v["view"]) for v in r["views"]})==22
         and {(v["graph"],v["view"]) for v in r["views"] if not v["chromatic"]}==BASELINES
         and {(v["graph"],v["view"]) for v in r["views"] if not v["contribution"]}=={(0,0),(0,1)}
         and all(v["exact_repeat"] and v["error_magenta_like"]==0 for v in r["views"])
         and r["white_mesh_repair_verified"] is False,"prior_partial_draw")
    return r

def once(s,old,new):
    need(s.count(old)==1,"observer_anchor")
    return s.replace(old,new,1)

def sources(scene,cohort):
    scene=once(scene,"using System.Globalization;","using System.Globalization;\nusing Unity.Collections;")
    scene=once(scene," [Serializable] public class RankSceneRow {",""" [Serializable] public class RankVisibilityView {
   public int view,triangles,projected_candidates,positive_winding,negative_winding,degenerate_projection,lod_memberships,lod_enabled_memberships,lod_level0_memberships;
   public bool bounds_intersects,shadow_only,force_off,property_block,camera_occlusion;
 }
 [Serializable] public class RankSceneRow {
   public List<RankVisibilityView> visibility=new List<RankVisibilityView>();""")
    scene=once(scene," static void RSceneOne(RankInput", (HERE/"Projection.inc.cs").read_text()+"\n static void RSceneOne(RankInput")
    scene=once(scene,"Vector3[] views={new Vector3(1,1,-2),new Vector3(-2,1,1)};","Vector3[] views={new Vector3(1,1,-2),new Vector3(-2,1,1),new Vector3(-1,-1,2),new Vector3(2,-1,-1)};")
    scene=once(scene,"for(int v=0;v<2;v++){","for(int v=0;v<views.Length;v++){")
    scene=once(scene,"         // Disabled control only after original natural activation was proved.","         r.visibility.Add(RankProject(mesh,rend,cam,roots,v));\n         // Disabled control only after original natural activation was proved.")
    scene=once(scene,"         r.forward_path&=cam.actualRenderingPath==RenderingPath.Forward;","""         r.forward_path&=cam.actualRenderingPath==RenderingPath.Forward;
         // Only the three previously failed Native baseline views. Light
         // direction changes, never the source shader, material or object.
         if(r.state=="B"&&((g.graph_index==0&&v<2)||(g.graph_index==5&&v==1))){
           var oldLight=sun.transform.rotation;
           try{
             sun.transform.rotation=cam.transform.rotation;
             rend.enabled=false;RSceneCapture(cam,rt,priv,r,v,"clear_alt");rend.enabled=true;
             Need(RSceneLinks(rend,mf,mesh,mat,cfg,sh,native));
             RSceneCapture(cam,rt,priv,r,v,"source_alt");RSceneCapture(cam,rt,priv,r,v,"repeat_alt");
           }finally{sun.transform.rotation=oldLight;rend.enabled=true;}
           RSceneCapture(cam,rt,priv,r,v,"restored_light");
           r.links_unassigned&=RSceneLinks(rend,mf,mesh,mat,cfg,sh,native);
         }""")
    scene=once(scene,"Need(r.captures==6&&r.links_unassigned","Need(r.visibility.Count==4&&r.captures==12+(r.state==\"B\"?(g.graph_index==0?8:4):0)&&r.links_unassigned")
    cohort=once(cohort," public static void Run(){",""" static void TargetVisibilityState(RankInput c,ExpandedInput sp,ExpandedResult r,Shader sh,string root,string priv,string label,bool native){
   foreach(int gi in new int[]{0,5}){
     Need(sp.representatives.Contains(gi));
     var g=sp.graphs[gi];var m=sp.meshes[sp.mesh_indices[gi]];m.scenes=sp.scenes;
     var row=new RankSceneRow{graph_index=gi,state=label};r.rows.Add(row);
     RSceneOne(c,m,g,row,sh,root,priv,native);
   }
 }
 public static void Run(){""")
    cohort=once(cohort,"r.a=RankObserve(c,root,false);Need(RankAccepted(r.a));","r.a=RankObserve(c,root,false);Need(RankAccepted(r.a));\n     ExpandedPhase(r,priv,run,\"draw_A\");TargetVisibilityState(c,sp,r,sh,root,priv,\"A\",false);")
    start="       ExpandedPhase(r,priv,run,\"census_B\");ExpandedCensus(c,sp,r,sh,root,true);"
    end="         RSceneOne(c,m,g,row,sh,root,priv,true);\n       }"
    # End anchor belongs to Run's existing loop, not the added helper.
    i=cohort.find(start);j=cohort.find(end,i)
    need(i>=0 and j>=0,"observer_anchor")
    cohort=cohort[:i]+"""       ExpandedPhase(r,priv,run,"draw_B");TargetVisibilityState(c,sp,r,sh,root,priv,"B",true);"""+cohort[j+len(end):]
    cohort=once(cohort,"ExpandedPhase(r,priv,run,\"census_A\");","ExpandedPhase(r,priv,run,\"draw_restored\");")
    cohort=once(cohort,"ExpandedCensus(c,sp,r,sh,root,false);","TargetVisibilityState(c,sp,r,sh,root,priv,\"restored\",false);")
    cohort=once(cohort,"r.rows.Count==11&&","r.rows.Count==6&&")
    return scene,cohort

def stage(a,out):
    history();q={};exp.stage(a,q)
    need(q["status"]=="PREPARED_ONLY" and q["same_export_exact_active_slots"]==92 and q["source_to_export_geometry_meshes_exact"]==12,"expanded_stage")
    sp=json.loads((a.private/"cohort.json").read_text())
    old=history()
    need(set(sp["representatives"])=={r["graph"] for r in old["representative_draw_rows"]} and set(TARGETS)<=set(sp["representatives"])
         and len({sp["mesh_indices"][g] for g in TARGETS})==2,"target_rejoin")
    ed=a.unity_project/"Assets/Editor"
    s=ed/"Rank2SceneDraw.cs";c=ed/"Rank2ExpandedCohort.cs"
    x,y=sources(s.read_text(),c.read_text())
    s.write_text(x);c.write_text(y)
    exp.check_input_marker(a.private,a.run_id)
    out.update(q,status="PREPARED_ONLY",phase="complete",target_graph_ordinals=list(TARGETS),
        prior_representatives_rejoined=True,planned_captures=84,planned_fixed_light_views=8,
        planned_light_direction_controls=3,diagnostic_geometry_projection=True,prior_successful_nine_draws_not_repeated=True)

def checkpoints(private,run):
    found=[]
    for p in PHASES:
        f=private/("checkpoint-cohort-"+p)
        if f.is_file():
            need(f.stat().st_size<=256 and f.read_text()==run+"\ncohort-"+p+"\n","checkpoint_run")
            found.append(p)
    regular=tuple(p for p in found if p!="rollback_A")
    seq=tuple(p for p in PHASES if p!="rollback_A")
    need(regular==seq[:len(regular)] and ("rollback_A" not in found or "native_B" in found)
         and ("draw_restored" not in found or "rollback_A" in found),"checkpoint_order")
    return found

def safe_projection(row):
    ints=("view","triangles","projected_candidates","positive_winding","negative_winding","degenerate_projection","lod_memberships","lod_enabled_memberships","lod_level0_memberships")
    bools=("bounds_intersects","shadow_only","force_off","property_block","camera_occlusion")
    need(type(row) is dict and all(type(row.get(k)) is int and 0<=row[k]<=2000000 for k in ints)
         and all(type(row.get(k)) is bool for k in bools),"projection_schema")
    need(row["view"]<VIEWS and row["triangles"]>0 and row["projected_candidates"]<=row["triangles"]
         and sum(row[k] for k in ("positive_winding","negative_winding","degenerate_projection"))==row["projected_candidates"]
         and row["lod_enabled_memberships"]<=row["lod_memberships"] and row["lod_level0_memberships"]<=row["lod_memberships"],"projection_accounting")
    return {k:row[k] for k in (*ints,*bools)}

def light_metrics(private,g,v):
    def read(label):return draw.read_frame(private/f"scene-{g}-B-{v}-{label}.f32")
    a=read("source");clear=read("clear");b=read("source_alt");bc=read("clear_alt");repeat=read("repeat_alt");restored=read("restored_light")
    need(b[0]==repeat[0] and a[0]==restored[0] and clear[0]==bc[0],"light_rollback")
    return dict(graph=g,view=v,alternate=draw.color_metrics(bc[1],b[1]),
        light_direction_different_pixels=sum(draw.delta(a[1],b[1])),light_rollback_exact=True)

def expected_captures(g,state):
    return 12+(4*sum(x==g for x,_ in BASELINES) if state=="B" else 0)

def verify(a,out):
    old=history();out["phase"]="receipt";out.update(probe.log_categories(a.private))
    errs=[]
    for name in ("editor.log","editor-stdout.log"):
        p=a.private/name
        if p.is_file():
            with p.open(encoding="utf8",errors="replace") as log:
                for line in log:
                    for file,x,y,c in re.findall(r"\b(Rank2SceneDraw\.cs|Rank2ExpandedCohort\.cs)\((\d{1,5}),(\d{1,5})\):\s*error\s+(CS\d{4})\b",line):
                        q=dict(file=file,line=int(x),column=int(y),code=c)
                        if q not in errs and len(errs)<32:errs.append(q)
    out["visibility_observer_compiler_locations"]=errs
    p=a.private/"editor-exit-code";child=None
    if p.is_file():
        v=p.read_text().strip();need(re.fullmatch(r"\d{1,3}",v) is not None and 0<=int(v)<=255,"child_exit");child=int(v)
    cp=checkpoints(a.private,a.run_id);out.update(child_exit=child,unity_step_exit=a.exit_code,checkpoints=cp,method_entered="entry" in cp)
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
    for x in r.get("rows",[])[:6]:
        g=x.get("graph_index");st=x.get("state")
        if g not in TARGETS or st not in draw.STATES:break
        y=dict(graph=g,state=st,captures=x.get("captures") if type(x.get("captures")) is int and 0<=x["captures"]<=20 else None,
            **{k:x.get(k) is True for k in FLAGS})
        y["visibility"]=[safe_projection(v) for v in x.get("visibility",[])[:4]]
        rows.append(y)
    out["scene_rows"]=rows
    out["actual_captures"]=sum(x["captures"] or 0 for x in rows)
    views=[];lights=[]
    for g in TARGETS:
        for v in range(VIEWS):
            try:views.append(draw.frame_metrics(a.private,g,v))
            except (OSError,ValueError,TypeError):pass
            if (g,v) in BASELINES:
                try:lights.append(light_metrics(a.private,g,v))
                except (OSError,ValueError,TypeError):pass
    out.update(views=views,light_controls=lights,actual_views=len(views),actual_light_controls=len(lights))
    need(child==a.exit_code==0 and tuple(cp)==PHASES and r.get("status")=="OBSERVED" and out["shader_identity"] and out["shader_supported"] and out["shader_errors"]==0,"editor_completion")
    need(out["native_exact"]==3 and out["exact_A"] and out["exact_B"] and out["exact_A_restored"] and out["rollback_files_exact"],"material_aba")
    need(len(rows)==6 and {(x["graph"],x["state"]) for x in rows}=={(g,st) for g in TARGETS for st in draw.STATES}
         and all(all(x[k] for k in FLAGS) and x["captures"]==expected_captures(x["graph"],x["state"])
                 and [v["view"] for v in x["visibility"]]==list(range(VIEWS)) for x in rows),"target_rows")
    need(out["actual_captures"]==84 and len(views)==8 and len(lights)==3,"pixel_controls")
    # Projected geometry and renderer-state observations must repeat across
    # PNG/native/PNG. These are not raster coverage or LOD-selection proof.
    by={(x["graph"],x["state"]):x for x in rows}
    need(all(by[g,"A"]["visibility"]==by[g,"B"]["visibility"]==by[g,"restored"]["visibility"] for g in TARGETS),"projection_drift")
    prior={(v["graph"],v["view"]):v for v in old["views"]}
    baseline=[]
    for v in views:
        k=(v["graph"],v["view"])
        if v["view"]<2:baseline.append(all(v["B"][x]==prior[k][x] for x in ("contribution","chromatic","error_magenta_like")))
    out["prior_native_baseline_reproduced_views"]=sum(baseline)
    draw.disk(a,cfg,dict(mesh=sp["meshes"][0]["mesh"],scenes=sp["scenes"]))
    for m in sp["meshes"][1:]:
        x=m["mesh"];p=a.unity_project/x["asset_path"]
        need(base.digest(p.read_bytes())==x["sha256"] and base.digest(p.with_name(p.name+".meta").read_bytes())==x["meta_sha256"],"disk_rollback")
    need(all(v[st]["error_magenta_like"]==0 for v in views for st in draw.STATES)
         and all(v["alternate"]["error_magenta_like"]==0 for v in lights),"magenta_like")
    # Observed diagnostic result, even if neither alternate view nor light
    # explains invisibility. The earlier strict 22-view gate stays failed.
    out.update(status=STATUS,phase="complete",targeted_diagnostic_completed=True,
        all_prior_strict_views_accepted=False,original_scene_dependency_closure_verified=False,
        original_renderer_draw_verified=False,white_mesh_repair_verified=False,production=False)

SAFE={"prior_partial_draw","observer_anchor","expanded_stage","target_rejoin","checkpoint_run","checkpoint_order","projection_schema","projection_accounting","light_rollback","child_exit","protected_export_changed","editor_receipt","receipt_run","editor_completion","material_aba","target_rows","pixel_controls","projection_drift","disk_rollback","magenta_like","input_commitment"}
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("prepare","stage","verify"))
    for k in ("original","manifest","project","w1","b02","renderer-trace","plan","pre-receipt","unity-project","private","out"):
        p.add_argument("--"+k,type=Path,required=k=="out")
    p.add_argument("--run-id",default="");p.add_argument("--exit-code",type=int,default=0);a=p.parse_args()
    out=dict(status="INCONCLUSIVE",phase="start",original_renderer_draw_verified=False,original_game_runtime_verified=False,
        white_mesh_repair_verified=False,production=False,android_device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        history()
        with (a.out.parent/("gt-visibility-"+a.mode+"-private.log")).open("w") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            {"prepare":exp.prepare,"stage":stage,"verify":verify}[a.mode](a,out)
    except Exception as e:out.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in SAFE|exp.SAFE else "private_failure")
    base.dump(a.out,out);print("GT_DISTINCT_RANK_VISIBILITY_PROBE "+json.dumps(out,sort_keys=True))
    return 0 if out["status"] in (exp.PREP,"PREPARED_ONLY",STATUS) else 2
if __name__=="__main__":raise SystemExit(main())
