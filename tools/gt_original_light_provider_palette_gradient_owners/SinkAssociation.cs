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
using TOK=System.Reflection.Metadata.Ecma335.MetadataTokens;

internal static partial class ArgumentProducers
{
    internal static int InputLocalIndex(Instruction i,bool store)=>LocalIndex(i,store);
    internal static (StackOrigin Result,List<Instruction> Terminals) InputStackOrigins(MethodDefinition m,Instruction store)
    {
        var origins=new List<Instruction>();
        var q=TraceStack(m,store,null,0,(i,k)=>origins.Add(i));
        return(q,origins);
    }
    // Diagnose preflight only; do not change the prior CFG admission.
    internal static int ConstructorCfgPreflight(MethodDefinition m)
    {
        if(!m.HasBody)return 1;
        if(m.Body.HasExceptionHandlers)return 2;
        if(m.Body.Instructions.Count>CfgInstructionLimit)return 3;
        return CfgEdges(m,m.Body.Instructions.ToArray()) is null?4:5;
    }
    internal static (StackOrigin Result,List<Instruction> Terminals) ConstructorStackOrigins(MethodDefinition m,Instruction site,int depth)
    {
        var origins=new List<Instruction>();
        var q=TraceStack(m,site,null,depth,(i,k)=>origins.Add(i));
        return(q,origins);
    }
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

