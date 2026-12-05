// Source-free surgical edit controls. A real trial must call ScanForward again
// on the same authenticated MethodDefinition and exact current diagnostic token.
using System;
using System.Collections.Generic;
using System.Linq;
using Mono.Cecil;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;
using Microsoft.CodeAnalysis.Text;

internal static partial class Program
{
    private static TextChange? SurgicalForwardSpan(SyntaxToken token,ForwardRow proof)
    {
        if(proof.status!=5||!proof.unique_base_call||!proof.exact_base_slot||
           !proof.direct_parameter_load||!proof.straight_line_prefix||!proof.receiver_is_this||
           !proof.stack_height_exact||!proof.no_parameter_write||!proof.exact_parameter_type||
           !proof.source_parameter_name_exact||!proof.source_parameter_type_syntax_exact||
           !proof.source_parameter_unmodified||!proof.source_cast_target_matches||
           !proof.full_prefix_argument_types_exact)return null;
        var d=token.Parent?.AncestorsAndSelf().OfType<DefaultExpressionSyntax>().FirstOrDefault();
        if(d==null||!d.Type.Span.Contains(token.Span)||d.ContainsDiagnostics||
           d.Parent is not CastExpressionSyntax c||c.Expression!=d||
           c.Parent is not ArgumentSyntax a||a.Expression!=c||a.NameColon!=null||a.RefKindKeyword.RawKind!=0||
           a.Parent is not ArgumentListSyntax args||
           args.Parent is not ConstructorInitializerSyntax init||!init.ThisOrBaseKeyword.IsKind(SyntaxKind.BaseKeyword)||
           init.Parent is not ConstructorDeclarationSyntax ctor||
           args.Arguments.Count!=proof.base_argument_count||args.Arguments.Last()!=a||
           args.Arguments.Any(x=>x.NameColon!=null||x.RefKindKeyword.RawKind!=0)||
           ctor.ParameterList.Parameters.Count!=proof.parameter_count||
           proof.loaded_parameter_index<0||proof.loaded_parameter_index>=proof.parameter_count)return null;
        var parameter=ctor.ParameterList.Parameters[proof.loaded_parameter_index];
        if(parameter.Type==null||!SyntaxFactory.AreEquivalent(parameter.Type,c.Type)||
           parameter.Modifiers.Count!=0||parameter.Identifier.IsMissing||parameter.Identifier.Text.Length==0||
           ctor.ParameterList.Parameters.Count(x=>x.Identifier.ValueText==parameter.Identifier.ValueText)!=1)return null;
        // Do not remove comments/directives, or any non-whitespace internal trivia.
        if(c.ContainsDiagnostics||c.DescendantTrivia(descendIntoTrivia:true).Any(t=>
           c.Span.Contains(t.Span)&&!t.IsKind(SyntaxKind.WhitespaceTrivia)&&!t.IsKind(SyntaxKind.EndOfLineTrivia)))return null;
        // Preserve the exact identifier token spelling, including escaped keyword.
        var id=SyntaxFactory.ParseExpression(parameter.Identifier.Text);
        if(id is not IdentifierNameSyntax n||n.Identifier.ValueText!=parameter.Identifier.ValueText||id.ContainsDiagnostics||
           id.ToFullString()!=parameter.Identifier.Text)return null;
        return new TextChange(c.Span,parameter.Identifier.Text);
    }
    private static TextChange? ProvenSurgicalForwardSpan(MethodDefinition method,SyntaxToken token)
        =>SurgicalForwardSpan(token,ScanForward(method,token));

    private static string? ApplySurgicalForwardSpans(string source,IReadOnlyList<TextChange> edits,int expected)
    {
        if(source.Length>8*1024*1024||expected<=0||expected>32||edits.Count!=expected)return null;
        if(CSharpSyntaxTree.ParseText(source).GetDiagnostics().Any(x=>x.Severity==DiagnosticSeverity.Error))return null;
        int last=0;var output=new System.Text.StringBuilder(source.Length);
        foreach(var e in edits.OrderBy(x=>x.Span.Start))
        {
            if(e.Span.Length<=0||e.Span.Start<last||e.Span.End>source.Length||string.IsNullOrEmpty(e.NewText))return null;
            output.Append(source,last,e.Span.Start-last);output.Append(e.NewText);last=e.Span.End;
        }
        output.Append(source,last,source.Length-last);
        string result=output.ToString();
        if(result==source||CSharpSyntaxTree.ParseText(result).GetDiagnostics().Any(x=>x.Severity==DiagnosticSeverity.Error))return null;
        return result;
    }
    private static void SurgicalForwardSelftest()
    {
        var proof=new ForwardRow{status=5,unique_base_call=true,exact_base_slot=true,direct_parameter_load=true,
            straight_line_prefix=true,receiver_is_this=true,stack_height_exact=true,no_parameter_write=true,
            exact_parameter_type=true,source_parameter_name_exact=true,source_parameter_type_syntax_exact=true,
            source_parameter_unmodified=true,source_cast_target_matches=true,full_prefix_argument_types_exact=true,
            loaded_parameter_index=2,parameter_count=3,base_argument_count=3};
        const string before="class C : P<float> { C(int a,int b,float v):base(a,b,(float)default(Missing)){} }";
        const string after="class C : P<float> { C(int a,int b,float v):base(a,b,v){} }";
        TextChange? Plan(string source)
        {
            var root=CSharpSyntaxTree.ParseText(source).GetRoot();
            return SurgicalForwardSpan(root.DescendantTokens().Single(t=>t.ValueText=="Missing"),proof);
        }
        var positive=Plan(before);Need(positive.HasValue&&ApplySurgicalForwardSpans(before,new[]{positive.GetValueOrDefault()},1)==after);
        var escaped=before.Replace("float v","float @class");var e=Plan(escaped);
        Need(e.HasValue&&ApplySurgicalForwardSpans(escaped,new[]{e.GetValueOrDefault()},1)==after.Replace("float v","float @class").Replace("b,v)","b,@class)"));
        Need(!Plan(before.Replace("default(Missing)","default(/*keep*/Missing)")).HasValue);
        Need(!Plan(before.Replace("base(a,b,","this(a,b,")).HasValue);
        Need(!Plan(before.Replace("base(a,b,","base(a,b,named:")).HasValue);
        Need(!Plan(before.Replace("(float)default","(double)default")).HasValue);
        Need(!Plan(before.Replace("float v","ref float v")).HasValue);
        Need(!Plan(before.Replace("(float)default(Missing)","((float)default(Missing))")).HasValue);
        proof.status=4;Need(!Plan(before).HasValue);proof.status=5;
        Need(ApplySurgicalForwardSpans(before,new[]{positive.GetValueOrDefault(),positive.GetValueOrDefault()},2)==null);
        Need(ApplySurgicalForwardSpans(before,new[]{positive.GetValueOrDefault()},2)==null);
        var two=before+"\r\n"+before.Replace("class C","class D").Replace(" C("," D(");
        var root2=CSharpSyntaxTree.ParseText(two).GetRoot();
        var changes=root2.DescendantTokens().Where(t=>t.ValueText=="Missing").Select(t=>SurgicalForwardSpan(t,proof)).ToArray();
        Need(changes.Length==2&&changes.All(x=>x.HasValue)&&ApplySurgicalForwardSpans(two,changes.Select(x=>x.GetValueOrDefault()).ToArray(),2)==after+"\r\n"+after.Replace("class C","class D").Replace(" C("," D("));
        Console.WriteLine("GT_SCRIPT_SURGICAL_FORWARD_SELFTEST_PASS=12");
    }
}
