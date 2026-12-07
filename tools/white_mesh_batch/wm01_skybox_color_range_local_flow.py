"""Trace exact Range operands and bounded local-to-index dataflow.

Normal CFG reaching definitions for the single result local, with all
branch edges retained. No runtime, source value, private identity or
original managed execution claim.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_color_count_consumer_detail as detail

uses=detail.uses
consumers=detail.consumers
up=detail.up
prior=detail.prior
base=detail.base
targets=detail.targets
fields=detail.fields
need=detail.need

def history():
    detail.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47917890168.json").read_text());q=r["observation"]
    need(r["run_id"]==47917890168 and r["job_id"]==146972697413 and r["head_sha"]=="8548d98d7f605756898ede071eb92ecae37824a0"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_COLOR_COUNT_CONSUMER_DETAIL")
    p=q["count_consumer_provenance"]["count_consumer"]
    need(p["public_api"]=="UnityEngine.Random::Range(int,int)" and p["dispatch_exact"] and p["count_argument_slot_exact"] and p["first_result_consumer"]=="local_store")
    return q

CS=r'''
    static IEnumerable<Instruction> RangeEdges(Instruction i){
        if(i.OpCode.FlowControl==FlowControl.Return||i.OpCode.FlowControl==FlowControl.Throw)yield break;
        if(i.OpCode.FlowControl==FlowControl.Branch||i.OpCode.FlowControl==FlowControl.Cond_Branch){
            var a=i.Operand as Instruction[];var t=i.Operand as Instruction;
            Need(a!=null||t!=null);
            if(a!=null){foreach(var j in a)yield return j;}
            else yield return t;
            if(i.OpCode.FlowControl==FlowControl.Branch)yield break;
        }
        if(i.Next!=null)yield return i.Next;
    }
    static Dictionary<Instruction,int> RangeReaching(MethodDefinition m,int local,Instruction origin){
        Need(m.Body.ExceptionHandlers.Count==0&&m.Body.Instructions.Count<=4096);
        var states=new Dictionary<Instruction,int>();
        var q=new Queue<Instruction>();var first=m.Body.Instructions[0];
        states[first]=1;q.Enqueue(first);int n=0;
        while(q.Count!=0){
            Need(++n<=16384);
            var i=q.Dequeue();int v=states[i];
            if(StoreLocal(i)&&LocalIndex(i)==local)v=i==origin?2:4;
            foreach(var j in RangeEdges(i)){
                int prev;states.TryGetValue(j,out prev);int next=prev|v;
                if(next!=prev){states[j]=next;q.Enqueue(j);}
            }
        }
        return states;
    }
    static void RangeLocalRows(List<AssemblyDefinition> assemblies,List<MethodDefinition> methods,HashSet<string> targets,string output){
        var f=assemblies.SelectMany(a=>Types(a.MainModule.Types)).SelectMany(t=>t.Fields)
            .Single(x=>targets.Contains(Key(x))&&x.FieldType.FullName.StartsWith("System.Collections.Generic.List\u00601<",StringComparison.Ordinal));
        string key=Key(f),typ=f.FieldType.FullName;
        var rows=new List<string>{String.Join("\t",new[]{"field",B64(key),B64(typ)})};
        foreach(var m in methods){
            var refs=m.Body.Instructions.Where(i=>i.OpCode.Code==Code.Ldfld&&Key(i.Operand as FieldReference)==key).ToArray();
            if(refs.Length==0)continue;
            var b=Boundaries(m);
            foreach(var i in refs){
                Instruction count,call,store;
                if(FirstListConsumer(m,i,b,typ,0,out count)!="list_count_read")continue;
                Need(FirstListConsumer(m,count,b,typ,0,out call)=="call_argument");
                var mr=Ref(call);Need(mr!=null&&mr.DeclaringType.FullName=="UnityEngine.Random"&&mr.Name=="Range"
                    &&!mr.HasThis&&mr.ReturnType.FullName=="System.Int32"&&mr.Parameters.Count==2&&mr.Parameters.All(x=>x.ParameterType.FullName=="System.Int32"));
                Need(FirstListConsumer(m,call,b,typ,0,out store)=="local_store");
                int local=LocalIndex(store);Need(local>=0&&m.Body.Variables[local].VariableType.FullName=="System.Int32");
                int slot=Producer(call,1,b)==count?0:Producer(call,0,b)==count?1:-1;Need(slot>=0);
                string other="";
                try{int budget=256;other=WriterExpr(m,Producer(call,slot,b),b,new HashSet<string>(),0,ref budget);}
                catch(InvalidDataException){}
                bool addr=m.Body.Instructions.Any(x=>AddressLocal(x)&&LocalIndex(x)==local);
                Dictionary<Instruction,int> reach=null;
                if(!addr)try{reach=RangeReaching(m,local,store);}catch(InvalidDataException){}
                string mid=B64(MethodIdentity(m));
                rows.Add(String.Join("\t",new[]{"range",mid,count.Offset.ToString(),call.Offset.ToString(),slot.ToString(),B64(other),addr?"1":"0",
                    reach!=null?"1":"0",m.Body.Instructions.Count(x=>StoreLocal(x)&&LocalIndex(x)==local).ToString()}));
                foreach(var r in m.Body.Instructions.Where(x=>x.OpCode.Code.ToString().StartsWith("Ldloc",StringComparison.Ordinal)&&!AddressLocal(x)&&LocalIndex(x)==local)){
                    int state=0;if(reach!=null)reach.TryGetValue(r,out state);
                    Instruction end;string category=FirstListConsumer(m,r,b,typ,0,out end);
                    string field="",fieldThis="0",callee="",dispatch="0",argSlot="-1",calleeStores="";
                    if(category=="field_store"&&end!=null){
                        field=Key(end.Operand as FieldReference)??"";
                        var rec=Producer(end,1,b);if(end.OpCode.Code==Code.Stfld&&rec!=null&&ArgumentIndex(m,rec)==0&&m.HasThis&&Producer(end,0,b)==r)fieldThis="1";
                    }
                    if(category=="call_argument"&&end!=null){
                        var api=Ref(end);var d=ExactDefinition(api);var k=MethodKey(api);callee=k??"";
                        var slots=new List<int>();
                        for(int j=0;j<api.Parameters.Count;j++)if(Producer(end,j,b)==r)slots.Add(api.Parameters.Count-1-j);
                        if(slots.Count==1)argSlot=slots[0].ToString();
                        if(d!=null&&d.HasBody&&(end.OpCode.Code==Code.Call||!d.IsVirtual||d.IsFinal||d.DeclaringType.IsSealed)){
                            dispatch="1";
                            if(slots.Count==1&&d.Body.ExceptionHandlers.Count==0&&d.Body.Instructions.Count<=4096){
                                int a=slots[0]+(d.HasThis?1:0);var db=Boundaries(d);var keys=new HashSet<string>();
                                foreach(var w in d.Body.Instructions.Where(x=>x.OpCode.Code==Code.Stfld)){
                                    var rf=Producer(w,1,db);var val=Producer(w,0,db);
                                    var ff=w.Operand as FieldReference;
                                    if(d.HasThis&&rf!=null&&ArgumentIndex(d,rf)==0&&val!=null&&ArgumentIndex(d,val)==a&&ff!=null&&ff.FieldType.FullName=="System.Int32")keys.Add(Key(ff));
                                }
                                Need(keys.Count<=64&&keys.All(x=>x!=null));
                                calleeStores=String.Join(",",keys.Select(x=>B64(x)).OrderBy(x=>x,StringComparer.Ordinal));
                            }
                        }
                    }
                    rows.Add(String.Join("\t",new[]{"read",mid,r.Offset.ToString(),state.ToString(),category,B64(field),fieldThis,
                        B64(callee),dispatch,argSlot,calleeStores}));
                }
            }
        }
        Need(rows.Count<=4096);File.WriteAllLines(output,rows);
    }
'''
def patch(s):
    s=detail.patch(s)
    marker="    static void Inc(Dictionary<string,int> d,string key)"
    call='            CountConsumerDetailRows(assemblies,methods,writerFields,args[1]+".color-count-consumer-detail.tsv");'
    need(s.count(marker)==s.count(call)==1)
    return s.replace(marker,CS+"\n"+marker).replace(call,call+'\n            RangeLocalRows(assemblies,methods,writerFields,args[1]+".color-range-local.tsv");')

def operand_shape(s):
    if not s:return "unproved"
    e=base.parse_expr(fields.decode(s))
    while e[0]=="local":e=e[1]
    if e[0]=="i32":return "literal_zero" if e[1]==0 else "literal_nonzero"
    return "other_bounded_expression"

def parse(raw,detail_raw,index):
    ls=raw.splitlines();old=detail_raw.splitlines();need(2<=len(ls)<=4096 and ls[0]==old[0])
    sites=[p for l in old[1:] if (p:=l.split("\t"))[0]=="count"]
    need(len(sites)==1)
    mid,co,call=sites[0][1:4];count=None;rr=[];seen=set()
    for l in ls[1:]:
        p=l.split("\t");need(p[1]==mid)
        if p[0]=="range":
            need(len(p)==9 and p[2:4]==[co,call] and count is None)
            slot=int(p[4]);need(slot in (0,1) and slot==int(sites[0][11]))
            count=dict(count_operand_position="minimum" if slot==0 else "maximum",other_operand_shape=operand_shape(p[5]),
                local_address_taken=fields.flag(p[6]),normal_reaching_definitions_admitted=fields.flag(p[7]),local_store_sites=int(p[8]))
            need(count["local_store_sites"]>=1)
            continue
        need(p[0]=="read" and len(p)==11)
        off=int(p[2]);state=int(p[3]);need(0<=off<2**31 and off not in seen and 0<=state<=7);seen.add(off)
        category=consumers.classify(p[4]);field=fields.decode(p[5]);this=fields.flag(p[6]);callee=fields.decode(p[7])
        dispatch=fields.flag(p[8]);slot=int(p[9]);need(-1<=slot<16)
        stores={fields.decode(v) for v in p[10].split(",") if v}
        rr.append(dict(reaching_definition="exclusive_range" if state==2 else "mixed_range" if state&2 else "other_or_unreachable",
            first_consumer=category,direct_exact_index_store=category=="field_store" and field==index and this,
            exact_callee_argument_site=category=="call_argument" and bool(callee) and dispatch and slot>=0,
            exact_callee_argument_to_index_store_site=category=="call_argument" and dispatch and slot>=0 and index in stores))
    need(count is not None)
    exact=[r for r in rr if r["reaching_definition"]=="exclusive_range"]
    return dict(range_operands=count,local_read_sites=len(rr),
        reaching_definition_counts=dict(Counter(x["reaching_definition"] for x in rr)),
        exclusive_range_consumer_counts=dict(Counter(x["first_consumer"] for x in exact)),
        exclusive_range_direct_index_stores=sum(x["direct_exact_index_store"] for x in exact),
        exclusive_range_exact_callee_argument_sites=sum(x["exact_callee_argument_site"] for x in exact),
        exclusive_range_exact_callee_index_store_sites=sum(x["exact_callee_argument_to_index_store_site"] for x in exact),
        actual_random_result_verified=False,actual_index_store_execution_verified=False,complete_interprocedural_flow_verified=False)

def verify(a,o):
    expected=history();box={}
    old=up.numeric.managed.acquire;parse0=prior.prior.parse;detail0=detail.parse
    def acquire(manifest,root):
        p,q=old(manifest,root);box["dir"]=root.parent;return p,q
    def capture(raw):
        p=parse0(raw);d=box["dir"];box["range"]=(d/"events.tsv.color-range-local.tsv").read_text();return p
    def dparse(raw,consumer_raw,index):
        q=detail0(raw,consumer_raw,index);need(q==expected["count_consumer_provenance"])
        box["audit"]=parse(box["range"],raw,index);return q
    up.numeric.managed.acquire=acquire;prior.prior.parse=capture;detail.parse=dparse
    try:q=targets.report_seed();detail.verify(a,q)
    finally:up.numeric.managed.acquire=old;prior.prior.parse=parse0;detail.parse=detail0
    need(q==expected and "audit" in box)
    o.update(status="OBSERVED_COLOR_RANGE_LOCAL_FLOW",phase="complete",measurement_complete=True,
        original_count_consumer_receipt_reproduced=True,range_local_provenance=box["audit"],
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
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_RANGE_LOCAL_FLOW "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_RANGE_LOCAL_FLOW" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_real_patch(self):
        q=patch(Path("tools/white_mesh_batch/Wm01SkyboxColorTimeWriters.cs").read_text())
        self.assertIn("RangeLocalRows(assemblies,methods,writerFields",q)
        with self.assertRaises(Exception):patch(q)
    def test_literal_shape(self):
        import base64
        b=lambda x:base64.b64encode(x.encode()).decode()
        self.assertEqual(operand_shape(b("(i32 0)")),"literal_zero")
        self.assertEqual(operand_shape(b("(i32 -4)")),"literal_nonzero")
        self.assertEqual(operand_shape(""),"unproved")
    def test_reaching_classification(self):
        import base64
        b=lambda x:base64.b64encode(x.encode()).decode()
        m=b("private_method");h="\t".join(("field",b("private"),b("type")))
        d=["count",m,"1","2",*[""]*15];d[11]="1"
        old=h+"\n"+"\t".join(d)
        raw=h+"\n"+"\t".join(("range",m,"1","2","1",b("(i32 0)"),"0","1","1"))+"\n"
        raw+="\t".join(("read",m,"5","2","field_store",b("index"),"1","","0","-1",""))+"\n"
        raw+="\t".join(("read",m,"6","6","field_store",b("index"),"1","","0","-1",""))
        q=parse(raw,old,"index")
        self.assertEqual(q["exclusive_range_direct_index_stores"],1)
        self.assertEqual(q["reaching_definition_counts"],{"exclusive_range":1,"mixed_range":1})
        self.assertNotIn("private",json.dumps(q))
if __name__=="__main__":raise SystemExit(main())
