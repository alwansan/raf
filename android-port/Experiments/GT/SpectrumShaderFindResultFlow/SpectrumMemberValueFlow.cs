// Bounded private IL operand origin and syntactic reachability, not runtime values.
using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Text.Json.Serialization;

internal static class SpectrumMemberValueFlow
{
    private sealed record Node(string Kind,string Operation,object? Identity,Node[] Children,bool ExactDispatch=false);
    private sealed record V(string Origin,string Type,int Dependencies,string[] Inputs,Node? Trace=null,Node[]? Lanes=null);
    internal sealed record ShapeNode(int Depth,string Kind,string Operation,int DeclarationGroup,int Arity);
    internal sealed record LaneShape(int Lane,string Status,ShapeNode[] Nodes);
    private static Node Leaf(string kind,string operation="none",object? identity=null)=>new(kind,operation,identity,Array.Empty<Node>());
    private static Node Tree(V v)=>v.Trace??Leaf("unknown");
    private static Node Branch(string kind,string operation,object? id,IEnumerable<V> children,bool exact=false){
        var a=children.Take(9).Select(Tree).ToArray();
        return a.Length>8?Leaf("unknown"):new(kind,operation,id,a,exact);
    }
    private static FieldDefinition? OwnField(FieldReference f,ModuleDefinition m){
        if(f.DeclaringType.Scope is not ModuleDefinition mod||mod!=m)return null;
        try{var d=f.Resolve();return d?.Module==m?d:null;}
        catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    internal static MethodDefinition? OwnMethod(MethodReference c,ModuleDefinition m){
        if(c.DeclaringType.Scope is not ModuleDefinition mod||mod!=m)return null;
        try{var d=c.Resolve();return d?.Module==m?d:null;}
        catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    private static string FieldOperation(FieldReference f,AssemblyDefinition core){
        if(!Core(f.DeclaringType,core)||f.FieldType.MetadataType!=MetadataType.Single||
           !Vector(Type(f.DeclaringType,core)))return "none";
        var d=core.MainModule.GetType(f.DeclaringType.FullName);
        if(d==null||d.Fields.Count(x=>x.IsPublic&&!x.IsStatic&&x.Name==f.Name&&x.FieldType.MetadataType==MetadataType.Single)!=1)return "none";
        return f.Name switch {"x"=>"component_x","y"=>"component_y","z"=>"component_z","w"=>"component_w",_=>"none"};
    }
    private static string CallOperation(MethodReference c,AssemblyDefinition core){
        if(c.DeclaringType.FullName!="UnityEngine.Mathf"||c.HasThis||c.ReturnType.MetadataType!=MetadataType.Single||
           c.Parameters.Count is <1 or >3||c.Parameters.Any(p=>p.ParameterType.MetadataType!=MetadataType.Single)||
           !SpectrumMemberProducer.ExactApi(c,core))return "none";
        return c.Name switch {
            "Sin"=>"sin","Cos"=>"cos","Tan"=>"tan","Asin"=>"asin","Acos"=>"acos","Atan"=>"atan","Atan2"=>"atan2",
            "Sqrt"=>"sqrt","Pow"=>"pow","Exp"=>"exp","Log"=>"log","Abs"=>"abs","Min"=>"min","Max"=>"max",
            "Clamp"=>"clamp","Clamp01"=>"clamp01","Lerp"=>"lerp","Floor"=>"floor","Ceil"=>"ceil","Round"=>"round",_=>"none"};
    }
    private static LaneShape[] Shapes(V v)=>v.Lanes!=null&&v.Lanes.Length==4?ShapeRows(v.Lanes):Array.Empty<LaneShape>();
    private static LaneShape[] ShapeRows(Node[] lanes){
        var groups=new Dictionary<object,int>();
        var result=new List<LaneShape>();
        for(int lane=0;lane<lanes.Length;lane++){
            var nodes=new List<ShapeNode>();bool truncated=false;
            void Visit(Node n,int depth){
                if(depth>12||nodes.Count>=64){truncated=true;return;}
                int group=0;
                if(n.Identity!=null&&!groups.TryGetValue(n.Identity,out group)){group=groups.Count+1;groups.Add(n.Identity,group);}
                nodes.Add(new(depth,n.Kind,n.Operation,group,n.Children.Length));
                foreach(var child in n.Children)Visit(child,depth+1);
            }
            Visit(lanes[lane],0);
            result.Add(new(lane,truncated?"bounded_truncated":nodes.Any(n=>n.Kind=="unknown")?"partial_unknown":"observed_shape",
                truncated?Array.Empty<ShapeNode>():nodes.ToArray()));
        }
        return result.ToArray();
    }
    private const int Literal=1,Argument=2,Field=4,Call=8,Arithmetic=16,UnknownBit=32;
    private static readonly V Unknown=new("unknown","unknown",UnknownBit,Array.Empty<string>());
    private static V Val(string origin,string type,int deps,Node? trace=null)=>new(origin,type,deps,Array.Empty<string>(),trace);
    internal sealed record RelationRow(string Pass,string Relation,bool BlitCanReachSetter);
    internal sealed record Report(
        [property:JsonPropertyName("value_status")] string ValueStatus,
        [property:JsonPropertyName("value_origin")] string ValueOrigin,
        [property:JsonPropertyName("value_type")] string ValueType,
        [property:JsonPropertyName("constructor_input_origins")] string[] ConstructorInputOrigins,
        [property:JsonPropertyName("dependency_kinds")] string[] DependencyKinds,
        [property:JsonPropertyName("constructor_lane_shapes")] LaneShape[] ConstructorLaneShapes,
        [property:JsonPropertyName("blit_relations")] RelationRow[] BlitRelations,
        [property:JsonPropertyName("original_runtime_execution_order_verified")] bool OriginalRuntimeExecutionOrderVerified,
        [property:JsonPropertyName("original_value_numeric_verified")] bool OriginalValueNumericVerified);
    private static bool Core(TypeReference t,AssemblyDefinition core)=>t.Scope is AssemblyNameReference a?
        a.FullName==core.Name.FullName:t.Scope is ModuleDefinition m&&m.Assembly==core;
    private static string Type(TypeReference t,AssemblyDefinition core) {
        if(t.MetadataType is MetadataType.Single or MetadataType.Double or MetadataType.Int32 or MetadataType.UInt32
            or MetadataType.Boolean or MetadataType.Int64 or MetadataType.UInt64)return "scalar";
        return Core(t,core)?t.FullName switch {
            "UnityEngine.Vector2"=>"vector2","UnityEngine.Vector3"=>"vector3","UnityEngine.Vector4"=>"vector4",_=>"other"}:"other";
    }
    private static bool Vector(string t)=>t is "vector2" or "vector3" or "vector4";
    private static int Count(StackBehaviour b,string zero){
        string n=b.ToString();if(n==zero)return 0;if(n is "Varpop" or "Varpush" or "PopAll")return -1;
        int k=n.Split('_',StringSplitOptions.RemoveEmptyEntries).Length;return k<=3?k:-1;
    }
    private static V[] Take(List<V> s,int n){
        if(n<0||n>64)throw new InvalidOperationException("member_value_stack_budget");
        if(s.Count<n)s.InsertRange(0,Enumerable.Repeat(Unknown,n-s.Count));
        var a=s.GetRange(s.Count-n,n).ToArray();s.RemoveRange(s.Count-n,n);return a;
    }
    private static int Local(Instruction i)=>i.OpCode.Code switch {
        Code.Ldloc_0 or Code.Stloc_0=>0,Code.Ldloc_1 or Code.Stloc_1=>1,Code.Ldloc_2 or Code.Stloc_2=>2,Code.Ldloc_3 or Code.Stloc_3=>3,
        Code.Ldloc or Code.Ldloc_S or Code.Stloc or Code.Stloc_S or Code.Ldloca or Code.Ldloca_S when i.Operand is VariableDefinition v=>v.Index,_=>-1};
    private static int Arg(MethodDefinition m,Instruction i)=>i.OpCode.Code switch {
        Code.Ldarg_0=>0,Code.Ldarg_1=>1,Code.Ldarg_2=>2,Code.Ldarg_3=>3,
        Code.Ldarg or Code.Ldarg_S when i.Operand is ParameterDefinition p=>p.Index+(m.HasThis?1:0),_=>-1};
    private static bool Load(Instruction i)=>i.OpCode.Code is Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloc or Code.Ldloc_S;
    private static bool Store(Instruction i)=>i.OpCode.Code is Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3 or Code.Stloc or Code.Stloc_S;
    private static double? Lit(Instruction i)=>i.OpCode.Code switch {
        Code.Ldc_I4_M1=>-1,Code.Ldc_I4_0=>0,Code.Ldc_I4_1=>1,Code.Ldc_I4_2=>2,Code.Ldc_I4_3=>3,
        Code.Ldc_I4_4=>4,Code.Ldc_I4_5=>5,Code.Ldc_I4_6=>6,Code.Ldc_I4_7=>7,Code.Ldc_I4_8=>8,
        Code.Ldc_I4 when i.Operand is int n=>n,Code.Ldc_I4_S when i.Operand is sbyte n=>n,
        Code.Ldc_I8 when i.Operand is long n=>n,Code.Ldc_R4 when i.Operand is float n=>n,Code.Ldc_R8 when i.Operand is double n=>n,_=>null};
    private static int Dependencies(IEnumerable<V> a)=>a.Aggregate(0,(bits,v)=>bits|v.Dependencies);
    private static (string Status,V Value) Operand(MethodDefinition m,int index,int block,AssemblyDefinition core,bool isReturn=false){
        var il=m.Body.Instructions;
        if(block<0||index<=block||index>=il.Count||index-block>1024)return ("unsupported_block",Unknown);
        if(isReturn){
            if(il[index].OpCode.Code!=Code.Ret||Type(m.ReturnType,core)!="scalar")return ("unsupported_block",Unknown);
        }else if(il[index].Operand is not MethodReference setter||setter.Name!="SetVector"||!setter.HasThis||
           setter.Parameters.Count!=2||Type(setter.Parameters[1].ParameterType,core)!="vector4"||
           !SpectrumMemberProducer.ExactApi(setter,core))return ("unsupported_block",Unknown);
        var s=new List<V>();var locals=new Dictionary<int,V>();
        // Address-taken locals are conservatively unknown throughout this block.
        var addressed=il.Skip(block).Take(index-block).Where(x=>x.OpCode.Code is Code.Ldloca or Code.Ldloca_S).Select(Local).ToHashSet();
        bool mutableArgs=il.Any(x=>x.OpCode.Code is Code.Starg or Code.Starg_S or Code.Ldarga or Code.Ldarga_S);
        for(int j=block;j<index;j++){
            var i=il[j];var op=i.OpCode.Code;
            if(i.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw)
                return ("unsupported_block",Unknown);
            if(op==Code.Nop)continue;
            if(Lit(i) is double n){
                string k=!double.IsFinite(n)?"literal_nonfinite":n==0?"literal_zero":n>0?"literal_positive":"literal_negative";
                string signUnit=n==1?"positive_unit":n==-1?"negative_unit":"none";
                s.Add(Val(k,"scalar",Literal,Leaf(k,signUnit)));continue;}
            if(op==Code.Ldnull){s.Add(Val("null","other",Literal,Leaf("null")));continue;}
            int arg=Arg(m,i);
            if(arg>=0){int k=arg-(m.HasThis?1:0);
                s.Add(!mutableArgs&&k>=0&&k<m.Parameters.Count?Val("argument",Type(m.Parameters[k].ParameterType,core),Argument,Leaf("argument","none",m.Parameters[k])):
                    m.HasThis&&arg==0?Val("unknown","other",UnknownBit,Leaf("receiver","this")):Unknown);continue;}
            if(Load(i)){s.Add(locals.GetValueOrDefault(Local(i),Unknown));continue;}
            if(Store(i)){int k=Local(i);var v=Take(s,1)[0];locals[k]=addressed.Contains(k)?Unknown:v;continue;}
            if(op is Code.Ldloca or Code.Ldloca_S){locals.Remove(Local(i));s.Add(Val("local_address","other",UnknownBit,Leaf("local_address")));continue;}
            if(op==Code.Dup){var v=Take(s,1)[0];s.Add(v);s.Add(v);continue;}
            if(op is Code.Ldfld or Code.Ldsfld or Code.Ldflda or Code.Ldsflda){
                var receiver=op is Code.Ldfld or Code.Ldflda?Take(s,1):Array.Empty<V>();
                bool address=op is Code.Ldflda or Code.Ldsflda;
                s.Add(i.Operand is FieldReference f?Val("field",address?"other":Type(f.FieldType,core),Field,
                    Branch("field",address?"field_address":FieldOperation(f,core),OwnField(f,m.Module),receiver)):Unknown);continue;}
            if(op is Code.Call or Code.Callvirt or Code.Newobj){
                if(i.Operand is not MethodReference call||call.Parameters.Count>60)return ("unsupported_block",Unknown);
                bool ctor=op==Code.Newobj;var args=Take(s,call.Parameters.Count+(call.HasThis&&!ctor?1:0));
                string t=Type(ctor?call.DeclaringType:call.ReturnType,core);
                if(!ctor&&call.ReturnType.MetadataType==MetadataType.Void)continue;
                if(ctor&&Vector(t)&&SpectrumMemberProducer.ExactApi(call,core)&&
                   call.Parameters.Count is >=2 and <=4&&call.Parameters.All(p=>p.ParameterType.MetadataType==MetadataType.Single)){
                    s.Add(new("vector_constructor",t,Dependencies(args),args.Select(a=>a.Origin).ToArray(),
                        Branch("vector_constructor","none",null,args),args.Select(Tree).ToArray()));continue;}
                if(!ctor&&Vector(t)&&call.Name is "op_Implicit" or "op_Explicit"&&
                   SpectrumMemberProducer.ExactApi(call,core)&&args.Length==1){
                    // Input origin only: no implicit-conversion lane mapping assumed.
                    s.Add(new("vector_conversion",t,Call|Dependencies(args),new[]{args[0].Origin},Branch("vector_conversion","none",null,args)));continue;}
                var definition=OwnMethod(call,m.Module);
                bool exact=definition!=null&&call is not GenericInstanceMethod&&!call.HasGenericParameters&&
                    (op==Code.Call||!definition.IsVirtual||definition.IsFinal||definition.DeclaringType.IsSealed);
                s.Add(Val(Vector(t)?"vector_method_return":"method_return",t,Call|Dependencies(args),
                    Branch("call",CallOperation(call,core),definition,args,exact)));continue;
            }
            if(op is Code.Add or Code.Sub or Code.Mul or Code.Div or Code.Div_Un or Code.Rem or Code.Rem_Un or Code.Neg or
                Code.Conv_R4 or Code.Conv_R8 or Code.Conv_R_Un or Code.Conv_I4 or Code.Conv_U4 or Code.Ldlen){
                int k=op is Code.Neg or Code.Conv_R4 or Code.Conv_R8 or Code.Conv_R_Un or Code.Conv_I4 or Code.Conv_U4 or Code.Ldlen?1:2;
                var a=Take(s,k);s.Add(Val("numeric_operation","scalar",Arithmetic|Dependencies(a),Branch("arithmetic",op.ToString(),null,a)));continue;
            }
            int pop=Count(i.OpCode.StackBehaviourPop,"Pop0"),push=Count(i.OpCode.StackBehaviourPush,"Push0");
            if(pop<0||push<0)return ("unsupported_block",Unknown);
            Take(s,pop);for(int k=0;k<push;k++)s.Add(Unknown);
            if(s.Count>128)return ("unsupported_block",Unknown);
        }
        var result=isReturn?(s.Count==1?s[0]:Unknown):Take(s,3)[2];
        return (result.Type==(isReturn?"scalar":"vector4")&&result.Origin!="unknown"?"observed_block_operand":"unresolved_block_operand",result);
    }
    internal sealed record FieldCensus(string TypeKind,int StoreSites,int StoreMethods,int ConstructorStoreSites,int AddressSites);
    internal sealed record HelperReport(string Status,bool SameMethodDeclaration,bool SameInputFieldDeclaration,
        bool ExactDispatchAtBothSites,string ReturnTypeKind,int ParameterCount,bool InstanceMethod,
        int BodyInstructions,int ReturnSites,int Branches,LaneShape[] ReturnShapes,
        FieldCensus? InputField,FieldCensus[] ReturnedFieldCensuses,
        int NestedExactOwnCalls,int NestedUnresolvedOwnCalls,bool OriginalValueNumericVerified);
    private static string Kind(TypeReference t,AssemblyDefinition core){
        if(t is ArrayType)return "array";
        if(t.MetadataType is MetadataType.Int32 or MetadataType.UInt32 or MetadataType.Int64 or MetadataType.UInt64
            or MetadataType.Int16 or MetadataType.UInt16 or MetadataType.Byte or MetadataType.SByte)return "integer";
        if(t.MetadataType is MetadataType.Single or MetadataType.Double)return "floating";
        if(t.MetadataType==MetadataType.Boolean)return "boolean";
        if(t.MetadataType==MetadataType.String)return "string";
        if(Core(t,core)&&t.FullName is "UnityEngine.Texture" or "UnityEngine.RenderTexture" or "UnityEngine.Texture2D")return "texture";
        if(t.IsValueType)return "value_type";
        return "reference";
    }
    private static IEnumerable<Node> Descendants(Node root){
        var q=new Queue<Node>();q.Enqueue(root);int n=0;
        while(q.Count!=0&&n++<256){var node=q.Dequeue();yield return node;foreach(var child in node.Children)q.Enqueue(child);}
    }
    private static FieldCensus Census(FieldDefinition f,MethodDefinition[] methods,AssemblyDefinition core){
        int stores=0,ctor=0,address=0;var writers=new HashSet<MethodDefinition>();
        foreach(var m in methods)foreach(var i in m.Body.Instructions){
            if(i.OpCode.Code is not(Code.Stfld or Code.Stsfld or Code.Ldflda or Code.Ldsflda)||i.Operand is not FieldReference fr)continue;
            if(OwnField(fr,m.Module)!=f)continue;
            if(i.OpCode.Code is Code.Ldflda or Code.Ldsflda)address++;
            else{stores++;writers.Add(m);if(m.IsConstructor)ctor++;}
        }
        return new(Kind(f.FieldType,core),stores,writers.Count,ctor,address);
    }
    internal static HelperReport InspectHelper(MethodDefinition[] methods,MethodDefinition m,int index,int block,AssemblyDefinition core,
        Action<FieldDefinition,FieldDefinition,MethodDefinition>? capture=null){
        HelperReport Fail(string status)=>new(status,false,false,false,"unknown",0,false,0,0,0,
            Array.Empty<LaneShape>(),null,Array.Empty<FieldCensus>(),0,0,false);
        var (status,v)=Operand(m,index,block,core);
        if(status!="observed_block_operand"||v.Lanes==null||v.Lanes.Length!=4)return Fail("vector_unresolved");
        Node[] roots=v.Lanes.Take(2).ToArray();
        if(roots.Any(n=>n.Kind!="arithmetic"||n.Operation!="Conv_R4"||n.Children.Length!=1))return Fail("conversion_shape_unresolved");
        var call=roots.Select(n=>n.Children[0]).ToArray();
        if(call.Any(n=>n.Kind!="call"||n.Identity is not MethodDefinition||n.Children.Length!=1))return Fail("helper_unresolved");
        var field=call.Select(n=>n.Children[0]).ToArray();
        if(field.Any(n=>n.Kind!="field"||n.Operation!="none"||n.Identity is not FieldDefinition||n.Children.Length!=1||
            n.Children[0].Kind!="receiver"||n.Children[0].Operation!="this"))return Fail("input_field_unresolved");
        if(!Equals(call[0].Identity,call[1].Identity)||!Equals(field[0].Identity,field[1].Identity))return Fail("shared_identity_unresolved");
        var d=(MethodDefinition)call[0].Identity!;var input=(FieldDefinition)field[0].Identity!;
        bool exact=call.All(n=>n.ExactDispatch);
        var ic=Census(input,methods,core);
        if(!exact||!d.HasBody||d.Body.ExceptionHandlers.Count>0||d.Body.Instructions.Count>1024||
            Type(d.ReturnType,core)!="scalar")
            return new("helper_body_unresolved",true,true,exact,Kind(d.ReturnType,core),d.Parameters.Count,d.HasThis,
                0,0,0,Array.Empty<LaneShape>(),ic,Array.Empty<FieldCensus>(),0,0,false);
        var il=d.Body.Instructions;var entries=new HashSet<Instruction>();
        foreach(var i in il){
            if(i.Operand is Instruction t)entries.Add(t);
            else if(i.Operand is Instruction[] ts)foreach(var t2 in ts)entries.Add(t2);
        }
        var returns=new List<Node>();int start=0,branches=0;
        for(int i=0;i<il.Count;i++){
            var op=il[i];if(entries.Contains(op))start=i;
            if(op.OpCode.Code==Code.Ret){
                var rr=Operand(d,i,start,core,true);returns.Add(rr.Status=="observed_block_operand"?Tree(rr.Value):Leaf("unknown"));
            }
            if(op.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw){
                if(op.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch)branches++;
                start=i+1;
            }
        }
        if(returns.Count>16)return new("helper_return_budget",true,true,exact,Kind(d.ReturnType,core),d.Parameters.Count,d.HasThis,
            il.Count,returns.Count,branches,Array.Empty<LaneShape>(),ic,Array.Empty<FieldCensus>(),0,0,false);
        var nodes=returns.SelectMany(Descendants).ToArray();
        var fields=nodes.Where(n=>n.Identity is FieldDefinition).Select(n=>(FieldDefinition)n.Identity!).Distinct().Take(17).ToArray();
        if(fields.Length>16)return new("helper_return_budget",true,true,exact,Kind(d.ReturnType,core),d.Parameters.Count,d.HasThis,
            il.Count,returns.Count,branches,Array.Empty<LaneShape>(),ic,Array.Empty<FieldCensus>(),0,0,false);
        // Only expose the exact three-instruction scalar field getter privately.
        if(d.HasThis&&d.Parameters.Count==0&&d.ReturnType.MetadataType==MetadataType.Int32&&il.Count==3&&
            il[0].OpCode.Code==Code.Ldarg_0&&il[1].OpCode.Code==Code.Ldfld&&il[2].OpCode.Code==Code.Ret&&
            il[1].Operand is FieldReference getterField&&fields.Length==1&&OwnField(getterField,d.Module)==fields[0])
            capture?.Invoke(input,fields[0],d);
        return new("observed_helper_body",true,true,exact,Kind(d.ReturnType,core),d.Parameters.Count,d.HasThis,
            il.Count,returns.Count,branches,ShapeRows(returns.ToArray()),ic,fields.Select(f=>Census(f,methods,core)).ToArray(),
            nodes.Count(n=>n.Kind=="call"&&n.Identity is MethodDefinition&&n.ExactDispatch),
            nodes.Count(n=>n.Kind=="call"&&n.Identity is MethodDefinition&&!n.ExactDispatch),false);
    }
    internal static RelationRow Rel(MethodDefinition m,int setter,(MethodDefinition Method,int Index,string Pass) p){
        if(m!=p.Method)return new(p.Pass,"different_method",false);
        var il=m.Body.Instructions;
        if(m.Body.ExceptionHandlers.Count!=0||il.Count>4096||setter<0||setter>=il.Count||p.Index<0||p.Index>=il.Count)
            return new(p.Pass,"cfg_unsupported",false);
        var ix=il.Select((x,i)=>(x,i)).ToDictionary(x=>x.x,x=>x.i);var succ=new int[il.Count][];
        for(int i=0;i<il.Count;i++){
            var x=il[i];var list=new List<int>();
            if(x.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch){
                if(x.Operand is Instruction t&&ix.TryGetValue(t,out int k))list.Add(k);
                else if(x.Operand is Instruction[] ts&&ts.All(ix.ContainsKey))list.AddRange(ts.Select(t=>ix[t]));
                else return new(p.Pass,"cfg_unsupported",false);
            }
            if(x.OpCode.FlowControl is not(FlowControl.Branch or FlowControl.Return or FlowControl.Throw)&&i+1<il.Count)list.Add(i+1);
            succ[i]=list.Distinct().ToArray();
        }
        bool Reach(int from,int to,int excluded=-1){
            if(from==excluded||to==excluded)return false;
            var q=new Queue<int>();var seen=new HashSet<int>{from};q.Enqueue(from);
            while(q.Count>0){int k=q.Dequeue();if(k==to)return true;
                foreach(int x in succ[k])if(x!=excluded&&seen.Add(x))q.Enqueue(x);}
            return false;
        }
        if(!Reach(0,setter)||!Reach(0,p.Index))return new(p.Pass,"unreachable",false);
        bool back=Reach(p.Index,setter);
        if(!Reach(setter,p.Index))return new(p.Pass,"no_setter_to_blit_path",back);
        return new(p.Pass,Reach(0,p.Index,setter)?"setter_can_reach_blit_not_dominate":"setter_dominates_blit",back);
    }
    internal static Report Inspect(MethodDefinition m,int setter,int block,AssemblyDefinition core,
        (MethodDefinition Method,int Index,string Pass)[] passes){
        var (status,v)=Operand(m,setter,block,core);
        var deps=new[]{(Literal,"literal"),(Argument,"argument"),(Field,"field"),(Call,"call"),(Arithmetic,"arithmetic"),(UnknownBit,"unknown")}
            .Where(x=>(x.Item1&v.Dependencies)!=0).Select(x=>x.Item2).ToArray();
        return new(status,v.Origin,v.Type,v.Inputs,deps,Shapes(v),passes.OrderBy(p=>p.Pass,StringComparer.Ordinal).Select(p=>Rel(m,setter,p)).ToArray(),false,false);
    }
    internal static void SelfTest(){
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,0,0,0)),"SyntheticCore",ModuleKind.Dll);
        var cm=core.MainModule;
        TypeDefinition Def(string n){var t=new TypeDefinition("UnityEngine",n,TypeAttributes.Public,cm.TypeSystem.Object);cm.Types.Add(t);return t;}
        var mat=Def("Material");var vec=Def("Vector4");
        var ctor=new MethodDefinition(".ctor",MethodAttributes.Public|MethodAttributes.SpecialName|MethodAttributes.RTSpecialName,cm.TypeSystem.Void);
        for(int i=0;i<4;i++)ctor.Parameters.Add(new ParameterDefinition(cm.TypeSystem.Single));vec.Methods.Add(ctor);
        var set=new MethodDefinition("SetVector",MethodAttributes.Public,cm.TypeSystem.Void);
        set.Parameters.Add(new ParameterDefinition(cm.TypeSystem.String));set.Parameters.Add(new ParameterDefinition(vec));mat.Methods.Add(set);
        using var game=ModuleDefinition.CreateModule("SyntheticValueFlow",ModuleKind.Dll);
        var t=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public,game.TypeSystem.Object);game.Types.Add(t);
        MethodDefinition Make(string n,params Instruction[] il){var m=new MethodDefinition(n,MethodAttributes.Public|MethodAttributes.Static,game.TypeSystem.Void);
            t.Methods.Add(m);foreach(var i in il)m.Body.Instructions.Add(i);return m;}
        Instruction N()=>Instruction.Create(OpCodes.Nop);
        Instruction R()=>Instruction.Create(OpCodes.Ret);
        Instruction S()=>Instruction.Create(OpCodes.Callvirt,game.ImportReference(set));
        Instruction F(float n)=>Instruction.Create(OpCodes.Ldc_R4,n);
        void Need(bool b){if(!b)throw new InvalidOperationException("member_value_flow_control");}
        var setter=S();var end=N();
        var m=Make("Vector",Instruction.Create(OpCodes.Ldnull),Instruction.Create(OpCodes.Ldstr,"authored"),F(1),F(-1),F(0),F(2),
            Instruction.Create(OpCodes.Newobj,game.ImportReference(ctor)),setter,end,R());
        var a=Inspect(m,7,0,core,new[]{(m,8,"pass_2")});
        Need(a.ValueStatus=="observed_block_operand"&&a.ValueOrigin=="vector_constructor"&&a.ConstructorInputOrigins.SequenceEqual(
            new[]{"literal_positive","literal_negative","literal_zero","literal_positive"})&&a.BlitRelations[0].Relation=="setter_dominates_blit");
        Need(Inspect(m,7,7,core,Array.Empty<(MethodDefinition,int,string)>()).ValueStatus=="unsupported_block");
        end=N();var skipped=N();var branch=Make("Branch",Instruction.Create(OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Brtrue,end),skipped,end,R());
        Need(Rel(branch,2,(branch,3,"pass_2")).Relation=="setter_can_reach_blit_not_dominate");
        Need(Rel(branch,3,(branch,2,"pass_2")).Relation=="no_setter_to_blit_path");
        Need(Rel(branch,2,(m,8,"pass_2")).Relation=="different_method");
        Need(a.ConstructorLaneShapes.Length==4&&a.ConstructorLaneShapes.All(x=>x.Status=="observed_shape"&&x.Nodes.Length==1));
        Need(a.ConstructorLaneShapes[0].Nodes[0].Operation=="positive_unit"&&a.ConstructorLaneShapes[1].Nodes[0].Operation=="negative_unit");
        setter=S();
        var arithmetic=Make("Arithmetic",Instruction.Create(OpCodes.Ldnull),Instruction.Create(OpCodes.Ldstr,"authored"),F(1),F(2),
            Instruction.Create(OpCodes.Mul),F(0),F(0),F(0),Instruction.Create(OpCodes.Newobj,game.ImportReference(ctor)),setter,R());
        var ar=Inspect(arithmetic,9,0,core,Array.Empty<(MethodDefinition,int,string)>());
        Need(ar.ConstructorLaneShapes[0].Nodes.Select(x=>x.Operation).SequenceEqual(new[]{"Mul","positive_unit","none"}));
        Need(ar.ConstructorLaneShapes[0].Nodes[0].Arity==2&&ar.ConstructorLaneShapes[0].Nodes[1].Depth==1);
        var holder=new TypeDefinition("Synthetic","Holder",TypeAttributes.Public,game.TypeSystem.Object);game.Types.Add(holder);
        var number=new FieldDefinition("AuthoredNumber",FieldAttributes.Public,game.TypeSystem.Int32);holder.Fields.Add(number);
        var input=new FieldDefinition("AuthoredInput",FieldAttributes.Public,holder);t.Fields.Add(input);
        var getter=new MethodDefinition("ReadAuthored",MethodAttributes.Public,game.TypeSystem.Int32);holder.Methods.Add(getter);
        getter.Body.Instructions.Add(Instruction.Create(OpCodes.Ldarg_0));getter.Body.Instructions.Add(Instruction.Create(OpCodes.Ldfld,number));getter.Body.Instructions.Add(R());
        setter=S();
        var source=new MethodDefinition("WriteAuthored",MethodAttributes.Public,game.TypeSystem.Void);t.Methods.Add(source);
        foreach(var i in new[]{Instruction.Create(OpCodes.Ldnull),Instruction.Create(OpCodes.Ldstr,"authored"),
            Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,input),Instruction.Create(OpCodes.Call,getter),Instruction.Create(OpCodes.Conv_R4),
            Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,input),Instruction.Create(OpCodes.Call,getter),Instruction.Create(OpCodes.Conv_R4),
            F(0),F(0),Instruction.Create(OpCodes.Newobj,game.ImportReference(ctor)),setter,R()})source.Body.Instructions.Add(i);
        var help=InspectHelper(new[]{source,getter},source,13,0,core);
        Need(help.Status=="observed_helper_body"&&help.ExactDispatchAtBothSites&&help.SameInputFieldDeclaration&&help.ReturnTypeKind=="integer"&&
            help.ReturnSites==1&&help.ReturnShapes[0].Nodes[0].Kind=="field"&&help.ReturnedFieldCensuses.Length==1);
        Console.WriteLine("GT_MEMBER_HELPER_RETURN_CONTROLS_PASS");
        Console.WriteLine("GT_MEMBER_LANE_SHAPE_CONTROLS_PASS");
        Console.WriteLine("GT_MEMBER_VALUE_FLOW_STATIC_CONTROLS_PASS");
    }
}
