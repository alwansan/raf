"""Synthetic contract only, never original Android or texture evidence."""
import copy,unittest
from tools.white_mesh_batch.d_android_native_runtime import make_input,validate,bundle,authored_calibration,history,pack_gate,partial_observation,transport_history,guest_gate

def fixture():
    # 134 valid mip levels, 6524 sampled points, twelve texture identities.
    # Distinct synthetic extents large enough for 64 points at lower levels.
    # Last three tiny mips use all texels; larger levels select bounded points.
    run="123-1";sha="a"*64;cfg={"run_id":run,"native_items":[],"materials":[]}
    specs=[12,12]+[11]*10
    capacity=[]
    for i,n in enumerate(specs):
        # Extra top extent ensures even final level retains 64 texels.
        w=h=8<<(n-1)
        rows=[]
        for j in range(n):
            x,y=w>>j,h>>j
            count=48
            if len(capacity)<92:count+=1
            capacity.append(count)
            points=[dict(x=p%x,y=p//x) for p in range(count)]
            rows.append(dict(level=j,width=x,height=y,points=points,expected=[0,255,0,255]*count))
        cfg["native_items"].append(dict(label="T"+str(i),raw_sha256=("%064x"%i),width=w,height=h,mips=n,format=10 if i<5 else 12,srgb=False,
            source_sampler=dict(filter_mode=1,aniso=1,mip_bias_bits=0,wrap_u=0,wrap_v=0,wrap_w=0),levels=rows))
    # 134*48 + 92 = 6524
    assert sum(capacity)==6524
    next_label=0
    for i,n in enumerate((6,7,5,6,5)):
        slots=[]
        for j in range(n):
            slots.append(dict(name="_T"+str(j),label="T"+str(next_label%12),is_null=False,uv_bits=[1065353216,1065353216,0,0]));next_label+=1
        for j in range((4,2,4,3,3)[i]):slots.append(dict(name="_N"+str(j),label="",is_null=True,uv_bits=[1065353216,1065353216,0,0]))
        cfg["materials"].append(dict(saved_keywords=[],slots=slots))
    payload=bundle.packed(make_input(cfg,run,sha))
    receipt=dict(run_id=run,input_sha256=bundle.digest(payload),bundle_sha256=sha,android_player=True,backend="Vulkan",unity_version="2021.3.45f2",linear=True,compute_supported=True,device_family="lavapipe",transport_control=False,transport_bytes=0,bc1_supported=True,bc3_supported=True,shader_supported=True,shader_passes=4,shader_properties=16,status="OBSERVED",phase="complete",failure_category="",textures=[],materials=[],calibration=[])
    def sample(v,srgb,channel):
        x=v/255
        return (x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) if srgb and channel!=3 else x
    for item in authored_calibration():
        receipt["calibration"].append({k:item[k] for k in ("label","raw_sha256","width","height","mips","format","srgb")}|dict(readable=True,device_format_supported=True,levels=[{k:l[k] for k in ("level","width","height")}|dict(samples=[sample(v,item["srgb"],j%4) for j,v in enumerate(l["expected"])]) for l in item["levels"]]))
    for item in cfg["native_items"]:
        receipt["textures"].append({k:item[k] for k in ("label","raw_sha256","width","height","mips","format","srgb")}|dict(readable=True,device_format_supported=True,sampler_exact=True,levels=[{k:l[k] for k in ("level","width","height")}|dict(samples=[v/255 for v in l["expected"]]) for l in item["levels"]]))
    for i,m in enumerate(cfg["materials"]):
        n=sum(not s["is_null"] for s in m["slots"])
        receipt["materials"].append(dict(ordinal=i,shader_identity=True,keywords_exact=True,nonnull=n,declared_texture_slots=n,runtime_pointer_uv_exact=n))
    return cfg,run,sha,payload,receipt

class RuntimeContract(unittest.TestCase):
    def test_positive_and_no_oracle_disclosure(self):
        c,r,s,p,v=fixture()
        self.assertNotIn(b'"expected"',p)
        self.assertEqual(validate(c,r,s,p,v)["gpu_points"],6524)
        self.assertFalse(validate(c,r,s,p,v)["original_game_runtime_verified"])
    def test_stale_receipt_and_byte_tamper(self):
        c,r,s,p,v=fixture();v["run_id"]="124-1"
        with self.assertRaises(ValueError):validate(c,r,s,p,v)
        v["run_id"]=r
        with self.assertRaises(ValueError):validate(c,r,s,p+b" ",v)
    def test_bc_support_conversion_and_pixel_drift(self):
        for key,value in (("device_format_supported",False),("format",4),("raw_sha256","f"*64),("sampler_exact",False)):
            c,r,s,p,v=fixture();v["textures"][0][key]=value
            with self.assertRaises(ValueError):validate(c,r,s,p,v)
        c,r,s,p,v=fixture();v["textures"][0]["levels"][0]["samples"][0]=1
        with self.assertRaises(ValueError):validate(c,r,s,p,v)
    def test_missing_level_sample_and_reference(self):
        for change in ("level","sample","pointer"):
            c,r,s,p,v=fixture()
            if change=="level":v["textures"][0]["levels"].pop()
            elif change=="sample":v["textures"][0]["levels"][0]["samples"].pop()
            else:v["materials"][0]["runtime_pointer_uv_exact"]-=1
            with self.assertRaises(ValueError):validate(c,r,s,p,v)
    def test_reject_outside_coordinates_and_unknown_material_label(self):
        c,r,s,p,v=fixture();c["native_items"][0]["levels"][0]["points"][0]["x"]=-1
        with self.assertRaises(ValueError):make_input(c,r,s)
        c,r,s,p,v=fixture();c["materials"][0]["slots"][0]["label"]="UNKNOWN"
        with self.assertRaises(ValueError):make_input(c,r,s)

    def test_calibration_required_and_independent(self):
        c,r,s,p,v=fixture()
        self.assertEqual(validate(c,r,s,p,v)["calibration_points"],170)
        self.assertNotIn(b'"expected"',p)
        for change in ("missing","pixel","raw","backend"):
            c,r,s,p,v=fixture()
            if change=="missing":v["calibration"].pop()
            elif change=="pixel":v["calibration"][0]["levels"][0]["samples"][0]=0.5
            elif change=="raw":v["calibration"][0]["raw_sha256"]="0"*64
            else:v["bc3_supported"]=False
            with self.assertRaises(ValueError):validate(c,r,s,p,v)

    def test_actual_history_and_fresh_pack_gate(self):
        history();transport_history()
        v=dict(status="OBSERVED_WM01_D_ANDROID_NATIVE_BUNDLE",phase="complete",run_id="123-1",bundle_sha256="a"*64,material_rows_exact=5,material_uv_slots_exact=45,native_slots_exact=29,null_slots_exact=16,container_exact_address_matches=19,compressed_mip_levels=134,serialized_shader_and_texture_pointers_exact=True,material_numeric_value_equivalence_verified=True,device_runtime_verified=False)
        pack_gate(v,"123-1","a"*64)
        for field,bad in (("run_id","122-1"),("bundle_sha256","b"*64),("material_rows_exact",4),("native_slots_exact",28),("device_runtime_verified",True)):
            x=dict(v);x[field]=bad
            with self.assertRaises(ValueError):pack_gate(x,"123-1","a"*64)

    def test_partial_receipt_never_admits_runtime(self):
        c,r,s,p,v=fixture()
        v["phase"]="native_texture";v["status"]="INCONCLUSIVE"
        v["textures"]=v["textures"][:2];v["textures"][1]["levels"]=v["textures"][1]["levels"][:2];v["materials"]=[]
        o=partial_observation(c,r,s,p,v)
        self.assertTrue(o["receipt_commitment_exact"])
        self.assertFalse(o["observations_are_admission"])
        self.assertEqual(o["calibration"]["points_compared"],170)
        self.assertEqual(o["textures"]["rows_complete_exact"],1)
        self.assertEqual(o["textures"]["levels_exact"],c["native_items"][0]["mips"]+2)
        self.assertEqual(o["materials"]["rows_exact"],0)
        self.assertNotIn("raw_sha256",str(o))
        with self.assertRaises(ValueError):validate(c,r,s,p,v)
        v["textures"][0]["levels"][0]["samples"][0]=1.0
        v["textures"][1]["levels"][0]["samples"]=[]
        o=partial_observation(c,r,s,p,v)
        self.assertEqual(o["textures"]["mismatch_channels"],1)
        self.assertEqual(o["textures"]["invalid_levels"],1)
        self.assertEqual(o["textures"]["rows_complete_exact"],0)
        v["run_id"]="old"
        self.assertEqual(partial_observation(c,r,s,p,v),dict(receipt_commitment_exact=False,observations_are_admission=False))

    def test_control_mode_never_admits_original(self):
        c,r,s,p,v=fixture()
        for k,bad in (("transport_control",True),("transport_bytes",5500000)):
            q=copy.deepcopy(v);q[k]=bad
            with self.assertRaisesRegex(ValueError,"runtime_guest_boundary"):validate(c,r,s,p,q)
        g=dict(mode="actual",run_id=r,apk_sha256=s,android_api=30,requested_gpu="lavapipe",bundle_guest_sha_exact=True,input_guest_sha_exact=True)
        b=dict(status="OBSERVED_AUTHORED_PLAYER_BUILD",run_id=r,build=dict(run_id=r,probe_mode="bundle",graphics_api="Vulkan",apk_sha256=s))
        guest_gate(g,b,r)
        for k,bad in (("mode","control"),("run_id","124-1"),("bundle_guest_sha_exact",False),("input_guest_sha_exact",False)):
            with self.assertRaisesRegex(ValueError,"runtime_guest_boundary"):guest_gate(g|{k:bad},b,r)
