"""Exact direct Count consumer API and result/index provenance.

This is an IL declaration and bounded stack audit only. No source names,
literal values, original IL, or identities are published. Unknown API
signatures remain unclassified, and no engine method is executed.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_color_collection_consumers as consumers

uses=consumers.uses
guards=consumers.guards
targets=uses.targets
fields=uses.fields
base=uses.base
prior=uses.prior
up=uses.up
need=uses.need

def history():
    consumers.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47915848403.json").read_text());q=r["observation"]
    need(r["run_id"]==47915848403 and r["job_id"]==146965383173
        and r["head_sha"]=="5526095ed576b4f1f42f1eccf3e226973d8520e5" and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_COLOR_COLLECTION_CONSUMERS")
    p=q["consumer_provenance"]
    need(p["exact_field_loads"]["consumer_counts"]=={"list_count_read":1,"list_index_read":12}
        and p["count_result_consumers"]["consumer_counts"]=={"call_argument":1}
        and p["count_sites_unresolved"]==0 and p["direct_list_return_alias_methods"]==0)
    return q

CS=r'''
    static void CountConsumerDetailRows(List<AssemblyDefinition> assemblies,List<MethodDefinition> methods,HashSet<string> targets,string output){
        var f=assemblies.SelectMany(a=>Types(a.MainModule.Types)).SelectMany(t=>t.Fields)
            .Single(x=>targets.Contains(Key(x))&&x.FieldType.FullName.StartsWith("System.Collections.Generic.List\u00601<",StringComparison.Ordinal));
        string key=Key(f),typ=f.FieldType.FullName;
        var rows=new List<string>{String.Join("\t",new[]{"field",B64(key),B64(typ)})};
        foreach(var m in methods){
            var refs=m.Body.Instructions.Where(i=>i.OpCode.Code==Code.Ldfld&&Key(i.Operand as FieldReference)==key).ToArray();
            if(refs.Length==0)continue;
            var b=Boundaries(m);
            foreach(var i in refs){
                Instruction end;string k=FirstListConsumer(m,i,b,typ,0,out end);
                if(k=="list_index_read"){
                    var mr=Ref(end);Need(mr!=null&&mr.HasThis&&mr.Parameters.Count==1&&mr.Name=="get_Item");
                    string expr="";
                    try{int budget=256;expr=WriterExpr(m,Producer(end,0,b),b,new HashSet<string>(),0,ref budget);}
                    catch(InvalidDataException){}
                    rows.Add(String.Join("\t",new[]{"index",B64(MethodIdentity(m)),i.Offset.ToString(),end.Offset.ToString(),B64(expr),Lifecycle(m)?"1":"0"}));
                }
                if(k!="list_count_read")continue;
                Instruction call;string c=FirstListConsumer(m,end,b,typ,0,out call);
                Need(c=="call_argument"&&call!=null);
                var api=Ref(call);Need(api!=null&&api.Parameters.Count<=16);
                int pop,push;Need(Stack(call,out pop,out push));
                var slots=new List<int>();
                for(int j=0;j<api.Parameters.Count;j++)if(Producer(call,j,b)==end)slots.Add(api.Parameters.Count-1-j);
                Need(slots.Count<=1);
                int slot=slots.Count==1?slots[0]:-1;
                var d=ExactDefinition(api);bool dispatch=d!=null&&(call.OpCode.Code==Code.Call||!d.IsVirtual||d.IsFinal||d.DeclaringType.IsSealed);
                string mk=MethodKey(api);Need(mk!=null);
                string tail="void_result",field="",retExpr="";
                if(api.ReturnType.FullName!="System.Void"){
                    Instruction next;tail=FirstListConsumer(m,call,b,typ,0,out next);
                    if(tail=="field_store"&&next!=null){
                        var ff=next.Operand as FieldReference;field=Key(ff)??"";
                        try{int budget=256;retExpr=WriterExpr(m,Producer(next,0,b),b,new HashSet<string>(),0,ref budget);}
                        catch(InvalidDataException){}
                    }
                }
                rows.Add(String.Join("\t",new[]{"count",B64(MethodIdentity(m)),end.Offset.ToString(),call.Offset.ToString(),B64(mk),B64(api.DeclaringType.FullName),B64(api.Name),B64(api.ReturnType.FullName),
                    B64(String.Join(";",api.Parameters.Select(p=>p.ParameterType.FullName))),api.HasThis?"1":"0",
                    call.OpCode.Code==Code.Call?"direct":"virtual",slot.ToString(),d!=null?"1":"0",d!=null&&d.HasBody?"1":"0",d!=null&&d.IsInternalCall?"1":"0",dispatch?"1":"0",
                    tail,B64(field),B64(retExpr)}));
            }
        }
        Need(rows.Count<=4096);File.WriteAllLines(output,rows);
    }
'''
def patch(s):
    s=consumers.patch(s)
    marker="    static void Inc(Dictionary<string,int> d,string key)"
    call='            CollectionConsumerRows(assemblies,methods,writerFields,args[1]+".color-collection-consumers.tsv");'
    need(s.count(marker)==s.count(call)==1)
    return s.replace(marker,CS+"\n"+marker).replace(call,call+'\n            CountConsumerDetailRows(assemblies,methods,writerFields,args[1]+".color-count-consumer-detail.tsv");')

INT="System.Int32";FLOAT="System.Single"
# Exact public signature and assembly family only. Do not expose unknown names.
PUBLIC={
    ("UnityEngine.Random","Range",INT,(INT,INT),False):"UnityEngine.Random::Range(int,int)",
    ("UnityEngine.Random","Range",FLOAT,(FLOAT,FLOAT),False):"UnityEngine.Random::Range(float,float)",
    ("UnityEngine.Random","RandomRange",INT,(INT,INT),False):"UnityEngine.Random::RandomRange(int,int)",
    ("UnityEngine.Mathf","Clamp",INT,(INT,INT,INT),False):"UnityEngine.Mathf::Clamp(int,int,int)",
    ("UnityEngine.Mathf","Min",INT,(INT,INT),False):"UnityEngine.Mathf::Min(int,int)",
    ("UnityEngine.Mathf","Max",INT,(INT,INT),False):"UnityEngine.Mathf::Max(int,int)",
    ("System.Random","Next",INT,(INT,),True):"System.Random::Next(int)",
    ("System.Random","Next",INT,(INT,INT),True):"System.Random::Next(int,int)",
    ("System.Math","Min",INT,(INT,INT),False):"System.Math::Min(int,int)",
    ("System.Math","Max",INT,(INT,INT),False):"System.Math::Max(int,int)",
}
def public_api(key,owner,name,ret,params,instance):
    scope=key.split("|",1)[0].split(",",1)[0]
    q=PUBLIC.get((owner,name,ret,params,instance))
    allowed=("UnityEngine","UnityEngine.CoreModule") if owner.startswith("UnityEngine.") else ("mscorlib","System.Runtime","System.Private.CoreLib","System","netstandard")
    return q if q and scope in allowed else "unclassified"

def primary_index_shape(e,index_key):
    if e is None:return "unproved"
    while e[0]=="local":e=e[1]
    if e==("field",index_key,INT,("this",)):return "exact_primary_index_field"
    if e[0]=="i32":return "literal_int32"
    if e[0]=="field":return "other_field"
    if e[0]=="call":return "call_result"
    if e[0]=="arg":return "argument"
    return "other_bounded_expression"

def parse(raw,consumer_raw,index_key):
    ls=raw.splitlines();old=consumer_raw.splitlines()
    need(2<=len(ls)<=4096 and ls[0]==old[0])
    expected_index=set();count_site=set()
    for l in old[1:]:
        p=l.split("\t")
        if p[0]=="load" and p[3]=="list_index_read":expected_index.add((fields.decode(p[1]),int(p[2])))
        if p[0]=="count":count_site.add((fields.decode(p[1]),int(p[2])))
    need(len(expected_index)==12 and len(count_site)==1)
    seen=set();index_rows=[];count=None
    for l in ls[1:]:
        p=l.split("\t");kind=p[0];need(kind in ("index","count"))
        m=fields.decode(p[1]);off=int(p[2]);end=int(p[3]);need(m and 0<=off<end<2**31)
        k=(kind,m,off);need(k not in seen);seen.add(k)
        if kind=="index":
            need(len(p)==6 and (m,off) in expected_index)
            e=base.parse_expr(fields.decode(p[4])) if p[4] else None
            index_rows.append((primary_index_shape(e,index_key),fields.flag(p[5])))
            continue
        need(len(p)==19 and (m,off) in count_site and count is None)
        mk,owner,name,ret,param=map(fields.decode,p[4:9]);params=tuple(param.split(";")) if param else ()
        instance=fields.flag(p[9]);mode=p[10];slot=int(p[11])
        exact,body,internal,dispatch=map(fields.flag,p[12:16])
        need(mode in ("direct","virtual") and -1<=slot<len(params) and len(params)<=16
            and (exact or not(body or internal or dispatch)))
        tail=p[16];need(tail=="void_result" or consumers.classify(tail)==tail)
        field=fields.decode(p[17]);expr=base.parse_expr(fields.decode(p[18])) if p[18] else None
        is_return=expr is not None and expr[0]=="call" and expr[1]==mk
        count=dict(public_api=public_api(mk,owner,name,ret,params,instance),
            declared_parameter_count=len(params),count_argument_slot_exact=slot>=0,
            count_argument_type_is_int32=params[slot]==INT if slot>=0 else None,
            exact_declaration=exact,has_managed_body=body,internal_call=internal,dispatch_exact=dispatch,
            call_mode=mode,return_type_category="int32" if ret==INT else "float32" if ret==FLOAT else "void" if ret=="System.Void" else "other",
            first_result_consumer=tail,result_stored_to_exact_primary_index_field=field==index_key,
            exact_call_expression_at_store=is_return)
    need(count is not None and len(index_rows)==12 and {(m,i) for k,m,i in seen if k=="index"}==expected_index)
    return dict(count_consumer=count,index_expression_counts=dict(Counter(x[0] for x in index_rows)),
        named_lifecycle_index_expression_counts=dict(Counter(x[0] for x in index_rows if x[1])),
        exact_forward_index_sites=len(index_rows),actual_index_value_verified=False,actual_count_value_verified=False)

def verify(a,o):
    expected=history();box={}
    old=up.numeric.managed.acquire;parse0=prior.prior.parse;sum0=up.summarize;cons0=consumers.parse
    def acquire(manifest,root):
        p,q=old(manifest,root);box["dir"]=root.parent;return p,q
    def capture(raw):
        p=parse0(raw);box["detail"]=(box["dir"]/"events.tsv.color-count-consumer-detail.tsv").read_text();return p
    def summary(row,field_map,writer_rows,dependency_fields,formula_expected,upstream_rows,upstream_fields,expected_up,original_summary):
        q=sum0(row,field_map,writer_rows,dependency_fields,formula_expected,upstream_rows,upstream_fields,expected_up,original_summary)
        ids={};types={};calls={}
        for x in (prior.parse_expr(fields.decode(v)) for v in row[5:7]):prior.shape(x,ids,types,Counter(),False)
        need(len(ids)==3)
        for k,i in sorted(dict(ids).items(),key=lambda x:x[1]):
            for w in writer_rows[k]:
                if w["expr"] is not None:base.shape(w["expr"],ids,types,calls,Counter())
        need(len(ids)==14)
        key=next(k for k,i in ids.items() if i==9);need(types[key]==INT)
        box["index"]=key
        return q
    def cparse(raw,ref_raw):
        q=cons0(raw,ref_raw);need(q==expected["consumer_provenance"])
        box["audit"]=parse(box["detail"],raw,box["index"]);return q
    up.numeric.managed.acquire=acquire;prior.prior.parse=capture;up.summarize=summary;consumers.parse=cparse
    try:q=targets.report_seed();consumers.verify(a,q)
    finally:up.numeric.managed.acquire=old;prior.prior.parse=parse0;up.summarize=sum0;consumers.parse=cons0
    need(q==expected and "audit" in box)
    o.update(status="OBSERVED_COLOR_COUNT_CONSUMER_DETAIL",phase="complete",measurement_complete=True,
        original_collection_consumer_receipt_reproduced=True,count_consumer_provenance=box["audit"],
        actual_curve_value_verified=False,original_runtime_numeric_value_verified=False,
        original_managed_execution_verified=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("patch","verify"))
    for k in ("manifest","exe","texture-exe","layout","out","cs"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="patch":a.out.write_text(patch(a.cs.read_text()));return 0
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_COUNT_CONSUMER_DETAIL "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_COUNT_CONSUMER_DETAIL" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_real_patch(self):
        q=patch(Path("tools/white_mesh_batch/Wm01SkyboxColorTimeWriters.cs").read_text())
        self.assertIn("CountConsumerDetailRows(assemblies,methods,writerFields",q)
        with self.assertRaises(Exception):patch(q)
    def test_exact_public_signature(self):
        self.assertEqual(public_api("UnityEngine.CoreModule, Version=1|private","UnityEngine.Random","Range",INT,(INT,INT),False),"UnityEngine.Random::Range(int,int)")
        self.assertEqual(public_api("Private|private","UnityEngine.Random","Range",INT,(INT,INT),False),"unclassified")
        self.assertEqual(public_api("UnityEngine.CoreModule|private","UnityEngine.Random","Range",FLOAT,(INT,INT),False),"unclassified")
    def test_index_identity(self):
        e=("field","key",INT,("this",))
        self.assertEqual(primary_index_shape(e,"key"),"exact_primary_index_field")
        self.assertEqual(primary_index_shape(("local",e),"key"),"exact_primary_index_field")
        self.assertEqual(primary_index_shape(e,"different"),"other_field")
        self.assertEqual(primary_index_shape(None,"key"),"unproved")
if __name__=="__main__":raise SystemExit(main())
