"""Diagnose failed descriptor calibration independently of encoded binding.

A full supported metadata group is matched against reflected member offsets
and shapes in its independently anchored stage. No private identifiers or
descriptor coordinates are emitted. Structural candidates are not proof
of actual Unity upload, exact source layout, or runtime causality.
"""
import argparse, contextlib, json, tempfile, unittest
from collections import Counter, defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_uniform_loads as prior
from tools.white_mesh_batch import wm01_skybox_numeric_stage_metadata as stage
from tools.white_mesh_batch import wm01_skybox_combined_numeric_metadata as combined
from tools.white_mesh_batch import wm01_skybox_binding_drift as binding
from scripts.t3_spirv_interface_name_drift import read_reflection

ROOT=prior.ROOT
need=prior.need

def history():
    old=prior.history()
    r=binding.native.load(Path("clients/WHITE_MESH/actual-47647916578.json"))
    q=r["observation"]
    need(r["run_id"]==47647916578 and r["job_id"]==146077033162
         and r["head_sha"]=="9d0fa876c0288aef5f91649a2a7f223745e1ba67"
         and r["conclusion"]=="success"
         and q["status"]=="OBSERVED_SKYBOX_UNIFORM_MEMBER_LOADS"
         and q["descriptor_encoding_calibrated"] is False)
    need(all(x["expected"]==x["missing"]==21 for x in q["authored_calibration_counts"].values()))
    r2=binding.native.load(Path("clients/WHITE_MESH/actual-47646888500.json"))
    v=r2["observation"]
    need(r2["run_id"]==47646888500 and r2["job_id"]==146073760185
         and r2["head_sha"]=="8a5b0d5f5905214f3ce6371eec93b5c668563bd1"
         and r2["conclusion"]=="success"
         and v["all_diagnostic_scalar_vector_lanes_exact"] is True
         and v["source_program_uniform_delivery_verified"] is False)
    return old,q

def row_hits(shape,offset,blocks,mapping):
    hits=set()
    for coord,b in blocks.items():
        members=b["members"].get(offset,[])
        if len(members)!=1:continue
        m=members[0]
        if not m.get("array") and m["type"] in mapping and tuple(shape)==mapping[m["type"]]:
            hits.add(coord)
    return hits

def analyze(table,nested,ownership,refs,binds,mapping):
    groups=defaultdict(list)
    for n,rows in table.items():
        for b,shape,off in rows:groups[b].append((n,tuple(shape),off))
    anchors=stage.stage_anchors(table,ownership)
    reflected={s:prior.reflected_blocks(refs[s]) for s in prior.SIDES}
    result={};counts=Counter();formats={f:Counter() for f in prior.encoding.FORMATS}
    for b,rows in groups.items():
        side=anchors[b];counts["groups"]+=1;counts["rows"]+=len(rows)
        indices=binds.get(b,set())
        counts["binding_missing" if not indices else "binding_unique" if len(indices)==1 else "binding_conflicting"]+=1
        if side not in prior.SIDES:
            counts["unanchored_or_mixed"]+=1;continue
        if nested or any(s not in mapping.values() for _,s,_ in rows):
            counts["unsupported_or_nested_group"]+=1;continue
        if len({off for _,_,off in rows})!=len(rows):
            counts["duplicate_offset_group"]+=1;continue
        hits=[row_hits(s,off,reflected[side],mapping) for _,s,off in rows]
        counts["individual_rows_with_shape_offset_candidate"]+=sum(bool(h) for h in hits)
        candidates=set.intersection(*hits)
        if len(candidates)!=1:
            counts["group_no_full_candidate" if not candidates else "group_ambiguous"]+=1;continue
        result[b]=(side,next(iter(candidates)),rows,indices)
    # Reject collisions between groups instead of choosing by order.
    occupied=Counter((side,coord) for side,coord,_,_ in result.values())
    for b,(side,coord,rows,indices) in list(result.items()):
        if occupied[(side,coord)]!=1:
            counts["group_coordinate_collision"]+=1;del result[b];continue
        counts["unique_structural_groups"]+=1
        counts["unique_structural_rows"]+=len(rows)
        if len(indices)==1:
            ix=next(iter(indices))
            for f in formats:
                formats[f]["observed_groups"]+=1
                formats[f]["exact_groups"]+=prior.encoding.encode(f,coord)==ix
    return result,dict(counts),{f:dict(c) for f,c in formats.items()}

