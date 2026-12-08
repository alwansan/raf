"""Exact same-owner fifth light census retry, without Unity or dose replay."""
import argparse,json,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_fifth_source_light_context as light

scope=light.scope;tx=scope.tx;need=light.need;load=light.load
COUNT=253566
def history():
    light.history();scope.history()
    p=load(Path("clients/WHITE_MESH/actual-48035476897.json"));q=p["observation"];s=p["source_stage"]["source_light_context"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"])==(48035476897,147371017678,"fdfe4d05ae524291c364316b97337263e66ab48a","success",35))
    need(q["status"]=="OBSERVED_FIFTH_RESIDUAL_LIGHT_DOSE_CENSUS" and q["actual_selected_module_identity_verified"] is True and q["physical_frames"]==384 and q["half"]["white_to_chromatic"]==576 and q["half"]["white_persisted"]==0)
    need(s["status"]=="INCONCLUSIVE_FIFTH_SOURCE_LIGHT_CONTEXT" and s["source_rehash_gate_passed"] and s["exact_renderer_graphs"]==3 and s["scene_owner_count"]==1 and s["additional_source_owners_acquired"] is False)
    need(s["scenes"]==[dict(case_indices=[0,1,2],diagnostic=dict(phase="scene_table_bound",scene_object_count=COUNT),failure_type="ValueError",scene_ordinal=0,status="INCONCLUSIVE")])
    return COUNT

def stage(a,o):
    count=history();old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen);o["phase"]="source_light_census"
        r,q=light.observe(scope.observe,src,chosen,admitted_scene_count=count)
        need(r["inventory_unchanged"] and r["original_renderer_filter_mesh_graphs_exact"]==3)
        captured.update(q);return base
    try:
        tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
    finally:tx.identity_plan=old
    need(rc==0 and captured["exact_renderer_graphs"]==3 and captured["scene_owner_count"]==1)
    captured["source_rehash_gate_passed"]=True
    o.update(source_light_context=captured,source_rehash_gate_passed=True)
    need(captured["status"]=="OBSERVED_FIFTH_SOURCE_LIGHT_CONTEXT")
    s,=captured["scenes"];need(s["scene_object_count"]==count and s["case_indices"]==[0,1,2])
    o.update(status="OBSERVED_EXACT_FIFTH_SOURCE_LIGHT_CONTEXT",phase="complete")

class Controls(unittest.TestCase):
    def test_history(self):self.assertEqual(history(),COUNT)
    def test_exact_bound_and_cases(self):
        # Iterate only synthetic objects; the large length represents
        # the admitted object-table size, not source content.
        class Table(dict):
            def __init__(self,n):super().__init__({i:SimpleNamespace(type=SimpleNamespace(name="MeshRenderer")) for i in range(3)});self.n=n
            def __len__(self):return self.n
        chosen=[dict(case_index=i,row=dict(renderer=i)) for i in range(3)]
        chains={i:dict(chain=[0]*7,layer=0) for i in range(3)}
        def run(n,c,admit):
            g=SimpleNamespace(table=Table(n),body=lambda i:{})
            return light.illumination(g,c,chains,"x",{},lambda _:None,admitted_scene_count=admit)
        q=run(COUNT,chosen,history());self.assertEqual(q["scene_object_count"],COUNT)
        self.assertEqual(q["source_light_counts"]["light_headers"],0)
        for n,c,admit in ((COUNT,chosen,None),(COUNT+1,chosen,COUNT),(COUNT-1,chosen,COUNT),(COUNT,chosen[:2],COUNT),(COUNT,chosen,COUNT+1)):
            with self.assertRaises(ValueError):run(n,c,admit)
    def test_reciprocal_active_light_fixture(self):
        # Authored original-like metadata, no real Unity assets.
        from unittest.mock import patch
        class Table(dict):
            def __len__(self):return COUNT
        table=Table({i:SimpleNamespace(type=SimpleNamespace(name="MeshRenderer")) for i in range(3)})
        table[10]=SimpleNamespace(type=SimpleNamespace(name="Light"))
        table[20]=SimpleNamespace(type=SimpleNamespace(name="RenderSettings"))
        d=dict(m_GameObject={},m_Enabled=True,m_Type=1,m_Color=dict(r=1.,g=1.,b=1.,a=1.),m_Intensity=1.,m_Range=10.,m_CullingMask=1)
        td=dict(m_LocalRotation=dict(x=0.,y=0.,z=0.,w=1.),m_LocalPosition=dict(x=0.,y=0.,z=0.),m_LocalScale=dict(x=1.,y=1.,z=1.))
        g=SimpleNamespace(table=table,body=lambda i:d if i==10 else dict(m_AmbientMode=1) if i==20 else {},ids=lambda i:[10],transform_for=lambda i:99,chain=lambda *a:[(True,"bool",td)])
        chosen=[dict(case_index=i,row=dict(renderer=i)) for i in range(3)]
        chains={i:dict(chain=[0]*7,layer=i) for i in range(3)}
        with patch.object(light,"local",return_value=8):
            q=light.illumination(g,chosen,chains,"x",{},lambda _:None,admitted_scene_count=COUNT)
        self.assertEqual(q["source_light_counts"]["serialized_active"],1)
        self.assertEqual(q["active_light_type_enum_counts"],{"1":1})
        self.assertTrue(q["source_light_counts"]["all_activity_proved"])
        self.assertEqual(len(q["scene_settings"]),1)
        self.assertFalse(q["runtime_contribution_verified"])

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("controls","stage"));p.add_argument("--manifest",type=Path);p.add_argument("--tool",type=Path);p.add_argument("--run-id");p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,actual_unity_build=False,actual_guest=False,original_payload_exported=False,original_lighting_reproduced=False,production_modified=False,XAPK=False)
    if a.mode=="controls":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        o.update(status="AUTHORED_EXACT_FIFTH_SOURCE_LIGHT_CONTROLS" if r.wasSuccessful() else "INCONCLUSIVE",controls=r.testsRun,errors=len(r.errors),failures=len(r.failures),actual_source_census=False)
    else:
        try:stage(a,o)
        except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_EXACT_FIFTH_SOURCE_LIGHT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("AUTHORED_","OBSERVED_")) else 2
if __name__=="__main__":raise SystemExit(main())
