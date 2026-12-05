// Source-free diagnostic only. Never weakens DirectPrefix or PairedForwardingPrefix.
using System;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static partial class Program
{
    private sealed record PrefixDiagnostic(int ConstructorCalls,int ExactBaseCalls,int PrefixLength,
        int[] Categories,int SuffixArgumentCount,bool SuffixOrderExact,bool SuffixTypesExact,
        bool CallShapeExact,bool IncomingPrefixBranch,bool HasExceptionHandlers,bool StrictDirectPrefix);
    private static PrefixDiagnostic DiagnosePrefix(MethodDefinition m)
    {
        Need(m.IsConstructor&&m.HasBody&&m.HasThis&&m.DeclaringType.BaseType!=null&&
            m.Body.Instructions.Count<=200000&&m.Parameters.Count<=128);
        var baseType=m.DeclaringType.BaseType??throw new InvalidOperationException();
        var body=m.Body.Instructions;
        var calls=body.Where(i=>i.OpCode.Code==Code.Call&&i.Operand is MethodReference c&&c.Name==".ctor").ToArray();
        var hits=calls.Where(i=>ExactType(((MethodReference)i.Operand).DeclaringType,baseType)).ToArray();
        bool eh=m.Body.ExceptionHandlers.Count!=0;
        if(hits.Length!=1)return new(calls.Length,hits.Length,0,new int[9],0,false,false,false,false,eh,DirectPrefix(m)!=null);
        var hit=hits[0];var c=(MethodReference)hit.Operand;
        var prefix=body.TakeWhile(i=>i!=hit).ToArray();
        var covered=new HashSet<Instruction>(prefix){hit};
        bool branch=body.Any(i=>(i.Operand is Instruction b&&covered.Contains(b))||
            (i.Operand is Instruction[] bs&&bs.Any(covered.Contains)));
        int[] cats=new int[9];
        foreach(var i in prefix)
        {
            var k=i.OpCode.Code;var name=i.OpCode.Name;
            int cat=k==Code.Nop?0:ArgumentIndex(m,i)>=0?1:
                k==Code.Stfld||k==Code.Stsfld?2:
                k==Code.Ldfld||k==Code.Ldflda||k==Code.Ldsfld||k==Code.Ldsflda?3:
                name.StartsWith("ldc.",StringComparison.Ordinal)||k==Code.Ldnull?4:
                k==Code.Call||k==Code.Callvirt||k==Code.Newobj?5:
                name.StartsWith("ldloc",StringComparison.Ordinal)||name.StartsWith("stloc",StringComparison.Ordinal)?6:
                i.Operand is Instruction||i.Operand is Instruction[]?7:8;
            cats[cat]++;
        }
        // Only the final contiguous nop/ldarg sequence; earlier instructions
        // may change stack or fields. Never treat this as equivalent execution.
        var rev=new List<int>();
        for(int j=prefix.Length-1;j>=0;j--)
        {
            var i=prefix[j];if(i.OpCode.Code==Code.Nop)continue;
            int n=ArgumentIndex(m,i);if(n<0||n>m.Parameters.Count)break;rev.Add(n);
        }
        rev.Reverse();
        bool shape=c.HasThis&&!c.ExplicitThis&&!c.HasGenericParameters&&c.ReturnType.MetadataType==MetadataType.Void&&
            c.Parameters.Count==m.Parameters.Count;
        bool order=shape&&rev.SequenceEqual(Enumerable.Range(0,m.Parameters.Count+1));
        bool types=shape&&rev.Count==c.Parameters.Count+1&&rev[0]==0;
        if(types)
            for(int j=0;j<c.Parameters.Count;j++)
            {
                int n=rev[j+1];var t=BoundParameter(c,j);
                if(n<=0||n>m.Parameters.Count||t==null||!ExactType(m.Parameters[n-1].ParameterType,t)){types=false;break;}
            }
        Need(cats.Sum()==prefix.Length);
        return new(calls.Length,hits.Length,prefix.Length,cats,rev.Count,order,types,shape,branch,eh,DirectPrefix(m)!=null);
    }
    private static void CompiledPrefixDiagnosticSelftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Synthetic",new Version(1,0)),"Synthetic",ModuleKind.Dll);
        var m=a.MainModule;
        var p=new TypeDefinition("N","P",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,m.TypeSystem.Object);m.Types.Add(p);
        var t=new TypeDefinition("N","C",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,p);m.Types.Add(t);
        var f=new MethodDefinition(".ctor",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.SpecialName|Mono.Cecil.MethodAttributes.RTSpecialName,m.TypeSystem.Void);t.Methods.Add(f);
        f.Parameters.Add(new ParameterDefinition("x",Mono.Cecil.ParameterAttributes.None,m.TypeSystem.Single));
        f.Parameters.Add(new ParameterDefinition("y",Mono.Cecil.ParameterAttributes.None,m.TypeSystem.Single));
        var c=new MethodReference(".ctor",m.TypeSystem.Void,p){HasThis=true};
        c.Parameters.Add(new ParameterDefinition(m.TypeSystem.Single));c.Parameters.Add(new ParameterDefinition(m.TypeSystem.Single));
        var il=f.Body.GetILProcessor();il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldarg_1);il.Emit(OpCodes.Ldarg_2);il.Emit(OpCodes.Call,c);il.Emit(OpCodes.Ret);
        var first=f.Body.Instructions[0];var load=f.Body.Instructions[2];var call=f.Body.Instructions[3];var ret=f.Body.Instructions[4];
        var q=DiagnosePrefix(f);Need(q.StrictDirectPrefix&&q.SuffixOrderExact&&q.SuffixTypesExact&&q.PrefixLength==3&&q.ExactBaseCalls==1);
        var field=new FieldDefinition("field",Mono.Cecil.FieldAttributes.Private,m.TypeSystem.Single);t.Fields.Add(field);
        var a0=Instruction.Create(OpCodes.Ldarg_0);var val=Instruction.Create(OpCodes.Ldc_R4,1f);var store=Instruction.Create(OpCodes.Stfld,field);
        il.InsertBefore(first,a0);il.InsertBefore(first,val);il.InsertBefore(first,store);
        q=DiagnosePrefix(f);Need(!q.StrictDirectPrefix&&q.SuffixOrderExact&&q.SuffixTypesExact&&q.Categories[2]==1&&q.Categories[4]==1&&q.PrefixLength==6);
        il.Remove(a0);il.Remove(val);il.Remove(store);
        load.OpCode=OpCodes.Ldarg_1;q=DiagnosePrefix(f);Need(!q.SuffixOrderExact&&q.SuffixTypesExact);load.OpCode=OpCodes.Ldarg_2;
        c.Parameters[1].ParameterType=m.TypeSystem.Double;q=DiagnosePrefix(f);Need(q.SuffixOrderExact&&!q.SuffixTypesExact);c.Parameters[1].ParameterType=m.TypeSystem.Single;
        var branch=Instruction.Create(OpCodes.Br,first);il.InsertBefore(ret,branch);
        q=DiagnosePrefix(f);Need(q.IncomingPrefixBranch&&!q.StrictDirectPrefix&&q.SuffixOrderExact);il.Remove(branch);
        var dup=Instruction.Create(OpCodes.Call,c);il.InsertBefore(ret,dup);
        q=DiagnosePrefix(f);Need(q.ExactBaseCalls==2&&!q.StrictDirectPrefix&&q.SuffixArgumentCount==0);il.Remove(dup);
        c.DeclaringType=m.TypeSystem.Object;q=DiagnosePrefix(f);Need(q.ConstructorCalls==1&&q.ExactBaseCalls==0&&!q.StrictDirectPrefix);c.DeclaringType=p;
        var nop=Instruction.Create(OpCodes.Nop);il.InsertBefore(load,nop);
        q=DiagnosePrefix(f);Need(q.StrictDirectPrefix&&q.Categories[0]==1&&q.SuffixOrderExact);il.Remove(nop);
        c.Parameters.RemoveAt(1);q=DiagnosePrefix(f);Need(!q.CallShapeExact&&!q.SuffixOrderExact&&!q.StrictDirectPrefix);
        Console.WriteLine("GT_SCRIPT_COMPILED_PREFIX_DIAGNOSTIC_SELFTEST_PASS=9");
    }
}
