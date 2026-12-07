"""Bounded scene-load argument provenance and private BuildSettings join.

Admit direct literals, unique straight-line local aliases and declared
parameter substitutions at exact caller sites. Preserve all observed
caller alternatives and unresolved leaves; no runtime branch selection,
complete delegate/virtual coverage or level filename mapping claim.
"""
import argparse,base64,contextlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_scene_load_bootstrap_routes as boot
from tools.white_mesh_batch import wm01_original_build_scene_table as table

need=boot.need
targets=boot.targets
uses=boot.uses

def history():
    boot.history();table.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47932980298.json").read_text());q=r["observation"]
    need(r["run_id"]==47932980298 and r["conclusion"]=="success" and q["status"]=="OBSERVED_SCENE_LOAD_BOOTSTRAP_ROUTES")
    p=q["scene_load_provenance"]["public_scene_load_site_counts"]
    need(sum(sum(v.values()) for v in p.values())==25)
    r=json.loads(Path("clients/WHITE_MESH/actual-47934741664.json").read_text());s=r["observation"]
    need(r["run_id"]==47934741664 and r["job_id"]==147032291336 and r["conclusion"]=="success"
        and r["head_sha"]=="8c12147783d55336e5e624004c9d2a6e8bde9e34" and s["status"]=="OBSERVED_ORIGINAL_BUILD_SCENE_TABLE")
    need(s["scene_table"]["strict_body_exact"] and s["scene_table"]["scene_count"]==s["scene_table"]["unique_nonempty_scene_count"]==40)
    return q,s

CS=r'''
    sealed class SceneArgCaller{
        public MethodDefinition method;public Instruction call;public bool exact;
    }
    static string SceneArgTrace(MethodDefinition m,Instruction p,HashSet<Instruction> b,
        Dictionary<string,List<SceneArgCaller>> callers,int depth,ref int budget,List<string[]> leaves){
        if(depth>5||budget--<=0){leaves.Add(new[]{"budget",""});return "budget";}
        if(p==null){leaves.Add(new[]{"unproved_stack",""});return "unproved_stack";}
        int v;
        if(SceneLiteralInt(p,out v)){leaves.Add(new[]{"index",v.ToString()});return "index";}
        if(p.OpCode.Code==Code.Ldstr&&p.Operand is string){
            var value=(string)p.Operand;
            if(value.Length<=4096&&!value.Contains("\0")){leaves.Add(new[]{"name",B64(value)});return "name";}
        }
        if(p.OpCode.Code.ToString().StartsWith("Ldloc",StringComparison.Ordinal)&&!AddressLocal(p)){
            int local=LocalIndex(p);var stores=m.Body.Instructions.Where(x=>StoreLocal(x)&&LocalIndex(x)==local).ToArray();
            if(local>=0&&stores.Length==1&&!m.Body.Instructions.Any(x=>AddressLocal(x)&&LocalIndex(x)==local)&&SameBlock(stores[0],p,b)){
                SceneArgTrace(m,Producer(stores[0],0,b),b,callers,depth+1,ref budget,leaves);return "local";
            }
            leaves.Add(new[]{"unproved_local",""});return "unproved_local";
        }
        int arg=ArgumentIndex(m,p),slot=arg-(m.HasThis?1:0);
        if(arg>=0&&slot>=0&&slot<m.Parameters.Count&&p.OpCode.Code!=Code.Ldarga&&p.OpCode.Code!=Code.Ldarga_S){
            var parameter=m.Parameters[slot];
            if(m.Body.Instructions.Any(x=>(x.OpCode.Code==Code.Starg||x.OpCode.Code==Code.Starg_S||
                 x.OpCode.Code==Code.Ldarga||x.OpCode.Code==Code.Ldarga_S)&&x.Operand==parameter)){
                leaves.Add(new[]{"mutable_parameter",""});return "mutable_parameter";
            }
            List<SceneArgCaller> cc;
            if(!callers.TryGetValue(MethodKey(m),out cc)||cc.Count==0){leaves.Add(new[]{"parameter_no_declared_caller",""});return "parameter";}
            if(cc.Count>128){leaves.Add(new[]{"caller_limit",""});return "parameter";}
            foreach(var c in cc){
                if(budget<=0){leaves.Add(new[]{"budget",""});break;}
                if(!c.exact){leaves.Add(new[]{"unproved_dispatch",""});budget--;continue;}
                var mr=Ref(c.call);
                if(mr==null||mr.Parameters.Count!=m.Parameters.Count){leaves.Add(new[]{"unproved_signature",""});budget--;continue;}
                var cb=Boundaries(c.method);
                SceneArgTrace(c.method,Producer(c.call,mr.Parameters.Count-1-slot,cb),cb,callers,depth+1,ref budget,leaves);
            }
            return "parameter";
        }
        string kind=p.OpCode.Code==Code.Ldfld?"instance_field":p.OpCode.Code==Code.Ldsfld?"static_field":
            Call(p)?"method_result":p.OpCode.Code==Code.Ldelem_Ref?"array_element":"other";
        leaves.Add(new[]{kind,""});return kind;
    }
    static void SceneArgumentRows(List<MethodDefinition> methods,string output){
        var defs=methods.GroupBy(m=>MethodKey(m)).Where(g=>g.Key!=null&&g.Count()==1).ToDictionary(g=>g.Key,g=>g.Single());
        var callers=new Dictionary<string,List<SceneArgCaller>>();
        long count=0;
        foreach(var m in defs.Values)foreach(var i in m.Body.Instructions){
            var mr=Ref(i);if(mr==null)continue;
            var k=MethodKey(mr);MethodDefinition d;
            if(k==null||!defs.TryGetValue(k,out d))continue;
            List<SceneArgCaller> list;if(!callers.TryGetValue(k,out list))callers[k]=list=new List<SceneArgCaller>();
            bool exact=i.OpCode.Code==Code.Call||!d.IsVirtual||d.IsFinal||d.DeclaringType.IsSealed;
            list.Add(new SceneArgCaller{method=m,call=i,exact=exact});Need(++count<=8000000);
        }
        var rows=new List<string>();
        foreach(var m in defs.Values){
            HashSet<Instruction> b=null;
            foreach(var i in m.Body.Instructions){
                var mr=Ref(i);string oldKind;
                var mode=SceneLoadClass(m,i,mr,ref b,out oldKind);if(mode==null)continue;
                var p=Producer(i,mr.Parameters.Count-1,b);
                var leaves=new List<string[]>();int budget=256;
                string shape=SceneArgTrace(m,p,b,callers,0,ref budget,leaves);
                Need(leaves.Count>0&&leaves.Count<=512);
                string mid=B64(MethodIdentity(m)),off=i.Offset.ToString();
                rows.Add(String.Join("\t",new[]{"site",mid,off,mode,oldKind,shape}));
                foreach(var r in leaves)rows.Add(String.Join("\t",new[]{"leaf",mid,off,r[0],r[1]}));
            }
        }
        Need(rows.Count<=25000);File.WriteAllLines(output,rows);
    }
'''
def patch(s):
    s=boot.patch(s)
    marker="    static void Inc(Dictionary<string,int> d,string key)"
    call='            SelectedSceneRouteRows(assemblies,methods,setterKeys,args[1]+".selected-scene-routes.tsv");'
    need(s.count(marker)==s.count(call)==1)
    return s.replace(marker,CS+"\n"+marker).replace(call,call+'\n            SceneArgumentRows(methods,args[1]+".scene-arguments.tsv");')

