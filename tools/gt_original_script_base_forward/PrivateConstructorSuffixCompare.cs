// Count-only private diagnostic for exact reauthenticated constructor mismatch sites.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using Mono.Cecil;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

internal static partial class Program
{
    private static int CompareFullInitializerForwarding(string[] args)
    {
        Need(args.Length==4);
        var raw=Console.In.ReadToEnd();Need(raw.Length<=65536);
        using var doc=JsonDocument.Parse(raw);var j=doc.RootElement;
        var token=j.GetProperty("token").GetString()??throw new InvalidOperationException();
        var assembly=j.GetProperty("assembly").GetString();
        var sourceHash=j.GetProperty("source_sha256").GetString();
        var originalHash=j.GetProperty("assembly_sha256").GetString();
        var rebuiltHash=j.GetProperty("rebuilt_sha256").GetString();
        var ids=j.GetProperty("type_rids").EnumerateArray().Select(x=>x.GetInt32()).ToArray();
        var pos=j.GetProperty("positions").EnumerateArray().Select(x=>(x[0].GetInt32(),x[1].GetInt32())).ToArray();
        Need(ids.Length>0&&ids.Length<=512&&ids.Distinct().Count()==ids.Length&&pos.Length==2&&pos.Distinct().Count()==2);
        Need(new FileInfo(args[1]).Length<=8*1024*1024&&new FileInfo(args[2]).Length<=128*1024*1024&&new FileInfo(args[3]).Length<=128*1024*1024);
        Need(Hash(args[1])==sourceHash&&Hash(args[2])==originalHash&&Hash(args[3])==rebuiltHash);
        using var orig=AssemblyDefinition.ReadAssembly(args[2],new ReaderParameters{InMemory=true,ReadSymbols=false});
        using var rebuilt=AssemblyDefinition.ReadAssembly(args[3],new ReaderParameters{InMemory=true,ReadSymbols=false});
        Need(orig.Modules.Count==1&&rebuilt.Modules.Count==1&&orig.Name.Name==assembly&&rebuilt.Name.Name==assembly);
        var family=ids.Select(x=>orig.MainModule.LookupToken(new MetadataToken(TokenType.TypeDef,x)) as TypeDefinition??throw new InvalidOperationException()).ToArray();
        var roots=family.Where(x=>!x.IsNested).ToArray();Need(roots.Length==1&&Family(roots[0]).ToHashSet().SetEquals(family));
        var all=rebuilt.MainModule.Types.SelectMany(Family).Take(50001).ToArray();Need(all.Length<=50000);
        var source=File.ReadAllText(args[1]);var tree=CSharpSyntaxTree.ParseText(source);var text=tree.GetText();var root=tree.GetRoot();
        Need(!tree.GetDiagnostics().Any(x=>x.Severity==DiagnosticSeverity.Error));
        var originalSeen=new HashSet<MethodDefinition>();var rebuiltSeen=new HashSet<MethodDefinition>();
        var reports=new List<object>();var diagnostics=new List<object>();var slotReports=new List<object>();var suffixReports=new List<SuffixReport>();
        foreach(var (line,col) in pos)
        {
            Need(line>0&&line<=text.Lines.Count&&col>0&&col<=text.Lines[line-1].Span.Length);
            int off=text.Lines[line-1].Start+col-1;var t=root.FindToken(off);
            Need(t.IsKind(SyntaxKind.IdentifierToken)&&t.ValueText==token&&t.SpanStart==off);
            var parent=t.Parent??throw new InvalidOperationException();
            var types=Types(parent,family);Need(types.Length==1);
            var member=Member(parent);Need(member.Kind==2);
            var methods=Methods(types[0],member);Need(methods.Length==1&&methods[0].HasBody&&originalSeen.Add(methods[0]));
            var m=methods[0];Need(ScanForward(m,t).status==5&&ProvenSurgicalForwardSpan(m,t).HasValue);
            var old=DirectPrefix(m);Need(old!=null);
            var typeMatches=all.Where(x=>PairedType(m.DeclaringType,x,orig.MainModule,rebuilt.MainModule)).Take(2).ToArray();
            var candidates=typeMatches.Length==1?typeMatches[0].Methods.Where(x=>x.IsConstructor&&x.HasThis==m.HasThis&&x.Parameters.Count==m.Parameters.Count).Take(129).ToArray():Array.Empty<MethodDefinition>();
            Need(candidates.Length<=128);
            var exact=candidates.Where(x=>PairedMethodSignature(m,x)).Take(2).ToArray();
            bool unique=exact.Length==1&&rebuiltSeen.Add(exact[0]);
            var newer=unique?DirectPrefix(exact[0]):null;
            bool order=newer!=null&&old!.Arguments.SequenceEqual(newer.Arguments);
            bool parity=unique&&PairedForwardingPrefix(m,exact[0]);
            Need(unique&&exact[0].HasBody);
            var rb=exact[0];Need(parity);suffixReports.Add(DiagnoseSuffix(m,rb));var rbBase=rb.DeclaringType.BaseType??throw new InvalidOperationException();
            var left=orig.MainModule;var right=rebuilt.MainModule;
            var before=DiagnosePrefix(m);var after=DiagnosePrefix(rb);
            Need(before.StrictDirectPrefix);
            var declaredBase=PairedType(m.DeclaringType.BaseType??throw new InvalidOperationException(),rbBase,left,right);
            bool callSignature=false;
            if(after.ExactBaseCalls==1)
            {
                var call=rb.Body.Instructions.Single(i=>i.OpCode.Code==Mono.Cecil.Cil.Code.Call&&i.Operand is MethodReference k&&k.Name==".ctor"&&ExactType(k.DeclaringType,rbBase));
                var c=old!.Call;var d=(MethodReference)call.Operand;
                callSignature=c.Name==d.Name&&c.HasThis==d.HasThis&&c.ExplicitThis==d.ExplicitThis&&c.CallingConvention==d.CallingConvention&&
                    PairedType(c.DeclaringType,d.DeclaringType,left,right)&&PairedType(c.ReturnType,d.ReturnType,left,right)&&
                    c.Parameters.Count==d.Parameters.Count&&c.Parameters.Zip(d.Parameters,(p,q)=>PairedType(p.ParameterType,q.ParameterType,left,right)).All(v=>v);
            }
            diagnostics.Add(new {original=before,rebuilt=after,declared_base_type_exact=declaredBase,base_call_signature_exact=callSignature});
            var originalSlots=ClassifyPrefixSlots(m);var rebuiltSlots=ClassifyPrefixSlots(rb);
            Need(declaredBase&&callSignature&&originalSlots is not null&&originalSlots.Length==4);
            slotReports.Add(new {original=originalSlots,rebuilt=rebuiltSlots});
            reports.Add(new {rebuilt_type_matches=typeMatches.Length,rebuilt_constructor_shape_candidates=candidates.Length,
                exact_signature_matches=exact.Length,unique_rebuilt_method=unique,original_direct_prefix=true,
                rebuilt_direct_prefix=newer!=null,argument_order_exact=order,base_call_and_prefix_exact=parity});
        }
        Need(reports.Count==2&&originalSeen.Count==2);
        Need(Hash(args[1])==sourceHash&&Hash(args[2])==originalHash&&Hash(args[3])==rebuiltHash);
        Console.WriteLine(JsonSerializer.Serialize(new {sites=2,rows=reports,diagnostics=diagnostics,slots=slotReports,suffix=suffixReports,whole_method_equivalence_verified=false}));
        return 0;
    }
}
