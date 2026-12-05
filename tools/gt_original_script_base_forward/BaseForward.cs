// Strict private proof of direct constructor-argument forwarding.
// No source mutation, semantic compilation or general IL stack solver.
using System;
using System.Collections.Generic;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

internal static partial class Program
{
    private sealed class ForwardRow
    {
        public int status, prefix_instruction_count, base_argument_count, parameter_count;
        public int loaded_parameter_index=-1, loaded_parameter_category=-1, source_parameter_relation=-1;
        public bool unique_base_call, exact_base_slot, direct_parameter_load, straight_line_prefix,
            receiver_is_this, stack_height_exact, no_parameter_write, exact_parameter_type,
            source_parameter_name_exact, source_parameter_type_syntax_exact, source_parameter_unmodified,
            source_cast_target_matches, full_prefix_argument_types_exact;
    }
    // Map all supported ldarg forms to CLI argument index including this.
    private static int ArgumentIndex(MethodDefinition m,Instruction i)
    {
        return i.OpCode.Code switch {
            Code.Ldarg_0=>0,Code.Ldarg_1=>1,Code.Ldarg_2=>2,Code.Ldarg_3=>3,
            Code.Ldarg or Code.Ldarg_S when i.Operand is ParameterDefinition p &&
                p.Index>=0&&p.Index<m.Parameters.Count&&ReferenceEquals(m.Parameters[p.Index],p)
                =>p.Index+(m.HasThis?1:0),
            _=>-1
        };
    }
    private static TypeReference? BoundParameter(MethodReference call,int slot)
    {
        var raw=call.Parameters[slot].ParameterType;
        if(raw is GenericParameter gp)
        {
            if(gp.Type!=GenericParameterType.Type||call.DeclaringType is not GenericInstanceType gi||
                gp.Owner is not TypeReference owner||!SameNamedType(owner,gi.ElementType)||
                gp.Position<0||gp.Position>=gi.GenericArguments.Count)return null;
            return gi.GenericArguments[gp.Position];
        }
        return raw is TypeSpecification?null:raw;
    }
    private static ForwardRow ScanForward(MethodDefinition m,SyntaxToken token)
    {
        var r=new ForwardRow{parameter_count=m.Parameters.Count};
        var shape=CastShape(token);
        var d=token.Parent?.AncestorsAndSelf().OfType<DefaultExpressionSyntax>().FirstOrDefault();
        var ctor=token.Parent?.AncestorsAndSelf().OfType<ConstructorDeclarationSyntax>().FirstOrDefault();
        if(shape.Kind!=2||shape.Target==null||d==null||ctor==null||!m.IsConstructor||m.IsStatic||!m.HasThis||!m.HasBody||
            m.DeclaringType.BaseType==null||shape.Count<=0||shape.Slot!=shape.Count-1||
            ctor.ParameterList.Parameters.Count!=m.Parameters.Count||m.Parameters.Count>128||
            m.Body.Instructions.Count>200000)return r;
        r.base_argument_count=shape.Count;
        var calls=m.Body.Instructions.Where(i=>i.OpCode.Code==Code.Call&&i.Operand is MethodReference c&&
            c.Name==".ctor"&&c.DeclaringType.FullName==m.DeclaringType.BaseType.FullName&&c.Parameters.Count==shape.Count).ToArray();
        if(calls.Length!=1){r.status=1;return r;}
        r.unique_base_call=true;
        var call=(MethodReference)calls[0].Operand;
        var g=ScanBaseGeneric(m,shape,token.ValueText);
        var expected=BoundParameter(call,shape.Slot);
        r.exact_base_slot=g.status==5&&g.base_identity_exact&&g.slot_owner_exact&&expected!=null&&
            expected is not GenericParameter&&expected is not TypeSpecification&&g.substituted_target_relation is 2 or 3;
        if(!r.exact_base_slot||expected==null||!call.HasThis||call.ExplicitThis||call.ReturnType.MetadataType!=MetadataType.Void)
        {r.status=2;return r;}
        var prev=calls[0].Previous;
        if(prev==null){r.status=3;return r;}
        int arg=ArgumentIndex(m,prev);
        if(arg<=0||arg>m.Parameters.Count){r.status=3;return r;}
        r.direct_parameter_load=true;r.loaded_parameter_index=arg-1;
        var parameter=m.Parameters[arg-1];
        r.loaded_parameter_category=ConcreteCategory(parameter.ParameterType);
        r.exact_parameter_type=ExactType(parameter.ParameterType,expected)&&parameter.ParameterType is not TypeSpecification;
        r.source_cast_target_matches=TargetRelation(shape.Target,expected) is 2 or 3;
        var source=ctor.ParameterList.Parameters[arg-1];
        r.source_parameter_name_exact=!string.IsNullOrEmpty(parameter.Name)&&source.Identifier.ValueText==parameter.Name&&
            ctor.ParameterList.Parameters.Count(p=>p.Identifier.ValueText==parameter.Name)==1;
        r.source_parameter_relation=source.Type==null?0:TargetRelation(source.Type,expected);
        r.source_parameter_type_syntax_exact=source.Type!=null&&SyntaxFactory.AreEquivalent(source.Type,shape.Target);
        r.source_parameter_unmodified=source.Modifiers.Count==0&&!parameter.IsOut&&!parameter.IsIn&&
            parameter.ParameterType is not ByReferenceType&&source.Identifier.RawKind!=0;
        // Reject branch targets into the prefix from anywhere and all EH.
        var prefix=m.Body.Instructions.TakeWhile(i=>i!=calls[0]).ToArray();
        r.prefix_instruction_count=prefix.Length;
        var prefixSet=new HashSet<Instruction>(prefix){calls[0]};
        bool branch=m.Body.Instructions.Any(i=>(i.Operand is Instruction b&&prefixSet.Contains(b))||
            (i.Operand is Instruction[] bs&&bs.Any(prefixSet.Contains)));
        var producers=new List<int>();
        bool simple=prefix.Length>0&&prefix.Length<=256&&m.Body.ExceptionHandlers.Count==0&&!branch;
        foreach(var i in prefix)
        {
            if(i.OpCode.Code==Code.Nop)continue;
            int n=ArgumentIndex(m,i);
            if(n<0||n>m.Parameters.Count){simple=false;break;}
            producers.Add(n);
        }
        r.straight_line_prefix=simple;
        r.no_parameter_write=simple; // the accepted prefix consists only of nop and ldarg
        r.receiver_is_this=producers.Count>0&&producers[0]==0;
        r.stack_height_exact=simple&&producers.Count==shape.Count+1;
        r.full_prefix_argument_types_exact=r.stack_height_exact&&r.receiver_is_this&&
            Enumerable.Range(0,shape.Count).All(i=>{
                int n=producers[i+1];var t=BoundParameter(call,i);
                return n>0&&n<=m.Parameters.Count&&t!=null&&ExactType(m.Parameters[n-1].ParameterType,t);
            });
        r.status=r.straight_line_prefix&&r.receiver_is_this&&r.stack_height_exact&&r.no_parameter_write&&
            r.exact_parameter_type&&r.source_parameter_name_exact&&r.source_parameter_type_syntax_exact&&
            r.source_parameter_unmodified&&r.source_cast_target_matches&&r.full_prefix_argument_types_exact?5:4;
        return r;
    }
    private static void ForwardSelftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Synthetic",new Version(1,0)),"Synthetic",ModuleKind.Dll);
        var mod=a.MainModule;
        var parent=new TypeDefinition("N","P\x60"+"1",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,mod.TypeSystem.Object);
        mod.Types.Add(parent);var gp=new GenericParameter("T",parent);parent.GenericParameters.Add(gp);
        var child=new TypeDefinition("N","C",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,mod.TypeSystem.Object);
        mod.Types.Add(child);
        var inst=new GenericInstanceType(parent);inst.GenericArguments.Add(mod.TypeSystem.Single);child.BaseType=inst;
        var m=new MethodDefinition(".ctor",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.SpecialName|Mono.Cecil.MethodAttributes.RTSpecialName,mod.TypeSystem.Void);
        child.Methods.Add(m);m.Parameters.Add(new ParameterDefinition("value",Mono.Cecil.ParameterAttributes.None,mod.TypeSystem.Single));
        var call=new MethodReference(".ctor",mod.TypeSystem.Void,inst){HasThis=true};call.Parameters.Add(new ParameterDefinition(gp));
        var il=m.Body.GetILProcessor();var self=Instruction.Create(OpCodes.Ldarg_0);var load=Instruction.Create(OpCodes.Ldarg_1);
        var ci=Instruction.Create(OpCodes.Call,call);il.Append(self);il.Append(load);il.Append(ci);il.Emit(OpCodes.Ret);
        ForwardRow S(string param="float value",string cast="float")
        {
            var tree=CSharpSyntaxTree.ParseText("namespace N { class C:P<float> { C("+param+"):base(("+cast+")default(Missing)){} } }");
            Need(!tree.GetDiagnostics().Any(x=>x.Severity==DiagnosticSeverity.Error));
            return ScanForward(m,tree.GetRoot().DescendantTokens().Single(x=>x.ValueText=="Missing"));
        }
        var r=S();Need(r.status==5&&r.loaded_parameter_index==0&&r.full_prefix_argument_types_exact&&r.loaded_parameter_category==6);
        Need(S("float renamed").status==4);
        Need(S("System.Single value").status==4);
        Need(S("ref float value").status==4);
        Need(S("float value","double").status==2);
        load.OpCode=OpCodes.Ldarg_0;Need(S().status==3);load.OpCode=OpCodes.Ldarg_1;
        m.Parameters[0].ParameterType=mod.TypeSystem.Double;Need(S().status==4&&!S().exact_parameter_type);
        m.Parameters[0].ParameterType=mod.TypeSystem.Single;
        var nop=Instruction.Create(OpCodes.Nop);il.InsertBefore(load,nop);Need(S().status==5);il.Remove(nop);
        var extra=Instruction.Create(OpCodes.Ldarg_1);il.InsertBefore(load,extra);Need(S().status==4&&!S().stack_height_exact);il.Remove(extra);
        var br=Instruction.Create(OpCodes.Br,load);il.InsertBefore(self,br);Need(S().status==4&&!S().straight_line_prefix);il.Remove(br);
        load.OpCode=OpCodes.Ldarg_S;load.Operand=m.Parameters[0];Need(S().status==5);
        Console.WriteLine("GT_SCRIPT_BASE_FORWARD_SELFTEST_PASS=11");
    }
}
