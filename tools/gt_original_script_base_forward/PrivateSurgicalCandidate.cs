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

internal static partial class Program
{
    private static void WritePrivateSurgicalCandidate(string sourcePath,string destination,string token,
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
            var edit=ProvenSurgicalForwardSpan(methods[0],t);Need(edit.HasValue);
            edits.Add(edit.GetValueOrDefault());
        }
        string? edited=ApplySurgicalForwardSpans(source,edits,2);Need(edited!=null);
        byte[] payload=utf8.GetBytes(edited!);
        using var stream=new FileStream(destination,FileMode.CreateNew,FileAccess.Write,FileShare.None);
        if(bom)stream.Write(bytes,0,3);
        stream.Write(payload,0,payload.Length);
    }
}
