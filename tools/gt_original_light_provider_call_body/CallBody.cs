// Static bounded body census of previously authenticated raw candidates only.
// No provider execution, relaxed strict matching or raw game IL publication.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;
using SRM=System.Reflection.Metadata;
using TOK=System.Reflection.Metadata.Ecma335.MetadataTokens;
using PE=System.Reflection.PortableExecutable;
internal static partial class Program
{
    // outcome: 0 unsupported/inconsistent, 1 no managed body, 2 exact bounded IL body.
    // Counts: bytes, instructions, locals, EH, ret, call/callvirt/newobj,
    // field loads/stores, branches, throw/rethrow.
    private static (int Outcome,int[] Counts) ReadBoundedBody(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d)
    {
        int[] empty=new int[9];
        try
        {
            if(RawReferenceKind(reader,d,false)!=2)return(0,empty);
            var raw=reader.GetMethodDefinition(TOK.MethodDefinitionHandle((int)d.MetadataToken.RID));
            if((int)raw.Attributes!=(int)d.Attributes||(int)raw.ImplAttributes!=(int)d.ImplAttributes||
                raw.RelativeVirtualAddress!=d.RVA)return(0,empty);
            if(d.RVA==0)return(!d.HasBody?1:0,empty);
            if(!d.HasBody)return(0,empty);
            var rb=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA);
            int size=rb.GetILBytes()?.Length??0;
            var body=d.Body;
            if(size<=0||size>65536||size!=body.CodeSize||rb.ExceptionRegions.Length!=body.ExceptionHandlers.Count||
                body.Instructions.Count<=0||body.Instructions.Count>8192||body.Variables.Count>1024)return(0,empty);
            var ins=body.Instructions;
            if(ins[0].Offset!=0||ins.Zip(ins.Skip(1),(x,y)=>x.Offset+x.GetSize()==y.Offset).Any(x=>!x)||
                ins[ins.Count-1].Offset+ins[ins.Count-1].GetSize()!=size)return(0,empty);
            var counts=new[]{size,ins.Count,body.Variables.Count,body.ExceptionHandlers.Count,
                ins.Count(x=>x.OpCode.Code==Code.Ret),
                ins.Count(x=>x.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj),
                ins.Count(x=>x.OpCode.Code is Code.Ldfld or Code.Ldsfld or Code.Stfld or Code.Stsfld or Code.Ldflda or Code.Ldsflda),
                ins.Count(x=>x.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch),
                ins.Count(x=>x.OpCode.Code is Code.Throw or Code.Rethrow)};
            return(2,counts);
        }
        catch{return(0,empty);}
    }
    private sealed class CallBodyCensus
    {
        // group 0 intrinsic-only; group 1 coded endpoints
        internal readonly int[] Occurrences=new int[2];
        private readonly Dictionary<int,(string,int)> map=new();
        private readonly Dictionary<(string,int),(int Group,int Outcome,int[] Counts)> bodies=new();
        internal void Add(int row,SRM.MetadataReader sr,MethodReference call,TypeDefinition[] types,string path,Dictionary<string,string> providers)
        {
            Need(row>=0&&row<12&&row%2==1&&types.Length==1&&TypeKey(types[0])==TypeKey(call.DeclaringType));
            var t=types[0];var named=t.Methods.Where(x=>x.Name==call.Name).ToArray();
            Need(named.Length==1);
            var d=named[0];
            using var pe=new PE.PEReader(File.OpenRead(path));
            var tr=SRM.PEReaderExtensions.GetMetadataReader(pe);
            var endpoint=EndpointPair(sr,call,tr,d,(a,b)=>CodedEndpoint(a,b,providers));
            int group=endpoint.Outcome==4?1:endpoint.Outcome==2&&RawIntrinsicIdentity(sr,call,tr,d)==2?0:-1;
            Need(group>=0);
            string? scope=ExactScope(t);Need(scope is not null&&d.MetadataToken.TokenType==TokenType.Method);
            var key=(scope!,d.MetadataToken.ToInt32());int token=call.MetadataToken.ToInt32();
            if(map.TryGetValue(token,out var existing))Need(existing==key);else map.Add(token,key);
            Occurrences[group]++;
            var q=ReadBoundedBody(pe,tr,d);
            if(bodies.TryGetValue(key,out var previous))
                Need(previous.Group==group&&previous.Outcome==q.Outcome&&previous.Counts.SequenceEqual(q.Counts));
            else bodies.Add(key,(group,q.Outcome,q.Counts));
            Need(bodies.Count<=4&&map.Count<=4);
        }
        internal object Snapshot()
        {
            int[][] outcomes=Enumerable.Range(0,2).Select(_=>new int[3]).ToArray();
            int[][] counts=Enumerable.Range(0,2).Select(_=>new int[9]).ToArray();
            foreach(var body in bodies.Values)
            {
                outcomes[body.Group][body.Outcome]++;
                for(int j=0;j<9;j++)counts[body.Group][j]+=body.Counts[j];
            }
            return new {occurrences=Occurrences,distinct_refs=map.Count,distinct_definitions=bodies.Count,
                body_outcomes=outcomes,body_counts=counts};
        }
    }
    private static void CallBodySelftest()
    {
        int n=0;
        void Check(bool pass){n++;if(!pass){Console.Error.WriteLine("GT_MANAGED_LIGHT_CALL_BODY_SELFTEST_FAILED="+n);throw new InvalidOperationException("call_body_selftest");}}
        using var asm=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("BodyFixture",new Version(1,0)),"BodyFixture",ModuleKind.Dll);
        var m=asm.MainModule;
        var t=new TypeDefinition("Fixtures","Target",TypeAttributes.Public|TypeAttributes.Abstract,m.TypeSystem.Object);m.Types.Add(t);
        var f=new FieldDefinition("F",FieldAttributes.Public|FieldAttributes.Static,m.TypeSystem.Int32);t.Fields.Add(f);
        var plain=new MethodDefinition("Plain",MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Void);t.Methods.Add(plain);
        plain.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
        var mixed=new MethodDefinition("Mixed",MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Void);t.Methods.Add(mixed);
        mixed.Body.Instructions.Add(Instruction.Create(OpCodes.Ldsfld,f));
        mixed.Body.Instructions.Add(Instruction.Create(OpCodes.Pop));
        mixed.Body.Instructions.Add(Instruction.Create(OpCodes.Call,plain));
        var ret=Instruction.Create(OpCodes.Ret);
        mixed.Body.Instructions.Add(Instruction.Create(OpCodes.Br_S,ret));
        mixed.Body.Instructions.Add(ret);
        var absent=new MethodDefinition("Absent",MethodAttributes.Public|MethodAttributes.Abstract|MethodAttributes.Virtual,m.TypeSystem.Void);t.Methods.Add(absent);
        using var stream=new MemoryStream();asm.Write(stream);byte[] data=stream.ToArray();
        using var parsed=AssemblyDefinition.ReadAssembly(new MemoryStream(data));
        using var pe=new PE.PEReader(new MemoryStream(data));
        var r=SRM.PEReaderExtensions.GetMetadataReader(pe);
        var td=parsed.MainModule.GetType("Fixtures.Target");
        var a=ReadBoundedBody(pe,r,td.Methods.Single(x=>x.Name=="Plain"));
        var b=ReadBoundedBody(pe,r,td.Methods.Single(x=>x.Name=="Mixed"));
        var c=ReadBoundedBody(pe,r,td.Methods.Single(x=>x.Name=="Absent"));
        Check(a.Outcome==2);Check(a.Counts.SequenceEqual(new[]{1,1,0,0,1,0,0,0,0}));
        Check(b.Outcome==2);Check(b.Counts[1]==5&&b.Counts[4]==1&&b.Counts[5]==1&&b.Counts[6]==1&&b.Counts[7]==1);
        Check(b.Counts[0]>b.Counts[1]&&b.Counts[2]==0&&b.Counts[3]==0&&b.Counts[8]==0);
        Check(c.Outcome==1);Check(c.Counts.All(x=>x==0));
        Console.WriteLine("GT_MANAGED_LIGHT_CALL_BODY_SELFTEST_PASS="+n);
    }
}
