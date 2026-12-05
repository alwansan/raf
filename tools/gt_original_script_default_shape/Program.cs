// Source-only syntax census. No semantic binding or missing-type substitution.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

internal static class Program
{
    private static void Need(bool ok) { if (!ok) throw new InvalidOperationException(); }
    // Stable ordinal partition. Immediate non-parenthesized consumer, not
    // the inferred destination. A separate lane records the enclosing context.
    private enum Shape {
        NotDefault, PositionalArgument, NamedArgument, RefArgument,
        ExplicitLocalInitializer, InferredLocalInitializer, FieldInitializer,
        PropertyInitializer, ParameterDefault, OtherInitializer,
        AssignmentRight, AssignmentLeft, Return, YieldReturn, ArrowBody,
        LambdaBody, CastOperand, ConditionalCondition, ConditionalTrue,
        ConditionalFalse, CoalesceLeft, CoalesceRight, SwitchArm,
        ArrayOrCollectionInitializer, OtherBinary, Other
    }
    private static SyntaxNode Unwrap(SyntaxNode n, out int parentheses)
    {
        parentheses=0;
        while(n.Parent is ParenthesizedExpressionSyntax p && p.Expression==n)
        { n=p; parentheses++; Need(parentheses<=128); }
        return n;
    }
    private static Shape Classify(SyntaxNode n)
    {
        if(n.Parent is ArgumentSyntax a && a.Expression==n)
            return a.RefKindKeyword.RawKind!=0?Shape.RefArgument:
                   a.NameColon!=null?Shape.NamedArgument:Shape.PositionalArgument;
        if(n.Parent is EqualsValueClauseSyntax eq && eq.Value==n)
        {
            if(eq.Parent is VariableDeclaratorSyntax v && v.Parent is VariableDeclarationSyntax vd)
            {
                if(vd.Parent is FieldDeclarationSyntax or EventFieldDeclarationSyntax) return Shape.FieldInitializer;
                if(vd.Parent is LocalDeclarationStatementSyntax or ForStatementSyntax or UsingStatementSyntax or FixedStatementSyntax)
                    return vd.Type.IsVar?Shape.InferredLocalInitializer:Shape.ExplicitLocalInitializer;
            }
            if(eq.Parent is PropertyDeclarationSyntax) return Shape.PropertyInitializer;
            if(eq.Parent is ParameterSyntax) return Shape.ParameterDefault;
            return Shape.OtherInitializer;
        }
        if(n.Parent is AssignmentExpressionSyntax ass)
            return ass.Right==n?Shape.AssignmentRight:Shape.AssignmentLeft;
        if(n.Parent is ReturnStatementSyntax ret && ret.Expression==n) return Shape.Return;
        if(n.Parent is YieldStatementSyntax y && y.Expression==n && y.IsKind(SyntaxKind.YieldReturnStatement)) return Shape.YieldReturn;
        if(n.Parent is ArrowExpressionClauseSyntax arrow && arrow.Expression==n) return Shape.ArrowBody;
        if(n.Parent is LambdaExpressionSyntax lam && lam.Body==n) return Shape.LambdaBody;
        if(n.Parent is CastExpressionSyntax cast && cast.Expression==n) return Shape.CastOperand;
        if(n.Parent is ConditionalExpressionSyntax c)
            return c.Condition==n?Shape.ConditionalCondition:c.WhenTrue==n?Shape.ConditionalTrue:Shape.ConditionalFalse;
        if(n.Parent is BinaryExpressionSyntax b)
            return b.IsKind(SyntaxKind.CoalesceExpression)?(b.Left==n?Shape.CoalesceLeft:Shape.CoalesceRight):Shape.OtherBinary;
        if(n.Parent is SwitchExpressionArmSyntax arm && arm.Expression==n) return Shape.SwitchArm;
        if(n.Parent is InitializerExpressionSyntax init && init.Expressions.Any(e=>e==n)) return Shape.ArrayOrCollectionInitializer;
        return Shape.Other;
    }
    private static (Shape,int,Shape) Site(SyntaxToken token)
    {
        var d=token.Parent?.AncestorsAndSelf().OfType<DefaultExpressionSyntax>().FirstOrDefault();
        if(d==null || !d.Type.Span.Contains(token.Span)) return (Shape.NotDefault,0,Shape.NotDefault);
        var n=Unwrap(d,out int parens);
        var immediate=Classify(n);
        // Walk expression consumers only, never cross a statement/declaration
        // or assume that an outer destination equals default(T)'s type.
        int depth=0;
        while(n.Parent is ExpressionSyntax outer && outer is not LambdaExpressionSyntax)
        {
            n=Unwrap(outer,out _); Need(++depth<=128);
        }
        return (immediate,parens,Classify(n));
    }
    private static object Analyze(string source,string token,(int,int)[] positions)
    {
        Need(source.Length<=8*1024*1024 && token.Length>0 && token.Length<=256 &&
             positions.Length>0 && positions.Length<=32 && positions.Distinct().Count()==positions.Length);
        var tree=CSharpSyntaxTree.ParseText(source);
        var root=tree.GetRoot();var txt=tree.GetText();
        var shapes=new int[Enum.GetValues<Shape>().Length];var outer=new int[shapes.Length];
        int missing=0,wrapped=0,maxParentheses=0;
        foreach(var (line,column) in positions)
        {
            if(line<1||line>txt.Lines.Count||column<1||column>txt.Lines[line-1].Span.Length)
            { missing++;continue; }
            int off=txt.Lines[line-1].Start+column-1;var t=root.FindToken(off);
            if(!t.IsKind(SyntaxKind.IdentifierToken)||t.ValueText!=token||t.SpanStart!=off)
            { missing++;continue; }
            var (s,p,o)=Site(t);shapes[(int)s]++;outer[(int)o]++;
            if(p>0)wrapped++;maxParentheses=Math.Max(maxParentheses,p);
        }
        Need(shapes.Sum()+missing==positions.Length && outer.Sum()==shapes.Sum() && wrapped<=shapes.Sum());
        return new { sites=positions.Length,missing_sites=missing,
            parse_errors=tree.GetDiagnostics().Count(x=>x.Severity==DiagnosticSeverity.Error),
            immediate_shapes=shapes,outer_shapes=outer,parenthesized_sites=wrapped,
            max_parentheses=maxParentheses,syntax_only=true,semantic_binding_verified=false,
            exact_instruction_mapping_verified=false };
    }
    private static (Shape,int,Shape) Fixture(string s)
    {
        var tree=CSharpSyntaxTree.ParseText(s);
        Need(!tree.GetDiagnostics().Any(x=>x.Severity==DiagnosticSeverity.Error));
        var tokens=tree.GetRoot().DescendantTokens().Where(x=>x.IsKind(SyntaxKind.IdentifierToken)&&x.ValueText=="Missing").ToArray();
        Need(tokens.Length==1);return Site(tokens[0]);
    }
    private static void Selftest()
    {
        var tests=new (string,Shape,int,Shape)[]{
            ("class C { void M(){ F(default(Missing)); } }",Shape.PositionalArgument,0,Shape.PositionalArgument),
            ("class C { void M(){ F(x:(default(Missing))); } }",Shape.NamedArgument,1,Shape.NamedArgument),
            ("class C { void M(){ T x=default(Missing); } }",Shape.ExplicitLocalInitializer,0,Shape.ExplicitLocalInitializer),
            ("class C { void M(){ var x=((default(Missing))); } }",Shape.InferredLocalInitializer,2,Shape.InferredLocalInitializer),
            ("class C { T x=default(Missing); }",Shape.FieldInitializer,0,Shape.FieldInitializer),
            ("class C { T X {get;}=default(Missing); }",Shape.PropertyInitializer,0,Shape.PropertyInitializer),
            ("class C { void M(T x=default(Missing)){} }",Shape.ParameterDefault,0,Shape.ParameterDefault),
            ("class C { void M(){ x=default(Missing); } }",Shape.AssignmentRight,0,Shape.Other),
            ("class C { T M(){ return default(Missing); } }",Shape.Return,0,Shape.Return),
            ("class C { System.Collections.IEnumerable M(){yield return default(Missing);} }",Shape.YieldReturn,0,Shape.YieldReturn),
            ("class C { T M()=>default(Missing); }",Shape.ArrowBody,0,Shape.ArrowBody),
            ("class C { void M(){ System.Func<T> f=()=>default(Missing); } }",Shape.LambdaBody,0,Shape.LambdaBody),
            ("class C { T M(){ return (T)default(Missing); } }",Shape.CastOperand,0,Shape.Return),
            ("class C { T M(){ return b?default(Missing):x; } }",Shape.ConditionalTrue,0,Shape.Return),
            ("class C { T M(){ return b?x:default(Missing); } }",Shape.ConditionalFalse,0,Shape.Return),
            ("class C { T M(){ return default(Missing)?x:y; } }",Shape.ConditionalCondition,0,Shape.Return),
            ("class C { T M(){ return default(Missing)??x; } }",Shape.CoalesceLeft,0,Shape.Return),
            ("class C { T M(){ return x??default(Missing); } }",Shape.CoalesceRight,0,Shape.Return),
            ("class C { T M(){ return x switch { _=>default(Missing) }; } }",Shape.SwitchArm,0,Shape.SwitchArm),
            ("class C { T[] M(){ return new T[]{default(Missing)}; } }",Shape.ArrayOrCollectionInitializer,0,Shape.Return),
            ("class C { T M(){ return x+default(Missing); } }",Shape.OtherBinary,0,Shape.Return),
            ("class C { void M(){ F(typeof(Missing)); } }",Shape.NotDefault,0,Shape.NotDefault)
        };
        for(int k=0;k<tests.Length;k++)
        {
            var (s,i,p,o)=tests[k];
            try { Need(Fixture(s)==(i,p,o)); }
            catch { Console.WriteLine("GT_SCRIPT_DEFAULT_SHAPE_FIXTURE_FAILED="+k);throw; }
        }
        string a="class C { T M(){return default(Missing);} }";
        int col=a.IndexOf("Missing",StringComparison.Ordinal)+1;
        using var json=JsonDocument.Parse(JsonSerializer.Serialize(Analyze(a,"Missing",new[]{(1,col),(1,col+1)})));
        var r=json.RootElement;
        Need(r.GetProperty("missing_sites").GetInt32()==1 && r.GetProperty("immediate_shapes")[(int)Shape.Return].GetInt32()==1);
        bool duplicateRejected=false;
        try { Analyze(a,"Missing",new[]{(1,col),(1,col)}); } catch(InvalidOperationException) { duplicateRejected=true; }
        Need(duplicateRejected);
        Console.WriteLine("GT_SCRIPT_DEFAULT_SHAPE_SELFTEST_PASS="+(tests.Length+2));
    }
    private static string Hash(string p) { using var s=File.OpenRead(p);return Convert.ToHexString(SHA256.HashData(s)).ToLowerInvariant(); }
    private static int Main(string[] args)
    {
        try
        {
            if(args.Length==1&&args[0]=="--selftest"){Selftest();return 0;}
            Need(args.Length==1&&new FileInfo(args[0]).Length<=8*1024*1024);
            var raw=Console.In.ReadToEnd();Need(raw.Length<=65536);
            using var d=JsonDocument.Parse(raw);var j=d.RootElement;
            var hash=j.GetProperty("source_sha256").GetString();
            Need(Hash(args[0])==hash);
            var r=Analyze(File.ReadAllText(args[0]),j.GetProperty("token").GetString()??throw new InvalidOperationException(),
                j.GetProperty("positions").EnumerateArray().Select(x=>(x[0].GetInt32(),x[1].GetInt32())).ToArray());
            Need(Hash(args[0])==hash);
            Console.WriteLine(JsonSerializer.Serialize(r));return 0;
        }
        catch { Console.WriteLine("GT_SCRIPT_DEFAULT_SHAPE_INCONCLUSIVE");return 2; }
    }
}
