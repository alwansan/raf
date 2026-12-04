"""Private original material/Texture2DArray pointer joins and isolated probes.

Keep exact names and identities private. The probe shader uses the source
property name but authored sample math, not the original shader program.
No original texture payload or runtime material parity is asserted.
"""
import hashlib,json,re,unittest
from collections import defaultdict
from pathlib import Path
from tools.gt_full_b46_native_arrays import direct_source_array_recovery as direct
from tools.gt_full_b46_native_arrays import candidate_packet_gate as gate
need=gate.need
IDENT=re.compile(r"[A-Za-z_]\w*\Z",re.ASCII)
SLICE="gt_private_array_probe_slice"
def probe(name,index):
    need(type(name) is str and IDENT.fullmatch(name) and name!=SLICE and type(index) is int and 0<=index<28,"source_property_probe_name")
    return """Shader "Hidden/GT/PrivateArrayProbe/%02d" {
    Properties { %s ("Array", 2DArray) = "" {} %s ("Slice", Float) = 0 }
    SubShader { Cull Off ZWrite Off ZTest Always
        Pass {
            HLSLPROGRAM
            #pragma target 5.0
            #pragma require 2darray
            #pragma only_renderers vulkan
            #pragma use_dxc vulkan
            #pragma vertex gt_vs_main
            #pragma fragment gt_fs_main
            #include "UnityCG.cginc"
            Texture2DArray<float4> %s;
            SamplerState sampler%s;
            float %s;
            float4 gt_vs_main(appdata_img v) : SV_POSITION { return UnityObjectToClipPos(v.vertex); }
            float4 gt_fs_main() : SV_Target {
                return %s.SampleLevel(sampler%s,float3(0.5,0.5,%s),0);
            }
            ENDHLSL
        }
    }
    Fallback Off
}
"""%(index,name,SLICE,name,name,SLICE,name,name,SLICE)
def material_plan(source,known,cohort,project,private,shader_plan):
    index,materials,objects,arrays=direct.scan_owners(source,known)
    counts,edges=direct.partition(index,materials);groups,states=direct.shader_scope(index,edges)
    need(objects==1209137 and len(materials)==1556 and sum(counts.values())==10246 and arrays==9 and len(edges)==28 and not states and set(groups)==set(cohort),"source_edge_scope")
    shaders={key:i for i,key in enumerate(sorted(cohort))}
    array_ids={key:i for i,key in enumerate(sorted({e[2] for e in edges}))}
    grouped=defaultdict(list)
    for material,name,array,shader in sorted(edges):
        need(shader in shaders and array in array_ids and direct.property_state(cohort[shader][0],name)=="exact_2darray","exact_source_edge_property")
        need(IDENT.fullmatch(name) and name!=SLICE,"exact_source_property_identifier")
        grouped[material].append((name,array,shader))
    need(len(grouped)==24 and len(array_ids)==9,"material_array_population")
    out=[];probe_names=sorted({e[1] for e in edges});probe_ids={name:i for i,name in enumerate(probe_names)}
    assets=project/"Assets"/"GTPrivateArrayProbes";assets.mkdir(mode=0o700)
    probes=[]
    for name,i in probe_ids.items():
        raw=probe(name,i).encode("utf8");path=assets/("%02d.shader"%i);path.write_bytes(raw)
        probes.append(dict(asset="Assets/GTPrivateArrayProbes/"+path.name,sha256=hashlib.sha256(raw).hexdigest()))
    n=0
    for k,vals in sorted(grouped.items()):
        need(len({v[2] for v in vals})==1 and len({v[0] for v in vals})==len(vals),"material_slot_uniqueness")
        si=shaders[vals[0][2]];slots=[]
        for name,array,_ in vals:
            slots.append(dict(edge=n,propertyName=name,arrayIndex=array_ids[array],probeIndex=probe_ids[name]));n+=1
        out.append(dict(shaderIndex=si,slots=slots))
    need(n==28 and sum(x["consumers"] for x in shader_plan)==28 and all(sum(len(x["slots"]) for x in out if x["shaderIndex"]==i)==item["consumers"] for i,item in enumerate(shader_plan)),"weighted_edge_scope")
    plan=dict(schema=1,shaders=[dict(asset=x["asset"],sha256=x["sha256"]) for x in shader_plan],probes=probes,materials=out,arrayCount=9,edgeCount=28)
    (private/"material-plan.json").write_text(json.dumps(plan),encoding="utf8")
    return len(probes)
class Controls(unittest.TestCase):
    def test_property(self):
        q=probe("_Example",0);self.assertIn("Texture2DArray<float4> _Example;",q);self.assertIn("sampler_Example",q);self.assertIn("_Example.SampleLevel",q)
    def test_reject_bad(self):
        for n in ("bad name","x;","gt_private_array_probe_slice"):
            with self.assertRaises(ValueError):probe(n,0)
    def test_index(self):
        with self.assertRaises(ValueError):probe("_A",28)
