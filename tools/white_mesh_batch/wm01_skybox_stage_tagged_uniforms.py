"""Test stage-tagged constant-buffer binding candidate against same-run
authored controls and source-derived skybox. Aggregate source counts only.
A candidate match and retained direct load are NOT a runtime upload proof.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_uniform_loads as prior
from tools.white_mesh_batch import wm01_skybox_numeric_stage_metadata as stage
from tools.white_mesh_batch import wm01_skybox_combined_numeric_metadata as combined
from tools.white_mesh_batch import wm01_skybox_binding_drift as binding
from tools.white_mesh_batch import wm01_authored_cbuffer_type_oracle as oracle
from scripts.t3_spirv_interface_name_drift import read_reflection

ROOT=prior.ROOT;need=prior.need;SIDES=prior.SIDES
TAGS={"vertex":4,"fragment":8}

def encoded(side,coord):
    s,b=coord
    if side not in TAGS or not(0<=s<256 and 0<=b<65536):return None
    return (TAGS[side]<<24)|(s<<16)|b

def history():
    r=json.loads(Path("clients/WHITE_MESH/actual-47650538856.json").read_text());q=r["observation"]
    need(r["run_id"]==47650538856 and r["job_id"]==146085330914
         and r["head_sha"]=="c10dc8b15fa1d5621c8c5629d45b418d3edf27d6"
         and r["conclusion"]=="success" and q["status"]=="OBSERVED_AUTHORED_CBUFFER_TYPE_ORACLE"
         and q["old_aggregate_reproduced"] is True and q["measurement_complete"] is True)
    coords=set();matrices=0
    for lane in q["lanes"]:
        need(len(lane["tables"])==3)
        for t in lane["tables"]:
            need(t["counts"]["metadata_offset_equals_compiled"]==6 and t["counts"]["unsupported_matrix"]==1
                 and len(t["offset_corroborated_observations"])==2)
            for x in t["offset_corroborated_observations"]:
                coord=(x["set"],x["binding"]);need(encoded(x["stage"],coord)==x["index"]);coords.add((x["stage"],coord))
            m=[x for x in t["rows"] if x["type"]=="mat4"];need(len(m)==1)
            x=m[0];hits=[z for z in t["compiled_direct_members"][x["stage"]]
                if z["offset"]==x["metadata_offset"] and z["type"]=="vec4" and z["array"]==[4] and z["array_stride"]==16]
            need(len(hits)==1);matrices+=1
    need(len(coords)==2 and matrices==12)
    return coords

def reflected_kind(m):
    if m.get("array"):
        if m["type"]=="vec4" and m["array"]==[4] and m.get("array_stride")==16:return "mat4"
        return None
    return m["type"] if m["type"] in ("float","vec2","vec3","vec4","mat4") else None

def candidates(row,bind,blocks,side,typ,mapping):
    group,shape,offset=row
    if typ not in mapping or tuple(shape)!=mapping[typ]:return []
    ix=bind.get(group,set())
    if len(ix)!=1:return []
    out=[]
    for coord,b in blocks.items():
        if encoded(side,coord)!=next(iter(ix)):continue
        members=b["members"].get(offset,[])
        if len(members)==1 and reflected_kind(members[0])==typ:
            out.append((coord,offset))
    return out

def control(table,nested,bind,blocks,reads,mapping):
    c=Counter();seen=Counter();used=Counter();coordset=set()
    if nested:return dict(counts={"nested":nested},exact=False),coordset
    for name,(side,typ) in combined.CONTROL.items():
        sides=SIDES if side=="shared" else (side,)
        rows=table.get(name,[])
        c["metadata_multiplicity_exact"]+=len(rows)==len(sides)
        for s in sides:
            c["expected"]+=1
            hits=[(i,h) for i,row in enumerate(rows) for h in candidates(row,bind,blocks[s],s,typ,mapping)]
            if len(hits)!=1:
                c["missing" if not hits else "ambiguous"]+=1;continue
            i,h=hits[0];seen[(name,i)]+=1;used[(s,h)]+=1
            c["unique_member"]+=1;c["static_direct_load"]+=h in reads[s]
            c["matrix_candidate"]+=typ=="mat4";coordset.add((s,h[0]))
    exact=(c["expected"]==7 and c["metadata_multiplicity_exact"]==len(combined.CONTROL)
           and c["unique_member"]==c["static_direct_load"]==7 and c["matrix_candidate"]==1
           and all(v==1 for v in seen.values()) and all(v==1 for v in used.values()))
    return dict(counts=dict(c),exact=exact),coordset

def compare(ref,side,table,nested,bind,blocks,reads,oldreads,saved,mapping,admitted):
    out=defaultdict(Counter);pending=[]
    for name,(coord,off,m,cls) in prior.original_inventory(ref,saved).items():
        c=out[cls];c["original_named_rows"]+=1;c["original_direct_load"]+=(coord,off) in oldreads
        typ=m["type"]
        if m.get("array") or typ not in mapping:
            c["unsupported_source_shape"]+=1;continue
        if not admitted or nested:
            c["calibration_or_nested_unresolved"]+=1;continue
        rows=table.get(name,[])
        hits=[h for row in rows for h in candidates(row,bind,blocks,side,typ,mapping)]
        if len(hits)!=1:
            c["missing_candidate" if not hits else "ambiguous_candidate"]+=1;continue
        pending.append((cls,typ,hits[0],(coord,off)))
    used=Counter(h for _,_,h,_ in pending)
    for cls,typ,h,old in pending:
        c=out[cls]
        if used[h]!=1:
            c["member_collision"]+=1;continue
        c["unique_stage_tagged_member_candidate"]+=1
        c["matrix_representation_candidate"]+=typ=="mat4"
        c["actual_direct_load"]+=h in reads
        c["both_direct_load"]+=h in reads and old in oldreads
    return {k:dict(v) for k,v in sorted(out.items())}

def verify(a,o):
    historic=history();old=prior.history()
    proof={};stage.verify(a,proof)
    need(proof["stage_comparisons"]==old["stage_comparisons"] and proof["stage_calibration"]==old["stage_calibration"])
    controls=combined.tables_for("binding_control");cal,mapping=stage.calibrate(controls)
    need(cal==old["stage_calibration"] and len(mapping)==5)
    o["phase"]="same_run_stage_tag_control"
    paths={s:binding.stage_binary(ROOT/"audit-binding_control",m) for s,m in zip(SIDES,(0,4))}
    blocks={s:prior.reflected_blocks(read_reflection(p)) for s,p in paths.items()}
    reads={s:prior.loads(prior.disassemble(p))[0] for s,p in paths.items()}
    ctr=[];coords=set()
    for (t,n),b in zip(controls["vertex"],prior.binding_tables("binding_control"),strict=True):
        q,cs=control(t,n,b,blocks,reads,mapping);ctr.append(q);coords|=cs
    need(len(ctr)==3)
    admitted=all(x["exact"] for x in ctr)
    o.update(authored_control_tables=ctr,same_run_candidate_calibration_exact=admitted,
             authored_distinct_stage_coordinates=len(coords),
             authored_new_stage_coordinates=len(coords-historic))
    o["phase"]="source_stage_tag_candidate"
    src=combined.tables_for("raw_default");binds=prior.binding_tables("raw_default")
    need(len(src["vertex"])==len(binds)==3)
    p=binding.native.load(ROOT/"input.json");saved={x["name"] for x in p["colors"]+p["floats"]};need(len(saved)==26)
    o["source_candidate_counts"]={}
    for s,model,suffix in zip(SIDES,(0,4),("vert","frag")):
        orig=ROOT/"compiler-baseline"/(suffix+".spv");live=binding.stage_binary(ROOT/"audit-raw_default",model)
        ref=read_reflection(orig);blocks=prior.reflected_blocks(read_reflection(live))
        oldreads=prior.loads(prior.disassemble(orig))[0];reads=prior.loads(prior.disassemble(live))[0]
        o["source_candidate_counts"][s]=[compare(ref,s,t,n,b,blocks,reads,oldreads,saved,mapping,admitted)
                                         for (t,n),b in zip(src["vertex"],binds,strict=True)]
    o.update(status="OBSERVED_SKYBOX_STAGE_TAGGED_UNIFORMS",phase="complete",measurement_complete=True,
             general_encoding_proven=False,matrix_orientation_verified=False,actual_uniform_delivery_verified=False,
             original_numeric_values_verified=False,exact_source_buffer_layout_verified=False)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--layout",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
           original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_SKYBOX_STAGE_TAGGED_UNIFORMS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_STAGE_TAGGED_UNIFORMS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_stage_encoding(self):
        self.assertEqual(encoded("vertex",(1,1)),0x04010001)
        self.assertEqual(encoded("fragment",(1,0)),0x08010000)
        self.assertIsNone(encoded("shared",(1,0)))
        self.assertIsNone(encoded("vertex",(256,0)))
    def test_matrix_lowering(self):
        self.assertEqual(reflected_kind({"type":"vec4","array":[4],"array_stride":16}),"mat4")
        self.assertIsNone(reflected_kind({"type":"vec4","array":[4],"array_stride":32}))
        self.assertIsNone(reflected_kind({"type":"vec4","array":[3],"array_stride":16}))
    def test_exact_stage_offset_shape(self):
        shape=(0,1,1,False,0);m={"float":shape};row=("B",shape,8)
        b={(1,1):{"members":{8:[{"type":"float"}]}}}
        self.assertEqual(candidates(row,{"B":{0x04010001}},b,"vertex","float",m),[((1,1),8)])
        self.assertFalse(candidates(row,{"B":{0x08010001}},b,"vertex","float",m))
        self.assertFalse(candidates(row,{"B":{0x04010001,0x04010002}},b,"vertex","float",m))
        self.assertFalse(candidates(("B",shape,0),{"B":{0x04010001}},b,"vertex","float",m))

if __name__=="__main__":raise SystemExit(main())
