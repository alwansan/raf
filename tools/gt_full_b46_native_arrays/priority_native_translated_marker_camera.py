"""Private marker-wrapper staging and camera receipt admission.

Reconstruct the exact existing two wrappers' Pass0 router, verify each
regenerated pair against the source-only marker ABI receipt, and change only
the diagnostic Pass0 bodies/name (explicit arm adds instancing compilation).
No original runtime variant or missing fragment identity is inferred.
"""
import hashlib,json,re,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.gt_full_b46_native_arrays import priority_translated_route_marker as marker
from tools.gt_full_b46_native_arrays import priority_original_translated_route_marker_audit as audit
from tools.gt_full_b46_native_arrays import direct_array_combined_pin_witness as pin
from tools.gt_full_b46_native_arrays import direct_array_shaderlab_candidate as candidate
from tools.gt_full_b46_native_arrays import priority_public_engine_route_probe as engine

BASE=audit.BASE
need=marker.need
BLOCK=re.compile(r"(?ms)^HLSLPROGRAM\n.*?^ENDHLSL$")
HEADER=re.compile(r'(?m)^Shader "(?:[^"\\\r\n]|\\["\\])*" \{')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def original_receipt():
    r=json.loads((BASE/"priority-original-translated-route-marker-audit-actual-47545236162.json").read_text())
    q=r["observed"]
    need(r["actual_run"]==47545236162 and r["job_conclusion"]=="success" and r["host_controls_passed"]==49 and q["all_16_marker_interfaces_exact"] is True and q["source_unchanged"] is True and q["paired_exact"]==q["projected_candidate_exact"]==8 and q["original_fragment_identity_proven"] is False,"marker_camera_prior")
    rows={x["mask"]:x for x in q["route_reports"]}
    need(len(q["route_reports"])==16 and set(rows)==marker.MASKS and all(x["marker_location"]==0 and x["marker_extension_exact"] and x["original_interface_exact"] for x in rows.values()),"marker_camera_prior_population")
    return rows

def first_block(text):
    blocks=list(BLOCK.finditer(text))
    need(len(blocks)==4,"marker_camera_pass_population")
    return blocks[0]

def extract_bodies(block):
    tokens=["GT_MARKER_BODY_%02d_SENTINEL"%i for i in range(16)]
    template=candidate.selector_block(0,tokens)
    chunks=re.split("|".join(tokens),template)
    need(len(chunks)==17,"marker_camera_selector_template")
    m=re.fullmatch("(.+?)".join(re.escape(x) for x in chunks),block,re.S)
    need(m is not None,"marker_camera_selector_shape")
    bodies=list(m.groups())
    for i,s in enumerate(bodies):
        prefix="float gt_array_diag_marker_p0_v%d() { return 0.0; }\n"%i
        need(s.startswith(prefix) and len(re.findall(r"\bgt_array_diag_marker_p\d+_v\d+\b",s))==1,"marker_camera_branch_identity")
    need(candidate.selector_block(0,bodies)==block,"marker_camera_selector_reconstruction")
    return bodies

def pinned_sets(body):
    found={}
    for s in pin.STRUCT.finditer(body):
        i=0 if s[1]=="gt_vs_SPIRV_Cross_Output" else 1
        need(i not in found,"marker_camera_pin_struct")
        found[i]={int(m[2]) for m in pin.COMBINED_PIN.finditer(s[2])}
    need(set(found)=={0,1},"marker_camera_pin_struct")
    return found[0],found[1]

def renamed(text,name):
    result,n=HEADER.subn(lambda _: 'Shader "Hidden/GT/'+name+'" {',text,count=1)
    need(n==1 and len(HEADER.findall(text))==1,"marker_camera_header")
    return result

def replace_pass(text,block,new,name):
    return renamed(text[:block.start()]+new+text[block.end():],name)

def stage(dp):
    prior=original_receipt()
    ep=json.loads((dp/"engine-camera-plan.json").read_text())
    need(ep["schema"]==1 and [x["file"] for x in ep["arms"]]==["engine-explicit.shader","engine-automatic.shader"],"marker_camera_engine_plan")
    routes=ep["routes"];masks=[r["mask"] for r in routes]
    need(len(routes)==16 and set(masks)==marker.MASKS and all(r["ordinal"]==i and r["partition"]==prior[r["mask"]]["partition"] for i,r in enumerate(routes)),"marker_camera_routes")
    texts=[]
    for a in ep["arms"]:
        p=dp/a["file"];need(digest(p)==a["sha256"],"marker_camera_baseline_hash")
        texts.append(p.read_text(encoding="utf8"))
    blocks=[first_block(t) for t in texts]
    bodies=extract_bodies(blocks[0][0])
    need(engine.engine_block(bodies,masks)==blocks[1][0],"marker_camera_automatic_reconstruction")
    marked=[]
    for i,(m,body) in enumerate(zip(masks,bodies,strict=True)):
        orig=pinned_sets(body)
        with tempfile.TemporaryDirectory(prefix="marker-camera-pair-",dir=dp) as d:
            observed=audit.check_pair(body,orig,m,Path(d))
        need(all(observed[k]==prior[m][k] for k in observed),"marker_camera_prior_interface")
        changed,loc=marker.instrument(body,m)
        need(loc==0,"marker_camera_marker_location")
        marked.append(changed)
    explicit=candidate.selector_block(0,marked)
    # Explicit diagnostic selection is independent from the public engine
    # route. Permit Unity to actually submit two instanced receivers.
    need(explicit.count("#pragma use_dxc vulkan")==1,"marker_camera_pragma")
    explicit=explicit.replace("#pragma use_dxc vulkan","#pragma use_dxc vulkan\n#pragma multi_compile_instancing",1)
    automatic=engine.engine_block(marked,masks)
    arms=[]
    for i,(block,new,name) in enumerate(zip(blocks,(explicit,automatic),("TranslatedMarkerExplicit","TranslatedMarkerAutomatic"),strict=True)):
        result=replace_pass(texts[i],block,new,name)
        # All three non-Pass0 HLSL bodies stay byte-identical.
        need([m[0] for m in BLOCK.finditer(result)][1:]==[m[0] for m in BLOCK.finditer(texts[i])][1:],"marker_camera_other_passes")
        fn=("marker-explicit.shader","marker-automatic.shader")[i]
        p=dp/fn;need(not p.exists(),"marker_camera_destination");p.write_text(result,encoding="utf8")
        arms.append(dict(file=fn,sha256=digest(p),engineRouted=bool(i)))
    plan=dp/"translated-marker-camera-plan.json"
    need(not plan.exists(),"marker_camera_destination")
    plan.write_text(json.dumps(dict(schema=1,arms=arms,routes=routes),separators=(",",":"))+"\n")
    need(all(digest(dp/a["file"])==a["sha256"] for a in ep["arms"]),"marker_camera_baseline_unchanged")
    return digest(plan)

