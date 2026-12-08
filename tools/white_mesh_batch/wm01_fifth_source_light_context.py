"""Same-instance fifth source-light metadata census, no new acquisition.

Capture only the authenticated original scene owners of the three already
admitted fifth renderer/filter graphs during the next private source replay.
Diagnostic dose contrast remains separate from original light contribution.
"""
import argparse,json,unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_fifth_shader_scene_transaction as aba
from tools.white_mesh_batch import wm01_fifth_residual_light as light
from tools.white_mesh_batch import wm01_second_cohort_light_context as precedent
from tools.white_mesh_batch import wm01_original_scene_context as context
from tools.gt_original_light_hierarchy.audit import local,flag,vec,qnorm,rotation_chain,kind

scope=aba.baseline.scope;need=aba.need;load=aba.load
enum=precedent.enum;finite=precedent.finite;finite_color=precedent.finite_color;mask_state=precedent.mask_state
FIELDS=precedent.FIELDS;RENDER_FIELDS=precedent.RENDER_FIELDS;RENDERER_FIELDS=precedent.RENDERER_FIELDS

def history():
    light.history()
    p=load(Path("clients/WHITE_MESH/actual-47594096023.json"));q=p["observation"]
    need((p["run_id"],p["head_sha"],p["conclusion"])==(47594096023,"abac0410b432bc78aaa6514f72495ac8b2e178d1","success"))
    need(q["light_context"]["source_light_counts"]["light_headers"]==107 and q["light_context"]["source_light_counts"]["serialized_active"]==106)
    need(q["light_context"]["runtime_contribution_verified"] is q["light_context"]["original_lighting_reproduced"] is False)

def staged_owners(source):
    folder=source.a.original/"Raft_Data"
    rows={p.name:p for p in folder.iterdir() if p.is_file() and not p.is_symlink() and "Raft_Data/"+p.name in source.records and not p.name.endswith((".resS",".resource"))}
    need(0<len(rows)<=256)
    return rows

def restricted_file(source,paths):
    def read(n):
        need(n in paths and paths[n].is_file() and not paths[n].is_symlink())
        return source.file(n)
    return read

