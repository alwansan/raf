"""Authenticate the separate original global settings owner only.

The previous source-scene audit could not observe PlayerSettings in its
82 acquired owners. This independently inspects the exact pinned
globalgamemanagers file, never substitutes texture color space for
project color space, and publishes only bounded enum/state counts.
"""
import argparse,contextlib,json,re,subprocess,tempfile,unittest
from collections import Counter
from pathlib import Path
from scripts import gt_zip2_payloads as zip2

RECEIPT=Path("clients/WHITE_MESH/actual-47600176635.json")
REL="Raft_Data/globalgamemanagers"
BUDGET=64*1024**2
MAX_BODY=8*1024**2
TYPES={"PlayerSettings","GraphicsSettings","QualitySettings","BuildSettings","RenderSettings","LightmapSettings","LightingSettings"}
COLOR_FIELDS=("m_ActiveColorSpace","m_ColorSpace","activeColorSpace","colorSpace")
GRAPHICS_FIELDS=("m_LightsUseLinearIntensity","m_LightsUseColorTemperature","m_UseLinearIntensity","m_UseColorTemperature","m_DefaultRenderingPath","m_DefaultMobileRenderingPath","m_TransparencySortMode")
QUALITY_FIELDS=("pixelLightCount","shadowQuality","shadows","antiAliasing","textureQuality","anisotropicTextures","softParticles","realtimeReflectionProbes")
def need(ok):
    if not ok:raise ValueError("global_settings_contract")

def history():
    q=json.loads(RECEIPT.read_text())
    need(q["run_id"]==47600176635 and q["job_id"]==145926342837 and q["head_sha"]=="209fb3eb250a510a82a40bb7af96ef13d3266e27")
    need(q["conclusion"]=="success" and q["authored_controls"]==5)
    o=q["observation"];c=o["closure"]
    need(o["status"]=="OBSERVED_SECOND_COHORT_AMBIENT_CLOSURE" and o["historical_ambient_exact"] is o["historical_context_and_spatial_exact"] is o["source_owners_rehashed"] is True)
    need(c["acquired_owner_count"]==82 and c["acquired_owner_player_settings"]=={} and c["distinct_typed_targets"]=={"Cubemap":1,"LightingSettings":1,"Material":1,"Shader":1})
    need(c["original_player_color_space_runtime_verified"] is False and c["original_ambient_rendered"] is False)
    return q

def enum(d,k,allowed):
    if k not in d:return "absent"
    v=d[k]
    return str(v) if type(v) is int and v in allowed else "unproved"

def flag(d,k):
    if k not in d:return "absent"
    v=d[k]
    if type(v) is bool or (type(v) is int and v in (0,1)):return "true" if v else "false"
    return "unproved"

def scalar(d,k):
    if k not in d:return "absent"
    v=d[k]
    return "bounded_nonnegative_int" if type(v) is int and 0<=v<=65536 else "unproved"

def player(d):
    q={k:enum(d,k,{0,1}) for k in COLOR_FIELDS}
    vals={v for v in q.values() if v in {"0","1"}}
    return dict(fields=q,consistent_raw_color_space=next(iter(vals)) if len(vals)==1 and "unproved" not in q.values() else "unproved",conflicting_fields=len(vals)>1)

def graphics(d):
    return {k:(flag(d,k) if k in GRAPHICS_FIELDS[:4] else enum(d,k,{-1,0,1,2,3,4})) for k in GRAPHICS_FIELDS}

def quality(d):
    rows=d.get("m_QualitySettings")
    if not isinstance(rows,list) or not 0<len(rows)<=64:return dict(levels="unproved")
    counts={k:Counter() for k in QUALITY_FIELDS}
    for r in rows:
        need(isinstance(r,dict))
        for k in QUALITY_FIELDS:counts[k][flag(r,k) if k in {"softParticles","realtimeReflectionProbes"} else scalar(r,k)]+=1
    current=d.get("m_CurrentQuality")
    return dict(levels=len(rows),current_index_state="in_range" if type(current) is int and 0<=current<len(rows) else "unproved",
                field_states={k:dict(v) for k,v in counts.items()})

