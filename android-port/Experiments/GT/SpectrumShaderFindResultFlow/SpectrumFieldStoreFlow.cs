// Exact source field writes: bounded local operand reconstruction only.
// Declaration/constructor evidence must not be promoted to live resource identity.
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class SpectrumFieldStoreFlow
{
    internal sealed record Store(string Receiver,string Origin,string Writer,int? Width,int? Height,int? Depth,int? Format);
    internal sealed record Group(string[] Slots,int Stores,int AddressSites,Store[] Rows);
    private readonly record struct V(string Kind,int? Number=null,MethodReference? Call=null,int?[]? Args=null,string[]? ArgOrigins=null,int CallIndex=-1);
    internal sealed record AllocationSite(MethodDefinition Method,int Index,MethodReference Call,string[] Roles);
    internal sealed record Census(Group[] Groups,SpectrumAllocationSignature.Row[] Allocations,SpectrumAllocationCfg.Row[] CfgRows,SpectrumAllocationFinite.Row[] FiniteRows,AllocationSite[] ExactSites);
    private static bool Numeric(TypeReference t)=>t.MetadataType is MetadataType.Int32 or MetadataType.UInt32 or MetadataType.Boolean;
    private static string OperandOrigin(V v)=>v.Kind is "int" or "null" or "texture_argument" or "texture_field" or "texture_constructor" or
        "texture_call" or "descriptor_argument" or "descriptor_field" or "descriptor_call" or "descriptor_constructor" or
        "numeric_argument" or "numeric_field" or "numeric_call" or "descriptor_address" or "unknown" ? v.Kind:"unknown";
    private static readonly V Unknown=new("unknown");
    private static bool Core(TypeReference t,AssemblyDefinition core)=>t.Scope is AssemblyNameReference a?
        a.FullName==core.Name.FullName:t.Scope is ModuleDefinition m&&m.Assembly==core;
    private static bool Texture(TypeReference t,AssemblyDefinition core)=>Core(t,core)&&t.FullName is
        "UnityEngine.Texture" or "UnityEngine.RenderTexture" or "UnityEngine.Texture2D" or "UnityEngine.Texture2DArray" or
        "UnityEngine.Texture3D" or "UnityEngine.Cubemap" or "UnityEngine.CubemapArray";
    private static FieldDefinition? OwnField(FieldReference f,ModuleDefinition mod) {
        if(f.DeclaringType.Scope is not ModuleDefinition m||m!=mod)return null;
        try {var d=f.Resolve();return d?.Module==mod?d:null;}
        catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    private static bool OwnMethod(MethodReference f,ModuleDefinition mod) {
        if(f.DeclaringType.Scope is not ModuleDefinition m||m!=mod)return false;
        try {return f.Resolve()?.Module==mod;}
        catch(AssemblyResolutionException){return false;}catch(ResolutionException){return false;}
    }
    private static int? Literal(Instruction i)=>i.OpCode.Code switch {
        Code.Ldc_I4_M1=>-1,Code.Ldc_I4_0=>0,Code.Ldc_I4_1=>1,Code.Ldc_I4_2=>2,
        Code.Ldc_I4_3=>3,Code.Ldc_I4_4=>4,Code.Ldc_I4_5=>5,Code.Ldc_I4_6=>6,
        Code.Ldc_I4_7=>7,Code.Ldc_I4_8=>8,Code.Ldc_I4 when i.Operand is int n=>n,
        Code.Ldc_I4_S when i.Operand is sbyte n=>n,_=>null
    };
    private static int Local(Instruction i)=>i.OpCode.Code switch {
        Code.Ldloc_0 or Code.Stloc_0=>0,Code.Ldloc_1 or Code.Stloc_1=>1,Code.Ldloc_2 or Code.Stloc_2=>2,
        Code.Ldloc_3 or Code.Stloc_3=>3,
        Code.Ldloc or Code.Ldloc_S or Code.Stloc or Code.Stloc_S or Code.Ldloca or Code.Ldloca_S
            when i.Operand is VariableDefinition v=>v.Index,_=>-1
    };
    private static bool Load(Instruction i)=>i.OpCode.Code is Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloc or Code.Ldloc_S;
    private static bool Save(Instruction i)=>i.OpCode.Code is Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3 or Code.Stloc or Code.Stloc_S;
    private static int Arg(MethodDefinition m,Instruction i)=>i.OpCode.Code switch {
        Code.Ldarg_0=>0,Code.Ldarg_1=>1,Code.Ldarg_2=>2,Code.Ldarg_3=>3,
        Code.Ldarg or Code.Ldarg_S when i.Operand is ParameterDefinition p=>p.Index+(m.HasThis?1:0),_=>-1
    };
    private static bool Boundary(Instruction i)=>i.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw
        ||i.OpCode.Code is Code.Leave or Code.Leave_S or Code.Endfinally;
    private static V[] Take(List<V> s,int n) {
        if(n<0||n>64)throw new InvalidOperationException("field_store_budget");
        if(s.Count<n)s.InsertRange(0,Enumerable.Repeat(Unknown,n-s.Count));
        var r=s.GetRange(s.Count-n,n).ToArray();s.RemoveRange(s.Count-n,n);return r;
    }
    private static bool Count(string n,string z,out int c) {
        c=0;if(n==z)return true;if(n is "Varpop" or "Varpush" or "PopAll")return false;
        c=n.Split('_',StringSplitOptions.RemoveEmptyEntries).Length;return c is >=1 and <=3;
    }
    private static bool SameType(TypeReference a,TypeReference b,AssemblyDefinition core) {
        if(a.FullName!=b.FullName||a.MetadataType!=b.MetadataType)return false;
        if(a.FullName.StartsWith("UnityEngine.",StringComparison.Ordinal))return Core(a,core)&&Core(b,core);
        return a.MetadataType is MetadataType.Void or MetadataType.Int32 or MetadataType.Boolean;
    }
    private static MethodDefinition? Allocation(MethodReference call,AssemblyDefinition core) {
        if(!Core(call.DeclaringType,core)||call.DeclaringType.FullName!="UnityEngine.RenderTexture"||
            call.HasGenericParameters||call is GenericInstanceMethod)return null;
        bool ctor=call.Name==".ctor"&&call.HasThis&&call.ReturnType.FullName=="System.Void";
        bool temp=call.Name=="GetTemporary"&&!call.HasThis&&call.ReturnType.FullName=="UnityEngine.RenderTexture"&&Core(call.ReturnType,core);
        if(!ctor&&!temp)return null;
        var type=core.MainModule.GetType(call.DeclaringType.FullName);
        if(type==null)return null;
        var defs=type.Methods.Where(d=>d.IsPublic&&d.Name==call.Name&&d.HasThis==call.HasThis&&!d.HasGenericParameters&&
            SameType(call.ReturnType,d.ReturnType,core)&&d.Parameters.Count==call.Parameters.Count&&
            d.Parameters.Select((p,i)=>SameType(call.Parameters[i].ParameterType,p.ParameterType,core)).All(x=>x)).ToArray();
        return defs.Length==1?defs[0]:null;
    }
    private static Store Classify(MethodDefinition writer,V receiver,V value,AssemblyDefinition core) {
        string recv=receiver.Kind is "this" or "static" or "argument_receiver"?receiver.Kind:"unknown";
        string wk=writer.IsConstructor?"constructor":"method";
        if(value.Call!=null&&value.Args!=null&&Allocation(value.Call,core) is MethodDefinition alloc) {
            int? Get(string name,string type) {
                var xs=alloc.Parameters.Select((p,i)=>(p,i)).Where(x=>x.p.Name==name&&x.p.ParameterType.FullName==type).ToArray();
                if(xs.Length!=1)return null;int? n=value.Args[xs[0].i];
                return n is >=-1 and <=65536?n:null;
            }
            return new(recv,alloc.IsConstructor?"render_texture_constructor":"render_texture_temporary",wk,
                Get("width","System.Int32"),Get("height","System.Int32"),Get("depth","System.Int32")??Get("depthBuffer","System.Int32"),Get("format","UnityEngine.RenderTextureFormat"));
        }
        string origin=value.Kind switch {
            "null"=>"null","texture_argument"=>"texture_argument","texture_field"=>"texture_field",
            "texture_constructor"=>"unresolved_texture_constructor",
            "texture_call" when value.Call!=null&&OwnMethod(value.Call,writer.Module)=>"original_managed_texture_call",
            "texture_call" when value.Call!=null&&Core(value.Call.DeclaringType,core)=>"core_texture_call",
            "texture_call"=>"unresolved_texture_call",_=>"unknown"
        };
        return new(recv,origin,wk,null,null,null,null);
    }
    private static Store Trace(MethodDefinition m,int end,AssemblyDefinition core,Action<MethodReference,string[],int?[],int>? capture=null) {
        var il=m.Body.Instructions;var entries=new HashSet<Instruction>();
        foreach(var i in il) {
            if(i.Operand is Instruction t)entries.Add(t);
            if(i.Operand is Instruction[] ts)foreach(var x in ts)entries.Add(x);
        }
        foreach(var e in m.Body.ExceptionHandlers)
            foreach(var x in new[]{e.TryStart,e.TryEnd,e.HandlerStart,e.HandlerEnd,e.FilterStart})if(x!=null)entries.Add(x);
        int start=0;for(int i=0;i<=end;i++){if(entries.Contains(il[i]))start=i;if(i<end&&Boundary(il[i]))start=i+1;}
        if(end-start>2048)return Classify(m,Unknown,Unknown,core);
        var stack=new List<V>();var locals=new Dictionary<int,V>();
        var addressed=il.Where(i=>i.OpCode.Code is Code.Ldloca or Code.Ldloca_S).Select(Local).ToHashSet();
        // If argument mutation occurs anywhere in the body, do not claim its
        // original identity. This keeps address-based replacements unknown.
        bool argsMutable=il.Any(i=>i.OpCode.Code is Code.Starg or Code.Starg_S or Code.Ldarga or Code.Ldarga_S);
        for(int i=start;i<end;i++){
            var op=il[i];if(Boundary(op))return Classify(m,Unknown,Unknown,core);
            if(op.OpCode.Code==Code.Nop)continue;
            if(Literal(op) is int n)stack.Add(new("int",n));
            else if(op.OpCode.Code==Code.Ldnull)stack.Add(new("null"));
            else if(Arg(m,op) is int arg&&arg>=0){
                if(argsMutable)stack.Add(Unknown);
                else if(m.HasThis&&arg==0)stack.Add(new("this"));
                else {int k=arg-(m.HasThis?1:0);
                    if(k<0||k>=m.Parameters.Count)stack.Add(Unknown);
                    else {var type=m.Parameters[k].ParameterType;
                        stack.Add(new(Texture(type,core)?"texture_argument":SpectrumAllocationSignature.Descriptor(type,core)?"descriptor_argument":Numeric(type)?"numeric_argument":"argument_receiver"));}}
            }
            else if(Load(op))stack.Add(locals.GetValueOrDefault(Local(op),Unknown));
            else if(Save(op)){int k=Local(op);var v=Take(stack,1)[0];locals[k]=addressed.Contains(k)?Unknown:v;}
            else if(op.OpCode.Code is Code.Ldloca or Code.Ldloca_S){
                int k=Local(op);locals[k]=Unknown;
                stack.Add(k>=0&&k<m.Body.Variables.Count&&SpectrumAllocationSignature.Descriptor(m.Body.Variables[k].VariableType,core)?new("descriptor_address"):Unknown);
            }
            else if(op.OpCode.Code==Code.Dup){var v=Take(stack,1)[0];stack.Add(v);stack.Add(v);}
            else if(op.OpCode.Code is Code.Ldfld or Code.Ldsfld){
                if(op.OpCode.Code==Code.Ldfld)Take(stack,1);
                if(op.Operand is FieldReference f&&OwnField(f,m.Module)!=null) {
                    stack.Add(Texture(f.FieldType,core)?new("texture_field"):SpectrumAllocationSignature.Descriptor(f.FieldType,core)?new("descriptor_field"):Numeric(f.FieldType)?new("numeric_field"):Unknown);
                }else stack.Add(Unknown);
            }
            else if(op.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj){
                if(op.Operand is not MethodReference call)return Classify(m,Unknown,Unknown,core);
                bool ctor=op.OpCode.Code==Code.Newobj;
                var a=Take(stack,call.Parameters.Count+(call.HasThis&&!ctor?1:0));
                if(ctor||call.ReturnType.FullName!="System.Void"){
                    var type=ctor?call.DeclaringType:call.ReturnType;
                    var operands=a.Skip(call.HasThis&&!ctor?1:0).ToArray();
                    stack.Add(Texture(type,core)?new(ctor?"texture_constructor":"texture_call",Call:call,
                        Args:operands.Select(x=>x.Number).ToArray(),ArgOrigins:operands.Select(OperandOrigin).ToArray(),CallIndex:i):
                        SpectrumAllocationSignature.Descriptor(type,core)?new(ctor?"descriptor_constructor":"descriptor_call"):
                        Numeric(type)?new("numeric_call"):Unknown);
                }
            }else{
                if(!Count(op.OpCode.StackBehaviourPop.ToString(),"Pop0",out int pops)||!Count(op.OpCode.StackBehaviourPush.ToString(),"Push0",out int pushes))
                    return Classify(m,Unknown,Unknown,core);
                Take(stack,pops);for(int j=0;j<pushes;j++)stack.Add(Unknown);
            }
        }
        bool isStatic=il[end].OpCode.Code==Code.Stsfld;
        var vals=Take(stack,isStatic?1:2);
        var value=vals[^1];
        if(value.Call!=null&&value.Args!=null&&value.ArgOrigins!=null&&
           (value.Kind=="texture_constructor"||value.Call.Name=="GetTemporary"&&value.Kind=="texture_call"))
            capture?.Invoke(value.Call,value.ArgOrigins,value.Args,value.CallIndex);
        return Classify(m,isStatic?new V("static"):vals[0],value,core);
    }
    internal static Group[] Scan(IEnumerable<MethodDefinition> methods,IEnumerable<(string Slot,FieldDefinition Field)> slots,AssemblyDefinition core)=>
        ScanWithAllocations(methods,slots,core).Groups;
    internal static Census ScanWithAllocations(IEnumerable<MethodDefinition> methods,IEnumerable<(string Slot,FieldDefinition Field)> slots,AssemblyDefinition core) {
        var allocations=new List<SpectrumAllocationSignature.Row>();
        var cfg=new List<SpectrumAllocationCfg.Row>();
        var finite=new List<SpectrumAllocationFinite.Row>();var sites=new List<AllocationSite>();
        var groups=slots.GroupBy(x=>x.Field).ToDictionary(g=>g.Key,g=>g.Select(x=>x.Slot).OrderBy(x=>x,StringComparer.Ordinal).ToArray());
        var rows=groups.Keys.ToDictionary(f=>f,f=>new List<Store>());var address=groups.Keys.ToDictionary(f=>f,f=>0);
        foreach(var m in methods){
            if(!m.HasBody)continue;
            var il=m.Body.Instructions;
            for(int i=0;i<il.Count;i++){
                var op=il[i];if(op.OpCode.Code is not(Code.Stfld or Code.Stsfld or Code.Ldflda or Code.Ldsflda)||op.Operand is not FieldReference fr)continue;
                var field=OwnField(fr,m.Module);if(field==null||!groups.ContainsKey(field))continue;
                if(op.OpCode.Code is Code.Ldflda or Code.Ldsflda)address[field]++;
                else rows[field].Add(Trace(m,i,core,(call,origins,values,index)=>{
                    var signature=SpectrumAllocationSignature.Inspect(groups[field],call,origins,values,core);
                    allocations.Add(signature);
                    if(signature.Status=="exact_definition")sites.Add(new(m,index,call,signature.Operands.Select(o=>o.Role).ToArray()));
                    cfg.Add(SpectrumAllocationCfg.Inspect(groups[field],m,index,call,core));
                    finite.Add(SpectrumAllocationFinite.Inspect(groups[field],m,index,call,core));
                }));
            }
        }
        return new(groups.Select(g=>new Group(g.Value,rows[g.Key].Count,address[g.Key],rows[g.Key].ToArray())).OrderBy(x=>x.Slots[0],StringComparer.Ordinal).ToArray(),allocations.OrderBy(x=>x.Slots[0],StringComparer.Ordinal).ToArray(),cfg.OrderBy(x=>x.Slots[0],StringComparer.Ordinal).ToArray(),finite.OrderBy(x=>x.Slots[0],StringComparer.Ordinal).ToArray(),sites.ToArray());
    }
    internal static void SelfTest(){
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,0,0,0)),"UnityEngine.CoreModule",ModuleKind.Dll);
        var cm=core.MainModule;var rt=new TypeDefinition("UnityEngine","RenderTexture",TypeAttributes.Public,cm.TypeSystem.Object);cm.Types.Add(rt);
        var ctor=new MethodDefinition(".ctor",MethodAttributes.Public|MethodAttributes.SpecialName|MethodAttributes.RTSpecialName,cm.TypeSystem.Void);rt.Methods.Add(ctor);
        foreach(var n in new[]{"width","height","depth"})ctor.Parameters.Add(new ParameterDefinition(n,ParameterAttributes.None,cm.TypeSystem.Int32));
        using var game=ModuleDefinition.CreateModule("Synthetic",ModuleKind.Dll);
        var ar=new AssemblyNameReference(core.Name.Name,core.Name.Version);
        var tx=new TypeReference("UnityEngine","RenderTexture",game,ar);
        var c=new MethodReference(".ctor",game.TypeSystem.Void,tx){HasThis=true};foreach(var n in new[]{"width","height","depth"})c.Parameters.Add(new ParameterDefinition(n,ParameterAttributes.None,game.TypeSystem.Int32));
        var t=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public,game.TypeSystem.Object);game.Types.Add(t);
        var f=new FieldDefinition("A",FieldAttributes.Public,tx);var other=new FieldDefinition("B",FieldAttributes.Public,tx);t.Fields.Add(f);t.Fields.Add(other);
        var producer=new MethodDefinition("Producer",MethodAttributes.Public|MethodAttributes.Static,tx);t.Methods.Add(producer);
        MethodDefinition Demo(params Instruction[] body){
            var m=new MethodDefinition("M"+t.Methods.Count,MethodAttributes.Public,game.TypeSystem.Void);t.Methods.Add(m);
            m.Parameters.Add(new ParameterDefinition(tx));m.Body.Variables.Add(new VariableDefinition(tx));
            foreach(var i in body)m.Body.Instructions.Add(i);m.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));return m;
        }
        Instruction This()=>Instruction.Create(OpCodes.Ldarg_0);
        Instruction Put()=>Instruction.Create(OpCodes.Stfld,f);
        Instruction N(int n)=>Instruction.Create(OpCodes.Ldc_I4,n);
        Instruction New()=>Instruction.Create(OpCodes.Newobj,c);
        Group G(MethodDefinition m)=>Scan(new[]{m},new[]{("slot",f)},core).Single();
        void Need(bool ok){if(!ok)throw new InvalidOperationException("field_store_control");}
        var a=G(Demo(This(),N(128),N(256),N(0),New(),Put())).Rows.Single();
        Need(a.Origin=="render_texture_constructor"&&a.Receiver=="this"&&a.Width==128&&a.Height==256&&a.Depth==0);
        Need(G(Demo(This(),Instruction.Create(OpCodes.Ldnull),Put())).Rows.Single().Origin=="null");
        Need(G(Demo(This(),Instruction.Create(OpCodes.Ldarg_1),Put())).Rows.Single().Origin=="texture_argument");
        Need(G(Demo(This(),This(),Instruction.Create(OpCodes.Ldfld,other),Put())).Rows.Single().Origin=="texture_field");
        Need(G(Demo(This(),Instruction.Create(OpCodes.Call,producer),Put())).Rows.Single().Origin=="original_managed_texture_call");
        Need(G(Demo(This(),Instruction.Create(OpCodes.Ldloc_0),Put())).Rows.Single().Origin=="unknown");
        Need(G(Demo(N(64),N(64),N(0),New(),Instruction.Create(OpCodes.Stloc_0),This(),Instruction.Create(OpCodes.Ldloc_0),Put())).Rows.Single().Width==64);
        var addr=G(Demo(This(),Instruction.Create(OpCodes.Ldflda,f),Instruction.Create(OpCodes.Pop)));
        Need(addr.Stores==0&&addr.AddressSites==1);
        var target=Put();var branch=Demo(This(),Instruction.Create(OpCodes.Ldnull),Instruction.Create(OpCodes.Br,target),target);
        Need(G(branch).Rows.Single().Origin=="unknown");
        Need(Scan(new[]{Demo(This(),Instruction.Create(OpCodes.Ldnull),Instruction.Create(OpCodes.Stfld,other))},new[]{("slot",f)},core).Single().Stores==0);
        Console.WriteLine("GT_SPECTRUM_FIELD_STORE_10_CONTROLS_PASS");
    }
}
