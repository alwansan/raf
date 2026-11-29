// Original CoreModule producer and public-wrapper identity census.
// Only allowed public API names and declaration equality groups are reported;
// no original code, identifiers of game fields, or runtime behavior is exported.
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class SpectrumBlitResourceIdentity
{
    internal sealed record Wrapper(string Status,string Source,string Destination,string Material,string Pass,string[] BooleanFlags);
    private static bool InCore(TypeReference t,AssemblyDefinition core)=>t.Scope is AssemblyNameReference a?
        a.FullName==core.Name.FullName:t.Scope is ModuleDefinition m&&m.Assembly==core;
    private static bool SameType(TypeReference a,TypeReference b,AssemblyDefinition core) {
        if(a.FullName!=b.FullName||a.MetadataType!=b.MetadataType)return false;
        if(a.FullName.StartsWith("UnityEngine.",StringComparison.Ordinal))return InCore(a,core)&&InCore(b,core);
        return a.MetadataType is MetadataType.Void or MetadataType.Boolean or MetadataType.Int32 or MetadataType.Single or MetadataType.UInt32;
    }
    private static MethodDefinition? ResolveCore(MethodReference call,AssemblyDefinition core) {
        if(!InCore(call.DeclaringType,core)||call.HasGenericParameters||call is GenericInstanceMethod)return null;
        var type=core.MainModule.GetType(call.DeclaringType.FullName);
        if(type==null)return null;
        var matches=type.Methods.Where(d=>d.Name==call.Name&&d.HasThis==call.HasThis&&!d.HasGenericParameters&&
            SameType(call.ReturnType,d.ReturnType,core)&&d.Parameters.Count==call.Parameters.Count&&
            d.Parameters.Select((p,i)=>SameType(call.Parameters[i].ParameterType,p.ParameterType,core)).All(x=>x)).ToArray();
        return matches.Length==1?matches[0]:null;
    }
    internal static string Producer(MethodReference? call,ModuleDefinition owner,AssemblyDefinition core) {
        if(call==null)return "not_call";
        if(InCore(call.DeclaringType,core)) {
            var d=ResolveCore(call,core);
            if(d==null)return "core_definition_unresolved";
            if(d.IsPublic&&d.IsStatic&&d.Parameters.Count==0&&d.DeclaringType.FullName=="UnityEngine.Texture2D"&&
                d.ReturnType.FullName=="UnityEngine.Texture2D")
                return d.Name switch {
                    "get_blackTexture"=>"builtin_black_texture","get_whiteTexture"=>"builtin_white_texture",
                    "get_grayTexture"=>"builtin_gray_texture","get_normalTexture"=>"builtin_normal_texture",
                    "get_redTexture"=>"builtin_red_texture","get_linearGrayTexture"=>"builtin_linear_gray_texture",_=>"core_definition_other"};
            if(d.IsPublic&&d.DeclaringType.FullName=="UnityEngine.RenderTexture"&&d.ReturnType.FullName=="UnityEngine.RenderTexture")
                return d.Name switch {"GetTemporary"=>"render_texture_temporary","get_active"=>"render_texture_active",_=>"core_definition_other"};
            if(d.IsPublic&&d.DeclaringType.FullName=="UnityEngine.Material"&&d.Name=="GetTexture"&&d.ReturnType.FullName=="UnityEngine.Texture")
                return "material_get_texture";
            return "core_definition_other";
        }
        if(call.DeclaringType.Scope is ModuleDefinition m&&m==owner) {
            try {var d=call.Resolve();if(d!=null&&d.Module==owner)return "original_managed_definition";}
            catch(AssemblyResolutionException){}catch(ResolutionException){}
            return "original_managed_definition_unresolved";
        }
        return "other_assembly_unresolved";
    }
    // Labels are pass/slot only. Equal groups establish declaration equality,
    // never equality of the object receiver, instance, or current texture.
    internal static string[][] FieldGroups(IEnumerable<(string Slot,FieldDefinition Field)> slots)=>
        slots.GroupBy(x=>x.Field).Select(g=>g.Select(x=>x.Slot).OrderBy(x=>x,StringComparer.Ordinal).ToArray())
            .OrderBy(x=>x[0],StringComparer.Ordinal).ToArray();
    private static Wrapper Fail(string status)=>new(status,"unknown","unknown","unknown","unknown",Array.Empty<string>());
    private static int Arg(Instruction i)=>i.OpCode.Code switch {
        Code.Ldarg_0=>0,Code.Ldarg_1=>1,Code.Ldarg_2=>2,Code.Ldarg_3=>3,
        Code.Ldarg or Code.Ldarg_S when i.Operand is ParameterDefinition p=>p.Index,_=>-1
    };
    private static string Constant(Instruction i)=>i.OpCode.Code switch {
        Code.Ldc_I4_0=>"literal_0",Code.Ldc_I4_1=>"literal_1",Code.Ldc_I4_M1=>"literal_minus1",_=>"unknown"
    };
    internal static Wrapper Forward(MethodReference call,AssemblyDefinition core) {
        var d=ResolveCore(call,core);
        if(d==null||!d.IsPublic||!d.IsStatic||d.Name!="Blit"||d.DeclaringType.FullName!="UnityEngine.Graphics"||
            !d.HasBody||d.Body.ExceptionHandlers.Count!=0||d.Body.Instructions.Count>64)return Fail("wrapper_unresolved");
        if(d.Parameters.Count is not(3 or 4))return Fail("wrapper_signature_unresolved");
        int mat=d.Parameters.Count-2,pass=mat+1;
        var il=d.Body.Instructions.Where(x=>x.OpCode.Code!=Code.Nop).ToArray();
        if(il.Length<2||il[^1].OpCode.Code!=Code.Ret||il[^2].OpCode.Code!=Code.Call||
            il[^2].Operand is not MethodReference forward)return Fail("wrapper_not_straight_forward");
        var target=ResolveCore(forward,core);
        if(target==null||!target.IsStatic||target.DeclaringType!=d.DeclaringType||
            target.ReturnType.FullName!="System.Void"||target.Parameters.Count!=il.Length-2||target==d)
            return Fail("wrapper_callee_unresolved");
        var args=new List<string>();
        for(int i=0;i<il.Length-2;i++) {
            var op=il[i];int n=Arg(op);
            if(n>=0&&n<d.Parameters.Count)args.Add("argument_"+n);
            else if(op.OpCode.Code==Code.Ldnull)args.Add("null");
            else if(Constant(op)!="unknown")args.Add(Constant(op));
            else return Fail("wrapper_operand_unresolved");
        }
        int Unique(string type,string? name=null) {
            var ix=target.Parameters.Select((p,i)=>(p,i)).Where(x=>x.p.ParameterType.FullName==type&&(name==null||x.p.Name==name)).ToArray();
            return ix.Length==1?ix[0].i:-1;
        }
        int s=Unique("UnityEngine.Texture"),t=Unique("UnityEngine.RenderTexture"),m=Unique("UnityEngine.Material"),p=Unique("System.Int32","pass");
        if(s<0||t<0||m<0||p<0||args[s]!="argument_0"||args[m]!="argument_"+mat||args[p]!="argument_"+pass||
            (args[t]!="null"&&(d.Parameters.Count!=4||args[t]!="argument_1")))
            return Fail("wrapper_semantic_operands_unresolved");
        var flags=target.Parameters.Select((v,i)=>(v,i)).Where(x=>x.v.ParameterType.MetadataType==MetadataType.Boolean)
            .Select(x=>args[x.i] switch {"literal_0"=>"false","literal_1"=>"true",_=>"unknown"}).ToArray();
        return new("forwarded_managed_call","source_argument",args[t]=="null"?"null_literal":"destination_argument",
            "material_argument","pass_argument",flags);
    }
    internal static void SelfTest() {
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,0,0,0)),"UnityEngine.CoreModule",ModuleKind.Dll);
        var cm=core.MainModule;
        TypeDefinition D(string n){var t=new TypeDefinition("UnityEngine",n,TypeAttributes.Public,cm.TypeSystem.Object);cm.Types.Add(t);return t;}
        var tx=D("Texture");var rt=D("RenderTexture");var mat=D("Material");var tex2=D("Texture2D");var g=D("Graphics");
        MethodDefinition Def(TypeDefinition type,string name,TypeReference ret,params (string,TypeReference)[] ps){
            var d=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,ret);
            foreach(var p in ps)d.Parameters.Add(new ParameterDefinition(p.Item1,ParameterAttributes.None,p.Item2));type.Methods.Add(d);return d;
        }
        var white=Def(tex2,"get_whiteTexture",tex2);var black=Def(tex2,"get_blackTexture",tex2);
        var dst=Def(g,"PrivateForward",cm.TypeSystem.Void,("source",tx),("dest",rt),("mat",mat),("pass",cm.TypeSystem.Int32),("setRT",cm.TypeSystem.Boolean));
        var b3=Def(g,"Blit",cm.TypeSystem.Void,("source",tx),("mat",mat),("pass",cm.TypeSystem.Int32));
        var b4=Def(g,"Blit",cm.TypeSystem.Void,("source",tx),("dest",rt),("mat",mat),("pass",cm.TypeSystem.Int32));
        void Body(MethodDefinition m,bool explicitDest) {
            foreach(var i in new[]{Instruction.Create(OpCodes.Ldarg_0),explicitDest?Instruction.Create(OpCodes.Ldarg_1):Instruction.Create(OpCodes.Ldnull),
                explicitDest?Instruction.Create(OpCodes.Ldarg_2):Instruction.Create(OpCodes.Ldarg_1),
                explicitDest?Instruction.Create(OpCodes.Ldarg_3):Instruction.Create(OpCodes.Ldarg_2),
                explicitDest?Instruction.Create(OpCodes.Ldc_I4_1):Instruction.Create(OpCodes.Ldc_I4_0),
                Instruction.Create(OpCodes.Call,dst),Instruction.Create(OpCodes.Ret)})m.Body.Instructions.Add(i);
        }
        Body(b3,false);Body(b4,true);
        void Need(bool x){if(!x)throw new InvalidOperationException("resource_identity_control");}
        Need(Producer(white,cm,core)=="builtin_white_texture");
        Need(Producer(black,cm,core)=="builtin_black_texture");
        Need(Producer(null,cm,core)=="not_call");
        Need(Forward(b3,core).Destination=="null_literal"&&Forward(b3,core).BooleanFlags.SequenceEqual(new[]{"false"}));
        Need(Forward(b4,core).Destination=="destination_argument"&&Forward(b4,core).BooleanFlags.SequenceEqual(new[]{"true"}));
        b3.Body.Instructions[1]=Instruction.Create(OpCodes.Ldarg_1);
        Need(Forward(b3,core).Status!="forwarded_managed_call");
        var f=new FieldDefinition("A",FieldAttributes.Public,tx);var f2=new FieldDefinition("B",FieldAttributes.Public,tx);
        var groups=FieldGroups(new[]{("pass_0_target",f),("pass_3_source",f),("pass_1_target",f2)});
        Need(groups.Length==2&&groups[0].SequenceEqual(new[]{"pass_0_target","pass_3_source"})&&groups[1].Length==1);
        var spoof=new MethodReference("get_whiteTexture",tex2,new TypeReference("UnityEngine","Texture2D",cm,new AssemblyNameReference("Other",new Version(1,0)))){HasThis=false};
        Need(Producer(spoof,cm,core)=="other_assembly_unresolved");
        Console.WriteLine("GT_SPECTRUM_BLIT_RESOURCE_IDENTITY_8_CONTROLS_PASS");
    }
}
