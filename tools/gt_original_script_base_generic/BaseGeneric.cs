// Authenticated base-constructor generic slot substitution, not semantic binding.
using System;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

internal static partial class Program
{
    private sealed class BaseGenericRow
    {
        public int candidate_count, status, raw_parameter_kind=-1, slot_position=-1, base_arity=-1;
        public bool base_identity_exact, slot_owner_exact, last_argument;
        public int substituted_kind=-1, substituted_target_relation=-1, substituted_type_category=-1;
        public bool substituted_owner_parameter, substituted_name_matches_missing;
        public int adjacent_opcode_category=-1;
        public bool adjacent_or_call_control_flow_boundary;
    }
    private static string? ScopeIdentity(TypeReference t)
    {
        return t.Scope switch {
            AssemblyNameReference a => a.FullName,
            ModuleDefinition m => m.Assembly?.Name.FullName,
            _ => null
        };
    }
    private static bool SameNamedType(TypeReference a,TypeReference b)
    {
        a=a.GetElementType();b=b.GetElementType();
        var x=ScopeIdentity(a);var y=ScopeIdentity(b);
        return x!=null&&y!=null&&x==y&&a.FullName==b.FullName;
    }
    // Strict structural equality for supported exact type references; do not
    // resolve external assemblies or assume equivalent names imply identity.
    private static bool ExactType(TypeReference a,TypeReference b,int depth=0)
    {
        if(depth>16)return false;
        if(a is GenericParameter||b is GenericParameter)
        {
            return a is GenericParameter ga&&b is GenericParameter gb&&
                ga.Type==GenericParameterType.Type&&gb.Type==GenericParameterType.Type&&
                ga.Position==gb.Position&&ga.Owner is TypeReference oa&&gb.Owner is TypeReference ob&&SameNamedType(oa,ob);
        }
        if(a is GenericInstanceType||b is GenericInstanceType)
        {
            return a is GenericInstanceType ia&&b is GenericInstanceType ib&&
                SameNamedType(ia.ElementType,ib.ElementType)&&ia.GenericArguments.Count==ib.GenericArguments.Count&&
                ia.GenericArguments.Count<=128&&ia.GenericArguments.Zip(ib.GenericArguments,(x,y)=>ExactType(x,y,depth+1)).All(x=>x);
        }
        if(a is TypeSpecification||b is TypeSpecification)return false;
        return SameNamedType(a,b);
    }
    private static int ConcreteCategory(TypeReference t)
    {
        if(t is GenericParameter)return 0;
        if(t is GenericInstanceType)return 1;
        if(t is TypeSpecification)return 2;
        return t.MetadataType switch {
            MetadataType.Boolean=>3,MetadataType.Char=>4,
            MetadataType.SByte or MetadataType.Byte or MetadataType.Int16 or MetadataType.UInt16 or
                MetadataType.Int32 or MetadataType.UInt32 or MetadataType.Int64 or MetadataType.UInt64=>5,
            MetadataType.Single or MetadataType.Double=>6,MetadataType.String=>7,
            MetadataType.Object=>8,MetadataType.IntPtr or MetadataType.UIntPtr=>9,
            MetadataType.ValueType=>10,MetadataType.Class=>11,_=>12
        };
    }
    // Adjacent opcode only, explicitly NOT stack provenance.
    private static int AdjacentCategory(Instruction? i)
    {
        if(i==null)return 0;
        return i.OpCode.Code switch {
            Code.Ldnull=>1,
            Code.Ldc_I4_0=>2,
            Code.Ldc_I4_M1 or Code.Ldc_I4_1 or Code.Ldc_I4_2 or Code.Ldc_I4_3 or Code.Ldc_I4_4 or
                Code.Ldc_I4_5 or Code.Ldc_I4_6 or Code.Ldc_I4_7 or Code.Ldc_I4_8 or Code.Ldc_I4 or Code.Ldc_I4_S=>3,
            Code.Ldc_I8 or Code.Ldc_R4 or Code.Ldc_R8=>4,
            Code.Ldarg or Code.Ldarg_0 or Code.Ldarg_1 or Code.Ldarg_2 or Code.Ldarg_3 or Code.Ldarg_S=>5,
            Code.Ldarga or Code.Ldarga_S=>6,
            Code.Ldloc or Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloc_S=>7,
            Code.Ldloca or Code.Ldloca_S=>8,
            Code.Ldsfld or Code.Ldfld=>9,
            Code.Ldsflda or Code.Ldflda=>10,
            Code.Call or Code.Callvirt or Code.Newobj=>11,
            Code.Ldstr=>12,Code.Ldftn or Code.Ldvirtftn=>13,
            Code.Box or Code.Unbox or Code.Unbox_Any or Code.Castclass or Code.Isinst=>14,
            Code.Ldtoken=>15, _=>16
        };
    }
    private static bool Boundary(MethodDefinition m,Instruction? prev,Instruction call)
    {
        if(prev==null)return true;
        bool Hit(Instruction? i)=>i==prev||i==call;
        foreach(var i in m.Body.Instructions)
        {
            if(i.Operand is Instruction b&&Hit(b))return true;
            if(i.Operand is Instruction[] bs&&bs.Any(Hit))return true;
        }
        return m.Body.ExceptionHandlers.Any(h=>Hit(h.TryStart)||Hit(h.TryEnd)||Hit(h.HandlerStart)||Hit(h.HandlerEnd)||Hit(h.FilterStart));
    }
    private static BaseGenericRow ScanBaseGeneric(MethodDefinition m,CastSite shape,string missing)
    {
        var r=new BaseGenericRow();
        var baseType=m.DeclaringType.BaseType;
        if(shape.Kind!=2||shape.Target==null||!m.HasBody||baseType==null||
            shape.Slot<0||shape.Slot>=shape.Count||m.Body.Instructions.Count>200000)return r;
        var calls=m.Body.Instructions.Where(i=>i.OpCode.Code==Code.Call&&i.Operand is MethodReference mr&&
            mr.Name==".ctor"&&mr.DeclaringType.FullName==baseType.FullName&&mr.Parameters.Count==shape.Count).ToArray();
        r.candidate_count=calls.Length;
        if(calls.Length!=1){r.status=1;return r;}
        var call=(MethodReference)calls[0].Operand;
        var raw=call.Parameters[shape.Slot].ParameterType;
        r.raw_parameter_kind=TypeKind(raw);
        r.last_argument=shape.Slot==shape.Count-1;
        r.adjacent_opcode_category=AdjacentCategory(calls[0].Previous);
        r.adjacent_or_call_control_flow_boundary=Boundary(m,calls[0].Previous,calls[0]);
        if(raw is not GenericParameter gp||gp.Type!=GenericParameterType.Type){r.status=2;return r;}
        if(call.DeclaringType is not GenericInstanceType instance||baseType is not GenericInstanceType){r.status=3;return r;}
        r.base_identity_exact=ExactType(baseType,instance);
        r.base_arity=instance.GenericArguments.Count;r.slot_position=gp.Position;
        r.slot_owner_exact=gp.Owner is TypeReference owner&&SameNamedType(owner,instance.ElementType);
        if(!r.base_identity_exact||!r.slot_owner_exact||r.base_arity<=0||r.base_arity>128||gp.Position<0||gp.Position>=r.base_arity)
        {r.status=4;return r;}
        var resolved=instance.GenericArguments[gp.Position];
        r.substituted_kind=TypeKind(resolved);
        r.substituted_target_relation=TargetRelation(shape.Target,resolved);
        r.substituted_type_category=ConcreteCategory(resolved);
        r.substituted_owner_parameter=resolved is GenericParameter pg&&pg.Type==GenericParameterType.Type&&
            pg.Owner is TypeReference po&&SameNamedType(po,m.DeclaringType);
        r.substituted_name_matches_missing=MissingName(resolved,missing);
        r.status=5;
        return r;
    }
    private static void BaseGenericSelftest()
    {
        using var assembly=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Synthetic",new Version(1,0)),"Synthetic",ModuleKind.Dll);
        var mod=assembly.MainModule;
        var parent=new TypeDefinition("N","Parent\x60"+"1",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,mod.TypeSystem.Object);
        mod.Types.Add(parent);
        var gp=new GenericParameter("T",parent);parent.GenericParameters.Add(gp);
        var child=new TypeDefinition("N","Child",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,mod.TypeSystem.Object);
        mod.Types.Add(child);
        var inst=new GenericInstanceType(parent);inst.GenericArguments.Add(mod.TypeSystem.Int32);child.BaseType=inst;
        var method=new MethodDefinition(".ctor",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.SpecialName,mod.TypeSystem.Void);
        child.Methods.Add(method);
        var call=new MethodReference(".ctor",mod.TypeSystem.Void,inst){HasThis=true};call.Parameters.Add(new ParameterDefinition(gp));
        var il=method.Body.GetILProcessor();il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldc_I4_1);il.Emit(OpCodes.Call,call);il.Emit(OpCodes.Ret);
        CastSite Shape(string target)
        {
            var tree=CSharpSyntaxTree.ParseText("namespace N { class Child : Parent<int> { Child():base(("+target+")default(Missing)){} } }");
            Need(!tree.GetDiagnostics().Any(x=>x.Severity==DiagnosticSeverity.Error));
            return CastShape(tree.GetRoot().DescendantTokens().Single(x=>x.ValueText=="Missing"));
        }
        BaseGenericRow Scan(string target="int")=>ScanBaseGeneric(method,Shape(target),"Missing");
        var a=Scan();
        Need(a.status==5&&a.base_identity_exact&&a.slot_owner_exact&&a.raw_parameter_kind==0&&a.slot_position==0&&a.base_arity==1&&a.last_argument&&a.substituted_target_relation==2&&a.substituted_type_category==5&&a.adjacent_opcode_category==3&&!a.adjacent_or_call_control_flow_boundary);
        var b=Scan("string");Need(b.status==5&&b.substituted_target_relation==1);
        var actual=new TypeDefinition("N","Actual",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(actual);
        inst.GenericArguments[0]=actual;
        var c=Scan("Actual");Need(c.status==5&&c.substituted_target_relation==3&&!c.substituted_name_matches_missing);
        var other=new TypeDefinition("N","Other\x60"+"1",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(other);
        var foreign=new GenericParameter("T",other);other.GenericParameters.Add(foreign);call.Parameters[0].ParameterType=foreign;
        var d=Scan();Need(d.status==4&&!d.slot_owner_exact&&d.substituted_kind==-1);
        call.Parameters[0].ParameterType=mod.TypeSystem.Int32;Need(Scan().status==2);
        call.Parameters[0].ParameterType=gp;
        var own=new GenericParameter("U",child);child.GenericParameters.Add(own);inst.GenericArguments[0]=own;
        var e=Scan("U");Need(e.status==5&&e.substituted_kind==0&&e.substituted_owner_parameter&&e.substituted_target_relation==0);
        var ext=new AssemblyNameReference("Different",new Version(1,0));
        var foreignParent=new TypeReference("N",parent.Name,mod,ext);
        var foreignInst=new GenericInstanceType(foreignParent);foreignInst.GenericArguments.Add(own);
        call.DeclaringType=foreignInst;
        var f=Scan("U");Need(f.status==4&&!f.base_identity_exact);
        call.DeclaringType=inst;
        il.Emit(OpCodes.Call,call);Need(Scan().status==1&&Scan().candidate_count==2);
        Need(AdjacentCategory(Instruction.Create(OpCodes.Ldnull))==1&&AdjacentCategory(Instruction.Create(OpCodes.Ldarg_1))==5&&AdjacentCategory(Instruction.Create(OpCodes.Ldc_R4,0f))==4);
        Need(!ExactType(new ArrayType(mod.TypeSystem.Int32),new ArrayType(mod.TypeSystem.Int32)));
        Console.WriteLine("GT_SCRIPT_BASE_GENERIC_SELFTEST_PASS=10");
    }
}
