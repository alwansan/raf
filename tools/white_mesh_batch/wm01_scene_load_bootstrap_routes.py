"""Bounded scene-load and bootstrap route audit.

Replay the exact prior saved level contexts and selected-scene static route
receipt. Classify declared SceneManager overloads and exact direct enum
operands only. BuildSettings names, private script identities and load
arguments never leave the runner. No runtime load or scene-index mapping
is inferred from level filename numbering.
"""
import argparse,contextlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_level_skybox_contexts as levels
from tools.white_mesh_batch import wm01_selected_scene_skybox_routes as selected

need=selected.need
targets=selected.targets
uses=selected.uses
EXTRA=("scene_load_explicit_additive","scene_load_single_or_default","scene_load_mode_unproved")
ALL=selected.CATEGORIES+EXTRA

def history():
    levels.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47931191799.json").read_text());q=r["observation"]
    need(r["run_id"]==47931191799 and r["job_id"]==147019747761
        and r["head_sha"]=="c94948885974cdee0f9203e08aa5bb453b9e3f3b"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_LEVEL_SKYBOX_CONTEXTS")
    p=q["level_context_provenance"]
    need(p["all_level_bodies_exact"] and p["level_owner_count"]==40
        and p["selected_target_sharing_counts"]["skybox"]==27
        and all(x["comparison_to_selected"]["pointer_identity_equal"]["skybox"] for x in p["roots"]))
    r=json.loads(Path("clients/WHITE_MESH/actual-47929074273.json").read_text());s=r["observation"]
    need(r["run_id"]==47929074273 and r["conclusion"]=="success" and s["status"]=="OBSERVED_SELECTED_SCENE_SKYBOX_ROUTES")
    return q,s

CS=r'''
    static bool SceneLiteralInt(Instruction p,out int v){
        v=0;if(p==null)return false;
        var c=p.OpCode.Code;
        if(c==Code.Ldc_I4||c==Code.Ldc_I4_S){v=Convert.ToInt32(p.Operand);return true;}
        if(c==Code.Ldc_I4_M1){v=-1;return true;}
        string s=c.ToString();
        if(s.StartsWith("Ldc_I4_",StringComparison.Ordinal)&&s.Length==8&&Char.IsDigit(s[7])){v=s[7]-'0';return true;}
        return false;
    }
    static string SceneLoadClass(MethodDefinition m,Instruction i,MethodReference mr,ref HashSet<Instruction> b,out string argKind){
        argKind="";
        if(mr==null||mr.HasThis||mr.DeclaringType.FullName!="UnityEngine.SceneManagement.SceneManager"
            ||(mr.Name!="LoadScene"&&mr.Name!="LoadSceneAsync"))return null;
        string k=MethodKey(mr);if(k==null)return null;
        string asm=k.Split('|')[0].Split(',')[0];
        if(asm!="UnityEngine.CoreModule"&&asm!="UnityEngine")return null;
        var d=ExactDefinition(mr);
        if(d==null||!d.IsPublic||!d.IsStatic||mr.Parameters.Count<1||mr.Parameters.Count>2)return null;
        string first=mr.Parameters[0].ParameterType.FullName;
        if(first!="System.Int32"&&first!="System.String")return null;
        string ret=mr.ReturnType.FullName;
        if((mr.Name=="LoadSceneAsync"&&ret!="UnityEngine.AsyncOperation")||
            (mr.Name=="LoadScene"&&ret!="System.Void"&&ret!="UnityEngine.SceneManagement.Scene"))return null;
        if(b==null)b=Boundaries(m);
        var a=Producer(i,mr.Parameters.Count-1,b);
        int av;
        argKind=first=="System.String"?(a!=null&&a.OpCode.Code==Code.Ldstr?"literal_name":"unproved_name"):
            (SceneLiteralInt(a,out av)?"literal_index":"unproved_index");
        if(mr.Parameters.Count==1)return "scene_load_single_or_default";
        string second=mr.Parameters[1].ParameterType.FullName;
        if(second!="UnityEngine.SceneManagement.LoadSceneMode")return "scene_load_mode_unproved";
        int mode;var p=Producer(i,0,b);
        if(!SceneLiteralInt(p,out mode))return "scene_load_mode_unproved";
        if(mode==0)return "scene_load_single_or_default";
        if(mode==1)return "scene_load_explicit_additive";
        return "scene_load_mode_unproved";
    }
    static bool SceneRuntimeInitializer(MethodDefinition m){
        if(!m.IsStatic||m.Parameters.Count!=0||m.ReturnType.FullName!="System.Void")return false;
        return m.CustomAttributes.Any(a=>{
            if(a.AttributeType.FullName!="UnityEngine.RuntimeInitializeOnLoadMethodAttribute")return false;
            var k=MethodKey(a.Constructor);if(k==null)return false;
            string asm=k.Split('|')[0].Split(',')[0];
            return asm=="UnityEngine.CoreModule"||asm=="UnityEngine";
        });
    }
'''
def patch(s):
    s=selected.patch(s)
    marker="    static void SelectedSceneRouteRows("
    need(s.count(marker)==1);s=s.replace(marker,CS+"\n"+marker)
    def one(old,new):
        nonlocal s
        need(s.count(old)==1);s=s.replace(old,new)
    one('{"generic_global_setter",new HashSet<string>()}};',
        '{"generic_global_setter",new HashSet<string>()},\n'
        '            {"scene_load_explicit_additive",new HashSet<string>()},\n'
        '            {"scene_load_single_or_default",new HashSet<string>()},\n'
        '            {"scene_load_mode_unproved",new HashSet<string>()}};')
    one('        long sites=0,edges=0,unproved=0;',
        '        long sites=0,edges=0,unproved=0;\n'
        '        var loads=new Dictionary<string,int>();\n'
        '        var init=new HashSet<string>(defs.Where(p=>SceneRuntimeInitializer(p.Value)).Select(p=>p.Key));\n'
        '        var boot=new List<string>();')
    one('            string caller=pair.Key;var m=pair.Value;',
        '            string caller=pair.Key;var m=pair.Value;HashSet<Instruction> lb=null;')
    one('                if(cat!=null)seeds[cat].Add(caller);',
        '                if(cat!=null)seeds[cat].Add(caller);\n'
        '                string argKind;var load=SceneLoadClass(m,i,mr,ref lb,out argKind);\n'
        '                if(load!=null){seeds[load].Add(caller);Inc(loads,load+"|"+argKind);}')
    one(r'            rows.Add(String.Join("\t",new[]{"category",group.Key,group.Value.Count.ToString(),dist.Count.ToString()}));',
        r'            rows.Add(String.Join("\t",new[]{"category",group.Key,group.Value.Count.ToString(),dist.Count.ToString()}));'+ "\n"
        r'            boot.Add(String.Join("\t",new[]{"bootstrap",group.Key,init.Count.ToString(),init.Count(dist.ContainsKey).ToString()}));')
    one('        File.WriteAllLines(output,rows);\n    }',
        '        File.WriteAllLines(output,rows);\n'
        r'        foreach(var v in loads.OrderBy(x=>x.Key,StringComparer.Ordinal))boot.Add("load\t"+v.Key.Replace("|","\t")+"\t"+v.Value.ToString());'+"\n"
        '        File.WriteAllLines(output+".bootstrap",boot);\n    }')
    return s

def parse(raw,boot):
    ls=raw.splitlines()
    old=[];new=[]
    for l in ls:
        p=l.split("\t")
        if p[0] in ("category","route") and p[1] in EXTRA:new.append(l)
        else:old.append(l)
    a=selected.parse("\n".join(old))
    oldcats=selected.CATEGORIES
    try:
        selected.CATEGORIES=ALL
        full=selected.parse(raw)
    finally:selected.CATEGORIES=oldcats
    need(a[:2]==full[:2] and all(a[2][k]==full[2][k] and a[3][k]==full[3][k] for k in oldcats))
    bootstrap={};load_counts={k:Counter() for k in EXTRA};total=None
    for l in boot.splitlines():
        p=l.split("\t");need(len(p)==4)
        if p[0]=="bootstrap":
            need(p[1] in ALL and p[1] not in bootstrap)
            n,h=map(int,p[2:]);need(0<=h<=n<=full[0]["unique_body_declarations"])
            need(total is None or total==n);total=n;bootstrap[p[1]]=h
        elif p[0]=="load":
            need(p[1] in EXTRA and p[2] in ("literal_name","unproved_name","literal_index","unproved_index")
                and p[2] not in load_counts[p[1]])
            n=int(p[3]);need(0<n<=full[0]["managed_call_sites"]);load_counts[p[1]][p[2]]=n
        else:raise ValueError("unknown_private_row")
    need(set(bootstrap)==set(ALL) and total is not None)
    for k in EXTRA:need(sum(load_counts[k].values())>=full[2][k][0])
    return a,full,dict(runtime_initializer_method_count=total,
        initializer_route_counts=bootstrap,public_scene_load_site_counts={k:dict(v) for k,v in load_counts.items()})

def build_settings(ctx,paths):
    resolver=targets.Resolver(ctx,paths)
    candidates=[(n,obj) for n in resolver.owners if levels.owners.category(n)=="global_managers_file"
        for obj in resolver.file(n).objects.values() if obj.type.name=="BuildSettings"]
    q=dict(build_settings_headers=len(candidates),exact_body=False,scene_list_shape="unproved",scene_count=None,
           unique_nonempty_scene_names=None,explicit_index_owner_mapping_verified=False)
    if len(candidates)!=1:return q
    try:d=levels.hierarchy.full_builtin(candidates[0][1])
    except Exception:return q
    q["exact_body"]=True
    matches=[d[k] for k in ("scenes","m_Scenes") if k in d]
    if len(matches)!=1:return q
    p=matches[0]
    if not isinstance(p,list) or len(p)>4096 or not all(type(x) is str and len(x)<=4096 and "\0" not in x for x in p):return q
    q.update(scene_list_shape="string_array",scene_count=len(p),unique_nonempty_scene_names=len(set(p)-{""}))
    return q

def verify(a,o):
    expected,previous=history();box={}
    old=uses.up.numeric.managed.acquire;parse0=uses.prior.prior.parse;scan0=targets.typetree.scan
    def acquire(manifest,root):
        p,q=old(manifest,root);box["dir"]=root.parent;return p,q
    def capture(raw):
        p=parse0(raw);f=box["dir"]/"events.tsv.selected-scene-routes.tsv"
        box["routes"]=parse(f.read_text(),Path(str(f)+".bootstrap").read_text());return p
    def scan(ctx,plan,paths,report):
        need("scene" not in box);box["scene"]=selected.scene_census(ctx,paths)
        box["build"]=build_settings(ctx,paths)
        return scan0(ctx,plan,paths,report)
    uses.up.numeric.managed.acquire=acquire;uses.prior.prior.parse=capture;targets.typetree.scan=scan
    try:q=targets.report_seed();levels.verify(a,q)
    finally:uses.up.numeric.managed.acquire=old;uses.prior.prior.parse=parse0;targets.typetree.scan=scan0
    need(q==expected and "routes" in box and "scene" in box)
    old,full,boot=box["routes"]
    prior=selected.join(old,box["scene"]);need(prior==previous["selected_scene_route_provenance"])
    cats=selected.CATEGORIES
    try:
        selected.CATEGORIES=ALL
        joined=selected.join(full,box["scene"])
    finally:selected.CATEGORIES=cats
    report=dict(boot,selected_scene_load_routes=[x for x in joined["route_rows"] if x["category"] in EXTRA],
        build_settings=box["build"],actual_scene_load_verified=False,actual_additive_scene_verified=False,
        scene_load_target_identity_verified=False)
    o.update(status="OBSERVED_SCENE_LOAD_BOOTSTRAP_ROUTES",phase="complete",measurement_complete=True,
        original_level_context_receipt_reproduced=True,original_selected_scene_route_receipt_reproduced=True,
        scene_load_provenance=report,original_scene_selected=False,actual_global_value_verified=False,
        original_managed_execution_verified=False,original_runtime_numeric_value_verified=False,original_scene_repair_verified=False)
    box.clear()

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("patch","verify"))
    for k in ("manifest","exe","texture-exe","layout","out","cs"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="patch":a.out.write_text(patch(a.cs.read_text()));return 0
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SCENE_LOAD_BOOTSTRAP_ROUTES "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SCENE_LOAD_BOOTSTRAP_ROUTES" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_patch(self):
        q=patch(Path("tools/white_mesh_batch/Wm01SkyboxColorTimeWriters.cs").read_text())
        self.assertIn("SceneLoadClass(m,i,mr,ref lb,out argKind)",q)
        self.assertIn('File.WriteAllLines(output+".bootstrap",boot)',q)
        with self.assertRaises(Exception):patch(q)
    def test_parse(self):
        raw="graph\t100\t100\t10\t1\n"
        boot=""
        for k in ALL:
            n=1 if k==ALL[0] or k==EXTRA[0] else 0
            raw+="category\t"+k+"\t"+str(n)+"\t"+str(n)+"\n"
            boot+="bootstrap\t"+k+"\t2\t"+str(n)+"\n"
        boot+="load\t"+EXTRA[0]+"\tliteral_index\t1\n"
        a,f,b=parse(raw,boot)
        self.assertEqual(b["runtime_initializer_method_count"],2)
        self.assertEqual(b["public_scene_load_site_counts"][EXTRA[0]],{"literal_index":1})
        self.assertEqual(a[2][ALL[0]],(1,1))
        with self.assertRaises(Exception):parse(raw,boot.replace("literal_index","invalid"))
if __name__=="__main__":raise SystemExit(main())
