// Bounded diagnostic for the exact unresolved return sites. No execution,
// identities, values, strict matching changes, or claim that an address use writes.
using System;
using System.Linq;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static partial class ArgumentProducers
{
    // address-use categories: unknown, initobj, field store, field read,
    // field address, instance receiver, byref parameter, other consumption.
    private static int AddressUse(MethodDefinition m,Instruction address,HashSet<Instruction> leaders)
    {
        int depth=0,budget=ScanLimit;
        for(var i=address.Next;i is not null&&budget-->0&&!leaders.Contains(i);i=i.Next)
        {
            if(i.OpCode.Code==Code.Dup||!Effects(i,out int pops,out int pushes))return 0;
            if(depth<pops)
            {
                if(i.OpCode.Code==Code.Initobj)return depth==0?1:0;
                if(i.OpCode.Code==Code.Stfld)return depth==1?2:7;
                if(i.OpCode.Code==Code.Ldfld)return depth==0?3:0;
                if(i.OpCode.Code==Code.Ldflda)return depth==0?4:0;
                if(i.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj)
                {
                    if(i.Operand is not MethodReference method)return 0;
                    int n=method.Parameters.Count;
                    if(depth==n&&method.HasThis&&i.OpCode.Code!=Code.Newobj)return 5;
                    if(depth<n&&method.Parameters[n-1-depth].ParameterType is ByReferenceType)return 6;
                }
                return 7;
            }
            depth=depth-pops+pushes;
            if(depth<0||depth>DepthLimit)return 0;
        }
        return 0;
    }
    internal sealed class ReturnLocalResult
    {
        // return-site admission: not prior-unknown, unsupported, non-local incoming
        // producer, mixed local slots, exact direct local without address exposure,
        // exact direct local with address exposure.
        internal int[] Site=new int[6];
        internal int[] InBlock=new int[5],Cfg=new int[8],Stores=new int[10],AddressUses=new int[8];
        internal int DirectStores,AddressSites,ReachingStores,EntryPaths;
        internal object Snapshot()=>new {site_partition=Site,inblock_local_partition=InBlock,cfg_outcomes=Cfg,
            reaching_store_categories=Stores,address_use_partition=AddressUses,direct_stores=DirectStores,
            address_sites=AddressSites,reaching_stores=ReachingStores,entry_paths=EntryPaths};
    }
    internal static ReturnLocalResult DiagnoseReturns(MethodDefinition m)
    {
        var a=new ReturnLocalResult();
        if(!m.HasBody)return a;
        var ins=m.Body.Instructions.ToArray();
        var rets=ins.Where(i=>i.OpCode.Code==Code.Ret).ToArray();
        if(m.ReturnType.MetadataType==MetadataType.Void){a.Site[0]=rets.Length;return a;}
        var edges=CfgEdges(m,ins);
        if(edges is null){a.Site[1]=rets.Length;return a;}
        var reach=new HashSet<int>();var work=new Stack<int>();work.Push(0);
        while(work.Count>0){int i=work.Pop();if(!reach.Add(i))continue;foreach(int j in edges[i])work.Push(j);}
        var pred=Enumerable.Range(0,ins.Length).Select(_=>new List<int>()).ToArray();
        foreach(int i in reach)foreach(int j in edges[i])pred[j].Add(i);
        var leaders=Leaders(m);
        foreach(var ret in rets)
        {
            var old=BodyValue(m,ret,0);
            if(old.Outcome!=4){a.Site[0]++;continue;}
            int at=Array.IndexOf(ins,ret);
            if(at<0||!reach.Contains(at)||at==0||pred[at].Count==0){a.Site[1]++;continue;}
            var origins=pred[at].Select(i=>ins[i]).ToArray();
            var slots=origins.Select(i=>LocalIndex(i,false)).Distinct().ToArray();
            if(slots.Any(x=>x<0||x>=m.Body.Variables.Count)){a.Site[2]++;continue;}
            if(slots.Length!=1){a.Site[3]++;continue;}
            int local=slots[0];
            bool malformed=ins.Any(i=>i.Operand is VariableDefinition v&&
                (v.Index<0||v.Index>=m.Body.Variables.Count||!ReferenceEquals(v,m.Body.Variables[v.Index])));
            if(malformed){a.Site[1]++;continue;}
            bool exposed=AddressExposed(m,local);
            a.Site[exposed?5:4]++;
            a.DirectStores+=ins.Count(i=>LocalIndex(i,true)==local);
            foreach(var load in origins)
            {
                int budget=ScanLimit;
                var q=TraceLocal(m,load,leaders,ref budget,0);
                a.InBlock[q.localState]++;
                if(!exposed)
                {
                    var c=CfgLocal(m,load);
                    a.Cfg[c.Outcome]++;a.ReachingStores+=c.Stores;a.EntryPaths+=c.Entry?1:0;
                    for(int i=0;i<Kinds;i++)a.Stores[i]+=c.Origins[i];
                }
            }
            if(exposed)
            {
                foreach(var i in ins.Where(i=>i.OpCode.Code is Code.Ldloca or Code.Ldloca_S))
                {
                    if(i.Operand is not VariableDefinition v||v.Index!=local)continue;
                    a.AddressSites++;
                    a.AddressUses[AddressUse(m,i,leaders)]++;
                }
            }
        }
        return a;
    }
    internal static void ReturnLocalSelftest()
    {
        using var asm=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("ReturnLocalFixture",new Version(1,0)),"ReturnLocalFixture",ModuleKind.Dll);
        var m=asm.MainModule;var t=new TypeDefinition("Fixtures","Value",TypeAttributes.Public|TypeAttributes.Sealed,new TypeReference("System","ValueType",m,m.TypeSystem.CoreLibrary));m.Types.Add(t);
        var f=new FieldDefinition("F",FieldAttributes.Public,m.TypeSystem.Int32);t.Fields.Add(f);
        var helper=new MethodReference("ByRef",m.TypeSystem.Void,t){HasThis=false};
        helper.Parameters.Add(new ParameterDefinition(new ByReferenceType(t)));
        var receiver=new MethodReference("Mutate",m.TypeSystem.Void,t){HasThis=true};
        int n=0;
        void Check(bool pass){n++;if(!pass){Console.Error.WriteLine("GT_MANAGED_LIGHT_RETURN_LOCAL_SELFTEST_FAILED="+n);throw new InvalidOperationException("return_local_selftest");}}
        MethodDefinition New(string name){var x=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,t);t.Methods.Add(x);x.Body.Variables.Add(new VariableDefinition(t));x.Body.InitLocals=true;return x;}
        void Emit(MethodDefinition x,params Instruction[] ins){foreach(var i in ins)x.Body.GetILProcessor().Append(i);}
        Instruction Addr(MethodDefinition x)=>Instruction.Create(OpCodes.Ldloca,x.Body.Variables[0]);
        Instruction Load()=>Instruction.Create(OpCodes.Ldloc_0);
        Instruction Ret()=>Instruction.Create(OpCodes.Ret);
        var a=New("Init");
        Emit(a,Addr(a),Instruction.Create(OpCodes.Initobj,t),Load(),Ret());
        var q=DiagnoseReturns(a);Check(q.Site[5]==1&&q.AddressSites==1&&q.AddressUses[1]==1&&q.InBlock[3]==1);
        var b=New("StoreField");
        Emit(b,Addr(b),Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Stfld,f),Load(),Ret());
        q=DiagnoseReturns(b);Check(q.Site[5]==1&&q.AddressUses[2]==1&&q.DirectStores==0);
        var c=New("ReadField");
        Emit(c,Addr(c),Instruction.Create(OpCodes.Ldfld,f),Instruction.Create(OpCodes.Pop),Load(),Ret());
        q=DiagnoseReturns(c);Check(q.AddressUses[3]==1);
        var d=New("CallRef");
        Emit(d,Addr(d),Instruction.Create(OpCodes.Call,helper),Load(),Ret());
        q=DiagnoseReturns(d);Check(q.AddressUses[6]==1);
        var e=New("CallReceiver");
        Emit(e,Addr(e),Instruction.Create(OpCodes.Call,receiver),Load(),Ret());
        q=DiagnoseReturns(e);Check(q.AddressUses[5]==1);
        var g=New("Alias");
        Emit(g,Addr(g),Instruction.Create(OpCodes.Dup),Instruction.Create(OpCodes.Pop),Instruction.Create(OpCodes.Pop),Load(),Ret());
        q=DiagnoseReturns(g);Check(q.AddressUses[0]==1);
        var h=New("BranchStore");h.Parameters.Add(new ParameterDefinition(t));
        var ld=Load();
        Emit(h,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Br,ld),ld,Ret());
        q=DiagnoseReturns(h);Check(q.Site[4]==1&&q.DirectStores==1&&q.Cfg[4]==1&&q.Stores[4]==1);
        var i=New("NoStore");Emit(i,Load(),Ret());
        q=DiagnoseReturns(i);Check(q.Site[4]==1&&q.Cfg[3]==1&&q.EntryPaths==1);
        var j=New("Known");j.Parameters.Add(new ParameterDefinition(t));
        Emit(j,Instruction.Create(OpCodes.Ldarg_0),Ret());
        Check(DiagnoseReturns(j).Site[0]==1);
        var k=New("FieldAddress");
        Emit(k,Addr(k),Instruction.Create(OpCodes.Ldflda,f),Instruction.Create(OpCodes.Pop),Load(),Ret());
        Check(DiagnoseReturns(k).AddressUses[4]==1);
        var l=New("Other");
        Emit(l,Addr(l),Instruction.Create(OpCodes.Pop),Load(),Ret());
        Check(DiagnoseReturns(l).AddressUses[7]==1);
        Console.WriteLine("GT_MANAGED_LIGHT_RETURN_LOCAL_SELFTEST_PASS="+n);
    }
}

internal static partial class Program
{
    private sealed class ReturnLocalCensus
    {
        private readonly Dictionary<(string,int),(int Group,object Result)> values=new();
        internal void Add(int group,(string,int) key,MethodDefinition d)
        {
            var q=ArgumentProducers.DiagnoseReturns(d).Snapshot();
            if(values.TryGetValue(key,out var old))
                Need(old.Group==group&&System.Text.Json.JsonSerializer.Serialize(old.Result)==System.Text.Json.JsonSerializer.Serialize(q));
            else values.Add(key,(group,q));
            Need(values.Count<=4);
        }
        internal object Snapshot()
        {
            Need(values.Count==2&&values.Values.Count(x=>x.Group==0)==1&&values.Values.Count(x=>x.Group==1)==1);
            return new {groups=values.Values.OrderBy(x=>x.Group).Select(x=>x.Result).ToArray()};
        }
    }
}
