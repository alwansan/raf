"""Verify aggregate native scene asset and re-open evidence; no source data."""
import argparse,json,os,re,unittest
from pathlib import Path
from collections import Counter
COUNTS=dict(meshAssets=130,meshReadbacks=130,meshFlagReadbacks=130,textureAssets=49,textureReadbacks=49,textureBytes=128102208,mipExtents=566,samplerReadbacks=49,materialAssets=16,materialReadbacks=16,slotMatches=96,floatMatches=384,colorMatches=80,skippedSavedRows=388,assetIdentityCount=195,sceneFiles=4,sceneReopens=4,rendererSlots=630,meshReferences=630,materialReferences=630,rendererFlags=630,lightmapOffsets=630,activeRenderers=138,inactiveRenderers=492)
NODE_FIELDS=("nodes","localMatches","worldMatches","activationMatches","layerMatches","parentMatches")
PHASES={"guard","environment","shader","mesh_assets","texture_assets","material_assets","scene_save","scene_reopen","complete"}
ERRORS={"none","missing_reference","argument","invalid_operation","unity_exception","null_reference","other"}
MATERIAL_STEPS={"none","bind","keyword_clear","create_save","reload","asset_identity","loaded","shader_reference","pass_count","keywords","raw_queue","effective_queue","texture_declared","texture_reference","texture_scale","texture_offset","float_value","color_value","complete"}
KEYWORD_COUNTS=("keywordBeforeClear","keywordAfterClear","keywordAfterSave","keywordAfterReload")
def classify(s,r,run,wrapper,child):
    o=dict(status="INCONCLUSIVE_FLAGGED_NATIVE_SCENE_ASSEMBLY",actual_observed=False,all_scene_bindings_exact=False,original_export_guid_join_verified=False,complete_original_scene_restored=False,original_engine_keyword_route_verified=False,original_game_pixel_parity_verified=False,original_payload_exported=False,production=False,device=False,XAPK=False)
    try:
        if not(s["status"]=="STAGED_FLAGGED_NATIVE_SCENE_ASSEMBLY" and s["source_unchanged"] is True and s["scene_groups"]==4 and s["scene_renderer_slots"]==630 and s["verified_payload_counts"]["meshes"]==130):return o,False
        n=s["scene_nodes"]
        if type(n) is not int or not 630<=n<=80000:return o,False
        expected={**COUNTS,**{k:n for k in NODE_FIELDS}}
        if r["phase"] not in PHASES or r["failureKind"] not in ERRORS or r["materialStep"] not in MATERIAL_STEPS:return o,False
        if any(type(r[k]) is not int or not 0<=r[k]<=v for k,v in expected.items()):return o,False
        if any(type(r[k]) is not int or not -1<=r[k]<=4096 for k in KEYWORD_COUNTS):return o,False
        flags=("guardVerified","vulkan","shaderImported","originalInputsUnchanged","preexistingAssetsUnchanged","complete")
        if any(type(r[k]) is not bool for k in flags):return o,False
        env=wrapper and r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["guardVerified"] and r["vulkan"]
        exact=bool(env and child and r["phase"]=="complete" and r["failureKind"]=="none" and r["materialStep"]=="complete" and r["keywordAfterClear"]==r["keywordAfterReload"]==0 and all(r[k] for k in flags) and all(r[k]==v for k,v in expected.items()))
        o.update(status="OBSERVED_FLAGGED_NATIVE_SCENE_ASSEMBLY" if env else o["status"],actual_observed=bool(env),all_scene_bindings_exact=exact,phase=r["phase"],failure_kind=r["failureKind"],material_step=r["materialStep"],last_material_keyword_counts={k:r[k] for k in KEYWORD_COUNTS},counts={k:r[k] for k in expected},expected_counts=expected,editor_environment_verified=bool(env),inputs_unchanged=r["originalInputsUnchanged"],preexisting_assets_unchanged=r["preexistingAssetsUnchanged"],single_pass_diagnostic_shader_only=True)
        return o,exact
    except (KeyError,TypeError,ValueError):return o,False