def illumination(g,chosen,chains,owner,paths,file,diagnostic=None,*,admitted_scene_count=None):
    # Only bounded phase and aggregate counts may be emitted on failure.
    progress=diagnostic if diagnostic is not None else {}
    progress.update(phase="scene_table_bound",scene_object_count=len(g.table))
    # Default remains unchanged. Only the exact previously measured
    # same-source owner and all three admitted cases may exceed the bound.
    if admitted_scene_count is None:
        need(0<len(g.table)<=250000 and 1<=len(chosen)<=3)
    else:
        need(admitted_scene_count==253566 and len(g.table)==admitted_scene_count and [c["case_index"] for c in chosen]==[0,1,2])
    progress["phase"]="renderer_pointer_census"
    from scripts.w1_probe_original_shader_links import resolve_pointer
    def resolve(n,p):return resolve_pointer(n,[x.path for x in file(n).externals],p)
    def lookup(k):
        if k[0] not in paths:return "owner_unavailable",None
        o=file(k[0]).objects.get(k[1])
        return ("typed",o.type.name) if o is not None else ("object_unavailable",None)
    cases=[]
    for i,c in enumerate(chosen):
        rid=c["row"]["renderer"];r=g.body(rid);q=chains[rid]
        cases.append(dict(case_index=c["case_index"],source_hierarchy_depth=len(q["chain"]),
            renderer_field_presence={k:k in r for k in RENDERER_FIELDS},
            renderer_pointer_census=context.classify_pointer_rows(context.pointers(r),owner,resolve,lookup),
            active_light_mask_counts=Counter(),active_directional_mask_counts=Counter()))
    counts=Counter();types=Counter();active_types=Counter();mapping=Counter();modes=Counter();shadow_types=Counter();present=Counter();settings=[]
    progress["phase"]="light_header_bound"
    for i,obj in g.table.items():
        typ=obj.type.name
        if typ in ("RenderSettings","LightmapSettings","LightingSettings","LightProbes","ReflectionProbe"):
            if typ=="ReflectionProbe":
                counts["reflection_probe_headers"]+=1;continue
            try:
                r=g.body(i)
                item=dict(type=typ,decoded=True,pointers=context.classify_pointer_rows(context.pointers(r),owner,resolve,lookup))
                if typ=="RenderSettings":
                    item.update(field_presence={k:k in r for k in RENDER_FIELDS},ambient_mode=enum(r.get("m_AmbientMode"),{0,1,3,4}),ambient_intensity_finite=finite(r.get("m_AmbientIntensity")),
                        reflection_intensity_finite=finite(r.get("m_ReflectionIntensity")))
                settings.append(item)
            except Exception:settings.append(dict(type=typ,decoded=False))
        if typ!="Light":continue
        counts["light_headers"]+=1;progress.update(phase="light_header_bound",light_headers_seen=counts["light_headers"]);need(counts["light_headers"]<=4096)
        try:
            d=g.body(i);counts["light_decoded"]+=1
            go=local(d["m_GameObject"],g.table,{("GameObject",1)});need(i in g.ids(go))
            chain=g.chain(g.transform_for(go),go);enabled=flag(d.get("m_Enabled"))[0]
            need(enabled is not None and all(a is not None for a,_,_ in chain))
            active=enabled and all(a for a,_,_ in chain)
            counts["complete_hierarchy"]+=1;counts["serialized_active" if active else "serialized_inactive"]+=1
        except Exception:
            counts["activity_unproved"]+=1;continue
        t=enum(d.get("m_Type"),{0,1,2,3,4});types[t]+=1
        if not active:continue
        active_types[t]+=1
        mapping[enum(d.get("m_Lightmapping"),{1,2,4})]+=1
        modes[enum(d.get("m_RenderMode"),{0,1,2})]+=1
        sh=d.get("m_Shadows");shadow_types[enum(sh.get("m_Type") if isinstance(sh,dict) else None,{0,1,2})]+=1
        for k in FIELDS:present[k]+=k in d
        counts["active_color_finite"]+=finite_color(d.get("m_Color"))
        counts["active_intensity_finite"]+=finite(d.get("m_Intensity"))
        counts["active_intensity_positive"]+=finite(d.get("m_Intensity")) and d["m_Intensity"]>0
        counts["active_range_finite"]+=finite(d.get("m_Range"))
        try:
            trs=[(a,qnorm(vec(td.get("m_LocalRotation"),("x","y","z","w"))),vec(td.get("m_LocalPosition"),("x","y","z")),vec(td.get("m_LocalScale"),("x","y","z"))) for a,_,td in chain]
            rotation_chain(trs);counts["active_finite_trs_and_forward"]+=1
        except Exception:counts["active_trs_unproved"]+=1
        for j,c in enumerate(chosen):
            st=mask_state(d.get("m_CullingMask"),chains[c["row"]["renderer"]]["layer"])
            cases[j]["active_light_mask_counts"][st]+=1
            if t=="1":cases[j]["active_directional_mask_counts"][st]+=1
    progress.update(phase="count_consistency",light_headers_seen=counts["light_headers"])
    need(counts["light_headers"]==counts["complete_hierarchy"]+counts["activity_unproved"])
    need(counts["complete_hierarchy"]==counts["serialized_active"]+counts["serialized_inactive"])
    need(sum(types.values())==counts["complete_hierarchy"] and sum(active_types.values())==counts["serialized_active"])
    for x in cases:
        need(sum(x["active_light_mask_counts"].values())==counts["serialized_active"] and sum(x["active_directional_mask_counts"].values())==active_types["1"])
    # Explicit zeros distinguish an observed empty scene from an absent field.
    for k in ("light_headers","light_decoded","complete_hierarchy","activity_unproved","serialized_active","serialized_inactive","active_color_finite","active_intensity_finite","active_intensity_positive","active_range_finite","active_finite_trs_and_forward","active_trs_unproved","reflection_probe_headers"):
        counts[k]+=0
    counts["all_activity_proved"]=counts["activity_unproved"]==0
    return dict(scene_object_count=len(g.table),source_light_counts=dict(counts),all_light_type_enum_counts=dict(types),active_light_type_enum_counts=dict(active_types),
        active_lightmapping_enum_counts=dict(mapping),active_render_mode_enum_counts=dict(modes),active_shadow_type_enum_counts=dict(shadow_types),
        active_light_field_presence=dict(present),scene_settings=settings,cases=cases,
        runtime_contribution_verified=False,original_lighting_reproduced=False)

