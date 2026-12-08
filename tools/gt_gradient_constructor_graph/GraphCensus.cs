// Metadata-only bounded static direct call graph. Native dispatch remains opaque.
using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Text.Json;
internal static partial class Program {
    const int GraphLimit=256;
    static readonly HashSet<MethodDefinition> graphRoots=new();
    static string GraphKey(MethodDefinition m)=>m.Module.Assembly.Name.FullName+":"+m.MetadataToken.ToUInt32()+":"+m.FullName;
    static void GraphObserve(MethodDefinition m){graphRoots.Add(m);Need(graphRoots.Count<=GraphLimit);}
    sealed record GraphHit(MethodDefinition? Method,string Outcome);
    static GraphHit GraphResolve(MethodReference t,PinnedResolver r) {
        var owner=StrictType(t.DeclaringType,r);
        if(owner.Definition==null)return new(null,"owner_unresolved");
        var candidates=owner.Definition.Methods.Where(m=>Shape(t,m)).ToArray();
        if(candidates.Length==0)return new(null,"shape_unresolved");
        var sig=candidates.Select(m=>SignatureMatch(t,m,r)).ToArray();
        if(sig.Any(x=>x==null))return new(null,"signature_unresolved");
        int n=sig.Count(x=>x==true);
        if(n==0)return new(null,"signature_mismatch");
        if(n!=1)return new(null,"signature_ambiguous");
        return new(candidates[Array.IndexOf(sig,true)],"exact");
    }
    sealed class GraphCounts {
        public int root_methods,root_managed_methods,visited_methods,managed_methods,terminal_methods,frontier_methods,
            instructions,exception_handlers,branches,throws,field_writes,static_field_writes,field_address_loads,static_field_reads,
            dynamic_operations,allocation_sites,call_sites,exact_direct_sites,virtual_sites,indirect_sites,
            unresolved_direct_sites,native_terminal_call_sites,managed_direct_call_sites,static_initializer_type_occurrences;
        public Dictionary<string,int> terminal_kinds=new(StringComparer.Ordinal){
            ["internalcall"]=0,["runtime_or_native"]=0,["pinvoke"]=0,["abstract"]=0,["other_bodyless"]=0};
        public Dictionary<string,int> unresolved_reasons=new(StringComparer.Ordinal){
            ["owner_unresolved"]=0,["shape_unresolved"]=0,["signature_unresolved"]=0,
            ["signature_mismatch"]=0,["signature_ambiguous"]=0,["invalid_operand"]=0};
        public Dictionary<string,int> direct_site_kinds=new(StringComparer.Ordinal){
            ["managed_il"]=0,["internalcall"]=0,["runtime_or_native"]=0,["pinvoke"]=0,["abstract"]=0,["other_bodyless"]=0};
        public void Check(){
            Need(visited_methods==managed_methods+terminal_methods&&terminal_methods==terminal_kinds.Values.Sum());
            Need(root_managed_methods<=root_methods&&root_methods<=visited_methods+frontier_methods);
            Need(call_sites==exact_direct_sites+virtual_sites+indirect_sites+unresolved_direct_sites);
            Need(exact_direct_sites==managed_direct_call_sites+native_terminal_call_sites&&exact_direct_sites==direct_site_kinds.Values.Sum());
            Need(unresolved_direct_sites==unresolved_reasons.Values.Sum());
            Need(managed_direct_call_sites==direct_site_kinds["managed_il"]&&static_field_writes<=field_writes);
        }
    }
    static GraphCounts GraphScan(IEnumerable<MethodDefinition> roots,PinnedResolver r,int limit){
        Need(limit>0&&limit<=GraphLimit);
        var start=roots.Distinct().OrderBy(GraphKey,StringComparer.Ordinal).ToArray();
        Need(start.Length>0&&start.Length<=limit);
        var q=new GraphCounts{root_methods=start.Length,root_managed_methods=start.Count(m=>BodyKind(m)=="managed_il")};
        var pending=new Queue<MethodDefinition>(start);
        var scheduled=new HashSet<string>(start.Select(GraphKey),StringComparer.Ordinal);
        var initTypes=new HashSet<string>(StringComparer.Ordinal);
        while(pending.Count>0&&q.visited_methods<limit){
            var m=pending.Dequeue();Need(r.Owns(m.Module));q.visited_methods++;
            var type=m.DeclaringType;
            string typeKey=type.Module.Assembly.Name.FullName+":"+type.FullName;
            if(initTypes.Add(typeKey)&&type.Methods.Any(x=>x.IsConstructor&&x.IsStatic))q.static_initializer_type_occurrences++;
            string kind=BodyKind(m);
            if(kind!="managed_il"){q.terminal_methods++;q.terminal_kinds[kind]++;continue;}
            q.managed_methods++;
            var body=m.Body;Need(body.Instructions.Count<=65536&&body.ExceptionHandlers.Count<=1024);
            q.instructions+=body.Instructions.Count;q.exception_handlers+=body.ExceptionHandlers.Count;
            foreach(var i in body.Instructions){
                var c=i.OpCode.Code;
                if(i.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch)q.branches++;
                if(c is Code.Throw or Code.Rethrow)q.throws++;
                if(c is Code.Stfld or Code.Stsfld)q.field_writes++;
                if(c==Code.Stsfld)q.static_field_writes++;
                if(c is Code.Ldflda or Code.Ldsflda)q.field_address_loads++;
                if(c is Code.Ldsfld or Code.Ldsflda)q.static_field_reads++;
                if(c is Code.Ldftn or Code.Ldvirtftn or Code.Ldtoken or Code.Jmp)q.dynamic_operations++;
                if(c is Code.Newobj or Code.Newarr or Code.Box)q.allocation_sites++;
                if(c is not (Code.Call or Code.Callvirt or Code.Calli or Code.Newobj))continue;
                q.call_sites++;
                if(c==Code.Calli){q.indirect_sites++;continue;}
                if(c==Code.Callvirt){q.virtual_sites++;continue;} // no speculative dispatch
                if(i.Operand is not MethodReference t){
                    q.unresolved_direct_sites++;q.unresolved_reasons["invalid_operand"]++;continue;
                }
                var h=GraphResolve(t,r);
                if(h.Method==null){q.unresolved_direct_sites++;q.unresolved_reasons[h.Outcome]++;continue;}
                var target=h.Method;Need(r.Owns(target.Module));q.exact_direct_sites++;
                string k=BodyKind(target);q.direct_site_kinds[k]++;
                if(k=="managed_il")q.managed_direct_call_sites++;else q.native_terminal_call_sites++;
                if(scheduled.Add(GraphKey(target))){
                    // Explicit bound on total unique endpoints in addition to traversal.
                    Need(scheduled.Count<=4096);pending.Enqueue(target);
                }
            }
        }
        q.frontier_methods=pending.Count;Need(scheduled.Count==q.visited_methods+q.frontier_methods);q.Check();
        return q;
    }
    static void GraphReport(){
        var q=GraphScan(graphRoots,endpointResolver!,GraphLimit);
        Need(q.root_methods==5&&q.root_managed_methods==5);
        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_GRAPH_CENSUS "+JsonSerializer.Serialize(new{
            scope="authenticated_original_external_endpoint_static_direct_call_graph",
            providers=endpointResolver!.Count,method_limit=GraphLimit,census=q,
            bounded_explicit_direct_call_graph_complete=q.frontier_methods==0&&q.unresolved_direct_sites==0&&q.virtual_sites==0&&q.indirect_sites==0&&q.dynamic_operations==0,
            native_terminal_execution_verified=false,implicit_initializers_verified=false,
            full_runtime_call_closure_verified=false,callback_safety_verified=false,original_serialized_asset_import_verified=false,
            production=false,device=false,XAPK=false
        },Options));
    }
    static void GraphSelftest(){
        string dir=Path.Combine(Path.GetTempPath(),"gt-graph-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(dir);
        try{
            using(var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Fixture",new Version(1,0,0,0)),"Fixture",ModuleKind.Dll)){
                var m=a.MainModule;var t=new TypeDefinition("Fixture","T",TypeAttributes.Public|TypeAttributes.Class);m.Types.Add(t);
                MethodDefinition Create(string n){var z=new MethodDefinition(n,MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Void);t.Methods.Add(z);return z;}
                var x=Create("Root");var y=Create("Helper");var z=Create("Native");z.ImplAttributes=MethodImplAttributes.InternalCall;
                var loop=Create("Loop");var unresolved=Create("Unresolved");
                void Body(MethodDefinition d,params MethodDefinition[] calls){var il=d.Body.GetILProcessor();foreach(var c in calls)il.Append(Instruction.Create(OpCodes.Call,c));il.Append(Instruction.Create(OpCodes.Ret));}
                Body(x,y,y,z);Body(y,z);Body(loop,loop);
                var il=unresolved.Body.GetILProcessor();var mt=new TypeReference("Other","Missing",m,new AssemblyNameReference("Missing",new Version(1,0,0,0)));
                il.Append(Instruction.Create(OpCodes.Call,new MethodReference("Missing",m.TypeSystem.Void,mt)));il.Append(Instruction.Create(OpCodes.Ret));
                a.Write(Path.Combine(dir,"Fixture.dll"));
            }
            using var r=new PinnedResolver(dir,1);
            var root=r.Exact(new AssemblyNameReference("Fixture",new Version(1,0,0,0)))!.MainModule.GetType("Fixture.T");
            MethodDefinition M(string name)=>root.Methods.Single(x=>x.Name==name);
            var q=GraphScan(new[]{M("Root")},r,16);
            Need(q.visited_methods==3&&q.managed_methods==2&&q.terminal_methods==1);
            Need(q.call_sites==4&&q.exact_direct_sites==4&&q.managed_direct_call_sites==2&&q.native_terminal_call_sites==2);
            Need(q.terminal_kinds["internalcall"]==1&&q.frontier_methods==0);
            q=GraphScan(new[]{M("Root")},r,1);Need(q.visited_methods==1&&q.frontier_methods==2);
            q=GraphScan(new[]{M("Loop")},r,16);Need(q.visited_methods==1&&q.call_sites==1&&q.frontier_methods==0);
            q=GraphScan(new[]{M("Unresolved")},r,16);Need(q.unresolved_direct_sites==1&&q.unresolved_reasons["owner_unresolved"]==1);
            q=GraphScan(new[]{M("Root"),M("Helper")},r,16);Need(q.root_methods==2&&q.visited_methods==3);
        }finally{Directory.Delete(dir,true);}
        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_GRAPH_CONTROLS_PASS=7");
    }
}