    // Type proof for an ordered intrablock float32 expression. Member/argument
    // leaves identify declared types only; no assumption of live values or receiver.
    private sealed class WeightTree
    {
        internal int Outcome,Nodes,Depth;
        internal int[] Operations=new int[4],Leaves=new int[6],LeafRoles=new int[12];
        internal int[] RootKinds=new int[2],RootTyped=new int[2];
        internal object Snapshot()=>new {outcome=Outcome,nodes=Nodes,depth=Depth,operations=Operations,
            leaves=Leaves,leaf_roles=LeafRoles,root_kinds=RootKinds,root_typed=RootTyped};
    }
    private static WeightTree ReadWeightTree(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition caller,Instruction origin)
    {
        var result=new WeightTree();
        if(origin.Operand is not MethodReference target||target.Parameters.Count!=3||
           target.Parameters[2].ParameterType.MetadataType!=MetadataType.Single)return result;
        var root=ArgumentProducers.DirectInput(caller,origin,0);
        if(root is null||root.OpCode.Code!=Code.Mul)return result;
        result.Outcome=1;
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,caller.RVA).GetILBytes()!;
        var seen=new HashSet<Instruction>();
        bool Visit(Instruction? i,int depth)
        {
            if(i is null||depth>8||seen.Count>=32||!seen.Add(i))return false;
            result.Nodes++;result.Depth=Math.Max(result.Depth,depth);
            int op=i.OpCode.Code switch{Code.Add=>0,Code.Sub=>1,Code.Mul=>2,Code.Neg=>3,_=>-1};
            if(op>=0)
            {
                result.Operations[op]++;
                if(!ScalarRaw(raw,i,0,0))return false;
                var right=ArgumentProducers.DirectInput(caller,i,0);
                if(op==3)return Visit(right,depth+1);
                var left=ArgumentProducers.DirectInput(caller,i,1);
                // Evaluate both branches even if one fails, retaining partial diagnostics.
                bool l=Visit(left,depth+1),r=Visit(right,depth+1);
                return l&&r;
            }
            TypeReference? ty=null;int leaf=0,role=0;
            var member=InputMember(pe,reader,caller,i,raw);
            if(member.Type is not null)
            {
                ty=member.Type;role=member.Role;
                leaf=i.Operand is FieldReference?3:4;
            }
            else if(i.OpCode.Code==Code.Ldc_R4&&i.Operand is float f&&ScalarRaw(raw,i,2,BitConverter.SingleToInt32Bits(f)))
            {ty=caller.Module.TypeSystem.Single;leaf=1;}
            else if(ArgumentProducers.PhysicalArgument(caller,i) is int arg&&arg>=0&&ScalarRaw(raw,i,1,arg))
            {ty=arg==0&&caller.HasThis?caller.DeclaringType:caller.Parameters[arg-(caller.HasThis?1:0)].ParameterType;leaf=2;}
            else if(ArgumentProducers.InputLocalIndex(i,false) is int local&&local>=0&&local<caller.Body.Variables.Count&&ScalarRaw(raw,i,4,local))
            {ty=caller.Body.Variables[local].VariableType;leaf=5;}
            result.Leaves[leaf]++;result.LeafRoles[role]++;
            return ty is not null&&ty.MetadataType==MetadataType.Single&&InputTypeMatch(target.Parameters[2].ParameterType,ty)==2;
        }
        if(!seen.Add(root))return result;
        result.Nodes=1;result.Depth=1;result.Operations[2]=1;
        if(!ScalarRaw(raw,root,0,0))return result;
        for(int slot=0;slot<2;slot++)
        {
            var p=ArgumentProducers.DirectInput(caller,root,1-slot);
            result.RootKinds[slot]=p is null?0:ArgumentProducers.ProducerCategory(p);
            result.RootTyped[slot]=Visit(p,2)?1:0;
        }
        if(result.RootTyped.All(x=>x==1))result.Outcome=2;
        return result;
    }
    // Distinguish the exact same public RenderSettings property getter from
    // another engine call. This is a raw reference classification, not resolution.
    private static int GetterRole(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition caller,Instruction sink,Instruction origin)
    {
        if(sink.Operand is not MethodReference sm||origin.Operand is not MethodReference om)return 0;
        var first=ArgumentProducers.DirectInput(caller,origin,2);
        if(first is null||first.OpCode.Code is not (Code.Call or Code.Callvirt)||first.Operand is not MethodReference m)return 0;
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,caller.RVA).GetILBytes()!;
        if(RawReferenceKind(reader,m,false)==0||!BodyOperandBytes(raw,first,m))return 0;
        if(m.DeclaringType.Scope is not AssemblyNameReference a||!EngineAssemblies.Contains(a.Name))return 4;
        if(m.DeclaringType.FullName!="UnityEngine.RenderSettings")return 3;
        if(m.HasThis||m.Parameters.Count!=0||!m.Name.StartsWith("get_",StringComparison.Ordinal)||
           InputTypeMatch(om.Parameters[0].ParameterType,m.ReturnType)!=2||
           TypeKey(m.DeclaringType)!=TypeKey(sm.DeclaringType))return 0;
        return m.Name=="get_"+sm.Name.Substring(4)?1:2;
    }
    // Raw exact Time reference and same-assembly field definition. Tokens are
    // retained only to compare identity in this scan, never serialized.
    // No original names/tokens in output. Classify a local field path from the
    // target color back through exact typed receiver fields to this/argument.
    private sealed class TargetPath
    {
        internal int Outcome,Depth,Receiver,RootType,OwnerBase;
        internal int TerminalField,TerminalOwner,RootField;
        internal int PhysicalRootArgument=-1;
        internal FieldDefinition? TerminalDef,RootDef;
        internal int[] Fields=new int[5],Serialization=new int[5],NestedTypes=new int[4];
        internal object Snapshot()=>new {outcome=Outcome,depth=Depth,receiver=Receiver,root_type=RootType,
            owner_base=OwnerBase,fields=Fields,serialization=Serialization,nested_types=NestedTypes};
    }
    // Classify the exact raw base edge or a bounded local TypeDef chain.
    // 0 unknown, 1 MonoBehaviour, 2 ScriptableObject, 3 other engine,
    // 4 System.Object/ValueType, 5 other external.
    private static int OwnerBaseRole(SRM.MetadataReader reader,TypeDefinition start)
    {
        var seen=new HashSet<int>();TypeDefinition t=start;
        for(int n=0;n<16;n++)
        {
            if(!seen.Add(t.MetadataToken.ToInt32())||!OwnerToken(reader,t,t.MetadataToken.ToInt32())||t.BaseType is not TypeReference b)return 0;
            var row=reader.GetTypeDefinition(TOK.TypeDefinitionHandle((int)t.MetadataToken.RID));
            if(!OwnerToken(reader,b,TOK.GetToken(row.BaseType)))return 0;
            if(b is TypeDefinition d&&ReferenceEquals(d.Module,t.Module)){t=d;continue;}
            if(b.Scope is AssemblyNameReference a&&EngineAssemblies.Contains(a.Name))
                return b.FullName=="UnityEngine.MonoBehaviour"?1:b.FullName=="UnityEngine.ScriptableObject"?2:3;
            return b.FullName is "System.Object" or "System.ValueType"?4:5;
        }
        return 0;
    }
    private static TargetPath ReadTargetPath(SRM.MetadataReader reader,MethodDefinition caller,Instruction terminal,TypeReference expected,byte[] raw)
    {
        var a=new TargetPath();a.OwnerBase=OwnerBaseRole(reader,caller.DeclaringType);
        Instruction? i=terminal;
        TypeReference want=expected;var seen=new HashSet<Instruction>();
        for(int n=0;n<8;n++)
        {
            if(i is null||!seen.Add(i)){a.Outcome=1;return a;}
            if(i.OpCode.Code is Code.Ldfld or Code.Ldflda or Code.Ldsfld or Code.Ldsflda)
            {
                a.Depth++;
                if(i.Operand is not FieldDefinition f||!ReferenceEquals(f.Module,caller.Module)||
                   RawReferenceKind(reader,f,true)!=2||!BodyOperandBytes(raw,i,f)||
                   InputTypeMatch(want,f.FieldType)!=2)
                {a.Fields[0]++;a.Outcome=1;return a;}
                bool stat=i.OpCode.Code is Code.Ldsfld or Code.Ldsflda;
                if(stat!=f.IsStatic||(n==0&&i.OpCode.Code!=Code.Ldfld&&i.OpCode.Code!=Code.Ldsfld))
                {a.Fields[0]++;a.Outcome=1;return a;}
                bool own=ReferenceEquals(f.DeclaringType,caller.DeclaringType);
                a.Fields[stat?3:own?1:2]++;
                a.Serialization[SerializedShape(f)]++;
                if(n==0){a.TerminalField=f.MetadataToken.ToInt32();a.TerminalOwner=f.DeclaringType.MetadataToken.ToInt32();a.TerminalDef=f;}
                a.RootField=f.MetadataToken.ToInt32();a.RootDef=f;
                if(stat){a.Receiver=1;a.RootType=1;a.Outcome=2;return a;}
                if(n>0)
                {
                    int kind=f.FieldType is TypeDefinition td&&ReferenceEquals(td.Module,caller.Module)?td.IsSerializable?1:2:3;
                    a.NestedTypes[kind]++;
                }
                want=f.DeclaringType;
                i=ArgumentProducers.DirectInput(caller,i,0);
                continue;
            }
            int arg=ArgumentProducers.PhysicalArgument(caller,i);
            if(arg>=0&&ScalarRaw(raw,i,1,arg))
            {
                var t=arg==0&&caller.HasThis?caller.DeclaringType:caller.Parameters[arg-(caller.HasThis?1:0)].ParameterType;
                a.RootType=InputTypeMatch(want,t);a.PhysicalRootArgument=arg;
                a.Receiver=arg==0&&caller.HasThis?2:3;
                a.Outcome=a.RootType==2?2:1;return a;
            }
            int local=ArgumentProducers.InputLocalIndex(i,false);
            if(local>=0&&local<caller.Body.Variables.Count&&ScalarRaw(raw,i,4,local))
            {
                a.RootType=InputTypeMatch(want,caller.Body.Variables[local].VariableType);
                a.Receiver=4;a.Outcome=1;return a;
            }
            a.Receiver=i.OpCode.Code is Code.Call or Code.Callvirt?5:0;
            a.Outcome=1;return a;
        }
        a.Outcome=1;return a;
    }
    // Census only declaring-type managed bodies. External/nested writes,
    // reflection, engine serialization and native stores are not covered.
    private sealed class FieldAssignments
    {
        internal int Methods,Bodies,UnboundedBodies,References,Reads,Addresses,Other,Rejected,Stores;
        internal int[] Lifecycle=new int[6],Receiver=new int[4],Kinds=new int[10],Types=new int[4],Roles=new int[12];
        internal object Snapshot()=>new {methods=Methods,bodies=Bodies,unbounded_bodies=UnboundedBodies,
            references=References,reads=Reads,addresses=Addresses,other=Other,rejected=Rejected,stores=Stores,
            lifecycle=Lifecycle,receiver=Receiver,kinds=Kinds,types=Types,roles=Roles};
    }
    private static int LifecycleRole(MethodDefinition m)
    {
        if(m.IsConstructor)return 0;
        if(m.HasThis&&m.Parameters.Count==0&&m.ReturnType.MetadataType==MetadataType.Void)
            return m.Name switch {"Awake"=>1,"OnEnable"=>2,"Start"=>3,"Update" or "LateUpdate" or "FixedUpdate"=>4,_=>5};
        return 5;
    }
    private static FieldAssignments ReadFieldAssignments(PE.PEReader pe,SRM.MetadataReader reader,FieldDefinition field)
    {
        var a=new FieldAssignments();
        var owner=field.DeclaringType;
        Need(owner.Methods.Count<=4096&&RawReferenceKind(reader,field,true)==2);
        foreach(var m in owner.Methods)
        {
            a.Methods++;
            if(!m.HasBody)continue;
            a.Bodies++;
            // A body over the bounded scanner limit is explicitly nonadmitted.
            if(ReadBoundedBody(pe,reader,m).Outcome!=2){a.UnboundedBodies++;continue;}
            var raw=SRM.PEReaderExtensions.GetMethodBody(pe,m.RVA).GetILBytes()!;
            foreach(var i in m.Body.Instructions)
            {
                if(i.Operand is not FieldReference f||!ReferenceEquals(f,field))continue;
                a.References++;Need(a.References<=4096);
                if(!BodyOperandBytes(raw,i,f)){a.Rejected++;continue;}
                if(i.OpCode.Code is Code.Ldfld or Code.Ldsfld){a.Reads++;continue;}
                if(i.OpCode.Code is Code.Ldflda or Code.Ldsflda){a.Addresses++;continue;}
                if(i.OpCode.Code is not (Code.Stfld or Code.Stsfld)){a.Other++;continue;}
                if((i.OpCode.Code==Code.Stsfld)!=field.IsStatic){a.Rejected++;continue;}
                a.Stores++;a.Lifecycle[LifecycleRole(m)]++;
                var recv=field.IsStatic?null:ArgumentProducers.DirectInput(m,i,1);
                int receiver=field.IsStatic?1:recv is not null&&m.HasThis&&ArgumentProducers.PhysicalArgument(m,recv)==0&&ScalarRaw(raw,recv,1,0)?2:recv is null?0:3;
                a.Receiver[receiver]++;
                var p=ArgumentProducers.DirectInput(m,i,0);
                int k=p is null?0:ArgumentProducers.ProducerCategory(p);Need(k>=0&&k<10);a.Kinds[k]++;
                var member=InputMember(pe,reader,m,p,raw);var ty=member.Type;int role=member.Role;
                if(p is not null&&p.OpCode.Code==Code.Newobj&&p.Operand is MethodReference ctor&&
                    RawReferenceKind(reader,ctor,false)>0&&BodyOperandBytes(raw,p,ctor)){ty=ctor.DeclaringType;role=InputRole(m,ctor);}
                if(p is not null&&ArgumentProducers.PhysicalArgument(m,p) is int arg&&arg>=0&&ScalarRaw(raw,p,1,arg))
                    ty=arg==0&&m.HasThis?m.DeclaringType:m.Parameters[arg-(m.HasThis?1:0)].ParameterType;
                if(p is not null&&p.OpCode.Code==Code.Ldc_R4&&p.Operand is float f32&&ScalarRaw(raw,p,2,BitConverter.SingleToInt32Bits(f32)))ty=m.Module.TypeSystem.Single;
                a.Roles[role]++;a.Types[InputTypeMatch(field.FieldType,ty)]++;
            }
        }
        return a;
    }
    private static object FieldDescriptor(PE.PEReader pe,SRM.MetadataReader reader,FieldDefinition f)
    {
        return new {serialization=SerializedShape(f),owner_base=OwnerBaseRole(reader,f.DeclaringType),
            field_type_base=f.FieldType is TypeDefinition t&&ReferenceEquals(t.Module,f.Module)?OwnerBaseRole(reader,t):0,
            type_class=InputType(f.FieldType),assignments=ReadFieldAssignments(pe,reader,f).Snapshot()};
    }
    // Exact original constructor/call endpoint census for the two root stores.
    // No original execution or assumption that a method returns the same object.
    private sealed class InitInput
    {
        internal int Kind,Typed,Role,Argument,ColorConstantShape;
        internal object Snapshot()=>new {kind=Kind,typed=Typed,role=Role,argument=Argument,color_constant_shape=ColorConstantShape};
    }
    private static InitInput ReadInitInput(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition m,Instruction? p,TypeReference expected,byte[] raw)
    {
        var a=new InitInput();if(p is null)return a;
        a.Kind=ArgumentProducers.ProducerCategory(p);
        var v=InputMember(pe,reader,m,p,raw);var ty=v.Type;a.Role=v.Role;
        int arg=ArgumentProducers.PhysicalArgument(m,p);
        if(arg>=0&&ScalarRaw(raw,p,1,arg))
        {
            a.Argument=arg+1;ty=arg==0&&m.HasThis?m.DeclaringType:m.Parameters[arg-(m.HasThis?1:0)].ParameterType;
        }
        if(p.OpCode.Code==Code.Newobj&&p.Operand is MethodReference ctor&&
           RawReferenceKind(reader,ctor,false)>0&&BodyOperandBytes(raw,p,ctor))
        {
            ty=ctor.DeclaringType;a.Role=InputRole(m,ctor);
            if(ctor.DeclaringType.FullName=="UnityEngine.Color"&&ctor.Parameters.Count is 3 or 4&&
                ctor.Parameters.All(x=>x.ParameterType.MetadataType==MetadataType.Single))
            {
                int n=ctor.Parameters.Count;
                bool ok=true;
                for(int j=0;j<n;j++)
                {
                    var q=ArgumentProducers.DirectInput(m,p,n-1-j);
                    if(q?.OpCode.Code!=Code.Ldc_R4||q.Operand is not float f||!ScalarRaw(raw,q,2,BitConverter.SingleToInt32Bits(f))||!float.IsFinite(f))
                        ok=false;
                }
                a.ColorConstantShape=ok?n:1;
            }
        }
        if(p.OpCode.Code==Code.Ldc_R4&&p.Operand is float f32&&ScalarRaw(raw,p,2,BitConverter.SingleToInt32Bits(f32)))ty=m.Module.TypeSystem.Single;
        if(ArgumentProducers.InputLocalIndex(p,false) is int local&&local>=0&&local<m.Body.Variables.Count&&ScalarRaw(raw,p,4,local))ty=m.Body.Variables[local].VariableType;
        a.Typed=InputTypeMatch(expected,ty);return a;
    }
    private sealed class ConstructorMapping
    {
        internal int Admission,Parameters,Stores,ExactSlots,OtherStores,DuplicateSlots,DistinctSlots;
        internal object Snapshot()=>new {admission=Admission,parameters=Parameters,stores=Stores,exact_slots=ExactSlots,
            other_stores=OtherStores,duplicate_slots=DuplicateSlots,distinct_slots=DistinctSlots};
    }
    private static ConstructorMapping ReadConstructorMapping(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition ctor,FieldDefinition[] targets)
    {
        var a=new ConstructorMapping();
        if(!ctor.IsConstructor||!ctor.HasThis||ctor.IsStatic||ctor.Parameters.Count>32||
           ReadBoundedBody(pe,reader,ctor).Outcome!=2)return a;
        a.Admission=1;a.Parameters=ctor.Parameters.Count;
        var raw=SRM.PEReaderExtensions.GetMethodBody(pe,ctor.RVA).GetILBytes()!;
        var found=new HashSet<int>();var slots=new HashSet<int>();
        foreach(var i in ctor.Body.Instructions)
        {
            if(i.OpCode.Code!=Code.Stfld||i.Operand is not FieldDefinition f)continue;
            if(!targets.Contains(f)){a.OtherStores++;continue;}
            a.Stores++;
            var receiver=ArgumentProducers.DirectInput(ctor,i,1);
            var value=ArgumentProducers.DirectInput(ctor,i,0);
            if(!BodyOperandBytes(raw,i,f)||RawReferenceKind(reader,f,true)!=2||
               receiver is null||ArgumentProducers.PhysicalArgument(ctor,receiver)!=0||!ScalarRaw(raw,receiver,1,0)||value is null)continue;
            int p=ArgumentProducers.PhysicalArgument(ctor,value);
            if(p<=0||p>ctor.Parameters.Count||!ScalarRaw(raw,value,1,p)||
               InputTypeMatch(f.FieldType,ctor.Parameters[p-1].ParameterType)!=2)continue;
            a.ExactSlots++;if(!found.Add(f.MetadataToken.ToInt32())||!slots.Add(p))a.DuplicateSlots++;
        }
        a.DistinctSlots=slots.Count;
        if(a.Stores==targets.Length&&a.ExactSlots==targets.Length&&a.DuplicateSlots==0)a.Admission=2;
        return a;
    }
    // Fixed type/API categories; no private member names, tokens, or values.
    private static int FactoryType(MethodDefinition caller,TypeReference t)
    {
        if(t.MetadataType==MetadataType.Boolean)return 1;
        if(t.MetadataType==MetadataType.Int32)return 2;
        if(t.MetadataType==MetadataType.Single)return 3;
        if(t.Scope is AssemblyNameReference a&&EngineAssemblies.Contains(a.Name))
            return t.FullName switch {"UnityEngine.Color"=>4,"UnityEngine.Vector3"=>5,
                "UnityEngine.Quaternion"=>6,"UnityEngine.Transform"=>7,"UnityEngine.GameObject"=>8,
                "UnityEngine.Light"=>9,_=>10};
        if(t is TypeDefinition d&&ReferenceEquals(d.Module,caller.Module))return 11;
        return 12;
    }
    private static int FactoryApi(MethodReference m)
    {
        if(m.DeclaringType.Scope is not AssemblyNameReference a||!EngineAssemblies.Contains(a.Name))return 0;
        return m.DeclaringType.FullName switch {"UnityEngine.Time"=>1,"UnityEngine.RenderSettings"=>2,
            "UnityEngine.Transform"=>3,"UnityEngine.Light"=>4,"UnityEngine.Color"=>5,
            "UnityEngine.Camera"=>6,"UnityEngine.GameObject"=>7,"UnityEngine.Component"=>8,
            "UnityEngine.Mathf"=>9,"UnityEngine.Gradient"=>10,"UnityEngine.AnimationCurve"=>11,
            "UnityEngine.QualitySettings"=>12,_=>13};
    }
    private sealed class FactoryInput
    {
        internal int Type,Kind,Match,Api,FieldShape,FieldReceiver,LocalEndpoint,EndpointBody,EndpointReturnType;
        internal object Snapshot()=>new {type=Type,kind=Kind,match=Match,api=Api,field_shape=FieldShape,
            field_receiver=FieldReceiver,local_endpoint=LocalEndpoint,endpoint_body=EndpointBody,
            endpoint_return_type=EndpointReturnType};
    }
    private static FactoryInput DescribeFactoryInput(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition m,
        Instruction? p,TypeReference expected,byte[] raw)
    {
        var r=new FactoryInput{Type=FactoryType(m,expected)};
        if(p is null)return r;
        var a=ReadInitInput(pe,reader,m,p,expected,raw);r.Kind=a.Kind;r.Match=a.Typed;
        if(p.Operand is FieldDefinition f&&ReferenceEquals(f.Module,m.Module)&&
            RawReferenceKind(reader,f,true)==2&&BodyOperandBytes(raw,p,f))
        {
            r.FieldShape=SerializedShape(f);
            if(p.OpCode.Code==Code.Ldsfld&&f.IsStatic)r.FieldReceiver=1;
            if(p.OpCode.Code==Code.Ldfld&&!f.IsStatic)
            {
                var recv=ArgumentProducers.DirectInput(m,p,0);
                r.FieldReceiver=recv is null?0:m.HasThis&&ArgumentProducers.PhysicalArgument(m,recv)==0&&ScalarRaw(raw,recv,1,0)?2:3;
            }
        }
        if(p.Operand is MethodReference mr&&RawReferenceKind(reader,mr,false)>0&&BodyOperandBytes(raw,p,mr))
        {
            r.Api=FactoryApi(mr);
            if(mr is MethodDefinition d&&ReferenceEquals(d.Module,m.Module)&&RawReferenceKind(reader,d,false)==2)
            {
                r.LocalEndpoint=ReferenceEquals(d.DeclaringType,m.DeclaringType)?1:2;
                r.EndpointBody=ReadBoundedBody(pe,reader,d).Outcome;
                r.EndpointReturnType=FactoryType(d,d.ReturnType);
            }
        }
        return r;
    }
    private sealed class FactoryReturn
    {
        internal int Kind,Match,NullLiteral,LocalOutcome,LocalStores,LocalEntry;
        internal int[] StoreOutcomes=new int[5],OriginKinds=new int[10],OriginTypes=new int[4];
        internal List<FactoryInput> Origins=new();
        internal object Snapshot()=>new {kind=Kind,match=Match,null_literal=NullLiteral,local_outcome=LocalOutcome,
            local_stores=LocalStores,local_entry=LocalEntry,store_outcomes=StoreOutcomes,origin_kinds=OriginKinds,
            origin_types=OriginTypes,origins=Origins.OrderBy(x=>JsonSerializer.Serialize(x.Snapshot()),StringComparer.Ordinal).Select(x=>x.Snapshot()).ToArray()};
    }
    private static FactoryReturn ReadFactoryReturn(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition d,Instruction ret,byte[] raw)
    {
        var a=new FactoryReturn();
        var p=ArgumentProducers.DirectInput(d,ret,0);
        if(p is null)return a;
        var direct=ReadInitInput(pe,reader,d,p,d.ReturnType,raw);a.Kind=direct.Kind;a.Match=direct.Typed;
        void Add(Instruction q)
        {
            var x=DescribeFactoryInput(pe,reader,d,q,d.ReturnType,raw);
            Need(x.Kind>=0&&x.Kind<10&&x.Match>=0&&x.Match<4);
            a.OriginKinds[x.Kind]++;a.OriginTypes[x.Match]++;a.Origins.Add(x);
            Need(a.Origins.Count<=128);
        }
        if(p.OpCode.Code==Code.Ldnull&&ScalarRaw(raw,p,0,0))a.NullLiteral=1;
        int local=ArgumentProducers.InputLocalIndex(p,false);
        if(local<0||local>=d.Body.Variables.Count||!ScalarRaw(raw,p,4,local)){Add(p);return a;}
        var (cfg,stores)=ArgumentProducers.InputLocalStores(d,p);
        a.LocalOutcome=cfg.Outcome;a.LocalStores=cfg.Stores;a.LocalEntry=cfg.Entry?1:0;
        foreach(var store in stores)
        {
            var (flow,terminals)=ArgumentProducers.InputStackOrigins(d,store);
            Need(flow.Outcome>=0&&flow.Outcome<=4);
            a.StoreOutcomes[flow.Outcome]++;
            if(flow.Outcome is 2 or 3)foreach(var q in terminals)Add(q);
        }
        return a;
    }
    // One bounded local call edge beyond the non-null factory return.
    // Counts and fixed public API categories; no private names/values.
    private static int TransformGetter(MethodReference m)
    {
        if(FactoryApi(m)!=3||!m.HasThis||m.Parameters.Count!=0||
            m.ReturnType.FullName!="UnityEngine.Vector3")return 0;
        return m.Name switch {"get_position"=>1,"get_localPosition"=>2,"get_forward"=>3,
            "get_up"=>4,"get_right"=>5,"get_eulerAngles"=>6,"get_localEulerAngles"=>7,
            "get_localScale"=>8,"get_lossyScale"=>9,_=>10};
    }
    // Exact typed palette arguments. Only fixed public Unity API roles and
    // coarse literal classes leave the private scanner; never raw values/names.
    private static int ColorApiRole(MethodReference m)
    {
        if(m.ReturnType.FullName!="UnityEngine.Color"||FactoryApi(m)==0)return 0;
        if(m.DeclaringType.FullName=="UnityEngine.Color"&&!m.HasThis)
        {
            if(m.Parameters.Count==0)return m.Name switch {
                "get_black"=>1,"get_white"=>2,"get_clear"=>3,"get_gray" or "get_grey"=>4,
                "get_red"=>5,"get_green"=>6,"get_blue"=>7,"get_yellow"=>8,
                "get_cyan"=>9,"get_magenta"=>10,_=>11};
            if(m.Name=="Lerp"&&m.Parameters.Count==3)return 12;
            if(m.Name=="LerpUnclamped"&&m.Parameters.Count==3)return 13;
            if(m.Name=="HSVToRGB"&&m.Parameters.Count is 3 or 4)return 14;
        }
        if(m.DeclaringType.FullName=="UnityEngine.Gradient"&&m.HasThis&&m.Name=="Evaluate"&&
           m.Parameters.Count==1&&m.Parameters[0].ParameterType.MetadataType==MetadataType.Single)return 15;
        if(m.DeclaringType.FullName=="UnityEngine.RenderSettings"&&!m.HasThis&&m.Parameters.Count==0)
            return m.Name switch {"get_ambientSkyColor"=>16,"get_ambientEquatorColor"=>17,
                "get_ambientGroundColor"=>18,"get_ambientLight"=>19,_=>20};
        return 21;
    }
    // Separate bounded provenance; do not execute original IL or publish private tokens.
    // Ordered bounded operand provenance, not evaluation or runtime reachability.
    // Strict fixed public API shape, not engine body resolution.
    private static int PaletteColorOperation(MethodReference m)
    {
        if(FactoryApi(m)!=5||m.HasThis||m.ExplicitThis||m.HasGenericParameters||
           m.ReturnType.FullName!="UnityEngine.Color"||InputTypeMatch(m.DeclaringType,m.ReturnType)!=2||
           m.Parameters.Count!=2)return 0;
        bool c(int j)=>InputTypeMatch(m.ReturnType,m.Parameters[j].ParameterType)==2;
        bool f(int j)=>m.Parameters[j].ParameterType.MetadataType==MetadataType.Single;
        return m.Name switch {
            "op_Multiply" when c(0)&&f(1)=>1,
            "op_Multiply" when f(0)&&c(1)=>2,
            "op_Multiply" when c(0)&&c(1)=>3,
            "op_Division" when c(0)&&f(1)=>4,
            "op_Addition" when c(0)&&c(1)=>5,
            "op_Subtraction" when c(0)&&c(1)=>6,
            _=>0};
    }
    // Exact construction provenance for admitted field identities. Same-module
    // direct MethodDef references only; no original execution or private names.
    private sealed class PaletteCtorStore
    {
        internal int Field,Kind,Match,Argument,Receiver,Child;
        internal List<InitInput> Inputs=new();
        internal object Snapshot()=>new {field=Field,kind=Kind,match=Match,argument=Argument,receiver=Receiver,
            child=Child,inputs=Inputs.Select(x=>x.Snapshot()).ToArray()};
    }
    private static PaletteCtorStore ReadPaletteCtorStore(PE.PEReader pe,SRM.MetadataReader reader,
        MethodDefinition m,Instruction i,FieldDefinition f,int fieldId,Func<MethodDefinition,int> ctorId,byte[] raw)
    {
        var a=new PaletteCtorStore{Field=fieldId};
        if(i.OpCode.Code!=Code.Stfld||!ReferenceEquals(i.Operand,f)||!m.IsConstructor||!m.HasThis||
           !ReferenceEquals(m.DeclaringType,f.DeclaringType)||RawReferenceKind(reader,f,true)!=2||!BodyOperandBytes(raw,i,f))return a;
        var recv=ArgumentProducers.DirectInput(m,i,1);
        if(recv is null||ArgumentProducers.PhysicalArgument(m,recv)!=0||!ScalarRaw(raw,recv,1,0))return a;
        a.Receiver=2;
        var p=ArgumentProducers.DirectInput(m,i,0);
        if(p is null)return a;
        var v=ReadInitInput(pe,reader,m,p,f.FieldType,raw);
        a.Kind=v.Kind;a.Match=v.Typed;
        int arg=ArgumentProducers.PhysicalArgument(m,p);
        if(arg>0&&arg<=m.Parameters.Count&&ScalarRaw(raw,p,1,arg)&&a.Match==2)a.Argument=arg;
        if(p.OpCode.Code==Code.Newobj&&p.Operand is MethodDefinition d&&ReferenceEquals(d.Module,m.Module)&&
           d.IsConstructor&&d.HasThis&&d.Parameters.Count<=32&&RawReferenceKind(reader,d,false)==2&&
           BodyOperandBytes(raw,p,d)&&a.Match==2)
        {
            a.Child=ctorId(d);
            for(int j=0;j<d.Parameters.Count;j++)
                a.Inputs.Add(ReadInitInput(pe,reader,m,ArgumentProducers.DirectInput(m,p,d.Parameters.Count-1-j),d.Parameters[j].ParameterType,raw));
        }
        return a;
    }
    private sealed class PaletteCtorCall
    {
        internal int Ctor,Form,Admission,OwnerBase,Lifecycle,CallerType;
        internal List<InitInput> Inputs=new();
        internal List<FactoryInput> Details=new();
        internal List<TargetPath?> Fields=new();
        internal object Snapshot()=>new {ctor=Ctor,form=Form,admission=Admission,owner_base=OwnerBase,
            lifecycle=Lifecycle,caller_type=CallerType,inputs=Inputs.Select(x=>x.Snapshot()).ToArray(),
            details=Details.Select(x=>x.Snapshot()).ToArray(),fields=Fields.Select(x=>x?.Snapshot()).ToArray()};
    }
    private static PaletteCtorCall ReadPaletteCtorCall(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition m,
        Instruction i,MethodDefinition ctor,int id)
    {
        var a=new PaletteCtorCall{Ctor=id};
        if(!ReferenceEquals(i.Operand,ctor)||!ReferenceEquals(ctor.Module,m.Module)||
           !ctor.IsConstructor||!ctor.HasThis||ctor.Parameters.Count>32)return a;
        a.Form=i.OpCode.Code switch{Code.Newobj=>1,Code.Call=>2,Code.Callvirt=>3,_=>4};
        if(a.Form is not (1 or 2)||RawReferenceKind(reader,ctor,false)!=2||ReadBoundedBody(pe,reader,m).Outcome!=2)return a;
        var raw=SRM.PEReaderExtensions.GetMethodBody(pe,m.RVA).GetILBytes()!;
        if(!BodyOperandBytes(raw,i,ctor))return a;
        a.Admission=1;a.OwnerBase=OwnerBaseRole(reader,m.DeclaringType);a.Lifecycle=LifecycleRole(m);
        a.CallerType=ReferenceEquals(m.DeclaringType,ctor.DeclaringType)?1:2;
        for(int j=0;j<ctor.Parameters.Count;j++)
        {
            var expected=ctor.Parameters[j].ParameterType;
            var p=ArgumentProducers.DirectInput(m,i,ctor.Parameters.Count-1-j);
            a.Inputs.Add(ReadInitInput(pe,reader,m,p,expected,raw));
            a.Details.Add(DescribeFactoryInput(pe,reader,m,p,expected,raw));
            a.Fields.Add(p is not null&&(p.OpCode.Code is Code.Ldfld or Code.Ldsfld)?
                ReadTargetPath(reader,m,p,expected,raw):null);
        }
        if(a.Inputs.All(x=>x.Typed==2))a.Admission=2;
        return a;
    }
    private static object ReadPaletteConstruction(PE.PEReader pe,SRM.MetadataReader reader,List<FieldDefinition> defs)
    {
        Need(defs.Count>0&&defs.Count<=64);
        var constructors=new List<MethodDefinition>();
        int Id(MethodDefinition d)
        {
            int n=constructors.FindIndex(x=>ReferenceEquals(x,d));
            if(n<0){constructors.Add(d);Need(constructors.Count<=32);n=constructors.Count-1;}
            return n+1;
        }
        var stores=new List<(int Ctor,PaletteCtorStore Store)>();
        foreach(var f in defs)
        foreach(var m in f.DeclaringType.Methods.Where(x=>x.IsConstructor&&x.HasBody))
        {
            if(ReadBoundedBody(pe,reader,m).Outcome!=2)continue;
            byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,m.RVA).GetILBytes()!;
            foreach(var i in m.Body.Instructions.Where(x=>x.OpCode.Code==Code.Stfld&&ReferenceEquals(x.Operand,f)))
            {
                int id=Id(m);stores.Add((id,ReadPaletteCtorStore(pe,reader,m,i,f,defs.IndexOf(f)+1,Id,raw)));
                Need(stores.Count<=128);
            }
        }
        var calls=new List<PaletteCtorCall>();
        int methods=0,bodies=0,unresolvedRefs=0;
        var module=defs[0].Module;
        foreach(var type in module.GetTypes())
        foreach(var m in type.Methods)
        {
            methods++;Need(methods<=65536);
            if(!m.HasBody)continue;
            bodies++;
            foreach(var i in m.Body.Instructions)
            {
                if(i.Operand is not MethodReference mr||mr.Name!=".ctor")continue;
                int n=constructors.FindIndex(x=>ReferenceEquals(x,mr));
                if(n>=0){calls.Add(ReadPaletteCtorCall(pe,reader,m,i,constructors[n],n+1));Need(calls.Count<=256);}
                else if(mr is not MethodDefinition&&constructors.Any(c=>InputTypeMatch(c.DeclaringType,mr.DeclaringType)==2))
                {unresolvedRefs++;Need(unresolvedRefs<=4096);}
            }
        }
        return new {methods,bodies,unresolved_member_refs=unresolvedRefs,constructors=constructors.Select((c,j)=>new {
            id=j+1,parameters=c.Parameters.Count,owner_base=OwnerBaseRole(reader,c.DeclaringType),
            serializable=c.DeclaringType.IsSerializable,body=ReadBoundedBody(pe,reader,c).Outcome,
            parameter_types=c.Parameters.Select(p=>FactoryType(c,p.ParameterType)).ToArray()}).ToArray(),
            stores=stores.Select(x=>new {ctor=x.Ctor,store=x.Store.Snapshot()}).ToArray(),
            calls=calls.Select(x=>x.Snapshot()).ToArray()};
    }
    // Conservative per-slot CFG origins for exact outer constructor calls.
    // Only completed paths admit terminal producers; no CFG is executed.
    private sealed class PaletteCtorInputFlow
    {
        internal int Slot,Type,Direct,Match,Outcome,States,LocalOutcome,LocalStores,LocalEntry;
        internal int[] Categories=new int[10],LocalKinds=new int[10];
        internal List<PaletteExpression> Origins=new(),LocalOrigins=new();
        internal object Snapshot()=>new {slot=Slot,type=Type,direct=Direct,match=Match,outcome=Outcome,states=States,
            categories=Categories,origins=Origins.Select(x=>x.Snapshot()).ToArray(),
            local_outcome=LocalOutcome,local_stores=LocalStores,local_entry=LocalEntry,local_kinds=LocalKinds,
            local_origins=LocalOrigins.Select(x=>x.Snapshot()).ToArray()};
    }
    private static PaletteCtorInputFlow ReadPaletteCtorInputFlow(PE.PEReader pe,SRM.MetadataReader reader,
        MethodDefinition m,Instruction site,MethodDefinition ctor,int slot,byte[] raw)
    {
        var expected=ctor.Parameters[slot].ParameterType;
        var a=new PaletteCtorInputFlow{Slot=slot,Type=FactoryType(m,expected)};
        int depth=ctor.Parameters.Count-1-slot;
        var p=ArgumentProducers.DirectInput(m,site,depth);
        if(p is not null)
        {
            var d=ReadInitInput(pe,reader,m,p,expected,raw);a.Direct=d.Kind;a.Match=d.Typed;
            int loc=ArgumentProducers.InputLocalIndex(p,false);
            if(loc>=0&&loc<m.Body.Variables.Count&&ScalarRaw(raw,p,4,loc))
            {
                var (cfg,stores)=ArgumentProducers.InputLocalStores(m,p);
                a.LocalOutcome=cfg.Outcome;a.LocalStores=cfg.Stores;a.LocalEntry=cfg.Entry?1:0;
                foreach(var st in stores)
                {
                    var (flow,origins)=ArgumentProducers.InputStackOrigins(m,st);
                    if(flow.Outcome is not (2 or 3))continue;
                    foreach(var o in origins)
                    {
                        int k=ArgumentProducers.ProducerCategory(o);Need(k>=0&&k<10);
                        a.LocalKinds[k]++;
                        int budget=64;a.LocalOrigins.Add(TracePaletteExpression(pe,reader,m,o,expected,raw,1,new HashSet<Instruction>(),ref budget));
                        Need(a.LocalOrigins.Count<=128);
                    }
                }
            }
        }
        var (q,terminals)=ArgumentProducers.ConstructorStackOrigins(m,site,depth);
        a.Outcome=q.Outcome;a.States=q.States;a.Categories=q.Categories;
        if(q.Outcome is 2 or 3)
            foreach(var o in terminals)
            {
                int budget=64;a.Origins.Add(TracePaletteExpression(pe,reader,m,o,expected,raw,1,new HashSet<Instruction>(),ref budget));
                Need(a.Origins.Count<=128);
            }
        return a;
    }
    private static object ReadPaletteUpstreamInputs(PE.PEReader pe,SRM.MetadataReader reader,List<FieldDefinition> defs)
    {
        // Outer owner is the exact declaring type of the shared nested root
        // identified first in the historical ordinal grouping.
        Need(defs.Count>0);
        var root=defs[0];var module=root.Module;
        var ctors=root.DeclaringType.Methods.Where(m=>m.IsConstructor&&m.HasThis&&m.HasBody&&m.Parameters.Count<=32&&
            m.Body.Instructions.Any(i=>i.OpCode.Code==Code.Stfld&&ReferenceEquals(i.Operand,root))).ToArray();
        Need(ctors.Length==1);
        var ctor=ctors[0];
        var calls=new List<object>();var owners=new HashSet<int>();var methods=new HashSet<int>();
        foreach(var t in module.GetTypes())
        foreach(var m in t.Methods)
        {
            if(!m.HasBody)continue;
            foreach(var i in m.Body.Instructions)
            {
                if(!ReferenceEquals(i.Operand,ctor))continue;
                var admitted=ReadPaletteCtorCall(pe,reader,m,i,ctor,1);
                if(admitted.Admission==0)continue;
                owners.Add(t.MetadataToken.ToInt32());methods.Add(m.MetadataToken.ToInt32());
                byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,m.RVA).GetILBytes()!;
                var inputs=Enumerable.Range(0,ctor.Parameters.Count).Select(slot=>ReadPaletteCtorInputFlow(pe,reader,m,i,ctor,slot,raw)).ToArray();
                calls.Add(new {form=admitted.Form,owner_base=admitted.OwnerBase,lifecycle=admitted.Lifecycle,inputs=inputs.Select(x=>x.Snapshot()).ToArray()});
                Need(calls.Count<=32);
            }
        }
        return new {distinct_owner_defs=owners.Count,distinct_caller_defs=methods.Count,parameters=ctor.Parameters.Count,calls=calls.ToArray()};
    }
    // Admit only authenticated direct field paths with exact argument roots.
    // Group private identities as deterministic ordinals; never emit names/tokens.
    private static object ReadPaletteOwnerBinding(PE.PEReader pe,SRM.MetadataReader reader,List<FieldDefinition> defs,List<FieldDefinition>? providerRoots=null,List<FieldDefinition>? providerTargets=null)
    {
        Need(defs.Count>0);
        var root=defs[0];var module=root.Module;
        var ctor=root.DeclaringType.Methods.Single(m=>m.IsConstructor&&m.HasThis&&m.HasBody&&m.Parameters.Count<=32&&
            m.Body.Instructions.Any(i=>i.OpCode.Code==Code.Stfld&&ReferenceEquals(i.Operand,root)));
        var callers=new List<MethodDefinition>();
        var fields=new List<FieldDefinition>();
        int FieldId(FieldDefinition? f)
        {
            if(f is null)return 0;
            int n=fields.FindIndex(x=>ReferenceEquals(x,f));
            if(n<0){fields.Add(f);Need(fields.Count<=64);n=fields.Count-1;}
            return n+1;
        }
        var sites=new List<object>();
        foreach(var t in module.GetTypes())
        foreach(var m in t.Methods)
        {
            if(!m.HasBody)continue;
            foreach(var i in m.Body.Instructions)
            {
                if(!ReferenceEquals(i.Operand,ctor))continue;
                var admitted=ReadPaletteCtorCall(pe,reader,m,i,ctor,1);
                if(admitted.Admission==0)continue;
                if(!callers.Contains(m)){callers.Add(m);Need(callers.Count<=8);}
                var raw=SRM.PEReaderExtensions.GetMethodBody(pe,m.RVA).GetILBytes()!;
                var inputs=new List<object>();
                for(int j=0;j<ctor.Parameters.Count;j++)
                {
                    var p=ArgumentProducers.DirectInput(m,i,ctor.Parameters.Count-1-j);
                    var path=p is not null&&(p.OpCode.Code is Code.Ldfld or Code.Ldsfld)?ReadTargetPath(reader,m,p,ctor.Parameters[j].ParameterType,raw):null;
                    if(path is null)continue;
                    int arg=path.Outcome==2?path.PhysicalRootArgument:-1;
                    var ty=arg<0?null:arg==0&&m.HasThis?m.DeclaringType:m.Parameters[arg-(m.HasThis?1:0)].ParameterType;
                    var dt=ty as TypeDefinition;
                    inputs.Add(new {slot=j,path=path.Snapshot(),argument=arg+1,
                        root=path.Outcome==2?FieldId(path.RootDef):0,terminal=path.Outcome==2?FieldId(path.TerminalDef):0,
                        argument_owner_base=dt is null?0:OwnerBaseRole(reader,dt),
                        argument_serializable=dt is not null&&dt.IsSerializable});
                }
                sites.Add(new {caller=callers.IndexOf(m)+1,form=admitted.Form,inputs=inputs.ToArray()});Need(sites.Count<=32);
            }
        }
        var upstream=new List<object>();int unresolved=0;
        foreach(var t in module.GetTypes())
        foreach(var m in t.Methods)
        {
            if(!m.HasBody)continue;
            foreach(var i in m.Body.Instructions)
            {
                if(i.Operand is not MethodReference mr)continue;
                int n=callers.FindIndex(x=>ReferenceEquals(x,mr));
                if(n<0)
                {
                    if(mr is not MethodDefinition&&callers.Any(c=>c.Name==mr.Name&&InputTypeMatch(c.DeclaringType,mr.DeclaringType)==2))unresolved++;
                    continue;
                }
                var d=callers[n];int form=i.OpCode.Code switch{Code.Call=>1,Code.Callvirt=>2,_=>3};
                bool exact=(form is 1 or 2)&&d.Parameters.Count<=32&&RawReferenceKind(reader,d,false)==2&&ReadBoundedBody(pe,reader,m).Outcome==2;
                byte[] raw=exact?SRM.PEReaderExtensions.GetMethodBody(pe,m.RVA).GetILBytes()!:Array.Empty<byte>();
                exact=exact&&BodyOperandBytes(raw,i,d);
                var args=new List<object>();
                if(exact)
                {
                    for(int j=0;j<d.Parameters.Count;j++)
                    {
                        var p=ArgumentProducers.DirectInput(m,i,d.Parameters.Count-1-j);
                        var v=ReadInitInput(pe,reader,m,p,d.Parameters[j].ParameterType,raw);
                        var path=p is not null&&(p.OpCode.Code is Code.Ldfld or Code.Ldsfld)?ReadTargetPath(reader,m,p,d.Parameters[j].ParameterType,raw):null;
                        args.Add(new {slot=j,detail=v.Snapshot(),path=path?.Snapshot()});
                        if(providerRoots is not null&&providerTargets is not null&&path is not null&&
                            path.Outcome==2&&path.Depth==1&&path.Receiver==2&&path.RootDef is FieldDefinition rf)
                        {
                            var eligible=fields.Where(f=>InputTypeMatch(f.DeclaringType,d.Parameters[j].ParameterType)==2).ToArray();
                            if(eligible.Length>0)
                            {
                                if(!providerRoots.Contains(rf))providerRoots.Add(rf);
                                foreach(var f in eligible)if(!providerTargets.Contains(f))providerTargets.Add(f);
                                Need(providerRoots.Count<=8&&providerTargets.Count<=64);
                            }
                        }
                    }
                }
                upstream.Add(new {callee=n+1,form,exact,owner_base=OwnerBaseRole(reader,t),lifecycle=LifecycleRole(m),arguments=args.ToArray()});Need(upstream.Count<=128);
            }
        }
        return new {callers=callers.Select((m,j)=>new {id=j+1,parameters=m.Parameters.Count,has_this=m.HasThis,
            owner_base=OwnerBaseRole(reader,m.DeclaringType),cfg_preflight=ArgumentProducers.ConstructorCfgPreflight(m),
            parameter_types=m.Parameters.Select(p=>FactoryType(m,p.ParameterType)).ToArray()}).ToArray(),
            sites=sites.ToArray(),fields=fields.Select((f,j)=>new {id=j+1,descriptor=FieldDescriptor(pe,reader,f)}).ToArray(),
            upstream=upstream.ToArray(),unresolved_member_refs=unresolved};
    }
    // Same-module reference census for the exact upstream provider field.
    // Scope excludes reflection/native stores, external modules and unsupported bodies.
    private static object ReadPaletteProviderStores(PE.PEReader pe,SRM.MetadataReader reader,FieldDefinition root,FieldDefinition[] targets)
    {
        int methods=0,bodies=0,reads=0,addresses=0,other=0,rejected=0,unresolved=0,refs=0;
        var stores=new List<object>();
        foreach(var t in root.Module.GetTypes())
        foreach(var m in t.Methods)
        {
            methods++;Need(methods<=65536);
            if(!m.HasBody)continue;
            bodies++;
            foreach(var i in m.Body.Instructions)
            {
                if(i.Operand is not FieldReference fr)continue;
                if(!ReferenceEquals(fr,root))
                {
                    if(fr is not FieldDefinition&&fr.Name==root.Name&&InputTypeMatch(fr.DeclaringType,root.DeclaringType)==2&&InputTypeMatch(fr.FieldType,root.FieldType)==2)unresolved++;
                    continue;
                }
                refs++;Need(refs<=4096);
                if(RawReferenceKind(reader,root,true)!=2||ReadBoundedBody(pe,reader,m).Outcome!=2){rejected++;continue;}
                byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,m.RVA).GetILBytes()!;
                if(!BodyOperandBytes(raw,i,root)){rejected++;continue;}
                if(i.OpCode.Code is Code.Ldfld or Code.Ldsfld){reads++;continue;}
                if(i.OpCode.Code is Code.Ldflda or Code.Ldsflda){addresses++;continue;}
                if(i.OpCode.Code is not (Code.Stfld or Code.Stsfld)){other++;continue;}
                if((i.OpCode.Code==Code.Stsfld)!=root.IsStatic){rejected++;continue;}
                var recv=root.IsStatic?null:ArgumentProducers.DirectInput(m,i,1);
                int receiver=root.IsStatic?1:recv is not null&&m.HasThis&&ArgumentProducers.PhysicalArgument(m,recv)==0&&ScalarRaw(raw,recv,1,0)?2:recv is null?0:3;
                var p=ArgumentProducers.DirectInput(m,i,0);
                var detail=ReadInitInput(pe,reader,m,p,root.FieldType,raw);
                var description=DescribeFactoryInput(pe,reader,m,p,root.FieldType,raw);
                var path=p is not null&&(p.OpCode.Code is Code.Ldfld or Code.Ldsfld)?ReadTargetPath(reader,m,p,root.FieldType,raw):null;
                int endpoint=0,parameters=0,body=0,ctorMap=0;
                var inputs=new List<InitInput>();var returns=new List<FactoryReturn>();var mapped=new List<int>();
                if(p is not null&&p.Operand is MethodDefinition d&&ReferenceEquals(d.Module,m.Module)&&
                   RawReferenceKind(reader,d,false)==2&&BodyOperandBytes(raw,p,d)&&d.Parameters.Count<=32&&detail.Typed==2)
                {
                    bool isCtor=p.OpCode.Code==Code.Newobj&&d.IsConstructor&&InputTypeMatch(root.FieldType,d.DeclaringType)==2;
                    bool isCall=(p.OpCode.Code is Code.Call or Code.Callvirt)&&!d.IsConstructor&&InputTypeMatch(root.FieldType,d.ReturnType)==2;
                    if(isCtor||isCall)
                    {
                        endpoint=isCtor?1:2;parameters=d.Parameters.Count;body=ReadBoundedBody(pe,reader,d).Outcome;
                        for(int j=0;j<parameters;j++)
                            inputs.Add(ReadInitInput(pe,reader,m,ArgumentProducers.DirectInput(m,p,parameters-1-j),d.Parameters[j].ParameterType,raw));
                        if(body==2)
                        {
                            var eraw=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
                            if(isCtor)
                            {
                                var relevant=targets.Where(f=>ReferenceEquals(f.DeclaringType,d.DeclaringType)).ToArray();
                                ctorMap=ReadConstructorMapping(pe,reader,d,relevant).Admission;
                                foreach(var f in relevant)
                                {
                                    var site=d.Body.Instructions.Where(x=>x.OpCode.Code==Code.Stfld&&ReferenceEquals(x.Operand,f)).ToArray();
                                    int slot=site.Length==1?ReadPaletteCtorStore(pe,reader,d,site[0],f,1,_=>0,eraw).Argument:0;
                                    mapped.Add(slot);
                                }
                            }
                            else
                                foreach(var ret in d.Body.Instructions.Where(x=>x.OpCode.Code==Code.Ret))
                                {returns.Add(ReadFactoryReturn(pe,reader,d,ret,eraw));Need(returns.Count<=128);}
                        }
                    }
                }
                stores.Add(new {owner_base=OwnerBaseRole(reader,t),lifecycle=LifecycleRole(m),receiver,
                    same_declaring_type=ReferenceEquals(t,root.DeclaringType),detail=detail.Snapshot(),description=description.Snapshot(),
                    path=path?.Snapshot(),endpoint,parameters,body,ctor_map=ctorMap,mapped_slots=mapped.ToArray(),
                    inputs=inputs.Select(x=>x.Snapshot()).ToArray(),returns=returns.Select(x=>x.Snapshot()).ToArray()});
                Need(stores.Count<=128);
            }
        }
        return new {descriptor=FieldDescriptor(pe,reader,root),methods,bodies,refs,reads,addresses,other,rejected,
            unresolved_member_refs=unresolved,stores=stores.ToArray()};
    }
    // Exact all-module write census for the admitted Color fields. The
    // receiver path is verified independently of the stored value producer.
    private static object ReadPaletteColorWrites(PE.PEReader pe,SRM.MetadataReader reader,FieldDefinition field,List<FieldDefinition> roots)
    {
        int methods=0,bodies=0,refs=0,reads=0,addresses=0,other=0,rejected=0,unresolved=0;
        var stores=new List<object>();
        foreach(var t in field.Module.GetTypes())
        foreach(var m in t.Methods)
        {
            methods++;Need(methods<=65536);
            if(!m.HasBody)continue;
            bodies++;
            foreach(var i in m.Body.Instructions)
            {
                if(i.Operand is not FieldReference f)continue;
                if(!ReferenceEquals(f,field))
                {
                    if(f is not FieldDefinition&&f.Name==field.Name&&InputTypeMatch(f.DeclaringType,field.DeclaringType)==2&&InputTypeMatch(f.FieldType,field.FieldType)==2)unresolved++;
                    continue;
                }
                refs++;Need(refs<=4096);
                if(RawReferenceKind(reader,field,true)!=2||ReadBoundedBody(pe,reader,m).Outcome!=2){rejected++;continue;}
                var raw=SRM.PEReaderExtensions.GetMethodBody(pe,m.RVA).GetILBytes()!;
                if(!BodyOperandBytes(raw,i,field)){rejected++;continue;}
                if(i.OpCode.Code is Code.Ldfld or Code.Ldsfld){reads++;continue;}
                if(i.OpCode.Code is Code.Ldflda or Code.Ldsflda){addresses++;continue;}
                if(i.OpCode.Code is not (Code.Stfld or Code.Stsfld)){other++;continue;}
                if((i.OpCode.Code==Code.Stsfld)!=field.IsStatic){rejected++;continue;}
                var recv=field.IsStatic?null:ArgumentProducers.DirectInput(m,i,1);
                int receiver=field.IsStatic?1:recv is not null&&m.HasThis&&ArgumentProducers.PhysicalArgument(m,recv)==0&&ScalarRaw(raw,recv,1,0)?2:recv is null?0:3;
                var path=recv is not null&&(recv.OpCode.Code is Code.Ldfld or Code.Ldsfld)?ReadTargetPath(reader,m,recv,field.DeclaringType,raw):null;
                int root=path is not null&&path.Outcome==2&&path.RootDef is FieldDefinition rf?roots.IndexOf(rf)+1:0;
                var p=ArgumentProducers.DirectInput(m,i,0);
                var detail=ReadInitInput(pe,reader,m,p,field.FieldType,raw);
                int budget=64;
                var expression=TracePaletteExpression(pe,reader,m,p,field.FieldType,raw,1,new HashSet<Instruction>(),ref budget);
                // Do not emit actual component values. Report finite literal
                // shape, zero/one/other sign classification only.
                var literals=new List<int>();
                if(p is not null&&p.OpCode.Code==Code.Newobj&&p.Operand is MethodReference ctor&&
                   FactoryApi(ctor)==5&&ctor.DeclaringType.FullName=="UnityEngine.Color"&&
                   ctor.Name==".ctor"&&ctor.HasThis&&ctor.Parameters.Count is 3 or 4&&
                   ctor.Parameters.All(x=>x.ParameterType.MetadataType==MetadataType.Single)&&
                   RawReferenceKind(reader,ctor,false)>0&&BodyOperandBytes(raw,p,ctor)&&detail.Typed==2)
                {
                    for(int j=0;j<ctor.Parameters.Count;j++)
                    {
                        var q=ArgumentProducers.DirectInput(m,p,ctor.Parameters.Count-1-j);
                        int k=0;
                        if(q is not null&&q.OpCode.Code==Code.Ldc_R4&&q.Operand is float v&&ScalarRaw(raw,q,2,BitConverter.SingleToInt32Bits(v))&&float.IsFinite(v))
                            k=v==0?1:v==1?2:v<0?3:4;
                        literals.Add(k);
                    }
                }
                stores.Add(new {owner_base=OwnerBaseRole(reader,t),lifecycle=LifecycleRole(m),receiver,
                    same_declaring_type=ReferenceEquals(t,field.DeclaringType),provider_root=root,receiver_path=path?.Snapshot(),
                    detail=detail.Snapshot(),expression=expression.Snapshot(),color_literal_components=literals.ToArray()});
                Need(stores.Count<=128);
            }
        }
        return new {methods,bodies,refs,reads,addresses,other,rejected,unresolved_member_refs=unresolved,stores=stores.ToArray()};
    }
    // Endpoint census for the three exact provider-root writes. Record
    // declared local target, not dynamic dispatch or a numeric color.
    private static object ReadPaletteColorEndpoints(PE.PEReader pe,SRM.MetadataReader reader,List<FieldDefinition> roots,List<FieldDefinition> fields,List<(MethodDefinition Writer,Instruction Call,MethodDefinition Endpoint)>? gradientSites=null)
    {
        var endpoints=new List<MethodDefinition>();var receivers=new List<FieldDefinition>();var writers=new List<MethodDefinition>();
        int Id<T>(List<T> list,T value) where T:class
        {
            int n=list.FindIndex(x=>ReferenceEquals(x,value));
            if(n<0){list.Add(value);Need(list.Count<=128);n=list.Count-1;}
            return n+1;
        }
        var sites=new List<object>();
        foreach(var f in fields)
        foreach(var t in f.Module.GetTypes())
        foreach(var m in t.Methods)
        {
            if(!m.HasBody)continue;
            foreach(var i in m.Body.Instructions)
            {
                if(i.OpCode.Code!=Code.Stfld||!ReferenceEquals(i.Operand,f)||
                   RawReferenceKind(reader,f,true)!=2||ReadBoundedBody(pe,reader,m).Outcome!=2)continue;
                var raw=SRM.PEReaderExtensions.GetMethodBody(pe,m.RVA).GetILBytes()!;
                if(!BodyOperandBytes(raw,i,f))continue;
                var recv=ArgumentProducers.DirectInput(m,i,1);
                if(recv is null||recv.OpCode.Code!=Code.Ldfld)continue;
                var dest=ReadTargetPath(reader,m,recv,f.DeclaringType,raw);
                if(dest.Outcome!=2||dest.RootDef is null||!roots.Contains(dest.RootDef))continue;
                var p=ArgumentProducers.DirectInput(m,i,0);
                int endpoint=0,receiver=0,form=0,operation=0;
                var args=new List<FactoryInput>();
                var paths=new List<TargetPath?>();
                if(p is not null&&(p.OpCode.Code is Code.Call or Code.Callvirt)&&p.Operand is MethodReference mr&&
                    mr.Parameters.Count<=32&&RawReferenceKind(reader,mr,false)>0&&BodyOperandBytes(raw,p,mr)&&InputTypeMatch(f.FieldType,mr.ReturnType)==2)
                {
                    form=p.OpCode.Code==Code.Call?1:2;operation=PaletteColorOperation(mr);
                    if(mr is MethodDefinition d&&ReferenceEquals(d.Module,m.Module)&&RawReferenceKind(reader,d,false)==2)
                    {
                        endpoint=Id(endpoints,d);
                        if(gradientSites is not null){gradientSites.Add((m,p,d));Need(gradientSites.Count<=128);}
                    }
                    if(mr.HasThis)
                    {
                        var x=ArgumentProducers.DirectInput(m,p,mr.Parameters.Count);
                        var path=x is not null&&x.OpCode.Code==Code.Ldfld?ReadTargetPath(reader,m,x,mr.DeclaringType,raw):null;
                        if(path is not null&&path.Outcome==2&&path.TerminalDef is FieldDefinition rf)receiver=Id(receivers,rf);
                    }
                    for(int j=0;j<mr.Parameters.Count;j++)
                    {
                        var x=ArgumentProducers.DirectInput(m,p,mr.Parameters.Count-1-j);
                        args.Add(DescribeFactoryInput(pe,reader,m,x,mr.Parameters[j].ParameterType,raw));
                        paths.Add(x is not null&&(x.OpCode.Code is Code.Ldfld or Code.Ldsfld)?ReadTargetPath(reader,m,x,mr.Parameters[j].ParameterType,raw):null);
                    }
                }
                sites.Add(new {field=fields.IndexOf(f)+1,root=roots.IndexOf(dest.RootDef)+1,writer=Id(writers,m),
                    endpoint,receiver,form,color_operation=operation,arguments=args.Select(x=>x.Snapshot()).ToArray(),paths=paths.Select(x=>x?.Snapshot()).ToArray()});
                Need(sites.Count<=128);
            }
        }
        return new {sites=sites.ToArray(),writers=writers.Select((m,j)=>new {id=j+1,owner_base=OwnerBaseRole(reader,m.DeclaringType),
            parameters=m.Parameters.Count,cfg_preflight=ArgumentProducers.ConstructorCfgPreflight(m)}).ToArray(),
            receiver_fields=receivers.Select((f,j)=>new {id=j+1,descriptor=FieldDescriptor(pe,reader,f)}).ToArray(),
            endpoints=endpoints.Select((d,j)=>{
                int body=ReadBoundedBody(pe,reader,d).Outcome;var returns=new List<FactoryReturn>();var expressions=new List<PaletteExpression>();
                int branches=0,verified=0,virtualCalls=0;
                if(body==2)
                {
                    var raw=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
                    foreach(var i in d.Body.Instructions)
                    {
                        if(i.OpCode.FlowControl==FlowControl.Cond_Branch){branches++;if(ExactBranch(raw,i,d))verified++;}
                        if(i.OpCode.Code==Code.Callvirt)virtualCalls++;
                        if(i.OpCode.Code!=Code.Ret)continue;
                        returns.Add(ReadFactoryReturn(pe,reader,d,i,raw));
                        int budget=64;expressions.Add(TracePaletteExpression(pe,reader,d,ArgumentProducers.DirectInput(d,i,0),d.ReturnType,raw,1,new HashSet<Instruction>(),ref budget));Need(returns.Count<=128);
                    }
                }
                return new {id=j+1,body,owner_base=OwnerBaseRole(reader,d.DeclaringType),has_this=d.HasThis,
                    is_virtual=d.IsVirtual,is_final=d.IsFinal,owner_sealed=d.DeclaringType.IsSealed,
                    parameters=d.Parameters.Select(p=>FactoryType(d,p.ParameterType)).ToArray(),return_type=FactoryType(d,d.ReturnType),
                    branches,verified_branches=verified,virtual_calls=virtualCalls,returns=returns.Select(x=>x.Snapshot()).ToArray(),expressions=expressions.Select(x=>x.Snapshot()).ToArray()};
            }).ToArray()};
    }
    // Preserve raw field identity separately from argument type admission.
    // A mismatched or unresolved stack origin must never become a value proof.
    private static object ReadGradientOperand(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition m,Instruction site,int depth,TypeReference expected,byte[] raw,List<FieldDefinition> fields)
    {
        object Origin(Instruction? p)
        {
            var v=DescribeFactoryInput(pe,reader,m,p,expected,raw);
            int field=0,actualType=0,actualMatch=0,argument=0;
            TargetPath? path=null;
            if(p is not null)
            {
                int a=ArgumentProducers.PhysicalArgument(m,p);
                if(a>=0&&ScalarRaw(raw,p,1,a))argument=a+1;
                if(p.Operand is FieldDefinition f&&ReferenceEquals(f.Module,m.Module)&&
                   RawReferenceKind(reader,f,true)==2&&BodyOperandBytes(raw,p,f)&&
                   (p.OpCode.Code is Code.Ldfld or Code.Ldsfld or Code.Ldflda or Code.Ldsflda))
                {
                    int n=fields.FindIndex(x=>ReferenceEquals(x,f));
                    if(n<0){fields.Add(f);Need(fields.Count<=64);n=fields.Count-1;}
                    field=n+1;actualType=FactoryType(m,f.FieldType);actualMatch=InputTypeMatch(expected,f.FieldType);
                    if(p.OpCode.Code is Code.Ldfld or Code.Ldsfld)path=ReadTargetPath(reader,m,p,f.FieldType,raw);
                }
            }
            return new {detail=v.Snapshot(),field,actual_type=actualType,actual_match=actualMatch,argument,path=path?.Snapshot()};
        }
        var direct=ArgumentProducers.DirectInput(m,site,depth);
        var (flow,origins)=ArgumentProducers.ConstructorStackOrigins(m,site,depth);
        var terminals=new List<object>();
        if(flow.Outcome is 2 or 3)foreach(var o in origins){terminals.Add(Origin(o));Need(terminals.Count<=128);}
        return new {direct=Origin(direct),outcome=flow.Outcome,states=flow.States,categories=flow.Categories,origins=terminals.ToArray()};
    }
    private static int ExactSwitchTargets(byte[] raw,Instruction i,MethodDefinition m)
    {
        if(i.OpCode.Code!=Code.Switch||i.Operand is not Instruction[] targets||targets.Length>128||
           i.Offset<0||i.Offset>raw.Length-5||raw[i.Offset]!=0x45)return 0;
        int n=System.Buffers.Binary.BinaryPrimitives.ReadInt32LittleEndian(raw.AsSpan(i.Offset+1,4));
        if(n!=targets.Length||n<=0||n>(raw.Length-i.Offset-5)/4)return 0;
        int end=i.Offset+5+4*n;
        for(int j=0;j<n;j++)
        {
            int delta=System.Buffers.Binary.BinaryPrimitives.ReadInt32LittleEndian(raw.AsSpan(i.Offset+5+4*j,4));
            if((long)end+delta!=targets[j].Offset||!m.Body.Instructions.Contains(targets[j]))return 0;
        }
        return n;
    }
    private static object ReadPaletteGradientInputs(PE.PEReader pe,SRM.MetadataReader reader,List<(MethodDefinition Writer,Instruction Call,MethodDefinition Endpoint)> sites)
    {
        var fields=new List<FieldDefinition>();
        var writers=sites.Select(x=>x.Writer).Distinct().ToArray();
        var endpoints=sites.Select(x=>x.Endpoint).Distinct().ToArray();
        var inputs=sites.Select(x=>{
            var raw=SRM.PEReaderExtensions.GetMethodBody(pe,x.Writer.RVA).GetILBytes()!;
            return new {writer=Array.IndexOf(writers,x.Writer)+1,endpoint=Array.IndexOf(endpoints,x.Endpoint)+1,
                arguments=x.Endpoint.Parameters.Select((p,j)=>ReadGradientOperand(pe,reader,x.Writer,x.Call,x.Endpoint.Parameters.Count-1-j,p.ParameterType,raw,fields)).ToArray()};
        }).ToArray();
        var bodies=endpoints.Select((m,j)=>{
            int body=ReadBoundedBody(pe,reader,m).Outcome;
            var evals=new List<object>();var switches=new List<object>();
            if(body==2)
            {
                var raw=SRM.PEReaderExtensions.GetMethodBody(pe,m.RVA).GetILBytes()!;
                foreach(var i in m.Body.Instructions)
                {
                    if(i.OpCode.Code==Code.Switch)
                    {
                        int n=ExactSwitchTargets(raw,i,m);
                        var p=ArgumentProducers.DirectInput(m,i,0);
                        int a=p is null?-1:ArgumentProducers.PhysicalArgument(m,p);
                        int argument=p is not null&&a>=0&&ScalarRaw(raw,p,1,a)?a+1:0;
                        switches.Add(new {targets=i.Operand is Instruction[] ts?ts.Length:0,verified=n,argument});
                    }
                    if(i.OpCode.Code is not (Code.Call or Code.Callvirt)||i.Operand is not MethodReference mr||
                       ColorApiRole(mr)!=15||RawReferenceKind(reader,mr,false)==0||!BodyOperandBytes(raw,i,mr))continue;
                    evals.Add(new {receiver=ReadGradientOperand(pe,reader,m,i,1,mr.DeclaringType,raw,fields),
                        time=ReadGradientOperand(pe,reader,m,i,0,mr.Parameters[0].ParameterType,raw,fields)});
                    Need(evals.Count<=128);
                }
            }
            return new {id=j+1,body,cfg_preflight=ArgumentProducers.ConstructorCfgPreflight(m),switches=switches.ToArray(),evaluations=evals.ToArray()};
        }).ToArray();
        return new {inputs,endpoints=bodies,fields=fields.Select((f,j)=>new {id=j+1,descriptor=FieldDescriptor(pe,reader,f)}).ToArray()};
    }
    // Structural type matching for bounded vector arrays, separate from the
    // historical TypeKey scalar admission. Never relax generic/byref types.
    private static bool GradientVectorMatch(TypeReference a,TypeReference b)
    {
        return a is ArrayType x&&b is ArrayType y&&x.IsVector&&y.IsVector&&
            x.Rank==1&&y.Rank==1&&x.ElementType.FullName=="UnityEngine.Gradient"&&
            InputTypeMatch(x.ElementType,y.ElementType)==2;
    }
    private static int GradientTypeShape(TypeReference t)
    {
        if(t is ArrayType a)return a.IsVector?1:2;
        if(t is ByReferenceType)return 3;
        if(t is GenericInstanceType)return 4;
        if(t is PointerType)return 5;
        if(t is TypeSpecification)return 6;
        return 0;
    }
    private static int GradientElementRole(TypeReference t)
    {
        var e=t is TypeSpecification s?s.ElementType:t;
        return e.FullName=="UnityEngine.Gradient"&&e.Scope is AssemblyNameReference a&&EngineAssemblies.Contains(a.Name)?1:
            e.MetadataType==MetadataType.Single?2:e.MetadataType==MetadataType.Int32?3:0;
    }
    private static object ReadGradientArrayAccess(MethodDefinition m,Instruction? p,TypeReference expected,byte[] raw)
    {
        int opcode=0,argument=0,indexKind=0,indexClass=0,shape=0,element=0,match=0;
        if(p is not null)
        {
            opcode=p.OpCode.Code switch {Code.Ldelem_Ref=>1,Code.Ldelem_Any=>2,Code.Ldind_Ref=>3,Code.Castclass=>4,
                Code.Unbox_Any=>5,Code.Ldfld=>6,Code.Ldarg or Code.Ldarg_S or Code.Ldarg_0 or Code.Ldarg_1 or Code.Ldarg_2 or Code.Ldarg_3=>7,_=>8};
            if(p.OpCode.Code==Code.Ldelem_Ref&&ScalarRaw(raw,p,0,0))
            {
                var a=ArgumentProducers.DirectInput(m,p,1);
                var i=ArgumentProducers.DirectInput(m,p,0);
                int slot=ArgumentProducers.PhysicalArgument(m,a);
                if(a is not null&&slot>=0&&ScalarRaw(raw,a,1,slot))
                {
                    argument=slot+1;
                    var t=slot==0&&m.HasThis?m.DeclaringType:m.Parameters[slot-(m.HasThis?1:0)].ParameterType;
                    shape=GradientTypeShape(t);element=GradientElementRole(t);
                    if(t is ArrayType ar&&ar.IsVector&&InputTypeMatch(expected,ar.ElementType)==2)match=2;
                }
                if(i is not null)
                {
                    int k=ArgumentProducers.PhysicalArgument(m,i);
                    if(k>=0&&ScalarRaw(raw,i,1,k)){indexKind=2;indexClass=k+1;}
                    else if(i.OpCode.Code is Code.Ldc_I4 or Code.Ldc_I4_S or Code.Ldc_I4_M1 or Code.Ldc_I4_0 or Code.Ldc_I4_1 or Code.Ldc_I4_2 or Code.Ldc_I4_3 or Code.Ldc_I4_4 or Code.Ldc_I4_5 or Code.Ldc_I4_6 or Code.Ldc_I4_7 or Code.Ldc_I4_8)
                    {
                        int n=ScalarInteger(i);
                        if(ScalarRaw(raw,i,3,n)){indexKind=1;indexClass=n==0?1:n==1?2:n==2?3:n<0?4:5;}
                    }
                }
            }
        }
        return new {opcode,argument,index_kind=indexKind,index_class=indexClass,array_shape=shape,element_role=element,element_match=match};
    }
    private static object ReadPaletteGradientArrays(PE.PEReader pe,SRM.MetadataReader reader,List<(MethodDefinition Writer,Instruction Call,MethodDefinition Endpoint)> sites)
    {
        var endpoints=sites.Select(x=>x.Endpoint).Distinct().ToArray();
        var timeFields=new List<FieldDefinition>();var inputFields=new List<FieldDefinition>();
        int Id(List<FieldDefinition> list,FieldDefinition f)
        {
            int i=list.FindIndex(x=>ReferenceEquals(x,f));
            if(i<0){list.Add(f);Need(list.Count<=64);i=list.Count-1;}
            return i+1;
        }
        var inputs=sites.Select(x=>{
            var raw=SRM.PEReaderExtensions.GetMethodBody(pe,x.Writer.RVA).GetILBytes()!;
            var expected=x.Endpoint.Parameters[0].ParameterType;
            var p=ArgumentProducers.DirectInput(x.Writer,x.Call,x.Endpoint.Parameters.Count-1);
            int field=0,shape=0,role=0,vectorMatch=0,ownerSerializable=0,rootShape=0;
            if(p is not null&&p.OpCode.Code==Code.Ldfld&&p.Operand is FieldDefinition f&&
                RawReferenceKind(reader,f,true)==2&&BodyOperandBytes(raw,p,f))
            {
                field=Id(inputFields,f);shape=GradientTypeShape(f.FieldType);role=GradientElementRole(f.FieldType);
                vectorMatch=GradientVectorMatch(expected,f.FieldType)?2:0;
                ownerSerializable=f.DeclaringType.IsSerializable?1:0;
                var recv=ArgumentProducers.DirectInput(x.Writer,p,0);
                if(recv is not null&&recv.OpCode.Code==Code.Ldfld&&recv.Operand is FieldDefinition rf&&
                    RawReferenceKind(reader,rf,true)==2&&BodyOperandBytes(raw,recv,rf))rootShape=SerializedShape(rf);
            }
            return new {field,shape,element_role=role,vector_match=vectorMatch,owner_serializable=ownerSerializable,receiver_field_shape=rootShape,
                expected_shape=GradientTypeShape(expected),expected_element_role=GradientElementRole(expected)};
        }).ToArray();
        var evals=endpoints.Select((m,j)=>{
            var raw=SRM.PEReaderExtensions.GetMethodBody(pe,m.RVA).GetILBytes()!;
            var list=new List<object>();
            foreach(var i in m.Body.Instructions)
            {
                if(i.OpCode.Code is not (Code.Call or Code.Callvirt)||i.Operand is not MethodReference mr||
                   ColorApiRole(mr)!=15||RawReferenceKind(reader,mr,false)==0||!BodyOperandBytes(raw,i,mr))continue;
                var p=ArgumentProducers.DirectInput(m,i,1);
                var q=ArgumentProducers.DirectInput(m,i,0);
                int time=0;
                if(q is not null&&q.OpCode.Code==Code.Ldfld&&q.Operand is FieldDefinition f&&
                    RawReferenceKind(reader,f,true)==2&&BodyOperandBytes(raw,q,f)&&InputTypeMatch(mr.Parameters[0].ParameterType,f.FieldType)==2)
                    time=Id(timeFields,f);
                list.Add(new {access=ReadGradientArrayAccess(m,p,mr.DeclaringType,raw),time});
                Need(list.Count<=128);
            }
            return new {id=j+1,evaluations=list.ToArray()};
        }).ToArray();
        return new {inputs,endpoints=evals,time_fields=timeFields.Select((f,j)=>{
            var stores=new List<object>();
            foreach(var m in f.DeclaringType.Methods)
            {
                if(ReadBoundedBody(pe,reader,m).Outcome!=2)continue;
                var raw=SRM.PEReaderExtensions.GetMethodBody(pe,m.RVA).GetILBytes()!;
                foreach(var i in m.Body.Instructions)
                {
                    if(i.OpCode.Code!=Code.Stfld||!ReferenceEquals(i.Operand,f)||!BodyOperandBytes(raw,i,f))continue;
                    var p=ArgumentProducers.DirectInput(m,i,0);int budget=64;
                    stores.Add(new {lifecycle=LifecycleRole(m),expression=TracePaletteExpression(pe,reader,m,p,f.FieldType,raw,1,new HashSet<Instruction>(),ref budget).Snapshot()});Need(stores.Count<=128);
                }
            }
            return new {id=j+1,stores=stores.ToArray()};
        }).ToArray()};
    }
    // Reverse exact local serialized field shapes; no assumption of asset
    // occurrence, array length, deserialization, or runtime identity.
    private static object ReadGradientSchemaRoots(SRM.MetadataReader reader,TypeDefinition leaf)
    {
        var all=leaf.Module.GetTypes().ToArray();Need(all.Length<=65536);
        int excluded=0,depthLimited=0,cycles=0;
        var roots=new List<object>();
        var rootTypes=new List<TypeDefinition>();
        var rootFields=new List<FieldDefinition>();
        int Id<T>(List<T> list,T item) where T:class
        {
            int n=list.FindIndex(x=>ReferenceEquals(x,item));
            if(n<0){list.Add(item);Need(list.Count<=256);n=list.Count-1;}
            return n+1;
        }
        void Walk(TypeDefinition current,List<FieldDefinition> path,List<int> shapes,HashSet<TypeDefinition> active)
        {
            if(path.Count>=4){depthLimited++;return;}
            foreach(var t in all)
            foreach(var f in t.Fields)
            {
                TypeReference ty=f.FieldType;
                int shape=0;
                if(ReferenceEquals(ty,current))shape=1;
                else if(ty is ArrayType ar&&ar.IsVector&&ReferenceEquals(ar.ElementType,current))shape=2;
                if(shape==0)continue;
                if(RawReferenceKind(reader,f,true)!=2||SerializedShape(f) is not (2 or 3)){excluded++;continue;}
                if(!active.Add(t)){cycles++;continue;}
                path.Add(f);shapes.Add(shape);
                int role=OwnerBaseRole(reader,t);
                if(role is 1 or 2)
                {
                    roots.Add(new {root_type=Id(rootTypes,t),root_field=Id(rootFields,f),owner_base=role,
                        depth=path.Count,shapes=shapes.AsEnumerable().Reverse().ToArray(),
                        serialization=path.AsEnumerable().Reverse().Select(SerializedShape).ToArray()});
                    Need(roots.Count<=256);
                }
                else if(t.IsSerializable&&role==4)Walk(t,path,shapes,active);
                else excluded++;
                path.RemoveAt(path.Count-1);shapes.RemoveAt(shapes.Count-1);active.Remove(t);
            }
        }
        if(leaf.IsSerializable&&OwnerBaseRole(reader,leaf)==4)Walk(leaf,new List<FieldDefinition>(),new List<int>(),new HashSet<TypeDefinition>{leaf});
        return new {owner_base=OwnerBaseRole(reader,leaf),serializable=leaf.IsSerializable,root_types=rootTypes.Count,
            root_fields=rootFields.Count,excluded,depth_limited=depthLimited,cycles,paths=roots.ToArray()};
    }
    private static object ReadGradientOwnerReceiver(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition m,Instruction fieldLoad,FieldDefinition f,byte[] raw,List<FieldDefinition> sources)
    {
        object Origin(Instruction? p)
        {
            int kind=p is null?0:ArgumentProducers.ProducerCategory(p);
            int arrayElement=0,sourceField=0,sourceShape=0,sourceMatch=0,sourceOwner=0;
            TargetPath? path=null;
            if(p is not null)
            {
                if(p.OpCode.Code is Code.Ldfld or Code.Ldsfld)
                    path=ReadTargetPath(reader,m,p,f.DeclaringType,raw);
                if(p.OpCode.Code==Code.Ldelem_Ref&&ScalarRaw(raw,p,0,0))
                {
                    arrayElement=1;
                    var ar=ArgumentProducers.DirectInput(m,p,1);
                    if(ar is not null&&(ar.OpCode.Code is Code.Ldfld or Code.Ldsfld)&&ar.Operand is FieldDefinition rf&&
                       RawReferenceKind(reader,rf,true)==2&&BodyOperandBytes(raw,ar,rf))
                    {
                        int n=sources.FindIndex(x=>ReferenceEquals(x,rf));
                        if(n<0){sources.Add(rf);Need(sources.Count<=64);n=sources.Count-1;}
                        sourceField=n+1;sourceShape=SerializedShape(rf);sourceOwner=OwnerBaseRole(reader,rf.DeclaringType);
                        if(rf.FieldType is ArrayType aty&&aty.IsVector&&InputTypeMatch(f.DeclaringType,aty.ElementType)==2)sourceMatch=2;
                    }
                }
            }
            return new {kind,array_element=arrayElement,source_field=sourceField,source_shape=sourceShape,source_match=sourceMatch,source_owner=sourceOwner,path=path?.Snapshot()};
        }
        var recv=ArgumentProducers.DirectInput(m,fieldLoad,0);
        int local=recv is null?-1:ArgumentProducers.InputLocalIndex(recv,false);
        int outcome=0,storeCount=0,entry=0,localMatch=0;
        var stores=new List<object>();
        if(recv is not null&&local>=0&&local<m.Body.Variables.Count&&ScalarRaw(raw,recv,4,local))
        {
            localMatch=InputTypeMatch(f.DeclaringType,m.Body.Variables[local].VariableType);
            var (cfg,ss)=ArgumentProducers.InputLocalStores(m,recv);
            outcome=cfg.Outcome;storeCount=cfg.Stores;entry=cfg.Entry?1:0;
            foreach(var st in ss)
            {
                var (flow,origins)=ArgumentProducers.InputStackOrigins(m,st);
                var list=new List<object>();
                if(flow.Outcome is 2 or 3)foreach(var p in origins){list.Add(Origin(p));Need(list.Count<=128);}
                stores.Add(new {outcome=flow.Outcome,states=flow.States,categories=flow.Categories,origins=list.ToArray()});Need(stores.Count<=128);
            }
        }
        return new {direct=Origin(recv),local_match=localMatch,local_outcome=outcome,local_stores=storeCount,local_entry=entry,stores=stores.ToArray()};
    }
    private static object ReadPaletteGradientOwners(PE.PEReader pe,SRM.MetadataReader reader,List<(MethodDefinition Writer,Instruction Call,MethodDefinition Endpoint)> sites)
    {
        var owners=new List<TypeDefinition>();var inputFields=new List<FieldDefinition>();var sources=new List<FieldDefinition>();
        int Id<T>(List<T> list,T item) where T:class
        {
            int n=list.FindIndex(x=>ReferenceEquals(x,item));
            if(n<0){list.Add(item);Need(list.Count<=64);n=list.Count-1;}
            return n+1;
        }
        var inputs=new List<object>();
        foreach(var x in sites)
        {
            var raw=SRM.PEReaderExtensions.GetMethodBody(pe,x.Writer.RVA).GetILBytes()!;
            var p=ArgumentProducers.DirectInput(x.Writer,x.Call,x.Endpoint.Parameters.Count-1);
            if(p is null||p.OpCode.Code!=Code.Ldfld||p.Operand is not FieldDefinition f||
               RawReferenceKind(reader,f,true)!=2||!BodyOperandBytes(raw,p,f)||!GradientVectorMatch(x.Endpoint.Parameters[0].ParameterType,f.FieldType))continue;
            var sel=ArgumentProducers.DirectInput(x.Writer,x.Call,x.Endpoint.Parameters.Count-2);
            int sameSelector=0,selectorShape=0;
            if(sel is not null&&sel.OpCode.Code==Code.Ldfld&&sel.Operand is FieldDefinition sf&&
               RawReferenceKind(reader,sf,true)==2&&BodyOperandBytes(raw,sel,sf)&&InputTypeMatch(x.Endpoint.Parameters[1].ParameterType,sf.FieldType)==2)
            {sameSelector=ReferenceEquals(sf.DeclaringType,f.DeclaringType)?1:0;selectorShape=SerializedShape(sf);}
            inputs.Add(new {field=Id(inputFields,f),owner=Id(owners,f.DeclaringType),same_selector_owner=sameSelector,
                selector_shape=selectorShape,receiver=ReadGradientOwnerReceiver(pe,reader,x.Writer,p,f,raw,sources)});
        }
        return new {inputs=inputs.ToArray(),owners=owners.Select((t,j)=>new {id=j+1,schema=ReadGradientSchemaRoots(reader,t)}).ToArray(),
            source_fields=sources.Select((f,j)=>new {id=j+1,descriptor=FieldDescriptor(pe,reader,f)}).ToArray()};
    }
    private sealed class PaletteExpression
    {
        internal int Kind,Type,Match,Operator,Api,ColorRole,CallKind,RawKind,Parameters,Instance,OwnerRole;
        internal bool Complete;
        internal int ColorOperation;
        internal TargetPath? Field;
        internal List<PaletteExpression> Inputs=new();
        internal object Snapshot()=>new {kind=Kind,type=Type,match=Match,op=Operator,api=Api,color_role=ColorRole,
            call_kind=CallKind,raw_kind=RawKind,parameters=Parameters,instance=Instance,owner_role=OwnerRole,
            complete=Complete,field=Field?.Snapshot(),inputs=Inputs.Select(x=>x.Snapshot()).ToArray()};
    }
    private static PaletteExpression TracePaletteExpression(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition m,
        Instruction? i,TypeReference expected,byte[] raw,int depth,HashSet<Instruction> active,ref int budget)
    {
        var a=new PaletteExpression{Type=FactoryType(m,expected)};
        if(i is null||depth>8||budget<=0||!active.Add(i))return a;
        budget--;
        try
        {
            PaletteExpression Child(int slot,TypeReference ty,ref int left)
            {
                var q=ArgumentProducers.DirectInput(m,i,slot);
                if(q is not null&&q.Offset>=i.Offset)q=null;
                return TracePaletteExpression(pe,reader,m,q,ty,raw,depth+1,active,ref left);
            }
            int op=i.OpCode.Code switch{Code.Add=>1,Code.Sub=>2,Code.Mul=>3,Code.Div=>4,Code.Rem=>5,Code.Neg=>6,_=>0};
            if(op!=0)
            {
                a.Kind=5;a.Operator=op;
                if(expected.MetadataType!=MetadataType.Single||!ScalarRaw(raw,i,0,0))return a;
                int n=op==6?1:2;
                for(int j=n-1;j>=0;j--)a.Inputs.Add(Child(j,expected,ref budget));
                a.Complete=a.Inputs.All(x=>x.Complete);a.Match=a.Complete?2:0;return a;
            }
            if(i.OpCode.Code is Code.Call or Code.Callvirt)
            {
                a.Kind=4;
                if(i.Operand is not MethodReference mr||mr.Parameters.Count>8||mr.HasGenericParameters||
                    RawReferenceKind(reader,mr,false)==0||!BodyOperandBytes(raw,i,mr))return a;
                a.Match=InputTypeMatch(expected,mr.ReturnType);
                a.CallKind=i.OpCode.Code==Code.Call?1:2;a.RawKind=RawReferenceKind(reader,mr,false);
                a.Api=FactoryApi(mr);a.ColorRole=ColorApiRole(mr);a.OwnerRole=InputRole(m,mr);a.ColorOperation=PaletteColorOperation(mr);
                a.Parameters=mr.Parameters.Count;a.Instance=mr.HasThis?1:0;
                if(mr.HasThis)a.Inputs.Add(Child(mr.Parameters.Count,mr.DeclaringType,ref budget));
                for(int j=0;j<mr.Parameters.Count;j++)a.Inputs.Add(Child(mr.Parameters.Count-1-j,mr.Parameters[j].ParameterType,ref budget));
                a.Complete=a.Match==2&&a.Inputs.All(x=>x.Complete);return a;
            }
            if(i.OpCode.Code is Code.Ldfld or Code.Ldsfld)
            {
                a.Kind=3;a.Field=ReadTargetPath(reader,m,i,expected,raw);
                a.Complete=a.Field.Outcome==2;a.Match=a.Complete?2:0;return a;
            }
            int arg=ArgumentProducers.PhysicalArgument(m,i);
            if(arg>=0&&ScalarRaw(raw,i,1,arg))
            {
                a.Kind=2;var ty=arg==0&&m.HasThis?m.DeclaringType:m.Parameters[arg-(m.HasThis?1:0)].ParameterType;
                a.Match=InputTypeMatch(expected,ty);a.Complete=a.Match==2;return a;
            }
            if(i.OpCode.Code==Code.Ldc_R4&&i.Operand is float f&&ScalarRaw(raw,i,2,BitConverter.SingleToInt32Bits(f)))
            {
                a.Kind=1;a.Match=InputTypeMatch(expected,m.Module.TypeSystem.Single);
                a.Complete=a.Match==2;return a;
            }
            return a;
        }
        finally {active.Remove(i);}
    }
    private sealed class PaletteGetter
    {
        internal int Admission,Token,Owner,CallKind,Receiver,Body,Returns,Branches,ExactBranches,Unresolved;
        internal List<TargetPath> Paths=new();
        internal List<PaletteExpression> Expressions=new();
        internal int[] OtherKinds=new int[10];
        internal object Snapshot()=>new {admission=Admission,call_kind=CallKind,receiver=Receiver,body=Body,
            returns=Returns,branches=Branches,exact_branches=ExactBranches,unresolved=Unresolved,
            field_paths=Paths.Select(p=>p.Snapshot()).ToArray(),other_kinds=OtherKinds};
    }
    private static PaletteGetter ReadPaletteGetter(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition caller,
        Instruction? p,TypeReference expected,byte[] raw)
    {
        var a=new PaletteGetter();
        if(p is null||p.OpCode.Code is not (Code.Call or Code.Callvirt)||p.Operand is not MethodReference mr||
           RawReferenceKind(reader,mr,false)==0||!BodyOperandBytes(raw,p,mr)||
           !mr.HasThis||mr.Parameters.Count!=0||InputTypeMatch(expected,mr.ReturnType)!=2)return a;
        a.Admission=1;a.CallKind=p.OpCode.Code==Code.Call?1:2;
        var recv=ArgumentProducers.DirectInput(caller,p,0);
        a.Receiver=recv is null?0:caller.HasThis&&ArgumentProducers.PhysicalArgument(caller,recv)==0&&
            ScalarRaw(raw,recv,1,0)&&InputTypeMatch(mr.DeclaringType,caller.DeclaringType)==2?2:3;
        if(mr is not MethodDefinition d||!ReferenceEquals(d.Module,caller.Module)||
           RawReferenceKind(reader,d,false)!=2||d.IsStatic||d.HasGenericParameters)return a;
        a.Admission=2;a.Token=d.MetadataToken.ToInt32();a.Owner=d.DeclaringType.MetadataToken.ToInt32();
        a.Body=ReadBoundedBody(pe,reader,d).Outcome;
        if(a.Body!=2)return a;
        a.Admission=3;
        var body=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
        foreach(var i in d.Body.Instructions)
        {
            if(i.OpCode.FlowControl==FlowControl.Cond_Branch){a.Branches++;if(ExactBranch(body,i,d))a.ExactBranches++;}
            if(i.OpCode.Code!=Code.Ret)continue;
            a.Returns++;Need(a.Returns<=128);
            var q=ArgumentProducers.DirectInput(d,i,0);
            int budget=64;a.Expressions.Add(TracePaletteExpression(pe,reader,d,q,d.ReturnType,body,1,new HashSet<Instruction>(),ref budget));
            if(q is null){a.Unresolved++;continue;}
            if(q.OpCode.Code is Code.Ldfld or Code.Ldsfld)
            {
                var path=ReadTargetPath(reader,d,q,d.ReturnType,body);
                a.Paths.Add(path);if(path.Outcome!=2)a.Unresolved++;
            }
            else
            {
                int kind=ArgumentProducers.ProducerCategory(q);Need(kind>=0&&kind<10);
                a.OtherKinds[kind]++;a.Unresolved++;
            }
        }
        return a;
    }
    private sealed class PaletteInput
    {
        internal int Type,Kind,Match,Api,ColorApi,Instance,Parameters,Literal;
        internal FactoryInput? Receiver;
        internal PaletteGetter? Getter;
        internal List<FactoryInput> Inputs=new();
        internal int Slot,TargetToken;
        internal object Snapshot(int focus)=>new {slot=Slot,focus,type=Type,kind=Kind,match=Match,api=Api,
            color_api=ColorApi,instance=Instance,parameters=Parameters,literal=Literal,
            receiver=Receiver?.Snapshot(),inputs=Inputs.Select(x=>x.Snapshot()).ToArray()};
    }
    private static PaletteInput ReadPaletteInput(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition m,
        Instruction? p,TypeReference expected,byte[] raw)
    {
        var a=new PaletteInput{Type=FactoryType(m,expected)};
        if(p is null)return a;
        var f=ReadInitInput(pe,reader,m,p,expected,raw);a.Kind=f.Kind;a.Match=f.Typed;
        if(p.OpCode.Code==Code.Ldc_R4&&p.Operand is float v&&ScalarRaw(raw,p,2,BitConverter.SingleToInt32Bits(v)))
            a.Literal=v==0?(BitConverter.SingleToInt32Bits(v)==0?1:2):!float.IsFinite(v)?5:v>0?3:4;
        if(p.OpCode.Code is not (Code.Call or Code.Callvirt)||p.Operand is not MethodReference call||
           call.Parameters.Count>32||RawReferenceKind(reader,call,false)==0||!BodyOperandBytes(raw,p,call)||
           InputTypeMatch(expected,call.ReturnType)!=2)return a;
        a.Api=FactoryApi(call);a.ColorApi=ColorApiRole(call);a.Instance=call.HasThis?2:1;
        a.Parameters=call.Parameters.Count;
        if(call.HasThis)a.Receiver=DescribeFactoryInput(pe,reader,m,ArgumentProducers.DirectInput(m,p,call.Parameters.Count),call.DeclaringType,raw);
        for(int j=0;j<call.Parameters.Count;j++)
            a.Inputs.Add(DescribeFactoryInput(pe,reader,m,ArgumentProducers.DirectInput(m,p,call.Parameters.Count-1-j),call.Parameters[j].ParameterType,raw));
        return a;
    }
    private static List<PaletteInput> ReadPalette(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition caller,
        Instruction site,MethodDefinition ctor,FieldDefinition[] targets,byte[] raw,bool traceGetters=false)
    {
        var slots=new Dictionary<int,int>();
        if(ReadConstructorMapping(pe,reader,ctor,targets).Admission==2)
        {
            var b=SRM.PEReaderExtensions.GetMethodBody(pe,ctor.RVA).GetILBytes()!;
            foreach(var i in ctor.Body.Instructions)
            {
                if(i.OpCode.Code!=Code.Stfld||i.Operand is not FieldDefinition f||!targets.Contains(f))continue;
                var p=ArgumentProducers.DirectInput(ctor,i,0);
                if(p is null)continue;
                int j=ArgumentProducers.PhysicalArgument(ctor,p);
                if(j>0&&j<=ctor.Parameters.Count&&ScalarRaw(b,p,1,j)&&BodyOperandBytes(b,i,f))
                    slots.Add(j-1,f.MetadataToken.ToInt32());
            }
        }
        var result=new List<PaletteInput>();
        for(int j=0;j<ctor.Parameters.Count;j++)
        {
            var a=ReadPaletteInput(pe,reader,caller,ArgumentProducers.DirectInput(caller,site,ctor.Parameters.Count-1-j),ctor.Parameters[j].ParameterType,raw);
            if(traceGetters)a.Getter=ReadPaletteGetter(pe,reader,caller,ArgumentProducers.DirectInput(caller,site,ctor.Parameters.Count-1-j),ctor.Parameters[j].ParameterType,raw);
            a.Slot=j;if(slots.TryGetValue(j,out int token))a.TargetToken=token;result.Add(a);
        }
        return result;
    }
    // Bounded exact local return-call traversal for the alternate palette.
    // Separate from the already admitted black constructor. No private names,
    // tokens or color values in published evidence. Never execute original IL.
    private sealed class DynamicNode
    {
        internal int Admission,Depth,Parameters,Receiver,Body,Returns,Branches,VerifiedBranches,Unresolved,Nulls;
        internal List<FactoryInput> Inputs=new();
        internal List<FactoryReturn> Origins=new();
        internal List<DynamicNode> Children=new();
        internal List<List<PaletteInput>> Palettes=new();
        internal List<ConstructorMapping> Mappings=new();
        internal object Snapshot(Func<int,int> focus)=>new {admission=Admission,depth=Depth,parameters=Parameters,
            receiver=Receiver,body=Body,returns=Returns,branches=Branches,verified_branches=VerifiedBranches,
            unresolved=Unresolved,nulls=Nulls,inputs=Inputs.Select(x=>x.Snapshot()).ToArray(),
            origins=Origins.Select(x=>x.Snapshot()).ToArray(),
            constructors=Palettes.Select((p,j)=>new {mapping=Mappings[j].Snapshot(),slots=p.Select(x=>x.Snapshot(focus(x.TargetToken))).ToArray()}).ToArray(),
            children=Children.Select(x=>x.Snapshot(focus)).ToArray()};
    }
    private static DynamicNode ReadDynamic(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition caller,
        Instruction call,FieldDefinition[] targets,byte[] raw,int depth,HashSet<int> active,ref int budget)
    {
        var a=new DynamicNode{Depth=depth};
        if(depth>4||budget<=0)return a;
        budget--;
        if(call.OpCode.Code is not (Code.Call or Code.Callvirt)||call.Operand is not MethodDefinition d||
           !ReferenceEquals(d.Module,caller.Module)||RawReferenceKind(reader,d,false)!=2||
           !BodyOperandBytes(raw,call,d)||d.Parameters.Count>32||InputTypeMatch(caller.ReturnType,d.ReturnType)!=2)return a;
        int id=d.MetadataToken.ToInt32();
        if(!active.Add(id))return a;
        try
        {
            a.Admission=1;a.Parameters=d.Parameters.Count;
            if(!d.HasThis)a.Receiver=1;
            else
            {
                var recv=ArgumentProducers.DirectInput(caller,call,d.Parameters.Count);
                a.Receiver=recv is null?0:caller.HasThis&&ArgumentProducers.PhysicalArgument(caller,recv)==0&&ScalarRaw(raw,recv,1,0)?2:3;
            }
            for(int j=0;j<d.Parameters.Count;j++)
                a.Inputs.Add(DescribeFactoryInput(pe,reader,caller,ArgumentProducers.DirectInput(caller,call,d.Parameters.Count-1-j),d.Parameters[j].ParameterType,raw));
            a.Body=ReadBoundedBody(pe,reader,d).Outcome;
            if(a.Body!=2)return a;
            a.Admission=2;
            var body=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
            foreach(var i in d.Body.Instructions)
            {
                if(i.OpCode.FlowControl==FlowControl.Cond_Branch)
                {a.Branches++;if(ExactBranch(body,i,d))a.VerifiedBranches++;}
                if(i.OpCode.Code!=Code.Ret)continue;
                a.Returns++;Need(a.Returns<=128);
                a.Origins.Add(ReadFactoryReturn(pe,reader,d,i,body));
                var p=ArgumentProducers.DirectInput(d,i,0);
                if(p is null){a.Unresolved++;continue;}
                var candidates=new List<Instruction>();
                int local=ArgumentProducers.InputLocalIndex(p,false);
                if(local>=0&&local<d.Body.Variables.Count&&ScalarRaw(body,p,4,local))
                {
                    var (cfg,stores)=ArgumentProducers.InputLocalStores(d,p);
                    if(cfg.Entry||stores.Length==0){a.Unresolved++;continue;}
                    foreach(var store in stores)
                    {
                        var (flow,origins)=ArgumentProducers.InputStackOrigins(d,store);
                        if(flow.Outcome is 2 or 3&&origins.Count>0)candidates.AddRange(origins);
                        else a.Unresolved++;
                    }
                }
                else candidates.Add(p);
                foreach(var q in candidates.Distinct())
                {
                    if(q.OpCode.Code==Code.Ldnull&&ScalarRaw(body,q,0,0)){a.Nulls++;continue;}
                    if(q.OpCode.Code==Code.Newobj&&q.Operand is MethodDefinition ctor&&
                        ReferenceEquals(ctor.Module,d.Module)&&RawReferenceKind(reader,ctor,false)==2&&
                        BodyOperandBytes(body,q,ctor)&&ctor.IsConstructor&&ctor.Parameters.Count<=32&&
                        InputTypeMatch(d.ReturnType,ctor.DeclaringType)==2)
                    {
                        a.Mappings.Add(ReadConstructorMapping(pe,reader,ctor,targets));
                        a.Palettes.Add(ReadPalette(pe,reader,d,q,ctor,targets,body,true));
                        Need(a.Palettes.Count<=128);continue;
                    }
                    if(q.OpCode.Code is Code.Call or Code.Callvirt)
                    {
                        if(depth>=4||budget<=0){a.Unresolved++;continue;}
                        var child=ReadDynamic(pe,reader,d,q,targets,body,depth+1,active,ref budget);
                        a.Children.Add(child);
                        if(child.Admission!=2)a.Unresolved++;
                        continue;
                    }
                    a.Unresolved++;
                }
            }
            return a;
        }
        finally {active.Remove(id);}
    }
    private sealed class HelperCensus
    {
        internal int Admission,Parameters,Receiver,Body,Returns,Branches,VerifiedBranches;
        internal List<InitInput> Inputs=new();
        internal List<FactoryReturn> Origins=new();
        internal List<object> Constructors=new();
        internal List<List<PaletteInput>> Palettes=new();
        internal List<DynamicNode> Dynamic=new();
        internal object Snapshot()=>new {admission=Admission,parameters=Parameters,receiver=Receiver,body=Body,
            returns=Returns,branches=Branches,verified_branches=VerifiedBranches,
            inputs=Inputs.Select(x=>x.Snapshot()).ToArray(),
            origins=Origins.OrderBy(x=>JsonSerializer.Serialize(x.Snapshot()),StringComparer.Ordinal).Select(x=>x.Snapshot()).ToArray(),
            constructors=Constructors.ToArray()};
    }
    private static bool ExactBranch(byte[] raw,Instruction i,MethodDefinition m)
    {
        if(i.Operand is not Instruction t||!m.Body.Instructions.Contains(t))return false;
        return ScalarRaw(raw,i,16,t.Offset);
    }
    private static HelperCensus ReadHelper(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition caller,
        Instruction call,FieldDefinition[] targets,byte[] raw)
    {
        var a=new HelperCensus();
        if(call.OpCode.Code is not (Code.Call or Code.Callvirt)||call.Operand is not MethodDefinition d||
           !ReferenceEquals(d.Module,caller.Module)||RawReferenceKind(reader,d,false)!=2||
           !BodyOperandBytes(raw,call,d)||d.Parameters.Count>32||InputTypeMatch(caller.ReturnType,d.ReturnType)!=2||
           ReferenceEquals(caller,d))return a;
        a.Admission=1;a.Parameters=d.Parameters.Count;
        if(!d.HasThis)a.Receiver=1;
        else
        {
            var recv=ArgumentProducers.DirectInput(caller,call,d.Parameters.Count);
            if(recv is not null)a.Receiver=caller.HasThis&&ArgumentProducers.PhysicalArgument(caller,recv)==0&&ScalarRaw(raw,recv,1,0)?2:3;
        }
        for(int j=0;j<d.Parameters.Count;j++)
            a.Inputs.Add(ReadInitInput(pe,reader,caller,ArgumentProducers.DirectInput(caller,call,d.Parameters.Count-1-j),d.Parameters[j].ParameterType,raw));
        a.Body=ReadBoundedBody(pe,reader,d).Outcome;
        if(a.Body!=2)return a;
        a.Admission=2;
        var body=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
        foreach(var i in d.Body.Instructions)
        {
            if(i.OpCode.FlowControl==FlowControl.Cond_Branch)
            {a.Branches++;if(ExactBranch(body,i,d))a.VerifiedBranches++;}
            if(i.OpCode.Code!=Code.Ret)continue;
            a.Returns++;Need(a.Returns<=128);
            a.Origins.Add(ReadFactoryReturn(pe,reader,d,i,body));
            var p=ArgumentProducers.DirectInput(d,i,0);
            if(p is null)continue;
            var candidates=new List<Instruction>();
            int local=ArgumentProducers.InputLocalIndex(p,false);
            if(local>=0&&local<d.Body.Variables.Count&&ScalarRaw(body,p,4,local))
            {
                var (cfg,stores)=ArgumentProducers.InputLocalStores(d,p);
                if(cfg.Entry)continue;
                foreach(var store in stores)
                {
                    var (flow,origins)=ArgumentProducers.InputStackOrigins(d,store);
                    if(flow.Outcome is 2 or 3)candidates.AddRange(origins);
                }
            }
            else candidates.Add(p);
            foreach(var q in candidates.Distinct())
            {
                if(q.OpCode.Code is Code.Call or Code.Callvirt)
                {
                    int budget=32;
                    a.Dynamic.Add(ReadDynamic(pe,reader,d,q,targets,body,1,new HashSet<int>{d.MetadataToken.ToInt32()},ref budget));
                }
                if(q.OpCode.Code!=Code.Newobj||q.Operand is not MethodDefinition ctor||
                   !ReferenceEquals(ctor.Module,d.Module)||RawReferenceKind(reader,ctor,false)!=2||
                   !BodyOperandBytes(body,q,ctor)||!ctor.IsConstructor||ctor.Parameters.Count>32||
                   InputTypeMatch(d.ReturnType,ctor.DeclaringType)!=2)continue;
                var inputs=ctor.Parameters.Select((x,j)=>ReadInitInput(pe,reader,d,ArgumentProducers.DirectInput(d,q,ctor.Parameters.Count-1-j),x.ParameterType,body).Snapshot()).ToArray();
                a.Constructors.Add(new {parameters=ctor.Parameters.Count,inputs,mapping=ReadConstructorMapping(pe,reader,ctor,targets).Snapshot()});
                a.Palettes.Add(ReadPalette(pe,reader,d,q,ctor,targets,body));
                Need(a.Constructors.Count<=128);
            }
        }
        return a;
    }
    private sealed class RootInitialization
    {
        internal int Stores,Admission,Producer,EndpointParameters,EndpointBody,ReturnSites,ReturnTyped,ReturnNewobj,ReturnOther,ReturnUnknown;
        internal List<InitInput> Inputs=new();
        internal List<FactoryInput> FactoryInputs=new();internal List<FactoryReturn> FactoryReturns=new();
        internal int TransformRole,FactoryBranches,FactoryVerifiedBranches;internal List<HelperCensus> Helpers=new();
        internal List<object> ReturnedConstructors=new();
        internal ConstructorMapping Mapping=new();
        internal object Snapshot()=>new {stores=Stores,admission=Admission,producer=Producer,endpoint_parameters=EndpointParameters,
            endpoint_body=EndpointBody,return_sites=ReturnSites,return_typed=ReturnTyped,return_newobj=ReturnNewobj,
            return_other=ReturnOther,return_unknown=ReturnUnknown,inputs=Inputs.Select(x=>x.Snapshot()).ToArray(),
            constructor_mapping=Mapping.Snapshot(),returned_constructors=ReturnedConstructors.ToArray()};
    }
    private static RootInitialization ReadRootInitialization(PE.PEReader pe,SRM.MetadataReader reader,FieldDefinition root,FieldDefinition[] targets)
    {
        var a=new RootInitialization();
        if(root.DeclaringType.Methods.Count>4096)return a;
        foreach(var caller in root.DeclaringType.Methods)
        {
            if(ReadBoundedBody(pe,reader,caller).Outcome!=2)continue;
            var raw=SRM.PEReaderExtensions.GetMethodBody(pe,caller.RVA).GetILBytes()!;
            foreach(var store in caller.Body.Instructions)
            {
                if(store.OpCode.Code!=Code.Stfld||!ReferenceEquals(store.Operand,root)||!BodyOperandBytes(raw,store,root))continue;
                a.Stores++;if(a.Stores!=1){a.Admission=0;return a;}
                var p=ArgumentProducers.DirectInput(caller,store,0);
                if(p is null||p.OpCode.Code is not (Code.Newobj or Code.Call or Code.Callvirt)||
                   p.Operand is not MethodDefinition d||!ReferenceEquals(d.Module,caller.Module)||
                   RawReferenceKind(reader,d,false)!=2||!BodyOperandBytes(raw,p,d)||d.Parameters.Count>32)continue;
                bool ctor=p.OpCode.Code==Code.Newobj;
                if(ctor?!d.IsConstructor||InputTypeMatch(root.FieldType,d.DeclaringType)!=2:
                        d.IsConstructor||InputTypeMatch(root.FieldType,d.ReturnType)!=2)continue;
                a.Admission=1;a.Producer=ctor?1:2;a.EndpointParameters=d.Parameters.Count;
                for(int n=0;n<d.Parameters.Count;n++)
                {
                    var arg=ArgumentProducers.DirectInput(caller,p,d.Parameters.Count-1-n);
                    a.Inputs.Add(ReadInitInput(pe,reader,caller,arg,d.Parameters[n].ParameterType,raw));
                    a.FactoryInputs.Add(DescribeFactoryInput(pe,reader,caller,arg,d.Parameters[n].ParameterType,raw));
                    if(n==0&&arg?.Operand is MethodReference tr&&RawReferenceKind(reader,tr,false)>0&&BodyOperandBytes(raw,arg,tr))a.TransformRole=TransformGetter(tr);
                }
                var body=ReadBoundedBody(pe,reader,d);a.EndpointBody=body.Outcome;
                if(body.Outcome!=2)continue;
                a.Admission=2;
                if(ctor){a.Mapping=ReadConstructorMapping(pe,reader,d,targets);continue;}
                var eraw=SRM.PEReaderExtensions.GetMethodBody(pe,d.RVA).GetILBytes()!;
                foreach(var branch in d.Body.Instructions.Where(x=>x.OpCode.FlowControl==FlowControl.Cond_Branch))
                {a.FactoryBranches++;if(ExactBranch(eraw,branch,d))a.FactoryVerifiedBranches++;}
                foreach(var ret in d.Body.Instructions.Where(x=>x.OpCode.Code==Code.Ret))
                {
                    a.ReturnSites++;Need(a.ReturnSites<=128);
                    a.FactoryReturns.Add(ReadFactoryReturn(pe,reader,d,ret,eraw));
                    var q=ArgumentProducers.DirectInput(d,ret,0);
                    if(q is null){a.ReturnUnknown++;continue;}
                    var typed=ReadInitInput(pe,reader,d,q,d.ReturnType,eraw);
                    if(typed.Typed==2)a.ReturnTyped++;
                    if(q.OpCode.Code==Code.Newobj&&q.Operand is MethodDefinition rc&&ReferenceEquals(rc.Module,d.Module)&&
                        RawReferenceKind(reader,rc,false)==2&&BodyOperandBytes(eraw,q,rc)&&rc.IsConstructor&&
                        rc.Parameters.Count<=32&&InputTypeMatch(d.ReturnType,rc.DeclaringType)==2)
                    {
                        a.ReturnNewobj++;
                        var inputs=rc.Parameters.Select((v,n)=>ReadInitInput(pe,reader,d,ArgumentProducers.DirectInput(d,q,rc.Parameters.Count-1-n),v.ParameterType,eraw).Snapshot()).ToArray();
                        a.ReturnedConstructors.Add(new {parameters=rc.Parameters.Count,inputs,mapping=ReadConstructorMapping(pe,reader,rc,targets).Snapshot()});
                    }
                    else {a.ReturnOther++;if(q.OpCode.Code is Code.Call or Code.Callvirt)a.Helpers.Add(ReadHelper(pe,reader,d,q,targets,eraw));}
                }
            }
        }
        return a;
    }
    private sealed class WeightSource
    {
        internal int Time,Field,Receiver,FieldSerialization,LocalStores;
        internal int TimeToken,FieldToken,CallerToken,OwnerToken;
        internal List<TargetPath> TargetPaths=new();
        internal int[] StoreOutcomes=new int[5],StoreTerminalKinds=new int[10],StoreTyped=new int[4],StoreRoles=new int[12];
        internal object Snapshot()=>new {time=Time,field=Field,receiver=Receiver,
            field_serialization=FieldSerialization,local_stores=LocalStores,
            store_outcomes=StoreOutcomes,store_terminal_kinds=StoreTerminalKinds,store_typed=StoreTyped,store_roles=StoreRoles};
    }
    // Fixed public API classification only, no engine dispatch or native identity.
    private static int TimeRole(MethodReference m)
    {
        if(m.DeclaringType.FullName!="UnityEngine.Time"||
           m.DeclaringType.Scope is not AssemblyNameReference a||!EngineAssemblies.Contains(a.Name)||
           m.HasThis||m.ExplicitThis||m.Parameters.Count!=0||m.ReturnType.MetadataType!=MetadataType.Single)return 0;
        return m.Name switch {"get_deltaTime"=>1,"get_unscaledDeltaTime"=>2,"get_fixedDeltaTime"=>3,
            "get_smoothDeltaTime"=>4,"get_time"=>5,"get_unscaledTime"=>6,"get_realtimeSinceStartup"=>7,_=>8};
    }
    // Eligibility shape only, not proof that original serialized data contains field.
    private static int SerializedShape(FieldDefinition f)
    {
        if(f.IsStatic||f.IsLiteral||f.IsInitOnly||f.IsNotSerialized)return 1;
        if(f.IsPublic)return 2;
        if(f.CustomAttributes.Any(a=>a.AttributeType.FullName=="UnityEngine.SerializeField"&&
            a.AttributeType.Scope is AssemblyNameReference scope&&EngineAssemblies.Contains(scope.Name)))return 3;
        return 4;
    }
    private static WeightSource ReadWeightSource(PE.PEReader pe,SRM.MetadataReader reader,MethodDefinition caller,Instruction origin,WeightTree tree)
    {
        var a=new WeightSource();
        if(origin.Operand is not MethodReference m||m.Parameters.Count!=3||m.Parameters[0].ParameterType.FullName!="UnityEngine.Color")return a;
        a.CallerToken=caller.MetadataToken.ToInt32();a.OwnerToken=caller.DeclaringType.MetadataToken.ToInt32();
        byte[] raw=SRM.PEReaderExtensions.GetMethodBody(pe,caller.RVA).GetILBytes()!;
        if(tree.Outcome==2&&tree.Nodes==3&&tree.RootKinds.SequenceEqual(new[]{6,5}))
        {
            var mul=ArgumentProducers.DirectInput(caller,origin,0);
            if(mul is not null)
            {
                var left=ArgumentProducers.DirectInput(caller,mul,1);
                var right=ArgumentProducers.DirectInput(caller,mul,0);
                if(left?.OpCode.Code==Code.Call&&left.Operand is MethodReference time&&RawReferenceKind(reader,time,false)>0&&BodyOperandBytes(raw,left,time))
                {
                    a.Time=TimeRole(time);if(a.Time>0)a.TimeToken=time.MetadataToken.ToInt32();
                }
                if(right is not null&&right.Operand is FieldReference f&&RawReferenceKind(reader,f,true)>0&&BodyOperandBytes(raw,right,f))
                {
                    a.Field=1;
                    if(f is FieldDefinition fd&&ReferenceEquals(fd.Module,caller.Module)&&ReferenceEquals(fd.DeclaringType,caller.DeclaringType)&&
                       RawReferenceKind(reader,fd,true)==2&&InputTypeMatch(m.Parameters[2].ParameterType,fd.FieldType)==2)
                    {
                        a.Field=2;a.FieldToken=fd.MetadataToken.ToInt32();a.FieldSerialization=SerializedShape(fd);
                        if(right.OpCode.Code==Code.Ldsfld&&fd.IsStatic)a.Receiver=1;
                        else if(right.OpCode.Code==Code.Ldfld&&!fd.IsStatic)
                        {
                            a.Receiver=2;
                            var recv=ArgumentProducers.DirectInput(caller,right,0);
                            if(caller.HasThis&&recv is not null&&ArgumentProducers.PhysicalArgument(caller,recv)==0&&ScalarRaw(raw,recv,1,0))a.Receiver=3;
                        }
                    }
                }
            }
        }
        var load=ArgumentProducers.DirectInput(caller,origin,1);
        if(load is null||ArgumentProducers.InputLocalIndex(load,false)<0)return a;
        var (q,stores)=ArgumentProducers.InputLocalStores(caller,load);
        a.LocalStores=q.Stores;
        foreach(var store in stores)
        {
            var (flow,terminals)=ArgumentProducers.InputStackOrigins(caller,store);
            Need(flow.Outcome>=0&&flow.Outcome<=4);
            a.StoreOutcomes[flow.Outcome]++;
            if(flow.Outcome is not (2 or 3)){Need(terminals.Count==0);continue;}
            Need(terminals.Count<=128);
            foreach(var p in terminals)
            {
                int k=ArgumentProducers.ProducerCategory(p);Need(k>=0&&k<10);
                a.StoreTerminalKinds[k]++;
                var v=InputMember(pe,reader,caller,p,raw);
                var type=v.Type;int role=v.Role;
                if(p.OpCode.Code==Code.Newobj&&p.Operand is MethodReference ctor&&RawReferenceKind(reader,ctor,false)>0&&BodyOperandBytes(raw,p,ctor))
                {type=ctor.DeclaringType;role=InputRole(caller,ctor);}
                a.StoreRoles[role]++;
                a.StoreTyped[InputTypeMatch(m.Parameters[1].ParameterType,type)]++;
                a.TargetPaths.Add(ReadTargetPath(reader,caller,p,m.Parameters[1].ParameterType,raw));
            }
        }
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
        internal WeightTree Weight=new();internal int Getter;internal WeightSource Sources=new();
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
        a.Weight=ReadWeightTree(pe,reader,caller,origin);a.Getter=GetterRole(pe,reader,caller,sink,origin);a.Sources=ReadWeightSource(pe,reader,caller,origin,a.Weight);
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
                Need(prev.Group==group&&JsonSerializer.Serialize(prev.Result.Snapshot())==JsonSerializer.Serialize(r.Snapshot())&&JsonSerializer.Serialize(prev.Result.Details.Select(x=>x.Snapshot()))==JsonSerializer.Serialize(r.Details.Select(x=>x.Snapshot()))&&prev.Result.Getter==r.Getter&&JsonSerializer.Serialize(prev.Result.Weight.Snapshot())==JsonSerializer.Serialize(r.Weight.Snapshot())&&JsonSerializer.Serialize(prev.Result.Sources.Snapshot())==JsonSerializer.Serialize(r.Sources.Snapshot())&&prev.Result.Sources.TimeToken==r.Sources.TimeToken&&prev.Result.Sources.FieldToken==r.Sources.FieldToken&&JsonSerializer.Serialize(prev.Result.Sources.TargetPaths.Select(x=>x.Snapshot()))==JsonSerializer.Serialize(r.Sources.TargetPaths.Select(x=>x.Snapshot())));
            else sites.Add(key,(group,r));
            Need(sites.Count<=4&&channels.Sum(x=>x.Sum())<=4);
        }
        internal object PaletteGradientOwnersSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            int Focus(int token)
            {
                if(token==0)return 0;
                var ids=rows.Where(x=>x.Result.Sources.TargetPaths.Any(y=>y.Outcome==2&&y.TerminalField==token)).Select(x=>Array.IndexOf(x.Result.Focus,1)).Distinct().ToArray();
                return ids.Length==1?ids[0]:0;
            }
            IEnumerable<DynamicNode> Walk(DynamicNode node)
            {
                yield return node;
                foreach(var child in node.Children)foreach(var n in Walk(child))yield return n;
            }
            var values=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).SelectMany(x=>x.Helpers).SelectMany(x=>x.Dynamic).SelectMany(Walk)
                .SelectMany(x=>x.Palettes).SelectMany(x=>x).ToArray();
            Need(values.Length<=128);
            // First-observed ordinal groups identify equality without disclosing raw tokens.
            var defs=new List<FieldDefinition>();
            int Id(FieldDefinition? f)
            {
                if(f is null)return 0;
                int n=defs.FindIndex(x=>ReferenceEquals(x,f));
                if(n<0){defs.Add(f);Need(defs.Count<=64);n=defs.Count-1;}
                return n+1;
            }
            var admitted=values.SelectMany(x=>x.Getter?.Expressions??new List<PaletteExpression>()).ToArray();
            Need(admitted.Length<=128);
            IEnumerable<PaletteExpression> Fields(PaletteExpression e)
            {
                if(e.Field is not null&&e.Field.Outcome==2)yield return e;
                foreach(var child in e.Inputs)foreach(var f in Fields(child))yield return f;
            }
            var result=values.Select(x=>new {slot=x.Slot,focus=Focus(x.TargetToken),type=x.Type,
                returns=x.Getter?.Expressions.Select(e=>new {color_operation=e.ColorOperation,
                    fields=Fields(e).Select(f=>new {type=f.Type,depth=f.Field!.Depth,
                        root=Id(f.Field.RootDef),terminal=Id(f.Field.TerminalDef)}).ToArray()}).ToArray()}).ToArray();
            Need(result.Length==values.Length);
            var providerRoots=new List<FieldDefinition>();var providerTargets=new List<FieldDefinition>();
            ReadPaletteOwnerBinding(pe,reader,defs,providerRoots,providerTargets);
            var gradientSites=new List<(MethodDefinition Writer,Instruction Call,MethodDefinition Endpoint)>();
            ReadPaletteColorEndpoints(pe,reader,providerRoots,providerTargets,gradientSites);
            return ReadPaletteGradientOwners(pe,reader,gradientSites);
        }
        internal object PaletteGradientArraysSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            int Focus(int token)
            {
                if(token==0)return 0;
                var ids=rows.Where(x=>x.Result.Sources.TargetPaths.Any(y=>y.Outcome==2&&y.TerminalField==token)).Select(x=>Array.IndexOf(x.Result.Focus,1)).Distinct().ToArray();
                return ids.Length==1?ids[0]:0;
            }
            IEnumerable<DynamicNode> Walk(DynamicNode node)
            {
                yield return node;
                foreach(var child in node.Children)foreach(var n in Walk(child))yield return n;
            }
            var values=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).SelectMany(x=>x.Helpers).SelectMany(x=>x.Dynamic).SelectMany(Walk)
                .SelectMany(x=>x.Palettes).SelectMany(x=>x).ToArray();
            Need(values.Length<=128);
            // First-observed ordinal groups identify equality without disclosing raw tokens.
            var defs=new List<FieldDefinition>();
            int Id(FieldDefinition? f)
            {
                if(f is null)return 0;
                int n=defs.FindIndex(x=>ReferenceEquals(x,f));
                if(n<0){defs.Add(f);Need(defs.Count<=64);n=defs.Count-1;}
                return n+1;
            }
            var admitted=values.SelectMany(x=>x.Getter?.Expressions??new List<PaletteExpression>()).ToArray();
            Need(admitted.Length<=128);
            IEnumerable<PaletteExpression> Fields(PaletteExpression e)
            {
                if(e.Field is not null&&e.Field.Outcome==2)yield return e;
                foreach(var child in e.Inputs)foreach(var f in Fields(child))yield return f;
            }
            var result=values.Select(x=>new {slot=x.Slot,focus=Focus(x.TargetToken),type=x.Type,
                returns=x.Getter?.Expressions.Select(e=>new {color_operation=e.ColorOperation,
                    fields=Fields(e).Select(f=>new {type=f.Type,depth=f.Field!.Depth,
                        root=Id(f.Field.RootDef),terminal=Id(f.Field.TerminalDef)}).ToArray()}).ToArray()}).ToArray();
            Need(result.Length==values.Length);
            var providerRoots=new List<FieldDefinition>();var providerTargets=new List<FieldDefinition>();
            ReadPaletteOwnerBinding(pe,reader,defs,providerRoots,providerTargets);
            var gradientSites=new List<(MethodDefinition Writer,Instruction Call,MethodDefinition Endpoint)>();
            ReadPaletteColorEndpoints(pe,reader,providerRoots,providerTargets,gradientSites);
            return ReadPaletteGradientArrays(pe,reader,gradientSites);
        }
        internal object PaletteGradientInputsSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            int Focus(int token)
            {
                if(token==0)return 0;
                var ids=rows.Where(x=>x.Result.Sources.TargetPaths.Any(y=>y.Outcome==2&&y.TerminalField==token)).Select(x=>Array.IndexOf(x.Result.Focus,1)).Distinct().ToArray();
                return ids.Length==1?ids[0]:0;
            }
            IEnumerable<DynamicNode> Walk(DynamicNode node)
            {
                yield return node;
                foreach(var child in node.Children)foreach(var n in Walk(child))yield return n;
            }
            var values=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).SelectMany(x=>x.Helpers).SelectMany(x=>x.Dynamic).SelectMany(Walk)
                .SelectMany(x=>x.Palettes).SelectMany(x=>x).ToArray();
            Need(values.Length<=128);
            // First-observed ordinal groups identify equality without disclosing raw tokens.
            var defs=new List<FieldDefinition>();
            int Id(FieldDefinition? f)
            {
                if(f is null)return 0;
                int n=defs.FindIndex(x=>ReferenceEquals(x,f));
                if(n<0){defs.Add(f);Need(defs.Count<=64);n=defs.Count-1;}
                return n+1;
            }
            var admitted=values.SelectMany(x=>x.Getter?.Expressions??new List<PaletteExpression>()).ToArray();
            Need(admitted.Length<=128);
            IEnumerable<PaletteExpression> Fields(PaletteExpression e)
            {
                if(e.Field is not null&&e.Field.Outcome==2)yield return e;
                foreach(var child in e.Inputs)foreach(var f in Fields(child))yield return f;
            }
            var result=values.Select(x=>new {slot=x.Slot,focus=Focus(x.TargetToken),type=x.Type,
                returns=x.Getter?.Expressions.Select(e=>new {color_operation=e.ColorOperation,
                    fields=Fields(e).Select(f=>new {type=f.Type,depth=f.Field!.Depth,
                        root=Id(f.Field.RootDef),terminal=Id(f.Field.TerminalDef)}).ToArray()}).ToArray()}).ToArray();
            Need(result.Length==values.Length);
            var providerRoots=new List<FieldDefinition>();var providerTargets=new List<FieldDefinition>();
            ReadPaletteOwnerBinding(pe,reader,defs,providerRoots,providerTargets);
            var gradientSites=new List<(MethodDefinition Writer,Instruction Call,MethodDefinition Endpoint)>();
            ReadPaletteColorEndpoints(pe,reader,providerRoots,providerTargets,gradientSites);
            return ReadPaletteGradientInputs(pe,reader,gradientSites);
        }
        internal object PaletteColorEndpointsSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            int Focus(int token)
            {
                if(token==0)return 0;
                var ids=rows.Where(x=>x.Result.Sources.TargetPaths.Any(y=>y.Outcome==2&&y.TerminalField==token)).Select(x=>Array.IndexOf(x.Result.Focus,1)).Distinct().ToArray();
                return ids.Length==1?ids[0]:0;
            }
            IEnumerable<DynamicNode> Walk(DynamicNode node)
            {
                yield return node;
                foreach(var child in node.Children)foreach(var n in Walk(child))yield return n;
            }
            var values=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).SelectMany(x=>x.Helpers).SelectMany(x=>x.Dynamic).SelectMany(Walk)
                .SelectMany(x=>x.Palettes).SelectMany(x=>x).ToArray();
            Need(values.Length<=128);
            // First-observed ordinal groups identify equality without disclosing raw tokens.
            var defs=new List<FieldDefinition>();
            int Id(FieldDefinition? f)
            {
                if(f is null)return 0;
                int n=defs.FindIndex(x=>ReferenceEquals(x,f));
                if(n<0){defs.Add(f);Need(defs.Count<=64);n=defs.Count-1;}
                return n+1;
            }
            var admitted=values.SelectMany(x=>x.Getter?.Expressions??new List<PaletteExpression>()).ToArray();
            Need(admitted.Length<=128);
            IEnumerable<PaletteExpression> Fields(PaletteExpression e)
            {
                if(e.Field is not null&&e.Field.Outcome==2)yield return e;
                foreach(var child in e.Inputs)foreach(var f in Fields(child))yield return f;
            }
            var result=values.Select(x=>new {slot=x.Slot,focus=Focus(x.TargetToken),type=x.Type,
                returns=x.Getter?.Expressions.Select(e=>new {color_operation=e.ColorOperation,
                    fields=Fields(e).Select(f=>new {type=f.Type,depth=f.Field!.Depth,
                        root=Id(f.Field.RootDef),terminal=Id(f.Field.TerminalDef)}).ToArray()}).ToArray()}).ToArray();
            Need(result.Length==values.Length);
            var providerRoots=new List<FieldDefinition>();var providerTargets=new List<FieldDefinition>();
            ReadPaletteOwnerBinding(pe,reader,defs,providerRoots,providerTargets);
            return ReadPaletteColorEndpoints(pe,reader,providerRoots,providerTargets);
        }
        internal object PaletteColorWritesSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            int Focus(int token)
            {
                if(token==0)return 0;
                var ids=rows.Where(x=>x.Result.Sources.TargetPaths.Any(y=>y.Outcome==2&&y.TerminalField==token)).Select(x=>Array.IndexOf(x.Result.Focus,1)).Distinct().ToArray();
                return ids.Length==1?ids[0]:0;
            }
            IEnumerable<DynamicNode> Walk(DynamicNode node)
            {
                yield return node;
                foreach(var child in node.Children)foreach(var n in Walk(child))yield return n;
            }
            var values=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).SelectMany(x=>x.Helpers).SelectMany(x=>x.Dynamic).SelectMany(Walk)
                .SelectMany(x=>x.Palettes).SelectMany(x=>x).ToArray();
            Need(values.Length<=128);
            // First-observed ordinal groups identify equality without disclosing raw tokens.
            var defs=new List<FieldDefinition>();
            int Id(FieldDefinition? f)
            {
                if(f is null)return 0;
                int n=defs.FindIndex(x=>ReferenceEquals(x,f));
                if(n<0){defs.Add(f);Need(defs.Count<=64);n=defs.Count-1;}
                return n+1;
            }
            var admitted=values.SelectMany(x=>x.Getter?.Expressions??new List<PaletteExpression>()).ToArray();
            Need(admitted.Length<=128);
            IEnumerable<PaletteExpression> Fields(PaletteExpression e)
            {
                if(e.Field is not null&&e.Field.Outcome==2)yield return e;
                foreach(var child in e.Inputs)foreach(var f in Fields(child))yield return f;
            }
            var result=values.Select(x=>new {slot=x.Slot,focus=Focus(x.TargetToken),type=x.Type,
                returns=x.Getter?.Expressions.Select(e=>new {color_operation=e.ColorOperation,
                    fields=Fields(e).Select(f=>new {type=f.Type,depth=f.Field!.Depth,
                        root=Id(f.Field.RootDef),terminal=Id(f.Field.TerminalDef)}).ToArray()}).ToArray()}).ToArray();
            Need(result.Length==values.Length);
            var providerRoots=new List<FieldDefinition>();var providerTargets=new List<FieldDefinition>();
            ReadPaletteOwnerBinding(pe,reader,defs,providerRoots,providerTargets);
            return new {root_fields=providerRoots.Count,fields=providerTargets.Select((f,j)=>new {id=j+1,
                census=ReadPaletteColorWrites(pe,reader,f,providerRoots)}).ToArray()};
        }
        internal object PaletteProviderStoresSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            int Focus(int token)
            {
                if(token==0)return 0;
                var ids=rows.Where(x=>x.Result.Sources.TargetPaths.Any(y=>y.Outcome==2&&y.TerminalField==token)).Select(x=>Array.IndexOf(x.Result.Focus,1)).Distinct().ToArray();
                return ids.Length==1?ids[0]:0;
            }
            IEnumerable<DynamicNode> Walk(DynamicNode node)
            {
                yield return node;
                foreach(var child in node.Children)foreach(var n in Walk(child))yield return n;
            }
            var values=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).SelectMany(x=>x.Helpers).SelectMany(x=>x.Dynamic).SelectMany(Walk)
                .SelectMany(x=>x.Palettes).SelectMany(x=>x).ToArray();
            Need(values.Length<=128);
            // First-observed ordinal groups identify equality without disclosing raw tokens.
            var defs=new List<FieldDefinition>();
            int Id(FieldDefinition? f)
            {
                if(f is null)return 0;
                int n=defs.FindIndex(x=>ReferenceEquals(x,f));
                if(n<0){defs.Add(f);Need(defs.Count<=64);n=defs.Count-1;}
                return n+1;
            }
            var admitted=values.SelectMany(x=>x.Getter?.Expressions??new List<PaletteExpression>()).ToArray();
            Need(admitted.Length<=128);
            IEnumerable<PaletteExpression> Fields(PaletteExpression e)
            {
                if(e.Field is not null&&e.Field.Outcome==2)yield return e;
                foreach(var child in e.Inputs)foreach(var f in Fields(child))yield return f;
            }
            var result=values.Select(x=>new {slot=x.Slot,focus=Focus(x.TargetToken),type=x.Type,
                returns=x.Getter?.Expressions.Select(e=>new {color_operation=e.ColorOperation,
                    fields=Fields(e).Select(f=>new {type=f.Type,depth=f.Field!.Depth,
                        root=Id(f.Field.RootDef),terminal=Id(f.Field.TerminalDef)}).ToArray()}).ToArray()}).ToArray();
            Need(result.Length==values.Length);
            var providerRoots=new List<FieldDefinition>();var providerTargets=new List<FieldDefinition>();
            ReadPaletteOwnerBinding(pe,reader,defs,providerRoots,providerTargets);
            return new {target_fields=providerTargets.Count,roots=providerRoots.Select((f,j)=>new {id=j+1,
                census=ReadPaletteProviderStores(pe,reader,f,providerTargets.ToArray())}).ToArray()};
        }
        internal object PaletteOwnerBindingSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            int Focus(int token)
            {
                if(token==0)return 0;
                var ids=rows.Where(x=>x.Result.Sources.TargetPaths.Any(y=>y.Outcome==2&&y.TerminalField==token)).Select(x=>Array.IndexOf(x.Result.Focus,1)).Distinct().ToArray();
                return ids.Length==1?ids[0]:0;
            }
            IEnumerable<DynamicNode> Walk(DynamicNode node)
            {
                yield return node;
                foreach(var child in node.Children)foreach(var n in Walk(child))yield return n;
            }
            var values=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).SelectMany(x=>x.Helpers).SelectMany(x=>x.Dynamic).SelectMany(Walk)
                .SelectMany(x=>x.Palettes).SelectMany(x=>x).ToArray();
            Need(values.Length<=128);
            // First-observed ordinal groups identify equality without disclosing raw tokens.
            var defs=new List<FieldDefinition>();
            int Id(FieldDefinition? f)
            {
                if(f is null)return 0;
                int n=defs.FindIndex(x=>ReferenceEquals(x,f));
                if(n<0){defs.Add(f);Need(defs.Count<=64);n=defs.Count-1;}
                return n+1;
            }
            var admitted=values.SelectMany(x=>x.Getter?.Expressions??new List<PaletteExpression>()).ToArray();
            Need(admitted.Length<=128);
            IEnumerable<PaletteExpression> Fields(PaletteExpression e)
            {
                if(e.Field is not null&&e.Field.Outcome==2)yield return e;
                foreach(var child in e.Inputs)foreach(var f in Fields(child))yield return f;
            }
            var result=values.Select(x=>new {slot=x.Slot,focus=Focus(x.TargetToken),type=x.Type,
                returns=x.Getter?.Expressions.Select(e=>new {color_operation=e.ColorOperation,
                    fields=Fields(e).Select(f=>new {type=f.Type,depth=f.Field!.Depth,
                        root=Id(f.Field.RootDef),terminal=Id(f.Field.TerminalDef)}).ToArray()}).ToArray()}).ToArray();
            Need(result.Length==values.Length);
            return ReadPaletteOwnerBinding(pe,reader,defs);
        }
        internal object PaletteUpstreamSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            int Focus(int token)
            {
                if(token==0)return 0;
                var ids=rows.Where(x=>x.Result.Sources.TargetPaths.Any(y=>y.Outcome==2&&y.TerminalField==token)).Select(x=>Array.IndexOf(x.Result.Focus,1)).Distinct().ToArray();
                return ids.Length==1?ids[0]:0;
            }
            IEnumerable<DynamicNode> Walk(DynamicNode node)
            {
                yield return node;
                foreach(var child in node.Children)foreach(var n in Walk(child))yield return n;
            }
            var values=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).SelectMany(x=>x.Helpers).SelectMany(x=>x.Dynamic).SelectMany(Walk)
                .SelectMany(x=>x.Palettes).SelectMany(x=>x).ToArray();
            Need(values.Length<=128);
            // First-observed ordinal groups identify equality without disclosing raw tokens.
            var defs=new List<FieldDefinition>();
            int Id(FieldDefinition? f)
            {
                if(f is null)return 0;
                int n=defs.FindIndex(x=>ReferenceEquals(x,f));
                if(n<0){defs.Add(f);Need(defs.Count<=64);n=defs.Count-1;}
                return n+1;
            }
            var admitted=values.SelectMany(x=>x.Getter?.Expressions??new List<PaletteExpression>()).ToArray();
            Need(admitted.Length<=128);
            IEnumerable<PaletteExpression> Fields(PaletteExpression e)
            {
                if(e.Field is not null&&e.Field.Outcome==2)yield return e;
                foreach(var child in e.Inputs)foreach(var f in Fields(child))yield return f;
            }
            var result=values.Select(x=>new {slot=x.Slot,focus=Focus(x.TargetToken),type=x.Type,
                returns=x.Getter?.Expressions.Select(e=>new {color_operation=e.ColorOperation,
                    fields=Fields(e).Select(f=>new {type=f.Type,depth=f.Field!.Depth,
                        root=Id(f.Field.RootDef),terminal=Id(f.Field.TerminalDef)}).ToArray()}).ToArray()}).ToArray();
            Need(result.Length==values.Length);
            return ReadPaletteUpstreamInputs(pe,reader,defs);
        }
        internal object PaletteConstructionSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            int Focus(int token)
            {
                if(token==0)return 0;
                var ids=rows.Where(x=>x.Result.Sources.TargetPaths.Any(y=>y.Outcome==2&&y.TerminalField==token)).Select(x=>Array.IndexOf(x.Result.Focus,1)).Distinct().ToArray();
                return ids.Length==1?ids[0]:0;
            }
            IEnumerable<DynamicNode> Walk(DynamicNode node)
            {
                yield return node;
                foreach(var child in node.Children)foreach(var n in Walk(child))yield return n;
            }
            var values=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).SelectMany(x=>x.Helpers).SelectMany(x=>x.Dynamic).SelectMany(Walk)
                .SelectMany(x=>x.Palettes).SelectMany(x=>x).ToArray();
            Need(values.Length<=128);
            // First-observed ordinal groups identify equality without disclosing raw tokens.
            var defs=new List<FieldDefinition>();
            int Id(FieldDefinition? f)
            {
                if(f is null)return 0;
                int n=defs.FindIndex(x=>ReferenceEquals(x,f));
                if(n<0){defs.Add(f);Need(defs.Count<=64);n=defs.Count-1;}
                return n+1;
            }
            var admitted=values.SelectMany(x=>x.Getter?.Expressions??new List<PaletteExpression>()).ToArray();
            Need(admitted.Length<=128);
            IEnumerable<PaletteExpression> Fields(PaletteExpression e)
            {
                if(e.Field is not null&&e.Field.Outcome==2)yield return e;
                foreach(var child in e.Inputs)foreach(var f in Fields(child))yield return f;
            }
            var result=values.Select(x=>new {slot=x.Slot,focus=Focus(x.TargetToken),type=x.Type,
                returns=x.Getter?.Expressions.Select(e=>new {color_operation=e.ColorOperation,
                    fields=Fields(e).Select(f=>new {type=f.Type,depth=f.Field!.Depth,
                        root=Id(f.Field.RootDef),terminal=Id(f.Field.TerminalDef)}).ToArray()}).ToArray()}).ToArray();
            Need(result.Length==values.Length);
            return ReadPaletteConstruction(pe,reader,defs);
        }
        internal object PaletteFieldsSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            int Focus(int token)
            {
                if(token==0)return 0;
                var ids=rows.Where(x=>x.Result.Sources.TargetPaths.Any(y=>y.Outcome==2&&y.TerminalField==token)).Select(x=>Array.IndexOf(x.Result.Focus,1)).Distinct().ToArray();
                return ids.Length==1?ids[0]:0;
            }
            IEnumerable<DynamicNode> Walk(DynamicNode node)
            {
                yield return node;
                foreach(var child in node.Children)foreach(var n in Walk(child))yield return n;
            }
            var values=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).SelectMany(x=>x.Helpers).SelectMany(x=>x.Dynamic).SelectMany(Walk)
                .SelectMany(x=>x.Palettes).SelectMany(x=>x).ToArray();
            Need(values.Length<=128);
            // First-observed ordinal groups identify equality without disclosing raw tokens.
            var defs=new List<FieldDefinition>();
            int Id(FieldDefinition? f)
            {
                if(f is null)return 0;
                int n=defs.FindIndex(x=>ReferenceEquals(x,f));
                if(n<0){defs.Add(f);Need(defs.Count<=64);n=defs.Count-1;}
                return n+1;
            }
            var admitted=values.SelectMany(x=>x.Getter?.Expressions??new List<PaletteExpression>()).ToArray();
            Need(admitted.Length<=128);
            IEnumerable<PaletteExpression> Fields(PaletteExpression e)
            {
                if(e.Field is not null&&e.Field.Outcome==2)yield return e;
                foreach(var child in e.Inputs)foreach(var f in Fields(child))yield return f;
            }
            var result=values.Select(x=>new {slot=x.Slot,focus=Focus(x.TargetToken),type=x.Type,
                returns=x.Getter?.Expressions.Select(e=>new {color_operation=e.ColorOperation,
                    fields=Fields(e).Select(f=>new {type=f.Type,depth=f.Field!.Depth,
                        root=Id(f.Field.RootDef),terminal=Id(f.Field.TerminalDef)}).ToArray()}).ToArray()}).ToArray();
            return new {sites=result,fields=defs.Select((f,j)=>new {id=j+1,descriptor=FieldDescriptor(pe,reader,f)}).ToArray()};
        }
        internal object PaletteExpressionSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            int Focus(int token)
            {
                if(token==0)return 0;
                var ids=rows.Where(x=>x.Result.Sources.TargetPaths.Any(y=>y.Outcome==2&&y.TerminalField==token)).Select(x=>Array.IndexOf(x.Result.Focus,1)).Distinct().ToArray();
                return ids.Length==1?ids[0]:0;
            }
            IEnumerable<DynamicNode> Walk(DynamicNode node)
            {
                yield return node;
                foreach(var child in node.Children)foreach(var n in Walk(child))yield return n;
            }
            var values=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).SelectMany(x=>x.Helpers).SelectMany(x=>x.Dynamic).SelectMany(Walk)
                .SelectMany(x=>x.Palettes).SelectMany(x=>x).ToArray();
            Need(values.Length<=128);
            return new {max_depth=8,max_nodes=64,sites=values.Select(x=>new {slot=x.Slot,focus=Focus(x.TargetToken),type=x.Type,
                expressions=x.Getter?.Expressions.Select(e=>e.Snapshot()).ToArray()}).ToArray()};
        }
        internal object PaletteGetterSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            int Focus(int token)
            {
                if(token==0)return 0;
                var ids=rows.Where(x=>x.Result.Sources.TargetPaths.Any(y=>y.Outcome==2&&y.TerminalField==token)).Select(x=>Array.IndexOf(x.Result.Focus,1)).Distinct().ToArray();
                return ids.Length==1?ids[0]:0;
            }
            IEnumerable<DynamicNode> Walk(DynamicNode node)
            {
                yield return node;
                foreach(var child in node.Children)foreach(var n in Walk(child))yield return n;
            }
            var values=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).SelectMany(x=>x.Helpers).SelectMany(x=>x.Dynamic).SelectMany(Walk)
                .SelectMany(x=>x.Palettes).SelectMany(x=>x).ToArray();
            Need(values.Length<=128);
            var g=values.Where(x=>x.Getter is not null).Select(x=>x.Getter!).ToArray();
            return new {sites=values.Select(x=>new {slot=x.Slot,focus=Focus(x.TargetToken),type=x.Type,getter=x.Getter?.Snapshot()}).ToArray(),
                distinct_method_defs=g.Where(x=>x.Token!=0).Select(x=>x.Token).Distinct().Count(),
                distinct_owner_defs=g.Where(x=>x.Owner!=0).Select(x=>x.Owner).Distinct().Count(),
                distinct_terminal_fields=g.SelectMany(x=>x.Paths).Where(x=>x.Outcome==2&&x.TerminalField!=0).Select(x=>x.TerminalField).Distinct().Count(),
                distinct_root_fields=g.SelectMany(x=>x.Paths).Where(x=>x.Outcome==2&&x.RootField!=0).Select(x=>x.RootField).Distinct().Count()};
        }
        internal object DynamicSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            int Focus(int token)
            {
                if(token==0)return 0;
                var ids=rows.Where(x=>x.Result.Sources.TargetPaths.Any(y=>y.Outcome==2&&y.TerminalField==token)).Select(x=>Array.IndexOf(x.Result.Focus,1)).Distinct().ToArray();
                return ids.Length==1?ids[0]:0;
            }
            return new {max_depth=4,max_nodes=32,roots=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).SelectMany(x=>x.Helpers).SelectMany(x=>x.Dynamic).Select(x=>x.Snapshot(Focus)).ToArray()};
        }
        internal object PaletteSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            int Focus(int token)
            {
                if(token==0)return 0;
                var ids=rows.Where(x=>x.Result.Sources.TargetPaths.Any(y=>y.Outcome==2&&y.TerminalField==token)).Select(x=>Array.IndexOf(x.Result.Focus,1)).Distinct().ToArray();
                return ids.Length==1?ids[0]:0;
            }
            var palettes=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).SelectMany(x=>x.Helpers).SelectMany(h=>h.Palettes)
                .Select(p=>p.Select(x=>x.Snapshot(Focus(x.TargetToken))).ToArray()).ToArray();
            return new {palettes};
        }
        internal object HelperSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var paths=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            return new {roots=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).OrderBy(x=>x.Producer).Select(x=>new {producer=x.Producer,transform_getter=x.TransformRole,branches=x.FactoryBranches,verified_branches=x.FactoryVerifiedBranches,helpers=x.Helpers.Select(y=>y.Snapshot()).ToArray()}).ToArray()};
        }
        internal object FactorySnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var paths=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            return new {roots=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).OrderBy(x=>x.Producer).Select(x=>new {producer=x.Producer,inputs=x.FactoryInputs.Select(y=>y.Snapshot()).ToArray(),returns=x.FactoryReturns.OrderBy(y=>JsonSerializer.Serialize(y.Snapshot()),StringComparer.Ordinal).Select(y=>y.Snapshot()).ToArray()}).ToArray()};
        }
        internal object InitializationSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var paths=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fs)=>fs.Where(f=>f is not null).Select(f=>f!).GroupBy(f=>f.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            return new {roots=roots.Select(r=>ReadRootInitialization(pe,reader,r,targets)).OrderBy(x=>x.Producer).Select(x=>x.Snapshot()).ToArray()};
        }
        internal object AssignmentSnapshot(PE.PEReader pe,SRM.MetadataReader reader)
        {
            var rows=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).ToArray();
            var paths=rows.SelectMany(x=>x.Result.Sources.TargetPaths).Where(x=>x.Outcome==2).ToArray();
            FieldDefinition[] Distinct(IEnumerable<FieldDefinition?> fields)=>fields.Where(x=>x is not null).Select(x=>x!).GroupBy(x=>x.MetadataToken.ToInt32()).Select(x=>x.First()).ToArray();
            var roots=Distinct(paths.Select(x=>x.RootDef));var targets=Distinct(paths.Select(x=>x.TerminalDef));
            object[] Describe(FieldDefinition[] f)=>f.Select(x=>FieldDescriptor(pe,reader,x)).OrderBy(x=>JsonSerializer.Serialize(x),StringComparer.Ordinal).ToArray();
            return new {roots=Describe(roots),targets=Describe(targets),scope="declaring_type_only"};
        }
        internal object TargetSnapshot()
        {
            var v=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).OrderBy(x=>Array.IndexOf(x.Result.Focus,1)).ToArray();
            var all=v.SelectMany(x=>x.Result.Sources.TargetPaths).ToArray();
            int Distinct(Func<TargetPath,int> f)=>all.Select(f).Where(x=>x!=0).Distinct().Count();
            return new {distinct_target_fields=Distinct(x=>x.TerminalField),distinct_target_owners=Distinct(x=>x.TerminalOwner),distinct_root_fields=Distinct(x=>x.RootField),sites=v.Select(x=>new {focus=Array.IndexOf(x.Result.Focus,1),paths=x.Result.Sources.TargetPaths.OrderBy(y=>JsonSerializer.Serialize(y.Snapshot()),StringComparer.Ordinal).Select(y=>y.Snapshot()).ToArray()}).ToArray()};
        }
        internal object SourceSnapshot()
        {
            var v=sites.Values.Where(x=>x.Group==1&&x.Result.Admission[2]==1).OrderBy(x=>Array.IndexOf(x.Result.Focus,1)).ToArray();
            int Distinct(Func<WeightSource,int> key)=>v.Select(x=>key(x.Result.Sources)).Where(x=>x!=0).Distinct().Count();
            return new {distinct_time_refs=Distinct(x=>x.TimeToken),distinct_field_defs=Distinct(x=>x.FieldToken),distinct_callers=Distinct(x=>x.CallerToken),distinct_owner_types=Distinct(x=>x.OwnerToken),sites=v.Select(x=>new {focus=Array.IndexOf(x.Result.Focus,1),sources=x.Result.Sources.Snapshot()}).ToArray()};
        }
        internal object WeightSnapshot()=>new {sites=sites.Values.Where(x=>x.Result.Admission[2]==1).OrderBy(x=>x.Group).ThenBy(x=>Array.IndexOf(x.Result.Focus,1)).Select(x=>new {group=x.Group,focus=Array.IndexOf(x.Result.Focus,1),getter_role=x.Result.Getter,weight=x.Result.Weight.Snapshot()}).ToArray()};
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
        int n=0;void Check(bool b){n++;if(!b){Console.Error.WriteLine("GT_MANAGED_LIGHT_SINK_ASSOCIATION_SYNTHETIC_FAILED="+n);throw new InvalidOperationException("sink_association_fixture_"+n);}}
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
        var wrong=New(t,"WrongWeight",mod.TypeSystem.Void,2);
        Emit(wrong,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),
             Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Ldc_I4_2),Instruction.Create(OpCodes.Mul),
             Instruction.Create(OpCodes.Call,lerp),Instruction.Create(OpCodes.Call,set),Instruction.Create(OpCodes.Ret));
        var recursive=New(t,"RecursiveWeight",mod.TypeSystem.Void,2);
        Emit(recursive,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),
             Instruction.Create(OpCodes.Ldsfld,fld),Instruction.Create(OpCodes.Ldc_R4,.5f),Instruction.Create(OpCodes.Add),
             Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Mul),Instruction.Create(OpCodes.Call,lerp),
             Instruction.Create(OpCodes.Call,set),Instruction.Create(OpCodes.Ret));
        var eng=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));mod.AssemblyReferences.Add(eng);
        var color=new TypeReference("UnityEngine","Color",mod,eng,true);
        var timeType=new TypeReference("UnityEngine","Time",mod,eng);
        var dt=new MethodReference("get_deltaTime",mod.TypeSystem.Single,timeType){HasThis=false};
        var colorGet=New(t,"GetColor",color,0);
        var vector=new MethodDefinition("Blend",MethodAttributes.Public|MethodAttributes.Static,color);
        vector.Parameters.Add(new ParameterDefinition(color));vector.Parameters.Add(new ParameterDefinition(color));vector.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));t.Methods.Add(vector);
        Emit(vector,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ret));
        var colorSet=new MethodDefinition("set_ambientSkyColor",MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Void);
        colorSet.Parameters.Add(new ParameterDefinition(color));rs.Methods.Add(colorSet);Emit(colorSet,Instruction.Create(OpCodes.Ret));
        var speed=new FieldDefinition("Speed",FieldAttributes.Public,mod.TypeSystem.Single);t.Fields.Add(speed);
        var vcall=new MethodDefinition("VectorCaller",MethodAttributes.Public,mod.TypeSystem.Void);t.Methods.Add(vcall);
        vcall.Body.Variables.Add(new VariableDefinition(color));
        var st=Instruction.Create(OpCodes.Stloc_0);
        Emit(vcall,Instruction.Create(OpCodes.Call,colorGet),Instruction.Create(OpCodes.Br_S,st),st,
             Instruction.Create(OpCodes.Call,colorGet),Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Call,dt),
             Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,speed),Instruction.Create(OpCodes.Mul),
             Instruction.Create(OpCodes.Call,vector),Instruction.Create(OpCodes.Call,colorSet),Instruction.Create(OpCodes.Ret));
        // Give the synthetic color getter a valid body without requiring engine code.
        colorGet.Body.Variables.Add(new VariableDefinition(color));colorGet.Body.InitLocals=true;
        Emit(colorGet,Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Ret));
        var data=new TypeDefinition("Fixtures","Data",TypeAttributes.Public|TypeAttributes.Serializable,mod.TypeSystem.Object);mod.Types.Add(data);
        var target=new FieldDefinition("Target",FieldAttributes.Public,color);data.Fields.Add(target);
        var nested=new FieldDefinition("Data",FieldAttributes.Public,data);t.Fields.Add(nested);
        var pathMethod=new MethodDefinition("Path",MethodAttributes.Public,color);t.Methods.Add(pathMethod);
        Emit(pathMethod,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,nested),Instruction.Create(OpCodes.Ldfld,target),Instruction.Create(OpCodes.Ret));
        var assign=new MethodDefinition("Assign",MethodAttributes.Public,mod.TypeSystem.Void);t.Methods.Add(assign);assign.Parameters.Add(new ParameterDefinition(data));
        Emit(assign,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Stfld,nested),Instruction.Create(OpCodes.Ret));
        var addr=new MethodDefinition("Address",MethodAttributes.Public,mod.TypeSystem.Void);t.Methods.Add(addr);
        Emit(addr,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldflda,nested),Instruction.Create(OpCodes.Pop),Instruction.Create(OpCodes.Ret));
        var dataCtor=new MethodDefinition(".ctor",MethodAttributes.Public|MethodAttributes.SpecialName|MethodAttributes.RTSpecialName,mod.TypeSystem.Void);
        dataCtor.Parameters.Add(new ParameterDefinition(color));data.Methods.Add(dataCtor);
        var baseCtor=new MethodReference(".ctor",mod.TypeSystem.Void,mod.TypeSystem.Object){HasThis=true};
        Emit(dataCtor,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Call,baseCtor),
             Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Stfld,target),Instruction.Create(OpCodes.Ret));
        var initRoot=new FieldDefinition("InitRoot",FieldAttributes.Private,data);t.Fields.Add(initRoot);
        var init=new MethodDefinition("Init",MethodAttributes.Public,mod.TypeSystem.Void);t.Methods.Add(init);
        init.Parameters.Add(new ParameterDefinition(color));
        Emit(init,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Newobj,dataCtor),Instruction.Create(OpCodes.Stfld,initRoot),Instruction.Create(OpCodes.Ret));
        var helper=New(t,"InitHelper",data,0);helper.Parameters.Add(new ParameterDefinition(color));
        Emit(helper,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Newobj,dataCtor),Instruction.Create(OpCodes.Ret));
        var helperRoot=new FieldDefinition("HelperRoot",FieldAttributes.Private,data);t.Fields.Add(helperRoot);
        var assignHelper=new MethodDefinition("AssignHelper",MethodAttributes.Public,mod.TypeSystem.Void);t.Methods.Add(assignHelper);
        assignHelper.Parameters.Add(new ParameterDefinition(color));
        Emit(assignHelper,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Call,helper),Instruction.Create(OpCodes.Stfld,helperRoot),Instruction.Create(OpCodes.Ret));
        var helperLocal=New(t,"HelperLocal",data,0);helperLocal.Parameters.Add(new ParameterDefinition(color));
        helperLocal.Body.Variables.Add(new VariableDefinition(data));
        Emit(helperLocal,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Newobj,dataCtor),
             Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Ret));
        var helperNull=New(t,"HelperNull",data,0);Emit(helperNull,Instruction.Create(OpCodes.Ldnull),Instruction.Create(OpCodes.Ret));
        var helperEdge=New(t,"HelperEdge",data,0);helperEdge.Parameters.Add(new ParameterDefinition(color));
        Emit(helperEdge,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Call,helper),Instruction.Create(OpCodes.Ret));
        var helperBranch=New(t,"HelperBranch",data,0);helperBranch.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Boolean));helperBranch.Parameters.Add(new ParameterDefinition(color));
        var nullBranch=Instruction.Create(OpCodes.Ldnull);
        Emit(helperBranch,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Brfalse_S,nullBranch),
             Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Newobj,dataCtor),Instruction.Create(OpCodes.Ret),nullBranch,Instruction.Create(OpCodes.Ret));
        var black=new MethodReference("get_black",color,color){HasThis=false};
        var cp=New(t,"PaletteBlack",color,0);Emit(cp,Instruction.Create(OpCodes.Call,black),Instruction.Create(OpCodes.Ret));
        var num=New(t,"PaletteNumber",mod.TypeSystem.Single,0);Emit(num,Instruction.Create(OpCodes.Ldc_R4,0f),Instruction.Create(OpCodes.Ret));
        var dyn=New(t,"DynamicEdge",data,0);dyn.Parameters.Add(new ParameterDefinition(color));
        Emit(dyn,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Call,helperEdge),Instruction.Create(OpCodes.Ret));
        var cycle=New(t,"DynamicCycle",data,0);cycle.Parameters.Add(new ParameterDefinition(color));
        Emit(cycle,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Call,cycle),Instruction.Create(OpCodes.Ret));
        var gf=new FieldDefinition("GetterSource",FieldAttributes.Public,color);t.Fields.Add(gf);
        var gm=new MethodDefinition("GetterFixture",MethodAttributes.Public,color);t.Methods.Add(gm);
        Emit(gm,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,gf),Instruction.Create(OpCodes.Ret));
        var gc=new MethodDefinition("GetterCaller",MethodAttributes.Public,color);t.Methods.Add(gc);
        Emit(gc,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Call,gm),Instruction.Create(OpCodes.Ret));
        var gconst=new MethodDefinition("GetterConstant",MethodAttributes.Public,mod.TypeSystem.Single);t.Methods.Add(gconst);
        Emit(gconst,Instruction.Create(OpCodes.Ldc_R4,1f),Instruction.Create(OpCodes.Ret));
        var gcc=new MethodDefinition("GetterConstantCaller",MethodAttributes.Public,mod.TypeSystem.Single);t.Methods.Add(gcc);
        Emit(gcc,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Call,gconst),Instruction.Create(OpCodes.Ret));
        var ef=new FieldDefinition("ExpressionSource",FieldAttributes.Public,mod.TypeSystem.Single);t.Fields.Add(ef);
        var em=new MethodDefinition("ExpressionFixture",MethodAttributes.Public,mod.TypeSystem.Single);t.Methods.Add(em);
        Emit(em,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,ef),Instruction.Create(OpCodes.Ldc_R4,2f),Instruction.Create(OpCodes.Mul),Instruction.Create(OpCodes.Ret));
        var mulColor=new MethodReference("op_Multiply",color,color){HasThis=false};
        mulColor.Parameters.Add(new ParameterDefinition(color));mulColor.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));
        var pcm=New(t,"PaletteColorMultiply",color,0);pcm.Parameters.Add(new ParameterDefinition(color));pcm.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));
        Emit(pcm,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Call,mulColor),Instruction.Create(OpCodes.Ret));
        var gradType=new TypeReference("UnityEngine","Gradient",mod,eng);
        var gradEval=new MethodReference("Evaluate",color,gradType){HasThis=true};
        gradEval.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));
        var gradField=new FieldDefinition("GradientFixtureField",FieldAttributes.Public,gradType);t.Fields.Add(gradField);
        var gradFixture=new MethodDefinition("GradientFixture",MethodAttributes.Public,color);t.Methods.Add(gradFixture);
        Emit(gradFixture,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,gradField),
            Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,ef),Instruction.Create(OpCodes.Callvirt,gradEval),Instruction.Create(OpCodes.Ret));
        var switchFixture=New(t,"GradientSwitch",mod.TypeSystem.Int32,0);switchFixture.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));
        var switchTarget=Instruction.Create(OpCodes.Ldc_I4_1);
        Emit(switchFixture,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Switch,new[]{switchTarget}),
            Instruction.Create(OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Ret),switchTarget,Instruction.Create(OpCodes.Ret));
        var arrFixture=New(t,"GradientArrayFixture",color,0);
        arrFixture.Parameters.Add(new ParameterDefinition(new ArrayType(gradType)));
        Emit(arrFixture,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Ldelem_Ref),
            Instruction.Create(OpCodes.Ldc_R4,0.5f),Instruction.Create(OpCodes.Callvirt,gradEval),Instruction.Create(OpCodes.Ret));
        var schemaOwner=new TypeDefinition("Fixtures","SchemaOwner",TypeAttributes.Public,new TypeReference("UnityEngine","MonoBehaviour",mod,eng));mod.Types.Add(schemaOwner);
        var schemaArray=new FieldDefinition("SchemaArray",FieldAttributes.Public,new ArrayType(data));schemaOwner.Fields.Add(schemaArray);
        var schemaIgnored=new FieldDefinition("SchemaIgnored",FieldAttributes.Private,data);schemaOwner.Fields.Add(schemaIgnored);
        var schemaMethod=new MethodDefinition("ReadSchemaColor",MethodAttributes.Public,color);schemaOwner.Methods.Add(schemaMethod);
        schemaMethod.Body.Variables.Add(new VariableDefinition(data));
        Emit(schemaMethod,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,schemaArray),Instruction.Create(OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Ldelem_Ref),
             Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Ldfld,target),Instruction.Create(OpCodes.Ret));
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
        Check(r.Weight.Outcome==0&&r.Weight.Nodes==0);
        Check(rr.Weight.Outcome==2&&rr.Weight.Nodes==3&&rr.Weight.Depth==2);
        Check(rr.Weight.RootKinds.SequenceEqual(new[]{4,2})&&rr.Weight.RootTyped.SequenceEqual(new[]{1,1}));
        Check(rr.Weight.Operations.SequenceEqual(new[]{0,0,1,0})&&rr.Weight.Leaves.SequenceEqual(new[]{0,1,1,0,0,0}));
        var wm=td.Methods.Single(x=>x.Name=="WrongWeight");var wr=ReadWeightTree(pe,reader,wm,wm.Body.Instructions[5]);
        Check(wr.Outcome==1&&wr.Leaves[0]==2&&wr.RootTyped.Sum()==0);
        var rec=td.Methods.Single(x=>x.Name=="RecursiveWeight");var rw=ReadWeightTree(pe,reader,rec,rec.Body.Instructions[7]);
        Check(rw.Outcome==2&&rw.Nodes==5&&rw.Depth==3);
        Check(rw.Operations.SequenceEqual(new[]{1,0,1,0})&&rw.Leaves.SequenceEqual(new[]{0,1,1,1,0,0})&&rw.LeafRoles[1]==1);
        Check(rr.Getter==0);
        var vc=td.Methods.Single(x=>x.Name=="VectorCaller");var vi=vc.Body.Instructions;
        var vr=ReadSinkAssociation(pe,reader,vc,vi[10],vi[9]);
        Check(vr.Admission[2]==1&&vr.Weight.Outcome==2);
        Check(vr.Sources.Time==1&&vr.Sources.TimeToken!=0);
        Check(vr.Sources.Field==2&&vr.Sources.Receiver==3&&vr.Sources.FieldSerialization==2);
        Check(vr.Sources.LocalStores==1&&vr.Sources.StoreOutcomes[2]==1);
        Check(vr.Sources.StoreTerminalKinds[6]==1&&vr.Sources.StoreTyped[2]==1&&vr.Sources.StoreRoles[4]==1);
        Check(TimeRole(new MethodReference("get_fixedDeltaTime",mod.TypeSystem.Single,timeType){HasThis=false})==3);
        Check(TimeRole(new MethodReference("get_deltaTime",mod.TypeSystem.Double,timeType){HasThis=false})==0);
        var pm=td.Methods.Single(x=>x.Name=="Path");var pi=pm.Body.Instructions;
        byte[] pr=SRM.PEReaderExtensions.GetMethodBody(pe,pm.RVA).GetILBytes()!;
        var pp=ReadTargetPath(reader,pm,pi[2],pm.ReturnType,pr);
        Check(pp.Outcome==2&&pp.Depth==2&&pp.Receiver==2&&pp.RootType==2);
        Check(pp.Fields[1]==1&&pp.Fields[2]==1&&pp.Serialization[2]==2&&pp.NestedTypes[1]==1);
        Check(pp.TerminalField!=0&&pp.RootField!=0&&pp.TerminalField!=pp.RootField&&pp.TerminalOwner!=0);
        Check(pp.OwnerBase==4);
        var bad=ReadTargetPath(reader,pm,pi[2],pm.Module.TypeSystem.Single,pr);
        Check(bad.Outcome==1&&bad.Depth==1&&bad.Fields[0]==1);
        Check(vr.Sources.TargetPaths.Count==1&&vr.Sources.TargetPaths[0].Outcome==1);
        Check(pp.RootDef is not null&&pp.TerminalDef is not null);
        var pa=ReadFieldAssignments(pe,reader,pp.RootDef!);
        Check(pa.References==3&&pa.Reads==1&&pa.Addresses==1&&pa.Stores==1&&pa.Rejected==0);
        Check(pa.Receiver[2]==1&&pa.Kinds[4]==1&&pa.Types[2]==1&&pa.Lifecycle[5]==1);
        var ta=ReadFieldAssignments(pe,reader,pp.TerminalDef!);
        Check(ta.Stores==1&&ta.References==1);
        Check(OwnerBaseRole(reader,pp.TerminalDef!.DeclaringType)==4);
        var mapped=ReadConstructorMapping(pe,reader,pp.TerminalDef!.DeclaringType.Methods.Single(x=>x.IsConstructor),new[]{pp.TerminalDef!});
        Check(mapped.Admission==2&&mapped.Stores==1&&mapped.ExactSlots==1&&mapped.DistinctSlots==1);
        var z=ReadRootInitialization(pe,reader,td.Fields.Single(x=>x.Name=="InitRoot"),new[]{pp.TerminalDef!});
        Check(z.Admission==2&&z.Stores==1&&z.Producer==1&&z.Mapping.Admission==2);
        Check(z.Inputs.Count==1&&z.Inputs[0].Typed==2&&z.Inputs[0].Argument==2);
        var h=ReadRootInitialization(pe,reader,td.Fields.Single(x=>x.Name=="HelperRoot"),new[]{pp.TerminalDef!});
        Check(h.Admission==2&&h.Producer==2&&h.ReturnSites==1);
        Check(h.ReturnNewobj==1&&h.ReturnUnknown==0&&h.ReturnTyped==1&&h.ReturnedConstructors.Count==1);
        Check(h.FactoryInputs.Count==1&&h.FactoryInputs[0].Type==4&&h.FactoryInputs[0].Match==2);
        Check(h.FactoryReturns.Count==1&&h.FactoryReturns[0].Kind==7&&h.FactoryReturns[0].OriginKinds[7]==1&&h.FactoryReturns[0].OriginTypes[2]==1);
        var hl=td.Methods.Single(x=>x.Name=="HelperLocal");
        var hr=ReadFactoryReturn(pe,reader,hl,hl.Body.Instructions.Last(),SRM.PEReaderExtensions.GetMethodBody(pe,hl.RVA).GetILBytes()!);
        Check(hr.Kind==8&&hr.LocalStores==1&&hr.LocalEntry==0&&hr.StoreOutcomes[2]==1);
        Check(hr.OriginKinds[7]==1&&hr.OriginTypes[2]==1);
        var hn=td.Methods.Single(x=>x.Name=="HelperNull");
        var nr=ReadFactoryReturn(pe,reader,hn,hn.Body.Instructions.Last(),SRM.PEReaderExtensions.GetMethodBody(pe,hn.RVA).GetILBytes()!);
        Check(nr.Kind==1&&nr.NullLiteral==1&&nr.OriginKinds[1]==1);
        var he=td.Methods.Single(x=>x.Name=="HelperEdge");
        var er=SRM.PEReaderExtensions.GetMethodBody(pe,he.RVA).GetILBytes()!;
        var hx=ReadHelper(pe,reader,he,he.Body.Instructions[1],new[]{pp.TerminalDef!},er);
        Check(hx.Admission==2&&hx.Parameters==1&&hx.Receiver==1&&hx.Inputs[0].Typed==2);
        Check(hx.Returns==1&&hx.Constructors.Count==1&&hx.Origins[0].OriginKinds[7]==1);
        var hb=td.Methods.Single(x=>x.Name=="HelperBranch");var br=SRM.PEReaderExtensions.GetMethodBody(pe,hb.RVA).GetILBytes()!;
        Check(ExactBranch(br,hb.Body.Instructions[1],hb));
        var fake=(byte[])br.Clone();fake[hb.Body.Instructions[1].Offset+1]^=1;
        Check(!ExactBranch(fake,hb.Body.Instructions[1],hb));
        Check(ReadHelper(pe,reader,he,he.Body.Instructions[0],new[]{pp.TerminalDef!},er).Admission==0);
        Check(hx.Palettes.Count==1&&hx.Palettes[0].Count==1&&hx.Palettes[0][0].TargetToken==pp.TerminalField);
        Check(hx.Palettes[0][0].Type==4&&hx.Palettes[0][0].Match==2&&hx.Palettes[0][0].Kind==4);
        var cb=td.Methods.Single(x=>x.Name=="PaletteBlack");var cr=SRM.PEReaderExtensions.GetMethodBody(pe,cb.RVA).GetILBytes()!;
        var bp=ReadPaletteInput(pe,reader,cb,cb.Body.Instructions[0],cb.ReturnType,cr);
        Check(bp.ColorApi==1&&bp.Api==5&&bp.Instance==1&&bp.Parameters==0&&bp.Match==2);
        var badRaw=(byte[])cr.Clone();badRaw[1]^=1;
        Check(ReadPaletteInput(pe,reader,cb,cb.Body.Instructions[0],cb.ReturnType,badRaw).ColorApi==0);
        var nm=td.Methods.Single(x=>x.Name=="PaletteNumber");var nrw=SRM.PEReaderExtensions.GetMethodBody(pe,nm.RVA).GetILBytes()!;
        Check(ReadPaletteInput(pe,reader,nm,nm.Body.Instructions[0],nm.ReturnType,nrw).Literal==1);
        var dm=td.Methods.Single(x=>x.Name=="DynamicEdge");var draw=SRM.PEReaderExtensions.GetMethodBody(pe,dm.RVA).GetILBytes()!;
        int dbudget=32;
        var dy=ReadDynamic(pe,reader,dm,dm.Body.Instructions[1],new[]{pp.TerminalDef!},draw,1,new HashSet<int>{dm.MetadataToken.ToInt32()},ref dbudget);
        Check(dy.Admission==2&&dy.Children.Count==1&&dy.Unresolved==0&&dy.Returns==1);
        Check(dy.Children[0].Admission==2&&dy.Children[0].Palettes.Count==1&&dy.Children[0].Mappings[0].Admission==2&&dbudget==30);
        Check(dy.Children[0].Palettes[0][0].TargetToken==pp.TerminalField);
        var cm=td.Methods.Single(x=>x.Name=="DynamicCycle");var craw=SRM.PEReaderExtensions.GetMethodBody(pe,cm.RVA).GetILBytes()!;
        int cbudget=32;
        var cy=ReadDynamic(pe,reader,cm,cm.Body.Instructions[1],new[]{pp.TerminalDef!},craw,1,new HashSet<int>{cm.MetadataToken.ToInt32()},ref cbudget);
        Check(cy.Admission==0&&cy.Children.Count==0);
        int emptyBudget=0;
        Check(ReadDynamic(pe,reader,dm,dm.Body.Instructions[1],new[]{pp.TerminalDef!},draw,1,new HashSet<int>(),ref emptyBudget).Admission==0);
        var gcm=td.Methods.Single(x=>x.Name=="GetterCaller");
        var graw=SRM.PEReaderExtensions.GetMethodBody(pe,gcm.RVA).GetILBytes()!;
        var gg=ReadPaletteGetter(pe,reader,gcm,gcm.Body.Instructions[1],gcm.ReturnType,graw);
        Check(gg.Admission==3&&gg.Receiver==2&&gg.CallKind==1&&gg.Returns==1);
        Check(gg.Token!=0&&gg.Owner!=0&&gg.Paths.Count==1&&gg.Paths[0].Outcome==2&&gg.Paths[0].Receiver==2&&gg.Unresolved==0);
        var gbad=(byte[])graw.Clone();gbad[gcm.Body.Instructions[1].Offset+1]^=1;
        Check(ReadPaletteGetter(pe,reader,gcm,gcm.Body.Instructions[1],gcm.ReturnType,gbad).Admission==0);
        Check(ReadPaletteGetter(pe,reader,gcm,gcm.Body.Instructions[1],gcm.Module.TypeSystem.Single,graw).Admission==0);
        Check(ReadPaletteGetter(pe,reader,gcm,gcm.Body.Instructions[0],gcm.ReturnType,graw).Admission==0);
        var gccm=td.Methods.Single(x=>x.Name=="GetterConstantCaller");
        var gcraw=SRM.PEReaderExtensions.GetMethodBody(pe,gccm.RVA).GetILBytes()!;
        var gq=ReadPaletteGetter(pe,reader,gccm,gccm.Body.Instructions[1],gccm.ReturnType,gcraw);
        Check(gq.Admission==3&&gq.Returns==1&&gq.Unresolved==1&&gq.OtherKinds.Sum()==1&&gq.Paths.Count==0);
        var expm=td.Methods.Single(x=>x.Name=="ExpressionFixture");
        var exraw=SRM.PEReaderExtensions.GetMethodBody(pe,expm.RVA).GetILBytes()!;
        int eb=64;
        var ex=TracePaletteExpression(pe,reader,expm,expm.Body.Instructions[3],expm.ReturnType,exraw,1,new HashSet<Instruction>(),ref eb);
        Check(ex.Kind==5&&ex.Operator==3&&ex.Complete&&ex.Inputs.Count==2);
        Check(ex.Inputs[0].Kind==3&&ex.Inputs[0].Field?.Outcome==2&&ex.Inputs[1].Kind==1&&eb==61);
        int ec=64;
        var bx=TracePaletteExpression(pe,reader,cb,cb.Body.Instructions[0],cb.ReturnType,cr,1,new HashSet<Instruction>(),ref ec);
        Check(bx.Kind==4&&bx.Api==5&&bx.ColorRole==1&&bx.Complete&&bx.Inputs.Count==0);
        ec=64;
        Check(!TracePaletteExpression(pe,reader,cb,cb.Body.Instructions[0],cb.ReturnType,badRaw,1,new HashSet<Instruction>(),ref ec).Complete);
        ec=64;
        Check(!TracePaletteExpression(pe,reader,expm,expm.Body.Instructions[3],color,exraw,1,new HashSet<Instruction>(),ref ec).Complete);
        ec=0;
        Check(TracePaletteExpression(pe,reader,expm,expm.Body.Instructions[3],expm.ReturnType,exraw,1,new HashSet<Instruction>(),ref ec).Kind==0);
        var pcm2=td.Methods.Single(x=>x.Name=="PaletteColorMultiply");
        var praw=SRM.PEReaderExtensions.GetMethodBody(pe,pcm2.RVA).GetILBytes()!;
        int pbgt=64;
        var pcmx=TracePaletteExpression(pe,reader,pcm2,pcm2.Body.Instructions[2],pcm2.ReturnType,praw,1,new HashSet<Instruction>(),ref pbgt);
        Check(pcmx.Complete&&pcmx.ColorOperation==1&&pcmx.Inputs.Count==2);
        Check(pcmx.Inputs[0].Type==4&&pcmx.Inputs[1].Type==3);
        Check(PaletteColorOperation((MethodReference)pcm2.Body.Instructions[2].Operand)==1);
        Check(PaletteColorOperation((MethodReference)cb.Body.Instructions[0].Operand)==0);
        var pbad=(byte[])praw.Clone();pbad[pcm2.Body.Instructions[2].Offset+1]^=1;pbgt=64;
        Check(TracePaletteExpression(pe,reader,pcm2,pcm2.Body.Instructions[2],pcm2.ReturnType,pbad,1,new HashSet<Instruction>(),ref pbgt).ColorOperation==0);
        var provenField=ex.Inputs[0].Field;
        Check(provenField is not null&&provenField.RootDef is not null&&ReferenceEquals(provenField.RootDef,provenField.TerminalDef));
        var fixtureCtor=pp.TerminalDef!.DeclaringType.Methods.Single(x=>x.IsConstructor);
        var fcraw=SRM.PEReaderExtensions.GetMethodBody(pe,fixtureCtor.RVA).GetILBytes()!;
        var fcstore=fixtureCtor.Body.Instructions.Single(x=>x.OpCode.Code==Code.Stfld);
        var fixtureField=pp.TerminalDef!;
        var fc=ReadPaletteCtorStore(pe,reader,fixtureCtor,fcstore,fixtureField,1,_=>1,fcraw);
        Check(fc.Field==1&&fc.Receiver==2&&fc.Match==2&&fc.Argument==1&&fc.Child==0);
        var fcwrong=(byte[])fcraw.Clone();fcwrong[fcstore.Offset+1]^=1;
        Check(ReadPaletteCtorStore(pe,reader,fixtureCtor,fcstore,fixtureField,1,_=>1,fcwrong).Receiver==0);
        var fixtureCaller=td.Methods.Single(x=>x.Name=="Init");
        var newsite=fixtureCaller.Body.Instructions.Single(x=>x.OpCode.Code==Code.Newobj);
        var fcc=ReadPaletteCtorCall(pe,reader,fixtureCaller,newsite,fixtureCtor,1);
        Check(fcc.Ctor==1&&fcc.Form==1&&fcc.Admission==2&&fcc.Inputs.Count==1&&fcc.Inputs[0].Argument==2);
        Check(fcc.Details[0].Match==2&&fcc.Fields[0] is null);
        Check(ReadPaletteCtorCall(pe,reader,fixtureCaller,fixtureCaller.Body.Instructions[0],fixtureCtor,1).Admission==0);
        var fixtureResult=JsonSerializer.SerializeToElement(ReadPaletteConstruction(pe,reader,new List<FieldDefinition>{fixtureField}));
        Check(fixtureResult.GetProperty("constructors").GetArrayLength()==1&&fixtureResult.GetProperty("stores").GetArrayLength()==1&&fixtureResult.GetProperty("calls").GetArrayLength()>=1);
        var fiRaw=SRM.PEReaderExtensions.GetMethodBody(pe,fixtureCaller.RVA).GetILBytes()!;
        var fi=ReadPaletteCtorInputFlow(pe,reader,fixtureCaller,newsite,fixtureCtor,0,fiRaw);
        Check(fi.Slot==0&&fi.Direct==4&&fi.Match==2&&fi.Type==4);
        Check(fi.Outcome==2&&fi.Categories[4]==1&&fi.Origins.Count==1&&fi.Origins[0].Complete);
        Check(fi.LocalStores==0&&fi.LocalOrigins.Count==0);
        var fiNo=ArgumentProducers.ConstructorStackOrigins(fixtureCaller,newsite,64);
        Check(fiNo.Result.Outcome==0&&fiNo.Terminals.Count==0);
        var fiEntry=ArgumentProducers.ConstructorStackOrigins(fixtureCaller,fixtureCaller.Body.Instructions[0],0);
        // A non-call, non-store, non-return instruction is rejected before CFG tracing.
        Check(fiEntry.Result.Outcome==0&&fiEntry.Terminals.Count==0);
        Check(fi.Origins[0].Kind==2&&fi.Origins[0].Match==2);
        Check(pp.PhysicalRootArgument==0&&pp.Receiver==2);
        Check(provenField is not null&&provenField.PhysicalRootArgument==0);
        Check(ArgumentProducers.ConstructorCfgPreflight(fixtureCaller)==5);
        Check(ArgumentProducers.ConstructorCfgPreflight(fixtureCtor)==5);
        var ob=JsonSerializer.SerializeToElement(ReadPaletteOwnerBinding(pe,reader,new List<FieldDefinition>{fixtureField}));
        Check(ob.GetProperty("callers").GetArrayLength()>=1&&ob.GetProperty("sites").GetArrayLength()>=1);
        var pRoot=td.Fields.Single(x=>x.Name=="InitRoot");
        var pCensus=JsonSerializer.SerializeToElement(ReadPaletteProviderStores(pe,reader,pRoot,new[]{fixtureField}));
        var pStores=pCensus.GetProperty("stores");
        Check(pStores.GetArrayLength()==1&&pCensus.GetProperty("refs").GetInt32()==1);
        var pStore=pStores[0];
        Check(pStore.GetProperty("receiver").GetInt32()==2&&pStore.GetProperty("endpoint").GetInt32()==1);
        Check(pStore.GetProperty("body").GetInt32()==2&&pStore.GetProperty("ctor_map").GetInt32()==2);
        Check(pStore.GetProperty("mapped_slots")[0].GetInt32()==1&&pStore.GetProperty("parameters").GetInt32()==1);
        Check(pStore.GetProperty("inputs")[0].GetProperty("typed").GetInt32()==2&&pStore.GetProperty("returns").GetArrayLength()==0);
        var wc=JsonSerializer.SerializeToElement(ReadPaletteColorWrites(pe,reader,fixtureField,new List<FieldDefinition>{pRoot}));
        var writes=wc.GetProperty("stores");
        Check(writes.GetArrayLength()==1&&wc.GetProperty("rejected").GetInt32()==0);
        var ws=writes[0];
        Check(ws.GetProperty("receiver").GetInt32()==2&&ws.GetProperty("lifecycle").GetInt32()==0&&ws.GetProperty("same_declaring_type").GetBoolean());
        Check(ws.GetProperty("provider_root").GetInt32()==0&&ws.GetProperty("receiver_path").ValueKind==JsonValueKind.Null);
        Check(ws.GetProperty("detail").GetProperty("typed").GetInt32()==2&&ws.GetProperty("expression").GetProperty("complete").GetBoolean());
        Check(ws.GetProperty("expression").GetProperty("kind").GetInt32()==2&&ws.GetProperty("color_literal_components").GetArrayLength()==0);
        var ep=JsonSerializer.SerializeToElement(ReadPaletteColorEndpoints(pe,reader,new List<FieldDefinition>{pRoot},new List<FieldDefinition>{fixtureField}));
        Check(ep.GetProperty("sites").GetArrayLength()==0);
        Check(ep.GetProperty("writers").GetArrayLength()==0);
        Check(ep.GetProperty("receiver_fields").GetArrayLength()==0);
        Check(ep.GetProperty("endpoints").GetArrayLength()==0);
        var gr=td.Methods.Single(x=>x.Name=="GradientFixture");
        var grRaw=SRM.PEReaderExtensions.GetMethodBody(pe,gr.RVA).GetILBytes()!;
        var grCall=gr.Body.Instructions[4];var grFields=new List<FieldDefinition>();
        Check(grCall.Operand is MethodReference ge&&ColorApiRole(ge)==15);
        var grReceiver=JsonSerializer.SerializeToElement(ReadGradientOperand(pe,reader,gr,grCall,1,((MethodReference)grCall.Operand).DeclaringType,grRaw,grFields));
        Check(grReceiver.GetProperty("direct").GetProperty("field").GetInt32()==1&&grReceiver.GetProperty("direct").GetProperty("actual_match").GetInt32()==2);
        var grTime=JsonSerializer.SerializeToElement(ReadGradientOperand(pe,reader,gr,grCall,0,gr.Module.TypeSystem.Single,grRaw,grFields));
        Check(grTime.GetProperty("direct").GetProperty("field").GetInt32()==2&&grTime.GetProperty("direct").GetProperty("actual_match").GetInt32()==2);
        var sw=td.Methods.Single(x=>x.Name=="GradientSwitch");var swRaw=SRM.PEReaderExtensions.GetMethodBody(pe,sw.RVA).GetILBytes()!;
        Check(ExactSwitchTargets(swRaw,sw.Body.Instructions[1],sw)==1);
        var swBad=(byte[])swRaw.Clone();swBad[sw.Body.Instructions[1].Offset+5]^=1;
        Check(ExactSwitchTargets(swBad,sw.Body.Instructions[1],sw)==0);
        var ar=td.Methods.Single(x=>x.Name=="GradientArrayFixture");
        var arRaw=SRM.PEReaderExtensions.GetMethodBody(pe,ar.RVA).GetILBytes()!;
        var arType=((MethodReference)ar.Body.Instructions[4].Operand).DeclaringType;
        Check(GradientVectorMatch(ar.Parameters[0].ParameterType,new ArrayType(arType)));
        Check(!GradientVectorMatch(ar.Parameters[0].ParameterType,arType));
        var arResult=JsonSerializer.SerializeToElement(ReadGradientArrayAccess(ar,ar.Body.Instructions[2],arType,arRaw));
        Check(arResult.GetProperty("opcode").GetInt32()==1&&arResult.GetProperty("element_match").GetInt32()==2);
        Check(arResult.GetProperty("argument").GetInt32()==1&&arResult.GetProperty("index_kind").GetInt32()==1&&arResult.GetProperty("index_class").GetInt32()==2);
        var arBad=(byte[])arRaw.Clone();arBad[ar.Body.Instructions[2].Offset]^=1;
        Check(JsonSerializer.SerializeToElement(ReadGradientArrayAccess(ar,ar.Body.Instructions[2],arType,arBad)).GetProperty("element_match").GetInt32()==0);
        var schema=JsonSerializer.SerializeToElement(ReadGradientSchemaRoots(reader,fixtureField.DeclaringType));
        Check(schema.GetProperty("serializable").GetBoolean()&&schema.GetProperty("root_types").GetInt32()==1&&schema.GetProperty("root_fields").GetInt32()==1);
        Check(schema.GetProperty("paths")[0].GetProperty("depth").GetInt32()==1&&schema.GetProperty("paths")[0].GetProperty("shapes")[0].GetInt32()==2);
        Check(schema.GetProperty("excluded").GetInt32()>=1);
        var sm=parsed.MainModule.GetType("Fixtures.SchemaOwner").Methods.Single(x=>x.Name=="ReadSchemaColor");
        var smRaw=SRM.PEReaderExtensions.GetMethodBody(pe,sm.RVA).GetILBytes()!;
        var sr=JsonSerializer.SerializeToElement(ReadGradientOwnerReceiver(pe,reader,sm,sm.Body.Instructions[6],fixtureField,smRaw,new List<FieldDefinition>()));
        Check(sr.GetProperty("local_match").GetInt32()==2&&sr.GetProperty("local_stores").GetInt32()==1);
        Check(sr.GetProperty("stores")[0].GetProperty("origins")[0].GetProperty("source_match").GetInt32()==2);
        Console.WriteLine("GT_MANAGED_LIGHT_SINK_ASSOCIATION_SELFTEST_PASS="+n);
    }
}