def group_cases(rows):
    need(len(rows)==3 and [r["case_index"] for r in rows]==[0,1,2])
    seen=set();groups={}
    for r in rows:
        k=(r["owner"],r["renderer"])
        need(k not in seen and len(r["chain"]["chain"]) in (7,8) and r["chain"]["layer"] in range(32));seen.add(k)
        groups.setdefault(r["owner"],[]).append(r)
    return list(groups.values())

def observe(original,source,chosen,*,admitted_scene_count=None,**kw):
    paths=staged_owners(source);read=restricted_file(source,paths);rows=[]
    old=kw.get("hierarchy_hook")
    def hook(G,go,d,ego,owner,export_owner,t,orig,h,c):
        if old is not None:old(G,go,d,ego,owner,export_owner,t,orig,h,c)
        need(owner in paths)
        rr=[rid for rid in G.ids(go) if kind(G.table[rid])==("MeshRenderer",23)]
        need(len(rr)==1 and local(G.body(rr[0])["m_GameObject"],G.table,{("GameObject",1)})==go)
        rows.append(dict(case_index=len(rows),owner=owner,renderer=rr[0],graph=G,chain=orig))
    kw["hierarchy_hook"]=hook
    result=original(source,chosen,**kw)
    need(result["original_renderer_filter_mesh_graphs_exact"]==result["ordered_material_graphs_exact"]==result["reduced_scene_closure_exact"]==3 and result["inventory_unchanged"])
    groups=group_cases(rows)
    if admitted_scene_count is not None:need(len(groups)==1 and len(groups[0])==3)
    need([len(r["chain"]["chain"]) for r in rows]==[x["source_chain_depth"] for x in result["renderer_rows"]])
    # Independent optional inventory: preserve precise incomplete status,
    # do not make an unrelated dose experiment fail for an unavailable setting.
    context_rows=[]
    for i,g in enumerate(groups):
        diagnostic={}
        try:
            owner=g[0]["owner"];chosen=[dict(case_index=r["case_index"],row=dict(renderer=r["renderer"])) for r in g]
            chains={r["renderer"]:r["chain"] for r in g}
            q=illumination(g[0]["graph"],chosen,chains,owner,paths,read,diagnostic,admitted_scene_count=admitted_scene_count)
            context_rows.append(dict(scene_ordinal=i,case_indices=[r["case_index"] for r in g],status="OBSERVED",**q))
        except Exception as e:
            context_rows.append(dict(scene_ordinal=i,case_indices=[r["case_index"] for r in g],status="INCONCLUSIVE",failure_type=type(e).__name__,diagnostic=diagnostic))
    need(staged_owners(source)==paths)
    return result,dict(status="OBSERVED_FIFTH_SOURCE_LIGHT_CONTEXT" if all(r["status"]=="OBSERVED" for r in context_rows) else "INCONCLUSIVE_FIFTH_SOURCE_LIGHT_CONTEXT",
        exact_renderer_graphs=3,scene_owner_count=len(groups),scenes=context_rows,additional_source_owners_acquired=False,
        runtime_contribution_verified=False,original_lighting_reproduced=False,original_payload_exported=False)

