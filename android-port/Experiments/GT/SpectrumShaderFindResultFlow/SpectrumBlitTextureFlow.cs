// Bounded independent operand reconstruction at the seven exact Blit sites.
// Only aggregate origin kinds are reported. Field declarations and IL remain private.
// A same-block setter is a static candidate, never proof of active GPU state.
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class SpectrumBlitTextureFlow
{
    internal sealed record Row(string Source,string Target,string Setter,string Status);
    private readonly record struct Value(string Kind,int? Number=null,FieldDefinition? Field=null,MethodReference? Producer=null);
    internal sealed record PrivateOperands(FieldDefinition? SourceField,FieldDefinition? TargetField,MethodReference? SourceProducer,MethodReference? TargetProducer,MethodReference Call);
    private static readonly Value Unknown=new("unknown");
    private static bool Scope(TypeReference t,AssemblyDefinition core)=>t.Scope is AssemblyNameReference a?
        a.FullName==core.Name.FullName:t.Scope is ModuleDefinition m&&m.Assembly==core;
    private static bool Typed(TypeReference t,AssemblyDefinition core,string name)=>t.FullName==name&&Scope(t,core);
    private static bool Texture(TypeReference t,AssemblyDefinition core)=>Scope(t,core)&&t.FullName is
        "UnityEngine.Texture" or "UnityEngine.RenderTexture" or "UnityEngine.Texture2D" or "UnityEngine.Texture2DArray" or
        "UnityEngine.Texture3D" or "UnityEngine.Cubemap" or "UnityEngine.CubemapArray";
    private static string Origin(Value v)=>v.Kind is "null" or "texture_argument" or "this_texture_field" or
        "static_texture_field" or "parameter_receiver_texture_field" or "unresolved_receiver_texture_field" or
        "texture_api_result" or "texture_constructor" ? v.Kind:"unknown";
    private static Value[] Take(List<Value> s,int n) {
        if(n<0||n>64)throw new InvalidOperationException("operand_budget");
        if(s.Count<n)s.InsertRange(0,Enumerable.Repeat(Unknown,n-s.Count));
        var r=s.GetRange(s.Count-n,n).ToArray();s.RemoveRange(s.Count-n,n);return r;
    }
    private static bool Count(string n,string z,out int c) {
        c=0;if(n==z)return true;if(n is "Varpop" or "Varpush" or "PopAll")return false;
        c=n.Split('_',StringSplitOptions.RemoveEmptyEntries).Length;return c is >=1 and <=3;
    }
    private static int? Literal(Instruction i)=>i.OpCode.Code switch {
        Code.Ldc_I4_M1=>-1,Code.Ldc_I4_0=>0,Code.Ldc_I4_1=>1,Code.Ldc_I4_2=>2,
        Code.Ldc_I4_3=>3,Code.Ldc_I4_4=>4,Code.Ldc_I4_5=>5,Code.Ldc_I4_6=>6,
        Code.Ldc_I4_7=>7,Code.Ldc_I4_8=>8,Code.Ldc_I4 when i.Operand is int n=>n,
        Code.Ldc_I4_S when i.Operand is sbyte n=>n,_=>null
    };
    private static int Local(Instruction i)=>i.OpCode.Code switch {
        Code.Ldloc_0 or Code.Stloc_0=>0,Code.Ldloc_1 or Code.Stloc_1=>1,
        Code.Ldloc_2 or Code.Stloc_2=>2,Code.Ldloc_3 or Code.Stloc_3=>3,
        Code.Ldloc or Code.Ldloc_S or Code.Stloc or Code.Stloc_S or Code.Ldloca or Code.Ldloca_S
            when i.Operand is VariableDefinition v=>v.Index,_=>-1
    };
    private static bool LoadLocal(Instruction i)=>i.OpCode.Code is Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloc or Code.Ldloc_S;
    private static bool StoreLocal(Instruction i)=>i.OpCode.Code is Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3 or Code.Stloc or Code.Stloc_S;
    private static int Arg(MethodDefinition m,Instruction i)=>i.OpCode.Code switch {
        Code.Ldarg_0=>0,Code.Ldarg_1=>1,Code.Ldarg_2=>2,Code.Ldarg_3=>3,
        Code.Ldarg or Code.Ldarg_S when i.Operand is ParameterDefinition p=>p.Index+(m.HasThis?1:0),_=>-1
    };
    private static Value Argument(MethodDefinition m,int slot,AssemblyDefinition core) {
        if(m.HasThis&&slot==0)return new("this");
        int i=slot-(m.HasThis?1:0);
        if(i<0||i>=m.Parameters.Count)return Unknown;
        return new(Texture(m.Parameters[i].ParameterType,core)?"texture_argument":"parameter_receiver");
    }
    private static FieldDefinition? ResolveOwn(FieldReference f,MethodDefinition m) {
        if(f.DeclaringType.Scope is not ModuleDefinition mod||mod!=m.Module)return null;
        try {var d=f.Resolve();return d?.Module==m.Module?d:null;}
        catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    private static bool Boundary(Instruction i)=>i.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw
        ||i.OpCode.Code is Code.Leave or Code.Leave_S or Code.Endfinally;
    private static string? Setter(MethodReference call,AssemblyDefinition core) {
        if(call.HasThis||call.HasGenericParameters||call.ReturnType.FullName!="System.Void"||
           call.Parameters.Count!=1||!Typed(call.Parameters[0].ParameterType,core,"UnityEngine.RenderTexture"))return null;
        string? kind=Typed(call.DeclaringType,core,"UnityEngine.RenderTexture")&&call.Name=="set_active"?"set_active":
            Typed(call.DeclaringType,core,"UnityEngine.Graphics")&&call.Name=="SetRenderTarget"?"set_render_target":null;
        if(kind==null)return null;
        var def=core.MainModule.GetType(call.DeclaringType.FullName);
        if(def==null||def.Methods.Count(x=>x.IsPublic&&x.IsStatic&&x.Name==call.Name&&x.ReturnType.FullName=="System.Void"&&
            x.Parameters.Count==1&&Typed(x.Parameters[0].ParameterType,core,"UnityEngine.RenderTexture"))!=1)return null;
        return kind;
    }
    internal static Row Trace(MethodDefinition m,int end,FieldDefinition expectedMaterial,string expectedPass,AssemblyDefinition core,Action<PrivateOperands>? capture=null) {
        var il=m.Body.Instructions;
        Row Fail(string reason)=>new("unknown","unknown","not_proven",reason);
        if(end<0||end>=il.Count||il[end].OpCode.Code is not(Code.Call or Code.Callvirt))return Fail("unresolved_call");
        var entries=new HashSet<Instruction>();
        foreach(var op in il) {
            if(op.Operand is Instruction target)entries.Add(target);
            else if(op.Operand is Instruction[] targets)foreach(var t in targets)entries.Add(t);
        }
        foreach(var e in m.Body.ExceptionHandlers)
            foreach(var t in new[]{e.TryStart,e.TryEnd,e.HandlerStart,e.HandlerEnd,e.FilterStart})if(t!=null)entries.Add(t);
        int start=0;
        for(int i=0;i<=end;i++) {
            if(entries.Contains(il[i]))start=i;
            if(i<end&&Boundary(il[i]))start=i+1;
        }
        if(end-start>1024)return Fail("block_budget");
        var s=new List<Value>();var locals=new Dictionary<int,Value>();
        var addressTaken=il.Where(i=>i.OpCode.Code is Code.Ldloca or Code.Ldloca_S).Select(Local).ToHashSet();
        string setter="not_observed";
        for(int i=start;i<=end;i++) {
            var op=il[i];
            if(Boundary(op))return Fail("control_boundary");
            if(op.OpCode.Code==Code.Nop)continue;
            if(Literal(op) is int n)s.Add(new("integer",n));
            else if(op.OpCode.Code==Code.Ldnull)s.Add(new("null"));
            else if(Arg(m,op) is int arg&&arg>=0)s.Add(Argument(m,arg,core));
            else if(op.OpCode.Code==Code.Dup){var v=Take(s,1)[0];s.Add(v);s.Add(v);}
            else if(LoadLocal(op))s.Add(locals.GetValueOrDefault(Local(op),Unknown));
            else if(StoreLocal(op)){int k=Local(op);var v=Take(s,1)[0];locals[k]=addressTaken.Contains(k)?Unknown:v;}
            else if(op.OpCode.Code is Code.Ldloca or Code.Ldloca_S){locals[Local(op)]=Unknown;s.Add(Unknown);}
            else if(op.OpCode.Code is Code.Ldfld or Code.Ldsfld) {
                var receiver=op.OpCode.Code==Code.Ldfld?Take(s,1)[0]:new Value("static");
                if(op.Operand is not FieldReference field)return Fail("unsupported");
                var def=ResolveOwn(field,m);
                if(def!=null&&def==expectedMaterial&&Typed(field.FieldType,core,"UnityEngine.Material"))
                    s.Add(new("exact_material",Field:def));
                else if(def!=null&&Texture(field.FieldType,core)) {
                    string k=receiver.Kind switch {"this"=>"this_texture_field","static"=>"static_texture_field",
                        "parameter_receiver"=>"parameter_receiver_texture_field",_=>"unresolved_receiver_texture_field"};
                    s.Add(new(k,Field:def));
                }else s.Add(Unknown);
            }
            else if(op.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj) {
                if(op.Operand is not MethodReference call)return Fail("unsupported");
                var a=Take(s,call.Parameters.Count+(call.HasThis&&op.OpCode.Code!=Code.Newobj?1:0));
                if(i==end) {
                    var match=SpectrumBlitDefinition.Match(call,core,a.Select(x=>x.Number).ToArray());
                    if(match.Category!=expectedPass)return Fail("pass_not_reproduced");
                    int mi=a.Length-2;
                    if(a.Length is not(3 or 4)||mi<1||!Typed(call.Parameters[0].ParameterType,core,"UnityEngine.Texture")||
                       !Typed(call.Parameters[mi].ParameterType,core,"UnityEngine.Material")||
                       (a.Length==4&&!Typed(call.Parameters[1].ParameterType,core,"UnityEngine.RenderTexture")))
                        return Fail("signature_unresolved");
                    if(a[mi].Field!=expectedMaterial||a[mi].Kind!="exact_material")return Fail("material_not_reproduced");
                    capture?.Invoke(new(a[0].Field,a.Length==4?a[1].Field:null,a[0].Producer,a.Length==4?a[1].Producer:null,call));
                    return new(Origin(a[0]),a.Length==4?"explicit_"+Origin(a[1]):"no_explicit_destination",
                        a.Length==3?setter:"not_applicable","reproduced");
                }
                string? sk=op.OpCode.Code!=Code.Newobj?Setter(call,core):null;
                if(sk!=null)setter=sk+"_"+Origin(a[0]);
                else if(setter!="not_observed")setter="invalidated_by_call";
                if(op.OpCode.Code==Code.Newobj)s.Add(Texture(call.DeclaringType,core)?new("texture_constructor"):Unknown);
                else if(call.ReturnType.FullName!="System.Void")s.Add(Texture(call.ReturnType,core)?new("texture_api_result",Producer:call):Unknown);
            }
            else {
                if(!Count(op.OpCode.StackBehaviourPop.ToString(),"Pop0",out int pops)||
                   !Count(op.OpCode.StackBehaviourPush.ToString(),"Push0",out int pushes))return Fail("unsupported");
                Take(s,pops);for(int j=0;j<pushes;j++)s.Add(Unknown);
            }
        }
        return Fail("unresolved_call");
    }
    internal static void SelfTest() {
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,0,0,0)),"UnityEngine.CoreModule",ModuleKind.Dll);
        var cm=core.MainModule;
        TypeDefinition D(string name){var t=new TypeDefinition("UnityEngine",name,TypeAttributes.Public,cm.TypeSystem.Object);cm.Types.Add(t);return t;}
        var tx=D("Texture");var rt=D("RenderTexture");var mat=D("Material");var g=D("Graphics");
        MethodDefinition Api(TypeDefinition owner,string name,TypeReference ret,params (string,TypeReference)[] ps){
            var d=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,ret);
            foreach(var p in ps)d.Parameters.Add(new ParameterDefinition(p.Item1,ParameterAttributes.None,p.Item2));owner.Methods.Add(d);return d;
        }
        var b4=Api(g,"Blit",cm.TypeSystem.Void,("source",tx),("dest",rt),("mat",mat),("pass",cm.TypeSystem.Int32));
        var b3=Api(g,"Blit",cm.TypeSystem.Void,("source",tx),("mat",mat),("pass",cm.TypeSystem.Int32));
        var set=Api(rt,"set_active",cm.TypeSystem.Void,("value",rt));
        var get=Api(rt,"get_active",rt);
        using var caller=ModuleDefinition.CreateModule("SpectrumTextureSynthetic",ModuleKind.Dll);
        var ar=new AssemblyNameReference(core.Name.Name,core.Name.Version);
        TypeReference R(TypeReference t)=>t.FullName.StartsWith("UnityEngine.",StringComparison.Ordinal)?
            new TypeReference(t.Namespace,t.Name,caller,ar):t.MetadataType==MetadataType.Void?caller.TypeSystem.Void:caller.TypeSystem.Int32;
        MethodReference M(MethodDefinition d){var r=new MethodReference(d.Name,R(d.ReturnType),R(d.DeclaringType)){HasThis=false};
            foreach(var p in d.Parameters)r.Parameters.Add(new ParameterDefinition(R(p.ParameterType)));return r;}
        var owner=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public,caller.TypeSystem.Object);caller.Types.Add(owner);
        FieldDefinition F(string n,TypeReference t){var f=new FieldDefinition(n,FieldAttributes.Public,R(t));owner.Fields.Add(f);return f;}
        var source=F("Src",tx);var dest=F("Dst",rt);var material=F("Mat",mat);var other=F("Other",mat);
        var opaque=new MethodReference("Opaque",caller.TypeSystem.Void,owner){HasThis=false};
        MethodDefinition Demo(params Instruction[] body) {
            var f=new MethodDefinition("Synthetic"+owner.Methods.Count,MethodAttributes.Public,caller.TypeSystem.Void);owner.Methods.Add(f);
            f.Parameters.Add(new ParameterDefinition(R(tx)));f.Body.Variables.Add(new VariableDefinition(R(tx)));
            foreach(var i in body)f.Body.Instructions.Add(i);f.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));return f;
        }
        Instruction T()=>Instruction.Create(OpCodes.Ldarg_0);
        Instruction A()=>Instruction.Create(OpCodes.Ldarg_1);
        Instruction N()=>Instruction.Create(OpCodes.Ldnull);
        Instruction L(FieldDefinition f)=>Instruction.Create(OpCodes.Ldfld,f);
        Instruction C(MethodDefinition d)=>Instruction.Create(OpCodes.Call,M(d));
        Instruction P()=>Instruction.Create(OpCodes.Ldc_I4_2);
        Row Check(MethodDefinition m)=>Trace(m,m.Body.Instructions.Count-2,material,"pass_2",core);
        void Need(bool ok){if(!ok)throw new InvalidOperationException("texture_origin_control");}
        var e=Check(Demo(T(),L(source),T(),L(dest),T(),L(material),P(),C(b4)));
        Need(e==new Row("this_texture_field","explicit_this_texture_field","not_applicable","reproduced"));
        var a=Check(Demo(T(),L(dest),C(set),A(),T(),L(material),P(),C(b3)));
        Need(a==new Row("texture_argument","no_explicit_destination","set_active_this_texture_field","reproduced"));
        var bad=Check(Demo(T(),L(dest),C(set),Instruction.Create(OpCodes.Call,opaque),A(),T(),L(material),P(),C(b3)));
        Need(bad.Setter=="invalidated_by_call");
        Need(Check(Demo(N(),T(),L(dest),T(),L(material),P(),C(b4))).Source=="null");
        Need(Check(Demo(A(),T(),L(other),P(),C(b3))).Status=="material_not_reproduced");
        var call=C(b3);var branch=Demo(A(),T(),L(material),P(),call);
        branch.Body.Instructions.Add(Instruction.Create(OpCodes.Br,call));
        Need(Trace(branch,4,material,"pass_2",core).Status!="reproduced");
        Need(Check(Demo(A(),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldloc_0),T(),L(material),P(),C(b3))).Source=="texture_argument");
        Need(Check(Demo(Instruction.Create(OpCodes.Ldloc_0),T(),L(material),P(),C(b3))).Source=="unknown");
        Need(Check(Demo(N(),C(get),T(),L(material),P(),C(b4))).Target=="explicit_texture_api_result");
        Need(Check(Demo(A(),T(),L(material),Instruction.Create(OpCodes.Ldc_I4_3),C(b3))).Status=="pass_not_reproduced");
        Console.WriteLine("GT_SPECTRUM_BLIT_TEXTURE_FLOW_10_CONTROLS_PASS");
    }
}
