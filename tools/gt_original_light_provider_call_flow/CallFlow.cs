// Static exact operand token and bounded stack-origin census of admitted method bodies.
// Only categories/counts; no execution, IL disclosure, strict-resolution relaxation or SH values.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;
using SRM=System.Reflection.Metadata;
using PE=System.Reflection.PortableExecutable;

internal static partial class ArgumentProducers
{
    // TraceStack is staged with the same original algorithm, extended to allow
    // return/call sinks and explicit incoming stack depth. Address aliases and
    // unsupported paths remain unknown; categories are not semantic data flow.
    internal static StackOrigin BodyValue(MethodDefinition m,Instruction sink,int depth)
        =>TraceStack(m,sink,depth);
    internal static int CallInputs(Instruction i)
        =>i.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj
            &&Effects(i,out int pop,out _) ? pop : -1;
}

internal static partial class Program
{
    private static bool BodyOperandBytes(byte[] bytes,Instruction i,MemberReference r)
    {
        int n=i.OpCode.Size,k=i.Offset;
        if(n is not (1 or 2)||k<0||k>bytes.Length-n-4||i.GetSize()!=n+4)return false;
        ushort code=unchecked((ushort)i.OpCode.Value);
        if(n==1?bytes[k]!=(byte)code:bytes[k]!=(byte)(code>>8)||bytes[k+1]!=(byte)code)return false;
        return System.Buffers.Binary.BinaryPrimitives.ReadInt32LittleEndian(bytes.AsSpan(k+n,4))==r.MetadataToken.ToInt32();
    }
    private sealed class BodyFlowResult
    {
        internal int[][] Raw=new[]{new int[3],new int[3]};
        internal int[][] Scope=new[]{new int[5],new int[5]};
        internal int[] Return=new int[6],Arguments=new int[6];
        internal int[] ReturnCategories=new int[10],ArgumentCategories=new int[10];
        internal int InputSlots,UnsupportedCallInputShapes,ReturnStates,ArgumentStates;
        internal void Trace(MethodDefinition d,Instruction i,int depth,bool ret)
        {
            var q=ArgumentProducers.BodyValue(d,i,depth);
            Need(q.Outcome>=0&&q.Outcome<=4&&q.Categories.Length==10&&q.States>=0&&q.States<=2048);
            (ret?Return:Arguments)[q.Outcome+1]++;
            var cats=ret?ReturnCategories:ArgumentCategories;
            for(int j=0;j<10;j++)cats[j]+=q.Categories[j];
            if(ret)ReturnStates+=q.States;else ArgumentStates+=q.States;
        }
        internal object Snapshot()=>new {raw=Raw,scope=Scope,return_outcomes=Return,
            argument_outcomes=Arguments,return_categories=ReturnCategories,argument_categories=ArgumentCategories,
            input_slots=InputSlots,unsupported_call_input_shapes=UnsupportedCallInputShapes,
            return_states=ReturnStates,argument_states=ArgumentStates};
    }
    private static BodyFlowResult ReadCallFlow(PE.PEReader pe,SRM.MetadataReader reader,
        MethodDefinition d,Dictionary<string,string> providers)
    {
        var body=ReadBoundedBody(pe,reader,d);
        Need(body.Outcome==2);
        byte[] bytes=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
        Need(bytes.Length==body.Counts[0]);
        var a=new BodyFlowResult();
        foreach(var i in d.Body.Instructions)
        {
            int group=i.OpCode.Code switch {
                Code.Call or Code.Callvirt or Code.Newobj=>0,
                Code.Ldfld or Code.Ldsfld or Code.Stfld or Code.Stsfld or Code.Ldflda or Code.Ldsflda=>1,
                _=>-1
            };
            if(group>=0)
            {
                var r=i.Operand as MemberReference;
                int raw=r is not null&&BodyOperandBytes(bytes,i,r)?RawReferenceKind(reader,r,group==1):0;
                a.Raw[group][raw]++;
                int scope=0;
                if(raw>0)
                {
                    string? exact=ExactScope(r!.DeclaringType);
                    scope=exact is null?4:exact==d.Module.Assembly.Name.FullName?1:providers.ContainsKey(exact)?2:3;
                }
                a.Scope[group][scope]++;
                if(group==0)
                {
                    int n=ArgumentProducers.CallInputs(i);
                    if(n<0||n>32){a.UnsupportedCallInputShapes++;continue;}
                    a.InputSlots+=n;
                    for(int j=0;j<n;j++)a.Trace(d,i,j,false);
                }
            }
            else if(i.OpCode.Code==Code.Ret)
            {
                if(d.ReturnType.MetadataType==MetadataType.Void)a.Return[0]++;
                else a.Trace(d,i,0,true);
            }
        }
        Need(a.Raw[0].Sum()==body.Counts[5]&&a.Raw[1].Sum()==body.Counts[6]
            &&a.Return.Sum()==body.Counts[4]&&a.Arguments.Sum()==a.InputSlots);
        return a;
    }
    private sealed class BodyFlowCensus
    {
        private readonly Dictionary<(string,int),(int Group,BodyFlowResult Result)> values=new();
        internal void Add(int group,(string,int) key,PE.PEReader pe,SRM.MetadataReader reader,
            MethodDefinition d,Dictionary<string,string> providers)
        {
            var q=ReadCallFlow(pe,reader,d,providers);
            if(values.TryGetValue(key,out var previous))
                Need(previous.Group==group&&System.Text.Json.JsonSerializer.Serialize(previous.Result.Snapshot())==
                    System.Text.Json.JsonSerializer.Serialize(q.Snapshot()));
            else values.Add(key,(group,q));
            Need(values.Count<=4);
        }
        internal object Snapshot()
        {
            Need(values.Count==2&&values.Values.Count(x=>x.Group==0)==1&&values.Values.Count(x=>x.Group==1)==1);
            return new {groups=values.Values.OrderBy(x=>x.Group).Select(x=>x.Result.Snapshot()).ToArray()};
        }
    }
    private static void CallFlowSelftest()
    {
        int n=0;
        void Check(bool ok){n++;if(!ok){Console.Error.WriteLine("GT_MANAGED_LIGHT_CALL_FLOW_SELFTEST_FAILED="+n);throw new InvalidOperationException("call_flow_selftest");}}
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("FlowFixtures",new Version(1,0)),"FlowFixtures",ModuleKind.Dll);
        var m=a.MainModule;
        var t=new TypeDefinition("Fixtures","Target",TypeAttributes.Public,m.TypeSystem.Object);m.Types.Add(t);
        var f=new FieldDefinition("F",FieldAttributes.Public|FieldAttributes.Static,m.TypeSystem.Int32);t.Fields.Add(f);
        MethodDefinition New(string name,TypeReference ret){var x=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,ret);t.Methods.Add(x);return x;}
        void Emit(MethodDefinition x,params Instruction[] ins){foreach(var i in ins)x.Body.GetILProcessor().Append(i);}
        var id=New("Identity",m.TypeSystem.Int32);id.Parameters.Add(new ParameterDefinition(m.TypeSystem.Int32));
        Emit(id,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ret));
        var x=New("Read",m.TypeSystem.Int32);
        Emit(x,Instruction.Create(OpCodes.Ldsfld,f),Instruction.Create(OpCodes.Call,id),Instruction.Create(OpCodes.Ret));
        var y=New("Branch",m.TypeSystem.Int32);y.Parameters.Add(new ParameterDefinition(m.TypeSystem.Boolean));
        var target=Instruction.Create(OpCodes.Ldc_I4_1);var ret=Instruction.Create(OpCodes.Ret);
        Emit(y,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Brtrue_S,target),
            Instruction.Create(OpCodes.Ldsfld,f),Instruction.Create(OpCodes.Br_S,ret),target,ret);
        var v=New("Void",m.TypeSystem.Void);Emit(v,Instruction.Create(OpCodes.Ret));
        var local=New("Local",m.TypeSystem.Int32);local.Body.Variables.Add(new VariableDefinition(m.TypeSystem.Int32));
        Emit(local,Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Ret));
        var external=new AssemblyNameReference("ExternalSynthetic",new Version(1,0));m.AssemblyReferences.Add(external);
        var et=new TypeReference("Fixtures","External",m,external);
        var ef=new FieldReference("F",m.TypeSystem.Int32,et);
        var z=New("External",m.TypeSystem.Int32);Emit(z,Instruction.Create(OpCodes.Ldsfld,ef),Instruction.Create(OpCodes.Ret));
        using var s=new MemoryStream();a.Write(s);byte[] image=s.ToArray();
        using var b=AssemblyDefinition.ReadAssembly(new MemoryStream(image));
        using var pe=new PE.PEReader(new MemoryStream(image));var r=SRM.PEReaderExtensions.GetMetadataReader(pe);
        var td=b.MainModule.GetType("Fixtures.Target");
        MethodDefinition Def(string name)=>td.Methods.Single(q=>q.Name==name);
        BodyFlowResult Read(string name,Dictionary<string,string>? p=null)=>ReadCallFlow(pe,r,Def(name),p??new());
        var q=Read("Read");
        Check(q.Raw[0].SequenceEqual(new[]{0,0,1})&&q.Raw[1].SequenceEqual(new[]{0,0,1}));
        Check(q.Scope[0][1]==1&&q.Scope[1][1]==1);
        Check(q.Return[3]==1&&q.ReturnCategories[6]==1);
        Check(q.InputSlots==1&&q.Arguments[3]==1&&q.ArgumentCategories[5]==1);
        var br=Read("Branch");Check(br.Return[4]==1&&br.ReturnCategories[2]==1&&br.ReturnCategories[5]==1);
        Check(Read("Void").Return[0]==1);
        Check(Read("Identity").ReturnCategories[4]==1);
        Check(Read("Local").ReturnCategories[2]==1);
        var ex=Read("External");Check(ex.Raw[1][1]==1&&ex.Scope[1][3]==1);
        var ex2=Read("External",new Dictionary<string,string>{{external.FullName,"authored"}});Check(ex2.Scope[1][2]==1);
        var d=Def("Read");var i=d.Body.Instructions[0];var mr=(MemberReference)i.Operand;
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
        Check(BodyOperandBytes(raw,i,mr));raw[i.Offset+i.OpCode.Size]^=1;Check(!BodyOperandBytes(raw,i,mr));
        Console.WriteLine("GT_MANAGED_LIGHT_CALL_FLOW_SELFTEST_PASS="+n);
    }
}
