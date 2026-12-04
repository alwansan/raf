"""Count-only original single-pass draw receipt; no pixels or names exported."""
import argparse,json,math,os,unittest
from pathlib import Path
FLAGS=("guardVerified","vulkan","cleanup","planUnchanged","shaderImported","markerExact","compileSuccess","meshExact","materialExact")
COUNTS=("addedFiles","missingFiles","changedFiles","textureCount","textureBytes","mipExtents","samplerExact","slotMatches","floatMatches","colorMatches","sourceDrawCalls","skippedSavedRows")
PIX=96*96
def need(x):
    if not x:raise ValueError("original_single_pass_receipt")
def classify(s,r,run):
    need(s["status"]=="STAGED_PRIVATE_ORIGINAL_ARRAY_SINGLE_PASS_DRAW" and s["source_unchanged"] is True and s["exact_source_pair"] is True and s["mesh_vertices"]==33 and s["texture_payloads"]==4 and s["texture_bytes"]==6291576 and s["mip_extents"]==55)
    need(r["runId"]==run and r["unityVersion"]=="2021.3.45f2" and r["phase"] in ("guard","environment","shader","mesh","textures","material","draw","complete") and all(type(r[k]) is bool for k in FLAGS))
    need(all(type(r[k]) is int and 0<=r[k]<10000000 for k in COUNTS) and len(r["views"])<=6)
    env=all(r[k] for k in FLAGS) and r["phase"]=="complete" and r["projectColorSpace"]==r["activeColorSpace"]==1 and all(r[k]==0 for k in COUNTS[:3])
    bound=env and r["textureCount"]==r["samplerExact"]==4 and r["textureBytes"]==6291576 and r["mipExtents"]==55 and all(r[k]==s[v] for k,v in (("slotMatches","saved_texture_rows"),("floatMatches","saved_float_rows"),("colorMatches","saved_color_vector_rows"),("skippedSavedRows","skipped_saved_rows")))
    rows=[]
    for i,q in enumerate(r["views"]):
        need(q["view"]==i and type(q["complete"]) is bool and type(q["frames"]) is int and 0<=q["frames"]<=6)
        keys=("geometryPixels","sourcePixels","repeatDifferences","depthControlPixels","depthWitnessPixels")
        need(all(type(q[k]) is int and 0<=q[k]<=PIX for k in keys) and type(q["nonfiniteChannels"]) is int and 0<=q["nonfiniteChannels"]<=PIX*24)
        need(type(q["repeatMaxError"]) in (int,float) and math.isfinite(q["repeatMaxError"]) and q["repeatMaxError"]>=0)
        rows.append({k:q[k] for k in ("view","complete","frames",*keys,"nonfiniteChannels","repeatMaxError")})
    complete=bound and r["sourceDrawCalls"]==18 and len(rows)==6 and all(q["complete"] and q["frames"]==6 and q["nonfiniteChannels"]==0 for q in rows)
    geometry=complete and any(q["geometryPixels"]>=8 for q in rows)
    repeat=complete and all(q["repeatDifferences"]==0 and q["repeatMaxError"]<=1e-5 for q in rows)
    color=geometry and repeat and any(q["geometryPixels"]>=8 and q["sourcePixels"]>=8 for q in rows)
    depth=geometry and repeat and any(q["geometryPixels"]>=8 and q["depthControlPixels"]==0 and q["depthWitnessPixels"]>=8 for q in rows)
    return dict(status="OBSERVED_ORIGINAL_ARRAY_SINGLE_PASS_DRAW",phase=r["phase"],environment_verified=env,exact_runtime_input_bindings=bound,draw_observation_complete=complete,geometry_control_passed=geometry,source_repeat_passed=repeat,source_color_contribution_observed=color,source_depth_proxy_witness_observed=depth,source_draw_calls=r["sourceDrawCalls"],counts={k:r[k] for k in COUNTS},flags={k:r[k] for k in FLAGS},rows=rows,original_engine_keyword_route_verified=False,original_scene_lighting_verified=False,original_game_pixel_parity_verified=False,original_payload_exported=False,production=False,device=False,XAPK=False)
class Controls(unittest.TestCase):
    def test_no_draw(self):
        s=dict(status="STAGED_PRIVATE_ORIGINAL_ARRAY_SINGLE_PASS_DRAW",source_unchanged=True,exact_source_pair=True,mesh_vertices=33,texture_payloads=4,texture_bytes=6291576,mip_extents=55)
        r=dict(runId="test",unityVersion="2021.3.45f2",phase="shader",**dict.fromkeys(FLAGS,False),**dict.fromkeys(COUNTS,0),views=[])
        self.assertFalse(classify(s,r,"test")["source_color_contribution_observed"])
def main():
    p=argparse.ArgumentParser()
    for k in ("private","staging","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();o=classify(json.loads(a.staging.read_text()),json.loads((a.private/"gpu-result.json").read_text()),os.environ["GT_MIP_RUN_ID"])
    a.out.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n");print("GT_ORIGINAL_ARRAY_SINGLE_PASS_DRAW "+json.dumps(o,sort_keys=True))
    return 0 if o["draw_observation_complete"] else 2
if __name__=="__main__":raise SystemExit(main())
