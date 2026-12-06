"""Calibrate combined Unity Vulkan numeric metadata with shared member
multiplicity and independently corroborate stage attribution by exclusive
name anchors. A block name alone is not a unique block identity; mixed or
ambiguous blocks remain unresolved. No runtime upload or repair claim.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_combined_numeric_metadata as prior
from tools.white_mesh_batch import wm01_skybox_black_inputs as black
from tools.white_mesh_batch import wm01_skybox_binding_drift as binding
from scripts.t3_spirv_interface_name_drift import read_reflection

ROOT=prior.ROOT;need=prior.need
def history():
    prior.history()
    r=binding.native.load(Path("clients/WHITE_MESH/actual-47645114191.json"));q=r["observation"]
    need(r["run_id"]==47645114191 and r["job_id"]==146068141853 and r["head_sha"]=="0feeab45df60810f78479b1cceae0e504b48c033" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_SKYBOX_COMBINED_NUMERIC_METADATA" and q["source_vertex_tables"]==3 and q["source_fragment_tables"]==0)
    c=q["authored_calibration"]
    need(c["combined_calibrated"] is False and c["vertex_tables"]==3 and c["fragment_tables"]==0)
    need(all(x["counts"]=={"fragment_expected":3,"fragment_unique":3,"shared_ambiguous":1,"shared_expected":1,"vertex_expected":2,"vertex_unique":2} and x["metadata_numeric_rows"]==7 for x in c["rows"]))
    return q

def stage_anchors(table,ownership):
    # Exact declared stage-exclusive name with unique metadata occurrence
    # can label its block-name group. Shared names supply no anchor. Multiple
    # stages or no anchor => unresolved, even if offsets appear convenient.
    groups=defaultdict(set);all_blocks={b for rows in table.values() for b,_,_ in rows}
    for name,rows in table.items():
        sides=ownership.get(name,set())
        if len(sides)==len(rows)==1:
            groups[rows[0][0]].update(sides)
    return {b:next(iter(groups[b])) if len(groups[b])==1 else "mixed" if groups[b] else "unanchored" for b in all_blocks}

def calibrate(tables):
    q=dict(vertex_tables=len(tables["vertex"]),fragment_tables=len(tables["fragment"]),rows=[],multiplicity_calibrated=False,stage_anchor_calibrated=False)
    ownership={n:({"vertex","fragment"} if stage=="shared" else {stage}) for n,(stage,typ) in prior.CONTROL.items()}
    maps=[]
    for table,nested in tables["vertex"]:
        c=Counter();m={};anchors=stage_anchors(table,ownership);shared_exact=True;anchor_ok=True
        for name,(side,typ) in prior.CONTROL.items():
            rows=table.get(name,[]);expected=2 if side=="shared" else 1
            c[side+"_expected"]+=expected;c[side+"_observed"]+=len(rows)
            if len(rows)!=expected:
                c[side+"_multiplicity_mismatch"]+=1;shared_exact=False;continue
            shapes={tuple(shape) for block,shape,offset in rows}
            c[side+"_shape_consistent"]+=len(shapes)==1
            if len(shapes)!=1:shared_exact=False;continue
            shape=next(iter(shapes))
            if typ in m and m[typ]!=shape:shared_exact=False
            m[typ]=shape
            got=[anchors[block] for block,_,_ in rows]
            wanted=["fragment","vertex"] if side=="shared" else [side]
            ok=sorted(got)==wanted
            c[side+"_anchor_match"]+=ok;anchor_ok&=ok
            if side=="shared":
                c["shared_distinct_block_names"]=len({x[0] for x in rows})
                c["shared_distinct_offsets"]=len({x[2] for x in rows})
                c["shared_distinct_complete_rows"]=len({(b,tuple(s),off) for b,s,off in rows})
        ok=shared_exact and len(m)==5 and len(set(m.values()))==5
        q["rows"].append(dict(counts=dict(c),metadata_numeric_rows=sum(map(len,table.values())),metadata_nested_rows=nested,
            block_anchor_classes=dict(Counter(anchors.values())),multiplicity_and_shapes_exact=ok,stage_anchors_exact=anchor_ok))
        maps.append(m if ok else {})
    q["multiplicity_calibrated"]=bool(maps) and not tables["fragment"] and all(m and m==maps[0] for m in maps)
    q["stage_anchor_calibrated"]=q["multiplicity_calibrated"] and all(x["stage_anchors_exact"] for x in q["rows"])
    mapping=maps[0] if q["multiplicity_calibrated"] else {}
    q["calibrated_shapes"]=len(mapping)
    return q,mapping

def owner_inventory(refs,saved):
    ownership=defaultdict(set)
    for side,ref in refs.items():
        inv,_=black.member_inventory(ref)
        for name in inv:
            if black.classification(name,saved)!="generated_padding":ownership[name].add(side)
    return ownership

def compare_stage(ref,side,table,saved,mapping,ownership,stage_calibrated):
    inv,nested=black.member_inventory(ref);target,tn=table
    anchors=stage_anchors(target,ownership)
    groups={}
    for name,rows in inv.items():
        cls=black.classification(name,saved)
        if cls=="generated_padding":continue
        c=groups.setdefault(cls,Counter());c["source_named_rows"]+=len(rows)
        found=target.get(name,[])
        if len(rows)!=1:c["source_ambiguous_rows"]+=len(rows);continue
        if not found:c["absent_rows"]+=1;continue
        x=rows[0]
        if len(found)==1:
            picked=found[0];c["unique_name_match"]+=1
            c["unique_stage_anchor_match"]+=anchors[picked[0]]==side
        else:
            c["duplicate_name_rows"]+=1
            # Repeated rows can be assigned only under positive same-run
            # authored stage-anchor calibration and one exclusive anchor per
            # stage; never choose by first occurrence or offset similarity.
            candidates=[row for row in found if anchors[row[0]]==side]
            if not(stage_calibrated and ownership[name]=={"vertex","fragment"} and len(found)==2 and sorted(anchors[row[0]] for row in found)==["fragment","vertex"] and len(candidates)==1):
                c["duplicate_stage_unresolved"]+=1
                if not x["array"] and x["type"] in mapping:
                    c["duplicate_all_shapes_exact"]+=all(tuple(shape)==mapping[x["type"]] for _,shape,_ in found)
                continue
            picked=candidates[0];c["duplicate_stage_resolved"]+=1
        block,shape,offset=picked
        c["offset_exact"]+=offset==x["offset"];c["block_name_exact"]+=block==x["block"]
        if x["array"] or x["type"] not in mapping:c["shape_unproved"]+=1
        else:
            c["calibrated_shape_compared"]+=1
            c["calibrated_shape_exact"]+=tuple(shape)==mapping[x["type"]]
            c["calibrated_shape_mismatch"]+=tuple(shape)!=mapping[x["type"]]
    return dict(groups={k:dict(v) for k,v in groups.items()},metadata_block_anchor_classes=dict(Counter(anchors.values())),
        source_nested_rows_unproved=nested,metadata_nested_rows_unproved=tn)

def verify(a,o):
    old=history();layout=binding.native.load(a.layout)
    need(layout["status"]=="OBSERVED_SKYBOX_CALIBRATED_BINDING_DRIFT" and layout["all_named_image_graphs_exact"] is True and layout["varying_semantics"]["same_cross_stage_identity_map"] is True)
    p=binding.native.load(ROOT/"input.json");need(p["run_id"]==a.run_id and prior.numeric_control(p["varying_schema"])==(ROOT/"binding_control.shader").read_bytes())
    controls=prior.tables_for("binding_control")
    q,_=prior.calibrate(controls);need(q==old["authored_calibration"])
    o["phase"]="shared_numeric_calibration";cal,mapping=calibrate(controls);o["stage_calibration"]=cal
    source=prior.tables_for("raw_default");saved={x["name"] for x in p["colors"]+p["floats"]};need(len(saved)==26)
    refs={side:read_reflection(ROOT/"compiler-baseline"/(suf+".spv")) for side,suf in (("vertex","vert"),("fragment","frag"))}
    need({side:[prior.compare(ref,t,saved,{}) for t in source["vertex"]] for side,ref in refs.items()}==old["combined_source_table_comparisons"])
    ownership=owner_inventory(refs,saved)
    o["original_unique_name_stage_counts"]=dict(Counter("shared" if len(x)==2 else next(iter(x)) for x in ownership.values()))
    o["phase"]="stage_metadata_comparison"
    o["stage_comparisons"]={side:[compare_stage(ref,side,t,saved,mapping,ownership,cal["stage_anchor_calibrated"]) for t in source["vertex"]] for side,ref in refs.items()}
    o.update(status="OBSERVED_SKYBOX_NUMERIC_STAGE_METADATA",phase="complete",measurement_complete=True,actual_numeric_values_verified=False,
        actual_uniform_delivery_verified=False,source_stage_assignment_is_diagnostic=True,matrix_stride_orientation_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--layout",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=binding.prev.safe_error(e),failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SKYBOX_NUMERIC_STAGE_METADATA "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_NUMERIC_STAGE_METADATA" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self,mixed=False):
        shapes={"float":(0,1,1,False,0),"vec2":(0,1,2,False,0),"vec3":(0,1,3,False,0),"vec4":(0,1,4,False,0),"mat4":(0,4,4,True,0)}
        t={}
        for i,(n,(side,typ)) in enumerate(prior.CONTROL.items()):
            sides=("vertex","fragment") if side=="shared" else (side,)
            t[n]=[("mixed" if mixed else x,shapes[typ],i*16+j*4) for j,x in enumerate(sides)]
        return {"vertex":[(t,0)]*3,"fragment":[]},shapes
    def test_shared_calibration(self):
        t,s=self.fixture();q,m=calibrate(t)
        self.assertTrue(q["multiplicity_calibrated"] and q["stage_anchor_calibrated"]);self.assertEqual(m,s)
        t,s=self.fixture(True);q,m=calibrate(t)
        self.assertTrue(q["multiplicity_calibrated"]);self.assertFalse(q["stage_anchor_calibrated"]);self.assertEqual(m,s)
    def test_shared_shape_disagreement(self):
        t,_=self.fixture();row=t["vertex"][0][0]["_Wm01NumShared"];b,s,o=row[0];row[0]=(b,(0,1,1,False,0),o)
        q,m=calibrate(t);self.assertFalse(q["multiplicity_calibrated"]);self.assertEqual(m,{})
    def test_exact_stage_duplicate(self):
        ref=dict(ubos=[dict(name="V",type="_1")],types={"_1":dict(members=[dict(name="shared",type="vec4",offset=16),dict(name="v",type="float",offset=0)])})
        shapes={"float":(0,1,1,False,0),"vec4":(0,1,4,False,0)}
        t={"v":[("V",shapes["float"],0)],"f":[("F",shapes["float"],0)],"shared":[("V",shapes["vec4"],16),("F",shapes["vec4"],32)]}
        own={"v":{"vertex"},"f":{"fragment"},"shared":{"vertex","fragment"}}
        a=compare_stage(ref,"vertex",(t,0),set(),shapes,own,True)["groups"]["unresolved_owner"]
        self.assertEqual(a["duplicate_stage_resolved"],1);self.assertEqual(a["offset_exact"],2)
        a=compare_stage(ref,"vertex",(t,0),set(),shapes,own,False)["groups"]["unresolved_owner"]
        self.assertEqual(a["duplicate_stage_unresolved"],1);self.assertEqual(a["duplicate_all_shapes_exact"],1)
if __name__=="__main__":raise SystemExit(main())
