using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

// Static metadata and IL only. Never load or execute the original managed code.
static class Program {
    static void Need(bool ok) { if(!ok)throw new InvalidDataException("GT_IL_CONTRACT"); }
    static string S(JsonElement e,string n)=>e.GetProperty(n).GetString()??throw new InvalidDataException("GT_IL_QUERY");
    static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> roots) {
        foreach(var t in roots) { yield return t; foreach(var n in Types(t.NestedTypes))yield return n; }
    }
    static bool Read(Code c)=>c is Code.Ldfld or Code.Ldsfld;
    static bool Write(Code c)=>c is Code.Stfld or Code.Stsfld;
    static bool Address(Code c)=>c is Code.Ldflda or Code.Ldsflda;
    static bool Call(Code c)=>c is Code.Call or Code.Callvirt;
    static string TypeName(string ns,string cls)=>ns.Length==0?cls:ns+"."+cls;
    static (Guid,int) Id(FieldDefinition f)=>(f.Module.Mvid,f.MetadataToken.ToInt32());
    static (Guid,int) IdM(MethodDefinition m)=>(m.Module.Mvid,m.MetadataToken.ToInt32());
    static bool ExactType(TypeReference t,TypeDefinition d) {
        try { var v=t.Resolve();return v!=null&&v.Module.Mvid==d.Module.Mvid&&v.MetadataToken==d.MetadataToken; }
        catch(AssemblyResolutionException){return false;}catch(ResolutionException){return false;}
    }
    sealed class PinnedResolver : IAssemblyResolver {
        readonly string dir;
        readonly Dictionary<string,(long Size,string Sha)> pins;
        readonly Dictionary<string,AssemblyDefinition> opened=new(StringComparer.Ordinal);
        public PinnedResolver(string dir,JsonElement p) {
            this.dir=dir;pins=p.EnumerateObject().ToDictionary(x=>x.Name,x=>(x.Value[0].GetInt64(),x.Value[1].GetString()!),StringComparer.Ordinal);
            Need(pins.Count==151&&pins.Keys.All(x=>Path.GetFileName(x)==x&&x.EndsWith(".dll",StringComparison.Ordinal)));
            Verify();
        }
        public void Verify() {
            foreach(var (name,pin) in pins) {
                string p=Path.Combine(dir,name);
                using var f=File.OpenRead(p);Need(f.Length==pin.Size&&Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant()==pin.Sha);
            }
        }
        public AssemblyDefinition Open(string file) {
            Need(pins.ContainsKey(file));
            if(opened.TryGetValue(file,out var existing))return existing;
            var a=AssemblyDefinition.ReadAssembly(Path.Combine(dir,file),new ReaderParameters{AssemblyResolver=this,ReadingMode=ReadingMode.Deferred,InMemory=true});
            Need(a.Name.Name+".dll"==file&&a.Modules.Count==1);
            opened.Add(file,a);return a;
        }
        public AssemblyDefinition Resolve(AssemblyNameReference name)=>Resolve(name,new ReaderParameters());
        public AssemblyDefinition Resolve(AssemblyNameReference name,ReaderParameters parameters) {
            string file=name.Name+".dll";
            if(!pins.ContainsKey(file))throw new AssemblyResolutionException(name);
            var a=Open(file);
            if(!String.Equals(a.Name.FullName,name.FullName,StringComparison.Ordinal))throw new AssemblyResolutionException(name);
            return a;
        }
        public void Dispose(){foreach(var a in opened.Values)a.Dispose();}
    }
    static TypeDefinition UniqueType(AssemblyDefinition a,string ns,string cls) {
        var hits=Types(a.MainModule.Types).Where(t=>t.Namespace==ns&&t.Name==cls&&!t.IsNested).ToArray();
        Need(hits.Length==1);return hits[0];
    }
    static FieldDefinition UniqueField(TypeDefinition t,string name) {
        var fs=t.Fields.Where(f=>f.Name==name).ToArray();Need(fs.Length==1&&!fs[0].IsStatic);return fs[0];
    }
    static FieldDefinition? ResolveField(FieldReference f) {
        try{return f.Resolve();}catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    static MethodDefinition? ResolveMethod(MethodReference m) {
        try{return m.Resolve();}catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    static bool EvalSignature(MethodReference m) => m.Name=="Evaluate"&&m.HasThis&&m.DeclaringType.FullName=="UnityEngine.Gradient"&&m.Parameters.Count==1&&m.Parameters[0].ParameterType.FullName=="System.Single"&&m.ReturnType.FullName=="UnityEngine.Color";
    static HashSet<int> Reach(IEnumerable<int> start,Dictionary<int,HashSet<int>> edges,int maxDepth) {
        var seen=new HashSet<int>(start);var queue=new Queue<(int,int)>(seen.Select(x=>(x,0)));
        while(queue.Count>0){var (m,d)=queue.Dequeue();if(d==maxDepth||!edges.TryGetValue(m,out var next))continue;
            foreach(int n in next)if(seen.Add(n)){Need(seen.Count<=200000);queue.Enqueue((n,d+1));}}
        return seen;
    }
    sealed class Stats {
        public int Reads,Writes,Addresses;
        public HashSet<int> ReadMethods=new();
    }
    static object Run(string dir,string query) {
        using var doc=JsonDocument.Parse(File.ReadAllBytes(query));var q=doc.RootElement;
        using var resolver=new PinnedResolver(dir,q.GetProperty("providers"));
        var target=q.GetProperty("target");var targetAsm=resolver.Open(S(target,"assembly"));
        var targetType=UniqueType(targetAsm,S(target,"namespace"),S(target,"root_class"));
        var root=UniqueField(targetType,S(target,"root_field"));
        TypeDefinition? nested=null;try{nested=root.FieldType.Resolve();}catch(AssemblyResolutionException){}catch(ResolutionException){}
        Need(nested!=null);
        var names=target.GetProperty("gradient_fields").EnumerateArray().Select(x=>x.GetString()!).ToArray();Need(names.Length==3&&names.Distinct().Count()==3);
        var arrays=names.Select(n=>UniqueField(nested!,n)).ToArray();
        Need(arrays.All(f=>f.FieldType is ArrayType a&&a.IsVector&&a.ElementType.FullName=="UnityEngine.Gradient"));
        var rows=q.GetProperty("rows").EnumerateArray().ToArray();Need(rows.Length==9);
        var selected=new HashSet<AssemblyDefinition>{targetAsm};
        var fields=new List<FieldDefinition>();var modes=new List<string>();var typeExact=new List<bool>();
        foreach(var r in rows){
            var a=resolver.Open(S(r,"assembly"));selected.Add(a);
            var t=UniqueType(a,S(r,"namespace"),S(r,"class"));
            var f=UniqueField(t,S(r,"field"));fields.Add(f);
            string mode=S(r,"source_mode");Need(mode is "prefix" or "full");modes.Add(mode);
            typeExact.Add(ExactType(f.FieldType,targetType));
        }
        Need(modes.Count(x=>x=="prefix")==6);
        var watched=fields.Concat(new[]{root}).Concat(arrays).GroupBy(Id).Select(g=>g.First()).ToArray();
        var stats=watched.ToDictionary(Id,_=>new Stats());
        var fieldNames=watched.Select(f=>(f.DeclaringType.FullName,f.Name)).ToHashSet();
        var methods=selected.SelectMany(a=>Types(a.MainModule.Types)).SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
        Need(methods.Length>0&&methods.Length<=200000);
        var methodIds=methods.Select((m,i)=>(Id:IdM(m),Index:i)).ToDictionary(x=>x.Id,x=>x.Index);
        var edges=new Dictionary<int,HashSet<int>>();var evalMethods=new HashSet<int>();
        var selectedNames=selected.Select(a=>a.Name.Name).ToHashSet(StringComparer.Ordinal);
        int instructions=0,unresolvedField=0,unresolvedCall=0,evalSites=0,unresolvedEval=0;
        for(int i=0;i<methods.Length;i++){
            var m=methods[i];var next=new HashSet<int>();
            foreach(var ins in m.Body.Instructions){
                Need(++instructions<=15000000);var c=ins.OpCode.Code;
                if(ins.Operand is FieldReference f&&(Read(c)||Write(c)||Address(c))&&fieldNames.Contains((f.DeclaringType.FullName,f.Name))){
                    var d=ResolveField(f);if(d==null){unresolvedField++;continue;}
                    if(!stats.TryGetValue(Id(d),out var st))continue;
                    if(Read(c)){st.Reads++;st.ReadMethods.Add(i);}else if(Write(c))st.Writes++;else st.Addresses++;
                }
                if(ins.Operand is not MethodReference mr||!Call(c))continue;
                bool eval=EvalSignature(mr);
                var scope=mr.DeclaringType.Scope;
                string? asm=scope is AssemblyNameReference an?an.Name:scope is ModuleDefinition md?md.Assembly.Name.Name:null;
                if(!eval&&(asm==null||!selectedNames.Contains(asm)))continue;
                var dest=ResolveMethod(mr);if(dest==null){if(eval)unresolvedEval++;else unresolvedCall++;continue;}
                if(eval&&EvalSignature(dest)&&dest.Module.Assembly.Name.Name is "UnityEngine" or "UnityEngine.CoreModule"){evalSites++;evalMethods.Add(i);}
                if(methodIds.TryGetValue(IdM(dest),out int index))next.Add(index);
            }
            if(next.Count>0)edges[i]=next;
        }
        var rootReads=stats[Id(root)].ReadMethods;
        var arrayReads=arrays.Select(x=>stats[Id(x)].ReadMethods).ToArray();
        var outRows=new List<object>();
        for(int i=0;i<fields.Count;i++){
            var st=stats[Id(fields[i])];var reach=Reach(st.ReadMethods,edges,8);
            outRows.Add(new {source_mode=modes[i],exact_declared_target_type=typeExact[i],read_sites=st.Reads,write_sites=st.Writes,address_sites=st.Addresses,read_methods=st.ReadMethods.Count,
                same_method_root_read=st.ReadMethods.Overlaps(rootReads),same_method_array_reads=arrayReads.Select(x=>st.ReadMethods.Overlaps(x)).ToArray(),
                same_method_evaluate=st.ReadMethods.Overlaps(evalMethods),bounded_call_root_read=reach.Overlaps(rootReads),bounded_call_array_reads=arrayReads.Select(x=>reach.Overlaps(x)).ToArray(),bounded_call_evaluate=reach.Overlaps(evalMethods)});
        }
        resolver.Verify();
        return new {providers_rehashed=151,selected_assemblies=selected.Count,methods_scanned=methods.Length,instructions_scanned=instructions,unique_consumer_fields=fields.Select(Id).Distinct().Count(),consumer_rows=outRows,
            target_root_read_sites=stats[Id(root)].Reads,target_array_read_sites=arrays.Select(x=>stats[Id(x)].Reads).ToArray(),resolved_evaluate_sites=evalSites,unresolved_evaluate_sites=unresolvedEval,unresolved_watched_field_operands=unresolvedField,unresolved_selected_call_operands=unresolvedCall,
            max_call_depth=8,method_graph_only=true,operand_dataflow_verified=false,runtime_reachability_verified=false,unity_import_verified=false,production=false,device=false,XAPK=false};
    }
    static void Selftest(){
        Need(Read(Code.Ldfld)&&Read(Code.Ldsfld)&&!Read(Code.Ldflda));
        Need(Write(Code.Stfld)&&Write(Code.Stsfld)&&!Write(Code.Ldfld));
        Need(Address(Code.Ldflda)&&!Address(Code.Stfld));
        Need(Call(Code.Call)&&Call(Code.Callvirt)&&!Call(Code.Newobj));
        var e=new Dictionary<int,HashSet<int>>{{0,new(){1}},{1,new(){2}},{2,new(){0,3}}};
        Need(Reach(new[]{0},e,0).SetEquals(new[]{0}));
        Need(Reach(new[]{0},e,1).SetEquals(new[]{0,1}));
        Need(Reach(new[]{0},e,8).SetEquals(new[]{0,1,2,3}));
        Need(Reach(new[]{4},e,8).SetEquals(new[]{4}));
        Console.WriteLine("GT_GRADIENT_CONSUMER_IL_SELFTEST_PASS=8");
    }
    static int Main(string[] args){
        try{if(args.Length==1&&args[0]=="--selftest"){Selftest();return 0;}
            Need(args.Length==3&&new FileInfo(args[1]).Length<=1048576);
            var result=Run(args[0],args[1]);string json=JsonSerializer.Serialize(result);
            File.WriteAllText(args[2],json);Console.WriteLine("GT_GRADIENT_CONSUMER_IL_CENSUS "+json);return 0;
        }catch(Exception){Console.Error.WriteLine("GT_GRADIENT_CONSUMER_IL_INCONCLUSIVE");return 2;}
    }
}
