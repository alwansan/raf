"""Independent authored uint/int/float metadata calibration on Android Vulkan.

Use stage-exclusive scalar types and split cbuffer layouts to identify
unique directly loaded reflected members without reading original assets.
Metadata signedness, compiled signedness and stage-tag index are separate
observations. A shared raw enum is not an int/uint discriminator.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_authored_cbuffer_layout as fixture
from tools.white_mesh_batch import wm01_skybox_stage_tagged_uniforms as tagged
from tools.white_mesh_batch import wm01_skybox_matrix_uint_runtime as recent

need=fixture.need
SIDES=tagged.SIDES
TYPES=("uint","int","float")
GROUPS=(((0,1,2),),((0,),(1,2)),((0,),(1,),(2,)),((0,1),(2,)))

def history():
    recent.history()
    tagged.history()

def spec(i):
    need(type(i) is int and 0<=i<4)
    out={}
    for side,prefix in zip(SIDES,("V","F")):
        for group in GROUPS[i]:
            for j,k in enumerate(group):
                out["WmInt"+prefix+("U","I","F")[k]]=(side,TYPES[k],j*16)
    return out

def shader(i):
    expected=spec(i)
    props="" if i==0 else "Properties {\n"+"\n".join(
        f'_WmIntUnused{j} ("Unused", Float) = 0' for j in range(27))+"\n}\n"
    declarations=[]
    for side,prefix in zip(SIDES,("V","F")):
        for j,group in enumerate(GROUPS[i]):
            names=["WmInt"+prefix+("U","I","F")[k] for k in group]
            body="\n".join(f"{expected[n][1]} {n} : packoffset(c{expected[n][2]//16});" for n in names)
            declarations.append(f"cbuffer WmInt{prefix}Block{j} {{\n"+body+"\n};")
    return ('Shader "Hidden/WM01/AuthoredCBuffer/'+fixture.LABELS[i]+'" {\n'+props+
        "SubShader { Pass { HLSLPROGRAM\n#pragma target 5.0\n#pragma only_renderers vulkan\n#pragma vertex vert\n#pragma fragment frag\n"+
        "\n".join(declarations)+
        "\nfloat4 vert(float4 p:POSITION):SV_POSITION {return p+float4(float(WmIntVU & 65535u),float(WmIntVI >> 3),WmIntVF,0);}\n"+
        "float4 frag():SV_Target {return float4(float(WmIntFU >> 16),float(WmIntFI >> 3),WmIntFF,1);}\nENDHLSL\n} } }\n").encode()

def inspect(table,binds,refs,reads,expected,table_side):
    sides=SIDES if table_side=="combined" else (table_side,)
    need(set(sides)<=set(SIDES))
    rows=[];c=Counter();groups=defaultdict(list);used=Counter()
    for name,(s,typ,authored) in expected.items():
        if s not in sides:continue
        c["expected"]+=1
        rr=table.get(name,[])
        row=dict(stage=s,authored_type=typ,metadata_occurrences=len(rr))
        rows.append(row)
        if len(rr)!=1:continue
        group,shape,off=rr[0]
        row["metadata_shape"]=list(shape);c["unique_metadata_name"]+=1
        # Identify independently by authored stage and exact scalar type.
        hits=[]
        for coord,b in tagged.prior.reflected_blocks(refs[s]).items():
            for offset,ms in b["members"].items():
                if len(ms)==1 and ms[0]["type"]==typ and not ms[0].get("array") and (coord,offset) in reads[s]:
                    hits.append((coord,offset))
        row["independent_direct_type_candidates"]=len(hits)
        if len(hits)!=1:continue
        coord,offset=hits[0];used[(s,coord,offset)]+=1
        row.update(set=coord[0],binding=coord[1],metadata_offset=off,compiled_offset=offset,
                   metadata_offset_exact=off==offset)
        c["unique_direct_type"]+=1;c["metadata_offset_exact"]+=off==offset
        groups[(s,group)].append(row)
    observations=[];group_rows=[]
    collision=any(v!=1 for v in used.values())
    for (s,g),rr in groups.items():
        coords={(x["set"],x["binding"]) for x in rr};indices=binds.get(g,set())
        # Require all named metadata occurrences in this group and stage.
        expected_names={n for n,(side,t,_) in expected.items() if side==s and any(b==g for b,_,_ in table.get(n,[]))}
        complete=len(rr)==len(expected_names) and len(coords)==1 and len(indices)==1 and all(x["metadata_offset_exact"] for x in rr) and not collision
        q=dict(stage=s,rows=len(rr),expected_rows=len(expected_names),complete=complete)
        if complete:
            coord=next(iter(coords));ix=next(iter(indices))
            q.update(set=coord[0],binding=coord[1],index=ix,stage_tag_exact=tagged.encoded(s,coord)==ix)
            observations.append((ix,coord));c["exact_stage_tag_groups"]+=q["stage_tag_exact"]
            for x in rr:x["stage_tag_exact"]=q["stage_tag_exact"]
        group_rows.append(q)
    c["groups"]=len(groups)
    return dict(counts=dict(c),rows=rows,group_rows=group_rows,collision=collision),observations

def summarize(lanes):
    c=Counter();shapes=defaultdict(set);coords=set();good=True
    for lane in lanes:
        good &= lane["built"] and lane["shader_errors"]==0 and lane["measurement_complete"]
        good &= lane["table_counts"]=={"vertex":3,"fragment":0} and len(lane["table_rows"])==3
        for table in lane["table_rows"]:
            cc=table.get("counts",{});good &= cc.get("expected")==cc.get("unique_metadata_name")==cc.get("unique_direct_type")==cc.get("metadata_offset_exact")==6
            good &= not table.get("collision",True)
            for row in table.get("rows",[]):
                t=row["authored_type"];c[t+"_expected"]+=1
                if row.get("independent_direct_type_candidates")==1 and row.get("metadata_offset_exact") and row.get("stage_tag_exact"):
                    c[t+"_exact"]+=1;shapes[t].add(tuple(row["metadata_shape"]))
            for g in table.get("group_rows",[]):
                if g.get("stage_tag_exact"):coords.add((g["stage"],g["set"],g["binding"]))
    all_exact=bool(good and len(lanes)==4 and all(c[t+"_expected"]==c[t+"_exact"]==24 and len(shapes[t])==1 for t in TYPES))
    return dict(counts=dict(c),all_authored_scalar_metadata_and_loads_exact=all_exact,
        authored_shapes={k:[list(x) for x in sorted(v)] for k,v in sorted(shapes.items())},
        uint_metadata_shape_calibrated=all_exact and shapes["uint"]=={(1,1,1,False,0)},
        raw_uint_int_shapes_equal=all_exact and shapes["uint"]==shapes["int"],
        distinct_stage_coordinates=len(coords),additional_stage_coordinates=len(coords-{("vertex",1,1),("fragment",1,0)}))

def run(a,o):
    history()
    old_shader,old_spec,old_inspect=fixture.shader,fixture.spec,fixture.inspect_table
    fixture.shader,fixture.spec,fixture.inspect_table=shader,spec,inspect
    try:
        if a.mode=="stage":
            fixture.stage(a,o);o.update(status="PREPARED_AUTHORED_INTEGER_METADATA",authored_rows=24)
        else:
            proof={};fixture.verify(a,proof)
            need(proof["status"]=="OBSERVED_AUTHORED_CBUFFER_LAYOUT")
            o.update(status="OBSERVED_AUTHORED_INTEGER_METADATA",phase="complete",
                measurement_complete=True,lanes=proof["lanes"],summary=summarize(proof["lanes"]),
                source_uint_metadata_admitted=False,actual_uniform_delivery_verified=False)
    finally:fixture.shader,fixture.spec,fixture.inspect_table=old_shader,old_spec,old_inspect

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--run-id",required=True)
    p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_source_accessed=False,game_runtime=False,
        physical_phone=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            run(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_AUTHORED_INTEGER_METADATA "+json.dumps(o,sort_keys=True))
    return 0 if o["status"] in ("PREPARED_AUTHORED_INTEGER_METADATA","OBSERVED_AUTHORED_INTEGER_METADATA") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_fixtures(self):
        for i in range(4):
            s=shader(i).decode();self.assertEqual(len(spec(i)),6)
            self.assertEqual(s.count("cbuffer "),2*len(GROUPS[i]))
            self.assertIn("WmIntVU & 65535u",s);self.assertIn("WmIntFI >> 3",s)
    def synthetic(self):
        ref={"ubos":[{"set":1,"binding":3,"name":"B","type":"T"}],
             "types":{"T":{"members":[{"type":"uint","offset":0},{"type":"int","offset":4},{"type":"float","offset":8}]}}}
        e={"u":("fragment","uint",0),"i":("fragment","int",16),"f":("fragment","float",32)}
        t={n:[("B",(1 if n!="f" else 0,1,1,False,0),off)] for n,off in zip(e,(0,4,8))}
        return t,e,{"fragment":ref},{"fragment":{((1,3),j):1 for j in (0,4,8)}}
    def test_signedness_independent(self):
        t,e,r,reads=self.synthetic()
        q,_=inspect(t,{"B":{0x08010003}},r,reads,e,"fragment")
        self.assertEqual(q["counts"]["unique_direct_type"],3)
        self.assertEqual(q["counts"]["metadata_offset_exact"],3)
        self.assertEqual(q["counts"]["exact_stage_tag_groups"],1)
        self.assertEqual(q["rows"][0]["metadata_shape"],q["rows"][1]["metadata_shape"])
    def test_fail_closed(self):
        t,e,r,reads=self.synthetic()
        t["u"]=[("B",(1,1,1,False,0),4)]
        q,obs=inspect(t,{"B":{0x08010003}},r,reads,e,"fragment")
        self.assertFalse(obs);self.assertEqual(q["counts"]["metadata_offset_exact"],2)
        t,e,r,reads=self.synthetic()
        r["fragment"]["types"]["T"]["members"].append({"type":"uint","offset":12})
        reads["fragment"][((1,3),12)]=1
        q,obs=inspect(t,{"B":{0x08010003}},r,reads,e,"fragment")
        self.assertFalse(obs);self.assertEqual(q["counts"]["unique_direct_type"],2)

if __name__=="__main__":raise SystemExit(main())
