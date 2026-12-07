"""Join selected scene MonoScript identities to bounded declared skybox routes.

Exact prior source/managed receipts replayed. Reverse call graph contains
only unique declarations and admitted dispatch (no reflection, delegates,
unresolved virtual dispatch, branch feasibility or execution proof).
Generic public setter routes do not establish a target shader property.
Private identities and original IL never published.
"""
import argparse,base64,contextlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_skybox_saved_root_owner_routes as owners
from tools.white_mesh_batch import wm01_skybox_color_collection_uses as uses

need=owners.need
targets=owners.targets
fields=uses.fields
CATEGORIES=("exact_numeric_target_setter","render_settings_skybox_assignment","generic_global_setter")

def history():
    owners.history()
    r=json.loads(Path("clients/WHITE_MESH/actual-47925320567.json").read_text());q=r["observation"]
    need(r["run_id"]==47925320567 and r["job_id"]==146998989591 and r["conclusion"]=="success"
        and r["head_sha"]=="9782e3c9fe90997370f89f12290059e33bcd1f39" and q["status"]=="OBSERVED_SAVED_ROOT_OWNER_ROUTES")
    p=q["owner_route_provenance"]
    need(p["selected_owner_header_class_counts"]["MonoBehaviour"]==5189
        and all(x["owner_category"]=="level_serialized_file" and x["selected_to_root_owner_hops"] is None for x in p["root_rows"]))
    return q

CS=r'''
    static string SceneTypeKey(TypeDefinition t){
        if(t==null||t.IsNested||t.Module==null||t.Module.Assembly==null)return null;
        return t.Module.Assembly.Name.Name+"\t"+t.Namespace+"\t"+t.Name;
    }
    static string ScenePublicSetter(MethodReference mr){
        string key=MethodKey(mr);
        if(key==null||mr.HasThis||mr.ReturnType.FullName!="System.Void")return null;
        string asm=key.Split('|')[0].Split(',')[0];
        if(asm!="UnityEngine.CoreModule"&&asm!="UnityEngine")return null;
        if(mr.DeclaringType.FullName=="UnityEngine.RenderSettings"&&mr.Name=="set_skybox"
            &&mr.Parameters.Count==1&&mr.Parameters[0].ParameterType.FullName=="UnityEngine.Material")return "render_settings_skybox_assignment";
        if(mr.DeclaringType.FullName=="UnityEngine.Shader"&&mr.Parameters.Count==2&&
            (mr.Parameters[0].ParameterType.FullName=="System.String"||mr.Parameters[0].ParameterType.FullName=="System.Int32")&&
            new[]{"SetGlobalColor","SetGlobalVector","SetGlobalFloat","SetGlobalInt","SetGlobalInteger","SetGlobalMatrix","SetGlobalTexture",
                "SetGlobalFloatArray","SetGlobalVectorArray","SetGlobalMatrixArray","SetGlobalBuffer"}.Contains(mr.Name))return "generic_global_setter";
        return null;
    }
    static void SelectedSceneRouteRows(List<AssemblyDefinition> assemblies,List<MethodDefinition> methods,HashSet<string> setterKeys,string output){
        var defs=methods.GroupBy(m=>MethodKey(m)).Where(g=>g.Key!=null&&g.Count()==1).ToDictionary(g=>g.Key,g=>g.Single());
        var seeds=new Dictionary<string,HashSet<string>>{
            {"exact_numeric_target_setter",new HashSet<string>(setterKeys.Where(defs.ContainsKey))},
            {"render_settings_skybox_assignment",new HashSet<string>()},
            {"generic_global_setter",new HashSet<string>()}};
        Need(seeds["exact_numeric_target_setter"].Count==setterKeys.Count&&setterKeys.Count>0);
        var reverse=new Dictionary<string,HashSet<string>>();
        long sites=0,edges=0,unproved=0;
        foreach(var pair in defs){
            string caller=pair.Key;var m=pair.Value;
            foreach(var i in m.Body.Instructions){
                var mr=Ref(i);if(mr==null)continue;
                Need(++sites<=8000000);
                string cat=ScenePublicSetter(mr);
                if(cat!=null)seeds[cat].Add(caller);
                string k=MethodKey(mr);MethodDefinition d;
                if(k==null||!defs.TryGetValue(k,out d))continue;
                if(i.OpCode.Code==Code.Callvirt&&d.IsVirtual&&!d.IsFinal&&!d.DeclaringType.IsSealed){unproved++;continue;}
                HashSet<string> p;if(!reverse.TryGetValue(k,out p))reverse[k]=p=new HashSet<string>();
                if(p.Add(caller))Need(++edges<=2000000);
            }
        }
        var types=assemblies.SelectMany(a=>Types(a.MainModule.Types)).Select(SceneTypeKey).Where(k=>k!=null)
            .GroupBy(k=>k).ToDictionary(g=>g.Key,g=>g.Count());
        Need(types.Count<=100000);
        var rows=new List<string>{String.Join("\t",new[]{"graph",defs.Count.ToString(),sites.ToString(),edges.ToString(),unproved.ToString()})};
        foreach(var kv in types.OrderBy(x=>x.Key,StringComparer.Ordinal))
            rows.Add("type\t"+B64(kv.Key)+"\t"+kv.Value.ToString());
        foreach(var group in seeds){
            var dist=new Dictionary<string,int>();var todo=new Queue<string>();
            foreach(var seed in group.Value){dist[seed]=0;todo.Enqueue(seed);}
            while(todo.Count!=0){
                string k=todo.Dequeue();int n=dist[k];if(n>=8)continue;
                HashSet<string> prev;if(!reverse.TryGetValue(k,out prev))continue;
                foreach(var p in prev)if(!dist.ContainsKey(p)){dist[p]=n+1;todo.Enqueue(p);}
            }
            rows.Add(String.Join("\t",new[]{"category",group.Key,group.Value.Count.ToString(),dist.Count.ToString()}));
            foreach(var g in dist.GroupBy(x=>SceneTypeKey(defs[x.Key].DeclaringType)).Where(x=>x.Key!=null)){
                if(types[g.Key]!=1)continue;
                rows.Add(String.Join("\t",new[]{"route",group.Key,B64(g.Key),g.Count().ToString(),
                    g.Min(x=>x.Value).ToString(),g.Count(x=>Lifecycle(defs[x.Key])).ToString(),
                    g.Count(x=>x.Value==0).ToString()}));
            }
        }
        Need(rows.Count<=400004);
        File.WriteAllLines(output,rows);
    }
'''
def patch(s):
    marker="    static void Inc(Dictionary<string,int> d,string key)"
    call='            File.WriteAllLines(args[1]+".color-writer-fields.tsv",writerFieldRows);'
    need(s.count(marker)==s.count(call)==1 and "static void SelectedSceneRouteRows(" not in s)
    return s.replace(marker,CS+"\n"+marker).replace(call,call+'\n            SelectedSceneRouteRows(assemblies,methods,setterKeys,args[1]+".selected-scene-routes.tsv");')