SHAPES={"index","name","local","parameter","unproved_stack","unproved_local","mutable_parameter","instance_field","static_field","method_result","array_element","other","budget"}
LEAVES=(SHAPES-{"local","parameter"})|{"parameter_no_declared_caller","caller_limit","unproved_dispatch","unproved_signature"}

def match_name(v,names):
    if v in names:return "exact_full_table_path"
    # Path separator and case are not silently normalized. Short stem
    # matches are explicitly weaker than exact table path identity.
    matches=[x for x in names if x.replace("\\","/").rsplit("/",1)[-1].removesuffix(".unity")==v]
    return "unique_short_scene_name_candidate" if len(matches)==1 else "ambiguous_short_scene_name" if matches else "not_in_table"

def report(raw,names,expected):
    need(len(names)==len(set(names))==40 and 0<len(raw)<=8*1024**2)
    rows={};counts={k:Counter() for k in boot.EXTRA};results={k:Counter() for k in boot.EXTRA}
    for l in raw.splitlines():
        p=l.split("\t");need(len(p)>=5 and p[0] in ("site","leaf"))
        # The encoded method identity is private and used solely for joins.
        mid=base64.b64decode(p[1],validate=True).decode("utf-8");off=int(p[2]);need(mid and 0<=off<2**31)
        key=(mid,off)
        if p[0]=="site":
            need(len(p)==6 and key not in rows and p[3] in boot.EXTRA and p[5] in SHAPES)
            need(p[4] in ("literal_name","unproved_name","literal_index","unproved_index"))
            rows[key]=dict(mode=p[3],kind=p[4],shape=p[5],leaves=[]);counts[p[3]][p[4]]+=1
        else:
            need(len(p)==5 and key in rows and p[3] in LEAVES)
            kind,value=p[3:];row=rows[key]
            if kind=="index":
                v=int(value);need(-2**31<=v<2**31)
                state="in_build_table_index" if 0<=v<len(names) else "index_outside_table"
            elif kind=="name":
                v=base64.b64decode(value,validate=True).decode("utf-8");need(len(v)<=4096 and "\x00" not in v)
                state=match_name(v,names)
            else:need(value=="");state=kind;v=None
            row["leaves"].append((kind,state,v));need(len(row["leaves"])<=512)
    need(len(rows)==25 and {k:dict(v) for k,v in counts.items()}==expected)
    output=[]
    for mode in boot.EXTRA:
        group=[r for r in rows.values() if r["mode"]==mode]
        for r in group:need(r["leaves"])
        leaf_states=Counter(x[1] for r in group for x in r["leaves"])
        literal_sites=0;one_value=0;mixed=0
        for r in group:
            vals={(k,v) for k,_,v in r["leaves"] if k in ("index","name")}
            if vals:literal_sites+=1
            unresolved=any(k not in ("index","name") for k,_,_ in r["leaves"])
            if len(vals)==1 and not unresolved:one_value+=1
            if vals and unresolved:mixed+=1
        output.append(dict(mode=mode,sites=len(group),root_expression_counts=dict(Counter(r["shape"] for r in group)),
            leaf_state_counts=dict(leaf_states),sites_with_literal_candidate=literal_sites,
            sites_with_one_declared_literal_and_no_unresolved_leaf=one_value,sites_with_literal_and_unresolved_leaf=mixed))
    return dict(scene_table_count=len(names),mode_rows=output,complete_dynamic_caller_coverage_verified=False,
        actual_scene_argument_verified=False,scene_index_owner_mapping_verified=False)

