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

internal static partial class ArgumentProducers
{
    internal static int InputLocalIndex(Instruction i,bool store)=>LocalIndex(i,store);
    internal static (CfgResult Result,Instruction[] Stores) InputLocalStores(MethodDefinition m,Instruction load)
    {
        var stores=new List<Instruction>();
        var q=CfgLocal(m,load,null,null,i=>stores.Add(i));
        if(stores.Count!=q.Stores)throw new InvalidOperationException("input_store_partition");
        return(q,stores.ToArray());
    }
}
internal static partial class Program
{
    // Fixed public API categories only; raw identity verified, not strict endpoint resolution.
    private static int InputRole(MethodDefinition caller,MemberReference member)
    {
        string? scope=ExactScope(member.DeclaringType);
        if(scope is null)return 0;
        bool same=TypeKey(member.DeclaringType)==TypeKey(caller.DeclaringType);
        bool local=scope==caller.Module.Assembly.Name.FullName;
        if(member is FieldReference)return same?1:local?2:3;
        if(member is not MethodReference m)return 0;
        if(same)return 4;
        if(local)return 5;
        bool engine=m.DeclaringType.Scope is AssemblyNameReference a&&EngineAssemblies.Contains(a.Name);
        if(!engine)return 10;
        return (m.DeclaringType.FullName,m.Name) switch {
            ("UnityEngine.Gradient","Evaluate")=>6,
            ("UnityEngine.AnimationCurve","Evaluate")=>7,
            ("UnityEngine.Mathf",_)=>8,
            ("UnityEngine.Time",_)=>9,
            _=>11
        };
    }
    private static int InputType(TypeReference? t)
    {
        if(t is null||TypeKey(t) is null)return 0;
        if(t.MetadataType==MetadataType.Single)return 1;
        if(t.FullName=="UnityEngine.Color"&&t.Scope is AssemblyNameReference a&&EngineAssemblies.Contains(a.Name))return 2;
        return 3;
    }
    private static int InputTypeMatch(TypeReference expected,TypeReference? observed)
    {
        if(observed is null||TypeKey(expected) is not string key||TypeKey(observed) is not string found)return 0;
        if(key==found)return 2;
        return expected.FullName==observed.FullName&&expected.MetadataType==observed.MetadataType?3:1;
    }
    private sealed class InputDetail
    {
        internal int Kind,ExpectedType,Match,Role,ArithmeticKind,LocalOutcome,LocalStores,LocalEntry,VerifiedStores;
        internal int[] StoreKinds=new int[10],StoreRoles=new int[12];
        internal object Snapshot()=>new {kind=Kind,expected_type=ExpectedType,type_match=Match,reference_role=Role,
            arithmetic_kind=ArithmeticKind,local_outcome=LocalOutcome,local_stores=LocalStores,
            local_entry=LocalEntry,verified_stores=VerifiedStores,store_kinds=StoreKinds,store_roles=StoreRoles};
    }
    private static (TypeReference? Type,int Role) InputMember(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition caller,Instruction? i,byte[] raw)
    {
        if(i is null)return(null,0);
        if(i.OpCode.Code is Code.Call or Code.Callvirt&&i.Operand is MethodReference m&&
           RawReferenceKind(reader,m,false)>0&&BodyOperandBytes(raw,i,m))return(m.ReturnType,InputRole(caller,m));
        if(i.OpCode.Code is Code.Ldfld or Code.Ldsfld&&i.Operand is FieldReference f&&
           RawReferenceKind(reader,f,true)>0&&BodyOperandBytes(raw,i,f))return(f.FieldType,InputRole(caller,f));
        return(null,0);
    }
    private static InputDetail ReadInputDetail(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition caller,Instruction origin,int slot)
    {
        var a=new InputDetail();
        if(origin.Operand is not MethodReference m||slot<0||slot>=m.Parameters.Count)return a;
        var expected=m.Parameters[slot].ParameterType;a.ExpectedType=InputType(expected);
        var p=ArgumentProducers.DirectInput(caller,origin,m.Parameters.Count-1-slot);
        if(p is null)return a;
        a.Kind=ArgumentProducers.ProducerCategory(p);a.ArithmeticKind=Arithmetic(p);
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,caller.RVA).GetILBytes()!;
        var member=InputMember(pe,reader,caller,p,raw);a.Role=member.Role;
        TypeReference? ty=member.Type;
        int arg=ArgumentProducers.PhysicalArgument(caller,p);
        if(arg>=0&&ScalarRaw(raw,p,1,arg))
            ty=arg==0&&caller.HasThis?caller.DeclaringType:caller.Parameters[arg-(caller.HasThis?1:0)].ParameterType;
        if(p.OpCode.Code==Code.Ldc_R4&&p.Operand is float f&&ScalarRaw(raw,p,2,BitConverter.SingleToInt32Bits(f)))ty=caller.Module.TypeSystem.Single;
        if(a.Kind==8)
        {
            int local=ArgumentProducers.InputLocalIndex(p,false);
            if(local>=0&&local<caller.Body.Variables.Count&&ScalarRaw(raw,p,4,local))
            {
                ty=caller.Body.Variables[local].VariableType;
                var (q,stores)=ArgumentProducers.InputLocalStores(caller,p);
                a.LocalOutcome=q.Outcome;a.LocalStores=q.Stores;a.LocalEntry=q.Entry?1:0;
                foreach(var store in stores)
                {
                    if(ArgumentProducers.InputLocalIndex(store,true)==local&&ScalarRaw(raw,store,5,local))a.VerifiedStores++;
                    var value=ArgumentProducers.DirectInput(caller,store,0);
                    int k=value is null?0:ArgumentProducers.ProducerCategory(value);Need(k>=0&&k<10);
                    a.StoreKinds[k]++;
                    a.StoreRoles[InputMember(pe,reader,caller,value,raw).Role]++;
                }
            }
        }
        a.Match=InputTypeMatch(expected,ty);
        return a;
    }

    private sealed class SinkAssociationResult
    {
        // Unsupported caller body, rejected raw/shape, exact raw occurrence.
        internal int[] Admission=new int[3],Focus=new int[10],DirectSink=new int[3];
        // Per physical input slot: direct producer categories and bounded
        // backwards stack origin outcomes. A category is not a value.
        internal int[][] Inputs=Enumerable.Range(0,3).Select(_=>new int[10]).ToArray();
        internal int[][] Flow=Enumerable.Range(0,3).Select(_=>new int[5]).ToArray();
        internal InputDetail[] Details=Enumerable.Range(0,3).Select(_=>new InputDetail()).ToArray();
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
            a.Details[slot]=ReadInputDetail(pe,reader,caller,origin,slot);Need(a.Details[slot].Kind==k);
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
                Need(prev.Group==group&&JsonSerializer.Serialize(prev.Result.Snapshot())==JsonSerializer.Serialize(r.Snapshot())&&JsonSerializer.Serialize(prev.Result.Details.Select(x=>x.Snapshot()))==JsonSerializer.Serialize(r.Details.Select(x=>x.Snapshot())));
            else sites.Add(key,(group,r));
            Need(sites.Count<=4&&channels.Sum(x=>x.Sum())<=4);
        }
        internal object DetailSnapshot()
        {
            return new {sites=sites.Values.Where(x=>x.Result.Admission[2]==1)
                .OrderBy(x=>x.Group).ThenBy(x=>Array.IndexOf(x.Result.Focus,1))
                .Select(x=>new {group=x.Group,focus=Array.IndexOf(x.Result.Focus,1),slots=x.Result.Details.Select(d=>d.Snapshot()).ToArray()}).ToArray()};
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
        var fld=new FieldDefinition("FixtureField",FieldAttributes.Public|FieldAttributes.Static,mod.TypeSystem.Single);t.Fields.Add(fld);
        var roles=New(t,"Roles",mod.TypeSystem.Void,2);roles.Body.Variables.Add(new VariableDefinition(mod.TypeSystem.Single));
        Emit(roles,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Stloc_0),
             Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Ldsfld,fld),Instruction.Create(OpCodes.Ldarg_1),
             Instruction.Create(OpCodes.Ldc_R4,.5f),Instruction.Create(OpCodes.Mul),Instruction.Create(OpCodes.Call,lerp),
             Instruction.Create(OpCodes.Call,set),Instruction.Create(OpCodes.Ret));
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
        Check(r.Details.All(x=>x.ExpectedType==1&&x.Match==2));
        var rm=td.Methods.Single(x=>x.Name=="Roles");var ri=rm.Body.Instructions;
        var rr=ReadSinkAssociation(pe,reader,rm,ri[8],ri[7]);
        Check(rr.Admission[2]==1&&rr.Details[0].Kind==8);
        Check(rr.Details[0].LocalOutcome==4&&rr.Details[0].LocalStores==1&&rr.Details[0].VerifiedStores==1);
        Check(rr.Details[0].StoreKinds[4]==1&&rr.Details[0].StoreRoles[0]==1&&rr.Details[0].Match==2);
        Check(rr.Details[1].Role==1&&rr.Details[1].Match==2);
        Check(rr.Details[2].Kind==9&&rr.Details[2].ArithmeticKind==3&&rr.Details[2].Match==0);
        Console.WriteLine("GT_MANAGED_LIGHT_SINK_ASSOCIATION_SELFTEST_PASS="+n);
    }
}