def valid_frame(r):
    fields=("repeatExact","finite","forward","configurationExact")
    need(all(type(r[k]) is bool for k in fields),"marker_camera_frame_flags")
    need(all(type(r[k]) is int and 0<=r[k]<=4096 for k in ("left","right","outside","invalid")) and r["left"]+r["right"]<=4096,"marker_camera_frame_counts")
    need(all(type(r[k]) is int and -1<=r[k]<=31 for k in ("vertexMask","fragmentMask")),"marker_camera_frame_masks")
    return all(r[k] for k in fields) and r["left"]>0 and r["right"]>0 and r["outside"]==r["invalid"]==0 and r["vertexMask"]==r["fragmentMask"] and r["vertexMask"] in marker.MASKS

def observe(q,routes,trusted):
    flags=("translatedImported","translatedPropertiesExact","translatedNoError","translatedArmsUnchanged")
    need(all(type(q[k]) is bool for k in flags),"marker_camera_receipt_flags")
    explicit=q["translatedExplicit"];auto=q["translatedAutomatic"]
    need(len(explicit)<=16 and len(auto)<=3,"marker_camera_receipt_population")
    accepted=set()
    for i,r in enumerate(explicit):
        need(r["index"]==i,"marker_camera_explicit_order")
        if valid_frame(r) and r["vertexMask"]==routes[i]["mask"]:accepted.add(r["vertexMask"])
    masks=[]
    for i,r in enumerate(auto):
        need(r["index"]==i,"marker_camera_automatic_order")
        masks.append(r["vertexMask"] if valid_frame(r) else -1)
    trusted=bool(trusted and all(q[k] for k in flags) and q["restored"])
    complete=trusted and len(accepted)==16 and len(masks)==3 and all(m in accepted for m in masks) and masks[0]==masks[2] and (auto[0]["left"],auto[0]["right"])==(auto[2]["left"],auto[2]["right"])
    return dict(state="instrumented_automatic_route_observed" if complete else "instrumented_route_unproved",explicit_calibrated=len(accepted) if trusted else 0,automatic_masks=masks,all_16_explicit_calibrated=trusted and len(accepted)==16,actual_instrumented_route_observed=bool(complete),original_runtime_keyword_route_verified=False,original_fragment_identity_proven=False,explicit_frames=explicit,automatic_frames=auto)

class Controls(unittest.TestCase):
    def test_prior(self):self.assertEqual(len(original_receipt()),16)
    def test_extract(self):
        bodies=["float gt_array_diag_marker_p0_v%d() { return 0.0; }\n"%i+marker.FIXTURE for i in range(16)]
        block=candidate.selector_block(0,bodies)
        self.assertEqual(extract_bodies(block),bodies)
        with self.assertRaisesRegex(ValueError,"branch_identity"):extract_bodies(block.replace("marker_p0_v3","marker_p0_v7"))
    def test_camera_gate(self):
        routes=[dict(mask=m) for m in sorted(marker.MASKS)]
        def frame(i,m):return dict(index=i,left=2,right=3,outside=0,invalid=0,vertexMask=m,fragmentMask=m,repeatExact=True,finite=True,forward=True,configurationExact=True)
        q=dict.fromkeys(("translatedImported","translatedPropertiesExact","translatedNoError","translatedArmsUnchanged","restored"),True)
        q.update(translatedExplicit=[frame(i,r["mask"]) for i,r in enumerate(routes)],translatedAutomatic=[frame(i,m) for i,m in enumerate((3,19,3))])
        self.assertTrue(observe(q,routes,True)["actual_instrumented_route_observed"])
        q["translatedExplicit"][0]["left"]=0
        self.assertFalse(observe(q,routes,True)["actual_instrumented_route_observed"])
        q["translatedExplicit"][0]["left"]=2;q["translatedAutomatic"][1]["fragmentMask"]=3
        self.assertFalse(observe(q,routes,True)["actual_instrumented_route_observed"])
