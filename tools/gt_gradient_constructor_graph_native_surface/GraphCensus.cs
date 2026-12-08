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
    sealed class BoundaryCounts {
        internal readonly HashSet<MethodDefinition> InitializerRoots=new();
        internal readonly NativeSurface Native=new();
        public int owner_sites,initializer_types,initializer_methods,initializer_managed,initializer_bodyless,initializer_instructions,
            initializer_calls,initializer_exact_direct,initializer_unresolved_direct,initializer_virtual,initializer_indirect,
            initializer_static_writes,initializer_field_writes,initializer_dynamic,initializer_branches,initializer_throws;
        public Dictionary<string,int> owner_reasons=new(StringComparer.Ordinal){
            ["unsupported_scope"]=0,["owner_identity_absent"]=0,["owner_same_name_identity_drift"]=0,["owner_type_absent"]=0,
            ["forwarder_invalid"]=0,["forwarder_identity_absent"]=0,["forwarder_cycle"]=0};
        public Dictionary<string,int> owner_forms=new(StringComparer.Ordinal){
            ["array"]=0,["generic_instance"]=0,["generic_parameter"]=0,["other_specification"]=0,["named"]=0};
        public Dictionary<string,int> owner_member_forms=new(StringComparer.Ordinal){
            ["ctor"]=0,["get"]=0,["set"]=0,["address"]=0,["other"]=0};
        public DriftCounts drift=new();
        public void ObserveOwner(MethodReference t,PinnedResolver r){
            var owner=StrictType(t.DeclaringType,r);
            Need(owner.Definition==null&&owner_reasons.ContainsKey(owner.Reason));
            owner_sites++;owner_reasons[owner.Reason]++;
            if(owner.Reason=="owner_same_name_identity_drift")drift.Observe(t,r);
            var ty=t.DeclaringType;
            owner_forms[ty is ArrayType?"array":ty is GenericInstanceType?"generic_instance":ty is GenericParameter?"generic_parameter":ty is TypeSpecification?"other_specification":"named"]++;
            owner_member_forms[t.Name==".ctor"?"ctor":t.Name=="Get"?"get":t.Name=="Set"?"set":t.Name=="Address"?"address":"other"]++;
        }
        public void ObserveInitializer(TypeDefinition t,PinnedResolver r){
            var methods=t.Methods.Where(x=>x.IsConstructor&&x.IsStatic).ToArray();
            if(methods.Length==0)return;
            Need(methods.Length<=8);
            initializer_types++;
            foreach(var m in methods){
                Need(r.Owns(m.Module));initializer_methods++;
                InitializerRoots.Add(m);
                if(BodyKind(m)!="managed_il"){initializer_bodyless++;continue;}
                initializer_managed++;
                Need(m.Body.Instructions.Count<=65536);
                initializer_instructions+=m.Body.Instructions.Count;
                foreach(var i in m.Body.Instructions){
                    var c=i.OpCode.Code;
                    if(c==Code.Stsfld)initializer_static_writes++;
                    if(c is Code.Stfld or Code.Stsfld)initializer_field_writes++;
                    if(i.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch)initializer_branches++;
                    if(c is Code.Throw or Code.Rethrow)initializer_throws++;
                    if(c is Code.Ldftn or Code.Ldvirtftn or Code.Ldtoken or Code.Jmp)initializer_dynamic++;
                    if(c is not (Code.Call or Code.Callvirt or Code.Calli or Code.Newobj))continue;
                    initializer_calls++;
                    if(c==Code.Calli){initializer_indirect++;continue;}
                    if(c==Code.Callvirt){initializer_virtual++;continue;}
                    if(i.Operand is MethodReference mr&&GraphResolve(mr,r).Method!=null)initializer_exact_direct++;
                    else initializer_unresolved_direct++;
                }
            }
        }
        public void Check(GraphCounts q){
            drift.Check(owner_reasons["owner_same_name_identity_drift"]);
            Need(owner_sites==q.unresolved_reasons["owner_unresolved"]&&owner_sites==owner_reasons.Values.Sum()&&owner_sites==owner_forms.Values.Sum()&&owner_sites==owner_member_forms.Values.Sum());
            Need(initializer_types==q.static_initializer_type_occurrences&&initializer_methods==initializer_managed+initializer_bodyless&&initializer_types<=initializer_methods);
            Need(initializer_calls==initializer_exact_direct+initializer_unresolved_direct+initializer_virtual+initializer_indirect);
            Need(initializer_calls<=initializer_instructions&&initializer_static_writes<=initializer_field_writes&&initializer_field_writes<=initializer_instructions);
        }
    }
    sealed class DriftCounts {
        internal readonly HashSet<MethodDefinition> CandidateRoots=new();
        internal readonly Dictionary<string,int> VersionParts=new(StringComparer.Ordinal){{"major",0},{"minor",0},{"build",0},{"revision",0}};
        internal int ProviderNewer,ProviderOlder;
        public int sites,unique_candidate,multiple_candidates,version_diff,token_diff,culture_diff,
            owner_type_present,owner_type_absent,owner_type_forwarded,shape_zero,shape_one,shape_multiple,
            signature_unique,signature_mismatch,signature_unresolved,signature_ambiguous;
        public void Observe(MethodReference t,PinnedResolver r){
            Need(t.DeclaringType.Scope is AssemblyNameReference);
            var n=(AssemblyNameReference)t.DeclaringType.Scope;
            Need(r.Exact(n)==null);
            var same=r.SameName(n);Need(same.Length>0);sites++;
            if(same.Length!=1){multiple_candidates++;return;}
            unique_candidate++;
            var a=same[0];Need(r.Owns(a.MainModule));
            bool v=a.Name.Version!=n.Version;
            bool k=!(a.Name.PublicKeyToken??Array.Empty<byte>()).SequenceEqual(n.PublicKeyToken??Array.Empty<byte>());
            bool c=(a.Name.Culture??"")!=(n.Culture??"");
            if(v){
                version_diff++;
                var av=a.Name.Version;var nv=n.Version;
                if(av.Major!=nv.Major)VersionParts["major"]++;
                if(av.Minor!=nv.Minor)VersionParts["minor"]++;
                if(av.Build!=nv.Build)VersionParts["build"]++;
                if(av.Revision!=nv.Revision)VersionParts["revision"]++;
                if(av.CompareTo(nv)>0)ProviderNewer++;else ProviderOlder++;
            }
            if(k)token_diff++;if(c)culture_diff++;
            var ty=a.MainModule.GetType(t.DeclaringType.FullName);
            var exported=a.MainModule.ExportedTypes.Where(x=>x.FullName==t.DeclaringType.FullName).ToArray();
            if(ty==null){if(exported.Length==1&&exported[0].IsForwarder)owner_type_forwarded++;else owner_type_absent++;return;}
            if(exported.Length!=0){owner_type_absent++;return;}
            owner_type_present++;
            var shapes=ty.Methods.Where(m=>Shape(t,m)).ToArray();
            if(shapes.Length==0){shape_zero++;return;}
            if(shapes.Length==1)shape_one++;else shape_multiple++;
            var matches=shapes.Select(m=>SignatureMatch(t,m,r)).ToArray();
            if(matches.Any(x=>x==null))signature_unresolved++;
            else if(matches.Count(x=>x==true)==1){
                signature_unique++;
                var m=shapes[Array.IndexOf(matches,true)];Need(r.Owns(m.Module));CandidateRoots.Add(m);
            }
            else if(matches.Count(x=>x==true)==0)signature_mismatch++;
            else signature_ambiguous++;
            // Candidate roots are collected only for a separate static diagnostic, never inserted in the strict original graph.
        }
        public void Check(int n){
            Need(sites==n&&sites==unique_candidate+multiple_candidates);
            Need(ProviderNewer+ProviderOlder==version_diff&&VersionParts.Values.All(x=>x>=0&&x<=version_diff)&&CandidateRoots.Count<=signature_unique);
            Need(version_diff<=unique_candidate&&token_diff<=unique_candidate&&culture_diff<=unique_candidate);
            Need(unique_candidate==owner_type_present+owner_type_absent+owner_type_forwarded);
            Need(owner_type_present==shape_zero+shape_one+shape_multiple);
            Need(shape_one+shape_multiple==signature_unique+signature_mismatch+signature_unresolved+signature_ambiguous);
        }
    }
    sealed class NativeSurface {
        public int sites,distinct_methods,distinct_types,static_sites,instance_sites,public_sites,nonpublic_sites,constructor_sites,other_member_sites,byref_parameter_sites;
        public Dictionary<string,int> owners=new(StringComparer.Ordinal) {
            ["gradient"]=0,["animation_curve"]=0,["scriptable_object"]=0,["object"]=0,["material"]=0,["texture2d"]=0,["other_unity"]=0,["other"]=0};
        public Dictionary<string,int> returns=new(StringComparer.Ordinal) {
            ["void"]=0,["intptr"]=0,["bool"]=0,["primitive"]=0,["reference"]=0,["other"]=0};
        public Dictionary<string,int> parameter_counts=new(StringComparer.Ordinal) {
            ["zero"]=0,["one"]=0,["two"]=0,["three_or_more"]=0};
        public Dictionary<string,int> known_api_families=new(StringComparer.Ordinal) {
            ["gradient_init"]=0,["gradient_cleanup"]=0,["curve_init"]=0,["curve_cleanup"]=0,["scriptable_create"]=0,["other"]=0};
        readonly HashSet<string> methods=new(StringComparer.Ordinal),types=new(StringComparer.Ordinal);
        public void Observe(MethodDefinition m) {
            Need(BodyKind(m)=="internalcall"&&m.IsInternalCall&&!m.HasBody);
            sites++;
            methods.Add(GraphKey(m));types.Add(m.Module.Assembly.Name.FullName+":"+m.DeclaringType.FullName);
            distinct_methods=methods.Count;distinct_types=types.Count;
            if(m.IsStatic)static_sites++;else instance_sites++;
            if(m.IsPublic)public_sites++;else nonpublic_sites++;
            if(m.IsConstructor)constructor_sites++;else other_member_sites++;
            if(m.Parameters.Any(p=>p.ParameterType.IsByReference))byref_parameter_sites++;
            string n=m.DeclaringType.FullName;
            string family=n switch{
                "UnityEngine.Gradient"=>"gradient","UnityEngine.AnimationCurve"=>"animation_curve",
                "UnityEngine.ScriptableObject"=>"scriptable_object","UnityEngine.Object"=>"object",
                "UnityEngine.Material"=>"material","UnityEngine.Texture2D"=>"texture2d",
                _=>n.StartsWith("UnityEngine.",StringComparison.Ordinal)?"other_unity":"other"};
            owners[family]++;
            string ret=m.ReturnType.MetadataType switch {
                MetadataType.Void=>"void",MetadataType.IntPtr=>"intptr",MetadataType.Boolean=>"bool",
                MetadataType.Byte or MetadataType.SByte or MetadataType.Int16 or MetadataType.UInt16 or MetadataType.Int32 or MetadataType.UInt32 or MetadataType.Int64 or MetadataType.UInt64 or MetadataType.Single or MetadataType.Double or MetadataType.Char=>"primitive",
                MetadataType.Class or MetadataType.Object or MetadataType.String or MetadataType.Array=>"reference",_=>"other"};
            returns[ret]++;
            parameter_counts[m.Parameters.Count switch {0=>"zero",1=>"one",2=>"two",_=>"three_or_more"}]++;
            string api=family switch{
                "gradient" when m.Name=="Init"=>"gradient_init",
                "gradient" when m.Name=="Cleanup"=>"gradient_cleanup",
                "animation_curve" when m.Name=="Init"=>"curve_init",
                "animation_curve" when m.Name=="Cleanup"=>"curve_cleanup",
                "scriptable_object" when m.Name is "CreateScriptableObject" or "CreateScriptableObjectInstanceFromType" or "CreateScriptableObjectInstanceFromName"=>"scriptable_create",
                _=>"other"};
            known_api_families[api]++;
        }
        public void Check(int n) {
            Need(sites==n&&distinct_types<=distinct_methods&&distinct_methods<=sites);
            Need(static_sites+instance_sites==sites&&public_sites+nonpublic_sites==sites&&constructor_sites+other_member_sites==sites&&byref_parameter_sites<=sites);
            foreach(var d in new[]{owners,returns,parameter_counts,known_api_families})Need(d.Values.Sum()==sites);
        }
    }
    static GraphCounts GraphScan(IEnumerable<MethodDefinition> roots,PinnedResolver r,int limit,BoundaryCounts? boundary=null){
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
            if(initTypes.Add(typeKey)&&type.Methods.Any(x=>x.IsConstructor&&x.IsStatic)){
                q.static_initializer_type_occurrences++;boundary?.ObserveInitializer(type,r);
            }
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
                if(h.Method==null){
                    q.unresolved_direct_sites++;q.unresolved_reasons[h.Outcome]++;
                    if(h.Outcome=="owner_unresolved")boundary?.ObserveOwner(t,r);
                    continue;
                }
                var target=h.Method;Need(r.Owns(target.Module));q.exact_direct_sites++;
                string k=BodyKind(target);q.direct_site_kinds[k]++;
                if(k=="managed_il")q.managed_direct_call_sites++;else q.native_terminal_call_sites++;
                if(k=="internalcall")boundary?.Native.Observe(target);
                if(scheduled.Add(GraphKey(target))){
                    // Explicit bound on total unique endpoints in addition to traversal.
                    Need(scheduled.Count<=4096);pending.Enqueue(target);
                }
            }
        }
        q.frontier_methods=pending.Count;Need(scheduled.Count==q.visited_methods+q.frontier_methods);q.Check();
        boundary?.Check(q);
        boundary?.Native.Check(q.direct_site_kinds["internalcall"]);
        return q;
    }
    static void GraphReport(){
        var b=new BoundaryCounts();
        var q=GraphScan(graphRoots,endpointResolver!,GraphLimit,b);
        Need(q.root_methods==5&&q.root_managed_methods==5);
        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_GRAPH_CENSUS "+JsonSerializer.Serialize(new{
            scope="authenticated_original_external_endpoint_static_direct_call_graph",
            providers=endpointResolver!.Count,method_limit=GraphLimit,census=q,
            bounded_explicit_direct_call_graph_complete=q.frontier_methods==0&&q.unresolved_direct_sites==0&&q.virtual_sites==0&&q.indirect_sites==0&&q.dynamic_operations==0,
            native_terminal_execution_verified=false,implicit_initializers_verified=false,
            full_runtime_call_closure_verified=false,callback_safety_verified=false,original_serialized_asset_import_verified=false,
            production=false,device=false,XAPK=false
        },Options));
        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_GRAPH_BOUNDARY_CENSUS "+JsonSerializer.Serialize(new{
            scope="bounded_original_unresolved_owner_and_implicit_initializer_metadata",
            providers=endpointResolver!.Count,census=b,original_graph_resolution_changed=false,
            implicit_initializer_execution_verified=false,native_terminal_execution_verified=false,callback_safety_verified=false,
            original_serialized_asset_import_verified=false,production=false,device=false,XAPK=false
        },Options));
        GraphBranchReport(b,endpointResolver!);
        NativeSurfaceReport(b,endpointResolver!);
    }
    static void GraphBranchReport(BoundaryCounts b,PinnedResolver r){
        Need(b.InitializerRoots.Count==2&&b.drift.CandidateRoots.Count>0&&b.drift.CandidateRoots.Count<=3);
        var i=GraphScan(b.InitializerRoots,r,GraphLimit);
        var c=GraphScan(b.drift.CandidateRoots,r,GraphLimit);
        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_GRAPH_BRANCH_CENSUS "+JsonSerializer.Serialize(new{
            scope="separate_strict_initializer_and_unbound_candidate_metadata_graphs",
            providers=r.Count,method_limit=GraphLimit,initializer_graph=i,candidate_graph=c,
            version_parts=b.drift.VersionParts,provider_newer=b.drift.ProviderNewer,provider_older=b.drift.ProviderOlder,
            original_graph_resolution_changed=false,candidate_binding_admitted=false,initializer_execution_verified=false,
            native_execution_verified=false,callback_safety_verified=false,production=false,device=false,XAPK=false
        },Options));
    }
    static void NativeSurfaceSelftest(){
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("FixtureNative",new Version(1,0,0,0)),"FixtureNative",ModuleKind.Dll);
        var mod=a.MainModule;var type=new TypeDefinition("UnityEngine","Gradient",TypeAttributes.Public|TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(type);
        var init=new MethodDefinition("Init",MethodAttributes.Private|MethodAttributes.Static,mod.TypeSystem.IntPtr);
        init.ImplAttributes=MethodImplAttributes.InternalCall;type.Methods.Add(init);
        var n=new NativeSurface();n.Observe(init);n.Observe(init);n.Check(2);
        Need(n.distinct_methods==1&&n.distinct_types==1&&n.static_sites==2&&n.nonpublic_sites==2&&n.returns["intptr"]==2&&n.parameter_counts["zero"]==2&&n.owners["gradient"]==2&&n.known_api_families["gradient_init"]==2);
        var other=new MethodDefinition("Other",MethodAttributes.Public,mod.TypeSystem.Void);other.ImplAttributes=MethodImplAttributes.InternalCall;type.Methods.Add(other);
        other.Parameters.Add(new ParameterDefinition(new ByReferenceType(mod.TypeSystem.Int32)));
        n.Observe(other);n.Check(3);
        Need(n.distinct_methods==2&&n.instance_sites==1&&n.public_sites==1&&n.byref_parameter_sites==1&&n.returns["void"]==1&&n.parameter_counts["one"]==1&&n.known_api_families["other"]==1);
        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_NATIVE_SURFACE_CONTROLS_PASS=2");
    }
    static void NativeSurfaceReport(BoundaryCounts b,PinnedResolver r){
        var a=b.drift.CandidateRoots.ToArray();Need(a.Length==1&&r.Owns(a[0].Module));
        bool retOnly=BodyKind(a[0])=="managed_il"&&a[0].Body.Instructions.Count==1&&a[0].Body.Instructions[0].OpCode.Code==Code.Ret&&a[0].Body.ExceptionHandlers.Count==0;
        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_NATIVE_SURFACE_CENSUS "+JsonSerializer.Serialize(new{
            scope="bounded_original_native_internalcall_metadata_surface",providers=r.Count,census=b.Native,
            unbound_candidate_ret_only=retOnly,original_graph_resolution_changed=false,candidate_binding_admitted=false,
            native_execution_verified=false,callback_safety_verified=false,production=false,device=false,XAPK=false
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
        GraphBoundarySelftest();
    }
    static void GraphBoundarySelftest(){
        string dir=Path.Combine(Path.GetTempPath(),"gt-graph-boundary-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        int stage=1;
        try{
            Console.WriteLine("GT_GRAPH_BOUNDARY_FIXTURE_STAGE=1");
            using(var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Fixture",new Version(1,0,0,0)),"Fixture",ModuleKind.Dll)){
                var m=a.MainModule;
                var t=new TypeDefinition("Fixture","T",TypeAttributes.Public|TypeAttributes.Class,m.TypeSystem.Object);m.Types.Add(t);
                var helper=new MethodDefinition("Helper",MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Void);t.Methods.Add(helper);
                helper.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));
                var root=new MethodDefinition("Root",MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Void);t.Methods.Add(root);
                var il=root.Body.GetILProcessor();
                var missing=new AssemblyNameReference("Missing",new Version(1,0,0,0));m.AssemblyReferences.Add(missing);
                var mt=new TypeReference("Other","Missing",m,missing);
                il.Append(Instruction.Create(OpCodes.Call,new MethodReference("Missing",m.TypeSystem.Void,mt)));
                il.Append(Instruction.Create(OpCodes.Ret));
                var init=new MethodDefinition(".cctor",MethodAttributes.Private|MethodAttributes.Static|MethodAttributes.SpecialName|MethodAttributes.RTSpecialName,m.TypeSystem.Void);
                t.Methods.Add(init);
                var ci=init.Body.GetILProcessor();ci.Append(Instruction.Create(OpCodes.Call,helper));ci.Append(Instruction.Create(OpCodes.Ret));
                a.Write(Path.Combine(dir,"Fixture.dll"));
            }
            stage=2;Console.WriteLine("GT_GRAPH_BOUNDARY_FIXTURE_STAGE=2");
            using var r=new PinnedResolver(dir,1);
            var owner=r.Exact(new AssemblyNameReference("Fixture",new Version(1,0,0,0)))?.MainModule.GetType("Fixture.T") ?? throw new InvalidDataException("fixture owner absent");
            Need(owner.Methods.Count==3&&owner.Methods.Count(m=>m.IsConstructor&&m.IsStatic)==1);
            stage=3;Console.WriteLine("GT_GRAPH_BOUNDARY_FIXTURE_STAGE=3");
            var b=new BoundaryCounts();
            var q=GraphScan(new[]{owner.Methods.Single(m=>m.Name=="Root")},r,16,b);
            Console.WriteLine("GT_GRAPH_BOUNDARY_FIXTURE_CENSUS "+JsonSerializer.Serialize(b,Options));
            Need(q.unresolved_direct_sites==1&&b.owner_sites==1&&b.owner_reasons["owner_identity_absent"]==1&&b.owner_forms["named"]==1&&b.owner_member_forms["other"]==1);
            stage=4;Console.WriteLine("GT_GRAPH_BOUNDARY_FIXTURE_STAGE=4");
            Need(b.initializer_types==1&&b.initializer_methods==1&&b.initializer_managed==1&&b.initializer_instructions==2&&b.initializer_calls==1&&b.initializer_exact_direct==1);
            stage=5;Console.WriteLine("GT_GRAPH_BOUNDARY_FIXTURE_STAGE=5");
            var arr=new ArrayType(owner.Module.TypeSystem.Int32,2);
            var arrayCtor=new MethodReference(".ctor",owner.Module.TypeSystem.Void,arr);
            var ba=new BoundaryCounts();ba.ObserveOwner(arrayCtor,r);
            Need(ba.owner_reasons["unsupported_scope"]==1&&ba.owner_forms["array"]==1&&ba.owner_member_forms["ctor"]==1);
            stage=6;Console.WriteLine("GT_GRAPH_BOUNDARY_FIXTURE_STAGE=6");
            var empty=new BoundaryCounts();q=GraphScan(new[]{owner.Methods.Single(m=>m.Name=="Helper")},r,16,empty);
            Need(empty.owner_sites==0&&empty.initializer_types==1);
            Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_GRAPH_BOUNDARY_CONTROLS_PASS=4");
            var drift=new DriftCounts();
            var different=new AssemblyNameReference("Fixture",new Version(2,0,0,0));
            var dtype=new TypeReference("Fixture","T",owner.Module,different);
            var dm=new MethodReference("Helper",owner.Module.TypeSystem.Void,dtype);
            drift.Observe(dm,r);drift.Check(1);
            Need(drift.unique_candidate==1&&drift.version_diff==1&&drift.token_diff==0&&drift.owner_type_present==1&&drift.shape_one==1&&drift.signature_unique==1);
            Need(GraphResolve(dm,r).Method==null);
            Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_GRAPH_DRIFT_CONTROLS_PASS=2");
            Need(b.InitializerRoots.Count==1&&drift.CandidateRoots.Count==1);
            var initGraph=GraphScan(b.InitializerRoots,r,16);
            Need(initGraph.root_methods==1&&initGraph.visited_methods==2&&initGraph.exact_direct_sites==1);
            var candidateGraph=GraphScan(drift.CandidateRoots,r,16);
            Need(candidateGraph.root_methods==1&&candidateGraph.visited_methods==1&&candidateGraph.call_sites==0);
            Need(drift.ProviderOlder==1&&drift.ProviderNewer==0&&drift.VersionParts["major"]==1&&drift.VersionParts["minor"]==0);
            Need(GraphResolve(dm,r).Method==null);
            Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_GRAPH_BRANCH_CONTROLS_PASS=4");
            NativeSurfaceSelftest();

        }catch(Exception e){
            Console.WriteLine("GT_GRAPH_BOUNDARY_FIXTURE_FAILED_STAGE="+stage+" KIND="+e.GetType().Name);
            throw;
        }finally{Directory.Delete(dir,true);}
    }
}
