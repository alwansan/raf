// Private bounded original cast-argument metadata diagnostic. No semantic resolution.
using System;
using System.Linq;
using System.Collections.Generic;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static partial class Program
{
    private sealed record CastSite(int Kind,string Name,int GenericArity,int Count,int Slot,TypeSyntax? Target);
    private static SyntaxNode Peel(SyntaxNode n)
    {
        int depth=0;
        while(n.Parent is ParenthesizedExpressionSyntax p&&p.Expression==n){n=p;Need(++depth<=128);}
        return n;
    }
    private static CastSite CastShape(SyntaxToken token)
    {
        var d=token.Parent?.AncestorsAndSelf().OfType<DefaultExpressionSyntax>().FirstOrDefault();
        var bad=new CastSite(0,"",0,0,-1,null);
        if(d==null||!d.Type.Span.Contains(token.Span))return bad;
        var n=Peel(d);
        if(n.Parent is not CastExpressionSyntax cast||cast.Expression!=n)return bad;
        var c=Peel(cast);
        if(c.Parent is not ArgumentSyntax arg||arg.Expression!=c||arg.NameColon!=null||arg.RefKindKeyword.RawKind!=0
           ||arg.Parent is not ArgumentListSyntax list||list.Arguments.Any(a=>a.NameColon!=null||a.RefKindKeyword.RawKind!=0))
            return bad with{Kind=5,Target=cast.Type};
        int slot=list.Arguments.IndexOf(arg);Need(slot>=0);
        if(list.Parent is ConstructorInitializerSyntax ci)
            return new(ci.ThisOrBaseKeyword.IsKind(SyntaxKind.ThisKeyword)?1:2,".ctor",0,list.Arguments.Count,slot,cast.Type);
        if(list.Parent is ObjectCreationExpressionSyntax obj)
        {
            var name=obj.Type switch{SimpleNameSyntax sn=>sn,QualifiedNameSyntax q=>q.Right,AliasQualifiedNameSyntax a=>a.Name,_=>null};
            if(name!=null)return new(3,name.Identifier.ValueText,name.Arity,list.Arguments.Count,slot,cast.Type);
        }
        if(list.Parent is InvocationExpressionSyntax call)
        {
            var name=call.Expression switch{SimpleNameSyntax sn=>sn,MemberAccessExpressionSyntax ma=>ma.Name,MemberBindingExpressionSyntax mb=>mb.Name,_=>null};
            if(name!=null)return new(4,name.Identifier.ValueText,name.Arity,list.Arguments.Count,slot,cast.Type);
        }
        return bad with{Kind=5,Target=cast.Type};
    }
    // This relation is lexical/metadata only. Simple names do not identify a type.
    // 0 unsupported, 1 mismatch, 2 primitive exact, 3 simple name+arity match.
    private static int TargetRelation(TypeSyntax target,TypeReference t)
    {
        if(target is PredefinedTypeSyntax p)
        {
            string? full=p.Keyword.Kind() switch{
                SyntaxKind.BoolKeyword=>"System.Boolean",SyntaxKind.ByteKeyword=>"System.Byte",SyntaxKind.SByteKeyword=>"System.SByte",
                SyntaxKind.ShortKeyword=>"System.Int16",SyntaxKind.UShortKeyword=>"System.UInt16",SyntaxKind.IntKeyword=>"System.Int32",
                SyntaxKind.UIntKeyword=>"System.UInt32",SyntaxKind.LongKeyword=>"System.Int64",SyntaxKind.ULongKeyword=>"System.UInt64",
                SyntaxKind.FloatKeyword=>"System.Single",SyntaxKind.DoubleKeyword=>"System.Double",SyntaxKind.DecimalKeyword=>"System.Decimal",
                SyntaxKind.CharKeyword=>"System.Char",SyntaxKind.StringKeyword=>"System.String",SyntaxKind.ObjectKeyword=>"System.Object",_=>null};
            return full==null?0:t.FullName==full?2:1;
        }
        var sn=target switch{SimpleNameSyntax s=>s,QualifiedNameSyntax q=>q.Right,AliasQualifiedNameSyntax a=>a.Name,_=>null};
        if(sn==null||t is GenericParameter||t is TypeSpecification and not GenericInstanceType)return 0;
        return NameMatches(t.Name,sn.Identifier.ValueText,sn.Arity)?3:1;
    }
    private static bool MissingName(TypeReference t,string missing)=>
        t.Name==missing||System.Text.RegularExpressions.Regex.IsMatch(t.Name,"^"+System.Text.RegularExpressions.Regex.Escape(missing)+"\x60[0-9]+$");
    private static int TargetKind(TypeSyntax? t)=>t switch{
        null=>0,PredefinedTypeSyntax=>1,IdentifierNameSyntax=>2,GenericNameSyntax=>3,QualifiedNameSyntax=>4,AliasQualifiedNameSyntax=>5,ArrayTypeSyntax=>6,NullableTypeSyntax=>7,_=>8};
    private static int Previous(Instruction? i)
    {
        if(i==null)return 0;
        if(i.OpCode.Code==Code.Ldnull)return 1;
        if(i.OpCode.Code==Code.Ldc_I4_0)return 2;
        if(i.OpCode.Code is Code.Ldloc or Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloc_S)return 3;
        if(i.OpCode.Name.StartsWith("conv.",StringComparison.Ordinal))return 4;
        if(i.OpCode.Code is Code.Castclass or Code.Box or Code.Unbox or Code.Unbox_Any or Code.Isinst)return 5;
        if(i.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj)return 6;
        return 7;
    }
    private sealed class CastRow
    {
        public int kind,target_kind,call_candidates,distinct_call_signatures,last_argument_candidates,missing_name_parameter_matches;
        public int conversion_operator_candidates,conversion_missing_name_input_matches,type_conversion_operands,type_conversion_missing_name_matches,numeric_conversion_instructions;
        public int[] call_parameter_kinds=new int[6],call_target_relations=new int[4],call_adjacent_predecessors=new int[8],
            conversion_return_relations=new int[4],conversion_input_kinds=new int[6],type_conversion_target_relations=new int[4];
    }
    private sealed class CastResult
    {
        public int Sites,Missing,ParseErrors,UniqueMethodsWithBody;
        public List<CastRow> Rows=new();
        public object Report()=>new {sites=Sites,missing_sites=Missing,parse_errors=ParseErrors,unique_methods_with_body=UniqueMethodsWithBody,rows=Rows,
            lexical_metadata_candidates_only=true,semantic_binding_verified=false,exact_instruction_mapping_verified=false};
    }
    private static CastRow ScanCast(MethodDefinition m,CastSite shape,string missing)
    {
        var r=new CastRow{kind=shape.Kind,target_kind=TargetKind(shape.Target)};
        if(shape.Kind is <1 or >4||shape.Target==null||!m.HasBody)return r;
        Need(m.Body.Instructions.Count<=200000&&shape.Slot>=0&&shape.Slot<shape.Count);
        var signatures=new HashSet<string>(StringComparer.Ordinal);
        foreach(var i in m.Body.Instructions)
        {
            if(i.OpCode.Code is Code.Castclass or Code.Box or Code.Unbox or Code.Unbox_Any or Code.Isinst && i.Operand is TypeReference type)
            {
                r.type_conversion_operands++;r.type_conversion_target_relations[TargetRelation(shape.Target,type)]++;
                if(MissingName(type,missing))r.type_conversion_missing_name_matches++;
            }
            if(i.OpCode.Name.StartsWith("conv.",StringComparison.Ordinal))r.numeric_conversion_instructions++;
            if(i.Operand is not MethodReference call)continue;
            if(i.OpCode.Code is Code.Call or Code.Callvirt && call.Name is "op_Explicit" or "op_Implicit" or "op_CheckedExplicit" && call.Parameters.Count==1)
            {
                r.conversion_operator_candidates++;r.conversion_return_relations[TargetRelation(shape.Target,call.ReturnType)]++;
                var input=call.Parameters[0].ParameterType;r.conversion_input_kinds[TypeKind(input)]++;
                if(MissingName(input,missing))r.conversion_missing_name_input_matches++;
            }
            if(call.Parameters.Count!=shape.Count)continue;
            bool match=shape.Kind switch{
                1=>i.OpCode.Code==Code.Call&&call.Name==".ctor"&&call.DeclaringType.FullName==m.DeclaringType.FullName,
                2=>i.OpCode.Code==Code.Call&&call.Name==".ctor"&&m.DeclaringType.BaseType!=null&&call.DeclaringType.FullName==m.DeclaringType.BaseType.FullName,
                3=>i.OpCode.Code==Code.Newobj&&call.Name==".ctor"&&NameMatches(call.DeclaringType.Name,shape.Name,shape.GenericArity),
                4=>i.OpCode.Code is Code.Call or Code.Callvirt&&call.Name==shape.Name&&
                    (call is GenericInstanceMethod gm?gm.GenericArguments.Count:call.GenericParameters.Count)==shape.GenericArity,
                _=>false};
            if(!match)continue;
            Need(r.call_candidates<100000);
            var t=call.Parameters[shape.Slot].ParameterType;
            r.call_candidates++;signatures.Add(call.FullName);
            r.call_parameter_kinds[TypeKind(t)]++;r.call_target_relations[TargetRelation(shape.Target,t)]++;
            r.call_adjacent_predecessors[Previous(i.Previous)]++;
            if(shape.Slot==shape.Count-1)r.last_argument_candidates++;
            if(MissingName(t,missing))r.missing_name_parameter_matches++;
        }
        r.distinct_call_signatures=signatures.Count;
        return r;
    }
    private static void CastSelftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Synthetic",new Version(1,0)),"Synthetic",ModuleKind.Dll);
        var mod=a.MainModule;
        var owner=new TypeDefinition("N","C",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(owner);
        var ctor=new MethodDefinition(".ctor",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.SpecialName,mod.TypeSystem.Void);owner.Methods.Add(ctor);
        var called=new MethodDefinition(".ctor",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.SpecialName,mod.TypeSystem.Void);
        called.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));owner.Methods.Add(called);
        var il=ctor.Body.GetILProcessor();il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldc_I4_0);il.Emit(OpCodes.Call,called);il.Emit(OpCodes.Ret);
        CastRow S(string s,MethodDefinition method)
        {
            var tree=CSharpSyntaxTree.ParseText(s);Need(!tree.GetDiagnostics().Any(x=>x.Severity==DiagnosticSeverity.Error));
            var ts=tree.GetRoot().DescendantTokens().Where(t=>t.ValueText=="Missing").ToArray();Need(ts.Length==1);
            return ScanCast(method,CastShape(ts[0]),"Missing");
        }
        var r=S("namespace N { class C { C():this((int)default(Missing)){} C(int a){} } }",ctor);
        Need(r.kind==1&&r.target_kind==1&&r.call_candidates==1&&r.distinct_call_signatures==1&&r.call_target_relations[2]==1&&r.call_adjacent_predecessors[2]==1&&r.last_argument_candidates==1);
        var named=S("namespace N { class C { C():this(a:(int)default(Missing)){} C(int a){} } }",ctor);
        Need(named.kind==5&&named.call_candidates==0);
        var direct=S("namespace N { class C { C():this(default(Missing)){} C(int a){} } }",ctor);
        Need(direct.kind==0&&direct.call_candidates==0);
        var wrong=S("namespace N { class C { C():this((string)default(Missing)){} C(int a){} } }",ctor);
        Need(wrong.call_target_relations[1]==1&&wrong.call_target_relations[2]==0);
        var wrapped=S("namespace N { class C { C():this(((int)(default(Missing)))){} C(int a){} } }",ctor);
        Need(wrapped.kind==1&&wrapped.call_candidates==1);
        var baseCtor=new MethodReference(".ctor",mod.TypeSystem.Void,mod.TypeSystem.Object);
        baseCtor.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Object));il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Call,baseCtor);
        var b=S("namespace N { class C { C():base((object)default(Missing)){} } }",ctor);
        Need(b.kind==2&&b.call_candidates==1&&b.call_target_relations[2]==1&&b.call_adjacent_predecessors[1]==1);
        var f=new MethodDefinition("M",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.Static,mod.TypeSystem.Void);owner.Methods.Add(f);
        var fi=f.Body.GetILProcessor();
        var target=new TypeReference("N","Actual",mod,mod.TypeSystem.CoreLibrary);
        var missing=new TypeReference("N","Missing",mod,mod.TypeSystem.CoreLibrary);
        var inv=new MethodReference("F",mod.TypeSystem.Void,owner);inv.Parameters.Add(new ParameterDefinition(target));
        var op=new MethodReference("op_Explicit",target,owner);op.Parameters.Add(new ParameterDefinition(missing));
        fi.Emit(OpCodes.Ldnull);fi.Emit(OpCodes.Call,op);fi.Emit(OpCodes.Call,inv);
        fi.Emit(OpCodes.Castclass,target);fi.Emit(OpCodes.Conv_I4);fi.Emit(OpCodes.Ret);
        var v=S("namespace N { class C { static void M(){ F((Actual)default(Missing)); } } }",f);
        Need(v.kind==4&&v.call_candidates==1&&v.call_target_relations[3]==1&&v.conversion_operator_candidates==1&&v.conversion_return_relations[3]==1&&v.conversion_missing_name_input_matches==1&&v.call_adjacent_predecessors[6]==1&&v.type_conversion_operands==1&&v.type_conversion_target_relations[3]==1&&v.numeric_conversion_instructions==1);
        var oc=new MethodReference(".ctor",mod.TypeSystem.Void,target);oc.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));fi.Emit(OpCodes.Newobj,oc);
        var o=S("namespace N { class C { static void M(){ var x=new Actual((int)default(Missing)); } } }",f);
        Need(o.kind==3&&o.call_candidates==1&&o.call_target_relations[2]==1);
        var n=S("namespace N { class C { static void M(){ F((Actual)default(Missing),x); } } }",f);
        Need(n.kind==4&&n.call_candidates==0);
        fi.Emit(OpCodes.Call,inv);
        var rep=S("namespace N { class C { static void M(){ F((Actual)default(Missing)); } } }",f);
        Need(rep.call_candidates==2&&rep.distinct_call_signatures==1);
        var multi=new MethodReference("F",mod.TypeSystem.Void,owner);multi.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));fi.Emit(OpCodes.Call,multi);
        var mul=S("namespace N { class C { static void M(){ F((Actual)default(Missing)); } } }",f);
        Need(mul.call_candidates==3&&mul.distinct_call_signatures==2&&mul.call_target_relations[3]==2&&mul.call_target_relations[1]==1);
        var nonlast=new MethodReference("F",mod.TypeSystem.Void,owner);nonlast.Parameters.Add(new ParameterDefinition(target));nonlast.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));fi.Emit(OpCodes.Call,nonlast);
        var slot=S("namespace N { class C { static void M(){ F((Actual)default(Missing),x); } } }",f);
        Need(slot.call_candidates==1&&slot.last_argument_candidates==0&&slot.call_target_relations[3]==1);
        Console.WriteLine("GT_SCRIPT_DEFAULT_CAST_SELFTEST_PASS=12");
    }
}