def get_table(a,expected):
    box={};old=table.inspect
    def capture(path):
        # Reuse the strict original body and exact same authenticated acquisition.
        import UnityPy
        f=UnityPy.load(str(path)).file
        obj=[x for x in f.objects.values() if x.type.name=="BuildSettings"];need(len(obj)==1)
        d=table.strict_body(obj[0]);r=table.scene_report(d);need(r["scene_count"]==40)
        vs=[table.string_array(d,k) for k in ("scenes","m_Scenes") if table.string_array(d,k) is not None]
        need(len(vs)==1 and len(set(vs[0]))==40)
        box["names"]=vs[0]
        return old(path)
    table.inspect=capture
    try:q={};table.run(a,q)
    finally:table.inspect=old
    need(q=={k:v for k,v in expected.items() if k in q} and "names" in box)
    return box["names"]

def verify(a,o):
    expected,tab=history();box={}
    names=get_table(a,tab)
    old=uses.up.numeric.managed.acquire;parse0=uses.prior.prior.parse
    def acquire(manifest,root):
        p,q=old(manifest,root);box["dir"]=root.parent;return p,q
    def capture(raw):
        p=parse0(raw);box["audit"]=report((box["dir"]/"events.tsv.scene-arguments.tsv").read_text(),names,
            expected["scene_load_provenance"]["public_scene_load_site_counts"]);return p
    uses.up.numeric.managed.acquire=acquire;uses.prior.prior.parse=capture
    try:q=targets.report_seed();boot.verify(a,q)
    finally:uses.up.numeric.managed.acquire=old;uses.prior.prior.parse=parse0;names.clear()
    need(q==expected and "audit" in box)
    o.update(status="OBSERVED_SCENE_LOAD_ARGUMENT_CANDIDATES",phase="complete",measurement_complete=True,
        original_scene_load_receipt_reproduced=True,original_build_scene_table_receipt_reproduced=True,
        argument_provenance=box["audit"],original_scene_selected=False,actual_additive_scene_verified=False,
        original_managed_execution_verified=False,original_runtime_numeric_value_verified=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("patch","verify"))
    for k in ("manifest","exe","texture-exe","layout","out","cs"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="patch":a.out.write_text(patch(a.cs.read_text()));return 0
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SCENE_LOAD_ARGUMENT_CANDIDATES "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SCENE_LOAD_ARGUMENT_CANDIDATES" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_patch(self):
        q=patch(Path("tools/white_mesh_batch/Wm01SkyboxColorTimeWriters.cs").read_text())
        self.assertIn("SceneArgumentRows(methods,args[1]",q)
    def test_name_match(self):
        n=["private/a.unity","private/b.unity","elsewhere/b.unity"]
        self.assertEqual(match_name(n[0],n),"exact_full_table_path")
        self.assertEqual(match_name("a",n),"unique_short_scene_name_candidate")
        self.assertEqual(match_name("b",n),"ambiguous_short_scene_name")
        self.assertEqual(match_name("A",n),"not_in_table")
    def test_aggregate(self):
        b=lambda s:base64.b64encode(s.encode()).decode()
        raw=[];counts={k:{} for k in boot.EXTRA}
        for i in range(25):
            k=boot.EXTRA[i%3];counts[k]["unproved_name"]=counts[k].get("unproved_name",0)+1
            raw+=["\t".join(("site",b("private-method"),str(i),k,"unproved_name","parameter")),
                  "\t".join(("leaf",b("private-method"),str(i),"name",b("private/0.unity")))]
        q=report("\n".join(raw),["private/"+str(i)+".unity" for i in range(40)],counts)
        self.assertEqual(sum(x["sites_with_literal_candidate"] for x in q["mode_rows"]),25)
        self.assertNotIn("private/",json.dumps(q))
if __name__=="__main__":raise SystemExit(main())
