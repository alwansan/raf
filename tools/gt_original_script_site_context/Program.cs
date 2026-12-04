// Private compiler-site syntax and exact original owner family metadata census.
// Never resolve arbitrary assemblies, execute originals, output names or guess a fix.
using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;
using Microsoft.CodeAnalysis.CSharp.Syntax;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class Program
{
    private static void Need(bool v){if(!v)throw new InvalidOperationException();}
    private static string Hash(string path)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path))).ToLowerInvariant();
    private static IEnumerable<TypeDefinition> Family(TypeDefinition t)
    {
        yield return t;
        foreach(var n in t.NestedTypes)foreach(var v in Family(n))yield return v;
    }
    private static string? SyntaxNamespace(SyntaxNode node)
    {
        var pieces=new List<string>();
        foreach(var n in node.Ancestors().OfType<BaseNamespaceDeclarationSyntax>().Reverse())
        {
            var name=n.Name;
            if(name.DescendantNodesAndSelf().Any(x=>x is GenericNameSyntax or AliasQualifiedNameSyntax))return null;
            var identifiers=name.DescendantTokens().Where(t=>t.IsKind(SyntaxKind.IdentifierToken)).Select(t=>t.ValueText);
            pieces.Add(string.Join(".",identifiers));
        }
        return string.Join(".",pieces);
    }
    private static string TypeName(TypeDeclarationSyntax d)=>d.Identifier.ValueText+(d.Arity==0?"":"\x60"+d.Arity);
    private static TypeDefinition[] Types(SyntaxNode n,TypeDefinition[] family)
    {
        var ns=SyntaxNamespace(n);if(ns==null)return Array.Empty<TypeDefinition>();
        var chain=n.AncestorsAndSelf().OfType<TypeDeclarationSyntax>().Reverse().Select(TypeName).ToArray();
        if(chain.Length==0||chain.Length>32)return Array.Empty<TypeDefinition>();
        return family.Where(t=>{
            var stack=new List<string>();TypeReference? q=t;
            while(q!=null&&stack.Count<33){stack.Add(q.Name);q=q.DeclaringType;}
            if(q!=null||stack.Count!=chain.Length)return false;
            stack.Reverse();
            TypeReference root=t;while(root.DeclaringType!=null)root=root.DeclaringType;
            return root.Namespace==ns&&stack.SequenceEqual(chain,StringComparer.Ordinal);
        }).Take(2).ToArray();
    }
    // Mutually exclusive nearest role8 syntax contexts, not a semantic resolution.
    private static (int Role,GenericNameSyntax? Generic,int Slot) Context(SyntaxToken token)
    {
        for(SyntaxNode? n=token.Parent;n!=null;n=n.Parent)
        {
            if(n.Parent is TypeArgumentListSyntax list&&n is TypeSyntax type&&list.Parent is GenericNameSyntax g)
            {
                int index=list.Arguments.IndexOf(type);
                return index>=0?(1,g,index):(0,null,-1);
            }
            if(n.Parent is BaseTypeSyntax)return (2,null,-1);
            if(n.Parent is TypeOfExpressionSyntax)return (3,null,-1);
            if(n.Parent is DefaultExpressionSyntax)return (4,null,-1);
            if(n is StatementSyntax or MemberDeclarationSyntax)break;
        }
        return (0,null,-1);
    }
    private sealed record MemberShape(int Kind,string Name,int Arity,int Parameters,bool Static);
    private static MemberShape Member(SyntaxNode n)
    {
        foreach(var a in n.AncestorsAndSelf())
        {
            if(a is LocalFunctionStatementSyntax or AnonymousFunctionExpressionSyntax)return new(3,"",0,0,false);
            if(a is MethodDeclarationSyntax m)
                return m.ExplicitInterfaceSpecifier==null?new(1,m.Identifier.ValueText,m.Arity,m.ParameterList.Parameters.Count,m.Modifiers.Any(SyntaxKind.StaticKeyword)):new(3,"",0,0,false);
            if(a is ConstructorDeclarationSyntax c)
            {
                bool stat=c.Modifiers.Any(SyntaxKind.StaticKeyword);
                return new(2,stat?".cctor":".ctor",0,c.ParameterList.Parameters.Count,stat);
            }
            if(a is MemberDeclarationSyntax)return new(3,"",0,0,false);
        }
        return new(0,"",0,0,false);
    }
    private static MethodDefinition[] Methods(TypeDefinition type,MemberShape m)
    {
        if(m.Kind is not (1 or 2))return Array.Empty<MethodDefinition>();
        return type.Methods.Where(x=>x.Name==m.Name&&x.GenericParameters.Count==m.Arity&&x.Parameters.Count==m.Parameters&&x.IsStatic==m.Static).Take(2).ToArray();
    }
    // Only fixed categories leave the process; names never serialized.
    private static int TypeKind(TypeReference t)
    {
        if(t is GenericParameter)return 0;
        if(t is GenericInstanceType)return 1;
        if(t is TypeSpecification)return 2;
        if(t.Name.StartsWith("<",StringComparison.Ordinal)||t.Name.Contains(">",StringComparison.Ordinal))return 3;
        if(t.IsNested)return 4;
        return 5;
    }
    private static bool NameMatches(string metadataName,string sourceName,int arity)=>
        metadataName==sourceName||metadataName==sourceName+"\x60"+arity;
    private sealed class Result
    {
        public int Sites,Missing,ParseErrors,GenericSlotCandidates,TypeTokenCandidates,InitobjCandidates,BaseCandidates,UniqueMethodsWithBody;
        public int[] Roles=new int[5],TypeMatches=new int[3],MemberKinds=new int[4],MethodMatches=new int[4];
        public int[] GenericSlotKinds=new int[6],TypeTokenKinds=new int[6],InitobjKinds=new int[6],BaseKinds=new int[6];
        public int[] ExactOrArityNameMatches=new int[4];
        public int[] GenericSlotContainerKinds=new int[2];
        public void Candidate(TypeReference t,int[] histogram,int lane,string missing)
        {
            if(histogram.Sum()>=100000)throw new InvalidOperationException();
            histogram[TypeKind(t)]++;
            if(t.Name==missing||System.Text.RegularExpressions.Regex.IsMatch(t.Name,"^"+System.Text.RegularExpressions.Regex.Escape(missing)+"\x60[0-9]+$"))ExactOrArityNameMatches[lane]++;
        }
        public object Report()=>new {sites=Sites,missing_sites=Missing,parse_errors=ParseErrors,roles=Roles,
            type_matches=TypeMatches,member_kinds=MemberKinds,method_matches=MethodMatches,unique_methods_with_body=UniqueMethodsWithBody,
            generic_slot_candidates=GenericSlotCandidates,generic_slot_kinds=GenericSlotKinds,generic_slot_container_kinds=GenericSlotContainerKinds,
            type_token_candidates=TypeTokenCandidates,type_token_kinds=TypeTokenKinds,initobj_candidates=InitobjCandidates,initobj_kinds=InitobjKinds,
            base_candidates=BaseCandidates,base_kinds=BaseKinds,exact_or_arity_name_matches=ExactOrArityNameMatches,
            exact_instruction_mapping_verified=false,semantic_binding_verified=false};
    }
    private static void GenericType(TypeReference? t,GenericNameSyntax g,int slot,string missing,Result r,int depth=0)
    {
        if(t==null)return;
        Need(depth<=32);
        if(t is GenericInstanceType gi)
        {
            if(gi.GenericArguments.Count==g.Arity&&NameMatches(gi.ElementType.Name,g.Identifier.ValueText,g.Arity))
            {
                Need(slot>=0&&slot<gi.GenericArguments.Count);
                r.Candidate(gi.GenericArguments[slot],r.GenericSlotKinds,0,missing);
                r.GenericSlotCandidates++;r.GenericSlotContainerKinds[0]++;
            }
            foreach(var arg in gi.GenericArguments)GenericType(arg,g,slot,missing,r,depth+1);
        }
        else if(t is TypeSpecification spec)GenericType(spec.ElementType,g,slot,missing,r,depth+1);
    }
    private static void ScanMethod(MethodDefinition m,int role,GenericNameSyntax? g,int slot,string token,Result r)
    {
        if(!m.HasBody)return;
        r.UniqueMethodsWithBody++;
        Need(m.Body.Instructions.Count<=200000);
        if(role==1&&g!=null)
        {
            GenericType(m.ReturnType,g,slot,token,r);
            foreach(var p in m.Parameters)GenericType(p.ParameterType,g,slot,token,r);
            foreach(var v in m.Body.Variables)GenericType(v.VariableType,g,slot,token,r);
        }
        foreach(var i in m.Body.Instructions)
        {
            if(role==3&&i.OpCode.Code==Code.Ldtoken&&i.Operand is TypeReference tt)
            {
                r.Candidate(tt,r.TypeTokenKinds,1,token);r.TypeTokenCandidates++;
            }
            if(role==4&&i.OpCode.Code==Code.Initobj&&i.Operand is TypeReference it)
            {
                r.Candidate(it,r.InitobjKinds,2,token);r.InitobjCandidates++;
            }
            if(role!=1||g==null)continue;
            switch(i.Operand)
            {
                case TypeReference t: GenericType(t,g,slot,token,r);break;
                case FieldReference f:GenericType(f.DeclaringType,g,slot,token,r);GenericType(f.FieldType,g,slot,token,r);break;
                case MethodReference mr:
                    if(mr is GenericInstanceMethod gm&&gm.GenericArguments.Count==g.Arity&&NameMatches(gm.ElementMethod.Name,g.Identifier.ValueText,g.Arity))
                    {
                        Need(slot>=0&&slot<gm.GenericArguments.Count);
                        r.Candidate(gm.GenericArguments[slot],r.GenericSlotKinds,0,token);r.GenericSlotCandidates++;r.GenericSlotContainerKinds[1]++;
                    }
                    GenericType(mr.DeclaringType,g,slot,token,r);
                    GenericType(mr.ReturnType,g,slot,token,r);
                    foreach(var p in mr.Parameters)GenericType(p.ParameterType,g,slot,token,r);
                    break;
            }
        }
    }
    private static Result Analyze(string source,string token,(int Line,int Column)[] positions,TypeDefinition[] family)
    {
        Need(source.Length<=8*1024*1024&&token.Length>0&&token.Length<=256&&positions.Length<=32&&positions.Distinct().Count()==positions.Length);
        var tree=CSharpSyntaxTree.ParseText(source);var root=tree.GetRoot();var text=tree.GetText();
        var r=new Result{Sites=positions.Length,ParseErrors=tree.GetDiagnostics().Count(x=>x.Severity==DiagnosticSeverity.Error)};
        foreach(var (line,col) in positions)
        {
            if(line<=0||line>text.Lines.Count||col<=0||col>text.Lines[line-1].Span.Length){r.Missing++;continue;}
            int off=text.Lines[line-1].Start+col-1;
            var t=root.FindToken(off);
            if(!t.IsKind(SyntaxKind.IdentifierToken)||t.ValueText!=token||t.SpanStart!=off||t.Parent==null){r.Missing++;continue;}
            var (role,g,slot)=Context(t);r.Roles[role]++;
            var types=Types(t.Parent,family);r.TypeMatches[types.Length]++;
            var member=Member(t.Parent);r.MemberKinds[member.Kind]++;
            if(types.Length!=1||member.Kind is not (1 or 2))
            {
                r.MethodMatches[0]++;
                if(types.Length==1&&role==2)
                {
                    var type=types[0];var bases=type.Interfaces.Select(x=>x.InterfaceType).ToList();
                    if(type.BaseType!=null)bases.Add(type.BaseType);
                    foreach(var b in bases){r.Candidate(b,r.BaseKinds,3,token);r.BaseCandidates++;}
                }
                continue;
            }
            var methods=Methods(types[0],member);r.MethodMatches[1+methods.Length]++;
            if(methods.Length==1)ScanMethod(methods[0],role,g,slot,token,r);
        }
        Need(r.Roles.Sum()+r.Missing==r.Sites&&r.TypeMatches.Sum()==r.Roles.Sum()&&r.MemberKinds.Sum()==r.Roles.Sum()&&r.MethodMatches.Sum()==r.Roles.Sum());
        return r;
    }
    private static (int,int) Pos(string s,string token,int from=0)
    {
        int p=s.IndexOf(token,from,StringComparison.Ordinal);Need(p>=0);
        return (1,p+1);
    }
    private static void Selftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Synthetic",new Version(1,0)),"Synthetic",ModuleKind.Dll);
        var m=a.MainModule;var owner=new TypeDefinition("N","C",Mono.Cecil.TypeAttributes.Public|Mono.Cecil.TypeAttributes.Class,m.TypeSystem.Object);m.Types.Add(owner);
        var f=new MethodDefinition("M",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.Static,m.TypeSystem.Void);owner.Methods.Add(f);
        var actual=new TypeReference("N","Actual",m,m.TypeSystem.CoreLibrary);
        var il=f.Body.GetILProcessor();il.Emit(OpCodes.Ldtoken,actual);il.Emit(OpCodes.Pop);il.Emit(OpCodes.Initobj,actual);il.Emit(OpCodes.Ret);
        Result A(string s)=>Analyze(s,"Missing",new[]{Pos(s,"Missing")},new[]{owner});
        var t=A("namespace N { class C { static void M() { var x=typeof(Missing); } } }");
        Need(t.Roles[3]==1&&t.TypeMatches[1]==1&&t.MethodMatches[2]==1&&t.TypeTokenCandidates==1&&t.TypeTokenKinds[5]==1);
        var d=A("namespace N { class C { static void M() { var x=default(Missing); } } }");
        Need(d.Roles[4]==1&&d.InitobjCandidates==1);
        var b=A("namespace N { class C : Missing {} }");Need(b.Roles[2]==1&&b.BaseCandidates==1);
        var g=A("namespace N { class C { static void M() { F<Missing>(); } } }");Need(g.Roles[1]==1&&g.GenericSlotCandidates==0);
        var wrong=A("namespace X { class C { static void M() { var x=typeof(Missing); } } }");Need(wrong.TypeMatches[0]==1&&wrong.MethodMatches[0]==1);
        var overloaded=new MethodDefinition("M",Mono.Cecil.MethodAttributes.Public|Mono.Cecil.MethodAttributes.Static,m.TypeSystem.Int32);owner.Methods.Add(overloaded);
        Need(A("namespace N { class C { static void M() { var x=typeof(Missing); } } }").MethodMatches[3]==1);
        var invalid=Analyze("class C { Missing x; }","Missing",new[]{(1,12)},new[]{owner});Need(invalid.Missing==1);
        var genericMethod=new MethodReference("F",m.TypeSystem.Void,owner);genericMethod.GenericParameters.Add(new GenericParameter("T",genericMethod));
        var instance=new GenericInstanceMethod(genericMethod);instance.GenericArguments.Add(actual);il.Emit(OpCodes.Call,instance);
        owner.Methods.Remove(overloaded);
        var match=A("namespace N { class C { static void M() { F<Missing>(); } } }");
        Need(match.GenericSlotCandidates==1&&match.GenericSlotContainerKinds[1]==1&&match.GenericSlotKinds[5]==1);
        Console.WriteLine("GT_SCRIPT_SITE_CONTEXT_SELFTEST_PASS=8");
    }
    private static int Main(string[] args)
    {
        try
        {
            if(args.Length==1&&args[0]=="--selftest"){Selftest();return 0;}
            Need(args.Length==2);
            var raw=Console.In.ReadToEnd();Need(raw.Length<=65536);
            using var doc=JsonDocument.Parse(raw);var j=doc.RootElement;
            var token=j.GetProperty("token").GetString()??throw new InvalidOperationException();
            var sourceHash=j.GetProperty("source_sha256").GetString();var dllHash=j.GetProperty("assembly_sha256").GetString();
            var ids=j.GetProperty("type_rids").EnumerateArray().Select(x=>x.GetInt32()).ToArray();
            var pos=j.GetProperty("positions").EnumerateArray().Select(x=>(x[0].GetInt32(),x[1].GetInt32())).ToArray();
            Need(ids.Length>0&&ids.Length<=512&&ids.Distinct().Count()==ids.Length);
            Need(new FileInfo(args[0]).Length<=8*1024*1024&&new FileInfo(args[1]).Length<=128*1024*1024);
            Need(Hash(args[0])==sourceHash&&Hash(args[1])==dllHash);
            using var asm=AssemblyDefinition.ReadAssembly(args[1],new ReaderParameters{InMemory=true,ReadSymbols=false});
            Need(asm.Modules.Count==1&&asm.Name.Name==j.GetProperty("assembly").GetString());
            var family=ids.Select(x=>asm.MainModule.LookupToken(new MetadataToken(TokenType.TypeDef,x)) as TypeDefinition??throw new InvalidOperationException()).ToArray();
            var roots=family.Where(x=>!x.IsNested).ToArray();Need(roots.Length==1&&Family(roots[0]).ToHashSet().SetEquals(family));
            var r=Analyze(File.ReadAllText(args[0]),token,pos,family);
            Need(Hash(args[0])==sourceHash&&Hash(args[1])==dllHash);
            Console.WriteLine(JsonSerializer.Serialize(r.Report()));return 0;
        }
        catch{Console.WriteLine("GT_SCRIPT_SITE_CONTEXT_INCONCLUSIVE");return 2;}
    }
}
