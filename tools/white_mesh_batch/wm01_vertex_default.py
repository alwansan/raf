"""Host oracle for authored 32-byte vertex input A/B/A. No original source."""
import argparse,base64,hashlib,json,math,struct,unittest
from pathlib import Path
from tools.white_mesh_batch.wm01_transport_control import fixture,sha,N

LABELS=("empty0","A","B","A2","empty1")
def input_bytes(run):
    raw,data=fixture(run)
    spec=json.loads(data);spec["authored_vertex_default"]=True
    return raw,(json.dumps(spec,sort_keys=True,separators=(",",":"))+"\n").encode()
def patch_stage(path):
    text=path.read_text()
    changes=[
      ("public bool direct_source_raster;", "public bool authored_vertex_default;public bool direct_source_raster;"),
      ("public string direct_raster_receipt_json;", "public string authored_vertex_default_json;public string direct_raster_receipt_json;"),
      ("if(c.authored_mesh_calibration){", "if(c.authored_vertex_default){r.authored_vertex_default_json=RunVertexDefault();Need(!String.IsNullOrEmpty(r.authored_vertex_default_json));}if(c.authored_mesh_calibration){"),
      ("if((r.transport_control&&(!String.IsNullOrEmpty(r.authored_loaded_mesh_json)", "if((r.transport_control&&(!String.IsNullOrEmpty(r.authored_vertex_default_json)||!String.IsNullOrEmpty(r.authored_loaded_mesh_json)")
    ]
    for a,b in changes:
        assert text.count(a)==1
        text=text.replace(a,b)
    path.write_text(text)
def unpack_frame(row,label):
    assert type(row) is dict and row["label"]==label
    s=row["bytes_base64"];assert type(s) is str and len(s)==5464
    raw=base64.b64decode(s,validate=True)
    assert len(raw)==4096 and sha(raw)==row["sha256"]
    return raw
def frame_observation(raw,empty=False):
    rows=list(struct.iter_unpack("<4f",raw))
    clear=(0.,0.,0.,0.)
    if empty:return dict(clear_exact=all(x==clear for x in rows))
    interior=[rows[y*16+x] for y in range(4,12) for x in range(16)]
    outside=[rows[y*16+x] for y in list(range(4))+list(range(12,16)) for x in range(16)]
    finite=all(math.isfinite(c) for p in interior for c in p)
    guard=all(p[3]==1. for p in interior)
    unique=set(interior) if finite else set()
    uniform=finite and len(unique)==1
    return dict(coverage_exact=all(p==clear for p in outside) and guard,guard_exact=guard,finite=finite,uniform=uniform,observed=list(interior[0][:3]) if uniform else None)
def observe(q):
    out=dict(measurement_complete=False,authored_default_admitted=False,original_vertex_fetch_verified=False,production_repair_authorized=False,game_runtime=False,physical_phone=False,XAPK=False)
    out["phase"]=q.get("phase") if q.get("phase") in {"setup","layout","setup_draw","draw","complete"} else "unknown"
    out["failure_category"]=q.get("failure_category") if q.get("failure_category") in {"InvalidOperationException","ArgumentException","UnityException","NotSupportedException","NullReferenceException","TypeLoadException"} else ("other" if q.get("failure_category") else None)
    rows=q.get("frames")
    if type(rows) is not list or len(rows)!=5:return out
    raw=[unpack_frame(x,l) for x,l in zip(rows,LABELS)]
    a,b,a2=[frame_observation(x) for x in raw[1:4]]
    clear=frame_observation(raw[0],True)["clear_exact"] and frame_observation(raw[4],True)["clear_exact"]
    layout=type(q.get("a_stride")) is int and type(q.get("b_stride")) is int and [q["a_stride"],q["b_stride"]]==[32,36] and all(q.get(k) is True for k in ("exact_layout","bindings_exact","restored","released","shader_supported"))
    complete=layout and q.get("status")=="OBSERVED_AUTHORED_VERTEX_DEFAULT" and q.get("phase")=="complete" and not q.get("failure_category")
    positive=b["coverage_exact"] and b["uniform"] and b["observed"]==[1.,.375,-.625]
    same=raw[1]==raw[3]
    out.update(measurement_complete=complete,layout_exact=layout,clear_exact=clear,a=a,b=b,a2=a2,aba_repeat_exact=same,explicit_uv1_control_exact=positive,authored_default_admitted=complete and clear and positive and same and a["coverage_exact"] and a["uniform"] and a["finite"])
    return out
