// Bounded finite alternative domain at the exact constructor instruction
// whose value was linked to the original resource field. All syntactic paths
// are considered; merges never choose a favored predecessor or execute game IL.
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class SpectrumAllocationFinite
{
    internal sealed record Operand(string Origin,int[] Values,string[] EnumNames);
    internal sealed record Row(string[] Slots,string Status,int RelevantInstructions,int JoinInstructions,Operand[] Operands);
    private readonly record struct V(string Kind,int? Number=null,string? Alternatives=null,int? ArgumentIndex=null,
        string? SourceSites=null,string? ReferenceOrigin=null,int? ReferenceArgumentIndex=null,string? TraceSites=null);
    private static string Site(int n)=>n.ToString(System.Globalization.CultureInfo.InvariantCulture);
    private static int[] Sites(string? s)=>s==null?Array.Empty<int>():s.Split(',').Select(x=>int.Parse(x,System.Globalization.CultureInfo.InvariantCulture)).ToArray();
    private static string? UnionSites(string? a,string? b){
        if(a==null||b==null)return null;
        var v=Sites(a).Concat(Sites(b)).Distinct().OrderBy(x=>x).Take(9).ToArray();
        return v.Length>8?null:string.Join(",",v.Select(Site));
    }
    private const int Limit=8;
    private static int[]? Values(V v)=>v.Number is int n?new[]{n}:v.Alternatives!=null?
        v.Alternatives.Split(',').Select(x=>int.Parse(x,System.Globalization.CultureInfo.InvariantCulture)).ToArray():null;
    private static V Set(IEnumerable<int> source) {
        var a=source.Distinct().OrderBy(x=>x).Take(Limit+1).ToArray();
        if(a.Length==0||a.Length>Limit)return Unknown;
        return a.Length==1?new("constant",a[0]):new("finite",null,string.Join(",",a.Select(x=>x.ToString(System.Globalization.CultureInfo.InvariantCulture))));
    }
    private static readonly V Unknown=new("unknown");
    private sealed record Frame(V[] Stack,V[] Locals);
    private static bool Core(TypeReference t,AssemblyDefinition core)=>t.Scope is AssemblyNameReference a?
        a.FullName==core.Name.FullName:t.Scope is ModuleDefinition m&&m.Assembly==core;
    private static bool NumberType(TypeReference t,AssemblyDefinition core)=>t.MetadataType is MetadataType.Int32 or MetadataType.UInt32 or MetadataType.Boolean||
        Core(t,core)&&SpectrumAllocationSignature.TypeKind(t,core) is "render_texture_format" or "render_texture_read_write" or "texture_format" or "graphics_format" or "texture_creation_flags";
    private static int? Lit(Instruction i)=>i.OpCode.Code switch {
        Code.Ldc_I4_M1=>-1,Code.Ldc_I4_0=>0,Code.Ldc_I4_1=>1,Code.Ldc_I4_2=>2,
        Code.Ldc_I4_3=>3,Code.Ldc_I4_4=>4,Code.Ldc_I4_5=>5,Code.Ldc_I4_6=>6,Code.Ldc_I4_7=>7,Code.Ldc_I4_8=>8,
        Code.Ldc_I4 when i.Operand is int n=>n,Code.Ldc_I4_S when i.Operand is sbyte n=>n,_=>null
    };
    private static int Local(Instruction i)=>i.OpCode.Code switch {
        Code.Ldloc_0 or Code.Stloc_0=>0,Code.Ldloc_1 or Code.Stloc_1=>1,Code.Ldloc_2 or Code.Stloc_2=>2,Code.Ldloc_3 or Code.Stloc_3=>3,
        Code.Ldloc or Code.Ldloc_S or Code.Stloc or Code.Stloc_S or Code.Ldloca or Code.Ldloca_S when i.Operand is VariableDefinition v=>v.Index,_=>-1
    };
    private static bool Load(Instruction i)=>i.OpCode.Code is Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloc or Code.Ldloc_S;
    private static bool Save(Instruction i)=>i.OpCode.Code is Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3 or Code.Stloc or Code.Stloc_S;
    private static int Arg(MethodDefinition m,Instruction i)=>i.OpCode.Code switch {
        Code.Ldarg_0=>0,Code.Ldarg_1=>1,Code.Ldarg_2=>2,Code.Ldarg_3=>3,
        Code.Ldarg or Code.Ldarg_S when i.Operand is ParameterDefinition p=>p.Index+(m.HasThis?1:0),_=>-1
    };
    private static bool Count(string n,string z,out int c) {
        c=0;if(n==z)return true;if(n is "Varpop" or "Varpush" or "PopAll")return false;
        c=n.Split('_',StringSplitOptions.RemoveEmptyEntries).Length;return c is >=1 and <=3;
    }
    private static V Merge(V a,V b){
        if(a==b)return a;
        // The original finite domain is unchanged. A separate private source
        // domain retains only complete, bounded sets from both predecessors.
        var trace=UnionSites(a.TraceSites,b.TraceSites);
        return MergeCore(a with {TraceSites=null},b with {TraceSites=null}) with {TraceSites=trace};
    }
    private static V MergeCore(V a,V b) {
        if(a==b)return a;
        // A call-site set is only complete when both incoming sets are known.
        // Distinct reference producers are not silently treated as one object.
        if(a.Kind==b.Kind&&(a.Kind is "numeric_call" or "numeric_field"))
            return new(a.Kind,SourceSites:UnionSites(a.SourceSites,b.SourceSites));
        if(a.Kind=="unknown"&&b.Kind=="unknown"&&a.ReferenceOrigin!=null&&a.ReferenceOrigin==b.ReferenceOrigin&&
            a.ReferenceArgumentIndex==b.ReferenceArgumentIndex)
            return new("unknown",SourceSites:UnionSites(a.SourceSites,b.SourceSites),ReferenceOrigin:a.ReferenceOrigin,
                ReferenceArgumentIndex:a.ReferenceArgumentIndex);
        var av=Values(a);var bv=Values(b);
        return av!=null&&bv!=null?Set(av.Concat(bv)):Unknown;
    }
    private static V Calc(Code c,V a,V b) {
        var av=Values(a);var bv=Values(b);
        if(av!=null&&bv!=null) {
            var ns=new List<int>();
            foreach(int x in av)foreach(int y in bv) {
            try {
                int? n=c switch {
                    Code.Add=>unchecked(x+y),Code.Sub=>unchecked(x-y),Code.Mul=>unchecked(x*y),
                    Code.And=>x&y,Code.Or=>x|y,Code.Xor=>x^y,Code.Shl=>x<<(y&31),
                    Code.Shr=>x>>(y&31),Code.Shr_Un=>unchecked((int)((uint)x>>(y&31))),
                    Code.Div when y!=0=>x/y,Code.Rem when y!=0=>x%y,
                    Code.Ceq=>x==y?1:0,Code.Clt=>x<y?1:0,Code.Cgt=>x>y?1:0,_=>null
                };
                if(n==null)return Unknown;
                ns.Add(n.Value);
            }catch(OverflowException){return Unknown;}
            }
            return Set(ns);
        }
        return new("numeric_expression");
    }
    private static string EnumName(TypeReference t,int? value,AssemblyDefinition core) {
        if(value==null||!Core(t,core))return "none";
        var d=core.MainModule.GetType(t.FullName);
        if(d==null||!d.IsEnum)return "none";
        // Public source enum metadata only. A duplicate alias is not resolved.
        var hits=d.Fields.Where(f=>f.IsPublic&&f.IsStatic&&f.HasConstant&&f.Constant is int n&&n==value).ToArray();
        if(hits.Length!=1)return hits.Length==0?"unresolved":"ambiguous";
        return hits[0].Name switch {
            "Linear" or "sRGB" or "Default" or "RGBAFloat" or "RGBAHalf" or "RGFloat" or "RGHalf" or
            "ARGBFloat" or "ARGBHalf" or "RFloat" or "RHalf" or "ARGB32" or "RGBA32" or "RGB24" or "R8"=>hits[0].Name,
            _=>"other_public_enum"
        };
    }
    internal sealed record PrivateOperand(string Origin,int[] Values,int? ArgumentIndex,int[] SourceSites,
        string? ReferenceOrigin,int? ReferenceArgumentIndex,int[] TraceSites);
    internal sealed record PrivateResult(string Status,PrivateOperand[] Operands,PrivateOperand? Receiver=null);
    private static PrivateOperand Private(V v)=>new(v.Kind,Values(v)??Array.Empty<int>(),v.ArgumentIndex,Sites(v.SourceSites),
        v.ReferenceOrigin,v.ReferenceArgumentIndex,Sites(v.TraceSites));
    // Inputs of a bounded non-call producer. Site identity is private and
    // checked against the actual instruction; no original IL is serialized.
    internal static PrivateResult InspectInputs(MethodDefinition m,int index,Instruction expected,AssemblyDefinition core,bool ehConservative=false){
        PrivateOperand[] operands=Array.Empty<PrivateOperand>();
        var row=Inspect(Array.Empty<string>(),m,index,null,core,null,x=>operands=x,false,ehConservative,false,null,expected);
        return new(row.Status,operands);
    }
    internal static bool TraceInstruction(Code op)=>op is Code.Ldc_I4_M1 or Code.Ldc_I4_0 or Code.Ldc_I4_1 or Code.Ldc_I4_2 or
        Code.Ldc_I4_3 or Code.Ldc_I4_4 or Code.Ldc_I4_5 or Code.Ldc_I4_6 or Code.Ldc_I4_7 or Code.Ldc_I4_8 or Code.Ldc_I4 or Code.Ldc_I4_S or
        Code.Ldc_I8 or Code.Ldc_R4 or Code.Ldc_R8 or Code.Ldnull or Code.Ldstr or
        Code.Ldarg_0 or Code.Ldarg_1 or Code.Ldarg_2 or Code.Ldarg_3 or Code.Ldarg or Code.Ldarg_S or Code.Ldarga or Code.Ldarga_S or
        Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3 or Code.Ldloc or Code.Ldloc_S or Code.Ldloca or Code.Ldloca_S or
        Code.Ldfld or Code.Ldsfld or Code.Ldflda or Code.Ldsflda or Code.Call or Code.Callvirt or Code.Newobj or Code.Newarr or
        Code.Conv_I4 or Code.Conv_U4 or Code.Conv_I8 or Code.Conv_U8 or Code.Conv_R4 or Code.Conv_R8 or Code.Conv_R_Un or Code.Conv_I or Code.Conv_U or
        Code.Add or Code.Sub or Code.Mul or Code.Div or Code.Div_Un or Code.Rem or Code.Rem_Un or Code.Neg or Code.Not or
        Code.And or Code.Or or Code.Xor or Code.Shl or Code.Shr or Code.Shr_Un or Code.Ceq or Code.Clt or Code.Clt_Un or Code.Cgt or Code.Cgt_Un or
        Code.Ldlen or Code.Ldelem_Any or Code.Ldelem_I4 or Code.Ldelem_U4 or Code.Ldelem_R4 or Code.Ldelem_R8 or Code.Ldelem_Ref or
        Code.Ldind_I4 or Code.Ldind_U4 or Code.Ldind_R4 or Code.Ldind_R8 or Code.Ldind_Ref or Code.Ldobj or Code.Box or Code.Unbox or Code.Unbox_Any or
        Code.Castclass or Code.Isinst;
    internal static PrivateResult InspectReturn(MethodDefinition m,int index,AssemblyDefinition core,bool ehConservative=false){
        PrivateOperand[] operands=Array.Empty<PrivateOperand>();
        var row=Inspect(Array.Empty<string>(),m,index,null,core,null,x=>operands=x,false,ehConservative,true);
        return new(row.Status,operands);
    }
    internal static PrivateResult InspectCallContext(MethodDefinition m,int index,MethodReference call,AssemblyDefinition core,bool ehConservative=false){
        PrivateOperand[] operands=Array.Empty<PrivateOperand>();PrivateOperand? receiver=null;
        var row=Inspect(Array.Empty<string>(),m,index,call,core,null,x=>operands=x,false,ehConservative,false,x=>receiver=x);
        return new(row.Status,operands,receiver);
    }
    internal static PrivateResult InspectStore(MethodDefinition m,int index,FieldReference store,AssemblyDefinition core,bool localOnly=false,bool ehConservative=false){
        PrivateOperand[] operands=Array.Empty<PrivateOperand>();
        var row=Inspect(Array.Empty<string>(),m,index,null,core,store,x=>operands=x,localOnly,ehConservative);
        return new(row.Status,operands);
    }
    internal static PrivateResult InspectCall(MethodDefinition m,int index,MethodReference call,AssemblyDefinition core,bool localOnly=false,bool ehConservative=false){
        PrivateOperand[] operands=Array.Empty<PrivateOperand>();
        var row=Inspect(Array.Empty<string>(),m,index,call,core,null,x=>operands=x,localOnly,ehConservative);
        return new(row.Status,operands);
    }
    internal static Row Inspect(string[] slots,MethodDefinition m,int target,MethodReference? expected,AssemblyDefinition core,
        FieldReference? expectedStore=null,Action<PrivateOperand[]>? capture=null,bool localOnly=false,bool ehConservative=false,
        bool returnSite=false,Action<PrivateOperand>? captureReceiver=null,Instruction? expectedInput=null) {
        Row Fail(string reason,int n=0,int j=0)=>new(slots,reason,n,j,Array.Empty<Operand>());
        // The existing whole-body analysis remains unchanged. The optional
        // site-local mode never treats exception handlers as ordinary edges.
        // It starts with unknown incoming stack/locals at an actual block
        // boundary and proves only operands constructed within that block.
        if(!m.HasBody||(!localOnly&&(m.Body.Instructions.Count>4096||m.Body.Variables.Count>256||
            (!ehConservative&&m.Body.ExceptionHandlers.Count!=0))))
            return Fail("body_unsupported");
        if(ehConservative&&(localOnly||capture==null||m.Body.ExceptionHandlers.Count>64))
            return Fail("eh_mode_budget");
        if(localOnly&&(capture==null||m.Body.Instructions.Count>65536||m.Body.Variables.Count>2048||m.Body.ExceptionHandlers.Count>1024))
            return Fail("local_body_budget");
        var il=m.Body.Instructions;
        if(target<0||target>=il.Count)return Fail("site_unresolved");
        TypeReference[] types;
        int receiverSlots;
        if(expectedInput!=null){
            if(expectedStore!=null||expected!=null||returnSite||capture==null||il[target]!=expectedInput||
                (!TraceInstruction(expectedInput.OpCode.Code)&&expectedInput.OpCode.Code is not(Code.Stelem_I4 or Code.Stelem_Any))||
                expectedInput.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj||
                !Count(expectedInput.OpCode.StackBehaviourPop.ToString(),"Pop0",out int n))
                return Fail("site_unresolved");
            types=Enumerable.Repeat<TypeReference>(m.Module.TypeSystem.Object,n).ToArray();receiverSlots=0;
        }else if(returnSite){
            if(expectedStore!=null||expected!=null||capture==null||il[target].OpCode.Code!=Code.Ret||
                m.ReturnType.MetadataType!=MetadataType.Int32)return Fail("site_unresolved");
            types=new[]{m.ReturnType};receiverSlots=0;
        }else if(expectedStore!=null){
            if(expected!=null||capture==null||il[target].OpCode.Code is not(Code.Stfld or Code.Stsfld)||
                il[target].Operand!=expectedStore||expectedStore.FieldType.MetadataType!=MetadataType.Int32)
                return Fail("site_unresolved");
            types=new[]{expectedStore.FieldType};receiverSlots=il[target].OpCode.Code==Code.Stfld?1:0;
        }else{
            if(expected==null||il[target].OpCode.Code is not(Code.Newobj or Code.Call or Code.Callvirt)||il[target].Operand!=expected)
                return Fail("site_unresolved");
            types=expected.Parameters.Select(x=>x.ParameterType).ToArray();
            receiverSlots=capture!=null&&expected.HasThis&&il[target].OpCode.Code!=Code.Newobj?1:0;
        }
        var indices=il.Select((x,i)=>(x,i)).ToDictionary(x=>x.x,x=>x.i);
        int start=0;
        if(localOnly){
            var entries=new HashSet<Instruction>();
            foreach(var op in il){
                if(op.Operand is Instruction branch)entries.Add(branch);
                else if(op.Operand is Instruction[] branches)foreach(var t in branches)entries.Add(t);
            }
            foreach(var eh in m.Body.ExceptionHandlers)
                foreach(var t in new[]{eh.TryStart,eh.TryEnd,eh.HandlerStart,eh.HandlerEnd,eh.FilterStart})
                    if(t!=null)entries.Add(t);
            for(int k=0;k<=target;k++){
                if(entries.Contains(il[k]))start=k;
                if(k<target&&(il[k].OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw||
                    il[k].OpCode.Code is Code.Leave or Code.Leave_S or Code.Endfinally or Code.Endfilter or Code.Jmp))start=k+1;
            }
            if(target-start>1024)return Fail("local_block_budget");
        }
        var succ=new int[il.Count][];var pred=Enumerable.Range(0,il.Count).Select(_=>new List<int>()).ToArray();
        for(int i=0;i<il.Count;i++) {
            if(localOnly){
                succ[i]=i>=start&&i<target?new[]{i+1}:Array.Empty<int>();
                foreach(int k in succ[i])pred[k].Add(i);
                continue;
            }
            var op=il[i];var s=new List<int>();
            if(op.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch) {
                if(op.Operand is Instruction x&&indices.TryGetValue(x,out int k))s.Add(k);
                else if(op.Operand is Instruction[] xs) {foreach(var b in xs){if(!indices.TryGetValue(b,out int v))return Fail("cfg_unresolved");s.Add(v);}}
                else return Fail("cfg_unresolved");
            }
            if(op.OpCode.FlowControl is not(FlowControl.Branch or FlowControl.Return or FlowControl.Throw)&&
                (!ehConservative||op.OpCode.Code is not(Code.Endfinally or Code.Endfilter))&&i+1<il.Count)s.Add(i+1);
            succ[i]=s.Distinct().ToArray();foreach(int k in succ[i])pred[k].Add(i);
        }
        var relevant=new HashSet<int>{target};var backward=new Queue<int>();backward.Enqueue(target);
        while(backward.Count>0)foreach(int p in pred[backward.Dequeue()])if(relevant.Add(p))backward.Enqueue(p);
        int joins=relevant.Count(i=>pred[i].Count(relevant.Contains)>1);
        // Conservative exception-region entry roots: no source locals or
        // exception objects are treated as known. A leave may run finally
        // handlers; erase local provenance on its continuation. This is an
        // overapproximation, not execution of handlers or a full EH CFG.
        var roots=new Dictionary<int,int>{{start,0}};
        if(ehConservative){
            bool Root(Instruction? ins,int height){
                if(ins==null||!indices.TryGetValue(ins,out int k))return false;
                if(roots.TryGetValue(k,out int prior))return prior==height;
                roots[k]=height;return true;
            }
            foreach(var eh in m.Body.ExceptionHandlers){
                int stack=eh.HandlerType is ExceptionHandlerType.Catch or ExceptionHandlerType.Filter?1:0;
                if(!Root(eh.HandlerStart,stack))return Fail("eh_root_unresolved",relevant.Count,joins);
                if(eh.HandlerType==ExceptionHandlerType.Filter&&!Root(eh.FilterStart,1))
                    return Fail("eh_root_unresolved",relevant.Count,joins);
            }
        }
        if(!roots.Keys.Any(relevant.Contains))return Fail("entry_unreachable",relevant.Count,joins);
        var addressed=il.Where(i=>i.OpCode.Code is Code.Ldloca or Code.Ldloca_S).Select(Local).ToHashSet();
        bool argsMutable=il.Any(i=>i.OpCode.Code is Code.Starg or Code.Starg_S or Code.Ldarga or Code.Ldarga_S);
        var frames=roots.Where(x=>relevant.Contains(x.Key)).ToDictionary(x=>x.Key,x=>
            new Frame(Enumerable.Repeat(Unknown,x.Value).ToArray(),Enumerable.Repeat(Unknown,m.Body.Variables.Count).ToArray()));
        var pending=new Queue<int>(frames.Keys);
        int steps=0;
        while(pending.Count>0) {
            if(++steps>200000)return Fail("analysis_budget",relevant.Count,joins);
            int i=pending.Dequeue();var frame=frames[i];
            var s=frame.Stack.ToList();var locals=(V[])frame.Locals.Clone();var op=il[i];
            bool Pop(int n,out V[] a) {
                a=Array.Empty<V>();if(n<0||n>256)return false;
                if(n>s.Count){
                    if(!localOnly)return false;
                    // Missing lower slots are unknown, never invented literals.
                    // Top operands with local provenance are still sound.
                    s.InsertRange(0,Enumerable.Repeat(Unknown,n-s.Count));
                }
                a=s.GetRange(s.Count-n,n).ToArray();s.RemoveRange(s.Count-n,n);return true;
            }
            // The requested operand is measured BEFORE its store/call. For
            // terminal target sites the instruction itself need not be modeled.
            // Keep the existing no-EH public analyzer behavior unchanged.
            if((ehConservative||returnSite||captureReceiver!=null||expectedInput!=null)&&i==target&&!succ[i].Any(relevant.Contains))continue;
            if(op.OpCode.Code is Code.Calli or Code.Jmp||
                !ehConservative&&(op.OpCode.Code is Code.Leave or Code.Leave_S or Code.Endfinally)||
                localOnly&&(op.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw||
                    op.OpCode.Code is Code.Endfilter or Code.Tail or Code.Constrained or Code.Readonly or Code.Volatile or Code.Unaligned))
                return Fail("instruction_unsupported",relevant.Count,joins);
            if(ehConservative&&(op.OpCode.Code is Code.Leave or Code.Leave_S)){
                s.Clear();Array.Fill(locals,Unknown);
            }
            else if(ehConservative&&(op.OpCode.Code is Code.Endfinally or Code.Endfilter)){
                // Continuations are covered by unknown-local leave edges.
                if(succ[i].Any(relevant.Contains))return Fail("eh_continuation_unresolved",relevant.Count,joins);
                continue;
            }
            else if(Lit(op) is int n)s.Add(new("constant",n));
            else if(op.OpCode.Code==Code.Nop){}
            else if(op.OpCode.Code==Code.Ldnull)s.Add(new("null",ReferenceOrigin:capture!=null?"null":null));
            else if(Arg(m,op) is int arg&&arg>=0){
                int k=arg-(m.HasThis?1:0);
                if(!argsMutable&&k>=0&&k<m.Parameters.Count){
                    var t=m.Parameters[k].ParameterType;
                    s.Add(NumberType(t,core)?new("numeric_argument",ArgumentIndex:capture!=null&&t.MetadataType==MetadataType.Int32?k:null):
                        capture!=null?new("unknown",ReferenceOrigin:"argument",ReferenceArgumentIndex:k):Unknown);
                }else s.Add(capture!=null&&!argsMutable&&m.HasThis&&arg==0?new("unknown",ReferenceOrigin:"this"):Unknown);
            }
            else if(Load(op)) {int k=Local(op);if(k<0||k>=locals.Length)return Fail("instruction_unsupported",relevant.Count,joins);s.Add(locals[k]);}
            else if(Save(op)) {int k=Local(op);if(k<0||k>=locals.Length||!Pop(1,out var a))return Fail("stack_unresolved",relevant.Count,joins);locals[k]=addressed.Contains(k)?Unknown:a[0];}
            else if(op.OpCode.Code is Code.Ldloca or Code.Ldloca_S) {int k=Local(op);if(k>=0&&k<locals.Length)locals[k]=Unknown;s.Add(Unknown);}
            else if(op.OpCode.Code==Code.Dup) {if(!Pop(1,out var a))return Fail("stack_unresolved",relevant.Count,joins);s.Add(a[0]);s.Add(a[0]);}
            else if(op.OpCode.Code is Code.Ldfld or Code.Ldsfld) {
                if(op.OpCode.Code==Code.Ldfld&&!Pop(1,out _))return Fail("stack_unresolved",relevant.Count,joins);
                if(op.Operand is FieldReference f){
                    s.Add(NumberType(f.FieldType,core)?new("numeric_field",SourceSites:capture!=null?Site(i):null):
                        capture!=null?new("unknown",SourceSites:Site(i),ReferenceOrigin:"field"):Unknown);
                }else s.Add(Unknown);
            }
            else if(op.OpCode.Code==Code.Newarr){
                if(!Pop(1,out _))return Fail("stack_unresolved",relevant.Count,joins);
                s.Add(capture!=null?new("unknown",SourceSites:Site(i),ReferenceOrigin:"array_allocation"):Unknown);
            }
            else if(op.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj){
                if(op.Operand is not MethodReference call)return Fail("instruction_unsupported",relevant.Count,joins);
                bool ctor=op.OpCode.Code==Code.Newobj;
                if(!Pop(call.Parameters.Count+(call.HasThis&&!ctor?1:0),out _))return Fail("stack_unresolved",relevant.Count,joins);
                if(ctor||call.ReturnType.FullName!="System.Void")s.Add(!ctor&&NumberType(call.ReturnType,core)?
                    new("numeric_call",SourceSites:capture!=null?Site(i):null):
                    capture!=null?new("unknown",SourceSites:Site(i),ReferenceOrigin:ctor?"newobj":"call"):Unknown);
            }
            else if(op.OpCode.Code is Code.Add or Code.Sub or Code.Mul or Code.And or Code.Or or Code.Xor or Code.Shl or Code.Shr or Code.Shr_Un or Code.Div or Code.Rem or Code.Ceq or Code.Clt or Code.Cgt) {
                if(!Pop(2,out var a))return Fail("stack_unresolved",relevant.Count,joins);s.Add(Calc(op.OpCode.Code,a[0],a[1]));
            }
            else if(op.OpCode.Code is Code.Conv_I4 or Code.Conv_U4) {
                if(!Pop(1,out var a))return Fail("stack_unresolved",relevant.Count,joins);s.Add(Values(a[0])!=null?a[0]:new("numeric_expression"));
            }
            else {
                if(!Count(op.OpCode.StackBehaviourPop.ToString(),"Pop0",out int pops)||!Count(op.OpCode.StackBehaviourPush.ToString(),"Push0",out int pushes))
                    return Fail("instruction_unsupported",relevant.Count,joins);
                if(!Pop(pops,out _))return Fail("stack_unresolved",relevant.Count,joins);
                for(int j=0;j<pushes;j++)s.Add(Unknown);
            }
            if(capture!=null&&s.Count!=0&&TraceInstruction(op.OpCode.Code)&&
                !((op.OpCode.Code is Code.Call or Code.Callvirt)&&op.Operand is MethodReference mc&&mc.ReturnType.MetadataType==MetadataType.Void)){
                // Loads from locals retain their actual incoming producer.
                // If it is unknown, the load itself is a bounded unresolved leaf.
                if(!Load(op)||s[^1].TraceSites==null)s[^1]=s[^1] with {TraceSites=Site(i)};
            }
            if(s.Count>256)return Fail("analysis_budget",relevant.Count,joins);
            var next=new Frame(s.ToArray(),locals);
            foreach(int k in succ[i].Where(relevant.Contains)){
                if(!frames.TryGetValue(k,out var prior)){frames[k]=next;pending.Enqueue(k);continue;}
                if(prior.Stack.Length!=next.Stack.Length)return Fail("stack_merge_mismatch",relevant.Count,joins);
                var merged=new Frame(prior.Stack.Zip(next.Stack,Merge).ToArray(),prior.Locals.Zip(next.Locals,Merge).ToArray());
                if(!prior.Stack.SequenceEqual(merged.Stack)||!prior.Locals.SequenceEqual(merged.Locals)){frames[k]=merged;pending.Enqueue(k);}
            }
        }
        if(!frames.TryGetValue(target,out var at)||at.Stack.Length<types.Length+receiverSlots)
            return Fail("site_unreachable",relevant.Count,joins);
        var vals=at.Stack.Skip(at.Stack.Length-types.Length).ToArray();
        capture?.Invoke(vals.Select(Private).ToArray());
        if(captureReceiver!=null&&receiverSlots==1)captureReceiver(Private(at.Stack[at.Stack.Length-types.Length-1]));
        var ops=vals.Select((v,i)=>{
            var a=Values(v);
            if(a==null||a.Any(n=>n< -1||n>65536))return new Operand(a==null?v.Kind:"unknown",Array.Empty<int>(),Array.Empty<string>());
            return new Operand(v.Kind,a,a.Select(n=>EnumName(types[i],n,core)).ToArray());
        }).ToArray();
        return new(slots,localOnly?"local_block_observed":ehConservative?"eh_conservative_observed":"bounded_alternatives",relevant.Count,joins,ops);
    }
    internal static void SelfTest(){
        using var core=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("UnityEngine.CoreModule",new Version(1,0,0,0)),"UnityEngine.CoreModule",ModuleKind.Dll);
        using var game=ModuleDefinition.CreateModule("Synthetic",ModuleKind.Dll);
        var t=new TypeDefinition("Synthetic","Owner",TypeAttributes.Public,game.TypeSystem.Object);game.Types.Add(t);
        var ctor=new MethodReference(".ctor",game.TypeSystem.Void,t){HasThis=true};ctor.Parameters.Add(new ParameterDefinition(game.TypeSystem.Int32));
        MethodDefinition M(params Instruction[] il){var m=new MethodDefinition("M"+t.Methods.Count,MethodAttributes.Public|MethodAttributes.Static,game.TypeSystem.Void);t.Methods.Add(m);m.Parameters.Add(new ParameterDefinition(game.TypeSystem.Int32));m.Body.Variables.Add(new VariableDefinition(game.TypeSystem.Int32));foreach(var i in il)m.Body.Instructions.Add(i);return m;}
        Instruction N(int n)=>Instruction.Create(OpCodes.Ldc_I4,n);
        Instruction C()=>Instruction.Create(OpCodes.Newobj,ctor);
        Instruction P()=>Instruction.Create(OpCodes.Pop);
        Instruction R()=>Instruction.Create(OpCodes.Ret);
        Row I(MethodDefinition m,Instruction c)=>Inspect(new[]{"slot"},m,m.Body.Instructions.IndexOf(c),ctor,core);
        void Need(bool b){if(!b)throw new InvalidOperationException("allocation_finite_control");}
        var c=C();Need(I(M(N(4),N(8),Instruction.Create(OpCodes.Mul),c,P(),R()),c).Operands.Single().Values.SequenceEqual(new[]{32}));
        c=C();var alt=N(64);var join=Instruction.Create(OpCodes.Nop);
        var both=M(Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Brtrue,alt),N(64),Instruction.Create(OpCodes.Br,join),alt,join,c,P(),R());
        Need(I(both,c).Operands.Single().Values.SequenceEqual(new[]{64})&&I(both,c).JoinInstructions>=1);
        alt.OpCode=OpCodes.Ldc_I4;alt.Operand=32;
        Need(I(both,c).Operands.Single().Values.SequenceEqual(new[]{32,64}));
        c=C();join=Instruction.Create(OpCodes.Ldloc_0);
        Need(I(M(N(128),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Br,join),join,c,P(),R()),c).Operands.Single().Values.SequenceEqual(new[]{128}));
        c=C();Need(I(M(Instruction.Create(OpCodes.Ldarg_0),c,P(),R()),c).Operands.Single().Origin=="numeric_argument");
        c=C();Need(I(M(c,P(),R()),c).Status=="stack_unresolved");
        c=C();alt=N(1);join=Instruction.Create(OpCodes.Nop);
        Need(I(M(Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Brtrue,alt),N(1),N(2),Instruction.Create(OpCodes.Br,join),alt,join,c,P(),R()),c).Status=="stack_merge_mismatch");
        c=C();var address=Instruction.Create(OpCodes.Ldloca_S,new VariableDefinition(game.TypeSystem.Int32));
        var addrMethod=M(N(64),Instruction.Create(OpCodes.Stloc_0),address,P(),Instruction.Create(OpCodes.Ldloc_0),c,P(),R());
        address.Operand=addrMethod.Body.Variables[0];
        Need(I(addrMethod,c).Operands.Single().Values.Length==0);
        Need(Values(Merge(new V("constant",3),Unknown))==null);
        Need(Values(Merge(Set(Enumerable.Range(0,8)),new V("constant",8)))==null);
        Need(Values(Calc(Code.Mul,Set(new[]{2,4}),new V("constant",8)))!.SequenceEqual(new[]{16,32}));
        Need(Values(Calc(Code.Div,new V("constant",64),Set(new[]{0,2})))==null);
        var field=new FieldDefinition("AuthoredInt",FieldAttributes.Public|FieldAttributes.Static,game.TypeSystem.Int32);t.Fields.Add(field);
        var st=Instruction.Create(OpCodes.Stsfld,field);
        var sm=M(Instruction.Create(OpCodes.Ldarg_0),st,R());
        var sa=InspectStore(sm,1,field,core);
        Need(sa.Status=="bounded_alternatives"&&sa.Operands.Single().ArgumentIndex==0&&sa.Operands.Single().Values.Length==0);
        st=Instruction.Create(OpCodes.Stsfld,field);sm=M(N(256),st,R());
        Need(InspectStore(sm,1,field,core).Operands.Single().Values.SequenceEqual(new[]{256}));
        var direct=Instruction.Create(OpCodes.Call,sm);var caller=M(N(512),direct,R());
        Need(InspectCall(caller,1,sm,core).Operands.Single().Values.SequenceEqual(new[]{512}));
        Need(InspectStore(caller,1,field,core).Status=="site_unresolved");
        // Same-block proof with real EH boundaries and a separate whole-body
        // refusal. This fixture is authored and never executes the IL.
        var ehStore=Instruction.Create(OpCodes.Stsfld,field);
        var tryStart=Instruction.Create(OpCodes.Ldarg_0);
        var ehEnd=R();var handlerStart=P();var leave=Instruction.Create(OpCodes.Leave,ehEnd);
        var ehMethod=M(tryStart,ehStore,Instruction.Create(OpCodes.Leave,ehEnd),handlerStart,leave,ehEnd);
        ehMethod.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Catch){
            TryStart=tryStart,TryEnd=handlerStart,HandlerStart=handlerStart,HandlerEnd=ehEnd,CatchType=game.TypeSystem.Object});
        Need(InspectStore(ehMethod,1,field,core).Status=="body_unsupported");
        var ehLocal=InspectStore(ehMethod,1,field,core,true);
        Need(ehLocal.Status=="local_block_observed"&&ehLocal.Operands.Single().ArgumentIndex==0);
        var jump=Instruction.Create(OpCodes.Nop);var bs=Instruction.Create(OpCodes.Stsfld,field);
        var split=M(N(256),Instruction.Create(OpCodes.Br,jump),jump,bs,R());
        Need(InspectStore(split,3,field,core,true).Status=="site_unreachable");
        var target=Instruction.Create(OpCodes.Stsfld,field);
        var directBlock=M(N(256),target,R());
        Need(InspectStore(directBlock,1,field,core,true).Operands.Single().Values.SequenceEqual(new[]{256}));
        var conservative=InspectStore(ehMethod,1,field,core,false,true);
        Need(conservative.Status=="eh_conservative_observed"&&conservative.Operands.Single().ArgumentIndex==0);
        // A local set on both ordinary branches is retained at a store
        // across a block boundary; an EH continuation cannot invent it.
        var choose=Instruction.Create(OpCodes.Ldarg_0);var setB=N(512);var load=Instruction.Create(OpCodes.Ldloc_0);
        var joinedStore=Instruction.Create(OpCodes.Stsfld,field);
        var handler2=P();var end2=R();
        var joined=M(choose,Instruction.Create(OpCodes.Brtrue,setB),N(256),Instruction.Create(OpCodes.Stloc_0),
            Instruction.Create(OpCodes.Br,load),setB,Instruction.Create(OpCodes.Stloc_0),load,joinedStore,
            Instruction.Create(OpCodes.Leave,end2),handler2,Instruction.Create(OpCodes.Leave,end2),end2);
        joined.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Catch){
            TryStart=choose,TryEnd=handler2,HandlerStart=handler2,HandlerEnd=end2,CatchType=game.TypeSystem.Object});
        Need(InspectStore(joined,8,field,core,false,true).Operands.Single().Values.SequenceEqual(new[]{256,512}));
        Need(InspectStore(joined,8,field,core,true).Operands.Single().Values.Length==0);
        var enter=N(256);var afterLeave=Instruction.Create(OpCodes.Ldloc_0);var afterStore=Instruction.Create(OpCodes.Stsfld,field);
        var fin=Instruction.Create(OpCodes.Endfinally);
        var leaveBody=M(enter,Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Leave,afterLeave),fin,afterLeave,afterStore,R());
        leaveBody.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Finally){
            TryStart=enter,TryEnd=fin,HandlerStart=fin,HandlerEnd=afterLeave});
        var left=InspectStore(leaveBody,5,field,core,false,true);
        Need(left.Status=="eh_conservative_observed"&&left.Operands.Single().Values.Length==0);
        var producer=new MethodDefinition("AuthoredProducer",MethodAttributes.Public|MethodAttributes.Static,game.TypeSystem.Int32);t.Methods.Add(producer);
        producer.Body.Instructions.Add(N(512));producer.Body.Instructions.Add(R());
        var callProducer=Instruction.Create(OpCodes.Call,producer);var storeProducer=Instruction.Create(OpCodes.Stsfld,field);
        var sourceBody=M(callProducer,storeProducer,R());
        var producerOperand=InspectStore(sourceBody,1,field,core).Operands.Single();
        Need(producerOperand.Origin=="numeric_call"&&producerOperand.SourceSites.SequenceEqual(new[]{0}));
        Need(InspectReturn(producer,1,core).Operands.Single().Values.SequenceEqual(new[]{512}));
        var altCall=Instruction.Create(OpCodes.Call,producer);var joinCall=Instruction.Create(OpCodes.Stsfld,field);
        var twoCalls=M(Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Brtrue,altCall),
            Instruction.Create(OpCodes.Call,producer),Instruction.Create(OpCodes.Br,joinCall),altCall,joinCall,R());
        Need(InspectStore(twoCalls,5,field,core).Operands.Single().SourceSites.SequenceEqual(new[]{2,4}));
        var recvMethod=new MethodDefinition("AuthoredReceiver",MethodAttributes.Public,game.TypeSystem.Int32);t.Methods.Add(recvMethod);
        recvMethod.Body.Instructions.Add(N(256));recvMethod.Body.Instructions.Add(R());
        var rc=Instruction.Create(OpCodes.Call,recvMethod);
        var referenceCaller=M(Instruction.Create(OpCodes.Ldarg_0),rc,P(),R());
        referenceCaller.Parameters[0].ParameterType=t;
        Need(InspectCallContext(referenceCaller,1,recvMethod,core).Receiver?.ReferenceArgumentIndex==0);
        var fl=Instruction.Create(OpCodes.Ldc_R4,17.5f);var cv=Instruction.Create(OpCodes.Conv_I4);
        var stTrace=Instruction.Create(OpCodes.Stsfld,field);
        var tr=M(fl,cv,stTrace,R());
        Need(InspectStore(tr,2,field,core).Operands.Single().TraceSites.SequenceEqual(new[]{1}));
        var inp=InspectInputs(tr,1,cv,core);
        Need(inp.Status=="bounded_alternatives"&&inp.Operands.Single().TraceSites.SequenceEqual(new[]{0}));
        Need(InspectInputs(tr,0,fl,core).Operands.Length==0);
        Need(InspectInputs(tr,0,cv,core).Status=="site_unresolved");
        Console.WriteLine("GT_MEMBER_PRIVATE_INPUT_TRACE_CONTROLS_PASS");
        Console.WriteLine("GT_MEMBER_NUMERIC_SOURCE_SITE_CONTROLS_PASS");
        Console.WriteLine("GT_MEMBER_EH_CONSERVATIVE_CONTROLS_PASS");
        Console.WriteLine("GT_MEMBER_SITE_LOCAL_EH_CONTROLS_PASS");
        Console.WriteLine("GT_MEMBER_FINITE_STORE_CALL_CONTROLS_PASS");
        Console.WriteLine("GT_SPECTRUM_ALLOCATION_FINITE_12_CONTROLS_PASS");
    }
}
