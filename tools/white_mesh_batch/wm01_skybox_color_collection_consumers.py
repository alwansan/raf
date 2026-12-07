"""Bounded first-consumer census for the exact original color list.

Reproduce the prior list/CFG receipts. Inspect straight-line stack uses
of each exact field load, of Count, and any directly returned list alias.
Do not claim complete alias tracking, executed calls, or actual list state.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_color_collection_guards as guards

uses=guards.uses
need=uses.need
targets=uses.targets
fields=uses.fields

def history():
    guards.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47912157636.json").read_text());q=r["observation"]
    need(r["run_id"]==47912157636 and r["job_id"]==146952268940 and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_COLOR_COLLECTION_GUARDS" and q["normal_cfg_admitted_methods"]==5
        and q["exact_count_conditionals"]==0 and q["empty_count_assumed_reachable_index_reads"]==11)
    return q

CS=r'''
    static string FirstListConsumer(MethodDefinition m,Instruction start,HashSet<Instruction> bounds,string typ,int depth,out Instruction end){
        end=null;
        Need(depth<=4);
        int above=0,n=0;
        for(var i=start.Next;i!=null;i=i.Next){
            if(++n>128||bounds.Contains(i))return "unresolved_block";
            var op=i.OpCode.Code;var flow=i.OpCode.FlowControl;
            if(op==Code.Ret){
                if(above==0&&m.ReturnType.FullName!="System.Void"){end=i;return "returned_value";}
                return "unresolved_stack";
            }
            if(flow==FlowControl.Branch||flow==FlowControl.Throw||flow==FlowControl.Break||flow==FlowControl.Return)
                return "unresolved_block";
            int pop,push;
            if(!Stack(i,out pop,out push))return op==Code.Dup?"unresolved_dup":"unresolved_stack";
            if(above>=pop){
                above=above-pop+push;
                if(above>256||flow==FlowControl.Cond_Branch)return "unresolved_block";
                continue;
            }
            end=i;
            if(flow==FlowControl.Cond_Branch)return "conditional";
            if(StoreLocal(i))return "local_store";
            if(op==Code.Stfld||op==Code.Stsfld)return "field_store";
            if(op==Code.Pop)return "discarded";
            if(op==Code.Ceq||op==Code.Cgt||op==Code.Cgt_Un||op==Code.Clt||op==Code.Clt_Un)
                return "comparison";
            if(BinaryOp(op)!=null)return "arithmetic";
            var mr=Ref(i);
            if(mr!=null){
                if(mr.HasThis&&above==pop-1&&mr.DeclaringType.FullName==typ){
                    var k=MethodKey(mr);Need(k!=null);
                    string scope=k.Split('|')[0].Split(',')[0];
                    bool known=scope=="mscorlib"||scope=="System.Collections"||scope=="System.Private.CoreLib"||scope=="netstandard";
                    if(known&&mr.Name=="get_Count"&&mr.Parameters.Count==0)return "list_count_read";
                    if(known&&mr.Name=="get_Item"&&mr.Parameters.Count==1)return "list_index_read";
                    if(known&&(mr.Name=="Add"||mr.Name=="AddRange"||mr.Name=="Clear"||mr.Name=="Insert"||mr.Name=="Remove"||mr.Name=="RemoveAt"||mr.Name=="set_Item"||mr.Name=="Sort"||mr.Name=="Reverse"))return "list_mutation_candidate";
                    return "other_list_receiver";
                }
                return mr.HasThis&&above==pop-1?"other_receiver":"call_argument";
            }
            if(op==Code.Castclass||op==Code.Isinst)return "cast_or_type_test";
            return "other_consumption";
        }
        return "unresolved_end";
    }
    static string ConsumerChain(MethodDefinition m,Instruction i,HashSet<Instruction> bounds,string typ){
        Instruction end;
        string k=FirstListConsumer(m,i,bounds,typ,0,out end);
        if(k=="comparison"||k=="arithmetic"){
            Instruction tail;return k+"_"+FirstListConsumer(m,end,bounds,typ,1,out tail);
        }
        return k;
    }
    static void CollectionConsumerRows(List<AssemblyDefinition> assemblies,List<MethodDefinition> methods,HashSet<string> targets,string output){
        var f=assemblies.SelectMany(a=>Types(a.MainModule.Types)).SelectMany(t=>t.Fields)
            .Single(x=>targets.Contains(Key(x))&&x.FieldType.FullName.StartsWith("System.Collections.Generic.List\u00601<",StringComparison.Ordinal));
        string key=Key(f),typ=f.FieldType.FullName;
        var rows=new List<string>{String.Join("\t",new[]{"field",B64(key),B64(typ)})};
        var alias=new HashSet<string>();
        foreach(var m in methods){
            var refs=m.Body.Instructions.Where(i=>i.OpCode.Code==Code.Ldfld&&Key(i.Operand as FieldReference)==key).ToArray();
            if(refs.Length==0)continue;
            var b=Boundaries(m);
            foreach(var i in refs){
                Instruction end;string k=FirstListConsumer(m,i,b,typ,0,out end);
                rows.Add(String.Join("\t",new[]{"load",B64(MethodIdentity(m)),i.Offset.ToString(),k,Lifecycle(m)?"1":"0"}));
                if(k=="returned_value"&&m.ReturnType.FullName==typ){
                    var mk=MethodKey(m);Need(mk!=null);alias.Add(mk);
                }
                if(k=="list_count_read")rows.Add(String.Join("\t",new[]{"count",B64(MethodIdentity(m)),end.Offset.ToString(),ConsumerChain(m,end,b,typ),Lifecycle(m)?"1":"0"}));
            }
        }
        Need(alias.Count<=8);
        foreach(var m in methods){
            HashSet<Instruction> b=null;
            foreach(var i in m.Body.Instructions){
                var mr=Ref(i);var k=MethodKey(mr);
                if(k==null||!alias.Contains(k))continue;
                if(b==null)b=Boundaries(m);
                string mode=i.OpCode.Code==Code.Call?"direct":"virtual";
                var d=ExactDefinition(mr);Need(d!=null&&d.HasBody&&d.ReturnType.FullName==typ);
                // A declaration match alone does not prove virtual dispatch.
                bool exactDispatch=mode=="direct"||!d.IsVirtual||d.IsFinal||d.DeclaringType.IsSealed;
                rows.Add(String.Join("\t",new[]{"alias_call",B64(MethodIdentity(m)),i.Offset.ToString(),ConsumerChain(m,i,b,typ),Lifecycle(m)?"1":"0",exactDispatch?"1":"0"}));
            }
        }
        rows.Add(String.Join("\t",new[]{"alias_methods",alias.Count.ToString()}));
        Need(rows.Count<=4096);
        File.WriteAllLines(output,rows);
    }
'''
def patch(s):
    s=guards.patch(s)
    marker="    static void Inc(Dictionary<string,int> d,string key)"
    call='            CollectionGuardRows(assemblies,methods,writerFields,args[1]+".color-collection-guards.tsv");'
    need(s.count(marker)==s.count(call)==1)
    return s.replace(marker,CS+"\n"+marker).replace(call,call+'\n            CollectionConsumerRows(assemblies,methods,writerFields,args[1]+".color-collection-consumers.tsv");')

CATEGORIES={"unresolved_block","unresolved_stack","unresolved_dup","unresolved_end","returned_value","conditional","local_store","field_store","discarded","comparison","arithmetic","list_count_read","list_index_read","list_mutation_candidate","other_list_receiver","other_receiver","call_argument","cast_or_type_test","other_consumption"}
def classify(k):
    need(k in CATEGORIES or any(k==p+"_"+x for p in ("comparison","arithmetic") for x in CATEGORIES))
    return k

def parse(raw,ref_raw):
    ls=raw.splitlines();need(2<=len(ls)<=4096)
    h=ls[0].split("\t");need(len(h)==3 and h[0]=="field")
    old=ref_raw.splitlines();need(old[0]==ls[0])
    expected=set()
    count_sites=set()
    for l in old[1:]:
        p=l.split("\t")
        if p[0]=="ref" and p[3]=="Ldfld":expected.add((fields.decode(p[1]),int(p[2])))
        elif p[0]=="call" and fields.decode(p[5])=="get_Count" and p[7]=="receiver":count_sites.add((fields.decode(p[1]),int(p[2])))
    need(len(expected)==13 and len(count_sites)==1)
    all_rows={k:[] for k in ("load","count","alias_call")};seen=set();aliases=None
    for l in ls[1:]:
        p=l.split("\t");kind=p[0]
        if kind=="alias_methods":
            need(aliases is None and len(p)==2);aliases=int(p[1]);need(0<=aliases<=8);continue
        need(kind in all_rows and len(p)==(6 if kind=="alias_call" else 5))
        m=fields.decode(p[1]);off=int(p[2]);need(m and 0<=off<2**31 and (kind,m,off) not in seen)
        seen.add((kind,m,off));k=classify(p[3]);life=fields.flag(p[4])
        exact=fields.flag(p[5]) if kind=="alias_call" else None
        all_rows[kind].append((m,off,k,life,exact))
    need(aliases is not None and {(m,i) for m,i,*_ in all_rows["load"]}==expected)
    need({(m,i) for m,i,*_ in all_rows["count"]}<=count_sites)
    def group(rows):
        return dict(sites=len(rows),distinct_methods=len({r[0] for r in rows}),
            consumer_counts=dict(Counter(r[2] for r in rows)),named_lifecycle_sites=sum(r[3] for r in rows))
    loads=group(all_rows["load"]);count=group(all_rows["count"]);calls=group(all_rows["alias_call"])
    calls["exact_dispatch_sites"]=sum(r[4] is True for r in all_rows["alias_call"])
    calls["unproved_dispatch_sites"]=sum(r[4] is False for r in all_rows["alias_call"])
    return dict(exact_field_loads=loads,count_result_consumers=count,count_sites_unresolved=len(count_sites)-count["sites"],
        direct_list_return_alias_methods=aliases,declared_alias_caller_consumers=calls,full_alias_analysis_verified=False,
        actual_collection_mutation_verified=False)

def verify(a,o):
    expected=history();box={}
    old=uses.up.numeric.managed.acquire;parse0=uses.prior.prior.parse;parse_guard=guards.parse
    def acquire(manifest,root):
        p,q=old(manifest,root);box["dir"]=root.parent;return p,q
    def capture(raw):
        p=parse0(raw);d=box["dir"]
        box["consumers"]=(d/"events.tsv.color-collection-consumers.tsv").read_text()
        box["refs"]=(d/"events.tsv.color-collection-uses.tsv").read_text()
        return p
    def guard_parse(raw,ref):
        q=parse_guard(raw,ref);box["audit"]=parse(box["consumers"],box["refs"]);return q
    uses.up.numeric.managed.acquire=acquire;uses.prior.prior.parse=capture;guards.parse=guard_parse
    try:q=targets.report_seed();guards.verify(a,q)
    finally:uses.up.numeric.managed.acquire=old;uses.prior.prior.parse=parse0;guards.parse=parse_guard
    need(q==expected and "audit" in box)
    o.update(status="OBSERVED_COLOR_COLLECTION_CONSUMERS",phase="complete",measurement_complete=True,
        original_collection_guard_receipt_reproduced=True,consumer_provenance=box["audit"],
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
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_COLLECTION_CONSUMERS "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_COLLECTION_CONSUMERS" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_real_patch(self):
        q=patch(Path("tools/white_mesh_batch/Wm01SkyboxColorTimeWriters.cs").read_text())
        self.assertIn("CollectionConsumerRows(assemblies,methods,writerFields",q)
        with self.assertRaises(Exception):patch(q)
    def test_category_allowlist(self):
        self.assertEqual(classify("comparison_conditional"),"comparison_conditional")
        self.assertEqual(classify("returned_value"),"returned_value")
        with self.assertRaises(Exception):classify("private_method_name")
    def test_exact_reference_census(self):
        import base64
        b=lambda s:base64.b64encode(s.encode()).decode()
        h="\t".join(("field",b("private"),b("type")))
        m=b("method");old=[h];new=[h]
        for i in range(13):
            old.append("\t".join(("ref",m,str(i),"Ldfld","0","0")))
            new.append("\t".join(("load",m,str(i),"returned_value" if i==0 else "list_index_read","0")))
        old.append("\t".join(("call",m,"20",b("key"),b("type"),b("get_Count"),"0","receiver","0","0","0",b("expr"))))
        new.extend(["\t".join(("alias_call",m,"30","list_mutation_candidate","0","1")),"alias_methods\t1"])
        q=parse("\n".join(new),"\n".join(old))
        self.assertEqual(q["exact_field_loads"]["sites"],13)
        self.assertEqual(q["declared_alias_caller_consumers"]["exact_dispatch_sites"],1)
        self.assertNotIn("private",json.dumps(q))
        with self.assertRaises(Exception):parse("\n".join(new[1:]),"\n".join(old))
if __name__=="__main__":raise SystemExit(main())