def identity(s):
    # The private envelope intentionally contains exactly two TAB separators.
    # The inherited field decoder rejects control characters before splitting.
    # Decode this distinct tuple format strictly; retain control rejection
    # inside every component and allow only the namespace to be empty.
    need(type(s) is str and 0<len(s)<=16384)
    p=tuple(base64.b64decode(s,validate=True).decode("utf-8",errors="strict").split("\t"))
    need(len(p)==3 and bool(p[0]) and bool(p[2]))
    need(all(len(v)<=4096 and all(ord(c)>=32 and not 127<=ord(c)<=159 for c in v) for v in p))
    return p

def parse(raw):
    need(0<len(raw)<=64*1024**2)
    ls=raw.splitlines();need(2<=len(ls)<=400004)
    h=ls[0].split("\t");need(len(h)==5 and h[0]=="graph")
    n,sites,edges,virtual=map(int,h[1:])
    need(0<n<=500000 and 0<=edges<=2000000 and 0<=virtual<=sites<=8000000)
    types={};categories={};routes={k:{} for k in CATEGORIES}
    for l in ls[1:]:
        p=l.split("\t")
        if p[0]=="type":
            need(len(p)==3);k=identity(p[1]);v=int(p[2]);need(k not in types and 1<=v<=152);types[k]=v
        elif p[0]=="category":
            need(len(p)==4 and p[1] in CATEGORIES and p[1] not in categories)
            a,b=map(int,p[2:]);need(0<=a<=b<=n);categories[p[1]]=(a,b)
        else:
            need(p[0]=="route" and len(p)==7 and p[1] in CATEGORIES)
            k=identity(p[2]);a,b,c,d=map(int,p[3:]);need(k in types and types[k]==1 and k not in routes[p[1]]
                and 0<a<=n and 0<=b<=8 and 0<=c<=a and 0<=d<=a and (d>0)==(b==0))
            routes[p[1]][k]=(a,b,c,d)
    need(set(categories)==set(CATEGORIES) and categories[CATEGORIES[0]][0]>0)
    return dict(unique_body_declarations=n,managed_call_sites=sites,distinct_admitted_reverse_edges=edges,
        unresolved_virtual_dispatch_sites=virtual),types,categories,routes

def scene_census(ctx,paths):
    g,_,_,owner,_,_=ctx;resolver=targets.Resolver(ctx,paths);ids=set(g.table)
    all_types=Counter();enabled=Counter();table=Counter();unproved=0;headers=0;table_headers=0
    for obj in resolver.file(owner).objects.values():
        if obj.type.name!="MonoBehaviour":continue
        headers+=1;in_table=obj.path_id in ids;table_headers+=in_table
        d,_=targets.operand.ownership.closure.safe_read(obj)
        ident=resolver.identity(owner,d) if isinstance(d,dict) else None
        if ident is None:unproved+=1;continue
        all_types[ident]+=1
        if in_table:table[ident]+=1
        if d.get("m_Enabled") in (True,1):enabled[ident]+=1
    need(headers==5189 and sum(all_types.values())+unproved==headers)
    return dict(headers=headers,table_headers=table_headers,unproved=unproved,all_types=all_types,enabled=enabled,table=table)

