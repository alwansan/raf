"""Authored Unity editor calibration, not a game or runtime quality proof."""
import argparse, copy, hashlib, json, math, re, tempfile, unittest
from pathlib import Path
import yaml
from scripts.gt_quality_default_candidate import candidates

ARMS=("generated-invalid","drop-invalid","empty-map")
MAP="m_PerPlatformDefaultQuality"
TIERS="m_QualitySettings"
CURRENT="m_CurrentQuality"
HEADER="%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!47 &1\n"
EXPECTED_COUNTS={"generated-invalid":[6,8],"drop-invalid":[6,0],"empty-map":[0,0]}
RECEIPT="clients/GT/sessions/20261209-quality-default-candidate-actual-48268122091.json"

def need(ok,code):
    if not ok:raise ValueError(code)

class StrictLoader(yaml.SafeLoader):
    def construct_mapping(self,node,deep=False):
        result={}
        for k,v in node.value:
            key=self.construct_object(k,deep=deep)
            need(type(key) is str and key not in result,"duplicate_or_nonstring_key")
            result[key]=self.construct_object(v,deep=deep)
        return result
    def compose_node(self,parent,index):
        need(not self.check_event(yaml.AliasEvent),"alias")
        return super().compose_node(parent,index)

def names():
    return ["GTAuthored"+str(i) for i in range(5)]

def source():
    rows=[]
    for i,n in enumerate(names()):
        rows.append(dict(serializedVersion=2,name=n,pixelLightCount=i+1,
            shadows=2,shadowResolution=1,shadowProjection=1,shadowCascades=2,
            shadowDistance=20+10*i,shadowNearPlaneOffset=3,
            shadowCascade2Split=0.33333334,
            shadowCascade4Split=dict(x=0.067,y=0.2,z=0.467),
            shadowmaskMode=0,skinWeights=4,textureQuality=0,anisotropicTextures=1,
            antiAliasing=0,softParticles=0,softVegetation=0,realtimeReflectionProbes=0,
            billboardsFaceCameraPosition=1,vSyncCount=0,lodBias=1+0.25*i,
            maximumLODLevel=0,streamingMipmapsActive=0,
            streamingMipmapsAddAllCameras=1,streamingMipmapsMemoryBudget=512,
            streamingMipmapsRenderersPerFrame=512,streamingMipmapsMaxLevelReduction=2,
            streamingMipmapsMaxFileIORequests=1024,particleRaycastBudget=256,
            asyncUploadTimeSlice=2,asyncUploadBufferSize=16,asyncUploadPersistentBuffer=1,
            resolutionScalingFixedDPIFactor=1,customRenderPipeline=dict(fileID=0),
            excludedTargetPlatforms=[]))
    return {"m_ObjectHideFlags":0,"serializedVersion":5,CURRENT:2,TIERS:rows}

def authored(arm):
    s=source();e=copy.deepcopy(s)
    # Authored indices only. The exact original numeric enum values and other
    # private platform rows have not been recovered.
    e[MAP]={"Android":1,"iPhone":1,"WebGL":3,"PSP2":1,"Tizen":1,"tvOS":1,
            "Standalone":5,"Nintendo 3DS":5,"Nintendo Switch":5,"PS4":5,
            "PSM":5,"Wii U":5,"Windows Store Apps":5,"XboxOne":5}
    a,b=candidates(s,e)
    return dict(zip(ARMS,(e,a,b)))[arm]

def dump(q):
    return (HEADER+yaml.safe_dump({"QualitySettings":q},sort_keys=False,allow_unicode=False)).encode()

def parse(raw):
    need(type(raw) is bytes and 0<len(raw)<=1024*1024,"yaml_bound")
    text=raw.decode("utf-8-sig");lines=text.splitlines()
    need(len(lines)>=4 and lines[0]=="%YAML 1.1" and lines[1]=="%TAG !u! tag:unity3d.com,2011:" and
        re.fullmatch(r"--- !u!47 &-?[0-9]+",lines[2]),"yaml_header")
    need(not any(x.startswith(("---","%","...")) for x in lines[3:]),"single_document")
    doc=yaml.load("\n".join(lines[3:]),Loader=StrictLoader)
    need(type(doc) is dict and set(doc)=={"QualitySettings"} and type(doc["QualitySettings"]) is dict,"shape")
    return doc["QualitySettings"]

