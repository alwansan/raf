// Exact own-module producer definitions and conservative return-site provenance.
// A classified return site is not a proof that the path executes or that two
// field declarations refer to the same live object.
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class SpectrumProducerReturnFlow
{
    internal sealed record Row(string Status,int ReturnSites,int FieldReturns,int NullReturns,int CallReturns,int ArgumentReturns,int UnknownReturns,int Branches,int TextureFieldStores);
    internal sealed record PrivateResult(Row Summary,MethodDefinition? Definition,FieldDefinition[] Fields);
    private static bool InCore(TypeReference t,AssemblyDefinition core)=>t.Scope is AssemblyNameReference a?
        a.FullName==core.Name.FullName:t.Scope is ModuleDefinition m&&m.Assembly==core;
    private static bool Texture(TypeReference t,AssemblyDefinition core)=>InCore(t,core)&&t.FullName is
        "UnityEngine.Texture" or "UnityEngine.RenderTexture" or "UnityEngine.Texture2D" or "UnityEngine.Texture2DArray" or
        "UnityEngine.Texture3D" or "UnityEngine.Cubemap" or "UnityEngine.CubemapArray";
    private static MethodDefinition? Own(MethodReference? m,ModuleDefinition owner) {
        if(m==null||m is GenericInstanceMethod||m.HasGenericParameters||m.DeclaringType.Scope is not ModuleDefinition mod||mod!=owner)return null;
        try{var d=m.Resolve();return d?.Module==owner?d:null;}
        catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    private static FieldDefinition? OwnField(FieldReference f,ModuleDefinition owner) {
        if(f.DeclaringType.Scope is not ModuleDefinition mod||mod!=owner)return null;
        try{var d=f.Resolve();return d?.Module==owner?d:null;}
        catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    private readonly record struct V(string Kind,FieldDefinition? Field=null);
    private static readonly V Unknown=new("unknown");
    private static V[] Pop(List<V> s,int n) {
        if(n<0||n>64)throw new InvalidOperationException("return_flow_budget");
        if(s.Count<n)s.InsertRange(0,Enumerable.Repeat(Unknown,n-s.Count));
        var a=s.GetRange(s.Count-n,n).ToArray();s.RemoveRange(s.Count-n,n);return a;
    }
    private static bool Count(string n,string z,out int c) {
        c=0;if(n==z)return true;if(n is "Varpop" or "Varpush" or "PopAll")return false;
        c=n.Split('_',StringSplitOptions.RemoveEmptyEntries).Length;return c is >=1 and <=3;
    }
    private static int Local(Instruction i)=>i.OpCode.Code switch {
        Code.Ldloc_0 or Code.Stloc_0=>0,Code.Ldloc_1 or Code.Stloc_1=>1,
        Code.Ldloc_2 or Code.Stloc_2=>2,Code.Ldloc_3 or Code.Stloc_3=>3,
        Code.Ldloc or Code.Ldloc_S or Code.Stloc or Code.Stloc_S or Code.Ldloca or Code.Ldloca_S when i.Operand is VariableDefinition v=>v.Index,_=>-1
    };
    private static bool Load(Instruction i)=>i.OpCode.Code is Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloc or Code.Ldloc_S;
    private static bool Store(Instruction i)=>i.OpCode.Code is Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3 or Code.Stloc or Code.Stloc_S;
    private static int Arg(MethodDefinition m,Instruction i)=>i.OpCode.Code switch {
        Code.Ldarg_0=>0,Code.Ldarg_1=>1,Code.Ldarg_2=>2,Code.Ldarg_3=>3,
        Code.Ldarg or Code.Ldarg_S when i.Operand is ParameterDefinition p=>p.Index+(m.HasThis?1:0),_=>-1
    };
    private static bool Boundary(Instruction i)=>i.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw
        ||i.OpCode.Code is Code.Leave or Code.Leave_S or Code.Endfinally;
    private static V ReturnOperand(MethodDefinition m,int end,HashSet<Instruction> entries,AssemblyDefinition core,HashSet<int> addressed) {
        var il=m.Body.Instructions;int start=0;
        for(int i=0;i<=end;i++){if(entries.Contains(il[i]))start=i;if(i<end&&Boundary(il[i]))start=i+1;}
        var s=new List<V>();var locals=new Dictionary<int,V>();
        for(int i=start;i<end;i++) {
            var op=il[i];if(Boundary(op))return Unknown;
            if(op.OpCode.Code==Code.Nop)continue;
            if(op.OpCode.Code==Code.Ldnull)s.Add(new("null"));
            else if(Arg(m,op) is int a&&a>=0) {
                if(m.HasThis&&a==0)s.Add(new("this"));
                else {int index=a-(m.HasThis?1:0);s.Add(index>=0&&index<m.Parameters.Count&&Texture(m.Parameters[index].ParameterType,core)?new("argument"):Unknown);}
            }
            else if(Load(op))s.Add(locals.GetValueOrDefault(Local(op),Unknown));
            else if(Store(op)){int k=Local(op);var v=Pop(s,1)[0];locals[k]=addressed.Contains(k)?Unknown:v;}
            else if(op.OpCode.Code is Code.Ldloca or Code.Ldloca_S){locals[Local(op)]=Unknown;s.Add(Unknown);}
            else if(op.OpCode.Code==Code.Dup){var v=Pop(s,1)[0];s.Add(v);s.Add(v);}
            else if(op.OpCode.Code is Code.Ldfld or Code.Ldsfld) {
                var recv=op.OpCode.Code==Code.Ldfld?Pop(s,1)[0]:new V("static");
                var f=op.Operand is FieldReference fr?OwnField(fr,m.Module):null;
                s.Add(f!=null&&Texture(f.FieldType,core)&&(recv.Kind is "this" or "static")?new("field",f):Unknown);
            }
            else if(op.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj) {
                if(op.Operand is not MethodReference call)return Unknown;
                Pop(s,call.Parameters.Count+(call.HasThis&&op.OpCode.Code!=Code.Newobj?1:0));
                if(op.OpCode.Code==Code.Newobj)s.Add(Texture(call.DeclaringType,core)?new("call"):Unknown);
                else if(call.ReturnType.FullName!="System.Void")s.Add(Texture(call.ReturnType,core)?new("call"):Unknown);
            }
            else {
                if(!Count(op.OpCode.StackBehaviourPop.ToString(),"Pop0",out int pops)||!Count(op.OpCode.StackBehaviourPush.ToString(),"Push0",out int pushes))return Unknown;
                Pop(s,pops);for(int j=0;j<pushes;j++)s.Add(Unknown);
            }
        }
        return s.Count==1?s[0]:Unknown;
    }
    internal static PrivateResult Inspect(MethodReference? call,ModuleDefinition owner,AssemblyDefinition core) {
        PrivateResult Fail(string reason,MethodDefinition? d=null)=>new(new Row(reason,0,0,0,0,0,0,0,0),d,Array.Empty<FieldDefinition>());
        if(call==null)return Fail("not_call");
        var m=Own(call,owner);if(m==null)return Fail("definition_unresolved");
        if(!Texture(m.ReturnType,core)||!m.HasBody||m.Body.Instructions.Count>4096||m.Body.ExceptionHandlers.Count>0)return Fail("body_unsupported",m);
        var il=m.Body.Instructions;var entries=new HashSet<Instruction>();
        foreach(var op in il) {
            if(op.Operand is Instruction t)entries.Add(t);
            if(op.Operand is Instruction[] ts)foreach(var t2 in ts)entries.Add(t2);
        }
        var addressed=il.Where(i=>i.OpCode.Code is Code.Ldloca or Code.Ldloca_S).Select(Local).ToHashSet();
        var vals=new List<V>();
        for(int i=0;i<il.Count;i++)if(il[i].OpCode.Code==Code.Ret)vals.Add(ReturnOperand(m,i,entries,core,addressed));
        int branches=il.Count(i=>i.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch);
        int stores=il.Count(i=>i.OpCode.Code is Code.Stfld or Code.Stsfld&&i.Operand is FieldReference f&&Texture(f.FieldType,core));
        int C(string k)=>vals.Count(v=>v.Kind==k);
        var fields=vals.Where(v=>v.Kind=="field"&&v.Field!=null).Select(v=>v.Field!).Distinct().ToArray();
        return new(new Row(vals.Count==0?"no_return_sites":"observed_return_sites",vals.Count,C("field"),C("null"),C("call"),C("argument"),C("unknown"),branches,stores),m,fields);
    }
    internal static string[][] MethodGroups(IEnumerable<(string Slot,MethodDefinition Method)> slots)=>
        slots.GroupBy(x=>x.Method).Select(g=>g.Select(x=>x.Slot).OrderBy(x=>x,StringComparer.Ordinal).ToArray()).OrderBy(g=>g[0],StringComparer.Ordinal).ToArray();
    internal static void SelfTest() {
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,0,0,0)),"UnityEngine.CoreModule",ModuleKind.Dll);
        using var game=ModuleDefinition.CreateModule("SyntheticGame",ModuleKind.Dll);
        var ar=new AssemblyNameReference(core.Name.Name,core.Name.Version);
        var tx=new TypeReference("UnityEngine","Texture",game,ar);
        var t=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public,game.TypeSystem.Object);game.Types.Add(t);
        var f=new FieldDefinition("A",FieldAttributes.Public,tx);t.Fields.Add(f);
        MethodDefinition M(params Instruction[] il) {var m=new MethodDefinition("M"+t.Methods.Count,MethodAttributes.Public,tx);t.Methods.Add(m);m.Parameters.Add(new ParameterDefinition(tx));m.Body.Variables.Add(new VariableDefinition(tx));foreach(var x in il)m.Body.Instructions.Add(x);return m;}
        Instruction A()=>Instruction.Create(OpCodes.Ldarg_0);
        Instruction L()=>Instruction.Create(OpCodes.Ldfld,f);
        Instruction R()=>Instruction.Create(OpCodes.Ret);
        PrivateResult I(MethodDefinition m)=>Inspect(m,game,core);
        void Need(bool ok){if(!ok)throw new InvalidOperationException("producer_return_control");}
        var one=M(A(),L(),R());Need(I(one).Summary.FieldReturns==1&&I(one).Fields.Single()==f);
        Need(I(M(Instruction.Create(OpCodes.Ldarg_1),R())).Summary.ArgumentReturns==1);
        Need(I(M(Instruction.Create(OpCodes.Ldnull),R())).Summary.NullReturns==1);
        Need(I(M(A(),L(),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldloc_0),R())).Summary.FieldReturns==1);
        var target=R();var br=M(A(),L(),Instruction.Create(OpCodes.Br,target),target);
        Need(I(br).Summary.UnknownReturns==1);
        Need(I(M(Instruction.Create(OpCodes.Ldloc_0),R())).Summary.UnknownReturns==1);
        Need(I(M(A(),Instruction.Create(OpCodes.Call,one),R())).Summary.CallReturns==1);
        Need(MethodGroups(new[]{("pass_0",one),("pass_1",one),("pass_2",br)}).Length==2);
        Console.WriteLine("GT_SPECTRUM_PRODUCER_RETURN_8_CONTROLS_PASS");
    }
}