def join(parsed,s):
    graph,types,categories,routes=parsed
    counts=s["all_types"];known={k for k in counts if types.get(k)==1}
    rows=[]
    for cat in CATEGORIES:
        matched={k for k in known if k in routes[cat]};r=routes[cat]
        lifecycle={k for k in matched if r[k][2]>0};direct={k for k in matched if r[k][3]>0}
        seeds,reach=categories[cat]
        rows.append(dict(category=cat,global_seed_methods=seeds,global_reachable_methods=reach,
            selected_scene_candidate_script_types=len(matched),selected_scene_candidate_instances=sum(counts[k] for k in matched),
            selected_scene_table_candidate_instances=sum(s["table"][k] for k in matched),
            candidate_saved_enabled_instances=sum(s["enabled"][k] for k in matched),
            candidate_types_with_named_lifecycle_path=len(lifecycle),candidate_types_with_direct_api_or_exact_setter=len(direct),
            shortest_declared_hops=min((r[k][1] for k in matched),default=None)))
    return dict(graph=graph,selected_scene_behaviour_headers=s["headers"],selected_scene_table_behaviour_headers=s["table_headers"],
        script_identity_unproved_headers=s["unproved"],distinct_saved_script_types=len(counts),exact_unique_managed_type_matches=len(known),
        exact_unique_managed_type_instance_matches=sum(counts[k] for k in known),route_rows=rows,
        reflection_delegate_dynamic_dispatch_unproved=True,actual_scene_execution_verified=False)

def verify(a,o):
    expected=history();box={}
    old=uses.up.numeric.managed.acquire;parse0=uses.prior.prior.parse;scan0=targets.typetree.scan
    def acquire(manifest,root):
        p,q=old(manifest,root);box["dir"]=root.parent;return p,q
    def capture(raw):
        p=parse0(raw);box["routes"]=parse((box["dir"]/"events.tsv.selected-scene-routes.tsv").read_text());return p
    def scan(ctx,plan,paths,report):
        need("scene" not in box);box["scene"]=scene_census(ctx,paths)
        return scan0(ctx,plan,paths,report)
    uses.up.numeric.managed.acquire=acquire;uses.prior.prior.parse=capture;targets.typetree.scan=scan
    try:q=targets.report_seed();owners.verify(a,q)
    finally:uses.up.numeric.managed.acquire=old;uses.prior.prior.parse=parse0;targets.typetree.scan=scan0
    need(q==expected and "routes" in box and "scene" in box)
    o.update(status="OBSERVED_SELECTED_SCENE_SKYBOX_ROUTES",phase="complete",measurement_complete=True,
        original_owner_route_receipt_reproduced=True,selected_scene_route_provenance=join(box["routes"],box["scene"]),
        original_scene_selected=False,actual_global_value_verified=False,original_runtime_numeric_value_verified=False,
        original_managed_execution_verified=False,original_scene_repair_verified=False)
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
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SELECTED_SCENE_SKYBOX_ROUTES "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SELECTED_SCENE_SKYBOX_ROUTES" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_patch(self):
        q=patch(Path("tools/white_mesh_batch/Wm01SkyboxColorTimeWriters.cs").read_text())
        self.assertIn("SelectedSceneRouteRows(assemblies,methods,setterKeys",q)
        with self.assertRaises(Exception):patch(q)
    def test_exact_identity_and_anonymity(self):
        import base64
        k=("private-assembly","private-namespace","private-type")
        b=base64.b64encode("\t".join(k).encode()).decode()
        raw="graph\t100\t100\t10\t1\n"+"type\t"+b+"\t1\n"
        for cat in CATEGORIES:
            raw+="category\t"+cat+"\t1\t2\nroute\t"+cat+"\t"+b+"\t2\t0\t1\t1\n"
        p=parse(raw);s=dict(headers=4,table_headers=3,unproved=1,all_types=Counter({k:3}),enabled=Counter({k:2}),table=Counter({k:2}))
        q=join(p,s);self.assertEqual(q["route_rows"][0]["selected_scene_candidate_instances"],3)
        self.assertEqual(q["route_rows"][0]["selected_scene_table_candidate_instances"],2)
        self.assertNotIn("private-",json.dumps(q))
    def test_identity_envelope(self):
        b=lambda v:base64.b64encode(v.encode("utf-8")).decode("ascii")
        self.assertEqual(identity(b("Assembly\t\tClass")),("Assembly","","Class"))
        for v in ("Assembly\tNamespace\tClass\textra","\tNamespace\tClass","Assembly\tNamespace\t","Assembly\tN\nS\tClass","Assembly\tN\x00S\tClass"):
            with self.assertRaises(Exception):identity(b(v))
        with self.assertRaises(Exception):identity("not!base64")
    def test_duplicate_type_rejected(self):
        import base64
        b=base64.b64encode(b"A\tN\tC").decode()
        with self.assertRaises(Exception):parse("graph\t100\t100\t10\t1\ntype\t"+b+"\t2\nroute\t"+CATEGORIES[0]+"\t"+b+"\t1\t0\t1\t1")
if __name__=="__main__":raise SystemExit(main())
