"""Actual Vulkan diagnostic consumption of source-derived scalar/vector names.

Exact original shader and combined metadata are reacquired and checked first.
The two probe shaders are separate authored consumers using exact source
global names/types, not source program bodies or exact source buffer layouts.
No original numeric value, source runtime binding or visual repair inferred.
"""
import argparse,contextlib,json,re,struct,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_numeric_stage_metadata as metadata
from tools.white_mesh_batch import wm01_skybox_combined_numeric_metadata as combined
from tools.white_mesh_batch import wm01_skybox_black_inputs as black
from tools.white_mesh_batch import wm01_source_skybox_runtime as prior
from tools.white_mesh_batch.wm01_android_layer_canary import read_tar
from scripts.t3_spirv_interface_name_drift import read_reflection
need=prior.need
CONTROL="_Wm01GpuProbeControl"
LANE="_Wm01UniformLane"
DIMS={"float":1,"vec2":2,"vec3":3,"vec4":4}
STAGES=("vertex","fragment")
ARMS=("a","b","a_rollback")
def history():
    metadata.history();prior.history()
    r=prior.load(Path("clients/WHITE_MESH/actual-47645831463.json"));q=r["observation"]
    need(r["run_id"]==47645831463 and r["job_id"]==146070424811 and r["head_sha"]=="5caa32521a72ecb249d46921d8485f2aab227fac" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_SKYBOX_NUMERIC_STAGE_METADATA" and q["stage_calibration"]["multiplicity_calibrated"] is q["stage_calibration"]["stage_anchor_calibrated"] is True)
    need(q["stage_calibration"]["calibrated_shapes"]==5 and q["original_unique_name_stage_counts"]=={"vertex":14,"fragment":29,"shared":1})
    return q

def inventory(refs,saved,tables,mapping):
    eligible={};sides={s:[] for s in STAGES};coverage={}
    for side in STAGES:
        c=Counter()
        rows,nested=black.member_inventory(refs[side]);need(nested==0)
        for name,rr in sorted(rows.items()):
            cls=black.classification(name,saved)
            if cls=="generated_padding":continue
            c["source_named_rows"]+=len(rr)
            if cls=="known_engine_symbol":c["engine_excluded"]+=len(rr);continue
            if len(rr)!=1:c["ambiguous_source_excluded"]+=len(rr);continue
            x=rr[0];typ=x["type"]
            if x["array"] or typ not in DIMS:
                c["unsupported_shape_excluded"]+=1;continue
            need(re.fullmatch(r"[A-Za-z_]\w*",name,re.ASCII) and name not in (CONTROL,LANE) and typ in mapping)
            # Use only exact names and independently calibrated shape, across
            # all current metadata tables; shared placement need not be guessed.
            if not all(table.get(name) and len(table[name])<=2 and all(tuple(shape)==mapping[typ] for _,shape,_ in table[name]) for table,_ in tables):
                c["metadata_shape_unproved_excluded"]+=1;continue
            need(name not in eligible or eligible[name]==DIMS[typ]);eligible[name]=DIMS[typ]
            sides[side].append(name);c["eligible_source_lanes"]+=1
        coverage[side]=dict(c)
    names=[CONTROL,*sorted(eligible)];items=[dict(property=n,dimension=4 if n==CONTROL else eligible[n]) for n in names]
    need(2<=len(items)<=41 and all(sides[s] for s in STAGES))
    return dict(items=items,**{s:[0,*[names.index(n) for n in sides[s]]] for s in STAGES}),coverage

def validate_packet(p):
    items=p["items"];need(2<=len(items)<=41 and items[0]=={"property":CONTROL,"dimension":4})
    names=[x["property"] for x in items];need(len(set(names))==len(names) and names[1:]==sorted(names[1:]))
    need(all(re.fullmatch(r"[A-Za-z_]\w*",x["property"],re.ASCII) and x["property"]!=LANE and type(x["dimension"]) is int and 1<=x["dimension"]<=4 for x in items))
    for side in STAGES:
        lanes=p[side];need(len(lanes)>1 and lanes[0]==0 and lanes==sorted(set(lanes)) and all(type(i) is int and 0<=i<len(items) for i in lanes))
    need(set(p["vertex"])|set(p["fragment"])==set(range(len(items))))

def probe_shader(p,side):
    validate_packet(p);need(side in STAGES)
    items=[p["items"][i] for i in p[side]]
    decl=[];branches=[]
    for lane,x in enumerate(items):
        n=x["property"];d=x["dimension"];t="float"+(str(d) if d>1 else "")
        decl.append(t+" "+n+";")
        expr=n if d==4 else "float4("+n+{1:",0,0,1)",2:",0,1)",3:",1)"}[d]
        branches.append("if("+LANE+"=="+str(lane)+") return "+expr+";")
    # Stage-exclusive consumption; no interpolation of the actual uniform
    # sample on the vertex path. Same mesh/camera/float target as proven probe.
    vert="V vert(float4 p:POSITION){V o;o.pos=UnityObjectToClipPos(p);"+("o.value=ReadLane();" if side=="vertex" else "o.value=0;")+"return o;}"
    frag="float4 frag(V i):SV_Target{return "+("i.value" if side=="vertex" else "ReadLane()")+";}"
    shader="""Shader "Hidden/WM01/UniformProbe/"""+side+"""" {
Properties { _Wm01UniformLane ("Diagnostic lane", Int) = 0 }
SubShader { Tags { "RenderType"="Opaque" "Queue"="Geometry" } Pass {
Tags { "LightMode"="ForwardBase" }
Cull Off ZWrite Off ZTest Always
HLSLPROGRAM
#pragma target 3.5
#pragma only_renderers vulkan
#pragma vertex vert
#pragma fragment frag
#include "UnityCG.cginc"
int _Wm01UniformLane;
"""+ "\n".join(decl)+"""
struct V {float4 pos:SV_POSITION; nointerpolation float4 value:TEXCOORD0;};
float4 ReadLane(){
"""+ "\n".join(branches)+"""
return float4(-2,-2,-2,-2);
}
"""+vert+"\n"+frag+"""
ENDHLSL
} } Fallback Off
}
"""
    return shader.encode()

def stage(a,o):
    old=history();q={};metadata.verify(a,q)
    need(q["status"]=="OBSERVED_SKYBOX_NUMERIC_STAGE_METADATA" and q["stage_comparisons"]==old["stage_comparisons"] and q["stage_calibration"]==old["stage_calibration"])
    controls=combined.tables_for("binding_control");cal,mapping=metadata.calibrate(controls);need(cal==old["stage_calibration"])
    source=combined.tables_for("raw_default");source_packet=prior.load(a.source/"input.json")
    saved={x["name"] for x in source_packet["colors"]+source_packet["floats"]}
    refs={s:read_reflection(a.source/"compiler-baseline"/(suf+".spv")) for s,suf in (("vertex","vert"),("fragment","frag"))}
    p,coverage=inventory(refs,saved,source["vertex"],mapping);p["run_id"]=a.run_id;validate_packet(p)
    prior.stage(a)
    res=a.project/"Assets/Resources";raw=(json.dumps(p,sort_keys=True)+"\n").encode()
    for name,data in (("Wm01SkyboxUniformInput.json",raw),("Wm01UniformVertex.shader",probe_shader(p,"vertex")),("Wm01UniformFragment.shader",probe_shader(p,"fragment"))):
        dst=res/name;need(not dst.exists());dst.write_bytes(data);dst.chmod(0o600)
    host=prior.load(a.packet);host.update(uniform_packet_sha256=prior.sha(raw),uniform_dimensions=[x["dimension"] for x in p["items"]],uniform_vertex=p["vertex"],uniform_fragment=p["fragment"],uniform_coverage=coverage)
    a.packet.write_text(json.dumps(host,sort_keys=True)+"\n");a.packet.chmod(0o600)
    t=a.transport.read_text()
    t=prior.engine.once(t,'and len(r["rows"])==6','and len(r["rows"])==6 and len(r["uniform_rows"])==6 and r["uniform_restore_exact"] is True')
    t=prior.engine.once(t,'("start","setup","source_bundle","clear","custom","authored_a","authored_b","source","authored_a_rollback","cleanup","complete")',
        '("start","setup","source_bundle","uniform_probe","clear","custom","authored_a","authored_b","source","authored_a_rollback","cleanup","complete")')
    t=prior.engine.once(t,'WM01_SOURCE_SKYBOX_GUEST_RECEIPT=PASS','WM01_SKYBOX_UNIFORM_PROBE_GUEST_RECEIPT=PASS')
    a.transport.write_text(t)
    import subprocess
    subprocess.run(["bash","-n",str(a.transport)],check=True)
    o.update(status="PREPARED_SKYBOX_UNIFORM_PROBE",phase="complete",source_unique_global_names=len(p["items"])-1,source_lanes={s:len(p[s])-1 for s in STAGES},coverage=coverage)

def expected(ordinal,dim,arm):
    vals=[(ordinal*8+c+1)/256+(1 if arm=="b" else 0) for c in range(dim)]
    if dim<4:vals.extend([0.]*(3-dim)+[1.])
    need(len(vals)==4)
    return struct.pack("<4f",*vals)*18

def measure(r,host):
    dims=host["uniform_dimensions"];need(2<=len(dims)<=41 and dims[0]==4 and all(type(x) is int and 1<=x<=4 for x in dims))
    need(r["uniform_packet_sha256"]==host["uniform_packet_sha256"] and r["uniform_items"]==len(dims) and r["uniform_restore_exact"] is True)
    rows=r["uniform_rows"];need([(x["label"],x["stage"]) for x in rows]==[(arm,s) for arm in ARMS for s in STAGES])
    samples={};out={}
    for row in rows:
        side,arm=row["stage"],row["label"];lanes=host["uniform_"+side]
        need(row["api_readback_exact"] is True and len(row["samples"])==2*len(lanes))
        values=[prior.decode(x,18) for x in row["samples"]]
        samples[(side,arm)]=values
        # Source-free control guarantees actual raster read, not API readback.
        need(values[0]==values[1]==expected(0,4,arm))
    for side in STAGES:
        lanes=host["uniform_"+side];a,b,back=(samples[(side,arm)] for arm in ARMS);c=Counter()
        for j,ordinal in enumerate(lanes[1:],1):
            av,bv,rv=(v[j*2:j*2+2] for v in (a,b,back));want_a=expected(ordinal,dims[ordinal],"a");want_b=expected(ordinal,dims[ordinal],"b")
            c["source_lanes"]+=1;c["exact_a"]+=av[0]==av[1]==want_a;c["exact_b"]+=bv[0]==bv[1]==want_b;c["exact_a_rollback"]+=rv[0]==rv[1]==want_a
            c["repeat_exact"]+=all(x[0]==x[1] for x in (av,bv,rv));c["rollback_exact"]+=av==rv
            c["gpu_changed"]+=av[0]!=bv[0]
            c["all_three_expected_exact"]+=av[0]==av[1]==rv[0]==rv[1]==want_a and bv[0]==bv[1]==want_b
        out[side]=dict(c)
    return out

def verify(a,o):
    history();prior.verify(a,o);need(o["status"]=="OBSERVED_SOURCE_SKYBOX_ANDROID_CANDIDATE")
    host=prior.load(a.packet);need(host["run_id"]==a.run_id)
    f=read_tar(a.guest/"baseline.tar");need(set(f)=={"receipt.json"})
    r=json.loads(f["receipt.json"]);o["phase"]="uniform_gpu_readback"
    out=measure(r,host)
    o["uniform_probe_stage_counts"]=out;o["uniform_probe_coverage"]=host["uniform_coverage"]
    o["all_diagnostic_scalar_vector_lanes_exact"]=all(x["source_lanes"]==x["all_three_expected_exact"] for x in out.values())
    o.update(status="OBSERVED_SKYBOX_UNIFORM_DIAGNOSTIC_ANDROID",phase="complete",measurement_complete=True,uniform_probe_api_readback_exact=True,
        uniform_probe_control_exact=True,uniform_probe_restore_exact=True,source_program_uniform_delivery_verified=False,
        source_exact_buffer_layout_verified=False,original_numeric_values_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("layout","source","project","transport","packet","guest","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--outcome");a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_UNIFORM_PROBE_RUNTIME "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_SKYBOX_UNIFORM_PROBE","OBSERVED_SKYBOX_UNIFORM_DIAGNOSTIC_ANDROID") else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        return {"items":[{"property":CONTROL,"dimension":4},{"property":"_A","dimension":1},{"property":"_B","dimension":2},{"property":"_C","dimension":3}],"vertex":[0,1,3],"fragment":[0,2,3]}
    def test_shader(self):
        p=self.fixture();v=probe_shader(p,"vertex").decode();f=probe_shader(p,"fragment").decode()
        self.assertIn("o.value=ReadLane();",v);self.assertIn("return i.value;",v);self.assertIn("return ReadLane();",f)
        self.assertIn("float4(_A,0,0,1)",v);self.assertIn("float4(_B,0,1)",f);self.assertIn("float4(_C,1)",v)
        self.assertNotIn("float2 _B;",v)
    def test_expected(self):
        self.assertEqual(struct.unpack("<4f",expected(1,2,"b")[:16]),(1+9/256,1+10/256,0,1))
        self.assertEqual(expected(1,2,"a"),expected(1,2,"a_rollback"))
    def test_gpu_measure(self):
        import base64
        p=self.fixture();dims=[x["dimension"] for x in p["items"]];host=dict(uniform_dimensions=dims,uniform_packet_sha256="abc",uniform_vertex=p["vertex"],uniform_fragment=p["fragment"])
        rows=[]
        for arm in ARMS:
            for side in STAGES:
                rows.append(dict(stage=side,label=arm,api_readback_exact=True,samples=[base64.b64encode(expected(i,dims[i],arm)).decode() for i in p[side] for _ in range(2)]))
        r=dict(uniform_packet_sha256="abc",uniform_items=4,uniform_restore_exact=True,uniform_rows=rows)
        self.assertTrue(all(x["all_three_expected_exact"]==2 for x in measure(r,host).values()))
        rows[0]["samples"][2]=rows[0]["samples"][0]
        self.assertEqual(measure(r,host)["vertex"]["all_three_expected_exact"],1)
if __name__=="__main__":raise SystemExit(main())
