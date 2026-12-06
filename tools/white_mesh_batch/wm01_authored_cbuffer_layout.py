"""Source-free Unity Vulkan constant-buffer layout calibration.

Four deterministic authored shaders, no original assets, with stage-exclusive
known types, explicit offsets and register variants. Observe metadata and
independently compiled SPIR-V offsets/loads. A candidate tag learned on one
authored lane must match held-out lanes; no original runtime claims.
"""
import argparse, contextlib, json, tempfile, unittest
from collections import Counter, defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_uniform_loads as prior
from tools.white_mesh_batch import wm01_skybox_black_inputs as black
from tools.white_mesh_batch import wm01_skybox_binding_drift as binding
from scripts.t3_spirv_interface_name_drift import read_reflection
from scripts.a12_shader_parameter_decode import parse_parameter_blob
from scripts.b25_foam_cb_namebridge import original_name_registry
from scripts.w1_recover_depth_passes import stage_variants

ROOT=prior.ROOT
need=prior.need
LABELS=("raw_default","binding_control","shared_control","samplerless_control")
# Stage/type/name, explicit HLSL packoffset expressed in bytes.
FIELDS=(("vertex","float","WmCalVScalar",0),
        ("vertex","vec2","WmCalVPair",16),
        ("vertex","vec4","WmCalVFour",32),
        ("vertex","mat4","WmCalVMatrix",64),
        ("fragment","float","WmCalFScalar",0),
        ("fragment","vec3","WmCalFTriple",16),
        ("fragment","vec4","WmCalFFour",48))
HLSL={"float":"float","vec2":"float2","vec3":"float3","vec4":"float4","mat4":"float4x4"}
# Different explicit registers and explicit offset layouts; last lane leaves
# registers implicit. All offsets are authored, never fitted to reflection.
REGISTERS=((2,5),(3,7),(1,4),(None,None))
SHIFT=(0,16,32,0)
def history():
    r=json.loads(Path("clients/WHITE_MESH/actual-47648810971.json").read_text())
    q=r["observation"]
    need(r["run_id"]==47648810971 and r["head_sha"]=="2cf3bc7275f0608bf3d3ea3bdf267f8f60b90443"
         and r["conclusion"]=="success" and q["status"]=="OBSERVED_SKYBOX_UNIFORM_BLOCK_LAYOUT"
         and q["authored_structural_calibration_exact"] is False)
    need(len(q["authored_group_rows"])==3 and all(
        x["expected"]==7 and x["unique_stage_load_matches"]==4
        and x["counts"]["binding_unique"]==2
        and x["counts"]["individual_rows_with_shape_offset_candidate"]==6
        for x in q["authored_group_rows"]))

def spec(i):
    need(type(i) is int and 0<=i<len(LABELS))
    return {name:(side,typ,off+SHIFT[i]) for side,typ,name,off in FIELDS}

def shader(i):
    rows=spec(i);props="" if i==0 else "Properties {\n"+"\n".join(
        f'_WmCalUnused{j} ("Unused", Float) = 0' for j in range(27))+"\n}\n"
    declarations=[]
    for j,side in enumerate(prior.SIDES):
        register=REGISTERS[i][j]
        suffix="" if register is None else f" : register(b{register})"
        body="\n".join(f"{HLSL[t]} {name} : packoffset(c{off//16});"
                      for name,(s,t,off) in rows.items() if s==side)
        declarations.append("cbuffer WmCal"+("Vertex" if j==0 else "Fragment")+suffix+" {\n"+body+"\n};")
    return ("Shader \"Hidden/WM01/AuthoredCBuffer/"+LABELS[i]+"\" {\n"+props+
        "SubShader { Pass { HLSLPROGRAM\n#pragma target 5.0\n#pragma only_renderers vulkan\n#pragma vertex vert\n#pragma fragment frag\n"+
        "\n".join(declarations)+
        "\nfloat4 vert(float4 p:POSITION):SV_POSITION { return mul(WmCalVMatrix,p)+WmCalVFour+float4(WmCalVPair,WmCalVScalar,0); }\n"+
        "float4 frag():SV_Target { return WmCalFFour+float4(WmCalFTriple,WmCalFScalar); }\nENDHLSL\n} } }\n").encode()

