"""Camera projection context and numeric depth-response discrimination.
Source camera settings and isolated test projection are explicitly separate.
"""
import argparse
import json
import math
from pathlib import Path
import numpy as np
from tools.gt_particle108_native_route import emitter_scene_context as ctx

CASES=("projection_witness_near","projection_witness_mid","projection_witness_far",
       "projection_raw_near","projection_raw_mid","projection_raw_far",
       "projection_force_near","projection_force_mid","projection_force_far",
       "projection_value_near","projection_value_mid","projection_value_far","projection_zparams")
def need(ok,code):
    if not ok:raise ctx.Reject(code)
def source_projection(camera):
    def exact(keys):
        values=[camera[k] for k in keys if k in camera]
        return values[0] if len(values)==1 else None
    ortho=ctx.bit(exact(("orthographic","m_Orthographic")))
    def number(keys):
        v=exact(keys)
        return float(v) if type(v) in (float,int) and math.isfinite(v) else None
    near=number(("near clip plane","m_NearClipPlane"))
    far=number(("far clip plane","m_FarClipPlane"))
    fov=number(("field of view","m_FieldOfView"))
    clip=near is not None and far is not None and 0<near<far
    return dict(projection="orthographic" if ortho==1 else "perspective" if ortho==0 else "unknown",
                valid_saved_clip_planes=clip,valid_saved_fov=fov is not None and 0<fov<180,
                saved_near=near if clip else None,saved_far=far if clip else None,
                saved_fov=fov if fov is not None and 0<fov<180 else None)

def zparams(n,f,reversed_z):
    need(type(reversed_z) is bool and 0<n<f and math.isfinite(f),"projection_clip")
    ratio=f/n
    if reversed_z:return np.array([ratio-1,1,(ratio-1)/f,1/f])
    return np.array([1-ratio,ratio,(1-ratio)/f,ratio/f])

def classify(base,tap,p,soft,row,source_zparam):
    need(set(p)==set(CASES if source_zparam else CASES[:-1]) and all(x.shape==(64,64,4) and np.isfinite(x).all() for x in p.values()),"projection_pixel_population")
    need(row["perspective"] is True and type(row["reversed_z"]) is bool,"projection_camera")
    near,mid,far=[float(row[k]) for k in ("near_raw","mid_raw","far_raw")]
    need(0<min(near,mid,far)<max(near,mid,far)<1 and min(near,far)<mid<max(near,far) and abs(near-far)>.01,"projection_depth_values")
    mask=np.max(np.abs(base["marker"]-np.array([(soft+1)/8,.375,.625,1])),axis=-1)<=1e-5
    need(mask.sum()>=4,"projection_marker")
    def delta(a,b):return np.max(np.abs(a-b),axis=-1)>1/255
    calibrated=mask.copy()
    for k,z in zip(("near","mid","far"),(near,mid,far)):
        for tag in ("projection_witness_","projection_value_"):
            v=p[tag+k]
            calibrated &= (np.abs(v[...,0]-z)<=.01)&(np.max(np.abs(v[...,1:]-np.array([.375,.625,1])),axis=-1)<=1e-5)
    raw_change=delta(p["projection_raw_near"],p["projection_raw_far"])
    force_change=delta(p["projection_force_near"],p["projection_force_far"])
    matched=[int((~delta(p["projection_raw_"+k],p["projection_force_"+k])&calibrated).sum()) for k in ("near","mid","far")]
    # The two extra end-point captures must independently agree with the
    # preceding same-camera raw tap before any range classification.
    endpoint_equal=not delta(p["projection_raw_near"],tap["tap_raw_near"]).any() and not delta(p["projection_raw_far"],tap["tap_raw_far"]).any()
    zmatch=None;zfinite=None
    if source_zparam:
        expected=zparams(float(row["clip_near"]),float(row["clip_far"]),row["reversed_z"])
        z=p["projection_zparams"]
        zfinite=int((mask&np.isfinite(z).all(axis=-1)).sum())
        zmatch=int((mask&np.isclose(z,expected,rtol=.001,atol=.0001).all(axis=-1)).sum())
    clean=not ((raw_change|force_change)&~calibrated).any()
    return dict(marker_pixels=int(mask.sum()),range_calibrated_pixels=int(calibrated.sum()),
                perspective_raw_changed_pixels=int(raw_change.sum()),injected_range_changed_pixels=int(force_change.sum()),
                actual_forced_parity_pixels=matched,zbuffer_expected_match_pixels=zmatch,zbuffer_finite_pixels=zfinite,
                repeat_endpoint_parity=bool(endpoint_equal),outside_calibrated_changes=int(((raw_change|force_change)&~calibrated).sum()),
                fully_calibrated=bool(endpoint_equal and calibrated.sum()==mask.sum() and clean))

def main():
    p=argparse.ArgumentParser()
    for key in ("original","manifest","out"):p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    out={}
    ctx.observe(a.original,a.manifest,out)
    need(out["status"]==ctx.STATUS and out["counts"]["camera_pair_eligible_layer"]==12,"source_camera_scope")
    rows=out["eligible_camera_projection"]
    need(len(rows)==1 and rows[0]["eligible_emitters"]==12,"source_camera_population")
    result=dict(status="OBSERVED_SOURCE_PARTICLE108_CAMERA_PROJECTION",source_camera=rows[0],
                original_runtime_projection_verified=False)
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n")
    print("GT_PARTICLE108_SOURCE_CAMERA_PROJECTION "+json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
