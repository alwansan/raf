// Read-only join of historically observed producer instructions to the exact
// RenderSettings sink instruction and containing original method. Counts only.
using System;
using System.Linq;
using System.IO;
using System.Collections.Generic;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;
using SRM=System.Reflection.Metadata;
using PE=System.Reflection.PortableExecutable;

internal static partial class Program
{
    private sealed class SinkAssociationResult
    {
        // Unsupported caller body, rejected raw/shape, exact raw occurrence.
        internal int[] Admission=new int[3],Focus=new int[10],DirectSink=new int[3];
        // Per physical input slot: direct producer categories and bounded
        // backwards stack origin outcomes. A category is not a value.
        internal int[][] Inputs=Enumerable.Range(0,3).Select(_=>new int[10]).ToArray();
        internal int[][] Flow=Enumerable.Range(0,3).Select(_=>new int[5]).ToArray();
        internal object Snapshot()=>new {admission=Admission,focus=Focus,direct_sink=DirectSink,inputs=Inputs,flow=Flow};
    }
    private static SinkAssociationResult ReadSinkAssociation(PE.PEReader pe,SRM.MetadataReader reader,
        MethodDefinition caller,Instruction sink,Instruction origin)
    {
        var a=new SinkAssociationResult();
        if(ReadBoundedBody(pe,reader,caller).Outcome!=2){a.Admission[0]=1;return a;}
        if(!caller.Body.Instructions.Contains(sink)||!caller.Body.Instructions.Contains(origin)||
           sink.OpCode.Code!=Code.Call||origin.OpCode.Code!=Code.Call||
           sink.Operand is not MethodReference sm||origin.Operand is not MethodReference om||
           sm.HasThis||sm.Parameters.Count!=1||sm.ReturnType.MetadataType!=MetadataType.Void||
           sm.DeclaringType.FullName!="UnityEngine.RenderSettings"||
           om.HasThis||om.Parameters.Count!=3||om.ReturnType.MetadataType==MetadataType.Void||
           ArgumentProducers.CallInputs(origin)!=3)
        {a.Admission[1]=1;return a;}
        int focus=Array.IndexOf(FocusNames,sm.Name);
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,caller.RVA).GetILBytes()!;
        if(focus<0||RawReferenceKind(reader,sm,false)==0||RawReferenceKind(reader,om,false)==0||
           !BodyOperandBytes(raw,sink,sm)||!BodyOperandBytes(raw,origin,om))
        {a.Admission[1]=1;return a;}
        a.Admission[2]=1;a.Focus[focus]=1;
        var direct=ArgumentProducers.DirectInput(caller,sink,0);
        a.DirectSink[direct is null?0:ReferenceEquals(direct,origin)?2:1]=1;
        for(int slot=0;slot<3;slot++)
        {
            int depth=2-slot;var p=ArgumentProducers.DirectInput(caller,origin,depth);
            int k=p is null?0:ArgumentProducers.ProducerCategory(p);
            Need(k>=0&&k<10);a.Inputs[slot][k]++;
            var q=ArgumentProducers.BodyValue(caller,origin,depth);
            Need(q.Outcome>=0&&q.Outcome<=4);a.Flow[slot][q.Outcome]++;
        }
        return a;
    }
    private sealed class SinkAssociationCensus
    {
        private readonly int[][] channels=Enumerable.Range(0,2).Select(_=>new int[3]).ToArray();
        private readonly Dictionary<(int,int,int),(int Group,SinkAssociationResult Result)> sites=new();
        internal void Add(int group,int row,PE.PEReader pe,SRM.MetadataReader reader,
            MethodDefinition m,Instruction sink,Instruction origin)
        {
            Need(group is 0 or 1&&row>=0&&row<12&&row%2==1);
            channels[group][row/4]++;
            var key=(m.MetadataToken.ToInt32(),sink.Offset,origin.Offset);
            var r=ReadSinkAssociation(pe,reader,m,sink,origin);
            if(sites.TryGetValue(key,out var prev))
                Need(prev.Group==group&&JsonSerializer.Serialize(prev.Result.Snapshot())==JsonSerializer.Serialize(r.Snapshot()));
            else sites.Add(key,(group,r));
            Need(sites.Count<=4&&channels.Sum(x=>x.Sum())<=4);
        }
        internal object Snapshot()
        {
            return new {groups=Enumerable.Range(0,2).Select(g=>{
                var rows=sites.Values.Where(x=>x.Group==g).Select(x=>x.Result).ToArray();
                return new {channels=channels[g],unique_sites=rows.Length,
                    admission=Enumerable.Range(0,3).Select(i=>rows.Sum(x=>x.Admission[i])).ToArray(),
                    focus=Enumerable.Range(0,10).Select(i=>rows.Sum(x=>x.Focus[i])).ToArray(),
                    direct_sink=Enumerable.Range(0,3).Select(i=>rows.Sum(x=>x.DirectSink[i])).ToArray(),
                    inputs=Enumerable.Range(0,3).Select(s=>Enumerable.Range(0,10).Select(i=>rows.Sum(x=>x.Inputs[s][i])).ToArray()).ToArray(),
                    flow=Enumerable.Range(0,3).Select(s=>Enumerable.Range(0,5).Select(i=>rows.Sum(x=>x.Flow[s][i])).ToArray()).ToArray()};
            }).ToArray()};
        }
    }
    private static void SinkAssociationSelftest()
    {
        int n=0;void Check(bool b){n++;if(!b)throw new InvalidOperationException("sink_association_fixture_"+n);}
        using var asm=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("SinkAssociationFixture",new Version(1,0)),"SinkAssociationFixture",ModuleKind.Dll);
        var mod=asm.MainModule;
        var t=new TypeDefinition("Fixtures","Caller",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(t);
        var rs=new TypeDefinition("UnityEngine","RenderSettings",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(rs);
        MethodDefinition New(TypeDefinition owner,string name,TypeReference ret,int args)
        {
            var m=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,ret);
            for(int i=0;i<args;i++)m.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));
            owner.Methods.Add(m);return m;
        }
        void Emit(MethodDefinition m,params Instruction[] ins){foreach(var i in ins)m.Body.Instructions.Add(i);}
        var lerp=New(t,"Interpolation",mod.TypeSystem.Single,3);Emit(lerp,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ret));
        var set=New(rs,"set_ambientIntensity",mod.TypeSystem.Void,1);Emit(set,Instruction.Create(OpCodes.Ret));
        var m=New(t,"Direct",mod.TypeSystem.Void,2);
        Emit(m,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Ldc_R4,.5f),
             Instruction.Create(OpCodes.Call,lerp),Instruction.Create(OpCodes.Call,set),Instruction.Create(OpCodes.Ret));
        var local=New(t,"Local",mod.TypeSystem.Void,2);local.Body.Variables.Add(new VariableDefinition(mod.TypeSystem.Single));
        Emit(local,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Ldc_R4,.5f),
             Instruction.Create(OpCodes.Call,lerp),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Call,set),Instruction.Create(OpCodes.Ret));
        using var stream=new MemoryStream();asm.Write(stream);byte[] bytes=stream.ToArray();
        using var parsed=AssemblyDefinition.ReadAssembly(new MemoryStream(bytes));using var pe=new PE.PEReader(new MemoryStream(bytes));
        var reader=SRM.PEReaderExtensions.GetMetadataReader(pe);
        var td=parsed.MainModule.GetType("Fixtures.Caller");
        var d=td.Methods.Single(x=>x.Name=="Direct");var di=d.Body.Instructions;
        var r=ReadSinkAssociation(pe,reader,d,di[4],di[3]);
        Check(r.Admission.SequenceEqual(new[]{0,0,1}));
        Check(r.Focus[1]==1&&r.Focus.Sum()==1);
        Check(r.DirectSink[2]==1);
        Check(r.Inputs[0][4]==1&&r.Inputs[1][4]==1&&r.Inputs[2][2]==1);
        Check(r.Flow.All(x=>x.Sum()==1));
        var e=td.Methods.Single(x=>x.Name=="Local");var ei=e.Body.Instructions;
        Check(ReadSinkAssociation(pe,reader,e,ei[6],ei[3]).DirectSink[1]==1);
        Check(ReadSinkAssociation(pe,reader,d,di[3],di[4]).Admission[1]==1);
        var c=new SinkAssociationCensus();c.Add(0,1,pe,reader,d,di[4],di[3]);c.Add(0,5,pe,reader,d,di[4],di[3]);
        using var snap=JsonDocument.Parse(JsonSerializer.Serialize(c.Snapshot()));
        var g=snap.RootElement.GetProperty("groups")[0];
        Check(g.GetProperty("unique_sites").GetInt32()==1&&g.GetProperty("channels")[0].GetInt32()==1&&g.GetProperty("channels")[1].GetInt32()==1);
        Console.WriteLine("GT_MANAGED_LIGHT_SINK_ASSOCIATION_SELFTEST_PASS="+n);
    }
}
