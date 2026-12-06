"""Source-free independent stage/type oracle for Unity Vulkan cbuffer repacking.

The previous fixture compared against HLSL packoffset and could not admit
any descriptor observations. Every authored stage has distinct scalar/vector
types. Here a unique *directly loaded* member of that exact type in the
known stage is an independent structural candidate, without using either
the metadata offset or the authored register as its identity. Matrix
lowering is kept separate. All emitted coordinates are synthetic.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_authored_cbuffer_layout as prior

need=prior.need
SIDES=prior.prior.SIDES
SCALARS={"float","vec2","vec3","vec4"}

def history():
    prior.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47649570387.json").read_text())
    q=r["observation"]
    need(r["run_id"]==47649570387 and r["job_id"]==146082298733
        and r["head_sha"]=="690967850508978d234757b4f7825c1dbb5db73d"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_AUTHORED_CBUFFER_LAYOUT"
        and q["authored_measurement_complete"] is True
        and q["training_observations"]==q["held_out_observations"]==0)
    need(len(q["lanes"])==4 and all(x["built"] and x["shader_errors"]==0 and
         x["table_counts"]=={"vertex":3,"fragment":0} for x in q["lanes"]))
    return q

def reflected_loaded(ref,reads):
    out=[]
    for coord,b in prior.prior.reflected_blocks(ref).items():
        for offset,ms in sorted(b["members"].items()):
            for m in ms:
                if (coord,offset) not in reads:continue
                out.append(dict(set=coord[0],binding=coord[1],offset=offset,
                    type=m["type"],array=m.get("array",[]),
                    matrix_stride=m.get("matrix_stride"),array_stride=m.get("array_stride"),
                    row_major=m.get("row_major",False)))
    return out

def inspect(table,binds,refs,reads,expected,side):
    need(side=="combined")
    observed={s:reflected_loaded(refs[s],reads[s]) for s in SIDES}
    groups=defaultdict(list);rows=[];counts=Counter()
    for n,(s,t,off) in expected.items():
        m=table.get(n,[])
        if len(m)!=1:
            counts["metadata_missing_or_duplicate"]+=1;continue
        group,shape,meta=m[0]
        # This is independent of offsets and raw encoded index.
        candidates=[x for x in observed[s] if x["type"]==t and not x["array"]]
        result=dict(name=n,stage=s,type=t,authored_offset=off,metadata_offset=meta,
                    metadata_shape=list(shape),type_candidates=len(candidates))
        counts["expected"]+=1
        if len(candidates)==1:
            x=candidates[0];result["compiled_member"]=x
            counts["unique_type_candidate"]+=1
            counts["metadata_offset_equals_compiled"]+=meta==x["offset"]
            counts["authored_offset_equals_compiled"]+=off==x["offset"]
        else:
            counts["unsupported_matrix" if t=="mat4" else "scalar_vector_ambiguous_or_missing"]+=1
        rows.append(result)
        groups[group].append(result)
    # No duplicate type identity or reused member may be admitted.
    ids=[(r["stage"],r["compiled_member"]["set"],r["compiled_member"]["binding"],
          r["compiled_member"]["offset"]) for r in rows if "compiled_member" in r]
    need(len(ids)==len(set(ids)))
    out=[];raw=[]
    for s in SIDES:
        expected_scalar={n for n,(st,t,o) in expected.items() if st==s and t in SCALARS}
        stage_groups=[(g,rs) for g,rs in groups.items() if any(r["stage"]==s for r in rs)]
        if len(stage_groups)!=1:continue
        g,rs=stage_groups[0]
        if not all(r["stage"]==s for r in rs):continue
        eligible=[r for r in rs if r["type"] in SCALARS]
        if {r["name"] for r in eligible}!=expected_scalar or not all("compiled_member" in r for r in eligible):continue
        coords={(r["compiled_member"]["set"],r["compiled_member"]["binding"]) for r in eligible}
        ix=binds.get(g,set())
        if len(coords)!=1 or len(ix)!=1:continue
        coord=next(iter(coords));index=next(iter(ix))
        offsets=all(r["metadata_offset"]==r["compiled_member"]["offset"] for r in eligible)
        raw.append(dict(stage=s,index=index,set=coord[0],binding=coord[1],
                        scalar_vector_rows=len(eligible),metadata_offsets_exact=offsets))
        counts["independent_scalar_vector_groups"]+=1
        if offsets:
            out.append(dict(stage=s,index=index,set=coord[0],binding=coord[1]))
            counts["offset_corroborated_groups"]+=1
    return dict(counts=dict(counts),rows=rows,compiled_direct_members=observed,
                independent_group_candidates=raw,offset_corroborated_observations=out)

def obs_for(rows,side=None):
    return [(x["index"],(x["set"],x["binding"])) for r in rows for x in r["offset_corroborated_observations"]
            if side is None or x["stage"]==side]

def heldout(lanes,side=None):
    expected_stages=2 if side is None else 1
    # Each of the three variant tables of every lane must contribute the
    # entire expected stage population; no selective good-row admission.
    complete=all(len(l)==3 and all(len(obs_for([r],side))==expected_stages for r in l) for l in lanes)
    train=obs_for(lanes[0],side);held=[x for l in lanes[1:] for x in obs_for(l,side)]
    candidates=prior.tagged_candidates(train)
    formats=[f for f in prior.prior.encoding.FORMATS if train and all(prior.prior.encoding.encode(f,c)==ix for ix,c in train)]
    diverse=len({c for _,c in train+held})>=2
    return dict(complete=complete,distinct_coordinates=len({c for _,c in train+held}),
        training_observations=len(train),heldout_observations=len(held),
        training_tags=[list(x) for x in candidates],
        heldout_tags=[list(x) for x in candidates if complete and diverse and prior.tag_matches(x,held)],
        training_formats=formats,heldout_formats=[f for f in formats if complete and diverse and held and
            all(prior.prior.encoding.encode(f,c)==ix for ix,c in held)])

def verify(a,o):
    old=history();details=[]
    old_inspect=prior.inspect_table
    def wrapped(table,binds,refs,reads,expected,side):
        result=old_inspect(table,binds,refs,reads,expected,side)
        details.append(inspect(table,binds,refs,reads,expected,side))
        return result
    proof={}
    prior.inspect_table=wrapped
    try:prior.verify(a,proof)
    finally:prior.inspect_table=old_inspect
    need(proof["status"]==old["status"] and proof["lanes"]==old["lanes"] and len(details)==12)
    lanes=[details[i*3:i*3+3] for i in range(4)]
    o["lanes"]=[dict(label=prior.LABELS[i],tables=rows) for i,rows in enumerate(lanes)]
    o["old_aggregate_reproduced"]=True
    o["heldout_binding_calibration"]={s:heldout(lanes,None if s=="combined" else s) for s in ("combined",*SIDES)}
    o.update(status="OBSERVED_AUTHORED_CBUFFER_TYPE_ORACLE",phase="complete",measurement_complete=True,
        original_source_accessed=False,source_binding_calibrated=False,actual_uniform_delivery_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    p.add_argument("--run-id",required=True);p.add_argument("--decoder",type=Path)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_source_accessed=False,game_runtime=False,
        physical_phone=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            history()
            (prior.stage if a.mode=="stage" else verify)(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n")
    print("WM01_AUTHORED_CBUFFER_TYPE_ORACLE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_AUTHORED_CBUFFER_LAYOUT","OBSERVED_AUTHORED_CBUFFER_TYPE_ORACLE") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def fixture(self):
        ref={"ubos":[{"set":0,"binding":3,"name":"B","type":"T"}],
             "types":{"T":{"members":[{"type":"float","offset":0},{"type":"vec2","offset":4},
                                     {"type":"vec4","offset":16,"array":[4],"array_stride":16}]}}}
        t={"v":[("B",(0,1,1,False,0),0)],"p":[("B",(0,1,2,False,0),4)],
           "m":[("B",(0,4,4,True,0),16)]}
        e={"v":("vertex","float",32),"p":("vertex","vec2",48),"m":("vertex","mat4",64)}
        reads={"vertex":{((0,3),off):1 for off in (0,4,16)},"fragment":{}}
        return t,e,{"vertex":ref,"fragment":{}},reads
    def test_repacked_offsets_and_matrix_excluded(self):
        t,e,refs,reads=self.fixture()
        q=inspect(t,{"B":{0x04000003}},refs,reads,e,"combined")
        self.assertEqual(q["counts"]["unique_type_candidate"],2)
        self.assertEqual(q["counts"]["unsupported_matrix"],1)
        self.assertEqual(q["counts"]["metadata_offset_equals_compiled"],2)
        self.assertEqual(q["offset_corroborated_observations"],[dict(stage="vertex",index=0x04000003,set=0,binding=3)])
    def test_mismatch_and_duplicate_rejected(self):
        t,e,refs,reads=self.fixture();t["p"]=[("B",(0,1,2,False,0),12)]
        q=inspect(t,{"B":{3}},refs,reads,e,"combined")
        self.assertFalse(q["offset_corroborated_observations"])
        refs["vertex"]["types"]["T"]["members"].append({"type":"vec2","offset":12})
        reads["vertex"][((0,3),12)]=1
        q=inspect(t,{"B":{3}},refs,reads,e,"combined")
        self.assertEqual(q["counts"]["scalar_vector_ambiguous_or_missing"],1)
        self.assertFalse(q["independent_group_candidates"])
    def test_heldout_requires_all_tables(self):
        def row(b):
            return {"offset_corroborated_observations":[dict(stage="vertex",index=0x04000000+b,set=0,binding=b)]}
        lanes=[[row(b)]*3 for b in (2,3,4,5)]
        self.assertIn([24,4],heldout(lanes,"vertex")["heldout_tags"])
        lanes[2][0]={"offset_corroborated_observations":[]}
        self.assertFalse(heldout(lanes,"vertex")["heldout_tags"])

if __name__=="__main__":raise SystemExit(main())
