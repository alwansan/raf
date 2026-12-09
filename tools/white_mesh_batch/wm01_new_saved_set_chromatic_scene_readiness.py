"""Rank four already pixel-exact new saved-set materials for scene trials.
Reacquire only their previously verified three-provider export scope.
The _MainTex screen is a texture-color hypothesis, not shader execution.
Inspect enabled original single-slot scenes, retaining all strict geometry,
hierarchy, alias and reduced-scene gates. Publish aggregates only.
"""
import unittest
from pathlib import Path
from tools.white_mesh_batch import wm01_untested_bounded_provider_contrast as prior
from tools.white_mesh_batch import wm01_high_use_restored_scene_readiness as high
need=prior.need;load=prior.load
STATUS="OBSERVED_WM01_NEW_SAVED_SET_CHROMATIC_SCENE_READINESS"
MAX_COLOR_SAMPLES=65536

def history():
    prior.history();high.history()
    p=load(Path("clients/WHITE_MESH/actual-48225049374.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48225049374,148034579632,"383a399accacbfbfead2dc85125e3e51eee9e53c","success",62,16))
    need(q["status"]==prior.STATUS and q["source_rehash_gate_passed"] and q["untested_both_inputs_rehashed"] and q["untested_both_exports_unchanged"])
    need((q["untested_material_physical_closure"],q["untested_material_closed_source_slots"],q["untested_pixel_exact_materials"],q["untested_pixel_exact_source_slots"],q["untested_pixel_test_textures"],q["untested_pixel_RAW_MATCH"],q["untested_pixel_SOURCE_DECLARED_UNPACK_MATCH"],q["untested_pixel_budget"])==(48,1872,4,1657,11,7,4,27262976))
    need(q["untested_installation_admitted"] is q["game_runtime"] is False)

def chroma(pixels,total,limit=MAX_COLOR_SAMPLES):
    need(type(total) is int and total>0 and 0<limit<=MAX_COLOR_SAMPLES and len(pixels)==total)
    stride=(total+limit-1)//limit
    sampled=opaque=colored=0
    for i in range(0,total,stride):
        r,g,b,a=pixels[i];sampled+=1
        if a>=128:
            opaque+=1;colored+=max(r,g,b)-min(r,g,b)>=24
    need(0<=colored<=opaque<=sampled<=limit)
    return dict(sampled=sampled,alpha_ge128=opaque,chromatic_alpha_ge128=colored,chromatic_per_mille=1000*colored//sampled)

def texture_screen(source,mk,tested,trace,ix):
    from PIL import Image
    tree,env,refs=prior.dep.source_refs(source,mk)
    if "_MainTex" not in env:return dict(status="main_slot_absent",chromatic_per_mille=0)
    (f,p),_=env["_MainTex"]
    if not p:return dict(status="main_slot_null",chromatic_per_mille=0)
    k=source.resolve(mk[0],dict(m_FileID=f,m_PathID=p))
    need(k in refs)
    if tested.get(k)!="RAW_MATCH":return dict(status="main_slot_not_raw_exact",chromatic_per_mille=0)
    fid,g,kind=trace[(28,*k)]
    need(fid==2800000 and g in ix and ix[g][0].suffix.lower()==".png")
    z=source.obj(k,"Texture2D").read_typetree(check_read=False)
    w,h=z["m_Width"],z["m_Height"]
    need(type(w) is type(h) is int and w>0 and h>0 and w*h<=prior.audit.MAX_PIXELS)
    with Image.open(ix[g][0]) as img:
        need(img.size==(w,h) and img.format=="PNG")
        with img.convert("RGBA") as rgba:q=chroma(rgba.getdata(),w*h)
    return dict(status="main_slot_raw_exact_color_sample",**q)

def observe(hits,source,project,w,b,t,key,matptr,complete,refs,slots,tested,samples,trace,ix,o,*,ready_hook=None):
    need((len(complete),len(samples),len(tested),sum(slots[k] for k in complete))==(48,4,11,1872))
    chosen={row["key"] for _,row in samples}
    need(len(chosen)==4 and chosen<=complete and sum(slots[k] for k in chosen)==1657)
    need(all(all(tested.get(k) in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH") for k in refs[mk]) for mk in chosen))
    screens={}
    for mk in sorted(chosen):
        try:screens[mk]=texture_screen(source,mk,tested,trace,ix)
        except Exception:screens[mk]=dict(status="main_slot_screen_unproved",chromatic_per_mille=0)
    ordered=sorted(chosen,key=lambda k:(-screens[k]["chromatic_per_mille"],-slots[k],k))
    ready={}
    captured=[]
    def retain(i,mk,selected):captured.append((i,mk,selected))
    high.inspect_scenes([(0,mk) for mk in ordered],hits,source,project,w,b,t,key,matptr,chosen,refs,slots,tested,ready,ready_hook=None if ready_hook is None else retain)
    need(ready["high_use_materials_considered"]==4 and ready["high_use_pixel_exact_materials"]==4)
    rows=[]
    for i,mk in enumerate(ordered):
        q=screens[mk]
        rows.append(dict(sample_ordinal=i,source_slots=slots[mk],color_screen=q,scene_candidates=ready.get(f"high_use_sample{i}_scene_candidates",0),strict_ready_candidates=ready.get(f"high_use_sample{i}_ready_candidates",0)))
    candidates=[q for q in rows if q["strict_ready_candidates"]>0 and q["color_screen"]["status"]=="main_slot_raw_exact_color_sample" and q["color_screen"]["chromatic_per_mille"]>0]
    if ready_hook is not None:ready_hook(source,project,w,key,ordered,rows,captured)
    o.update(new_set_scene_readiness=ready,new_set_color_ranked_samples=rows,new_set_chromatic_ready_materials=len(candidates),new_set_chromatic_ready_source_slots=sum(q["source_slots"] for q in candidates),new_set_chromatic_ready_candidates=sum(q["strict_ready_candidates"] for q in candidates),new_set_color_screen_shader_role_verified=False,new_set_runtime_verified=False,new_set_private_packet_materialized=False)

def main():
    return prior.main(history_hook=history,status=STATUS,readiness_hook=observe)

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_alpha_and_chroma_gate(self):
        q=chroma([(240,10,10,255),(200,200,200,255),(20,200,20,0),(80,81,83,128)],4)
        self.assertEqual(q,dict(sampled=4,alpha_ge128=3,chromatic_alpha_ge128=1,chromatic_per_mille=250))
    def test_bounded_sampling(self):
        q=chroma([(255,0,0,255)]*10,10,3)
        self.assertEqual(q["sampled"],3);self.assertEqual(q["chromatic_per_mille"],1000)

if __name__=="__main__":raise SystemExit(main())
