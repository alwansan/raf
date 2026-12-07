"""Audit two exact nested time inputs in the authenticated saved source state.

Join the original C/B time-writer expressions, not anonymous names guessed
from a scene. Source saved values are candidates, not executed state.
No source names, field paths, literal bits, values or hashes are published.
"""
import argparse,contextlib,json,math,struct,tempfile,unittest
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import wm01_skybox_color_saved_selectors as saved

targets=saved.targets
source=saved.source
time=saved.time
need=saved.need
walk=saved.walk

def history():
    saved.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47879412313.json").read_text());q=r["observation"]
    need(r["run_id"]==47879412313 and r["job_id"]==146839794255
        and r["head_sha"]=="55c6bdb86527645124c6accb6c7f27df9bae125b" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_COLOR_SAVED_SELECTORS" and q["exact_saved_selectors"]==4
        and q["source_saved_array_returns"]==4 and q["same_saved_selectors_across_roots"])
    return q

def f32bits(v):
    need(type(v) is float and math.isfinite(v))
    return struct.pack("<f",v)

def field_path(e):
    need(e[0]=="field" and e[2]=="System.Single")
    inner=e[3];need(inner[0]=="field" and inner[3]==("this",))
    a=source.field_identity(inner[1],inner[2]);b=source.field_identity(e[1],e[2])
    need(a["typ"]==b["owner"] and a["assembly"]==b["assembly"])
    return [a,b]

def private_time_plan(chosen,ids,types,calls,new_returns,writers):
    ids=dict(ids);types=dict(types);calls=dict(calls)
    frontier=time.time_fields(chosen,new_returns,ids,types,calls)
    inv={i:k for k,i in frontier.items()}
    a=writers[inv[14]];b=writers[inv[17]]
    need(len(a)==len(b)==2 and all(x["lifecycle"] and not x["constructor"] for x in a+b))
    paths=[];seen=set()
    for row in b:
        e=row["expr"];path=field_path(e);need(e not in seen);seen.add(e)
        # Match the writer pair by its exact private operand expression, not
        # its position in a generated field list.
        matches=[x["expr"] for x in a if x["expr"] is not None and
            x["expr"][0]=="div" and x["expr"][1]==e]
        need(len(matches)==1 and matches[0][2][0]=="f32")
        divisor=struct.unpack(">f",bytes.fromhex(matches[0][2][1]))[0]
        need(math.isfinite(divisor) and divisor!=0.)
        paths.append((path,divisor))
    need(paths[0][0][0]==paths[1][0][0] and paths[0][0][1]!=paths[1][0][1])
    return paths

def read_member(node,a,b,name):
    n=source.child(node,name)
    if n is None:return None,None,"field_absent"
    if not all(isinstance(v,dict) and name in v for v in (a,b)):
        return n,None,"outside_exact_prefix"
    x,y=a[name],b[name]
    if x!=y:return n,None,"reader_disagreement"
    if type(x) is float and (type(y) is not float or not math.isfinite(x) or not math.isfinite(y) or f32bits(x)!=f32bits(y)):
        return n,None,"reader_float_bits_disagree"
    return n,x,"exact_member"

def read_saved_float(resolver,root_obj,node,a,b,identity,path):
    head,leaf=path
    if not targets.owner_identity(identity,head):return None,dict(state="root_identity_unproved")
    n,value,state=read_member(node,a,b,head["name"])
    if state!="exact_member":return None,dict(state=state)
    category=walk.category(n)
    q=dict(container_category=category)
    if category=="struct":
        child,x,y=n,a[head["name"]],b[head["name"]]
    elif category=="pointer":
        owner=resolver.owner(root_obj);k,obj,status=resolver.resolve(owner,value)
        q["pointer_state"]=status
        if status!="resolved":return None,dict(q,state="referenced_time_owner_unavailable")
        if obj.type.name!="MonoBehaviour":return None,dict(q,state="referenced_time_type_unproved")
        d,_=targets.operand.ownership.closure.safe_read(obj)
        if d is None:return None,dict(q,state="referenced_time_header_unreadable")
        ident=resolver.identity(k[0],d)
        if ident is None or not targets.owner_identity(ident,leaf):
            return None,dict(q,state="referenced_time_script_unproved")
        q["exact_referenced_script_identity"]=True
        try:decoded=resolver.decode(k,obj,ident,d)
        except (ValueError,TypeError,KeyError,RuntimeError,AssertionError):
            return None,dict(q,state="referenced_time_prefix_unproved")
        if decoded is None:return None,dict(q,state="referenced_time_schema_unavailable")
        child,x,y,proof=decoded
        need(proof["prefix_canonical"])
        q["referenced_full_body_exact"]=proof["full_body_exact"]
        q["referenced_prefix_children"]=proof["verified_children"]
    else:return None,dict(q,state="noninline_time_container")
    n,value,state=read_member(child,x,y,leaf["name"])
    if state!="exact_member":return None,dict(q,state=state)
    if n.m_Type!="float" or type(value) is not float or not math.isfinite(value):
        return None,dict(q,state="nonexact_finite_float32")
    f32bits(value)
    return value,dict(q,state="exact_saved_finite_float32")

