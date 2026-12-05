// Count-only bounded entry-prefix slot classification. No literal values or private names emitted.
// Independent from DirectPrefix and PairedForwardingPrefix; never broadens strict acceptance.
using System;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static partial class Program
{
    // Kind: this=0, argument=1, i4=2, i8=3, r4=4, r8=5, null=6.
    // ArgRelation: N/A=0, same position=1, different position=2.
    // LiteralClass: N/A=0, zero=1, finite nonzero=2, nonfinite=3.
    // ArgumentTypeExact is metadata equality for argument loads ONLY.
    private sealed record PrefixSlot(int Kind,int ArgRelation,int LiteralClass,int ExpectedTypeCategory,bool ArgumentTypeExact);
    private static (int kind,int valueClass)? LiteralKind(Instruction i)
    {
        switch(i.OpCode.Code)
        {
            case Code.Ldc_I4_0:return (2,1);
            case Code.Ldc_I4_M1:case Code.Ldc_I4_1:case Code.Ldc_I4_2:case Code.Ldc_I4_3:
            case Code.Ldc_I4_4:case Code.Ldc_I4_5:case Code.Ldc_I4_6:case Code.Ldc_I4_7:case Code.Ldc_I4_8:return (2,2);
            case Code.Ldc_I4 when i.Operand is int n:return (2,n==0?1:2);
            case Code.Ldc_I4_S when i.Operand is sbyte n:return (2,n==0?1:2);
            case Code.Ldc_I8 when i.Operand is long n:return (3,n==0?1:2);
            case Code.Ldc_R4 when i.Operand is float f:return (4,!float.IsFinite(f)?3:f==0?1:2);
            case Code.Ldc_R8 when i.Operand is double d:return (5,!double.IsFinite(d)?3:d==0?1:2);
            case Code.Ldnull:return (6,0);
            default:return null;
        }
    }
    // Only a complete simple sequence of one stack-producing instruction per
    // call slot, with no branch/EH. Literal type compatibility is NOT asserted.
    private static PrefixSlot[]? ClassifyPrefixSlots(MethodDefinition m)
    {
        if(!m.IsConstructor||m.IsStatic||!m.HasThis||!m.HasBody||
           m.DeclaringType.BaseType is not TypeReference baseType||
           m.Parameters.Count==0||m.Parameters.Count>128||
           m.Body.Instructions.Count>200000||m.Body.ExceptionHandlers.Count!=0)return null;
        var body=m.Body.Instructions;
        var calls=body.Where(i=>i.OpCode.Code==Code.Call&&i.Operand is MethodReference c&&c.Name==".ctor").ToArray();
        var hits=calls.Where(i=>ExactType(((MethodReference)i.Operand).DeclaringType,baseType)).ToArray();
        if(hits.Length!=1)return null;
        var hit=hits[0];var call=(MethodReference)hit.Operand;
        if(!call.HasThis||call.ExplicitThis||call.HasGenericParameters||
           call.ReturnType.MetadataType!=MetadataType.Void||call.Parameters.Count!=m.Parameters.Count)return null;
        var prefix=body.TakeWhile(i=>i!=hit).ToArray();
        if(prefix.Length==0||prefix.Length>256)return null;
        var covered=new HashSet<Instruction>(prefix){hit};
        if(body.Any(i=>(i.Operand is Instruction b&&covered.Contains(b))||
            (i.Operand is Instruction[] bs&&bs.Any(covered.Contains))))return null;
        var producers=prefix.Where(i=>i.OpCode.Code!=Code.Nop).ToArray();
        if(producers.Length!=call.Parameters.Count+1||ArgumentIndex(m,producers[0])!=0)return null;
        var result=new List<PrefixSlot>{new(0,1,0,0,false)};
        for(int j=0;j<call.Parameters.Count;j++)
        {
            var expected=BoundParameter(call,j);
            if(expected is null||expected is GenericParameter||expected is TypeSpecification)return null;
            var i=producers[j+1];int arg=ArgumentIndex(m,i);
            if(arg>=0)
            {
                if(arg==0||arg>m.Parameters.Count)return null;
                result.Add(new(1,arg==j+1?1:2,0,ConcreteCategory(expected),ExactType(m.Parameters[arg-1].ParameterType,expected)));
            }
            else
            {
                var literal=LiteralKind(i);if(literal is null)return null;
                result.Add(new(literal.Value.kind,0,literal.Value.valueClass,ConcreteCategory(expected),false));
            }
        }
        return result.ToArray();
    }
    private static void CompiledPrefixSlotSelftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("SyntheticSlots",new Version(1,0)),"SyntheticSlots",ModuleKind.Dll);
        var mod=a.MainModule;
        var p=new TypeDefinition("N","P",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(p);
        var t=new TypeDefinition("N","C",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,p);mod.Types.Add(t);
        var f=new MethodDefinition(".ctor",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.SpecialName|Mono.Cecil.MethodAttributes.RTSpecialName,mod.TypeSystem.Void);t.Methods.Add(f);
        var types=new[]{mod.TypeSystem.Single,mod.TypeSystem.Int32,mod.TypeSystem.Object};
        foreach(var type in types)f.Parameters.Add(new ParameterDefinition(type));
        var c=new MethodReference(".ctor",mod.TypeSystem.Void,p){HasThis=true};
        foreach(var type in types)c.Parameters.Add(new ParameterDefinition(type));
        var il=f.Body.GetILProcessor();
        il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldarg_1);il.Emit(OpCodes.Ldarg_2);il.Emit(OpCodes.Ldarg_3);il.Emit(OpCodes.Call,c);il.Emit(OpCodes.Ret);
        var first=f.Body.Instructions[0];var x=f.Body.Instructions[1];var y=f.Body.Instructions[2];var z=f.Body.Instructions[3];var hit=f.Body.Instructions[4];var ret=f.Body.Instructions[5];
        PrefixSlot[] Get()=>ClassifyPrefixSlots(f)??throw new InvalidOperationException("slot_control_expected");
        int count=0;
        void Check(bool ok){count++;if(!ok){Console.Error.WriteLine("GT_SCRIPT_COMPILED_PREFIX_SLOT_SELFTEST_FAILED="+count);throw new InvalidOperationException("slot_control");}}
        var q=Get();
        Check(q.Length==4&&q[0].Kind==0&&q.Skip(1).All(s=>s.Kind==1&&s.ArgRelation==1&&s.ArgumentTypeExact)&&DirectPrefix(f)!=null);
        x.OpCode=OpCodes.Ldarg_2;q=Get();Check(q[1].ArgRelation==2&&!q[1].ArgumentTypeExact);x.OpCode=OpCodes.Ldarg_1;
        var v=Instruction.Create(OpCodes.Ldc_R4,0f);il.Replace(x,v);q=Get();
        Check(q[1].Kind==4&&q[1].LiteralClass==1&&!q[1].ArgumentTypeExact&&DirectPrefix(f)==null);
        var n=Instruction.Create(OpCodes.Ldc_I4_1);il.Replace(y,n);q=Get();Check(q[2].Kind==2&&q[2].LiteralClass==2);
        var nu=Instruction.Create(OpCodes.Ldnull);il.Replace(z,nu);q=Get();Check(q[3].Kind==6&&q[3].LiteralClass==0&&!q[3].ArgumentTypeExact);
        il.Replace(v,x);il.Replace(n,y);il.Replace(nu,z);
        Check(LiteralKind(Instruction.Create(OpCodes.Ldc_I4_S,(sbyte)0))==(2,1)&&LiteralKind(Instruction.Create(OpCodes.Ldc_I8,0L))==(3,1));
        Check(LiteralKind(Instruction.Create(OpCodes.Ldc_R8,double.NaN))==(5,3)&&LiteralKind(Instruction.Create(OpCodes.Ldc_R4,float.PositiveInfinity))==(4,3));
        var nop=Instruction.Create(OpCodes.Nop);il.InsertBefore(x,nop);Check(Get().Length==4);il.Remove(nop);
        var extra=Instruction.Create(OpCodes.Ldc_I4_0);il.InsertBefore(x,extra);Check(ClassifyPrefixSlots(f)==null);il.Remove(extra);
        var branch=Instruction.Create(OpCodes.Br,first);il.InsertBefore(ret,branch);Check(ClassifyPrefixSlots(f)==null);il.Remove(branch);
        var dup=Instruction.Create(OpCodes.Call,c);il.InsertBefore(ret,dup);Check(ClassifyPrefixSlots(f)==null);il.Remove(dup);
        first.OpCode=OpCodes.Ldarg_1;Check(ClassifyPrefixSlots(f)==null);first.OpCode=OpCodes.Ldarg_0;
        var unknown=Instruction.Create(OpCodes.Ldstr,"synthetic");il.Replace(x,unknown);Check(ClassifyPrefixSlots(f)==null);il.Replace(unknown,x);
        Check(DirectPrefix(f)!=null&&Get().Length==4&&f.Body.Instructions.Contains(hit));
        Console.WriteLine("GT_SCRIPT_COMPILED_PREFIX_SLOT_SELFTEST_PASS="+count);
    }
}