def stage(a,o):
    history();need(ROOT.is_dir() and not (ROOT/"input.json").exists())
    packet=dict(run_id=a.run_id,shader_sha256=prior.binding.native.sha(shader(0)),
        colors=[dict(name=f"_WmCalSavedColor{i}",value=[0.0,0.0,0.0,1.0]) for i in range(6)],
        floats=[dict(name=f"_WmCalSavedFloat{i}",value=float(i)) for i in range(20)],variants=[])
    for i,label in enumerate(LABELS):
        raw=shader(i);(ROOT/(label+".shader")).write_bytes(raw)
        packet["variants"].append(dict(label=label,compiler="default",sha256=binding.native.sha(raw),
            shader_name="Hidden/WM01/AuthoredCBuffer/"+label,property_count=0 if i==0 else 27,
            admitted=True,control=i!=0))
    (ROOT/"input.json").write_text(json.dumps(packet,sort_keys=True)+"\n")
    o.update(status="PREPARED_AUTHORED_CBUFFER_LAYOUT",phase="complete",authored_lanes=4,
        authored_rows=28,original_source_accessed=False)

def binding_tables(p,entries):
    names=original_name_registry(p["m_NameIndices"]);out={}
    for side,field in (("vertex","progVertex"),("fragment","progFragment")):
        prog=p[field];tables=[]
        for bucket,ordinal,_ in stage_variants(prog):
            b=defaultdict(set)
            for x in prog["m_CommonParameters"]["m_ConstantBufferBindings"]:
                b[names[x["m_NameIndex"]]].add(x["m_Index"])
            ix=prog["m_ParameterBlobIndices"][bucket][ordinal];need(type(ix) is int and 0<=ix<len(entries))
            d={};parse_parameter_blob(entries[ix][1],private_layout=d)
            for x in d["resources"]:
                if x["kind"]==1:b[x["name"]].add(x["index"])
            need(all(type(n) is str and all(type(v) is int and 0<=v<2**32 for v in vs) for n,vs in b.items()))
            tables.append(dict(b))
        out[side]=tables
    return out

def row_candidates(blocks,typ,offset,reads):
    return {(coord,offset) for coord,b in blocks.items()
            if len(b["members"].get(offset,[]))==1
            and b["members"][offset][0]["type"]==typ
            and not b["members"][offset][0].get("array") and (coord,offset) in reads}

def inspect_table(table,binds,refs,reads,expected,table_side):
    """Exact authored name identifies metadata. Independent expected offset
    and SPIR-V type/retained load identify reflected candidate; both required."""
    c=Counter();obs=[];shape_rows=defaultdict(set);group_rows=defaultdict(list)
    sides=set(prior.SIDES) if table_side=="combined" else {table_side}
    c["expected"]=sum(s in sides for s,_,_ in expected.values())
    for n,(s,t,off) in expected.items():
        if s not in sides:continue
        rows=table.get(n,[])
        if len(rows)!=1:
            c["metadata_missing_or_duplicate"]+=1;continue
        group,shape,actualoff=rows[0];shape=tuple(shape);shape_rows[t].add(shape)
        c["metadata_unique"]+=1;c["metadata_offset_exact"]+=actualoff==off
        blocks=prior.reflected_blocks(refs[s])
        oracle=row_candidates(blocks,t,off,reads[s]);actual=row_candidates(blocks,t,actualoff,reads[s])
        c["authored_reflection_candidate_unique"]+=len(oracle)==1
        c["metadata_offset_candidate_unique"]+=len(actual)==1
        # Report exact shape tuple only from synthetic author names.
        group_rows[group].append((s,oracle,actual,actualoff==off))
    for group,rows in group_rows.items():
        c["groups"]+=1
        indices=binds.get(group,set())
        c["binding_unique"]+=len(indices)==1
        if len({x[0] for x in rows})!=1:
            c["mixed_group"]+=1;continue
        oracle=set.intersection(*[{coord for coord,off in x[1]} for x in rows])
        actual=set.intersection(*[{coord for coord,off in x[2]} for x in rows])
        c["full_authored_offset_group_unique"]+=len(oracle)==1
        c["full_metadata_offset_group_unique"]+=len(actual)==1
        if len(oracle)==1 and oracle==actual and all(x[3] for x in rows) and len(indices)==1:
            coord=next(iter(oracle));ix=next(iter(indices))
            obs.append((ix,coord));c["binding_oracle_observations"]+=1
    return dict(counts=dict(c),numeric_shape_rows={k:[list(s) for s in sorted(v)] for k,v in sorted(shape_rows.items())},
        authored_binding_observations=[dict(index=ix,set=coord[0],binding=coord[1]) for ix,coord in obs]),obs

