"""Audit the exact ordinal4 formula's saved-empty list usage in authenticated IL.

This is a bounded direct-reference census, not alias analysis or lifecycle
execution. No private field identities, method names, offsets, or operands
leave the runner. Keep unresolved and escaping references separate.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_saved_return_time_dependency as dep

need=dep.need
up=dep.time.upstream
base=up.base
prior=up.prior
fields=up.fields
numeric=up.numeric
targets=dep.targets

def history():
    dep.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47900158406.json").read_text());q=r["observation"]
    need(r["run_id"]==47900158406 and r["job_id"]==146912643007 and r["conclusion"]=="success"
        and q["status"]=="OBSERVED_SAVED_RETURN_TIME_DEPENDENCY" and q["exact_saved_return_time_dependencies"]==4)
    s=json.loads(Path("clients/WHITE_MESH/actual-47679506168.json").read_text())["observation"]
    need(s["path_state_counts"]=={"empty_exact_list":2,"exact_prefix_pointer_boundary":4})
    return q

# Compile only in the private runner; inherited IL sidecars unchanged.
CS=r'''
    static void CollectionUseRows(List<AssemblyDefinition> assemblies,List<MethodDefinition> methods,HashSet<string> targets,string output){
        var defs=assemblies.SelectMany(a=>Types(a.MainModule.Types)).SelectMany(t=>t.Fields)
            .Where(f=>targets.Contains(Key(f))&&f.FieldType.FullName.StartsWith("System.Collections.Generic.List\u00601<",StringComparison.Ordinal)).ToArray();
        Need(defs.Length==1);
        var field=defs[0];string key=Key(field);
        var rows=new List<string>{String.Join("\t",new[]{"field",B64(key),B64(field.FieldType.FullName)})};
        foreach(var m in methods){
            var refs=m.Body.Instructions.Where(i=>Key(i.Operand as FieldReference)==key).ToArray();
            if(refs.Length==0)continue;
            foreach(var i in refs)rows.Add(String.Join("\t",new[]{"ref",B64(MethodIdentity(m)),i.Offset.ToString(),i.OpCode.Code.ToString(),
                m.IsConstructor?"1":"0",Lifecycle(m)?"1":"0"}));
            var b=Boundaries(m);
            foreach(var i in m.Body.Instructions){
                var mr=Ref(i);if(mr==null)continue;
                int pop,push;if(!Stack(i,out pop,out push)||pop>16)continue;
                for(int j=pop-1;j>=0;j--){
                    string expr;var used=new HashSet<string>();
                    try{int budget=256;expr=WriterExpr(m,Producer(i,j,b),b,used,0,ref budget);}
                    catch(InvalidDataException){continue;}
                    if(!used.Contains(key))continue;
                    string mk=MethodKey(mr);Need(mk!=null);
                    string role=mr.HasThis&&j==pop-1?"receiver":"argument";
                    rows.Add(String.Join("\t",new[]{"call",B64(MethodIdentity(m)),i.Offset.ToString(),B64(mk),
                        B64(mr.DeclaringType.FullName),B64(mr.Name),mr.Parameters.Count.ToString(),role,
                        j.ToString(),m.IsConstructor?"1":"0",Lifecycle(m)?"1":"0",B64(expr)}));
                }
            }
            Need(rows.Count<=4096);
        }
        File.WriteAllLines(output,rows);
    }
'''
def patch(s):
    marker="    static void Inc(Dictionary<string,int> d,string key)"
    call="            File.WriteAllLines(args[1]+\".color-writer-fields.tsv\",writerFieldRows);"
    need(s.count(marker)==s.count(call)==1 and "static void CollectionUseRows(" not in s)
    return s.replace(marker,CS+"\n"+marker).replace(call,call+"\n            CollectionUseRows(assemblies,methods,writerFields,args[1]+\".color-collection-uses.tsv\");")

# Fixed public list methods only; check declaring constructed type, assembly
# and arity. Do not classify calls via a nested value as mutations of the list.
READ={"get_Count":0,"get_Item":1,"get_Capacity":0,"Contains":1,"IndexOf":1,"GetEnumerator":0,"ToArray":0,
      "Exists":1,"Find":1,"FindIndex":1,"TrueForAll":1}
WRITE={"Add":1,"AddRange":1,"Clear":0,"Insert":2,"InsertRange":2,"Remove":1,"RemoveAll":1,"RemoveAt":1,
       "RemoveRange":2,"set_Item":2,"Reverse":0,"Sort":0,"set_Capacity":1,"TrimExcess":0}

def direct(e,key,typ):
    while e[0]=="local":e=e[1]
    return e==("field",key,typ,("this",))

def parse(raw,key,typ):
    lines=raw.splitlines();need(2<=len(lines)<=4096)
    first=lines[0].split("\t");need(len(first)==3 and first[0]=="field" and fields.decode(first[1])==key and fields.decode(first[2])==typ)
    references=[];calls=[];seen=set()
    for l in lines[1:]:
        p=l.split("\t")
        need(p[0] in ("ref","call") and len(p)==(6 if p[0]=="ref" else 12))
        m=fields.decode(p[1]);offset=int(p[2]);need(m and 0<=offset<2**31)
        identity=(p[0],m,offset) if p[0]=="ref" else (p[0],m,offset,p[8])
        need(identity not in seen);seen.add(identity)
        if p[0]=="ref":
            op=p[3];need(op in ("Ldfld","Ldflda","Stfld","Ldsfld","Ldsflda","Stsfld","Ldtoken"))
            references.append((m,op,fields.flag(p[4]),fields.flag(p[5])))
            continue
        mk,owner,name=map(fields.decode,p[3:6])
        arity=int(p[6]);role=p[7];need(0<=arity<=16 and role in ("receiver","argument") and 0<=int(p[8])<=16)
        constructor,lifecycle=fields.flag(p[9]),fields.flag(p[10])
        e=base.parse_expr(fields.decode(p[11]))
        is_direct=direct(e,key,typ)
        scope=mk.split("|",1)[0].split(",",1)[0]
        if not is_direct:kind,label="nested_expression","unclassified"
        elif role=="argument":kind,label="direct_argument_escape","unclassified"
        elif owner!=typ or scope not in ("mscorlib","System.Collections","System.Private.CoreLib","netstandard"):
            kind,label="unresolved_receiver_api","unclassified"
        elif READ.get(name)==arity:kind,label="known_read",name
        elif WRITE.get(name)==arity:kind,label="known_mutation_or_reorder",name
        else:kind,label="unresolved_receiver_api","unclassified"
        calls.append((m,kind,label,constructor,lifecycle))
    need(references and all(m in {r[0] for r in references} for m,*_ in calls))
    return references,calls

def report(refs,calls):
    methods={r[0] for r in refs}
    rows=[]
    for kind in ("known_read","known_mutation_or_reorder","direct_argument_escape","nested_expression","unresolved_receiver_api"):
        group=[r for r in calls if r[1]==kind]
        rows.append(dict(category=kind,sites=len(group),distinct_methods=len({r[0] for r in group}),
            constructor_sites=sum(r[3] for r in group),named_lifecycle_sites=sum(r[4] for r in group),
            public_list_apis=dict(Counter(r[2] for r in group if r[2]!="unclassified"))))
    return dict(exact_field_reference_sites=len(refs),reference_opcode_counts=dict(Counter(r[1] for r in refs)),
        distinct_referencing_methods=len(methods),direct_reference_methods_without_admitted_call=len(methods-{r[0] for r in calls}),
        call_operand_rows=rows,exact_direct_list_receiver_sites=sum(r[1] in ("known_read","known_mutation_or_reorder","unresolved_receiver_api") for r in calls),
        alias_complete=False,actual_collection_mutation_verified=False)

def verify(a,o):
    expected=history();box={}
    old_acquire=numeric.managed.acquire;old_parse=prior.prior.parse;old_summary=up.summarize
    def acquire(manifest,root):
        p,q=old_acquire(manifest,root);box["dir"]=root.parent;return p,q
    def capture(raw):
        p=old_parse(raw)
        box["sidecar"]=(box["dir"]/"events.tsv.color-collection-uses.tsv").read_text()
        return p
    def summarize(row,field_map,writer_rows,dependency_fields,formula_expected,upstream_rows,upstream_fields,expected_up,original_summary):
        q=old_summary(row,field_map,writer_rows,dependency_fields,formula_expected,upstream_rows,upstream_fields,expected_up,original_summary)
        ids={};types={};calls={}
        for x in (prior.parse_expr(fields.decode(v)) for v in row[5:7]):
            prior.shape(x,ids,types,Counter(),False)
        need(len(ids)==3)
        for k,i in sorted(dict(ids).items(),key=lambda x:x[1]):
            for w in writer_rows[k]:
                if w["expr"] is not None:base.shape(w["expr"],ids,types,calls,Counter())
        need(len(ids)==14)
        key=next(k for k,i in ids.items() if i==8);typ=types[key]
        need(typ.startswith("System.Collections.Generic.List\u00601<") and q["collection_type_category"]=="generic_list")
        refs,uses=parse(box["sidecar"],key,typ)
        need(sum(r[1]=="Stfld" for r in refs)==q["rows"][8-3]["prior_store_sites"])
        need(sum(r[1]=="Ldflda" for r in refs)==q["rows"][8-3]["prior_address_sites"])
        box["audit"]=report(refs,uses)
        return q
    numeric.managed.acquire=acquire;prior.prior.parse=capture;up.summarize=summarize
    try:q=targets.report_seed();dep.verify(a,q)
    finally:numeric.managed.acquire=old_acquire;prior.prior.parse=old_parse;up.summarize=old_summary
    o["phase"]="compare_saved_dependency_receipt"
    need(q==expected and "audit" in box)
    o.update(status="OBSERVED_COLOR_COLLECTION_USES",phase="complete",measurement_complete=True,
        original_saved_dependency_receipt_reproduced=True,original_saved_empty_list_roots=2,
        list_use_provenance=box["audit"],actual_curve_value_verified=False,actual_collection_index_verified=False,
        original_runtime_numeric_value_verified=False,original_managed_execution_verified=False,
        original_scene_selected=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("patch","verify"))
    for k in ("manifest","exe","texture-exe","layout","out","cs"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="patch":a.out.write_text(patch(a.cs.read_text()));return 0
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_COLOR_COLLECTION_USES "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_COLOR_COLLECTION_USES" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_patch_real_source(self):
        s=Path("tools/white_mesh_batch/Wm01SkyboxColorTimeWriters.cs").read_text();q=patch(s)
        self.assertIn("CollectionUseRows(assemblies,methods,writerFields",q)
        with self.assertRaises(Exception):patch(q)
    def test_private_reference_classification(self):
        import base64
        b=lambda s:base64.b64encode(s.encode()).decode()
        key="private-field";typ="System.Collections.Generic.List\u00601<Private>";m=b("private-method")
        expr=b("(field "+b(key)+" "+b(typ)+" (this))")
        raw="\n".join(["\t".join(("field",b(key),b(typ))),"\t".join(("ref",m,"1","Ldfld","0","1")),
            "\t".join(("call",m,"2",b("mscorlib|private"),b(typ),b("Add"),"1","receiver","1","0","1",expr)),
            "\t".join(("call",m,"3",b("private|method"),b("Private"),b("Secret"),"1","argument","0","0","1",expr))])
        refs,calls=parse(raw,key,typ);q=report(refs,calls)
        self.assertEqual(q["call_operand_rows"][1]["public_list_apis"],{"Add":1})
        self.assertEqual(q["call_operand_rows"][2]["sites"],1)
        self.assertNotIn("private",json.dumps(q))
    def test_direct_vs_nested(self):
        a=("field","k","T",("this",));self.assertTrue(direct(("local",a),"k","T"))
        self.assertFalse(direct(("field","other","T",a),"k","T"))
if __name__=="__main__":raise SystemExit(main())
