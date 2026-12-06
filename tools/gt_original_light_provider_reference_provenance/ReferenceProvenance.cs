// Static operand-reference proof. Raw token/owner/name/kind and strict Cecil
// signature are separate checks; no resolver fallback, no execution, no identities in output.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;
using SRM=System.Reflection.Metadata;
using TOK=System.Reflection.Metadata.Ecma335.MetadataTokens;

internal static partial class Program
{
    private static bool OwnerToken(SRM.MetadataReader reader,TypeReference t,int token,int depth=0)
    {
        if(depth>=32||t is TypeSpecification or GenericParameter||t.MetadataToken.ToInt32()!=token||TypeKey(t) is null)return false;
        if(t.DeclaringType is null)return VerifiedTypeToken(reader,t,token);
        int rid=token&0xffffff;int table=token&unchecked((int)0xff000000);
        if(rid==0)return false;
        if(table==0x01000000)
        {
            var row=reader.GetTypeReference(TOK.TypeReferenceHandle(rid));
            return row.ResolutionScope.Kind==SRM.HandleKind.TypeReference&&reader.GetString(row.Name)==t.Name&&reader.GetString(row.Namespace)==t.Namespace&&
                OwnerToken(reader,t.DeclaringType,TOK.GetToken(row.ResolutionScope),depth+1);
        }
        if(table==0x02000000)
        {
            var row=reader.GetTypeDefinition(TOK.TypeDefinitionHandle(rid));var owner=row.GetDeclaringType();
            return !owner.IsNil&&reader.GetString(row.Name)==t.Name&&reader.GetString(row.Namespace)==t.Namespace&&
                OwnerToken(reader,t.DeclaringType,TOK.GetToken(owner),depth+1);
        }
        return false;
    }
    private static string? FieldKey(FieldReference f)
    {
        var owner=TypeKey(f.DeclaringType);var value=TypeKey(f.FieldType);
        return owner is null||value is null?null:JsonSerializer.Serialize(new[]{owner,f.Name,value});
    }
    private static string? ReferenceKey(MemberReference r)=>r switch
    {
        FieldReference f=>FieldKey(f),MethodReference m=>MethodKey(m),_=>null
    };
    // 0 unsupported or inconsistent raw row; 1 MemberRef; 2 local definition row.
    private static int RawReferenceKind(SRM.MetadataReader reader,MemberReference r,bool field)
    {
        try
        {
            if(field!=(r is FieldReference)||(!field&&r is not MethodReference)||r is MethodSpecification)return 0;
            int rid=(int)r.MetadataToken.RID;if(rid<=0)return 0;
            if(r.MetadataToken.TokenType==TokenType.MemberRef)
            {
                var x=reader.GetMemberReference(TOK.MemberReferenceHandle(rid));
                var k=x.GetKind();
                if((field?k!=SRM.MemberReferenceKind.Field:k!=SRM.MemberReferenceKind.Method)||reader.GetString(x.Name)!=r.Name||
                   x.Parent.Kind is not (SRM.HandleKind.TypeDefinition or SRM.HandleKind.TypeReference)||reader.GetBlobBytes(x.Signature).Length==0)return 0;
                return OwnerToken(reader,r.DeclaringType,TOK.GetToken(x.Parent))?1:0;
            }
            if(field&&r is FieldDefinition&&r.MetadataToken.TokenType==TokenType.Field)
            {
                var x=reader.GetFieldDefinition(TOK.FieldDefinitionHandle(rid));
                return reader.GetString(x.Name)==r.Name&&reader.GetBlobBytes(x.Signature).Length>0&&
                    OwnerToken(reader,r.DeclaringType,TOK.GetToken(x.GetDeclaringType()))?2:0;
            }
            if(!field&&r is MethodDefinition&&r.MetadataToken.TokenType==TokenType.Method)
            {
                var x=reader.GetMethodDefinition(TOK.MethodDefinitionHandle(rid));
                return reader.GetString(x.Name)==r.Name&&reader.GetBlobBytes(x.Signature).Length>0&&
                    OwnerToken(reader,r.DeclaringType,TOK.GetToken(x.GetDeclaringType()))?2:0;
            }
            return 0;
        }
        catch{return 0;}
    }
    // 0 unsupported; 1 exact provider absent; 2 exact owner absent (including forwarders);
    // 3 ambiguous owner; 4 name absent; 5 strict signature/staticness mismatch;
    // 6 ambiguous exact match; 7 unique strict static member candidate.
    private static (int Outcome,MemberReference? Definition) MatchReference(MemberReference r,Code code,TypeDefinition[] owners)
    {
        string? key=ReferenceKey(r);
        if(key is null)return(0,null);
        if(owners.Length==0)return(2,null);
        if(owners.Length!=1)return(3,null);
        if(TypeKey(owners[0])!=TypeKey(r.DeclaringType))return(2,null);
        if(r is FieldReference)
        {
            var named=owners[0].Fields.Where(f=>f.Name==r.Name).ToArray();
            if(named.Length==0)return(4,null);
            if(code is not (Code.Ldfld or Code.Ldsfld))return(0,null);
            bool stat=code==Code.Ldsfld;
            var match=named.Where(f=>f.IsStatic==stat&&FieldKey(f)==key).ToArray();
            if(match.Length==1)return(7,match[0]);
            return(match.Length==0?5:6,null);
        }
        if(r is MethodReference m)
        {
            if(code is not (Code.Call or Code.Callvirt)||code==Code.Callvirt&&!m.HasThis)return(0,null);
            var named=owners[0].Methods.Where(f=>f.Name==r.Name).ToArray();
            if(named.Length==0)return(4,null);
            var match=named.Where(f=>f.IsStatic==!m.HasThis&&MethodKey(f)==key).ToArray();
            if(match.Length==1)return(7,match[0]);
            return(match.Length==0?5:6,null);
        }
        return(0,null);
    }
    private sealed class ReferenceCensus
    {
        // Rows are channel (terminal, reaching store, stack) x sink group (2) x kind (field,call).
        internal readonly int[][] Outcomes=Enumerable.Range(0,12).Select(_=>new int[8]).ToArray();
        internal readonly int[][] Tokens=Enumerable.Range(0,12).Select(_=>new int[3]).ToArray();
        internal readonly int[] Counts=new int[12];
        internal readonly int[] DistinctTokens=new int[12];
        internal readonly int[] DistinctDefinitions=new int[12];
        private readonly List<(int Row,MemberReference? Ref,Code Code,int Raw)> entries=new();
        private readonly SRM.MetadataReader reader;
        internal ReferenceCensus(SRM.MetadataReader r){reader=r;}
        internal void Add(int group,int channel,Instruction i,int kind)
        {
            Need(group is 0 or 1&&channel>=0&&channel<=2&&kind is 5 or 6);
            int row=channel*4+group*2+kind-5;
            var r=i.Operand as MemberReference;
            int raw=r is null?0:RawReferenceKind(reader,r,kind==5);
            Counts[row]++;Tokens[row][raw]++;
            entries.Add((row,r,i.OpCode.Code,raw));
            Need(entries.Count<=64);
        }
        internal void Finish(Dictionary<string,string> providers)
        {
            var refs=Enumerable.Range(0,12).Select(_=>new HashSet<int>()).ToArray();
            var defs=Enumerable.Range(0,12).Select(_=>new HashSet<(string,int)>()).ToArray();
            foreach(var e in entries)
            {
                if(e.Raw==0||e.Ref is null){Outcomes[e.Row][0]++;continue;}
                var r=e.Ref;refs[e.Row].Add(r.MetadataToken.ToInt32());
                if(ReferenceKey(r) is null||ExactScope(r.DeclaringType) is not string scope)
                {Outcomes[e.Row][0]++;continue;}
                if(!providers.TryGetValue(scope,out string? path)){Outcomes[e.Row][1]++;continue;}
                using var a=AssemblyDefinition.ReadAssembly(path,new ReaderParameters{ReadSymbols=false,InMemory=true});
                Need(a.Modules.Count==1&&a.Name.FullName==scope);
                var types=a.MainModule.GetTypes().Where(t=>t.FullName==r.DeclaringType.FullName).ToArray();
                var result=MatchReference(r,e.Code,types);Outcomes[e.Row][result.Outcome]++;
                if(result.Outcome==7)
                {
                    Need(result.Definition is not null&&result.Definition.MetadataToken.RID>0);
                    defs[e.Row].Add((scope,result.Definition!.MetadataToken.ToInt32()));
                }
            }
            for(int row=0;row<12;row++)
            {
                DistinctTokens[row]=refs[row].Count;DistinctDefinitions[row]=defs[row].Count;
                Need(Outcomes[row].Sum()==Counts[row]&&Tokens[row].Sum()==Counts[row]);
            }
        }
    }
    private static void ReferenceSelftest()
    {
        int n=0;
        void Check(bool pass){n++;if(!pass){Console.Error.WriteLine("GT_MANAGED_LIGHT_REFERENCE_SELFTEST_FAILED="+n);throw new InvalidOperationException("reference_selftest");}}
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("ReferenceFixtures",new Version(1,0)),"ReferenceFixtures",ModuleKind.Dll);
        var mod=a.MainModule;
        var t=new TypeDefinition("Fixtures","Target",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(t);
        var f=new FieldDefinition("F",FieldAttributes.Public|FieldAttributes.Static,mod.TypeSystem.Single);t.Fields.Add(f);
        var m=new MethodDefinition("M",MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Single);t.Methods.Add(m);
        m.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ldc_R4,1f));m.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));
        var extScope=new AssemblyNameReference("ExternalSynthetic",new Version(1,0));mod.AssemblyReferences.Add(extScope);
        var ext=new TypeReference("Fixtures","External",mod,extScope);
        var ef=new FieldReference("F",mod.TypeSystem.Single,ext);
        var em=new MethodReference("M",mod.TypeSystem.Single,ext){HasThis=false};
        var read=new MethodDefinition("Read",MethodAttributes.Static|MethodAttributes.Public,mod.TypeSystem.Void);t.Methods.Add(read);
        var il=read.Body.GetILProcessor();
        foreach(var i in new[]{Instruction.Create(OpCodes.Ldsfld,f),Instruction.Create(OpCodes.Call,m),Instruction.Create(OpCodes.Ldsfld,ef),Instruction.Create(OpCodes.Call,em)})
        {il.Append(i);il.Append(Instruction.Create(OpCodes.Pop));}
        il.Append(Instruction.Create(OpCodes.Ret));
        using var bytes=new MemoryStream();a.Write(bytes);byte[] image=bytes.ToArray();
        using var b=AssemblyDefinition.ReadAssembly(new MemoryStream(image));
        using var pe=new System.Reflection.PortableExecutable.PEReader(new MemoryStream(image));
        var reader=SRM.PEReaderExtensions.GetMetadataReader(pe);
        var bt=b.MainModule.GetType("Fixtures.Target");var body=bt.Methods.Single(x=>x.Name=="Read").Body.Instructions;
        var fr=(FieldReference)body[0].Operand;var mr=(MethodReference)body[2].Operand;
        var efr=(FieldReference)body[4].Operand;var emr=(MethodReference)body[6].Operand;
        Check(RawReferenceKind(reader,fr,true)==2);
        Check(RawReferenceKind(reader,mr,false)==2);
        Check(RawReferenceKind(reader,efr,true)==1);
        Check(RawReferenceKind(reader,emr,false)==1);
        Check(RawReferenceKind(reader,fr,false)==0);
        Check(MatchReference(fr,Code.Ldsfld,new[]{bt}).Outcome==7);
        Check(MatchReference(mr,Code.Call,new[]{bt}).Outcome==7);
        Check(MatchReference(fr,Code.Ldfld,new[]{bt}).Outcome==5);
        Check(MatchReference(fr,Code.Ldsfld,Array.Empty<TypeDefinition>()).Outcome==2);
        Check(MatchReference(fr,Code.Ldsfld,new[]{bt,bt}).Outcome==3);
        Check(MatchReference(new FieldReference("Missing",fr.FieldType,bt),Code.Ldsfld,new[]{bt}).Outcome==4);
        Check(MatchReference(new FieldReference(fr.Name,b.MainModule.TypeSystem.Int32,bt),Code.Ldsfld,new[]{bt}).Outcome==5);
        Check(MatchReference(efr,Code.Ldsfld,new[]{bt}).Outcome==2);
        var altered=new MethodReference(mr.Name,b.MainModule.TypeSystem.Int32,bt){HasThis=false};
        Check(MatchReference(altered,Code.Call,new[]{bt}).Outcome==5);
        bt.Fields.Add(new FieldDefinition(fr.Name,FieldAttributes.Public|FieldAttributes.Static,fr.FieldType));
        Check(MatchReference(fr,Code.Ldsfld,new[]{bt}).Outcome==6);
        var fake=new FieldReference("Altered",fr.FieldType,fr.DeclaringType){MetadataToken=fr.MetadataToken};
        Check(RawReferenceKind(reader,fake,true)==0);
        Console.WriteLine("GT_MANAGED_LIGHT_REFERENCE_SELFTEST_PASS="+n);
    }
}