class Controls(unittest.TestCase):
    def fixture(self):
        s=dict(status="STAGED_FLAGGED_NATIVE_SCENE_ASSEMBLY",source_unchanged=True,scene_groups=4,scene_renderer_slots=630,scene_nodes=700,verified_payload_counts=dict(meshes=130))
        r=dict(phase="complete",failureKind="none",materialStep="complete",keywordBeforeClear=0,keywordAfterClear=0,keywordAfterSave=0,keywordAfterReload=0,runId="x",unityVersion="2021.3.45f2",guardVerified=True,vulkan=True,shaderImported=True,originalInputsUnchanged=True,preexistingAssetsUnchanged=True,complete=True,**COUNTS,**{k:700 for k in NODE_FIELDS})
        return s,r
    def test_exact(self):
        s,r=self.fixture();self.assertTrue(classify(s,r,"x",True,True)[1])
    def test_keyword_counts(self):
        s,r=self.fixture();r["keywordAfterReload"]=1;self.assertFalse(classify(s,r,"x",True,True)[1])
        r["keywordAfterReload"]=0;r["keywordBeforeClear"]="private";o,ok=classify(s,r,"x",True,True);self.assertFalse(ok);self.assertNotIn("last_material_keyword_counts",o)
        s,r=self.fixture();r["keywordBeforeClear"]=3;o,ok=classify(s,r,"x",True,True);self.assertTrue(ok);self.assertEqual(o["last_material_keyword_counts"]["keywordBeforeClear"],3)
    def test_material_step(self):
        s,r=self.fixture();r["phase"]="material_assets";r["materialStep"]="texture_reference";r["failureKind"]="invalid_operation"
        o,ok=classify(s,r,"x",True,False);self.assertFalse(ok);self.assertEqual(o["material_step"],"texture_reference")
        r["materialStep"]="private source name";o,ok=classify(s,r,"x",True,False);self.assertFalse(ok);self.assertFalse(o["actual_observed"]);self.assertNotIn("material_step",o)
        s,r=self.fixture();r["materialStep"]="raw_queue";self.assertFalse(classify(s,r,"x",True,True)[1])
    def test_partial(self):
        s,r=self.fixture();r["meshReferences"]=629;o,ok=classify(s,r,"x",True,True);self.assertFalse(ok);self.assertTrue(o["actual_observed"])
    def test_world_or_lifetime_failure(self):
        s,r=self.fixture();r["worldMatches"]=699;self.assertFalse(classify(s,r,"x",True,True)[1])
        r["worldMatches"]=700;r["preexistingAssetsUnchanged"]=False;self.assertFalse(classify(s,r,"x",True,True)[1])
def main():
    p=argparse.ArgumentParser()
    for k in ("private","staging","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--child",required=True);a=p.parse_args();run=os.environ["GT_MIP_RUN_ID"]
    def read(p):
        try:return json.loads(p.read_text())
        except (OSError,ValueError):return {}
    try:wrapper=(a.private/"editor-output-private").read_text().strip()==run
    except OSError:wrapper=False
    o,ok=classify(read(a.staging),read(a.private/"flagged-native-scene-result.json"),run,wrapper,a.child=="success");codes=Counter()
    for name in ("editor.log","editor-stdout.log"):
        f=a.private/name
        if f.is_file() and f.stat().st_size<=64*1024*1024:codes.update(re.findall(r"\berror (CS[0-9]{4})\b",f.read_text(errors="replace")))
    if codes:o.update(all_scene_bindings_exact=False,status="INCONCLUSIVE_FLAGGED_NATIVE_SCENE_ASSEMBLY");ok=False
    o.update(compiler_error_counts=dict(codes),wrapper_entered=wrapper,child_success=a.child=="success")
    a.out.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n");print("GT_FLAGGED_NATIVE_SCENE_ASSEMBLY "+json.dumps(o,sort_keys=True));return 0 if ok else 2
if __name__=="__main__":raise SystemExit(main())