def control_table(t,nested,refs,binds,mapping,reads):
    own={n:({side} if side!="shared" else set(prior.SIDES)) for n,(side,_) in combined.CONTROL.items()}
    result,counts,formats=analyze(t,nested,own,refs,binds,mapping)
    seen=Counter()
    for side,coord,rows,_ in result.values():
        for n,shape,off in rows:
            if n in own and side in own[n] and shape==mapping[combined.CONTROL[n][1]] and (coord,off) in reads[side]:
                seen[(n,side)]+=1
    expected={(n,s) for n,sides in own.items() for s in sides}
    exact=set(seen)==expected and all(v==1 for v in seen.values())
    return dict(counts=counts,encoding_counts=formats,expected=len(expected),
                unique_stage_load_matches=sum(seen[k]==1 for k in expected),all_exact=exact)

def source_table(t,nested,refs,binds,mapping,oldrefs,saved,reads,oldreads,calibrated,formats):
    own=stage.owner_inventory(oldrefs,saved)
    result,counts,census=analyze(t,nested,own,refs,binds,mapping)
    q={}
    for side in prior.SIDES:
        out=Counter()
        for n,(oldcoord,oldoff,m,cls) in prior.original_inventory(oldrefs[side],saved).items():
            out["original_named_rows"]+=1
            if m.get("array") or m["type"] not in mapping:
                out["unsupported_source_shape"]+=1;continue
            if not calibrated:
                out["authored_layout_calibration_unproved"]+=1;continue
            hits=[]
            for b,shape,off in t.get(n,[]):
                if b not in result or tuple(shape)!=mapping[m["type"]]:continue
                s,coord,rows,indices=result[b]
                if s==side:hits.append((coord,off,indices))
            if len(hits)!=1:
                out["structural_member_unresolved"]+=1;continue
            coord,off,indices=hits[0]
            out["unique_structural_member_candidate"]+=1
            out["actual_static_direct_load"]+=(coord,off) in reads[side]
            out["original_static_direct_load"]+=(oldcoord,oldoff) in oldreads[side]
            out["both_direct_load"]+=((coord,off) in reads[side] and (oldcoord,oldoff) in oldreads[side])
            if formats and len(indices)==1 and all(prior.encoding.encode(f,coord)==next(iter(indices)) for f in formats):
                out["candidate_binding_encoding_agrees"]+=1
        q[side]=dict(out)
    return dict(group_census=counts,encoding_census=census,stage_candidates=q)

