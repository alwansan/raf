// Diagnostic of the suffix AFTER the exact authenticated constructor call.
// Strict straight-line subset; never claims whole-method or runtime equivalence.
using System;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static partial class Program
{
    private sealed record SuffixReport(int OriginalInstructions,int RebuiltInstructions,
        int OriginalNonNops,int RebuiltNonNops,int OriginalLocals,int RebuiltLocals,
        bool OriginalInitLocals,bool RebuiltInitLocals,int Outcome);
    // Outcome: 0 unsupported, 1 length difference, 2 opcode difference,
    // 3 operand difference, 4 local declaration difference, 5 exact supported suffix.
    private static Instruction[] Suffix(MethodDefinition m)
    {
        Need(DirectPrefix(m)!=null);
        var call=m.Body.Instructions.Single(i=>i.OpCode.Code==Code.Call&&i.Operand is MethodReference c&&
            c.Name==".ctor"&&ExactType(c.DeclaringType,m.DeclaringType.BaseType??throw new InvalidOperationException()));
        return m.Body.Instructions.SkipWhile(i=>i!=call).Skip(1).ToArray();
    }
    private static int LocalSlot(MethodDefinition m,Instruction i)
    {
        int j=i.OpCode.Code switch
        {
            Code.Ldloc_0 or Code.Stloc_0=>0,Code.Ldloc_1 or Code.Stloc_1=>1,
            Code.Ldloc_2 or Code.Stloc_2=>2,Code.Ldloc_3 or Code.Stloc_3=>3,
            Code.Ldloc or Code.Ldloc_S or Code.Stloc or Code.Stloc_S or Code.Ldloca or Code.Ldloca_S
                when i.Operand is VariableDefinition v&&v.Index>=0&&v.Index<m.Body.Variables.Count&&
                    ReferenceEquals(v,m.Body.Variables[v.Index])=>v.Index,
            _=>-1
        };
        return j>=0&&j<m.Body.Variables.Count?j:-1;
    }
    private static string SuffixOp(MethodDefinition m,Instruction i)
    {
        if(ArgumentIndex(m,i)>=0)return "arg";
        if(LocalSlot(m,i)>=0)
            return i.OpCode.Name.StartsWith("stloc",StringComparison.Ordinal)?"stloc":
                i.OpCode.Name.StartsWith("ldloca",StringComparison.Ordinal)?"ldloca":"ldloc";
        return i.OpCode.Name;
    }
    private static bool SimpleOperand(MethodDefinition m,Instruction i)
    {
        if(i.OpCode.FlowControl is not (FlowControl.Next or FlowControl.Call or FlowControl.Return))return false;
        if(i.OpCode.Code is Code.Calli or Code.Jmp or Code.Endfinally or Code.Endfilter)return false;
        if(i.OpCode.FlowControl==FlowControl.Return&&i.OpCode.Code!=Code.Ret)return false;
        if(ArgumentIndex(m,i)>=0)return ArgumentIndex(m,i)<=m.Parameters.Count;
        if(LocalSlot(m,i)>=0)return true;
        if(i.OpCode.Name.StartsWith("ldarg",StringComparison.Ordinal)||i.OpCode.Name.StartsWith("ldloc",StringComparison.Ordinal)||i.OpCode.Name.StartsWith("stloc",StringComparison.Ordinal))return false;
        return i.Operand switch
        {
            null=>i.OpCode.OperandType==OperandType.InlineNone,
            sbyte or byte or int or long or float or double or string=>true,
            TypeReference t=>PairedType(t,t,m.Module,m.Module),
            FieldReference f=>PairedType(f.DeclaringType,f.DeclaringType,m.Module,m.Module)&&PairedType(f.FieldType,f.FieldType,m.Module,m.Module),
            MethodReference r=>SimpleMethod(r,m.Module),
            _=>false
        };
    }
    private static bool SimpleMethod(MethodReference r,ModuleDefinition m)=>r is not MethodSpecification&&
        !r.HasGenericParameters&&!r.ExplicitThis&&((int)r.CallingConvention&15)!=5&&r.Parameters.Count<=128&&
        PairedType(r.DeclaringType,r.DeclaringType,m,m)&&PairedType(r.ReturnType,r.ReturnType,m,m)&&
        r.Parameters.All(p=>PairedType(p.ParameterType,p.ParameterType,m,m));
    private static bool OperandSame(MethodDefinition a,Instruction x,MethodDefinition b,Instruction y)
    {
        int ia=ArgumentIndex(a,x),ib=ArgumentIndex(b,y);
        if(ia>=0||ib>=0)return ia==ib;
        int la=LocalSlot(a,x),lb=LocalSlot(b,y);
        if(la>=0||lb>=0)return la==lb;
        var l=a.Module;var r=b.Module;
        if(x.Operand is TypeReference tx&&y.Operand is TypeReference ty)return PairedType(tx,ty,l,r);
        if(x.Operand is FieldReference fx&&y.Operand is FieldReference fy)
            return fx.Name==fy.Name&&PairedType(fx.DeclaringType,fy.DeclaringType,l,r)&&PairedType(fx.FieldType,fy.FieldType,l,r);
        if(x.Operand is MethodReference mx&&y.Operand is MethodReference my)
            return mx.Name==my.Name&&mx.HasThis==my.HasThis&&mx.ExplicitThis==my.ExplicitThis&&mx.CallingConvention==my.CallingConvention&&
                PairedType(mx.DeclaringType,my.DeclaringType,l,r)&&PairedType(mx.ReturnType,my.ReturnType,l,r)&&
                mx.Parameters.Count==my.Parameters.Count&&mx.Parameters.Zip(my.Parameters,(p,q)=>PairedType(p.ParameterType,q.ParameterType,l,r)).All(v=>v);
        if(x.Operand is float f&&y.Operand is float g)return BitConverter.SingleToInt32Bits(f)==BitConverter.SingleToInt32Bits(g);
        if(x.Operand is double d&&y.Operand is double e)return BitConverter.DoubleToInt64Bits(d)==BitConverter.DoubleToInt64Bits(e);
        return Equals(x.Operand,y.Operand);
    }
    private static SuffixReport DiagnoseSuffix(MethodDefinition a,MethodDefinition b)
    {
        Need(PairedForwardingPrefix(a,b));
        var raw=Suffix(a);var rb=Suffix(b);
        Need(raw.Length<=200000&&rb.Length<=200000&&a.Body.Variables.Count<=4096&&b.Body.Variables.Count<=4096);
        var x=raw.Where(i=>i.OpCode.Code!=Code.Nop).ToArray();var y=rb.Where(i=>i.OpCode.Code!=Code.Nop).ToArray();
        bool supported=x.Length>0&&y.Length>0&&x[^1].OpCode.Code==Code.Ret&&y[^1].OpCode.Code==Code.Ret&&
            x.Count(i=>i.OpCode.Code==Code.Ret)==1&&y.Count(i=>i.OpCode.Code==Code.Ret)==1&&
            x.All(i=>SimpleOperand(a,i))&&y.All(i=>SimpleOperand(b,i))&&
            a.Body.Variables.All(v=>PairedType(v.VariableType,v.VariableType,a.Module,a.Module))&&
            b.Body.Variables.All(v=>PairedType(v.VariableType,v.VariableType,b.Module,b.Module));
        int result=!supported?0:x.Length!=y.Length?1:
            !x.Zip(y,(p,q)=>SuffixOp(a,p)==SuffixOp(b,q)).All(v=>v)?2:
            a.Body.Variables.Count!=b.Body.Variables.Count||
                !a.Body.Variables.Zip(b.Body.Variables,(p,q)=>PairedType(p.VariableType,q.VariableType,a.Module,b.Module)).All(v=>v)||
                (a.Body.Variables.Count>0&&a.Body.InitLocals!=b.Body.InitLocals)?4:
            !x.Zip(y,(p,q)=>OperandSame(a,p,b,q)).All(v=>v)?3:5;
        return new(raw.Length,rb.Length,x.Length,y.Length,a.Body.Variables.Count,b.Body.Variables.Count,a.Body.InitLocals,b.Body.InitLocals,result);
    }
    private static void ConstructorSuffixSelftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("SuffixFixture",new Version(1,0)),"SuffixFixture",ModuleKind.Dll);
        using var b=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("SuffixFixture",new Version(2,0)),"SuffixFixture",ModuleKind.Dll);
        MethodDefinition Make(AssemblyDefinition asm)
        {
            var mod=asm.MainModule;
            var p=new TypeDefinition("N","P",Mono.Cecil.TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(p);
            var t=new TypeDefinition("N","C",Mono.Cecil.TypeAttributes.Public,p);mod.Types.Add(t);
            var m=new MethodDefinition(".ctor",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.SpecialName|Mono.Cecil.MethodAttributes.RTSpecialName,mod.TypeSystem.Void);t.Methods.Add(m);
            m.Parameters.Add(new ParameterDefinition("x",Mono.Cecil.ParameterAttributes.None,mod.TypeSystem.Single));
            var c=new MethodReference(".ctor",mod.TypeSystem.Void,p){HasThis=true};c.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));
            var il=m.Body.GetILProcessor();il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldarg_1);il.Emit(OpCodes.Call,c);il.Emit(OpCodes.Ret);
            return m;
        }
        var x=Make(a);var y=Make(b);var ix=x.Body.GetILProcessor();var iy=y.Body.GetILProcessor();var rx=x.Body.Instructions.Last();var ry=y.Body.Instructions.Last();
        int n=0;
        void Check(int expected){n++;Need(DiagnoseSuffix(x,y).Outcome==expected);}
        Check(5);
        var nop=Instruction.Create(OpCodes.Nop);iy.InsertBefore(ry,nop);Check(5);iy.Remove(nop);
        var ax=Instruction.Create(OpCodes.Ldc_R4,1f);var ay=Instruction.Create(OpCodes.Ldc_R4,1f);
        var px=Instruction.Create(OpCodes.Pop);var py=Instruction.Create(OpCodes.Pop);
        ix.InsertBefore(rx,ax);ix.InsertBefore(rx,px);Check(1);
        iy.InsertBefore(ry,ay);iy.InsertBefore(ry,py);Check(5);
        ay.Operand=2f;Check(3);ay.Operand=1f;
        ay.OpCode=OpCodes.Ldc_I4;ay.Operand=1;Check(2);ay.OpCode=OpCodes.Ldc_R4;ay.Operand=1f;
        ay.Operand=-0f;ax.Operand=0f;Check(3);ay.Operand=0f;Check(5);
        iy.Remove(py);iy.Remove(ay);ix.Remove(px);ix.Remove(ax);
        var br=Instruction.Create(OpCodes.Br,ry);iy.InsertBefore(ry,br);Check(0);iy.Remove(br);
        var vx=new VariableDefinition(a.MainModule.TypeSystem.Single);var vy=new VariableDefinition(b.MainModule.TypeSystem.Single);
        x.Body.Variables.Add(vx);Check(4);y.Body.Variables.Add(vy);Check(5);
        y.Body.InitLocals=true;x.Body.InitLocals=false;Check(4);
        Console.WriteLine("GT_SCRIPT_CONSTRUCTOR_SUFFIX_SELFTEST_PASS="+n);
    }
}
