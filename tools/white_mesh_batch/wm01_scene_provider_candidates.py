"""One bounded follow-up for unresolved scene-load field and return leaves.

Only exact scoped declarations and immediate literal store/return candidates.
No claim about reaching definitions, receiver identity, runtime scene or repair.
All private literals and method/field identities remain in temporary files.
"""
import argparse,base64,contextlib,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_scene_load_argument_candidates as prior

need=prior.need
targets=prior.targets
uses=prior.uses

CS=r'''
    sealed class SceneProviderLeaf {
        public MethodDefinition caller; public Instruction site; public string kind;
    }
    static List<SceneProviderLeaf> SceneProviderLeaves=new List<SceneProviderLeaf>();
    static string SceneFieldKey(FieldReference f){
        if(f==null)return null;
        var scope=f.DeclaringType.Scope;
        var module=scope as ModuleDefinition;
        var asm=scope as AssemblyNameReference;
        string identity=module!=null&&module.Assembly!=null?module.Assembly.Name.FullName:asm!=null?asm.FullName:null;
        return identity==null?null:identity+"|"+f.FullName;
    }
    static string[] SceneProviderValue(Instruction p,string type){
        int v;
        if(p!=null&&type=="System.Int32"&&SceneLiteralInt(p,out v))
            return new[]{"index",v.ToString(System.Globalization.CultureInfo.InvariantCulture)};
        if(p!=null&&type=="System.String"&&p.OpCode.Code==Code.Ldstr&&p.Operand is string){
            string s=(string)p.Operand;
            if(s.Length<=4096&&!s.Contains("\0"))return new[]{"name",B64(s)};
        }
        return new[]{"unproved",""};
    }
    static void SceneProviderRows(Dictionary<string,MethodDefinition> defs,string path){
        Need(SceneProviderLeaves.Count<=512);
        var types=defs.Values.Select(x=>x.DeclaringType).Distinct();
        var fields=types.SelectMany(x=>x.Fields).GroupBy(x=>SceneFieldKey(x))
            .Where(g=>g.Key!=null&&g.Count()==1).ToDictionary(g=>g.Key,g=>g.Single());
        var wanted=new HashSet<string>(SceneProviderLeaves.Where(x=>x.kind!="method_result")
            .Select(x=>SceneFieldKey(x.site.Operand as FieldReference)).Where(x=>x!=null));
        var stores=new Dictionary<string,List<SceneProviderLeaf>>();
        var addresses=new Dictionary<string,int>();
        foreach(var m in defs.Values)foreach(var i in m.Body.Instructions){
            var c=i.OpCode.Code;
            if(c!=Code.Stfld&&c!=Code.Stsfld&&c!=Code.Ldflda&&c!=Code.Ldsflda)continue;
            string k=SceneFieldKey(i.Operand as FieldReference);
            if(k==null||!wanted.Contains(k))continue;
            if(c==Code.Ldflda||c==Code.Ldsflda){Inc(addresses,k);continue;}
            List<SceneProviderLeaf> list;
            if(!stores.TryGetValue(k,out list))stores[k]=list=new List<SceneProviderLeaf>();
            list.Add(new SceneProviderLeaf{caller=m,site=i,kind="store"});
            Need(list.Count<=4096);
        }
        var rows=new List<string>();
        int n=0;
        foreach(var l in SceneProviderLeaves){
            string id=(++n).ToString(),state="unresolved",receiver="not_applicable";
            int address=0;
            var values=new List<string[]>();
            if(l.kind=="method_result"){
                var mr=Ref(l.site);var k=MethodKey(mr);MethodDefinition d;
                if(k!=null&&defs.TryGetValue(k,out d)){
                    bool exact=l.site.OpCode.Code==Code.Call||!d.IsVirtual||d.IsFinal||d.DeclaringType.IsSealed;
                    state=exact?"exact_declared_method":"virtual_dispatch_unproved";
                    if(exact){
                        var b=Boundaries(d);
                        foreach(var i in d.Body.Instructions.Where(x=>x.OpCode.Code==Code.Ret))
                            values.Add(SceneProviderValue(Producer(i,0,b),d.ReturnType.FullName));
                    }
                }
            }else{
                var f=l.site.Operand as FieldReference;var k=SceneFieldKey(f);FieldDefinition d;
                if(k!=null&&fields.TryGetValue(k,out d)&&d.IsStatic==(l.kind=="static_field")){
                    state="exact_declared_field";
                    if(!d.IsStatic){
                        var p=Producer(l.site,0,Boundaries(l.caller));
                        receiver=l.caller.HasThis&&p!=null&&p.OpCode.Code==Code.Ldarg_0?
                            "direct_this_read":"other_or_unproved_read";
                    }
                    addresses.TryGetValue(k,out address);
                    List<SceneProviderLeaf> list;
                    if(stores.TryGetValue(k,out list))foreach(var w in list)
                        values.Add(SceneProviderValue(Producer(w.site,0,Boundaries(w.caller)),d.FieldType.FullName));
                }
            }
            Need(values.Count<=4096);
            rows.Add(String.Join("\t",new[]{"leaf",id,l.kind,state,receiver,address.ToString(),values.Count.ToString()}));
            foreach(var v in values)rows.Add(String.Join("\t",new[]{"value",id,v[0],v[1]}));
        }
        Need(rows.Count<=60000);File.WriteAllLines(path,rows);
    }
'''
def patch(s):
    q=prior.patch(s)
    marker="    sealed class SceneArgCaller{"
    leaf='        leaves.Add(new[]{kind,""});return kind;'
    end='        Need(rows.Count<=25000);File.WriteAllLines(output,rows);'
    need(q.count(marker)==q.count(leaf)==q.count(end)==1)
    return q.replace(marker,CS+"\n"+marker).replace(leaf,
        '        if(kind=="instance_field"||kind=="static_field"||kind=="method_result")SceneProviderLeaves.Add(new SceneProviderLeaf{caller=m,site=p,kind=kind});\n'+leaf
    ).replace(end,end+'\n        SceneProviderRows(defs,output+".providers.tsv");')

