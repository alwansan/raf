using System.Text.Json;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;

internal static class Program
{
    private static void Need(bool x){if(!x)throw new InvalidOperationException();}
    // Syntax categories are observations, not type resolution.
    private static int Role(SyntaxToken token)
    {
        var p=token.Parent;
        if(p==null)return 0;
        if(p is not SimpleNameSyntax)return 1;
        for(SyntaxNode? n=p;n!=null;n=n.Parent)
        {
            if(n.Parent is QualifiedNameSyntax or AliasQualifiedNameSyntax)return 2;
            if(n.Parent is VariableDeclarationSyntax d&&d.Type==n)return 3;
            if(n.Parent is ParameterSyntax q&&q.Type==n)return 4;
            if(n.Parent is MethodDeclarationSyntax m&&m.ReturnType==n ||
               n.Parent is PropertyDeclarationSyntax pr&&pr.Type==n)return 5;
            if(n.Parent is CastExpressionSyntax cast&&cast.Type==n)return 6;
            if(n.Parent is ObjectCreationExpressionSyntax obj&&obj.Type==n)return 7;
            if(n.Parent is TypeArgumentListSyntax or BaseTypeSyntax or TypeOfExpressionSyntax or DefaultExpressionSyntax)return 8;
            if(n.Parent is UsingDirectiveSyntax or AttributeSyntax)return 9;
            if(n.Parent is MemberAccessExpressionSyntax)return 10;
            if(n.Parent is ExpressionSyntax&&n.Parent is not TypeSyntax)return 11;
            if(n.Parent is StatementSyntax or MemberDeclarationSyntax)break;
        }
        return 12;
    }
    private sealed record Scan(int Tokens,int[] Roles,int[] Sites,int Errors,int MissingSites);
    private static Scan Analyze(string source,string name,(int Line,int Column)[] positions)
    {
        Need(source.Length<=8*1024*1024&&name.Length>0&&name.Length<=256&&positions.Length<=100);
        var tree=CSharpSyntaxTree.ParseText(source,new CSharpParseOptions(LanguageVersion.Latest));
        var root=tree.GetRoot();var text=tree.GetText();
        var roles=new int[13];var sites=new int[13];int missing=0;
        foreach(var token in root.DescendantTokens())
            if(token.IsKind(SyntaxKind.IdentifierToken)&&token.ValueText==name)roles[Role(token)]++;
        foreach(var (line,col) in positions)
        {
            if(line<=0||line>text.Lines.Count||col<=0||col>text.Lines[line-1].Span.Length){missing++;continue;}
            int offset=text.Lines[line-1].Start+col-1;
            var token=root.FindToken(offset);
            if(!token.IsKind(SyntaxKind.IdentifierToken)||token.ValueText!=name||token.SpanStart!=offset){missing++;continue;}
            sites[Role(token)]++;
        }
        return new Scan(roles.Sum(),roles,sites,tree.GetDiagnostics().Count(d=>d.Severity==DiagnosticSeverity.Error),missing);
    }
    private static void Selftest()
    {
        var a=Analyze("class C { Missing f; }","Missing",new[]{(1,11)});
        Need(a.Tokens==1&&a.Sites[3]==1&&a.MissingSites==0&&a.Errors==0);
        Need(Analyze("class C { Missing f; }","Missing",new[]{(1,12)}).MissingSites==1);
        Need(Analyze("class C { global::X.Missing f; }","Missing",Array.Empty<(int,int)>()).Roles[2]==1);
        Need(Analyze("class C { void M(Missing x) {} }","Missing",Array.Empty<(int,int)>()).Roles[4]==1);
        Need(Analyze("class C { string x = \"Missing\"; /* Missing */ }","Missing",Array.Empty<(int,int)>()).Tokens==0);
        Need(Analyze("class C { @Missing f; }","Missing",new[]{(1,11)}).Sites[3]==1);
        Console.WriteLine("GT_QUALIFIED_TRIAL_SYNTAX_SELFTEST_PASS=6");
    }
    private static int Main(string[] args)
    {
        try
        {
            if(args.Length==1&&args[0]=="--selftest"){Selftest();return 0;}
            Need(args.Length==2);
            string req=Console.In.ReadToEnd();Need(req.Length<=65536);
            using var doc=JsonDocument.Parse(req);var j=doc.RootElement;
            var token=j.GetProperty("name").GetString()??throw new InvalidOperationException();
            var positions=j.GetProperty("locations").EnumerateArray().Select(x=>(x[0].GetInt32(),x[1].GetInt32())).ToArray();
            Need(new FileInfo(args[0]).Length<=8*1024*1024&&new FileInfo(args[1]).Length<=8*1024*1024);
            var baseline=Analyze(File.ReadAllText(args[0]),token,positions);
            var alternate=Analyze(File.ReadAllText(args[1]),token,Array.Empty<(int,int)>());
            Need(baseline.Sites.Sum()+baseline.MissingSites==positions.Length);
            Console.WriteLine(JsonSerializer.Serialize(new {baseline_tokens=baseline.Tokens,alternate_tokens=alternate.Tokens,
                baseline_roles=baseline.Roles,alternate_roles=alternate.Roles,baseline_site_roles=baseline.Sites,
                baseline_missing_sites=baseline.MissingSites,baseline_parse_errors=baseline.Errors,alternate_parse_errors=alternate.Errors}));
            return 0;
        }
        catch{Console.WriteLine("GT_QUALIFIED_TRIAL_SYNTAX_INCONCLUSIVE");return 2;}
    }
}
