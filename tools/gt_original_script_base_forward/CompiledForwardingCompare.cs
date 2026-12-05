// Strict source-free controls for the next independent compiled IL comparison.
// Scope: direct constructor prefix and base call only, never entire body parity.
using System;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static partial class Program
{
    // Across independent builds, self-assembly scopes may have distinct full
    // assembly identities. Admit only each side's authenticated self module
    // as a paired role, not external references with a coincident name.
    private static bool PairedNamed(TypeReference a,TypeReference b,ModuleDefinition left,ModuleDefinition right)
    {
        a=a.GetElementType();b=b.GetElementType();
        if(a.FullName!=b.FullName)return false;
        bool x=ReferenceEquals(a.Scope,left),y=ReferenceEquals(b.Scope,right);
        if(x||y)return x&&y&&left.Assembly.Name.Name==right.Assembly.Name.Name;
        return ScopeIdentity(a)!=null&&ScopeIdentity(a)==ScopeIdentity(b);
    }
    private static bool PairedType(TypeReference a,TypeReference b,ModuleDefinition left,ModuleDefinition right,int depth=0)
    {
        if(depth>16)return false;
        if(a is GenericParameter||b is GenericParameter)
            return a is GenericParameter ga&&b is GenericParameter gb&&ga.Type==GenericParameterType.Type&&gb.Type==GenericParameterType.Type&&
                ga.Position==gb.Position&&ga.Owner is TypeReference oa&&gb.Owner is TypeReference ob&&PairedNamed(oa,ob,left,right);
        if(a is GenericInstanceType||b is GenericInstanceType)
            return a is GenericInstanceType ia&&b is GenericInstanceType ib&&PairedNamed(ia.ElementType,ib.ElementType,left,right)&&
                ia.GenericArguments.Count==ib.GenericArguments.Count&&ia.GenericArguments.Count<=128&&
                ia.GenericArguments.Zip(ib.GenericArguments,(x,y)=>PairedType(x,y,left,right,depth+1)).All(x=>x);
        if(a is TypeSpecification||b is TypeSpecification)return false;
        return a.MetadataType==b.MetadataType&&PairedNamed(a,b,left,right);
    }
    private sealed record PrefixProof(MethodReference Call,int[] Arguments);
    private static PrefixProof? DirectPrefix(MethodDefinition m)
    {
        if(!m.IsConstructor||m.IsStatic||!m.HasThis||!m.HasBody||m.DeclaringType.BaseType==null||
           m.Parameters.Count==0||m.Parameters.Count>128||m.Body.Instructions.Count>200000||m.Body.ExceptionHandlers.Count!=0)return null;
        var hits=m.Body.Instructions.Where(i=>i.OpCode.Code==Code.Call&&i.Operand is MethodReference c&&c.Name==".ctor"&&
            ExactType(c.DeclaringType,m.DeclaringType.BaseType)).Take(2).ToArray();
        if(hits.Length!=1)return null;
        var call=(MethodReference)hits[0].Operand;
        if(!call.HasThis||call.ExplicitThis||call.HasGenericParameters||call.ReturnType.MetadataType!=MetadataType.Void||
           call.Parameters.Count!=m.Parameters.Count)return null;
        var prefix=m.Body.Instructions.TakeWhile(i=>i!=hits[0]).ToArray();
        if(prefix.Length==0||prefix.Length>256)return null;
        var covered=new HashSet<Instruction>(prefix){hits[0]};
        if(m.Body.Instructions.Any(i=>(i.Operand is Instruction b&&covered.Contains(b))||
            (i.Operand is Instruction[] bs&&bs.Any(covered.Contains))))return null;
        var args=new List<int>();
        foreach(var i in prefix)
        {
            if(i.OpCode.Code==Code.Nop)continue;
            int n=ArgumentIndex(m,i);if(n<0||n>m.Parameters.Count)return null;args.Add(n);
        }
        if(args.Count!=call.Parameters.Count+1||args[0]!=0)return null;
        for(int j=0;j<call.Parameters.Count;j++)
        {
            int n=args[j+1];var t=BoundParameter(call,j);
            if(n<=0||n>m.Parameters.Count||t==null||!ExactType(m.Parameters[n-1].ParameterType,t))return null;
        }
        return new PrefixProof(call,args.ToArray());
    }
    private static bool PairedMethodSignature(MethodDefinition a,MethodDefinition b)
    {
        var l=a.Module;var r=b.Module;
        return a.Name==b.Name&&a.IsConstructor&&b.IsConstructor&&a.HasThis==b.HasThis&&a.IsStatic==b.IsStatic&&
            a.CallingConvention==b.CallingConvention&&a.GenericParameters.Count==0&&b.GenericParameters.Count==0&&
            PairedType(a.DeclaringType,b.DeclaringType,l,r)&&PairedType(a.ReturnType,b.ReturnType,l,r)&&
            a.Parameters.Count==b.Parameters.Count&&a.Parameters.Zip(b.Parameters,(x,y)=>
                x.Name==y.Name&&x.IsIn==y.IsIn&&x.IsOut==y.IsOut&&PairedType(x.ParameterType,y.ParameterType,l,r)).All(x=>x);
    }
    private static bool PairedForwardingPrefix(MethodDefinition a,MethodDefinition b)
    {
        if(!PairedMethodSignature(a,b))return false;
        var x=DirectPrefix(a);var y=DirectPrefix(b);
        if(x==null||y==null||!x.Arguments.SequenceEqual(y.Arguments))return false;
        var l=a.Module;var r=b.Module;var c=x.Call;var d=y.Call;
        return c.Name==d.Name&&c.HasThis==d.HasThis&&c.ExplicitThis==d.ExplicitThis&&c.CallingConvention==d.CallingConvention&&
            PairedType(c.DeclaringType,d.DeclaringType,l,r)&&PairedType(c.ReturnType,d.ReturnType,l,r)&&
            c.Parameters.Count==d.Parameters.Count&&c.Parameters.Zip(d.Parameters,(p,q)=>PairedType(p.ParameterType,q.ParameterType,l,r)).All(v=>v);
    }
    private static void CompiledForwardingSelftest()
    {
        MethodDefinition Make(AssemblyDefinition a)
        {
            var m=a.MainModule;
            var p=new TypeDefinition("N","P\x60"+"1",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,m.TypeSystem.Object);
            m.Types.Add(p);var gp=new GenericParameter("T",p);p.GenericParameters.Add(gp);
            var t=new GenericInstanceType(p);t.GenericArguments.Add(m.TypeSystem.Single);
            var c=new TypeDefinition("N","C",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,t);m.Types.Add(c);
            var f=new MethodDefinition(".ctor",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.SpecialName|Mono.Cecil.MethodAttributes.RTSpecialName,m.TypeSystem.Void);c.Methods.Add(f);
            f.Parameters.Add(new ParameterDefinition("x",Mono.Cecil.ParameterAttributes.None,m.TypeSystem.Single));
            f.Parameters.Add(new ParameterDefinition("y",Mono.Cecil.ParameterAttributes.None,m.TypeSystem.Single));
            var call=new MethodReference(".ctor",m.TypeSystem.Void,t){HasThis=true};
            call.Parameters.Add(new ParameterDefinition(m.TypeSystem.Single));call.Parameters.Add(new ParameterDefinition(gp));
            var il=f.Body.GetILProcessor();il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldarg_1);il.Emit(OpCodes.Ldarg_2);il.Emit(OpCodes.Call,call);il.Emit(OpCodes.Ret);
            return f;
        }
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Synthetic",new Version(1,0)),"Synthetic",ModuleKind.Dll);
        using var b=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Synthetic",new Version(2,0)),"Synthetic",ModuleKind.Dll);
        var x=Make(a);var y=Make(b);var il=y.Body.GetILProcessor();var load=y.Body.Instructions[2];var call=y.Body.Instructions[3];
        Need(PairedForwardingPrefix(x,y));
        var nop=Instruction.Create(OpCodes.Nop);il.InsertBefore(load,nop);Need(PairedForwardingPrefix(x,y));il.Remove(nop);
        load.OpCode=OpCodes.Ldarg_S;load.Operand=y.Parameters[1];Need(PairedForwardingPrefix(x,y));load.OpCode=OpCodes.Ldarg_2;load.Operand=null;
        load.OpCode=OpCodes.Ldarg_1;Need(!PairedForwardingPrefix(x,y));load.OpCode=OpCodes.Ldarg_2;
        var branch=Instruction.Create(OpCodes.Br,load);il.InsertBefore(y.Body.Instructions[0],branch);Need(!PairedForwardingPrefix(x,y));il.Remove(branch);
        y.Parameters[1].Name="renamed";Need(!PairedForwardingPrefix(x,y));y.Parameters[1].Name="y";
        y.Parameters[1].ParameterType=b.MainModule.TypeSystem.Double;Need(!PairedForwardingPrefix(x,y));y.Parameters[1].ParameterType=b.MainModule.TypeSystem.Single;
        var c=(MethodReference)call.Operand;var t=(GenericInstanceType)c.DeclaringType;
        t.GenericArguments[0]=b.MainModule.TypeSystem.Double;Need(!PairedForwardingPrefix(x,y));t.GenericArguments[0]=b.MainModule.TypeSystem.Single;
        var external=new TypeReference("N","C",b.MainModule,new AssemblyNameReference("Other",new Version(2,0)));
        Need(!PairedType(x.DeclaringType,external,a.MainModule,b.MainModule));
        b.Name.Name="Other";Need(!PairedForwardingPrefix(x,y));b.Name.Name="Synthetic";
        Need(PairedForwardingPrefix(x,y));
        Console.WriteLine("GT_SCRIPT_COMPILED_FORWARDING_SELFTEST_PASS=11");
    }
}