def arithmetic(value,divisor):
    # Evaluate only the exact saved operand and finite nonzero IL divisor.
    # Float32 rounding at the candidate store boundary; not a Unity time step.
    need(math.isfinite(divisor) and divisor!=0.)
    try:normalized=struct.unpack("<f",struct.pack("<f",value/divisor))[0]
    except OverflowError:return None,dict(normalized_finite=False,normalized_unit_interval=False)
    return normalized,dict(normalized_finite=math.isfinite(normalized),
        normalized_unit_interval=math.isfinite(normalized) and 0.<=normalized<=1.,
        raw_unit_interval=0.<=value<=1.)

def verify(a,o):
    expected=history();box={};observations=[];values={};seen=set()
    old_summary=time.summarize;old_follow=targets.Resolver.follow
    def summarize(chosen,ids,types,calls,new_returns,field_map,writer_rows,dependency_fields,selectors,return_offsets,expected_old):
        need("paths" not in box)
        box["paths"]=private_time_plan(chosen,ids,types,calls,new_returns,writer_rows)
        return old_summary(chosen,ids,types,calls,new_returns,field_map,writer_rows,dependency_fields,selectors,return_offsets,expected_old)
    def follow(self,root_obj,root,x,y,identity,fields):
        r=old_follow(self,root_obj,root,x,y,identity,fields)
        # Each authenticated root is visited for C and B. Read its time
        # inputs once, using object identity and owner, not path ID alone.
        key=(self.owner(root_obj),root_obj.path_id)
        if key in seen:return r
        seen.add(key)
        o["phase"]="join_saved_nested_time_paths"
        for ordinal,(path,divisor) in enumerate(box["paths"]):
            value,q=read_saved_float(self,root_obj,root,x,y,identity,path)
            q.update(body_bytes=root_obj.byte_size,anonymous_input=ordinal)
            if value is not None:
                v,c=arithmetic(value,divisor);q.update(c)
                values[(root_obj.byte_size,ordinal)]=(f32bits(value),f32bits(v) if v is not None and math.isfinite(v) else None)
            observations.append(q)
            o["time_rows_attempted"]=len(observations)
        return r
    time.summarize=summarize;targets.Resolver.follow=follow
    try:q=targets.report_seed();saved.verify(a,q)
    finally:time.summarize=old_summary;targets.Resolver.follow=old_follow;box.clear()
    o["phase"]="compare_saved_selector_receipt_and_time_census"
    need(q==expected and len(seen)==2 and len(observations)==4)
    observations.sort(key=lambda x:(x["body_bytes"],x["anonymous_input"]))
    need([(x["body_bytes"],x["anonymous_input"]) for x in observations]==[(n,i) for n in (6552,6604) for i in range(2)])
    exact=len(values)
    same=[]
    for i in range(2):
        k=(6552,i);l=(6604,i)
        same.append(k in values and l in values and values[k]==values[l])
    values.clear()
    o.update(status="OBSERVED_COLOR_SAVED_TIME_INPUTS",phase="complete",measurement_complete=True,
        original_saved_selector_receipt_reproduced=True,original_time_receipt_reproduced=True,
        original_source_owners_rehashed=True,original_managed_files_rehashed=True,
        time_input_rows=observations,exact_saved_time_inputs=exact,
        exact_saved_normalized_candidates=sum(x.get("normalized_finite",False) for x in observations),
        same_saved_inputs_across_roots=same,path_state_counts=dict(Counter(x["state"] for x in observations)),
        original_scene_selected=False,actual_time_inputs_verified=False,actual_branch_selection_verified=False,
        original_runtime_numeric_value_verified=False,original_managed_execution_verified=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","texture-exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_SAVED_TIME_INPUTS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_SAVED_TIME_INPUTS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_exact_nested_field_path(self):
        e=("field","A|System.Single N.Inner::value","System.Single",
            ("field","A|N.Inner N.Root::outer","N.Inner",("this",)))
        q=field_path(e);self.assertEqual([x["name"] for x in q],["outer","value"])
        with self.assertRaises(Exception):field_path(("field","A|System.Single N.Other::value","System.Single",e[3]))
    def test_saved_arithmetic(self):
        v,q=arithmetic(2.,4.);self.assertEqual(v,.5)
        self.assertTrue(q["normalized_unit_interval"]);self.assertFalse(q["raw_unit_interval"])
        self.assertEqual(set(q),{"normalized_finite","normalized_unit_interval","raw_unit_interval"})
        with self.assertRaises(Exception):arithmetic(1.,0.)
    def test_exact_float32_member(self):
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode as N
        leaf=N(1,"float","x",4,1,[],m_MetaFlag=0)
        root=N(0,"Root","Base",-1,1,[leaf],m_MetaFlag=0)
        self.assertEqual(read_member(root,{"x":.5},{"x":.5},"x")[1:],(.5,"exact_member"))
        self.assertEqual(read_member(root,{"x":-0.},{"x":0.},"x")[2],"reader_float_bits_disagree")
        self.assertEqual(read_member(root,{},{},"x")[2],"outside_exact_prefix")
        self.assertEqual(read_member(root,{"x":.5},{"x":.25},"x")[2],"reader_disagreement")

if __name__=="__main__":raise SystemExit(main())
