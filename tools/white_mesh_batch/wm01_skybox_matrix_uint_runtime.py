"""Actual Android Vulkan A/B/A probe for exact source-named non-engine
matrix and unsigned integer globals in separate authored shader consumers.
No claim about original game values, source shader arithmetic or repair.
"""
import argparse,contextlib,json,re,struct,tempfile,unittest
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import wm01_skybox_uniform_probe_runtime as base
from tools.white_mesh_batch import wm01_skybox_matrix_access as audit
from tools.white_mesh_batch import wm01_skybox_stage_tagged_uniforms as tagged
from scripts.t3_spirv_interface_name_drift import read_reflection
from tools.white_mesh_batch.wm01_android_layer_canary import read_tar
need=base.need
MC="_Wm01MatrixControl";UC="_Wm01UintControl";LANE="_Wm01MatrixLane"
SIDES=base.STAGES;ARMS=base.ARMS

def history():
    r=json.loads(Path("clients/WHITE_MESH/actual-47652383473.json").read_text());q=r["observation"]
    need(r["run_id"]==47652383473 and r["job_id"]==146091150735
        and r["head_sha"]=="868294943e9f84e0797b6069f89c647382123f79" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_SKYBOX_MATRIX_ACCESS" and q["prior_stage_tag_results_reproduced"] is True)
    need(len(q["authored_matrix_controls"])==3 and all(x["all16_static_lanes"] for x in q["authored_matrix_controls"]))
    for row in q["source_tables"]["vertex"]:
        need(row["counts"]==dict(matrix_members=9,both_static_coverage_resolved=9,
            static_physical_lane_coverage_equal=2,both_all16_static_lanes=2))
    for row in q["source_tables"]["fragment"]:
        x,=row["unsupported_rows"]
        need(x["source_shape"]["type"]=="uint" and x["metadata_shapes"]==[[1,1,1,False,0]]
             and x["actual_candidate_shapes"]==[x["source_shape"]] and x["counts"]["same_reflected_shape"]==1
             and x["counts"]["static_direct_load_candidate"]==1 and x["admitted"] is False)
    return q

def validate(p):
    m=p["matrices"];u=p["integers"]
    need(len(m)==7 and len(u)==2 and m[0]==MC and u[0]==UC and m[1:]==sorted(m[1:]))
    need(len(set(m+u))==9 and all(re.fullmatch(r"[A-Za-z_]\w*",n,re.ASCII) and n!=LANE for n in m+u))

def probe_shader(p,side):
    validate(p);need(side in SIDES)
    names=p["matrices" if side=="vertex" else "integers"]
    decl=[];branches=[]
    for i,n in enumerate(names):
        decl.append(("float4x4" if side=="vertex" else "uint")+" "+n+";")
        if side=="vertex":
            expr=[n+"["+str(j)+"]" for j in range(4)]+["mul("+n+",float4(1,2,3,4))","mul(float4(1,2,3,4),"+n+")"]
            branches.extend("if("+LANE+"=="+str(i*6+j)+")return "+x+";" for j,x in enumerate(expr))
        else:
            branches.append("if("+LANE+"=="+str(i)+")return float4(float("+n+" & 65535u),float("+n+" >> 16),float("+n+" >> 31),1);")
    vert="V vert(float4 p:POSITION){V o;o.pos=UnityObjectToClipPos(p);o.value="+("ReadLane()" if side=="vertex" else "0")+";return o;}"
    frag="float4 frag(V i):SV_Target{return "+("i.value" if side=="vertex" else "ReadLane()")+";}"
    return ("""Shader "Hidden/WM01/MatrixUint/"""+side+"""" {
Properties { _Wm01MatrixLane ("Diagnostic lane", Int) = 0 }
SubShader { Tags { "RenderType"="Opaque" "Queue"="Geometry" } Pass {
Tags { "LightMode"="ForwardBase" }
Cull Off ZWrite Off ZTest Always
HLSLPROGRAM
#pragma target 4.5
#pragma only_renderers vulkan
#pragma vertex vert
#pragma fragment frag
#include "UnityCG.cginc"
int _Wm01MatrixLane;
"""+"\n".join(decl)+"""
struct V {float4 pos:SV_POSITION; nointerpolation float4 value:TEXCOORD0;};
float4 ReadLane(){
"""+"\n".join(branches)+"""
return float4(-2,-2,-2,-2);
}
"""+vert+"\n"+frag+"""
ENDHLSL
} } Fallback Off
}
""").encode()

def stage(a,o):
    old=history();q={};audit.audit(a,q)
    need(q["source_tables"]==old["source_tables"] and q["authored_matrix_controls"]==old["authored_matrix_controls"])
    src=base.prior.load(a.source/"input.json")
    saved={x["name"] for x in src["colors"]+src["floats"]}
    v=read_reflection(a.source/"compiler-baseline/vert.spv");f=read_reflection(a.source/"compiler-baseline/frag.spv")
    matrices=[n for n,(_,_,m,cls) in tagged.prior.original_inventory(v,saved).items()
              if m["type"]=="mat4" and not m.get("array") and cls!="known_engine_symbol"]
    integers=[n for n,(_,_,m,cls) in tagged.prior.original_inventory(f,saved).items()
              if m["type"]=="uint" and not m.get("array") and cls!="known_engine_symbol"]
    p=dict(run_id=a.run_id,matrices=[MC,*sorted(matrices)],integers=[UC,*integers]);validate(p)
    base.stage(a,o)
    res=a.project/"Assets/Resources";raw=(json.dumps(p,sort_keys=True)+"\n").encode()
    for n,data in (("Wm01MatrixUintInput.json",raw),("Wm01MatrixVertex.shader",probe_shader(p,"vertex")),
                   ("Wm01UintFragment.shader",probe_shader(p,"fragment"))):
        dst=res/n;need(not dst.exists());dst.write_bytes(data);dst.chmod(0o600)
    host=base.prior.load(a.packet);host.update(matrix_uint_packet_sha256=base.prior.sha(raw),
        matrix_count=len(p["matrices"]),uint_count=len(p["integers"]))
    a.packet.write_text(json.dumps(host,sort_keys=True)+"\n")
    o.update(status="PREPARED_SKYBOX_MATRIX_UINT_PROBE",phase="complete",
             matrix_source_names=len(matrices),uint_source_names=len(integers),
             prior_static_audit_reproduced=True)

def expected_matrix(ordinal,lane,arm):
    m=[[(ordinal+1)*32+i*5+j+1+(256 if arm=="b" else 0) for j in range(4)] for i in range(4)]
    v=(1,2,3,4)
    if lane<4:out=m[lane]
    elif lane==4:out=[sum(m[i][j]*v[j] for j in range(4)) for i in range(4)]
    else:out=[sum(v[i]*m[i][j] for i in range(4)) for j in range(4)]
    return struct.pack("<4f",*out)*18

def expected_uint(ordinal,arm):
    x=(0x81230000 if arm=="b" else 0x45670000)+ordinal*101+19
    return struct.pack("<4f",x&65535,x>>16,x>>31,1)*18

def measure(r,host):
    need(host["matrix_count"]==7 and host["uint_count"]==2
         and r["matrix_packet_sha256"]==host["matrix_uint_packet_sha256"] and r["matrix_uint_restore_exact"] is True)
    rows=r["matrix_rows"];need([(x["label"],x["stage"]) for x in rows]==[(arm,s) for arm in ARMS for s in SIDES])
    out={}
    for side in SIDES:
        num=host["matrix_count" if side=="vertex" else "uint_count"];stride=6 if side=="vertex" else 1
        samples={}
        for arm in ARMS:
            x=next(y for y in rows if y["stage"]==side and y["label"]==arm)
            need(x["api_readback_exact"] is True and len(x["samples"])==num*stride*2)
            samples[arm]=[base.prior.decode(v,18) for v in x["samples"]]
        c=Counter()
        for i in range(num):
            per=[]
            for j in range(stride):
                n=(i*stride+j)*2
                a,b,back=(samples[arm][n:n+2] for arm in ARMS)
                ex=lambda arm:expected_matrix(i,j,arm) if side=="vertex" else expected_uint(i,arm)
                exact=a[0]==a[1]==back[0]==back[1]==ex("a") and b[0]==b[1]==ex("b")
                per.append(exact)
                if i==0:
                    c["authored_control_exact_lanes"]+=exact
                    continue
                c["source_lanes"]+=1;c["expected_exact_lanes"]+=exact
                c["repeat_exact_lanes"]+=all(x[0]==x[1] for x in (a,b,back))
                c["rollback_exact_lanes"]+=a==back;c["changed_lanes"]+=a[0]!=b[0]
                if side=="vertex":c["row_read_exact_lanes" if j<4 else "matrix_times_vector_exact_lanes" if j==4 else "vector_times_matrix_exact_lanes"]+=exact
            if i!=0:
                c["source_globals"]+=1;c["all_expected_lanes_exact_globals"]+=all(per)
        c["authored_control_expected_lanes"]=stride
        out[side]=dict(c)
    return out

def verify(a,o):
    history();base.verify(a,o)
    need(o["status"]=="OBSERVED_SKYBOX_UNIFORM_DIAGNOSTIC_ANDROID")
    r=json.loads(read_tar(a.guest/"baseline.tar")["receipt.json"]);host=base.prior.load(a.packet)
    need(host["run_id"]==a.run_id)
    out=measure(r,host)
    o.update(status="OBSERVED_SKYBOX_MATRIX_UINT_ANDROID",phase="complete",measurement_complete=True,
             matrix_uint_counts=out,matrix_uint_api_readback_exact=True,matrix_uint_restore_exact=True,
             authored_matrix_uint_controls_exact=all(x["authored_control_exact_lanes"]==x["authored_control_expected_lanes"] for x in out.values()),
             all_diagnostic_matrix_uint_globals_exact=all(x["source_globals"]==x["all_expected_lanes_exact_globals"] for x in out.values()),
             source_program_matrix_orientation_verified=False,source_program_uniform_delivery_verified=False,
             original_numeric_values_verified=False,source_uint_metadata_calibrated=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("layout","source","project","transport","packet","guest","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id",required=True);p.add_argument("--outcome");a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
           original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_MATRIX_UINT_RUNTIME "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_SKYBOX_MATRIX_UINT_PROBE","OBSERVED_SKYBOX_MATRIX_UINT_ANDROID") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):return dict(matrices=[MC,*["_M"+str(i) for i in range(6)]],integers=[UC,"_U"])
    def test_probe(self):
        p=self.fixture();v=probe_shader(p,"vertex").decode();f=probe_shader(p,"fragment").decode()
        self.assertIn("mul(_M0,float4(1,2,3,4))",v)
        self.assertIn("mul(float4(1,2,3,4),_M0)",v)
        self.assertIn("uint _U;",f);self.assertIn("_U >> 31",f);self.assertNotIn("_U",v)
    def test_asymmetric_expected(self):
        self.assertNotEqual(expected_matrix(1,4,"a"),expected_matrix(1,5,"a"))
        self.assertEqual(struct.unpack("<4f",expected_matrix(0,0,"a")[:16]),(33,34,35,36))
        self.assertEqual(struct.unpack("<4f",expected_uint(0,"b")[:16]),(19,33059,1,1))
    def test_measure(self):
        import base64
        enc=lambda v:base64.b64encode(v).decode()
        host=dict(matrix_count=7,uint_count=2,matrix_uint_packet_sha256="test")
        rows=[]
        for arm in ARMS:
            for s in SIDES:
                raw=[expected_matrix(i,j,arm) for i in range(7) for j in range(6)] if s=="vertex" else [expected_uint(i,arm) for i in range(2)]
                rows.append(dict(label=arm,stage=s,api_readback_exact=True,samples=[enc(x) for x in raw for _ in range(2)]))
        r=dict(matrix_rows=rows,matrix_packet_sha256="test",matrix_uint_restore_exact=True)
        self.assertEqual(measure(r,host)["vertex"]["all_expected_lanes_exact_globals"],6)
        rows[0]["samples"][12]=rows[0]["samples"][0]
        self.assertEqual(measure(r,host)["vertex"]["all_expected_lanes_exact_globals"],5)

if __name__=="__main__":raise SystemExit(main())