def tagged_candidates(observations):
    # Predeclared tag/high-bits family; calibrate on training lane only.
    if not observations:return []
    out=[]
    for width in (8,16,24):
        lowmask=(1<<width)-1
        tags={ix>>width for ix,(s,b) in observations}
        if len(tags)==1 and all(s==0 and b<=lowmask and ix&lowmask==b for ix,(s,b) in observations):
            out.append((width,next(iter(tags))))
    return out

def tag_matches(candidate,observations):
    width,tag=candidate;mask=(1<<width)-1
    return bool(observations) and all(s==0 and b<=mask and ix==((tag<<width)|b)
                                    for ix,(s,b) in observations)

def verify(a,o):
    import UnityPy
    history()
    p=binding.native.load(ROOT/"input.json");r=binding.native.load(ROOT/"compiler-receipt.json")
    need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==binding.native.sha((ROOT/"input.json").read_bytes())
         and r["unity_version"]=="2021.3.45f2" and r["private_guard"] is True and r["vulkan_only"] is True
         and r["complete"] is True and (ROOT/"editor-exit-code").read_text().strip()=="0")
    need((ROOT/"editor-output-private").read_text().strip()==a.run_id and len(r["rows"])==4)
    o["phase"]="authored_compiled_layout";o["lanes"]=[];allobs=[]
    for i,(x,v) in enumerate(zip(p["variants"],r["rows"],strict=True)):
        label=LABELS[i];need(x["label"]==v["label"]==label and shader(i)==(ROOT/(label+".shader")).read_bytes()
                            and x["sha256"]==binding.native.sha(shader(i)))
        row=dict(label=label,built=v["built"],shader_errors=v["shader_errors"],measurement_complete=False)
        o["lanes"].append(row);allobs.append([])
        if not v["built"] or v["shader_errors"]!=0:continue
        data=(ROOT/label/"wm01-skybox").read_bytes()
        need(0<len(data)<=16*1024**2 and binding.native.sha(data)==v["bundle_sha256"])
        env=UnityPy.load(data);sh=[x for x in env.objects if x.type.name=="Shader"];need(len(sh)==1)
        tree=sh[0].read_typetree();parsed=tree["m_ParsedForm"]
        need(parsed["m_Name"]==x["shader_name"] and len(parsed["m_PropInfo"]["m_Props"])==x["property_count"]
             and list(tree["platforms"])==[18] and len(parsed["m_SubShaders"])==1 and len(parsed["m_SubShaders"][0]["m_Passes"])==1)
        sp=parsed["m_SubShaders"][0]["m_Passes"][0]
        (platform,segments),=list(binding.native.pair.prior.decoded_platforms(tree));need(platform==18)
        entries=binding.native.pair.prior.records(segments)
        tmp=ROOT/("authored-layout-"+label);tmp.mkdir(mode=0o700)
        modules=binding.native.sample.pass_modules(sp,entries,a.decoder,tmp)
        need(len(modules["0"])==len(modules["4"])==1)
        paths={s:binding.stage_binary(tmp,m) for s,m in zip(prior.SIDES,(0,4))}
        refs={s:read_reflection(f) for s,f in paths.items()}
        reads={s:prior.loads(prior.disassemble(f))[0] for s,f in paths.items()}
        tables=black.metadata_inventory(sp,entries);binds=binding_tables(sp,entries)
        row["table_counts"]={s:len(tables[s]) for s in prior.SIDES}
        row["table_rows"]=[]
        for s in prior.SIDES:
            ts=tables[s];bs=binds[s];need(len(ts)==len(bs))
            side="combined" if s=="vertex" and not tables["fragment"] else s
            for (table,nested),b in zip(ts,bs,strict=True):
                if nested:
                    row["table_rows"].append(dict(nested_unsupported=nested));continue
                q,obs=inspect_table(table,b,refs,reads,spec(i),side)
                row["table_rows"].append(q);allobs[i].extend(obs)
        row["measurement_complete"]=bool(row["table_rows"])
    o["phase"]="held_out_encoding"
    train=allobs[0];held=[x for lane in allobs[1:] for x in lane]
    complete=all(row["measurement_complete"] for row in o["lanes"]) and all(allobs)
    # Require at least two distinct compiled bindings before a general tag
    # hypothesis can even be considered. All held-out lanes must contribute.
    candidates=tagged_candidates(train)
    o["training_observations"]=len(train);o["held_out_observations"]=len(held)
    o["training_tag_candidates"]=[list(x) for x in candidates]
    o["held_out_tag_candidates"]=[list(x) for x in candidates if complete and len({c for _,c in train+held})>=2 and tag_matches(x,held)]
    o["authored_measurement_complete"]=all(row["measurement_complete"] for row in o["lanes"])
    o.update(status="OBSERVED_AUTHORED_CBUFFER_LAYOUT",phase="complete",measurement_complete=True,
             original_source_accessed=False,source_binding_calibrated=False,actual_uniform_delivery_verified=False)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("stage","verify"));p.add_argument("--run-id",required=True)
    p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_source_accessed=False,game_runtime=False,
           physical_phone=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            (stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_AUTHORED_CBUFFER_LAYOUT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_AUTHORED_CBUFFER_LAYOUT","OBSERVED_AUTHORED_CBUFFER_LAYOUT") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_shader_spec(self):
        for i in range(4):
            s=shader(i).decode()
            for n,(_,t,off) in spec(i).items():
                self.assertEqual(s.count(HLSL[t]+" "+n+" : packoffset(c"+str(off//16)+");"),1)
            self.assertEqual(s.count("register(b"),0 if i==3 else 2)
            self.assertEqual(s.count('("Unused", Float)'),0 if i==0 else 27)
    def test_independent_reflection_candidate(self):
        b={(0,3):{"members":{16:[{"type":"vec2"}]}},(0,5):{"members":{16:[{"type":"vec2"}]}}}
        self.assertEqual(row_candidates(b,"vec2",16,{((0,3),16):1}),{((0,3),16)})
        self.assertFalse(row_candidates(b,"vec3",16,{((0,3),16):1}))
    def test_training_tag_heldout(self):
        a=[(0x04000002,(0,2)),(0x04000005,(0,5))]
        f=tagged_candidates(a)
        self.assertIn((24,4),f);self.assertTrue(tag_matches((24,4),[(0x04000007,(0,7))]))
        self.assertFalse(tag_matches((24,4),[(0x08000007,(0,7))]))
        self.assertFalse(tagged_candidates([(1,(1,1))]))
    def test_reject_wrong_metadata_offset(self):
        ref={"ubos":[{"set":0,"binding":2,"name":"B","type":"T"}],"types":{"T":{"members":[{"type":"float","offset":0}]}}}
        q,obs=inspect_table({"v":[("B",(0,1,1,False,0),16)]},{"B":{2}},{"vertex":ref,"fragment":{}},
            {"vertex":{((0,2),0):1},"fragment":{}},{"v":("vertex","float",0)},"vertex")
        self.assertFalse(obs);self.assertEqual(q["counts"]["metadata_offset_exact"],0)
        self.assertEqual(q["counts"]["authored_reflection_candidate_unique"],1)

if __name__=="__main__":raise SystemExit(main())