def counts(q):
    m=q.get(MAP,{})
    need(type(m) is dict and len(m)<=128 and all(type(k) is str and type(v) is int for k,v in m.items()),"map")
    valid=sum(0<=v<5 for v in m.values())
    return [valid,len(m)-valid]

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def write_new(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as f:f.write(data)

def stage(a):
    need(not a.project.exists() and not a.private.exists(),"fresh_stage")
    a.project.mkdir();a.private.mkdir()
    q=authored(a.arm);raw=dump(q)
    need(parse(raw)==q and counts(q)==EXPECTED_COUNTS[a.arm],"authored_stage")
    write_new(a.project/"ProjectSettings/QualitySettings.asset",raw)
    write_new(a.project/"ProjectSettings/ProjectVersion.txt",b"m_EditorVersion: 2021.3.45f2\n")
    write_new(a.project/"Packages/manifest.json",b'{"dependencies":{}}\n')
    write_new(a.project/"Assets/Editor/QualityEditorProbe.cs",(Path(__file__).parent/"QualityEditorProbe.cs").read_bytes())
    write_new(a.private/"input.json",json.dumps({"runId":a.run_id,"arm":a.arm,"sha256":sha(raw)},sort_keys=True).encode())
    print("GT_QUALITY_EDITOR_AUTHORED_STAGE_PASS arm="+a.arm)

def observe_state(s,q):
    need(type(s) is dict and s["names"]==names(),"editor_names")
    i=s["index"];need(type(i) is int and 0<=i<5,"editor_index")
    row=q[TIERS][i]
    match=[s["pixelLightCount"]==row["pixelLightCount"],
           math.isclose(s["lodBias"],row["lodBias"],rel_tol=0,abs_tol=1e-6),
           math.isclose(s["shadowDistance"],row["shadowDistance"],rel_tol=0,abs_tol=1e-6)]
    return {"index":i,"matches_authored_sentinels":sum(match),"names_exact":True}

def nonmap_delta(a,b):
    # Current index is observed independently; retain distinction from tier data.
    keys=(set(a)|set(b))-{MAP,CURRENT,TIERS}
    tiers_a,tiers_b=a[TIERS],b[TIERS]
    need(type(tiers_b) is list and len(tiers_b)==5 and [r.get("name") for r in tiers_b]==names(),"serialized_names")
    sentinel=("pixelLightCount","lodBias","shadowDistance")
    return dict(other_top_level_delta=sum(k not in a or k not in b or a[k]!=b[k] for k in keys),
        tier_field_delta=sum(k not in x or k not in y or x[k]!=y[k] for x,y in zip(tiers_a,tiers_b) for k in set(x)|set(y)),
        sentinel_matches=sum(x.get(k)==y.get(k) and k in y for x,y in zip(tiers_a,tiers_b) for k in sentinel))

def verify(a):
    out={"status":"INCONCLUSIVE_AUTHORED_QUALITY_EDITOR","runId":a.run_id,"arm":a.arm,
         "source_free":True,"original_runtime_verified":False,"android_player_built":False,
         "actual_game_verified":False,"policy_selected":False,"production":False,"device":False,"XAPK":False}
    stage_name="packet"
    try:
        pkt=json.loads((a.private/"input.json").read_text())
        pre=authored(a.arm)
        need(pkt=={"arm":a.arm,"runId":a.run_id,"sha256":sha(dump(pre))},"packet")
        out["pre_counts"]=counts(pre)
        stage_name="editor_guard"
        need((a.private/"editor-output-private").read_text().strip()==a.run_id,"run_guard")
        out["editor_child_exit"]=int((a.private/"editor-exit-code").read_text().strip())
        stage_name="editor_result"
        r=json.loads((a.project/"ProbeResults/editor.json").read_text())
        need(r["runId"]==a.run_id and r["version"]=="2021.3.45f2" and r["target"]=="Android","editor_identity")
        out["phase"]=r.get("phase","missing")
        need(out["editor_child_exit"]==0 and r["phase"]=="complete" and r["ordinarySaveAssetsReturned"] is True,"editor_completion")
        stage_name="api_observations"
        out["before"]=observe_state(r["before"],pre)
        out["after"]=observe_state(r["after"],pre)
        stage_name="serialized_after"
        raw=(a.project/"ProjectSettings/QualitySettings.asset").read_bytes()
        post=parse(raw)
        out["post_counts"]=counts(post)
        out["post_map_present"]=MAP in post
        out["map_exact"]=pre[MAP]==post.get(MAP)
        out["serialized_current_before"]=pre[CURRENT]
        i=post.get(CURRENT)
        need(type(i) is int and 0<=i<5,"serialized_current")
        out["serialized_current_after"]=i
        out["file_byte_exact"]=sha(raw)==pkt["sha256"]
        out.update(nonmap_delta(pre,post))
        out["status"]="OBSERVED_AUTHORED_QUALITY_EDITOR"
    except Exception as e:
        out["failed_stage"]=stage_name
        out["exception_type"]=type(e).__name__
    a.output.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("GT_QUALITY_EDITOR_RESULT "+json.dumps(out,sort_keys=True))
    return out["status"]=="OBSERVED_AUTHORED_QUALITY_EDITOR"

def compare(a):
    results=[]
    for arm in ARMS:
        q=json.loads((a.artifacts/("gt-quality-editor-safe-"+arm)/"result.json").read_text())
        need(q["arm"]==arm and q["runId"]==a.run_id+"-"+arm,"aggregate_run")
        need(q["source_free"] is True and all(q[k] is False for k in ("original_runtime_verified","android_player_built","actual_game_verified","policy_selected","production","device","XAPK")),"aggregate_scope")
        need(q["status"]=="OBSERVED_AUTHORED_QUALITY_EDITOR" and q["pre_counts"]==EXPECTED_COUNTS[arm] and q["editor_child_exit"]==0,"aggregate_result")
        need(all(q[k]["names_exact"] is True and 0<=q[k]["index"]<5 for k in ("before","after")),"aggregate_api")
        results.append(q)
    out={"status":"OBSERVED_AUTHORED_QUALITY_EDITOR_COMPARISON","arms":list(ARMS),
         "api_initial_indices":[q["before"]["index"] for q in results],
         "api_saved_indices":[q["after"]["index"] for q in results],
         "api_sentinel_matches":[[q["before"]["matches_authored_sentinels"],q["after"]["matches_authored_sentinels"]] for q in results],
         "post_counts":[q["post_counts"] for q in results],
         "post_map_present":[q["post_map_present"] for q in results],
         "map_exact":[q["map_exact"] for q in results],
         "serialized_current_after":[q["serialized_current_after"] for q in results],
         "tier_field_delta":[q["tier_field_delta"] for q in results],
         "serialized_sentinel_matches":[q["sentinel_matches"] for q in results],
         "ordinary_save_only":True,"reopen_verified":False,"original_runtime_verified":False,
         "android_player_built":False,"actual_game_verified":False,"policy_selected":False,"production":False,"device":False,"XAPK":False}
    a.output.write_text(json.dumps(out,sort_keys=True)+"\n")
    print("GT_QUALITY_EDITOR_INDEPENDENT "+json.dumps(out,sort_keys=True))

class Controls(unittest.TestCase):
    def test_three_arms(self):
        for arm in ARMS:self.assertEqual(counts(authored(arm)),EXPECTED_COUNTS[arm])
    def test_nonmap(self):
        for arm in ARMS:self.assertEqual({k:v for k,v in authored(arm).items() if k!=MAP},source())
    def test_yaml(self):
        for arm in ARMS:self.assertEqual(parse(dump(authored(arm))),authored(arm))
    def test_duplicate_yaml(self):
        with self.assertRaises(ValueError):parse((HEADER+"QualitySettings:\n  x: 1\n  x: 2\n").encode())
    def test_alias(self):
        with self.assertRaises(ValueError):parse((HEADER+"QualitySettings:\n  a: &a 1\n  b: *a\n").encode())
    def test_wrong_class(self):
        with self.assertRaises(ValueError):parse(dump(authored(ARMS[0])).replace(b"!u!47",b"!u!48"))
    def test_sentinel(self):
        q=source();s={"names":names(),"index":2,"pixelLightCount":3,"lodBias":1.5,"shadowDistance":40}
        self.assertEqual(observe_state(s,q)["matches_authored_sentinels"],3)
        s["lodBias"]=1;self.assertEqual(observe_state(s,q)["matches_authored_sentinels"],2)
    def test_invalid_index(self):
        with self.assertRaises(ValueError):observe_state({"names":names(),"index":5},source())
    def test_serialized_delta(self):
        q=source();b=copy.deepcopy(q);b[TIERS][0]["shadowDistance"]=99
        self.assertEqual(nonmap_delta(q,b)["sentinel_matches"],14)
        self.assertEqual(nonmap_delta(q,b)["tier_field_delta"],1)
    def test_actual_prior(self):
        q=json.loads(Path(RECEIPT).read_text())
        self.assertEqual((q["run"],q["conclusion"],q["authored_controls_passed"]),(48268122091,"success",14))
        self.assertEqual((q["observed"]["actual_valid"],q["observed"]["actual_out_of_range"]),(6,8))
        self.assertIs(q["observed"]["policy_selected"],False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("selftest","stage","verify","compare"))
    p.add_argument("--arm",choices=ARMS)
    p.add_argument("--run-id")
    p.add_argument("--project",type=Path)
    p.add_argument("--private",type=Path)
    p.add_argument("--output",type=Path)
    p.add_argument("--artifacts",type=Path)
    a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if not r.wasSuccessful():raise SystemExit(1)
        print("GT_QUALITY_EDITOR_CONTROLS_PASS="+str(r.testsRun))
    elif a.mode=="stage":stage(a)
    elif a.mode=="verify":raise SystemExit(0 if verify(a) else 2)
    else:compare(a)

if __name__=="__main__":main()
