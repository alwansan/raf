// Independent, conservative pass operand census for the exact source Material
// field already recovered by the Spectrum Shader.Find -> Material lineage.
// Only bounded aggregate pass categories leave the runner.
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class SpectrumBlitPassFlow
{
    internal sealed record Hit(int Index,string Category,string Shape="");
    private readonly record struct Value(bool Material,int? Int);
    private static readonly Value Unknown = new(false,null);
    private static bool Unity(TypeReference t) => t.Scope is AssemblyNameReference a &&
        (a.Name=="UnityEngine" || a.Name=="UnityEngine.CoreModule");
    private static bool Typed(TypeReference t,string n) => t.FullName==n && Unity(t);
    private static int? Literal(Instruction i) => i.OpCode.Code switch {
        Code.Ldc_I4_M1=>-1,Code.Ldc_I4_0=>0,Code.Ldc_I4_1=>1,Code.Ldc_I4_2=>2,
        Code.Ldc_I4_3=>3,Code.Ldc_I4_4=>4,Code.Ldc_I4_5=>5,Code.Ldc_I4_6=>6,
        Code.Ldc_I4_7=>7,Code.Ldc_I4_8=>8,
        Code.Ldc_I4 when i.Operand is int n=>n,
        Code.Ldc_I4_S when i.Operand is sbyte n=>n,_=>null
    };
    private static int LocalIndex(Instruction i) => i.OpCode.Code switch {
        Code.Ldloc_0 or Code.Stloc_0=>0,Code.Ldloc_1 or Code.Stloc_1=>1,
        Code.Ldloc_2 or Code.Stloc_2=>2,Code.Ldloc_3 or Code.Stloc_3=>3,
        Code.Ldloc or Code.Ldloc_S or Code.Stloc or Code.Stloc_S or Code.Ldloca or Code.Ldloca_S
            when i.Operand is VariableDefinition v=>v.Index,_=>-1
    };
    private static bool IsLoad(Instruction i)=>i.OpCode.Code is Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloc or Code.Ldloc_S;
    private static bool IsStore(Instruction i)=>i.OpCode.Code is Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3 or Code.Stloc or Code.Stloc_S;
    private static Value[] Take(List<Value> stack,int n) {
        if(n<0||n>64)throw new InvalidOperationException("stack_budget");
        if(stack.Count<n)stack.InsertRange(0,Enumerable.Repeat(Unknown,n-stack.Count));
        var r=stack.GetRange(stack.Count-n,n).ToArray();stack.RemoveRange(stack.Count-n,n);return r;
    }
    private static bool Count(string n,string empty,out int c) {
        c=0;if(n==empty)return true;if(n is "Varpop" or "Varpush" or "PopAll")return false;
        c=n.Split('_',StringSplitOptions.RemoveEmptyEntries).Length;return c is >=1 and <=3;
    }
    private static HashSet<Instruction> Entries(MethodDefinition m) {
        var e=new HashSet<Instruction>();
        foreach(var i in m.Body.Instructions) {
            if(i.Operand is Instruction t)e.Add(t);
            if(i.Operand is Instruction[] ts)foreach(var x in ts)e.Add(x);
        }
        foreach(var h in m.Body.ExceptionHandlers) {
            foreach(var x in new[]{h.TryStart,h.TryEnd,h.HandlerStart,h.HandlerEnd,h.FilterStart})
                if(x!=null)e.Add(x);
        }
        return e;
    }
    private static string? Classify(MethodReference m,Value[] a) {
        if(!Typed(m.DeclaringType,"UnityEngine.Graphics")||m.Name!="Blit"||m.HasThis||
           m.HasGenericParameters||m.ReturnType.FullName!="System.Void"||a.Length!=m.Parameters.Count)return null;
        var ps=m.Parameters.Select(p=>p.ParameterType).ToArray();
        var ids=Enumerable.Range(0,ps.Length).Where(i=>Typed(ps[i],"UnityEngine.Material")).ToArray();
        if(ids.Length!=1||!a[ids[0]].Material)return null;
        int mi=ids[0];
        // Explicitly recognize only the ordinary Graphics.Blit overloads.
        // Extra integer parameters may denote array depth slices, not pass.
        if(mi!=2||!Typed(ps[0],"UnityEngine.Texture")||!Typed(ps[1],"UnityEngine.RenderTexture"))return "unrecognized_overload";
        if(ps.Length==3)return "implicit_overload";
        if(ps.Length!=4||ps[3].FullName!="System.Int32")return "unrecognized_overload";
        int? v=a[3].Int;
        if(v==null)return "explicit_unknown";
        if(v==-1)return "explicit_all_passes";
        if(v>=0&&v<=6)return "pass_"+v.Value.ToString(System.Globalization.CultureInfo.InvariantCulture);
        return "explicit_out_of_range";
    }
    internal static IReadOnlyList<Hit> Trace(MethodDefinition m,int start,AssemblyDefinition? core=null) {
        var il=m.Body.Instructions;
        if(start<0||start>=il.Count||il[start].OpCode.Code is not (Code.Ldfld or Code.Ldsfld)||
           il[start].Operand is not FieldReference f||!Typed(f.FieldType,"UnityEngine.Material"))
            return Array.Empty<Hit>();
        var hits=new List<Hit>();var stack=new List<Value>{new(true,null)};
        var locals=new Dictionary<int,Value>();var entries=Entries(m);
        var addressTaken=il.Where(i=>i.OpCode.Code is Code.Ldloca or Code.Ldloca_S).Select(LocalIndex).ToHashSet();
        for(int i=start+1;i<il.Count&&i<=start+256;i++) {
            var op=il[i];
            if(entries.Contains(op)||op.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw||
               op.OpCode.Code is Code.Leave or Code.Leave_S or Code.Endfinally or Code.Ldloca or Code.Ldloca_S)
                break;
            if(op.OpCode.Code==Code.Nop)continue;
            if(Literal(op) is int n)stack.Add(new(false,n));
            else if(op.OpCode.Code==Code.Dup){var v=Take(stack,1)[0];stack.Add(v);stack.Add(v);}
            else if(IsLoad(op))stack.Add(locals.GetValueOrDefault(LocalIndex(op),Unknown));
            else if(IsStore(op)) {
                int k=LocalIndex(op);var v=Take(stack,1)[0];
                locals[k]=addressTaken.Contains(k)?Unknown:v;
            }
            else if(op.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj) {
                if(op.Operand is not MethodReference call)break;
                var a=Take(stack,call.Parameters.Count+((call.HasThis&&op.OpCode.Code!=Code.Newobj)?1:0));
                if(op.OpCode.Code!=Code.Newobj&&Classify(call,a) is string category) {
                    if(core==null)hits.Add(new(i,category));
                    else {
                        var exact=SpectrumBlitDefinition.Match(call,core,a.Select(v=>v.Int).ToArray());
                        hits.Add(new(i,exact.Category,exact.Shape));
                    }
                }
                if(op.OpCode.Code==Code.Newobj||call.ReturnType.FullName!="System.Void")stack.Add(Unknown);
            }
            else {
                if(!Count(op.OpCode.StackBehaviourPop.ToString(),"Pop0",out int pops)||
                   !Count(op.OpCode.StackBehaviourPush.ToString(),"Push0",out int pushes))break;
                Take(stack,pops);for(int j=0;j<pushes;j++)stack.Add(Unknown);
            }
            if(!stack.Any(x=>x.Material)&&!locals.Values.Any(x=>x.Material))break;
        }
        return hits;
    }
    internal static void SelfTest() {
        using var m=ModuleDefinition.CreateModule("SpectrumPassSynthetic",ModuleKind.Dll);
        var unity=new AssemblyNameReference("UnityEngine.CoreModule",new Version(0,0));
        TypeReference U(string n)=>new("UnityEngine",n,m,unity);
        var material=U("Material");var graphics=U("Graphics");var texture=U("Texture");var rt=U("RenderTexture");
        var owner=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public,m.TypeSystem.Object);m.Types.Add(owner);
        var field=new FieldDefinition("Only",FieldAttributes.Public|FieldAttributes.Static,material);owner.Fields.Add(field);
        MethodReference Blit(TypeReference type,bool explicitPass,bool extra=false) {
            var b=new MethodReference("Blit",m.TypeSystem.Void,type){HasThis=false};
            foreach(var t in new[]{texture,rt,material})b.Parameters.Add(new ParameterDefinition(t));
            if(explicitPass)b.Parameters.Add(new ParameterDefinition(m.TypeSystem.Int32));
            if(extra)b.Parameters.Add(new ParameterDefinition(m.TypeSystem.Int32));
            return b;
        }
        var call=Blit(graphics,true);var implicitCall=Blit(graphics,false);
        MethodDefinition Demo(params Instruction[] tail) {
            var f=new MethodDefinition("Synthetic"+owner.Methods.Count,MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Void);
            owner.Methods.Add(f);f.Body.Variables.Add(new VariableDefinition(m.TypeSystem.Int32));
            f.Body.Instructions.Add(Instruction.Create(OpCodes.Ldnull));f.Body.Instructions.Add(Instruction.Create(OpCodes.Ldnull));
            f.Body.Instructions.Add(Instruction.Create(OpCodes.Ldsfld,field));
            foreach(var i in tail)f.Body.Instructions.Add(i);f.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));return f;
        }
        void Need(bool ok){if(!ok)throw new InvalidOperationException("spectrum_pass_control");}
        Instruction C(MethodReference c)=>Instruction.Create(OpCodes.Call,c);
        Need(Trace(Demo(Instruction.Create(OpCodes.Ldc_I4_6),C(call)),2).Single().Category=="pass_6");
        Need(Trace(Demo(Instruction.Create(OpCodes.Ldc_I4_M1),C(call)),2).Single().Category=="explicit_all_passes");
        Need(Trace(Demo(Instruction.Create(OpCodes.Ldc_I4_7),C(call)),2).Single().Category=="explicit_out_of_range");
        Need(Trace(Demo(C(implicitCall)),2).Single().Category=="implicit_overload");
        Need(Trace(Demo(Instruction.Create(OpCodes.Ldloc_0),C(call)),2).Single().Category=="explicit_unknown");
        Need(Trace(Demo(Instruction.Create(OpCodes.Ldc_I4_3),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldloc_0),C(call)),2).Single().Category=="pass_3");
        Need(Trace(Demo(Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Ldc_I4_2),C(Blit(graphics,true,true))),2).Single().Category=="unrecognized_overload");
        var fake=new TypeReference("UnityEngine","Graphics",m,new AssemblyNameReference("Spoof",new Version(0,0)));
        Need(Trace(Demo(Instruction.Create(OpCodes.Ldc_I4_0),C(Blit(fake,true))),2).Count==0);
        var targeted=Instruction.Create(OpCodes.Ldc_I4_1);var branch=Demo(targeted,C(call));
        branch.Body.Instructions.Add(Instruction.Create(OpCodes.Br,targeted));
        Need(Trace(branch,2).Count==0);
        Need(Trace(Demo(Instruction.Create(OpCodes.Pop),Instruction.Create(OpCodes.Ldnull),Instruction.Create(OpCodes.Ldc_I4_1),C(call)),2).Count==0);
        Console.WriteLine("GT_SPECTRUM_BLIT_PASS_FLOW_10_CONTROLS_PASS");
    }
}
