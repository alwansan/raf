"""Join source-saved selector values to exact IL switch return tails.

No raw selector value, literal index, source identity or offset is published.
A source-saved selection is not an executed branch: lifecycle writers and
scene selection remain unresolved. Replay both immutable time and target
receipts; require exact owner, path, schema and two-reader value agreement.
"""
import argparse,contextlib,json,tempfile,unittest
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import wm01_skybox_color_pointer_targets as targets
from tools.white_mesh_batch import wm01_skybox_color_time_writers as time

source=targets.source
indexed=source.indexed
need=source.need
walk=source.walk

def history():
    targets.history();time.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47684590835.json").read_text());q=r["observation"]
    need(r["run_id"]==47684590835 and r["job_id"]==146193161312
        and r["head_sha"]=="f5f4c556d9adec8c262171d1c6c95e38c5063bf4" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_COLOR_TIME_WRITERS" and q["original_runtime_numeric_value_verified"] is False)
    s=q["time_provenance"];need(s["exact_writer_expressions"]==8 and s["exact_switch_tail_mappings"]==2)
    need(all(x["selector_expression"]==["arg",2] and x["case_count"]==3 and x["all_return_sites_covered"] for x in s["selector_rows"]))
    return q

def private_plan(chosen,ids,types,new_returns,selectors,return_offsets):
    by_ordinal={i:k for k,i in ids.items()};need(len(by_ordinal)==14)
    out={}
    for primary,key,_ in chosen:
        label,ordinals,api=("C_gradient_array",(5,4,6),"UnityEngine.Gradient::Evaluate") if primary==0 else ("B_curve_array",(5,12,13),"UnityEngine.AnimationCurve::Evaluate")
        path=[source.field_identity(by_ordinal[i],types[by_ordinal[i]]) for i in ordinals]
        need(path[-1]["typ"]=="System.Int32")
        s=selectors[key];rs=new_returns[key];offs=return_offsets[key]
        need(s["exact"] and s["expr"]==("arg",2) and len(s["offsets"])==4 and len(rs)==len(offs)==4
            and set(s["offsets"])==set(offs))
        case_returns=[]
        for off in s["offsets"]:
            e=rs[offs.index(off)];need(e is not None)
            if e[0]=="call" and indexed.base.public_api(e[1])==api:
                need(e[3]=="virtual" and e[4] and len(e[7])==2)
                receiver,t=e[7]
                need(receiver[0]=="array_ref" and receiver[1]==("arg",1) and receiver[2][0]=="i32"
                    and t[0]=="field" and t[2]=="System.Single")
                case_returns.append(("array",receiver[2][1]))
            else:case_returns.append(("fallback",None))
        need(sum(k=="array" for k,_ in case_returns)==3 and sum(k=="fallback" for k,_ in case_returns)==1)
        out[label]=(path,tuple(case_returns))
    need(set(out)=={"C_gradient_array","B_curve_array"})
    return out

def select_saved(value,cases,length):
    need(type(value) is int and len(cases)==4 and type(length) is int and length>=0)
    in_case=0<=value<len(cases)-1
    kind,index=cases[value if in_case else -1]
    q=dict(saved_selector_value_exact=True,saved_selector_in_switch_range=in_case,
        selected_return_kind=kind,saved_array_index_in_bounds=None)
    if kind=="array":
        need(type(index) is int)
        q["saved_array_index_in_bounds"]=0<=index<length
    else:need(kind=="fallback" and index is None)
    return q

def scalar_path(node,x,y,fields):
    # Caller verifies exact target script identity through the already admitted
    # array path; both paths must share the same first two field identities.
    need(len(fields)==2 and fields[0]["typ"]==fields[1]["owner"]
        and fields[0]["assembly"]==fields[1]["assembly"])
    for i,f in enumerate(fields):
        n=source.child(node,f["name"])
        if n is None:return None,"field_absent"
        if not all(isinstance(v,dict) and f["name"] in v for v in (x,y)):
            return None,"outside_exact_body"
        x=x[f["name"]];y=y[f["name"]]
        if x!=y:return None,"reader_disagreement"
        if i==0:
            if walk.category(n)!="struct":return None,"noninline_intermediate"
            node=n
        elif n.m_Type not in ("int","SInt32") or type(x) is not int or type(y) is not int:
            return None,"nonexact_int32"
    return x,"exact_saved_int32"

def verify(a,o):
    expected=history();pointer_expected=json.loads(Path("clients/WHITE_MESH/actual-47681481087.json").read_text())["observation"]
    box={};rows=[];saved_values={}
    old_iv=indexed.verify;old_ts=time.summarize;old_follow=targets.Resolver.follow
    def time_summary(chosen,ids,types,calls,new_returns,field_map,writer_rows,dependency_fields,selectors,return_offsets,expected_old):
        need("plan" not in box)
        box["plan"]=private_plan(chosen,ids,types,new_returns,selectors,return_offsets)
        return old_ts(chosen,ids,types,calls,new_returns,field_map,writer_rows,dependency_fields,selectors,return_offsets,expected_old)
    def dispatch(a,q):
        # source.verify has installed its path-capture summarize hook.
        # Run the time verifier using the original indexed verifier while
        # preserving that hook; return the exact indexed report to source.
        captured={}
        def inner(a,r):
            old_iv(a,r);captured.update(r)
        indexed.verify=inner
        try:
            t=targets.report_seed();time.verify(a,t)
        finally:indexed.verify=dispatch
        need(t==expected and captured["status"]=="OBSERVED_COLOR_INDEXED_RETURNS")
        q.update(captured)
    def follow(self,root_obj,root,x,y,identity,fields):
        r=old_follow(self,root_obj,root,x,y,identity,fields)
        label="C_gradient_array" if fields[-1]["typ"]=="UnityEngine.Gradient[]" else "B_curve_array"
        path,cases=box["plan"][label]
        need(path[:2]==fields[:2] and r["state"]=="exact_prefix_native_value_candidate"
            and r["target_prefix"]["full_body_exact"] and r["native_elements"]==3)
        owner=self.owner(root_obj);k,obj,status=self.resolve(owner,x[path[0]["name"]])
        need(status=="resolved" and k in self.cache)
        node,a1,b1,proof=self.cache[k];need(proof["full_body_exact"])
        value,state=scalar_path(node,a1,b1,path[1:])
        q=dict(body_bytes=root_obj.byte_size,path=label,state=state,target_ordinal=r["target_ordinal"])
        if value is not None:
            q.update(select_saved(value,cases,r["native_elements"]))
            saved_values[(root_obj.byte_size,label)]=value
        rows.append(q)
        return r
    indexed.verify=dispatch;time.summarize=time_summary;targets.Resolver.follow=follow
    try:
        q=targets.report_seed();targets.verify(a,q)
    finally:indexed.verify=old_iv;time.summarize=old_ts;targets.Resolver.follow=old_follow;box.clear()
    o["phase"]="join_saved_selector_rows"
    need(q==pointer_expected and len(rows)==4)
    rows.sort(key=lambda x:(x["body_bytes"],x["path"]))
    need([(x["body_bytes"],x["path"]) for x in rows]==[(n,p) for n in (6552,6604) for p in ("B_curve_array","C_gradient_array")])
    all_exact=len(saved_values)==4
    equal_across_roots=all_exact and all(saved_values[(6552,p)]==saved_values[(6604,p)] for p in ("B_curve_array","C_gradient_array"))
    equal_between_providers=all_exact and all(saved_values[(n,"B_curve_array")]==saved_values[(n,"C_gradient_array")] for n in (6552,6604))
    saved_values.clear()
    o.update(status="OBSERVED_COLOR_SAVED_SELECTORS",phase="complete",measurement_complete=True,
        original_pointer_receipt_reproduced=True,original_time_receipt_reproduced=True,
        original_source_owners_rehashed=True,original_managed_files_rehashed=True,
        selector_rows=rows,exact_saved_selectors=sum(x["state"]=="exact_saved_int32" for x in rows),
        source_saved_array_returns=sum(x.get("selected_return_kind")=="array" for x in rows),
        source_saved_fallback_returns=sum(x.get("selected_return_kind")=="fallback" for x in rows),
        same_saved_selectors_across_roots=equal_across_roots,same_saved_selectors_between_providers=equal_between_providers,
        original_scene_selected=False,actual_branch_selection_verified=False,actual_time_inputs_verified=False,
        original_runtime_numeric_value_verified=False,original_managed_execution_verified=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","exe","texture-exe","layout","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_SAVED_SELECTORS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_SAVED_SELECTORS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_switch_selection(self):
        cases=(("array",2),("array",0),("array",1),("fallback",None))
        self.assertTrue(select_saved(0,cases,3)["saved_array_index_in_bounds"])
        self.assertEqual(select_saved(-1,cases,3)["selected_return_kind"],"fallback")
        self.assertEqual(select_saved(3,cases,3)["selected_return_kind"],"fallback")
        self.assertFalse(select_saved(0,cases,2)["saved_array_index_in_bounds"])
        self.assertNotIn("index",select_saved(0,cases,3))
    def fixture(self):
        from UnityPy.helpers.TypeTreeNode import TypeTreeNode as N
        def n(l,t,k,ch=()):return N(l,t,k,-1,1,list(ch),m_MetaFlag=0)
        root=n(0,"MonoBehaviour","Base",[n(1,"Nested","outer",[n(2,"int","selector")])])
        path=[dict(typ="N.Inner",owner="N.Root",assembly="A",name="outer"),
              dict(typ="System.Int32",owner="N.Inner",assembly="A",name="selector")]
        return root,path
    def test_exact_scalar(self):
        root,p=self.fixture();v={"outer":{"selector":1}}
        self.assertEqual(scalar_path(root,v,v,p),(1,"exact_saved_int32"))
        self.assertEqual(scalar_path(root,v,{"outer":{"selector":2}},p)[1],"reader_disagreement")
        self.assertEqual(scalar_path(root,{}, {},p)[1],"outside_exact_body")
    def test_no_bool_or_wrong_owner(self):
        root,p=self.fixture();v={"outer":{"selector":True}}
        self.assertEqual(scalar_path(root,v,v,p)[1],"nonexact_int32")
        p[1]["owner"]="Other"
        with self.assertRaises(Exception):scalar_path(root,v,v,p)

if __name__=="__main__":raise SystemExit(main())
