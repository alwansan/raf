"""Bounded IL control-flow audit for the exact saved-empty color list.

Trace direct Count comparisons, then graph reachability of index reads.
Unknown conditions retain both edges. Exceptional control flow, indirect
calls and unknown index values are not runtime execution evidence.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter,deque
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_color_collection_uses as uses

need=uses.need
targets=uses.targets
base=uses.base
fields=uses.fields
MAX=4096
def history():
    uses.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47908376688.json").read_text());q=r["observation"]
    need(r["run_id"]==47908376688 and r["job_id"]==146938883029 and r["conclusion"]=="success"
        and r["head_sha"]=="2a0ee501c3aabf3c220a791b916639bccb07f50b" and q["status"]=="OBSERVED_COLOR_COLLECTION_USES")
    p=q["list_use_provenance"];need(p["exact_field_reference_sites"]==14 and p["distinct_referencing_methods"]==5
        and p["call_operand_rows"][0]["public_list_apis"]=={"get_Count":1,"get_Item":11})
    r=json.loads(Path("clients/WHITE_MESH/actual-47908481242.json").read_text());p=r["observation"]
    need(r["run_id"]==47908481242 and r["conclusion"]=="success" and p["editor_android_saved_time_evaluation_exact"]
        and p["editor_android_samples"]["all_sample_bits_exact"] and p["actual_android_vulkan_player"])
    return q

CS=r'''
    static string EmptyListValue(MethodDefinition m,Instruction i,HashSet<Instruction> b,string key,string typ,int depth){
        Need(i!=null&&depth<=12);
        var mr=Ref(i);
        if(mr!=null&&mr.DeclaringType.FullName==typ&&mr.Name=="get_Count"&&mr.Parameters.Count==0&&mr.HasThis){
            var k=MethodKey(mr);Need(k!=null&&(k.StartsWith("mscorlib,",StringComparison.Ordinal)||k.StartsWith("mscorlib|",StringComparison.Ordinal)||k.StartsWith("System.Collections,",StringComparison.Ordinal)));
            var used=new HashSet<string>();int budget=256;
            var e=WriterExpr(m,Producer(i,0,b),b,used,0,ref budget);
            Need(e==Node("field",B64(key),B64(typ),Node("this")));
            return "count";
        }
        var c=i.OpCode.Code;
        if(c==Code.Ldc_I4||c==Code.Ldc_I4_S||c.ToString().StartsWith("Ldc_I4_",StringComparison.Ordinal)){
            int v=c==Code.Ldc_I4||c==Code.Ldc_I4_S?Convert.ToInt32(i.Operand):c==Code.Ldc_I4_M1?-1:Int32.Parse(c.ToString().Substring(c.ToString().Length-1));
            return "i:"+v.ToString(System.Globalization.CultureInfo.InvariantCulture);
        }
        if(c==Code.Ceq||c==Code.Cgt||c==Code.Cgt_Un||c==Code.Clt||c==Code.Clt_Un){
            return c.ToString()+"("+EmptyListValue(m,Producer(i,1,b),b,key,typ,depth+1)+","+EmptyListValue(m,Producer(i,0,b),b,key,typ,depth+1)+")";
        }
        throw new InvalidDataException("empty_list_value_unproved");
    }
    static void CollectionGuardRows(List<AssemblyDefinition> assemblies,List<MethodDefinition> methods,HashSet<string> targets,string output){
        var def=assemblies.SelectMany(a=>Types(a.MainModule.Types)).SelectMany(t=>t.Fields).Single(f=>targets.Contains(Key(f))&&f.FieldType.FullName.StartsWith("System.Collections.Generic.List\u00601<",StringComparison.Ordinal));
        string key=Key(def),typ=def.FieldType.FullName;
        var rows=new List<string>{String.Join("\t",new[]{"field",B64(key),B64(typ)})};
        foreach(var m in methods){
            var refs=m.Body.Instructions.Where(i=>Key(i.Operand as FieldReference)==key).ToArray();
            if(refs.Length==0)continue;
            Need(m.Body.Instructions.Count<=4096);
            string mid=B64(MethodIdentity(m));var b=Boundaries(m);
            rows.Add(String.Join("\t",new[]{"method",mid,m.Body.Instructions[0].Offset.ToString(),m.Body.ExceptionHandlers.Count.ToString(),m.IsConstructor?"1":"0",Lifecycle(m)?"1":"0"}));
            foreach(var i in m.Body.Instructions){
                var op=i.OpCode.Code;var flow=i.OpCode.FlowControl;string tag="other",guard="",role="";
                var next=new List<Instruction>();
                if(flow==FlowControl.Cond_Branch){
                    var arr=i.Operand as Instruction[];
                    var t=i.Operand as Instruction;
                    if(arr!=null){tag="switch";next.AddRange(arr);Need(i.Next!=null);next.Add(i.Next);}
                    else{
                        Need(t!=null&&i.Next!=null);tag="conditional";next.Add(t);next.Add(i.Next);
                        try{
                            int pop,push;Need(Stack(i,out pop,out push)&&(pop==1||pop==2));
                            var v=EmptyListValue(m,Producer(i,pop-1,b),b,key,typ,0);
                            if(pop==2)v+=";"+EmptyListValue(m,Producer(i,0,b),b,key,typ,0);
                            if(v.Contains("count"))guard=v;
                        }catch(InvalidDataException){}
                    }
                }else if(flow==FlowControl.Branch){
                    var t=i.Operand as Instruction;Need(t!=null);tag="branch";next.Add(t);
                }else if(flow==FlowControl.Return||flow==FlowControl.Throw){tag="terminal";}
                else {if(i.Next!=null)next.Add(i.Next);}
                var mr=Ref(i);
                if(mr!=null&&mr.DeclaringType.FullName==typ&&mr.HasThis&&(mr.Name=="get_Count"||mr.Name=="get_Item")){
                    int pop,push;Need(Stack(i,out pop,out push));
                    try{
                        var used=new HashSet<string>();int budget=256;
                        var e=WriterExpr(m,Producer(i,pop-1,b),b,used,0,ref budget);
                        if(e==Node("field",B64(key),B64(typ),Node("this")))role=mr.Name;
                    }catch(InvalidDataException){}
                }
                if(Key(i.Operand as FieldReference)==key)role="field:"+op.ToString();
                rows.Add(String.Join("\t",new[]{"node",mid,i.Offset.ToString(),tag,op.ToString(),String.Join(",",next.Select(x=>x.Offset.ToString())),role,guard}));
            }
        }
        Need(rows.Count<=20481);
        File.WriteAllLines(output,rows);
    }
'''
def patch(s):
    s=uses.patch(s)
    marker="    static void Inc(Dictionary<string,int> d,string key)"
    call='            CollectionUseRows(assemblies,methods,writerFields,args[1]+".color-collection-uses.tsv");'
    need(s.count(marker)==s.count(call)==1)
    return s.replace(marker,CS+"\n"+marker).replace(call,call+'\n            CollectionGuardRows(assemblies,methods,writerFields,args[1]+".color-collection-guards.tsv");')

def eval_expr(s,count):
    if s=="count":return count
    if s.startswith("i:"):
        x=int(s[2:]);need(-2**31<=x<2**31);return x
    i=s.index("(");need(s.endswith(")"));op=s[:i];v=s[i+1:-1];level=0
    for j,c in enumerate(v):
        if c=="(":level+=1
        elif c==")":level-=1
        elif c=="," and level==0:break
    else:raise ValueError("expression_arity")
    a,b=eval_expr(v[:j],count),eval_expr(v[j+1:],count)
    need(op in ("Ceq","Cgt","Cgt_Un","Clt","Clt_Un"))
    if op.endswith("_Un"):a&=0xffffffff;b&=0xffffffff
    return int(a==b if op=="Ceq" else a>b if op.startswith("Cgt") else a<b)

def decide(op,expr,count):
    if not expr:return None
    v=[eval_expr(x,count) for x in expr.split(";")];op=op.removesuffix("_S")
    if op in ("Brtrue","Brfalse"):
        need(len(v)==1);return bool(v[0]) if op=="Brtrue" else not bool(v[0])
    need(len(v)==2)
    a,b=v
    if op.endswith("_Un"):a&=0xffffffff;b&=0xffffffff;op=op[:-3]
    f={"Beq":a==b,"Bne":a!=b,"Bgt":a>b,"Bge":a>=b,"Blt":a<b,"Ble":a<=b}
    need(op in f);return f[op]

def reach(nodes,entry,count=None):
    seen=set();q=deque([entry]);restricted=0
    while q:
        i=q.popleft()
        if i in seen:continue
        seen.add(i);need(i in nodes and len(seen)<=MAX)
        tag,op,edges,role,expr=nodes[i]
        if count is not None and tag=="conditional" and expr:
            x=decide(op,expr,count);need(x is not None and len(edges)==2);edges=[edges[0 if x else 1]];restricted+=1
        q.extend(edges)
    return seen,restricted

def parse(raw,expected):
    ls=raw.splitlines();need(2<=len(ls)<=20481)
    h=ls[0].split("\t");need(len(h)==3 and h[0]=="field")
    methods={}
    for line in ls[1:]:
        a=line.split("\t");kind=a[0];mid=fields.decode(a[1]);need(mid)
        if kind=="method":
            need(len(a)==6 and mid not in methods);methods[mid]=dict(entry=int(a[2]),handlers=int(a[3]),constructor=fields.flag(a[4]),lifecycle=fields.flag(a[5]),nodes={})
        else:
            need(kind=="node" and len(a)==8 and mid in methods)
            i=int(a[2]);tag,op=a[3:5];e=[int(x) for x in a[5].split(",") if x];role,expr=a[6:8]
            n=methods[mid]["nodes"];need(i not in n and len(n)<MAX and i>=0 and tag in ("other","conditional","switch","branch","terminal"))
            need(role in ("","get_Count","get_Item","field:Ldfld","field:Ldflda","field:Stfld","field:Ldsfld","field:Ldsflda","field:Stsfld","field:Ldtoken"))
            n[i]=(tag,op,e,role,expr)
    need(len(methods)==expected["distinct_referencing_methods"])
    refcounts=Counter();calls=Counter();out=[]
    for m in methods.values():
        n=m["nodes"];need(n and m["entry"] in n and all(i in n for v in n.values() for i in v[2]))
        refcounts.update(v[3][6:] for v in n.values() if v[3].startswith("field:"))
        calls.update(v[3] for v in n.values() if v[3] in ("get_Count","get_Item"))
        row=dict(constructor=m["constructor"],named_lifecycle=m["lifecycle"],exception_handler_count=m["handlers"],
            direct_count_reads=sum(v[3]=="get_Count" for v in n.values()),direct_index_reads=sum(v[3]=="get_Item" for v in n.values()),
            exact_count_conditionals=sum(v[0]=="conditional" and bool(v[4]) for v in n.values()),
            reference_opcode_counts=dict(Counter(v[3][6:] for v in n.values() if v[3].startswith("field:"))))
        if m["handlers"]==0:
            try:
                allr,_=reach(n,m["entry"]);empty,restricted=reach(n,m["entry"],0)
                ix={i for i,v in n.items() if v[3]=="get_Item"}
                row.update(state="bounded_normal_cfg",normal_reachable_index_reads=len(ix&allr),
                    empty_count_assumed_reachable_index_reads=len(ix&empty),empty_count_assumed_pruned_index_reads=len(ix&(allr-empty)),
                    reached_exact_empty_count_conditions=restricted)
            except Exception:row["state"]="unsupported_count_expression"
        else:row["state"]="exceptional_cfg_unproved"
        out.append(row)
    need(dict(refcounts)==expected["reference_opcode_counts"] and dict(calls)==expected["call_operand_rows"][0]["public_list_apis"])
    # Stable anonymous rows; no method names, code, offsets or private constants.
    return sorted(out,key=lambda r:json.dumps(r,sort_keys=True))

def verify(a,o):
    expected=history();box={}
    old=uses.up.numeric.managed.acquire;parse0=uses.prior.prior.parse;report0=uses.report
    def acquire(manifest,root):
        p,q=old(manifest,root);box["dir"]=root.parent;return p,q
    def capture(raw):
        p=parse0(raw);box["guards"]=(box["dir"]/"events.tsv.color-collection-guards.tsv").read_text();return p
    def report(refs,calls):
        q=report0(refs,calls);need(q==expected["list_use_provenance"])
        box["rows"]=parse(box["guards"],q);return q
    uses.up.numeric.managed.acquire=acquire;uses.prior.prior.parse=capture;uses.report=report
    try:q=targets.report_seed();uses.verify(a,q)
    finally:uses.up.numeric.managed.acquire=old;uses.prior.prior.parse=parse0;uses.report=report0
    need(q==expected and "rows" in box);r=box["rows"]
    o.update(status="OBSERVED_COLOR_COLLECTION_GUARDS",phase="complete",measurement_complete=True,
        original_collection_receipt_reproduced=True,anonymous_method_rows=r,
        exact_count_conditionals=sum(x["exact_count_conditionals"] for x in r),
        normal_cfg_admitted_methods=sum(x["state"]=="bounded_normal_cfg" for x in r),
        empty_count_assumed_pruned_index_reads=sum(x.get("empty_count_assumed_pruned_index_reads",0) for x in r),
        empty_count_assumed_reachable_index_reads=sum(x.get("empty_count_assumed_reachable_index_reads",0) for x in r),
        live_collection_empty_verified=False,actual_control_flow_verified=False,actual_curve_value_verified=False,
        original_scene_repair_verified=False,original_runtime_numeric_value_verified=False,original_managed_execution_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("patch","verify"))
    for k in ("manifest","exe","texture-exe","layout","out","cs"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="patch":a.out.write_text(patch(a.cs.read_text()));return 0
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_COLLECTION_GUARDS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_COLLECTION_GUARDS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_real_patch(self):
        s=Path("tools/white_mesh_batch/Wm01SkyboxColorTimeWriters.cs").read_text();q=patch(s)
        self.assertIn("CollectionGuardRows(assemblies,methods,writerFields",q)
        with self.assertRaises(Exception):patch(q)
    def test_branch_comparisons(self):
        self.assertTrue(decide("Brfalse_S","count",0));self.assertFalse(decide("Brfalse_S","count",1))
        self.assertTrue(decide("Brtrue","Ceq(count,i:0)",0));self.assertFalse(decide("Bgt","count;i:0",0))
        self.assertTrue(decide("Bgt_Un","i:-1;count",0))
    def test_unknown_retains_edges(self):
        n={0:("conditional","Brfalse",[2,1],"","count"),1:("other","Call",[2],"get_Item",""),2:("terminal","Ret",[],"","")}
        self.assertEqual(reach(n,0)[0],{0,1,2});self.assertEqual(reach(n,0,0)[0],{0,2})
        n[0]=("conditional","Brfalse",[2,1],"","")
        self.assertEqual(reach(n,0,0)[0],{0,1,2})
if __name__=="__main__":raise SystemExit(main())