def inspect(path):
    import UnityPy
    f=UnityPy.load(str(path)).file
    counts=Counter();states=Counter();players=[];graphics_rows=[];qualities=[]
    for obj in f.objects.values():
        t=obj.type.name
        if t not in TYPES:continue
        counts[t]+=1;need(sum(counts.values())<=32)
        n=getattr(obj,"byte_size",None)
        if type(n) is not int or not 0<n<=MAX_BODY:states[t+":body_size_unadmitted"]+=1;continue
        try:d=obj.read_typetree(check_read=False)
        except Exception:states[t+":decode_unproved"]+=1;continue
        if not isinstance(d,dict):states[t+":schema_unproved"]+=1;continue
        states[t+":decoded"]+=1
        if t=="PlayerSettings":players.append(player(d))
        elif t=="GraphicsSettings":graphics_rows.append(graphics(d))
        elif t=="QualitySettings":qualities.append(quality(d))
    return dict(settings_headers=dict(counts),body_states=dict(states),player_settings=players,
                graphics_settings=graphics_rows,quality_settings=qualities,
                unique_serialized_player_color_space_observed=counts["PlayerSettings"]==len(players)==1 and players[0]["consistent_raw_color_space"] in {"0","1"},
                original_runtime_color_space_verified=False,original_runtime_quality_level_verified=False,original_ambient_rendered=False)

def run(manifest,root,o):
    records=zip2.manifest(manifest.parent)
    need(REL in records and 0<records[REL][1]<=BUDGET)
    o["phase"]="authenticate_global_settings"
    pattern="/Raft/"+REL+("/*" if records[REL][0]=="split" else "")
    dest=root/"settings"
    try:
        cp=subprocess.run(["git","-C",str(manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv",pattern],capture_output=True,timeout=900)
        need(cp.returncode==0)
        got=zip2.stage(manifest.parent,dest,[REL],byte_budget=BUDGET)
        need(got["files_selected"]==1 and got["original_bytes_verified"]==records[REL][1] and got["file_sha256_and_size_verified"] and not got["git_lfs_used"])
    finally:
        cp=subprocess.run(["git","-C",str(manifest.parent),"sparse-checkout","set","--no-cone","--","/RAFT_FILE_MANIFEST.tsv"],capture_output=True,timeout=300)
        need(cp.returncode==0)
    file=dest/"Raft"/REL
    need(zip2.fingerprint(file)==tuple(records[REL][1:]))
    o["phase"]="inspect_global_settings"
    q=inspect(file)
    need(zip2.fingerprint(file)==tuple(records[REL][1:]))
    o.update(settings=q,global_owner_authenticated=True,global_owner_rehashed=True,original_files_acquired=1,external_streams_acquired=0)
def main():
    p=argparse.ArgumentParser();p.add_argument("--manifest",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,original_payload_exported=False,original_lighting_reproduced=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        history();need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) is not None)
        with tempfile.TemporaryDirectory(prefix="wm01-global-settings-",dir=a.out.parent) as d,tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a.manifest,Path(d),o)
        o.update(status="OBSERVED_ORIGINAL_GLOBAL_SETTINGS",phase="complete",private_stage_removed=True)
    except Exception as e:
        o.pop("settings",None);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ORIGINAL_GLOBAL_SETTINGS "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_color_space(self):
        self.assertEqual(player({})["consistent_raw_color_space"],"unproved")
        self.assertEqual(player({"m_ActiveColorSpace":1})["consistent_raw_color_space"],"1")
        self.assertTrue(player({"m_ActiveColorSpace":1,"m_ColorSpace":0})["conflicting_fields"])
        self.assertEqual(player({"m_ActiveColorSpace":True})["consistent_raw_color_space"],"unproved")
    def test_graphics(self):
        q=graphics({"m_LightsUseLinearIntensity":1,"m_DefaultRenderingPath":2,"m_DefaultMobileRenderingPath":42})
        self.assertEqual(q["m_LightsUseLinearIntensity"],"true");self.assertEqual(q["m_DefaultRenderingPath"],"2");self.assertEqual(q["m_DefaultMobileRenderingPath"],"unproved")
    def test_quality(self):
        q=quality({"m_CurrentQuality":1,"m_QualitySettings":[{"pixelLightCount":4},{"pixelLightCount":True,"softParticles":False}]})
        self.assertEqual(q["levels"],2);self.assertEqual(q["current_index_state"],"in_range")
        self.assertEqual(q["field_states"]["pixelLightCount"],{"bounded_nonnegative_int":1,"unproved":1})
        self.assertEqual(q["field_states"]["softParticles"],{"absent":1,"false":1})
        self.assertEqual(quality({})["levels"],"unproved")
if __name__=="__main__":raise SystemExit(main())
