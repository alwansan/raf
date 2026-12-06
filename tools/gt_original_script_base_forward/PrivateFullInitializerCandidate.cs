// Private trial adapter: use the same authenticated diagnostic positions and
// metadata family as Analyze. No names or replacement text are printed.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text;
using Mono.Cecil;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.Text;
using Microsoft.CodeAnalysis.CSharp.Syntax;
using Mono.Cecil.Cil;

internal static partial class Program
{

    // Replace one complete initializer argument-list span, not the declaration or body.
    // The exact original IL prefix supplies all argument positions. Lexical name/type
    // checks are only preparation; the separately compiled assembly must pass PairedForwardingPrefix.
    private static TextChange? FullInitializerSpan(MethodDefinition m,ConstructorDeclarationSyntax ctor)
    {
        var proof=DirectPrefix(m);
        var init=ctor.Initializer;
        if(proof is null||init is null||!init.ThisOrBaseKeyword.IsKind(SyntaxKind.BaseKeyword)||
           init.ContainsDiagnostics||ctor.ParameterList.Parameters.Count!=m.Parameters.Count||
           init.ArgumentList.Arguments.Count!=proof.Call.Parameters.Count||
           init.ArgumentList.Arguments.Any(a=>a.NameColon is not null||a.RefKindKeyword.RawKind!=0))return null;
        var list=init.ArgumentList;
        if(list.DescendantTrivia(descendIntoTrivia:true).Any(t=>list.Span.Contains(t.Span)&&
           !t.IsKind(SyntaxKind.WhitespaceTrivia)&&!t.IsKind(SyntaxKind.EndOfLineTrivia)))return null;
        var identifiers=new List<string>();
        for(int i=1;i<proof.Arguments.Length;i++)
        {
            int j=proof.Arguments[i]-1;
            if(j<0||j>=m.Parameters.Count)return null;
            var meta=m.Parameters[j];var p=ctor.ParameterList.Parameters[j];var type=p.Type;
            if(type is null||p.Modifiers.Count!=0||meta.IsOut||meta.IsIn||meta.ParameterType is TypeSpecification||
               p.Identifier.IsMissing||string.IsNullOrEmpty(meta.Name)||p.Identifier.ValueText!=meta.Name||
               ctor.ParameterList.Parameters.Count(x=>x.Identifier.ValueText==meta.Name)!=1||
               TargetRelation(type,meta.ParameterType) is not (2 or 3))return null;
            var expr=SyntaxFactory.ParseExpression(p.Identifier.Text);
            if(expr is not IdentifierNameSyntax name||name.Identifier.ValueText!=meta.Name||
               expr.ContainsDiagnostics||expr.ToFullString()!=p.Identifier.Text)return null;
            identifiers.Add(p.Identifier.Text);
        }
        if(identifiers.Count!=list.Arguments.Count)return null;
        return new TextChange(list.Span,"("+string.Join(", ",identifiers)+")");
    }
    private static void FullInitializerSelftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("SyntheticFullInitializer",new Version(1,0)),"SyntheticFullInitializer",ModuleKind.Dll);
        var mod=a.MainModule;
        var parent=new TypeDefinition("Synthetic","P",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,mod.TypeSystem.Object);
        mod.Types.Add(parent);
        var child=new TypeDefinition("Synthetic","C",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,parent);
        mod.Types.Add(child);
        var m=new MethodDefinition(".ctor",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.SpecialName|Mono.Cecil.MethodAttributes.RTSpecialName,mod.TypeSystem.Void);
        child.Methods.Add(m);
        var ts=new[]{mod.TypeSystem.Object,mod.TypeSystem.Int32,mod.TypeSystem.Single};
        for(int i=0;i<ts.Length;i++)m.Parameters.Add(new ParameterDefinition(new[]{"a","b","c"}[i],Mono.Cecil.ParameterAttributes.None,ts[i]));
        var call=new MethodReference(".ctor",mod.TypeSystem.Void,parent){HasThis=true};
        foreach(var t in ts)call.Parameters.Add(new ParameterDefinition(t));
        var il=m.Body.GetILProcessor();il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Ldarg_1);il.Emit(OpCodes.Ldarg_2);il.Emit(OpCodes.Ldarg_3);il.Emit(OpCodes.Call,call);il.Emit(OpCodes.Ret);
        const string before="class C:P { C(object a,int b,float c):base(null,0,(float)default(Missing)){} }";
        const string after="class C:P { C(object a,int b,float c):base(a, b, c){} }";
        TextChange? Plan(string text)=>FullInitializerSpan(m,CSharpSyntaxTree.ParseText(text).GetRoot().DescendantNodes().OfType<ConstructorDeclarationSyntax>().Single());
        int count=0;
        void Check(bool ok){count++;if(!ok){Console.Error.WriteLine("GT_SCRIPT_FULL_INITIALIZER_SELFTEST_FAILED="+count);throw new InvalidOperationException("full_initializer_selftest");}}
        var positive=Plan(before);
        Check(positive.HasValue&&ApplySurgicalForwardSpans(before,new[]{positive.GetValueOrDefault()},1)==after);
        Check(!Plan(before.Replace("null,0","null,/*retain*/0")).HasValue);
        Check(!Plan(before.Replace("base(","this(")).HasValue);
        Check(!Plan(before.Replace("base(null","base(named:null")).HasValue);
        Check(!Plan(before.Replace("object a","object renamed")).HasValue);
        Check(!Plan(before.Replace("int b","long b")).HasValue);
        Check(!Plan(before.Replace("float c","ref float c")).HasValue);
        Check(!Plan(before.Replace("null,0,","null,")).HasValue);
        m.Parameters[0].Name="class";
        var escaped=before.Replace("object a","object @class");var e=Plan(escaped);
        Check(e.HasValue&&ApplySurgicalForwardSpans(escaped,new[]{e.GetValueOrDefault()},1)==after.Replace("object a","object @class").Replace("base(a,","base(@class,"));
        m.Parameters[0].Name="a";
        var second=m.Body.Instructions[2];second.OpCode=OpCodes.Ldc_I4_0;
        Check(!Plan(before).HasValue);second.OpCode=OpCodes.Ldarg_2;
        var branch=Instruction.Create(OpCodes.Br,second);il.InsertBefore(m.Body.Instructions[0],branch);
        Check(!Plan(before).HasValue);il.Remove(branch);
        Check(Plan(before).HasValue);
        Console.WriteLine("GT_SCRIPT_FULL_INITIALIZER_SELFTEST_PASS="+count);
    }

    private static void WritePrivateFullInitializerCandidate(string sourcePath,string destination,string token,
        (int Line,int Column)[] positions,TypeDefinition[] family)
    {
        Need(positions.Length==2&&positions.Distinct().Count()==2&&!File.Exists(destination));
        byte[] bytes=File.ReadAllBytes(sourcePath);
        var utf8=new UTF8Encoding(false,true);
        bool bom=bytes.Length>=3&&bytes[0]==0xef&&bytes[1]==0xbb&&bytes[2]==0xbf;
        int start=bom?3:0;
        string source=utf8.GetString(bytes,start,bytes.Length-start);
        Need(utf8.GetBytes(source).AsSpan().SequenceEqual(bytes.AsSpan(start)));
        var tree=CSharpSyntaxTree.ParseText(source);var root=tree.GetRoot();var text=tree.GetText();
        var edits=new List<TextChange>();var methodsSeen=new HashSet<MethodDefinition>();
        foreach(var (line,col) in positions)
        {
            Need(line>0&&line<=text.Lines.Count&&col>0&&col<=text.Lines[line-1].Span.Length);
            int off=text.Lines[line-1].Start+col-1;var t=root.FindToken(off);
            Need(t.IsKind(SyntaxKind.IdentifierToken)&&t.ValueText==token&&t.SpanStart==off);
            var parent=t.Parent??throw new InvalidOperationException();
            var types=Types(parent,family);Need(types.Length==1);
            var member=Member(parent);Need(member.Kind is 1 or 2);
            var methods=Methods(types[0],member);Need(methods.Length==1&&methods[0].HasBody&&methodsSeen.Add(methods[0]));
            // Replay the exact historical token proof before widening only this constructor's initializer span.
            Need(ProvenSurgicalForwardSpan(methods[0],t).HasValue);
            var ctor=t.Parent?.AncestorsAndSelf().OfType<ConstructorDeclarationSyntax>().FirstOrDefault();
            Need(ctor is not null);
            var edit=FullInitializerSpan(methods[0],ctor!);Need(edit.HasValue);
            edits.Add(edit.GetValueOrDefault());
        }
        string? edited=ApplySurgicalForwardSpans(source,edits,2);Need(edited!=null);
        byte[] payload=utf8.GetBytes(edited!);
        using var stream=new FileStream(destination,FileMode.CreateNew,FileAccess.Write,FileShare.None);
        if(bom)stream.Write(bytes,0,3);
        stream.Write(payload,0,payload.Length);
    }
}