def verify(a,o):
    old,previous=history()
    proof={};stage.verify(a,proof)
    need(proof["stage_comparisons"]==old["stage_comparisons"] and proof["stage_calibration"]==old["stage_calibration"])
    controls=combined.tables_for("binding_control")
    cal,mapping=stage.calibrate(controls)
    need(cal==old["stage_calibration"] and len(mapping)==5)
    o["phase"]="independent_group_calibration"
    controlpaths={s:binding.stage_binary(ROOT/"audit-binding_control",m) for s,m in zip(prior.SIDES,(0,4))}
    refs={s:read_reflection(p) for s,p in controlpaths.items()}
    reads={s:prior.loads(prior.disassemble(p))[0] for s,p in controlpaths.items()}
    rows=[control_table(t,n,refs,b,mapping,reads) for (t,n),b in zip(controls["vertex"],prior.binding_tables("binding_control"),strict=True)]
    need(len(rows)==3)
    calibrated=all(r["all_exact"] for r in rows)
    formats=[f for f in prior.encoding.FORMATS if calibrated and all(
        r["counts"].get("unique_structural_groups",0)>0 and
        r["encoding_counts"][f].get("observed_groups",0)==r["counts"]["unique_structural_groups"] and
        r["encoding_counts"][f].get("exact_groups",0)==r["counts"]["unique_structural_groups"] for r in rows)]
    o.update(authored_group_rows=rows,authored_structural_calibration_exact=calibrated,
             independently_calibrated_encoding_candidates=formats)
    o["phase"]="source_group_candidates"
    source=combined.tables_for("raw_default")
    livepaths={s:binding.stage_binary(ROOT/"audit-raw_default",m) for s,m in zip(prior.SIDES,(0,4))}
    origpaths={s:ROOT/"compiler-baseline"/(suffix+".spv") for s,suffix in zip(prior.SIDES,("vert","frag"))}
    refs={s:read_reflection(p) for s,p in livepaths.items()}
    oldrefs={s:read_reflection(p) for s,p in origpaths.items()}
    live={};orig={}
    for s in prior.SIDES:
        live[s],lc=prior.loads(prior.disassemble(livepaths[s]))
        orig[s],oc=prior.loads(prior.disassemble(origpaths[s]))
        need(lc==previous["stage_loads"][s]["actual_before"] and oc==previous["stage_loads"][s]["original_before"])
    p=binding.native.load(ROOT/"input.json");saved={x["name"] for x in p["colors"]+p["floats"]}
    need(len(saved)==26)
    o["source_group_rows"]=[source_table(t,n,refs,b,mapping,oldrefs,saved,live,orig,calibrated,formats)
                            for (t,n),b in zip(source["vertex"],prior.binding_tables("raw_default"),strict=True)]
    need(len(o["source_group_rows"])==3)
    o.update(status="OBSERVED_SKYBOX_UNIFORM_BLOCK_LAYOUT",phase="complete",measurement_complete=True,
             exact_source_buffer_layout_verified=False,actual_uniform_delivery_verified=False,
             original_numeric_values_verified=False)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--layout",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--run-id",required=True)
    a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,
           original_payload_exported=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            verify(a,o)
    except Exception as e:
        o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_SKYBOX_UNIFORM_BLOCK_LAYOUT "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SKYBOX_UNIFORM_BLOCK_LAYOUT" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        shape=(0,1,1,False,0);pair=(0,1,2,False,0)
        ref={"ubos":[{"set":0,"binding":3,"name":"B","type":"T"},{"set":0,"binding":4,"name":"C","type":"U"}],
             "types":{"T":{"members":[{"type":"float","offset":0},{"type":"vec2","offset":16}]},
                      "U":{"members":[{"type":"float","offset":0},{"type":"float","offset":16}]}}}
        return shape,pair,ref,{"float":shape,"vec2":pair}
    def test_group_independent_of_binding(self):
        s,p,r,m=self.fixture()
        t={"v":[("X",s,0)],"w":[("X",p,16)]}
        out,c,f=analyze(t,0,{"v":{"vertex"},"w":{"vertex"}},{"vertex":r,"fragment":{}},{"X":{99}},m)
        self.assertEqual(out["X"][1],(0,3))
        self.assertEqual(c["unique_structural_rows"],2)
        self.assertEqual(f["binding"]["exact_groups"],0)
    def test_ambiguous_and_unsupported(self):
        s,p,r,m=self.fixture()
        out,c,_=analyze({"v":[("X",s,0)]},0,{"v":{"vertex"}},{"vertex":r,"fragment":{}},{},m)
        self.assertFalse(out);self.assertEqual(c["group_ambiguous"],1)
        out,c,_=analyze({"v":[("X",(9,1,1,False,0),0)]},0,{"v":{"vertex"}},{"vertex":r,"fragment":{}},{},m)
        self.assertFalse(out);self.assertEqual(c["unsupported_or_nested_group"],1)
    def test_collision_and_mixed_refused(self):
        s,p,r,m=self.fixture()
        t={"v":[("X",p,16)],"w":[("Y",p,16)]}
        out,c,_=analyze(t,0,{"v":{"vertex"},"w":{"vertex"}},{"vertex":r,"fragment":{}},{},m)
        self.assertFalse(out);self.assertEqual(c["group_coordinate_collision"],2)
        t={"v":[("X",s,0)],"w":[("X",p,16)]}
        out,c,_=analyze(t,0,{"v":{"vertex"},"w":{"fragment"}},{"vertex":r,"fragment":{}},{},m)
        self.assertFalse(out);self.assertEqual(c["unanchored_or_mixed"],1)

if __name__=="__main__":raise SystemExit(main())