def history():
    r=json.loads(Path("clients/WHITE_MESH/actual-47936439132.json").read_text())
    q=r["observation"]
    need(r["run_id"]==47936439132 and r["job_id"]==147038231727 and r["head_sha"]=="cbfecde076a56c08821f40d7655608a426aa43ed"
        and r["conclusion"]=="success" and q["status"]=="OBSERVED_SCENE_LOAD_ARGUMENT_CANDIDATES")
    expected=Counter()
    for row in q["argument_provenance"]["mode_rows"]:expected.update(row["leaf_state_counts"])
    need((expected["instance_field"],expected["static_field"],expected["method_result"])==(8,4,2))
    return q

KINDS={"instance_field","static_field","method_result"}
STATES={"unresolved","exact_declared_field","exact_declared_method","virtual_dispatch_unproved"}
RECEIVERS={"not_applicable","direct_this_read","other_or_unproved_read"}
def summarize(raw,names):
    need(0<len(raw)<=8*1024**2 and len(names)==len(set(names))==40)
    rows={}
    for line in raw.splitlines():
        p=line.split("\t")
        if p[0]=="leaf":
            need(len(p)==7 and p[1].isdigit() and p[1] not in rows and p[2] in KINDS and p[3] in STATES and p[4] in RECEIVERS)
            n,c=map(int,p[5:]);need(0<=n<=8000000 and 0<=c<=4096)
            need(p[3] in ({"unresolved","exact_declared_method","virtual_dispatch_unproved"} if p[2]=="method_result" else {"unresolved","exact_declared_field"}))
            need(p[4]=="not_applicable" or (p[2]=="instance_field" and p[3]=="exact_declared_field"))
            if p[3] not in {"exact_declared_field","exact_declared_method"}:need(n==c==0)
            rows[p[1]]=dict(kind=p[2],state=p[3],receiver=p[4],addresses=n,count=c,values=Counter())
        else:
            need(len(p)==4 and p[0]=="value" and p[1] in rows)
            k,v=p[2:]
            if k=="name":
                s=base64.b64decode(v,validate=True).decode("utf-8");need(len(s)<=4096 and "\x00" not in s)
                value=prior.match_name(s,names)
            elif k=="index":
                i=int(v);need(-2**31<=i<2**31)
                value="in_build_table_index" if 0<=i<len(names) else "index_outside_table"
            else:need(k=="unproved" and v=="");value="unproved"
            rows[p[1]]["values"][value]+=1
    need(Counter(r["kind"] for r in rows.values())=={"instance_field":8,"static_field":4,"method_result":2})
    out={}
    for k in sorted(KINDS):
        group=[r for r in rows.values() if r["kind"]==k];values=Counter()
        for r in group:
            need(sum(r["values"].values())==r["count"]);values.update(r["values"])
        out[k]=dict(leaf_occurrences=len(group),declaration_states=dict(Counter(r["state"] for r in group)),
            read_receiver_shapes=dict(Counter(r["receiver"] for r in group)),
            leaves_with_address_sites=sum(r["addresses"]>0 for r in group),
            associated_store_or_return_sites_with_leaf_multiplicity=sum(r["count"] for r in group),
            candidate_shape_counts=dict(values))
    return out