def verify(path,run):
    raw,data=input_bytes(run)
    assert (path/"bundle").read_bytes()==raw and (path/"input.json").read_bytes()==data
    r=json.loads((path/"receipt.json").read_bytes());g=json.loads((path/"guest-safe.json").read_bytes())
    assert g["mode"]=="control" and g["run_id"]==run and g["android_api"]==30 and g["bundle_guest_sha_exact"] is True and g["input_guest_sha_exact"] is True
    assert r["status"]=="OBSERVED_TRANSPORT_ONLY" and r["phase"]=="complete" and r["run_id"]==run and r["input_sha256"]==sha(data) and r["bundle_sha256"]==sha(raw) and r["transport_control"] is True and r["transport_bytes"]==N
    assert r["android_player"] is True and r["backend"]=="Vulkan" and r["unity_version"]=="2021.3.45f2" and r["device_family"]=="lavapipe"
    assert r["textures"]==r["materials"]==r["calibration"]==[]
    out=observe(json.loads(r["authored_vertex_default_json"]))
    out.update(run_id=run,backend="Vulkan",device_family="lavapipe",guest_api=30,authored_payload_only=True)
    return out
class Controls(unittest.TestCase):
    def fixture(self,a=(1.,0.,0.,1.),b=(1.,.375,-.625,1.)):
        def frame(label,value):
            raw=b"".join(struct.pack("<4f",*(value if 4<=i//16<12 else (0,0,0,0))) for i in range(256))
            return dict(label=label,bytes_base64=base64.b64encode(raw).decode(),sha256=sha(raw))
        return dict(status="OBSERVED_AUTHORED_VERTEX_DEFAULT",phase="complete",a_stride=32,b_stride=36,exact_layout=True,bindings_exact=True,restored=True,released=True,shader_supported=True,frames=[frame(l,v) for l,v in zip(LABELS,[(0,0,0,0),a,b,a,(0,0,0,0)])])
    def test_unknown_default_is_measured_not_assumed(self):
        q=self.fixture((1.,.25,.75,1.));r=observe(q);self.assertTrue(r["authored_default_admitted"]);self.assertEqual(r["a"]["observed"],[1.,.25,.75])
    def test_bad_positive(self):
        self.assertFalse(observe(self.fixture(b=(1,0,0,1)))["authored_default_admitted"])
    def test_guard(self):
        self.assertFalse(observe(self.fixture(a=(1,0,0,-2)))["authored_default_admitted"])
    def test_hash_tamper(self):
        q=self.fixture();q["frames"][1]["sha256"]="0"*64
        with self.assertRaises(AssertionError):observe(q)
    def test_repeat(self):
        q=self.fixture();q["frames"][3]=self.fixture((0,1,0,1))["frames"][3]
        self.assertFalse(observe(q)["authored_default_admitted"])
    def test_missing_frames(self):
        q=self.fixture();q["frames"].pop()
        self.assertFalse(observe(q)["measurement_complete"])
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=("stage","verify","patch"));a.add_argument("path",type=Path);a.add_argument("run",nargs="?");a=a.parse_args()
    if a.mode=="patch":patch_stage(a.path);return
    if a.mode=="stage":
        raw,data=input_bytes(a.run);a.path.mkdir(mode=0o700);(a.path/"bundle").write_bytes(raw);(a.path/"input.json").write_bytes(data);return
    out=verify(a.path,a.run)
    (a.path/"vertex-default-safe.json").write_text(json.dumps(out,sort_keys=True,allow_nan=False)+"\n")
    print("WM01_AUTHORED_VERTEX_DEFAULT "+json.dumps(out,sort_keys=True,allow_nan=False))
    if not out["authored_default_admitted"]:raise SystemExit(2)
if __name__=="__main__":main()