def stage(a,o):
    history();old=scope.observe;captured={}
    def wrap(src,chosen,**kw):
        r,q=observe(old,src,chosen,**kw);captured.update(q);return r
    # aba.main normally redirects --out to full-stage.json before aba.stage.
    # This wrapper calls aba.stage directly, so preserve that exact handoff.
    target=a.out;full_stage=target.with_name("full-stage.json")
    need(target!=full_stage and not full_stage.exists() and not target.exists())
    try:
        scope.observe=wrap;a.out=full_stage;aba.stage(a,o)
    finally:
        scope.observe=old;a.out=target
    full=load(full_stage)
    need(full["status"]=="PREPARED_FIFTH_FULL_UNITY_IMPORT" and full["run_id"]==a.run_id and full["full_candidate_keys"]==564 and full["source_rehash_gate_passed"] is True)
    o["full_stage_handoff_verified"]=True
    need(captured.get("exact_renderer_graphs")==3 and o["source_rehash_gate_passed"])
    captured["source_rehash_gate_passed"]=True
    o["source_light_context"]=captured

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_group_cases(self):
        rows=[dict(case_index=i,owner="x" if i!=1 else "y",renderer=i,chain=dict(chain=[0]*7,layer=0)) for i in range(3)]
        self.assertEqual([[x["case_index"] for x in g] for g in group_cases(rows)],[[0,2],[1]])
        rows[2]["renderer"]=0
        with self.assertRaises(ValueError):group_cases(rows)
    def test_no_unstaged_file(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d:
            folder=Path(d)/"Raft_Data";folder.mkdir();p=folder/"level0";p.write_bytes(b"x")
            source=SimpleNamespace(a=SimpleNamespace(original=Path(d)),records={"Raft_Data/level0":("single",1,"0"*64)},file=lambda n:n)
            paths=staged_owners(source);read=restricted_file(source,paths)
            self.assertEqual(read("level0"),"level0")
            with self.assertRaises(ValueError):read("missing")
    def test_full_stage_handoff(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with TemporaryDirectory() as d:
            target=Path(d)/"aba-source.json";full=target.with_name("full-stage.json");a=SimpleNamespace(out=target,run_id="fixture-1");o={}
            old=scope.observe
            def fake_aba(cfg,receipt):
                self.assertEqual(cfg.out,full)
                scope.observe(None,None)
                cfg.out.write_text(json.dumps(dict(status="PREPARED_FIFTH_FULL_UNITY_IMPORT",run_id=cfg.run_id,full_candidate_keys=564,source_rehash_gate_passed=True)))
                receipt.update(status="PREPARED_FIFTH_SHADER_TRANSACTION_SOURCE",source_rehash_gate_passed=True)
            with patch.object(aba,"stage",fake_aba),patch(__name__+".observe",return_value=({},dict(exact_renderer_graphs=3))):
                stage(a,o)
            self.assertEqual(a.out,target);self.assertIs(scope.observe,old)
            self.assertFalse(target.exists());self.assertTrue(o["full_stage_handoff_verified"])
            target.write_text(json.dumps(o));self.assertEqual(load(full)["status"],"PREPARED_FIFTH_FULL_UNITY_IMPORT")
    def test_bound_diagnostic(self):
        class Large:
            def __len__(self):return 250001
        d={}
        with self.assertRaises(ValueError):illumination(SimpleNamespace(table=Large()),[{}],{},"",{},None,d)
        self.assertEqual(d,dict(phase="scene_table_bound",scene_object_count=250001))
    def test_empty_scene_inventory(self):
        g=SimpleNamespace(table={3:SimpleNamespace(type=SimpleNamespace(name="MeshRenderer"))},body=lambda _:{"m_Enabled":True})
        q=illumination(g,[dict(case_index=2,row=dict(renderer=3))],{3:dict(chain=[0]*7,layer=0)},"x",{},lambda _:None)
        self.assertEqual(q["source_light_counts"]["light_headers"],0)
        self.assertTrue(q["source_light_counts"]["all_activity_proved"])
        self.assertEqual(q["cases"][0]["case_index"],2)
        self.assertFalse(q["runtime_contribution_verified"])

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","controls"));p.add_argument("--out",type=Path,required=True)
    p.add_argument("--manifest",type=Path);p.add_argument("--tool",type=Path);p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o=dict(status="AUTHORED_FIFTH_SOURCE_LIGHT_CONTEXT_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_source_census=False,game_runtime=False,XAPK=False)
    else:
        o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,production_modified=False,game_runtime=False,physical_phone=False,original_payload_exported=False,XAPK=False)
        try:stage(a,o)
        except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_FIFTH_SOURCE_LIGHT_CONTEXT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("AUTHORED_","PREPARED_")) else 2
if __name__=="__main__":raise SystemExit(main())