def verify(a,o):
    expected=history();box={}
    acquire0=uses.up.numeric.managed.acquire;report0=prior.report
    def acquire(manifest,root):
        p,q=acquire0(manifest,root);box["dir"]=root.parent;return p,q
    def report(raw,names,counts):
        q=report0(raw,names,counts)
        box["providers"]=summarize((box["dir"]/"events.tsv.scene-arguments.tsv.providers.tsv").read_text(),names)
        return q
    uses.up.numeric.managed.acquire=acquire;prior.report=report
    try:q=targets.report_seed();prior.verify(a,q)
    finally:uses.up.numeric.managed.acquire=acquire0;prior.report=report0
    need(q==expected and "providers" in box)
    o.update(status="OBSERVED_SCENE_PROVIDER_CANDIDATES",phase="complete",measurement_complete=True,
        scene_argument_receipt_reproduced=True,provider_leaf_occurrences=14,provider_candidates=box["providers"],
        reaching_definition_verified=False,actual_receiver_identity_verified=False,actual_scene_argument_verified=False,
        actual_scene_load_verified=False,original_scene_repair_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("patch","verify"))
    for k in ("manifest","exe","texture-exe","layout","out","cs"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="patch":a.out.write_text(patch(a.cs.read_text()));return 0
    o=targets.report_seed()
    try:
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):verify(a,o)
    except Exception as e:o.update(status="INCONCLUSIVE",failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SCENE_PROVIDER_CANDIDATES "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_SCENE_PROVIDER_CANDIDATES" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_patch(self):
        s=patch(Path("tools/white_mesh_batch/Wm01SkyboxColorTimeWriters.cs").read_text())
        self.assertIn('SceneProviderRows(defs,output+".providers.tsv")',s)
    def fixture(self):
        rows=[]
        for i,k in enumerate(["instance_field"]*8+["static_field"]*4+["method_result"]*2):
            s="exact_declared_method" if k=="method_result" else "exact_declared_field"
            rows.append("\t".join(("leaf",str(i),k,s,"not_applicable","0","1")))
            rows.append("\t".join(("value",str(i),"index","0")))
        return "\n".join(rows)
    def test_summary(self):
        names=["private/"+str(i)+".unity" for i in range(40)]
        q=summarize(self.fixture(),names)
        self.assertEqual(q["instance_field"]["candidate_shape_counts"],{"in_build_table_index":8})
        self.assertNotIn("private/",json.dumps(q))
    def test_reject_missing_and_count(self):
        names=["private/"+str(i)+".unity" for i in range(40)]
        for raw in (self.fixture().rsplit("\n",2)[0],self.fixture().replace("\t0\t1\n","\t0\t2\n",1)):
            with self.assertRaises(Exception):summarize(raw,names)
if __name__=="__main__":raise SystemExit(main())
