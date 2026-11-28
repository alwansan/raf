// Bounded IL stack provenance. Union joins describe possible origins, never
// a runtime receiver, inter-method execution order, alias or branch feasibility.
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static partial class Program
{
    const string Unknown="?";
    const string Lookup="lookup:exact_literal";
    const string Construct="new:exact_dx";
    const string ArrayField="field:original_component_array";
    const string GetterId="56aaabafce6963b311a6c2607f0b57677aaeb3d07cf2afff175c8694dacbdc73";
    const string LiteralId="e7764d71980478df9871baac9570fce7c106e89c214307a6312c24a9a8ed9aba";
    const string CtorId="001c28b7b4a6fa75ead39418a2317a90df655414a83b6a524c088e07788fe16c";
    const string CtorCallerId="4e256c0095c4b13195b501b890eb5a55cf59fb97b09a05e6c49d98f92693407d";
    const string DispatchCallerId="8e38ae09d8d734f040606af0380cbc951903f31b9fe15553cc54fe04e84bf15e";
    const string BaseDispatchId="f153af25a9940e5452d073f228447cc1935f1011776e3043d12fedb62efc9021";
    static string[] Atoms(string s)=>s.Split('|',StringSplitOptions.RemoveEmptyEntries);
    static string Union(string a,string b)
    {
        var v=Atoms(a).Concat(Atoms(b)).Distinct().OrderBy(x=>x,StringComparer.Ordinal).ToArray();
        return v.Length>32?Unknown:string.Join("|",v);
    }
    static string Transform(string s,Func<string,string> f)=>Atoms(s).Select(f).Aggregate((a,b)=>Union(a,b));
    sealed class Frame
    {
        public List<string> Stack=new();
        public string[] Locals;
        public Frame(int n){Locals=Enumerable.Repeat(Unknown,n).ToArray();}
        public Frame Clone()=>new(Locals.Length){Stack=new(Stack),Locals=(string[])Locals.Clone()};
        public string Pop(){Need(Stack.Count>0,"stack_underflow");string v=Stack[^1];Stack.RemoveAt(Stack.Count-1);return v;}
        public void Push(string s)=>Stack.Add(s);
        public bool Merge(Frame b)
        {
            Need(Stack.Count==b.Stack.Count&&Locals.Length==b.Locals.Length,"stack_join_shape");
            bool changed=false;
            for(int i=0;i<Stack.Count;i++){string v=Union(Stack[i],b.Stack[i]);changed|=v!=Stack[i];Stack[i]=v;}
            for(int i=0;i<Locals.Length;i++){string v=Union(Locals[i],b.Locals[i]);changed|=v!=Locals[i];Locals[i]=v;}
            return changed;
        }
    }
    sealed record Edge(string method_sha256,int il_offset,string destination,string origin);
    sealed record CallFlow(string method_sha256,int il_offset,string target_sha256,string receiver,string[] arguments,string result);
    sealed class Flow
    {
        public List<Edge> Edges=new();
        public List<CallFlow> Calls=new();
        public HashSet<string> Skipped=new();
        public int Analyzed,InstructionCount;
    }
    static int Local(Instruction i)=>i.OpCode.Code switch{
        Code.Ldloc_0 or Code.Stloc_0=>0,Code.Ldloc_1 or Code.Stloc_1=>1,
        Code.Ldloc_2 or Code.Stloc_2=>2,Code.Ldloc_3 or Code.Stloc_3=>3,
        _=>i.Operand is VariableDefinition v?v.Index:-1};
    static int Arg(Instruction i,MethodDefinition m)=>i.OpCode.Code switch{
        Code.Ldarg_0=>0,Code.Ldarg_1=>1,Code.Ldarg_2=>2,Code.Ldarg_3=>3,
        _=>i.Operand is ParameterDefinition p?p.Index+(m.HasThis?1:0):-1};
    static string FieldKey(FieldReference f)=>Hash(f.Name)==FieldHash&&Hash(f.DeclaringType.FullName)==ComponentHash&&f.FieldType.FullName=="UnityEngine.ComputeShader[]"
        ?ArrayField:"field:"+Hash(f.FullName);
    static string CallKey(MethodReference m)=>"call:"+Hash(m.FullName);
    static string RefSlot(MethodReference m,int parameter)=>"byref:"+Hash(m.FullName)+":"+parameter;
    static string Address(string storage)=>"address:"+storage;
    static string ReadAddress(string address)=>Transform(address,a=>a.StartsWith("address:field:")||a.StartsWith("address:static:")?a[8..]:Unknown);
    static void RecordAddressStore(string address,string value,Action<string,string> emit)
    {
        foreach(var atom in Atoms(address))
            if(atom.StartsWith("address:field:")||atom.StartsWith("address:static:")||atom.StartsWith("address:byref:"))
                emit(atom[8..],value);
    }
    static bool DirectBody(Instruction i,MethodDefinition target)=>i.OpCode.Code==Code.Call||
        !target.IsVirtual||target.IsFinal||target.DeclaringType.IsSealed;
    static int StackCount(StackBehaviour behavior)
    {
        string s=behavior.ToString();
        if(s=="Pop0"||s=="Push0")return 0;
        Need(s!="Varpop"&&s!="Varpush"&&s!="PopAll"&&(s.StartsWith("Pop")||s.StartsWith("Push")),"unsupported_stack_behavior");
        return s.Split('_').Length;
    }
    static bool InScope(FieldReference f,TypeDefinition t,Dictionary<string,TypeDefinition> types)
    {
        for(int i=0;i<8;i++){
            if(f.DeclaringType.FullName==t.FullName)return true;
            if(t.BaseType==null||!types.TryGetValue(t.BaseType.GetElementType().FullName,out var parent))break;
            t=parent;
        }
        return false;
    }
    static void Step(MethodDefinition m,Instruction i,Frame s,Dictionary<string,TypeDefinition> types,Flow? outp)
    {
        string id=Id(m);var op=i.OpCode.Code;
        void EdgeTo(string to,string origin)=>outp?.Edges.Add(new(id,i.Offset,to,origin));
        switch(op)
        {
            case Code.Nop: case Code.Break: return;
            case Code.Ldarg:case Code.Ldarg_S:case Code.Ldarg_0:case Code.Ldarg_1:case Code.Ldarg_2:case Code.Ldarg_3:
                int arg=Arg(i,m);Need(arg>=0,"arg_index");
                int param=arg-(m.HasThis?1:0);
                s.Push(m.HasThis&&arg==0?"this":param>=0&&param<m.Parameters.Count&&m.Parameters[param].ParameterType.IsByReference
                    ?Address(RefSlot(m,param)):"arg:"+arg);return;
            case Code.Ldloc:case Code.Ldloc_S:case Code.Ldloc_0:case Code.Ldloc_1:case Code.Ldloc_2:case Code.Ldloc_3:
                s.Push(s.Locals[Local(i)]);return;
            case Code.Stloc:case Code.Stloc_S:case Code.Stloc_0:case Code.Stloc_1:case Code.Stloc_2:case Code.Stloc_3:
                s.Locals[Local(i)]=s.Pop();return;
            case Code.Starg:case Code.Starg_S:case Code.Ldarga:case Code.Ldarga_S:
                throw new InvalidDataException("argument_mutation_unmodeled");
            case Code.Ldloca:case Code.Ldloca_S:
                s.Push("localaddr:"+Local(i));return;
            case Code.Ldstr:s.Push("literal:"+Hash((string)i.Operand));return;
            case Code.Ldnull:s.Push("null");return;
            case Code.Dup:var dup=s.Pop();s.Push(dup);s.Push(dup);return;
            case Code.Pop:s.Pop();return;
            case Code.Ldfld:
                var receiver=s.Pop();var f=(FieldReference)i.Operand;
                s.Push(receiver=="this"&&InScope(f,m.DeclaringType,types)?FieldKey(f):Unknown);return;
            case Code.Ldsfld:s.Push("static:"+Hash(((FieldReference)i.Operand).FullName));return;
            case Code.Stfld:
                var value=s.Pop();var recv=s.Pop();var sf=(FieldReference)i.Operand;
                if(recv=="this"&&InScope(sf,m.DeclaringType,types))EdgeTo(FieldKey(sf),value);
                return;
            case Code.Stsfld:
                EdgeTo("static:"+Hash(((FieldReference)i.Operand).FullName),s.Pop());return;
            case Code.Ldflda:
                var addressReceiver=s.Pop();var af=(FieldReference)i.Operand;
                s.Push(addressReceiver=="this"&&InScope(af,m.DeclaringType,types)?Address(FieldKey(af)):Unknown);return;
            case Code.Ldsflda:s.Push(Address("static:"+Hash(((FieldReference)i.Operand).FullName)));return;
            case Code.Ldind_Ref:case Code.Ldobj:
                s.Push(ReadAddress(s.Pop()));return;
            case Code.Stind_Ref:case Code.Stobj:
                var indirectValue=s.Pop();var indirectAddress=s.Pop();
                RecordAddressStore(indirectAddress,indirectValue,EdgeTo);return;
            case Code.Newarr:s.Pop();s.Push("array:"+id+":"+i.Offset);return;
            case Code.Ldelem_Ref:case Code.Ldelem_Any:
                s.Pop();var arr=s.Pop();
                s.Push(Transform(arr,x=>x.StartsWith("field:")||x.StartsWith("array:")||x.StartsWith("static:")?"element:"+x:Unknown));return;
            case Code.Stelem_Ref:case Code.Stelem_Any:
                var item=s.Pop();s.Pop();var array=s.Pop();
                foreach(var a in Atoms(array).Where(x=>x.StartsWith("field:")||x.StartsWith("array:")||x.StartsWith("static:")))EdgeTo("element:"+a,item);
                return;
            case Code.Castclass:return;
            case Code.Isinst:var cast=s.Pop();s.Push(Union(cast,"null"));return;
            case Code.Leave:case Code.Leave_S:s.Stack.Clear();return;
            case Code.Ret:
                if(m.ReturnType.FullName!="System.Void")EdgeTo(CallKey(m),s.Pop());
                Need(s.Stack.Count==0,"return_stack");return;
            case Code.Call:case Code.Callvirt:case Code.Newobj:
                var target=(MethodReference)i.Operand;
                var args=new string[target.Parameters.Count];
                for(int a=args.Length-1;a>=0;a--)args[a]=s.Pop();
                var targetId=Hash(target.FullName);
                string obj=op!=Code.Newobj&&target.HasThis?s.Pop():"none";
                string result="none";
                if(op==Code.Newobj)result=targetId==CtorId?Construct:"new:"+targetId;
                else if(target.ReturnType.FullName!="System.Void"){
                    if(targetId==GetterId&&args.Contains("literal:"+AssetHash))result=Lookup;
                    else if(ResolveLocal(target,types) is not null&&(obj=="this"||obj=="none"))result=CallKey(target);
                    else result=Unknown;
                }
                if(result!="none")s.Push(result);
                // Join callee writes to exact byref slots with the caller's
                // tracked same-this field address. No inference for opaque
                // receivers, virtual overrides or non-address arguments.
                var def=ResolveLocal(target,types);
                if(def is not null&&DirectBody(i,def)&&(obj=="this"||obj=="none"))
                    for(int a=0;a<args.Length;a++)
                        if(def.Parameters[a].ParameterType.IsByReference)
                            RecordAddressStore(args[a],RefSlot(def,a),EdgeTo);
                // Unknown by-reference side effects must not preserve local values.
                foreach(var a in args.Append(obj).SelectMany(Atoms))
                    if(a.StartsWith("localaddr:")&&int.TryParse(a[10..],out int index)&&index>=0&&index<s.Locals.Length)s.Locals[index]=Unknown;
                if(targetId==GetterId||targetId==CtorId||targetId==BaseDispatchId||
                   (def is not null&&(target.ReturnType.FullName!="System.Void"||target.Parameters.Any(p=>p.ParameterType.IsByReference)||Id(def)==CtorCallerId)))
                    outp?.Calls.Add(new(id,i.Offset,targetId,obj,args,result));
                return;
            case Code.Calli:case Code.Jmp:throw new InvalidDataException("unsupported_indirect_call");
        }
        // For other IL, preserve stack shape but not value provenance.
        int pop=StackCount(i.OpCode.StackBehaviourPop),push=StackCount(i.OpCode.StackBehaviourPush);
        for(int a=0;a<pop;a++)s.Pop();
        for(int a=0;a<push;a++)s.Push(Unknown);
    }
    static IEnumerable<Instruction> Successors(Instruction i)
    {
        if(i.OpCode.FlowControl is FlowControl.Return or FlowControl.Throw)yield break;
        if(i.OpCode.FlowControl==FlowControl.Branch){
            if(i.Operand is Instruction t)yield return t;yield break;
        }
        if(i.OpCode.FlowControl==FlowControl.Cond_Branch){
            if(i.Operand is Instruction t)yield return t;
            if(i.Operand is Instruction[] ts)foreach(var x in ts)yield return x;
        }
        if(i.Next!=null)yield return i.Next;
    }
    static void Analyze(MethodDefinition m,Dictionary<string,TypeDefinition> types,Flow dest)
    {
        if(!m.HasBody||m.Body.Instructions.Count==0)return;
        if(m.Body.HasExceptionHandlers||m.Body.Instructions.Count>6000){dest.Skipped.Add(Id(m));return;}
        try{
            var first=m.Body.Instructions[0];
            var states=new Dictionary<Instruction,Frame>{{first,new(m.Body.Variables.Count)}};
            var queue=new Queue<Instruction>();queue.Enqueue(first);
            int steps=0;
            while(queue.Count>0){
                Need(++steps<=60000,"iteration_bound");
                var i=queue.Dequeue();var s=states[i].Clone();Step(m,i,s,types,null);
                Need(s.Stack.Count<=128,"stack_bound");
                foreach(var next in Successors(i)){
                    if(!states.TryGetValue(next,out var old)){states[next]=s.Clone();queue.Enqueue(next);}
                    else if(old.Merge(s))queue.Enqueue(next);
                }
            }
            var local=new Flow();
            foreach(var pair in states.OrderBy(x=>x.Key.Offset))Step(m,pair.Key,pair.Value.Clone(),types,local);
            dest.Edges.AddRange(local.Edges);dest.Calls.AddRange(local.Calls);
            dest.Analyzed++;dest.InstructionCount+=states.Count;
        }catch(InvalidDataException){dest.Skipped.Add(Id(m));}
    }
    static Dictionary<string,string[]> Graph(IEnumerable<Edge> edges)=>edges.GroupBy(x=>x.destination)
        .ToDictionary(x=>x.Key,x=>x.SelectMany(y=>Atoms(y.origin)).Distinct().OrderBy(y=>y,StringComparer.Ordinal).ToArray());
    static string[] OriginPath(string value,string target,Dictionary<string,string[]> graph)
    {
        var q=new Queue<string[]>();var seen=new HashSet<string>();
        foreach(var atom in Atoms(value))q.Enqueue(new[]{atom});
        while(q.Count>0){
            var p=q.Dequeue();string last=p[^1];
            if(last==target)return p;
            if(p.Length>=9||!seen.Add(last)||seen.Count>300)continue;
            var next=graph.GetValueOrDefault(last,Array.Empty<string>());
            // A read of an element of a field array can also be connected to
            // element stores on arrays whose references may be assigned to it.
            if(last.StartsWith("element:")){
                string parent=last[8..];
                next=next.Concat(graph.GetValueOrDefault(parent,Array.Empty<string>())
                    .Where(x=>x.StartsWith("array:")||x.StartsWith("field:")||x.StartsWith("static:"))
                    .Select(x=>"element:"+x)).Distinct().ToArray();
            }
            foreach(var x in next)q.Enqueue(p.Append(x).ToArray());
        }
        return Array.Empty<string>();
    }
    static int FlowSelfTest()
    {
        var graph=Graph(new[]{
            new Edge("a",1,"field:a",Lookup),new Edge("b",2,"call:factory",Construct),
            new Edge("c",3,"field:b","call:factory"),new Edge("d",4,"element:array:x",Construct),
            new Edge("e",5,"field:arr","array:x")});
        Need(OriginPath("field:a",Lookup,graph).SequenceEqual(new[]{"field:a",Lookup}),"test_lookup");
        Need(OriginPath("field:b",Construct,graph).Length==3,"test_factory");
        Need(OriginPath("field:wrong",Lookup,graph).Length==0,"test_wrong_field");
        Need(OriginPath("element:field:arr",Construct,graph).Length==3,"test_array");
        var a=new Frame(1);a.Push("this");var b=a.Clone();b.Stack[0]="null";
        Need(a.Merge(b)&&Atoms(a.Stack[0]).Contains("this")&&Atoms(a.Stack[0]).Contains("null"),"test_join");
        using var mod=ModuleDefinition.CreateModule("GTFlowSynthetic",ModuleKind.Dll);
        var type=new TypeDefinition("GT","Fixture",Mono.Cecil.TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(type);
        var field=new FieldDefinition("Value",Mono.Cecil.FieldAttributes.Public,mod.TypeSystem.String);type.Fields.Add(field);
        var method=new MethodDefinition("Store",Mono.Cecil.MethodAttributes.Public,mod.TypeSystem.Void);type.Methods.Add(method);
        method.Body.Instructions.Add(Instruction.Create(OpCodes.Ldarg_0));
        method.Body.Instructions.Add(Instruction.Create(OpCodes.Ldstr,"fixture"));
        method.Body.Instructions.Add(Instruction.Create(OpCodes.Stfld,field));
        method.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        var f=new Flow();Analyze(method,mod.Types.ToDictionary(x=>x.FullName),f);
        Need(f.Analyzed==1&&f.Edges.Count==1&&f.Edges[0].destination==FieldKey(field)&&f.Edges[0].origin=="literal:"+Hash("fixture"),"test_stack_store");
        // Exact byref fixture: a static helper writes a constructed marker
        // through a reference to one instance field, not another field.
        var other=new FieldDefinition("Other",Mono.Cecil.FieldAttributes.Public,mod.TypeSystem.String);type.Fields.Add(other);
        var assign=new MethodDefinition("Assign",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.Static,mod.TypeSystem.Void);type.Methods.Add(assign);
        assign.Parameters.Add(new ParameterDefinition(new ByReferenceType(mod.TypeSystem.String)));
        assign.Body.Instructions.Add(Instruction.Create(OpCodes.Ldarg_0));
        assign.Body.Instructions.Add(Instruction.Create(OpCodes.Ldstr,"ref-fixture"));
        assign.Body.Instructions.Add(Instruction.Create(OpCodes.Stind_Ref));
        assign.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        var forward=new MethodDefinition("Forward",Mono.Cecil.MethodAttributes.Public,mod.TypeSystem.Void);type.Methods.Add(forward);
        forward.Body.Instructions.Add(Instruction.Create(OpCodes.Ldarg_0));
        forward.Body.Instructions.Add(Instruction.Create(OpCodes.Ldflda,field));
        forward.Body.Instructions.Add(Instruction.Create(OpCodes.Call,assign));
        forward.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        var refs=new Flow();var types=mod.Types.ToDictionary(x=>x.FullName);
        Analyze(assign,types,refs);Analyze(forward,types,refs);
        var refgraph=Graph(refs.Edges);var origin="literal:"+Hash("ref-fixture");
        Need(refs.Analyzed==2&&OriginPath(FieldKey(field),origin,refgraph).SequenceEqual(new[]{FieldKey(field),RefSlot(assign,0),origin}),"test_indirect_exact");
        Need(OriginPath(FieldKey(other),origin,refgraph).Length==0,"test_indirect_wrong_field");
        Need(ReadAddress(Address(FieldKey(field)))==FieldKey(field),"test_indirect_read");
        Need(ReadAddress("opaque")==Unknown,"test_indirect_unknown_read");
        Console.WriteLine("GT_FFT_CALLER_FLOW_SELFTEST 10/10");return 0;
    }
    static int FlowScan(string path,string output,string run)
    {
        Need(new FileInfo(path).Length==3211776&&FileHash(path)==AssemblySha,"assembly_pin");
        using var asm=AssemblyDefinition.ReadAssembly(path,new ReaderParameters{ReadSymbols=false});
        var all=asm.MainModule.Types.SelectMany(All).ToArray();var types=all.ToDictionary(x=>x.FullName);
        var component=all.Single(t=>Hash(t.Namespace+"."+t.Name)==ComponentHash);
        Need(component.Fields.Count(f=>Hash(f.Name)==FieldHash&&f.FieldType.FullName=="UnityEngine.ComputeShader[]")==1,"field_pin");
        var waves=all.Single(t=>t.Name=="WavesRendererFFT");
        var getter=component.Methods.Single(m=>Id(m)==GetterId);
        var methods=All(waves).SelectMany(x=>x.Methods).Where(m=>m.HasBody).Append(getter).ToArray();
        Need(methods.Length<200,"method_population");
        var f=new Flow();foreach(var m in methods)Analyze(m,types,f);
        var graph=Graph(f.Edges);
        var returns=f.Edges.Where(e=>e.method_sha256==GetterId&&e.destination==CallKey(getter)).ToArray();
        var lookup=f.Calls.Where(c=>c.method_sha256==LiteralId&&c.target_sha256==GetterId&&c.result==Lookup).ToArray();
        var ctor=f.Calls.Where(c=>c.method_sha256==CtorCallerId&&c.target_sha256==CtorId).ToArray();
        var dispatch=f.Calls.Where(c=>c.method_sha256==DispatchCallerId&&c.target_sha256==BaseDispatchId).ToArray();
        var getterPaths=returns.Select(e=>OriginPath(e.origin,"element:"+ArrayField,graph)).ToArray();
        var ctorPaths=ctor.Select(c=>OriginPath(c.arguments[0],Lookup,graph)).ToArray();
        var dispatchPaths=dispatch.Select(c=>OriginPath(c.receiver,Construct,graph)).ToArray();
        bool core=!new[]{GetterId,LiteralId,CtorCallerId,DispatchCallerId}.Any(x=>f.Skipped.Contains(x));
        bool getterOk=getterPaths.Any(x=>x.Length>0);
        bool argumentOk=ctor.Length==1&&ctorPaths[0].Length>0;
        bool receiverOk=dispatch.Length==3&&dispatchPaths.All(x=>x.Length>0);
        bool complete=core&&getterOk&&lookup.Length==1&&argumentOk&&receiverOk;
        var receiverKeys=dispatch.SelectMany(c=>Atoms(c.receiver)).ToHashSet();
        var fieldWriters=f.Edges.Where(e=>receiverKeys.Contains(e.destination)).ToArray();
        var ctorRelated=f.Edges.Where(e=>Atoms(e.origin).Contains(Construct)||e.method_sha256==CtorCallerId).ToArray();
        var factoryCalls=f.Calls.Where(c=>c.target_sha256==CtorCallerId).ToArray();
        var ctorCaller=methods.Single(m=>Id(m)==CtorCallerId);
        var refWrites=f.Edges.Where(e=>e.destination.StartsWith("byref:")||Atoms(e.origin).Any(x=>x.StartsWith("byref:"))).ToArray();
        var safe=new{
            status=complete?"OBSERVED_ORIGINAL_FFT_POSSIBLE_STACK_LINEAGE":"INCONCLUSIVE_STACK_LINEAGE",
            run_id=run,assembly_sha256=AssemblySha,component_field_sha256=FieldHash,
            analyzed_methods=f.Analyzed,reachable_instructions=f.InstructionCount,skipped_method_sha256=f.Skipped.OrderBy(x=>x).ToArray(),
            critical_methods_analyzed=core,component_array_element_return_possible=getterOk,exact_asset_literal_lookup_count=lookup.Length,
            constructor_argument_possible_lineage=argumentOk,all_three_virtual_receiver_possible_lineage=receiverOk,
            getter_returns=returns,getter_origin_paths=getterPaths,lookup_calls=lookup,constructor_calls=ctor,constructor_origin_paths=ctorPaths,
            virtual_calls=dispatch,virtual_receiver_origin_paths=dispatchPaths,
            receiver_field_writes=fieldWriters,constructor_related_edges=ctorRelated,
            factory_caller_sites=factoryCalls,byref_edges=refWrites,
            constructor_factory_parameter_kinds=ctorCaller.Parameters.Select(p=>p.ParameterType.IsByReference?"byref":p.ParameterType.IsValueType?"value":"reference").ToArray(),
            constructor_factory_return_kind=ctorCaller.ReturnType.FullName=="System.Void"?"void":ctorCaller.ReturnType.IsValueType?"value":"reference",
            storage_and_return_edges=f.Edges.Where(e=>e.origin!=Unknown).Take(600).ToArray(),
            all_edges=f.Edges.Count,reported_edges_limit=600,
            branch_feasibility_verified=false,inter_method_execution_order_verified=false,instance_alias_verified=false,
            receiver_runtime_type_verified=false,asset_argument_runtime_dataflow_verified=false,original_water_caller_executed=false,
            unity_compiled_half_storage_verified=false,original_managed_half_dispatch_verified=false,
            all_four_format_runtime_selection_verified=false,water_rendering_verified=false,android_device=false,production=false,XAPK=false
        };
        string json=JsonSerializer.Serialize(safe);Need(json.Length<=180000,"receipt_extent");
        Need(!File.Exists(output),"output_exists");File.WriteAllText(output,json+"\n");
        // Keep the log compact; the artifact contains all bounded edges.
        Console.WriteLine("GT_FFT_CALLER_FLOW "+JsonSerializer.Serialize(new{
            safe.status,safe.run_id,safe.assembly_sha256,safe.analyzed_methods,safe.reachable_instructions,safe.skipped_method_sha256,
            safe.critical_methods_analyzed,safe.component_array_element_return_possible,safe.exact_asset_literal_lookup_count,
            safe.constructor_argument_possible_lineage,safe.all_three_virtual_receiver_possible_lineage,
            safe.getter_returns,safe.getter_origin_paths,safe.lookup_calls,safe.constructor_calls,safe.constructor_origin_paths,
            safe.virtual_calls,safe.virtual_receiver_origin_paths,safe.all_edges,
            safe.receiver_field_writes,safe.constructor_related_edges,safe.factory_caller_sites,safe.byref_edges,
            safe.constructor_factory_parameter_kinds,safe.constructor_factory_return_kind,
            safe.branch_feasibility_verified,safe.inter_method_execution_order_verified,safe.instance_alias_verified,
            safe.receiver_runtime_type_verified,safe.asset_argument_runtime_dataflow_verified,safe.original_water_caller_executed,
            safe.water_rendering_verified,safe.android_device,safe.production,safe.XAPK}));
        return complete?0:2;
    }
}
