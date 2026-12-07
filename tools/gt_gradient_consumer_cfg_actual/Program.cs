using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

// Static metadata and IL only. Never load or execute the original managed code.
static class Program {
    static void Need(bool ok) { if(!ok)throw new InvalidDataException("GT_IL_CONTRACT"); }
    static string S(JsonElement e,string n)=>e.GetProperty(n).GetString()??throw new InvalidDataException("GT_IL_QUERY");
    static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> roots) {
        foreach(var t in roots) { yield return t; foreach(var n in Types(t.NestedTypes))yield return n; }
    }
    static bool Read(Code c)=>c is Code.Ldfld or Code.Ldsfld;
    static bool Write(Code c)=>c is Code.Stfld or Code.Stsfld;
    static bool Address(Code c)=>c is Code.Ldflda or Code.Ldsflda;
    static bool Call(Code c)=>c is Code.Call or Code.Callvirt;
    static string TypeName(string ns,string cls)=>ns.Length==0?cls:ns+"."+cls;
    static (Guid,int) Id(FieldDefinition f)=>(f.Module.Mvid,f.MetadataToken.ToInt32());
    static (Guid,int) IdM(MethodDefinition m)=>(m.Module.Mvid,m.MetadataToken.ToInt32());
    static bool ExactType(TypeReference t,TypeDefinition d) {
        try { var v=t.Resolve();return v!=null&&v.Module.Mvid==d.Module.Mvid&&v.MetadataToken==d.MetadataToken; }
        catch(AssemblyResolutionException){return false;}catch(ResolutionException){return false;}
    }
    sealed class PinnedResolver : IAssemblyResolver {
        readonly string dir;
        readonly Dictionary<string,(long Size,string Sha)> pins;
        readonly Dictionary<string,AssemblyDefinition> opened=new(StringComparer.Ordinal);
        public PinnedResolver(string dir,JsonElement p) {
            this.dir=dir;pins=p.EnumerateObject().ToDictionary(x=>x.Name,x=>(x.Value[0].GetInt64(),x.Value[1].GetString()!),StringComparer.Ordinal);
            Need(pins.Count==151&&pins.Keys.All(x=>Path.GetFileName(x)==x&&x.EndsWith(".dll",StringComparison.Ordinal)));
            Verify();
        }
        public void Verify() {
            foreach(var (name,pin) in pins) {
                string p=Path.Combine(dir,name);
                using var f=File.OpenRead(p);Need(f.Length==pin.Size&&Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant()==pin.Sha);
            }
        }
        public AssemblyDefinition Open(string file) {
            Need(pins.ContainsKey(file));
            if(opened.TryGetValue(file,out var existing))return existing;
            var a=AssemblyDefinition.ReadAssembly(Path.Combine(dir,file),new ReaderParameters{AssemblyResolver=this,ReadingMode=ReadingMode.Deferred,InMemory=true});
            Need(a.Name.Name+".dll"==file&&a.Modules.Count==1);
            opened.Add(file,a);return a;
        }
        public AssemblyDefinition Resolve(AssemblyNameReference name)=>Resolve(name,new ReaderParameters());
        public AssemblyDefinition Resolve(AssemblyNameReference name,ReaderParameters parameters) {
            string file=name.Name+".dll";
            if(!pins.ContainsKey(file))throw new AssemblyResolutionException(name);
            var a=Open(file);
            if(!String.Equals(a.Name.FullName,name.FullName,StringComparison.Ordinal))throw new AssemblyResolutionException(name);
            return a;
        }
        public void Dispose(){foreach(var a in opened.Values)a.Dispose();}
    }
    static TypeDefinition UniqueType(AssemblyDefinition a,string ns,string cls) {
        var hits=Types(a.MainModule.Types).Where(t=>t.Namespace==ns&&t.Name==cls&&!t.IsNested).ToArray();
        Need(hits.Length==1);return hits[0];
    }
    static FieldDefinition UniqueField(TypeDefinition t,string name) {
        var fs=t.Fields.Where(f=>f.Name==name).ToArray();Need(fs.Length==1&&!fs[0].IsStatic);return fs[0];
    }
    static FieldDefinition? ResolveField(FieldReference f) {
        try{return f.Resolve();}catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    static MethodDefinition? ResolveMethod(MethodReference m) {
        try{return m.Resolve();}catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    static bool EvalSignature(MethodReference m) => m.Name=="Evaluate"&&m.HasThis&&m.DeclaringType.FullName=="UnityEngine.Gradient"&&m.Parameters.Count==1&&m.Parameters[0].ParameterType.FullName=="System.Single"&&m.ReturnType.FullName=="UnityEngine.Color";
    static HashSet<int> Reach(IEnumerable<int> start,Dictionary<int,HashSet<int>> edges,int maxDepth) {
        var seen=new HashSet<int>(start);var queue=new Queue<(int,int)>(seen.Select(x=>(x,0)));
        while(queue.Count>0){var (m,d)=queue.Dequeue();if(d==maxDepth||!edges.TryGetValue(m,out var next))continue;
            foreach(int n in next)if(seen.Add(n)){Need(seen.Count<=200000);queue.Enqueue((n,d+1));}}
        return seen;
    }
    sealed class Stats {
        public int Reads,Writes,Addresses;
        public HashSet<int> ReadMethods=new();
    }
    // Bounded backward stack provenance within a basic block only. No
    // merge guesses, cross-block local reaching definitions or virtual dispatch.
    // Kind 0 unknown, 1 other, 2 parameter, 3 exact consumer field, 4 root,
    // 5 exact Gradient[] field, 6 element of parameter/field, 7 integer constant.
    readonly record struct Origin(int Kind,int Consumer=-1,int Array=-1,int Arg=-1,int Index=-1,bool Root=false);
    static readonly Origin Unknown=new(0),Other=new(1);
    static int Fixed(StackBehaviour b,string prefix) {
        string n=b.ToString();
        if(n==prefix+"0")return 0;
        if(n=="PopAll"||!n.StartsWith(prefix,StringComparison.Ordinal))return -1;
        return n.Split('_').Length;
    }
    static (int Pop,int Push) Effect(MethodDefinition m,Instruction i) {
        var op=i.OpCode;
        if(i.Operand is MethodReference mr&&op.Code is Code.Call or Code.Callvirt or Code.Newobj)
            return (mr.Parameters.Count+(mr.HasThis&&op.Code!=Code.Newobj?1:0),op.Code==Code.Newobj||mr.ReturnType.MetadataType!=MetadataType.Void?1:0);
        if(op.Code==Code.Ret)return (m.ReturnType.MetadataType==MetadataType.Void?0:1,0);
        return (Fixed(op.StackBehaviourPop,"Pop"),Fixed(op.StackBehaviourPush,"Push"));
    }
    static HashSet<Instruction> Leaders(MethodDefinition m) {
        var a=m.Body.Instructions;var leaders=new HashSet<Instruction>();
        if(a.Count>0)leaders.Add(a[0]);
        foreach(var i in a){
            if(i.Operand is Instruction target)leaders.Add(target);
            if(i.Operand is Instruction[] targets)foreach(var t in targets)leaders.Add(t);
            if(i.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw)
                if(i.Next!=null)leaders.Add(i.Next);
        }
        foreach(var e in m.Body.ExceptionHandlers){
            foreach(var p in new[]{e.TryStart,e.TryEnd,e.HandlerStart,e.HandlerEnd,e.FilterStart})if(p!=null)leaders.Add(p);
        }
        return leaders;
    }
    static int ArgIndex(MethodDefinition m,Instruction i) => i.OpCode.Code switch {
        Code.Ldarg_0=>0,Code.Ldarg_1=>1,Code.Ldarg_2=>2,Code.Ldarg_3=>3,
        Code.Ldarg or Code.Ldarg_S when i.Operand is ParameterDefinition p=>p.Index+(m.HasThis?1:0),_=>-1};
    static int Local(Instruction i) => i.OpCode.Code switch {
        Code.Ldloc_0 or Code.Stloc_0=>0,Code.Ldloc_1 or Code.Stloc_1=>1,Code.Ldloc_2 or Code.Stloc_2=>2,Code.Ldloc_3 or Code.Stloc_3=>3,
        Code.Ldloc or Code.Ldloc_S or Code.Stloc or Code.Stloc_S or Code.Ldloca or Code.Ldloca_S when i.Operand is VariableDefinition v=>v.Index,_=>-1};
    static bool LoadLocal(Code c)=>c is Code.Ldloc or Code.Ldloc_S or Code.Ldloc_0 or Code.Ldloc_1 or Code.Ldloc_2 or Code.Ldloc_3;
    static bool StoreLocal(Code c)=>c is Code.Stloc or Code.Stloc_S or Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3;
    static int Constant(Instruction i)=>i.OpCode.Code switch {
        Code.Ldc_I4_0=>0,Code.Ldc_I4_1=>1,Code.Ldc_I4_2=>2,
        Code.Ldc_I4 when i.Operand is int n&&n>=0&&n<=2=>n,
        Code.Ldc_I4_S when i.Operand is sbyte n&&n>=0&&n<=2=>n,_=>-1};

    // Source-free staged extension. Admit only bounded reachable acyclic CFGs
    // without EH, stack-height conflicts or unmodelled transfers. This proves
    // static origin categories, not object identity, values or runtime paths.
    sealed class Cfg {
        public readonly Dictionary<Instruction,int> Height=new();
        public readonly Dictionary<Instruction,List<Instruction>> Pred=new();
        public static Cfg? Build(MethodDefinition m) {
            var a=m.Body.Instructions;
            if(a.Count==0||a.Count>4096||m.Body.ExceptionHandlers.Count!=0)return null;
            var all=a.ToHashSet();var g=new Cfg();var work=new Queue<Instruction>();
            g.Height.Add(a[0],0);work.Enqueue(a[0]);
            while(work.Count>0){
                var i=work.Dequeue();var c=i.OpCode.Code;
                if(c is Code.Leave or Code.Leave_S or Code.Jmp or Code.Endfinally or Code.Endfilter or Code.Calli)return null;
                var (pop,push)=Effect(m,i);int height=g.Height[i];
                if(pop<0||push<0||height<pop||height-pop+push>128)return null;
                int after=height-pop+push;var next=new List<Instruction>();
                switch(i.OpCode.FlowControl){
                    case FlowControl.Branch:
                        if(c is not (Code.Br or Code.Br_S)||i.Operand is not Instruction target)return null;
                        next.Add(target);break;
                    case FlowControl.Cond_Branch:
                        if(i.Next==null)return null;
                        next.Add(i.Next);
                        if(i.Operand is Instruction t)next.Add(t);
                        else if(c==Code.Switch&&i.Operand is Instruction[] ts)next.AddRange(ts);
                        else return null;
                        break;
                    case FlowControl.Return:
                    case FlowControl.Throw:
                        if(after!=0||c is not (Code.Ret or Code.Throw or Code.Rethrow))return null;
                        break;
                    case FlowControl.Next:
                    case FlowControl.Call:
                    case FlowControl.Meta:
                    case FlowControl.Break:
                        if(i.Next==null)return null;
                        next.Add(i.Next);break;
                    default:return null;
                }
                foreach(var n in next.Distinct()){
                    if(!all.Contains(n))return null;
                    if(!g.Pred.TryGetValue(n,out var ps)){ps=new();g.Pred.Add(n,ps);}
                    ps.Add(i);
                    if(g.Height.TryGetValue(n,out int old)){if(old!=after)return null;}
                    else {g.Height.Add(n,after);work.Enqueue(n);}
                }
            }
            // Reject any reachable cycle rather than assume a fixed point.
            var indegree=g.Height.Keys.ToDictionary(i=>i,i=>g.Pred.TryGetValue(i,out var ps)?ps.Count:0);
            var outgoing=g.Height.Keys.ToDictionary(i=>i,_=>new List<Instruction>());
            foreach(var (n,ps) in g.Pred)foreach(var p in ps)outgoing[p].Add(n);
            var ready=new Queue<Instruction>(indegree.Where(x=>x.Value==0).Select(x=>x.Key));int seen=0;
            while(ready.Count>0){var i=ready.Dequeue();seen++;foreach(var n in outgoing[i])if(--indegree[n]==0)ready.Enqueue(n);}
            return seen==g.Height.Count?g:null;
        }
    }
    sealed class Trace {
        readonly MethodDefinition m;
        readonly HashSet<Instruction> leaders;
        readonly Dictionary<(Guid,int),int> consumers,arrays;
        readonly (Guid,int) root;
        readonly HashSet<int> addressed,mutatedArguments;
        readonly Cfg? cfg;
        readonly bool requireCfg;
        int budget;
        public bool CfgAdmitted=>cfg!=null;
        public Trace(MethodDefinition m,Dictionary<(Guid,int),int> consumers,Dictionary<(Guid,int),int> arrays,(Guid,int) root,bool crossBlock=false){
            this.m=m;this.consumers=consumers;this.arrays=arrays;this.root=root;leaders=Leaders(m);
            requireCfg=crossBlock;cfg=crossBlock?Cfg.Build(m):null;
            addressed=m.Body.Instructions.Where(x=>x.OpCode.Code is Code.Ldloca or Code.Ldloca_S).Select(Local).ToHashSet();
            mutatedArguments=m.Body.Instructions.Where(x=>x.OpCode.Code is Code.Starg or Code.Starg_S or Code.Ldarga or Code.Ldarga_S).Where(x=>x.Operand is ParameterDefinition).Select(x=>((ParameterDefinition)x.Operand).Index+(m.HasThis?1:0)).ToHashSet();
        }


        // Multiple predecessors require a stronger contract than a single
        // predecessor. Equal field tokens do not prove equal receiver objects;
        // equal -1 indices do not prove equal array element indices. Only
        // immutable argument categories, known constants and direct parameter
        // elements with known constant index are admitted at a multi-edge join.
        // Even these prove a static origin category, never runtime values.
        static bool Mergeable(Origin x)=>x.Kind switch {
            2=>x.Arg>=0,
            6=>x.Arg>=0&&x.Array<0&&x.Consumer<0&&!x.Root&&x.Index>=0,
            7=>x.Index>=0,
            _=>false};
        bool Spend(int recursion)=>recursion<=32&&--budget>=0;
        Origin Consensus(Instruction entry,Func<Instruction,Origin> read,int recursion){
            if(cfg==null||!Spend(recursion)||!cfg.Pred.TryGetValue(entry,out var preds)||preds.Count==0||preds.Count>32)return Unknown;
            if(preds.Count==1)return read(preds[0]);
            Origin? first=null;
            foreach(var p in preds){
                var value=read(p);
                if(!Mergeable(value)||first.HasValue&&first.Value!=value)return Unknown;
                first=value;
            }
            return first??Unknown;
        }
        Origin Entry(Instruction entry,int depth,int recursion)=>Consensus(entry,p=>{
            var (pop,push)=Effect(m,p);
            if(pop<0||push<0)return Unknown;
            return depth<push?Producer(p,recursion+1):Before(p,depth-push+pop,recursion+1);
        },recursion);
        public Origin Before(Instruction site,int depth,int recursion=0){
            if(recursion==0)budget=8192;
            if(depth<0||depth>128||recursion>24||!Spend(recursion))return Unknown;
            if(requireCfg&&cfg==null)return Unknown;
            if(cfg!=null&&(!cfg.Height.TryGetValue(site,out int height)||depth>=height))return Unknown;
            if(leaders.Contains(site))return Entry(site,depth,recursion+1);
            var p=site.Previous;int scanned=0;
            while(p!=null&&++scanned<=512){
                var (pop,push)=Effect(m,p);
                if(pop<0||push<0)return Unknown;
                if(depth<push)return Producer(p,recursion+1);
                depth=depth-push+pop;
                if(depth>128)return Unknown;
                if(leaders.Contains(p))return Entry(p,depth,recursion+1);
                p=p.Previous;
            }
            return Unknown;
        }
        Origin LocalEntry(Instruction entry,int n,int recursion)=>Consensus(entry,p=>{
            if(StoreLocal(p.OpCode.Code)&&Local(p)==n)return Before(p,0,recursion+1);
            return LocalBefore(p,n,recursion+1);
        },recursion);
        Origin LocalBefore(Instruction site,int n,int recursion){
            if(recursion>24||!Spend(recursion))return Unknown;
            if(leaders.Contains(site))return LocalEntry(site,n,recursion+1);
            int steps=0;
            for(var s=site.Previous;s!=null&&++steps<=512;s=s.Previous){
                if(StoreLocal(s.OpCode.Code)&&Local(s)==n)return Before(s,0,recursion+1);
                if(leaders.Contains(s))return LocalEntry(s,n,recursion+1);
            }
            return Unknown;
        }
        Origin Producer(Instruction p,int recursion){
            if(recursion>24)return Unknown;
            var c=p.OpCode.Code;
            if(c==Code.Dup)return Before(p,0,recursion+1);
            int arg=ArgIndex(m,p);
            if(arg>=0){
                int j=arg-(m.HasThis?1:0);
                if(mutatedArguments.Contains(arg)||j>=m.Parameters.Count||j>=0&&m.Parameters[j].ParameterType.IsByReference)return Unknown;
                return new(2,Arg:arg);
            }
            int k=Constant(p);if(k>=0)return new(7,Index:k);
            if(LoadLocal(c)){
                int n=Local(p);if(n<0||addressed.Contains(n))return Unknown;
                return LocalBefore(p,n,recursion+1);
            }
            if((c is Code.Ldfld or Code.Ldflda)&&p.Operand is FieldReference fr){
                var f=ResolveField(fr);if(f==null)return Unknown;var id=Id(f);
                if(c==Code.Ldfld&&consumers.TryGetValue(id,out int x))return new(3,Consumer:x);
                if(id==root){
                    var recv=Before(p,0,recursion+1);
                    return new(4,Consumer:recv.Kind==3?recv.Consumer:-1,Arg:recv.Kind==2?recv.Arg:-1,Root:true);
                }
                if(c==Code.Ldfld&&arrays.TryGetValue(id,out int a)){
                    var recv=Before(p,0,recursion+1);
                    return new(5,Consumer:recv.Kind==4?recv.Consumer:-1,Array:a,Arg:recv.Kind==4||recv.Kind==2?recv.Arg:-1,Root:recv.Kind==4);
                }
                return Other;
            }
            if(c==Code.Ldelem_Ref){
                var idx=Before(p,0,recursion+1);var a=Before(p,1,recursion+1);
                if(a.Kind==2||a.Kind==5)return new(6,Consumer:a.Consumer,Array:a.Array,Arg:a.Arg,Index:idx.Kind==7?idx.Index:-1,Root:a.Root);
            }
            return Other;
        }
    }
    static bool DirectCall(Instruction i,MethodDefinition dest) => i.OpCode.Code==Code.Call ||
        i.OpCode.Code==Code.Callvirt&&(!dest.IsVirtual||dest.IsFinal||dest.DeclaringType.IsSealed);

    // Immediate producer shape only, not a new dataflow proof. Keep exact
    // resolved type identity separate from a matching type name.
    static bool ExactGradient(TypeReference t,TypeDefinition expected)=>ExactType(t,expected);
    static int ShapeBefore(MethodDefinition m,Instruction site,int depth,TypeDefinition? gradient){
        var leaders=Leaders(m);
        if(depth<0||depth>128||leaders.Contains(site))return 0;
        int steps=0;
        for(var ins=site.Previous;ins!=null&&++steps<=512;ins=ins.Previous){
            var (pop,push)=Effect(m,ins);
            if(pop<0||push<0)return 1;
            if(depth<push){
                var c=ins.OpCode.Code;int arg=ArgIndex(m,ins);
                if(arg>=0){
                    int j=arg-(m.HasThis?1:0);
                    if(j>=0&&j<m.Parameters.Count&&gradient!=null&&ExactGradient(m.Parameters[j].ParameterType,gradient))return 3;
                    return 2;
                }
                if(LoadLocal(c))return 4;
                if(c is Code.Ldfld or Code.Ldsfld){
                    if(ins.Operand is not FieldReference f)return 5;
                    var field=ResolveField(f);
                    return field!=null&&gradient!=null&&ExactGradient(field.FieldType,gradient)?6:5;
                }
                if(Call(c)){
                    if(ins.Operand is not MethodReference mr)return 7;
                    var method=ResolveMethod(mr);
                    return method!=null&&gradient!=null&&ExactGradient(method.ReturnType,gradient)?8:7;
                }
                if(c==Code.Ldelem_Ref)return 9;
                if(c==Code.Newobj)return 10;
                if(c==Code.Dup)return 11;
                return 12;
            }
            depth=depth-push+pop;
            if(depth>128)return 1;
            if(leaders.Contains(ins))return 0;
        }
        return steps>512?1:0;
    }
    static int RejectionShape(MethodDefinition m,bool admitted){
        if(admitted)return 0;
        if(m.Body.Instructions.Count==0||m.Body.Instructions.Count>4096)return 1;
        if(m.Body.ExceptionHandlers.Count!=0)return 2;
        if(m.Body.Instructions.Any(i=>i.OpCode.Code is Code.Leave or Code.Leave_S or Code.Jmp or Code.Endfinally or Code.Endfilter or Code.Calli))return 3;
        // A backward branch is a candidate, not proof of a reachable cycle.
        var positions=m.Body.Instructions.Select((i,n)=>(i,n)).ToDictionary(x=>x.i,x=>x.n);
        if(m.Body.Instructions.Any(i=>i.Operand is Instruction t&&positions.TryGetValue(t,out int n)&&n<=positions[i]||i.Operand is Instruction[] ts&&ts.Any(t=>positions.TryGetValue(t,out int z)&&z<=positions[i])))return 4;
        return 5;
    }

    // Strict scalar and vector signatures. Cecil Resolve() can erase a
    // TypeSpecification, so metadata identity alone is insufficient.
    static bool ScalarGradient(TypeReference t,TypeDefinition g)=>t is not TypeSpecification&&ExactType(t,g);
    static bool VectorGradient(TypeReference t,TypeDefinition g)=>t is ArrayType a&&a.IsVector&&ScalarGradient(a.ElementType,g);
    static Instruction? ImmediateProducer(MethodDefinition m,Instruction site,int depth){
        var leaders=Leaders(m);
        if(depth<0||depth>128||leaders.Contains(site))return null;
        int steps=0;
        for(var ins=site.Previous;ins!=null&&++steps<=512;ins=ins.Previous){
            var (pop,push)=Effect(m,ins);if(pop<0||push<0)return null;
            if(depth<push)return ins;
            depth=depth-push+pop;if(depth>128||leaders.Contains(ins))return null;
        }
        return null;
    }
    static int OriginCategory(Origin x)=>x.Kind switch {
        2=>1,3=>2,4=>3,5=>4,6=>x.Consumer>=0&&x.Array>=0&&x.Root?(x.Index>=0?6:7):5,7=>8,_=>0};

    static TypeDefinition? ResolveType(TypeReference t){
        try{return t.Resolve();}catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    static bool UnityType(TypeDefinition? t,string name)=>t!=null&&t.FullName==name&&t.Module.Assembly.Name.Name is "UnityEngine" or "UnityEngine.CoreModule";
    static bool UnityAttribute(FieldDefinition f,string name)=>f.CustomAttributes.Any(a=>a.AttributeType.FullName==name&&UnityType(ResolveType(a.AttributeType),name));
    // These are only declaration candidates. Nested serializable classes
    // still require a serialized root and an actual typed source occurrence.
    static int OwnerShape(TypeDefinition t){
        bool serializable=t.IsSerializable;
        var visited=new HashSet<(Guid,int)>();
        for(int n=0;n<32;n++){
            if(UnityType(t,"UnityEngine.MonoBehaviour"))return 1;
            if(UnityType(t,"UnityEngine.ScriptableObject"))return 2;
            if(!visited.Add((t.Module.Mvid,t.MetadataToken.ToInt32())))return 4;
            if(t.BaseType==null||t.BaseType.FullName=="System.Object")return serializable?3:0;
            var parent=ResolveType(t.BaseType);if(parent==null)return 4;t=parent;
        }
        return 4;
    }
    static int DeclarationShape(FieldDefinition f){
        if(f.IsStatic||f.IsLiteral||f.IsInitOnly||f.IsNotSerialized)return 0;
        if(UnityAttribute(f,"UnityEngine.SerializeReference"))return 3;
        if(f.IsPublic)return 1;
        if(UnityAttribute(f,"UnityEngine.SerializeField"))return 2;
        return 4;
    }
    static bool SameGradientShape(TypeReference t,TypeReference expected){
        bool vector=expected is ArrayType a&&a.IsVector;
        if(!vector&&expected is TypeSpecification)return false;
        var g=ResolveType(vector?((ArrayType)expected).ElementType:expected);
        return g!=null&&(vector?VectorGradient(t,g):ScalarGradient(t,g));
    }
    // Immediate producer only; never infer assignment values, constructor
    // execution, array contents, or return dataflow from a matching type.
    static int ValueShape(MethodDefinition m,Instruction site,TypeReference expected){
        var p=ImmediateProducer(m,site,0);if(p==null)return 0;var c=p.OpCode.Code;
        if(c==Code.Ldnull)return 1;
        if(c==Code.Newobj&&p.Operand is MethodReference mr){
            var d=ResolveMethod(mr);
            return d!=null&&d.IsConstructor&&!d.IsStatic&&SameGradientShape(d.DeclaringType,expected)?2:3;
        }
        if(c==Code.Newarr&&p.Operand is TypeReference element)return SameGradientShape(new ArrayType(element),expected)?4:5;
        if(Read(c)&&p.Operand is FieldReference f){
            var d=ResolveField(f);return d!=null&&SameGradientShape(d.FieldType,expected)?6:7;
        }
        if(Call(c)&&p.Operand is MethodReference call){
            var d=ResolveMethod(call);
            return d!=null&&DirectCall(p,d)&&SameGradientShape(d.ReturnType,expected)?8:9;
        }
        int a=ArgIndex(m,p),j=a-(m.HasThis?1:0);
        if(a>=0)return j>=0&&j<m.Parameters.Count&&SameGradientShape(m.Parameters[j].ParameterType,expected)?10:11;
        int i=Local(p);
        if(LoadLocal(c))return i>=0&&i<m.Body.Variables.Count&&SameGradientShape(m.Body.Variables[i].VariableType,expected)?12:13;
        if(c==Code.Ldelem_Ref)return 14;
        return 15;
    }
    sealed class EndpointField {
        public readonly FieldDefinition Field;
        public readonly bool Vector;
        public int Sites,Reads,Writes,Addresses,RejectedWriteMethods;
        public readonly int[] WriteOrigins=new int[9];
        public readonly int[] ValueShapes=new int[16];
        public int ConstructorWrites,DeclaringTypeWrites;
        public EndpointField(FieldDefinition field,bool vector){Field=field;Vector=vector;}
    }
    sealed class EndpointMethod {
        public readonly MethodDefinition Method;
        public int Sites;
        public EndpointMethod(MethodDefinition method){Method=method;}
    }
    sealed class Endpoints {
        readonly Dictionary<(Guid,int),EndpointField> fields=new();
        readonly Dictionary<(Guid,int),EndpointMethod> getters=new();
        readonly int[] siteCategories=new int[11];
        public object? SourceDiagnostic {get;private set;}
        public void WritePrivateScalarCandidates(string path){
            var candidates=fields.Values.Where(x=>!x.Vector&&DeclarationShape(x.Field)==1&&OwnerShape(x.Field.DeclaringType)==2).ToArray();
            Need(candidates.Length==3&&candidates.All(x=>!x.Field.DeclaringType.IsNested));
            var rows=candidates.Select((x,i)=>new {ordinal=i,assembly=x.Field.Module.Assembly.Name.Name+".dll",@namespace=x.Field.DeclaringType.Namespace,@class=x.Field.DeclaringType.Name,field=x.Field.Name}).ToArray();
            using var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None);JsonSerializer.Serialize(f,rows);
        }
        void AddField(FieldDefinition f,bool vector){
            if(!fields.TryGetValue(Id(f),out var row)){row=new(f,vector);fields.Add(Id(f),row);}
            Need(row.Vector==vector);row.Sites++;
        }
        void AddGetter(MethodDefinition d){
            if(!getters.TryGetValue(IdM(d),out var row)){row=new(d);getters.Add(IdM(d),row);}row.Sites++;
        }
        static FieldDefinition? TypedField(Instruction? p,TypeDefinition g,bool vector){
            if(p==null||!Read(p.OpCode.Code)||p.Operand is not FieldReference fr)return null;
            var f=ResolveField(fr);return f!=null&&(vector?VectorGradient(f.FieldType,g):ScalarGradient(f.FieldType,g))?f:null;
        }
        static MethodDefinition? TypedCall(Instruction? p,TypeDefinition g,bool vector){
            if(p==null||!Call(p.OpCode.Code)||p.Operand is not MethodReference mr)return null;
            var d=ResolveMethod(mr);return d!=null&&(vector?VectorGradient(d.ReturnType,g):ScalarGradient(d.ReturnType,g))?d:null;
        }
        public int Classify(MethodDefinition m,Instruction site,TypeDefinition g){
            var p=ImmediateProducer(m,site,1);if(p==null)return 0;
            var f=TypedField(p,g,false);if(f!=null){AddField(f,false);return 1;}
            var d=TypedCall(p,g,false);
            if(d!=null){if(!DirectCall(p,d))return 3;AddGetter(d);return 2;}
            if(p.OpCode.Code==Code.Ldelem_Ref){
                var a=ImmediateProducer(m,p,1);if(a==null)return 8;
                var af=TypedField(a,g,true);if(af!=null){AddField(af,true);return 4;}
                int arg=ArgIndex(m,a)-(m.HasThis?1:0);
                if(ArgIndex(m,a)>=0&&arg>=0&&arg<m.Parameters.Count&&VectorGradient(m.Parameters[arg].ParameterType,g))return 5;
                var ad=TypedCall(a,g,true);if(ad!=null&&DirectCall(a,ad))return 6;
                int n=Local(a);
                if(LoadLocal(a.OpCode.Code)&&n>=0&&n<m.Body.Variables.Count&&VectorGradient(m.Body.Variables[n].VariableType,g))return 7;
                return 8;
            }
            return LoadLocal(p.OpCode.Code)?9:10;
        }
        public void Observe(MethodDefinition m,Instruction site,TypeDefinition g)=>siteCategories[Classify(m,site,g)]++;
        public object Report(MethodDefinition[] methods,Dictionary<(Guid,int),int> ci,Dictionary<(Guid,int),int> ai,(Guid,int) root){
            var names=fields.Values.Select(x=>(x.Field.DeclaringType.FullName,x.Field.Name)).ToHashSet();
            var selected=methods.Select(IdM).ToHashSet();
            int unresolved=0;
            foreach(var m in methods){
                Trace? t=null;
                foreach(var i in m.Body.Instructions){
                    var c=i.OpCode.Code;
                    if(i.Operand is not FieldReference fr||!(Read(c)||Write(c)||Address(c))||!names.Contains((fr.DeclaringType.FullName,fr.Name)))continue;
                    var f=ResolveField(fr);if(f==null){unresolved++;continue;}
                    if(!fields.TryGetValue(Id(f),out var row))continue;
                    if(Read(c))row.Reads++;
                    else if(Address(c))row.Addresses++;
                    else if(Write(c)){
                        row.Writes++;t??=new Trace(m,ci,ai,root,true);
                        if(!t.CfgAdmitted)row.RejectedWriteMethods++;
                        row.WriteOrigins[OriginCategory(t.Before(i,0))]++;
                        row.ValueShapes[ValueShape(m,i,row.Field.FieldType)]++;
                        if(m.IsConstructor)row.ConstructorWrites++;
                        if(m.DeclaringType.Module.Mvid==row.Field.DeclaringType.Module.Mvid&&m.DeclaringType.MetadataToken==row.Field.DeclaringType.MetadataToken)row.DeclaringTypeWrites++;
                    }
                }
            }
            var returns=new List<object>();var returnShapes=new List<object>();
            foreach(var row in getters.Values){
                var m=row.Method;bool body=selected.Contains(IdM(m))&&m.HasBody;int n=0;bool admitted=false;var cats=new int[9];var shapes=new int[16];
                if(body){
                    var t=new Trace(m,ci,ai,root,true);admitted=t.CfgAdmitted;
                    foreach(var ins in m.Body.Instructions.Where(i=>i.OpCode.Code==Code.Ret)){
                        n++;cats[OriginCategory(t.Before(ins,0))]++;shapes[ValueShape(m,ins,m.ReturnType)]++;
                    }
                }
                returns.Add(new {evaluate_sites=row.Sites,body_in_selected_methods=body,cfg_admitted=admitted,return_sites=n,return_origin_counts=cats});
                returnShapes.Add(new {return_sites=n,value_shape_counts=shapes});
            }
            SourceDiagnostic=new {scope="declaration_candidates_and_immediate_value_shape_only",
                declaration_categories=new[]{"excluded_static_literal_readonly_nonserialized","public_instance","exact_serialize_field_attribute","exact_serialize_reference_attribute","other_nonpublic"},
                owner_categories=new[]{"other","monobehaviour_ancestry","scriptableobject_ancestry","serializable_class_candidate","unresolved_or_bound"},
                value_categories=new[]{"no_immediate_producer","null","exact_scalar_constructor","other_constructor","exact_vector_allocation","other_array_allocation","exact_typed_field","other_field","exact_typed_direct_call","other_call","exact_typed_argument","other_argument","exact_typed_local","other_local","array_element","other"},
                fields=fields.Values.Select(x=>new {vector=x.Vector,evaluate_sites=x.Sites,declaration_category=DeclarationShape(x.Field),owner_category=OwnerShape(x.Field.DeclaringType),writes=x.Writes,constructor_writes=x.ConstructorWrites,declaring_type_writes=x.DeclaringTypeWrites,value_shape_counts=x.ValueShapes}).ToArray(),
                direct_scalar_getters=returnShapes,serialized_occurrence_verified=false,runtime_identity_verified=false,new_dataflow_proof=false};
            return new {scope="exact_scalar_vector_metadata_endpoints_selected_methods_only",
                evaluate_endpoint_categories=new[]{"no_immediate_producer","scalar_exact_field","scalar_exact_direct_call","scalar_exact_nondirect_call","element_exact_vector_field","element_exact_vector_parameter","element_exact_vector_direct_call","element_exact_vector_local","element_unresolved_or_other","local","other"},
                evaluate_endpoint_counts=siteCategories,
                origin_categories=new[]{"unresolved_or_other","parameter","exact_consumer_field","root_category","exact_array_category","element_other","exact_consumer_array_element_known_index","exact_consumer_array_element_unknown_index","integer_constant"},
                fields=fields.Values.Select(x=>new {vector=x.Vector,declared_static=x.Field.IsStatic,evaluate_sites=x.Sites,reads=x.Reads,writes=x.Writes,addresses=x.Addresses,cfg_rejected_write_sites=x.RejectedWriteMethods,write_origin_counts=x.WriteOrigins}).ToArray(),
                direct_scalar_getters=returns,unresolved_matching_field_operands=unresolved,
                complete_write_coverage=false,runtime_identity_verified=false,new_dataflow_proof=false};
        }
    }
    static int ArrayCategory(Origin x)=>x.Kind==4?(x.Consumer>=0?2:x.Arg>=0?1:3):x.Kind==2?4:0;
    static int EvalCategory(Origin x){
        int c=x.Kind==6?(x.Consumer>=0&&x.Root&&x.Array>=0?3:x.Array>=0?2:x.Arg>=0?1:0):0;
        return c==3&&x.Index<0?4:c;
    }
    static object OperandReport(MethodDefinition[] methods,List<FieldDefinition> fields,List<string> modes,FieldDefinition root,FieldDefinition[] arrays,string? privateCandidates){
        var unique=fields.GroupBy(Id).Select(x=>x.First()).ToArray();
        var ci=unique.Select((x,i)=>(Key:Id(x),Index:i)).ToDictionary(x=>x.Key,x=>x.Index);
        var ai=arrays.Select((x,i)=>(Key:Id(x),Index:i)).ToDictionary(x=>x.Key,x=>x.Index);
        var fieldNames=unique.Concat(new[]{root}).Concat(arrays).Select(x=>(x.DeclaringType.FullName,x.Name)).ToHashSet();
        var arrayNames=arrays.Select(x=>(x.DeclaringType.FullName,x.Name)).ToHashSet();
        var interesting=new HashSet<(Guid,int)>();
        // Only scan operand provenance in methods containing exact array loads
        // or Evaluate calls. Call transfer is direct and single-edge only.
        foreach(var m in methods)if(m.Body.Instructions.Any(i=>
            i.Operand is FieldReference f&&Read(i.OpCode.Code)&&arrayNames.Contains((f.DeclaringType.FullName,f.Name)) ||
            i.Operand is MethodReference mr&&Call(i.OpCode.Code)&&EvalSignature(mr)))interesting.Add(IdM(m));
        var loads=new int[3,5]; // unknown/other, argument root, exact field root, exact root other, array-only
        var evals=new List<(MethodDefinition Method,Origin Receiver)>();
        var transfers=new List<(MethodDefinition Dest,int Arg,Origin Value)>();
        int arraySites=0,evalSites=0,transferSites=0;
        int cfgMethods=0,cfgRejectedMethods=0;
        var arrayDelta=new int[5,5];var evalDelta=new int[5,5];
        var arrayAdmission=new int[2];var evalAdmission=new int[2];
        var residualArrayShape=new int[6,13];var residualEvalShape=new int[6,13];
        var residualEvalOrigins=new int[8];
        var endpoints=new Endpoints();
        foreach(var m in methods){
            if(!interesting.Contains(IdM(m)))continue;
            var old=new Trace(m,ci,ai,Id(root));
            var tr=new Trace(m,ci,ai,Id(root),true);
            if(tr.CfgAdmitted)cfgMethods++;else cfgRejectedMethods++;
            foreach(var i in m.Body.Instructions){
                if(i.OpCode.Code==Code.Ldfld&&i.Operand is FieldReference f&&arrayNames.Contains((f.DeclaringType.FullName,f.Name))){
                    var d=ResolveField(f);if(d==null||!ai.TryGetValue(Id(d),out int a))continue;
                    var x=tr.Before(i,0);
                    int cat=ArrayCategory(x);
                    arrayDelta[ArrayCategory(old.Before(i,0)),cat]++;
                    arrayAdmission[tr.CfgAdmitted?1:0]++;
                    if(cat==0)residualArrayShape[RejectionShape(m,tr.CfgAdmitted),ShapeBefore(m,i,0,null)]++;
                    loads[a,cat]++;arraySites++;
                }
                if(!Call(i.OpCode.Code)||i.Operand is not MethodReference mr)continue;
                if(EvalSignature(mr)){
                    var d=ResolveMethod(mr);
                    if(d!=null&&EvalSignature(d)&&d.Module.Assembly.Name.Name is "UnityEngine" or "UnityEngine.CoreModule"){
                        var receiver=tr.Before(i,1);
                        evalDelta[EvalCategory(old.Before(i,1)),EvalCategory(receiver)]++;
                        evalAdmission[tr.CfgAdmitted?1:0]++;
                        if(EvalCategory(receiver)==0){
                            residualEvalShape[RejectionShape(m,tr.CfgAdmitted),ShapeBefore(m,i,1,d.DeclaringType)]++;
                            Need(receiver.Kind>=0&&receiver.Kind<residualEvalOrigins.Length);residualEvalOrigins[receiver.Kind]++;
                            endpoints.Observe(m,i,d.DeclaringType);
                        }
                        evals.Add((m,receiver));evalSites++;
                    }
                    continue;
                }
                // Resolve only when a relevant exact array argument exists.
                for(int j=0;j<mr.Parameters.Count;j++){
                    var param=mr.Parameters[j];
                    if(param.ParameterType is not ArrayType at||!at.IsVector||at.ElementType.FullName!="UnityEngine.Gradient")continue;
                    var x=tr.Before(i,mr.Parameters.Count-1-j);
                    if(x.Kind!=5||x.Array<0||x.Consumer<0||!x.Root)continue;
                    var d=ResolveMethod(mr);
                    if(d==null||!DirectCall(i,d)||d.Parameters.Count!=mr.Parameters.Count)continue;
                    var dp=d.Parameters[j].ParameterType;
                    if(dp is not ArrayType da||!da.IsVector||da.ElementType.FullName!="UnityEngine.Gradient")continue;
                    transfers.Add((d,j+(d.HasThis?1:0),x));transferSites++;
                }
            }
        }
        var evalCats=new int[5];var evalByArray=new int[3];var transferJoin=new int[unique.Length,3];var indexJoin=new int[3,4];
        foreach(var (m,x) in evals){
            int cat=x.Kind==6?(x.Consumer>=0&&x.Root&&x.Array>=0?3:x.Array>=0?2:x.Arg>=0?1:0):0;
            if(cat==3&&x.Index<0)cat=4;
            evalCats[cat]++;
            if(cat==3||cat==4)evalByArray[x.Array]++;
            // One direct argument transfer to the exact parameter feeding
            // ldelem.ref. Never infer a runtime call or index from this edge.
            if(x.Kind!=6||x.Array>=0||x.Arg<0)continue;
            int parameter=x.Arg-(m.HasThis?1:0);
            if(parameter<0||parameter>=m.Parameters.Count||m.Parameters[parameter].ParameterType is not ArrayType pa||!pa.IsVector||pa.ElementType.FullName!="UnityEngine.Gradient")continue;
            foreach(var t in transfers.Where(t=>IdM(t.Dest)==IdM(m)&&t.Arg==x.Arg)){
                transferJoin[t.Value.Consumer,t.Value.Array]++;
                indexJoin[t.Value.Array,x.Index>=0?x.Index:3]++;
            }
        }
        var endpointReport=endpoints.Report(methods,ci,ai,Id(root));
        if(privateCandidates!=null)endpoints.WritePrivateScalarCandidates(privateCandidates);
        return new {array_sites=arraySites,array_receiver_categories=new[]{"unresolved_or_other","root_from_parameter","root_from_exact_consumer_field","root_other_receiver","nested_parameter_only"},
            array_receiver_rows=Enumerable.Range(0,3).Select(i=>Enumerable.Range(0,5).Select(j=>loads[i,j]).ToArray()).ToArray(),
            evaluate_sites=evalSites,evaluate_receiver_categories=new[]{"unresolved_or_other","parameter_array_element","exact_array_other_receiver","exact_consumer_array_constant_index","exact_consumer_array_unknown_index"},
            evaluate_receiver_counts=evalCats,direct_evaluate_by_array=evalByArray,direct_array_argument_sites=transferSites,
            consumer_occurrence_transfer_rows=fields.Select((f,i)=>new {source_mode=modes[i],exact_call_parameter_to_evaluate=Enumerable.Range(0,3).Select(a=>transferJoin[ci[Id(f)],a]).ToArray()}).ToArray(),
            joined_index_rows=Enumerable.Range(0,3).Select(i=>Enumerable.Range(0,4).Select(j=>indexJoin[i,j]).ToArray()).ToArray(),
            bounded_basic_block_proof_only=false,runtime_reachability_verified=false,
            cfg_delta=new {scope="bounded_acyclic_reachable_predecessor_origin_categories",
                admitted_methods=cfgMethods,rejected_methods=cfgRejectedMethods,
                array_site_admission=arrayAdmission,evaluate_site_admission=evalAdmission,
                array_category_transition=Enumerable.Range(0,5).Select(i=>Enumerable.Range(0,5).Select(j=>arrayDelta[i,j]).ToArray()).ToArray(),
                evaluate_category_transition=Enumerable.Range(0,5).Select(i=>Enumerable.Range(0,5).Select(j=>evalDelta[i,j]).ToArray()).ToArray(),
                runtime_object_identity_verified=false,whole_cfg_value_dataflow_verified=false},
            residual_diagnostic=new {scope="immediate_basic_block_producer_shape_not_dataflow",
                rejection_categories=new[]{"cfg_admitted","instruction_bound","exception_handlers_present","unsupported_transfer_present","backward_branch_present_candidate_only","other_rejection"},
                producer_categories=new[]{"block_boundary_or_no_producer","unsupported_or_bound","argument_other","exact_gradient_argument","local_load","field_other","exact_gradient_field","call_other","exact_gradient_return","array_element","new_object","dup","other"},
                array_residual_shape=Enumerable.Range(0,6).Select(i=>Enumerable.Range(0,13).Select(j=>residualArrayShape[i,j]).ToArray()).ToArray(),
                evaluate_residual_shape=Enumerable.Range(0,6).Select(i=>Enumerable.Range(0,13).Select(j=>residualEvalShape[i,j]).ToArray()).ToArray(),
                evaluate_residual_origin_kinds=residualEvalOrigins,
                runtime_identity_verified=false,new_dataflow_proof=false},
            endpoint_diagnostic=endpointReport,source_diagnostic=endpoints.SourceDiagnostic};
    }
    static object Run(string dir,string query,string? privateCandidates) {
        using var doc=JsonDocument.Parse(File.ReadAllBytes(query));var q=doc.RootElement;
        using var resolver=new PinnedResolver(dir,q.GetProperty("providers"));
        var target=q.GetProperty("target");var targetAsm=resolver.Open(S(target,"assembly"));
        var targetType=UniqueType(targetAsm,S(target,"namespace"),S(target,"root_class"));
        var root=UniqueField(targetType,S(target,"root_field"));
        TypeDefinition? nested=null;try{nested=root.FieldType.Resolve();}catch(AssemblyResolutionException){}catch(ResolutionException){}
        Need(nested!=null);
        var names=target.GetProperty("gradient_fields").EnumerateArray().Select(x=>x.GetString()!).ToArray();Need(names.Length==3&&names.Distinct().Count()==3);
        var arrays=names.Select(n=>UniqueField(nested!,n)).ToArray();
        Need(arrays.All(f=>f.FieldType is ArrayType a&&a.IsVector&&a.ElementType.FullName=="UnityEngine.Gradient"));
        var rows=q.GetProperty("rows").EnumerateArray().ToArray();Need(rows.Length==9);
        var selected=new HashSet<AssemblyDefinition>{targetAsm};
        var fields=new List<FieldDefinition>();var modes=new List<string>();var typeExact=new List<bool>();
        foreach(var r in rows){
            var a=resolver.Open(S(r,"assembly"));selected.Add(a);
            var t=UniqueType(a,S(r,"namespace"),S(r,"class"));
            var f=UniqueField(t,S(r,"field"));fields.Add(f);
            string mode=S(r,"source_mode");Need(mode is "prefix" or "full");modes.Add(mode);
            typeExact.Add(ExactType(f.FieldType,targetType));
        }
        Need(modes.Count(x=>x=="prefix")==6);
        var watched=fields.Concat(new[]{root}).Concat(arrays).GroupBy(Id).Select(g=>g.First()).ToArray();
        var stats=watched.ToDictionary(Id,_=>new Stats());
        var fieldNames=watched.Select(f=>(f.DeclaringType.FullName,f.Name)).ToHashSet();
        var methods=selected.SelectMany(a=>Types(a.MainModule.Types)).SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
        Need(methods.Length>0&&methods.Length<=200000);
        var methodIds=methods.Select((m,i)=>(Id:IdM(m),Index:i)).ToDictionary(x=>x.Id,x=>x.Index);
        var edges=new Dictionary<int,HashSet<int>>();var evalMethods=new HashSet<int>();
        var selectedNames=selected.Select(a=>a.Name.Name).ToHashSet(StringComparer.Ordinal);
        int instructions=0,unresolvedField=0,unresolvedCall=0,evalSites=0,unresolvedEval=0;
        for(int i=0;i<methods.Length;i++){
            var m=methods[i];var next=new HashSet<int>();
            foreach(var ins in m.Body.Instructions){
                Need(++instructions<=15000000);var c=ins.OpCode.Code;
                if(ins.Operand is FieldReference f&&(Read(c)||Write(c)||Address(c))&&fieldNames.Contains((f.DeclaringType.FullName,f.Name))){
                    var d=ResolveField(f);if(d==null){unresolvedField++;continue;}
                    if(!stats.TryGetValue(Id(d),out var st))continue;
                    if(Read(c)){st.Reads++;st.ReadMethods.Add(i);}else if(Write(c))st.Writes++;else st.Addresses++;
                }
                if(ins.Operand is not MethodReference mr||!Call(c))continue;
                bool eval=EvalSignature(mr);
                var scope=mr.DeclaringType.Scope;
                string? asm=scope is AssemblyNameReference an?an.Name:scope is ModuleDefinition md?md.Assembly.Name.Name:null;
                if(!eval&&(asm==null||!selectedNames.Contains(asm)))continue;
                var dest=ResolveMethod(mr);if(dest==null){if(eval)unresolvedEval++;else unresolvedCall++;continue;}
                if(eval&&EvalSignature(dest)&&dest.Module.Assembly.Name.Name is "UnityEngine" or "UnityEngine.CoreModule"){evalSites++;evalMethods.Add(i);}
                if(methodIds.TryGetValue(IdM(dest),out int index))next.Add(index);
            }
            if(next.Count>0)edges[i]=next;
        }
        var rootReads=stats[Id(root)].ReadMethods;
        var arrayReads=arrays.Select(x=>stats[Id(x)].ReadMethods).ToArray();
        var outRows=new List<object>();
        for(int i=0;i<fields.Count;i++){
            var st=stats[Id(fields[i])];var reach=Reach(st.ReadMethods,edges,8);
            outRows.Add(new {source_mode=modes[i],exact_declared_target_type=typeExact[i],read_sites=st.Reads,write_sites=st.Writes,address_sites=st.Addresses,read_methods=st.ReadMethods.Count,
                same_method_root_read=st.ReadMethods.Overlaps(rootReads),same_method_array_reads=arrayReads.Select(x=>st.ReadMethods.Overlaps(x)).ToArray(),
                same_method_evaluate=st.ReadMethods.Overlaps(evalMethods),bounded_call_root_read=reach.Overlaps(rootReads),bounded_call_array_reads=arrayReads.Select(x=>reach.Overlaps(x)).ToArray(),bounded_call_evaluate=reach.Overlaps(evalMethods)});
        }
        var operand=OperandReport(methods,fields,modes,root,arrays,privateCandidates);
        resolver.Verify();
        return new {operand_diagnostic=operand,providers_rehashed=151,selected_assemblies=selected.Count,methods_scanned=methods.Length,instructions_scanned=instructions,unique_consumer_fields=fields.Select(Id).Distinct().Count(),consumer_rows=outRows,
            target_root_read_sites=stats[Id(root)].Reads,target_array_read_sites=arrays.Select(x=>stats[Id(x)].Reads).ToArray(),resolved_evaluate_sites=evalSites,unresolved_evaluate_sites=unresolvedEval,unresolved_watched_field_operands=unresolvedField,unresolved_selected_call_operands=unresolvedCall,
            max_call_depth=8,method_graph_only=true,operand_dataflow_verified=false,runtime_reachability_verified=false,unity_import_verified=false,production=false,device=false,XAPK=false};
    }
    static void Fixture(bool ok,[System.Runtime.CompilerServices.CallerLineNumber]int line=0){if(!ok){Console.Error.WriteLine("GT_GRADIENT_OPERAND_FIXTURE_FAILED_LINE="+line);throw new InvalidDataException("GT_FIXTURE");}}
    static void Selftest(){
        Need(Read(Code.Ldfld)&&Read(Code.Ldsfld)&&!Read(Code.Ldflda));
        Need(Write(Code.Stfld)&&Write(Code.Stsfld)&&!Write(Code.Ldfld));
        Need(Address(Code.Ldflda)&&!Address(Code.Stfld));
        Need(Call(Code.Call)&&Call(Code.Callvirt)&&!Call(Code.Newobj));
        var e=new Dictionary<int,HashSet<int>>{{0,new(){1}},{1,new(){2}},{2,new(){0,3}}};
        Need(Reach(new[]{0},e,0).SetEquals(new[]{0}));
        Need(Reach(new[]{0},e,1).SetEquals(new[]{0,1}));
        Need(Reach(new[]{0},e,8).SetEquals(new[]{0,1,2,3}));
        Need(Reach(new[]{4},e,8).SetEquals(new[]{4}));
        Console.WriteLine("GT_GRADIENT_CONSUMER_IL_SELFTEST_PASS=8");
        Fixture(Fixed(StackBehaviour.Pop0,"Pop")==0&&Fixed(StackBehaviour.Popref_popi,"Pop")==2);
        Fixture(Fixed(StackBehaviour.Push1_push1,"Push")==2&&Fixed(StackBehaviour.Varpop,"Pop")==-1);
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Fixture",new Version(1,0)),"Fixture",ModuleKind.Dll);
        var mod=a.MainModule;
        var owner=new TypeDefinition("N","Owner",TypeAttributes.Public|TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(owner);
        var target=new TypeDefinition("N","Target",TypeAttributes.Public|TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(target);
        var data=new TypeDefinition("N","Data",TypeAttributes.Public|TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(data);
        var consumer=new FieldDefinition("C",FieldAttributes.Public,target);owner.Fields.Add(consumer);
        var root=new FieldDefinition("R",FieldAttributes.Public,data);target.Fields.Add(root);
        var arr=new FieldDefinition("A",FieldAttributes.Public,new ArrayType(mod.TypeSystem.Object));data.Fields.Add(arr);
        var m=new MethodDefinition("Fixture",MethodAttributes.Public,mod.TypeSystem.Void);owner.Methods.Add(m);
        var il=m.Body.GetILProcessor();
        var first=Instruction.Create(OpCodes.Ldarg_0);var c=Instruction.Create(OpCodes.Ldfld,consumer);
        var r=Instruction.Create(OpCodes.Ldfld,root);var ar=Instruction.Create(OpCodes.Ldfld,arr);
        var idx=Instruction.Create(OpCodes.Ldc_I4_2);var elem=Instruction.Create(OpCodes.Ldelem_Ref);
        var pop=Instruction.Create(OpCodes.Pop);var ret=Instruction.Create(OpCodes.Ret);
        foreach(var i in new[]{first,c,r,ar,idx,elem,pop,ret})il.Append(i);
        // Cecil-created definitions have no unique persisted FieldDef token until
        // written. Parse the actual emitted fixture, as with the original DLLs.
        using var bytes=new MemoryStream();a.Write(bytes);bytes.Position=0;
        using var parsed=AssemblyDefinition.ReadAssembly(bytes);
        var o=parsed.MainModule.Types.Single(t=>t.Name=="Owner");
        var t=parsed.MainModule.Types.Single(t=>t.Name=="Target");
        var d=parsed.MainModule.Types.Single(t=>t.Name=="Data");
        consumer=o.Fields.Single();root=t.Fields.Single();arr=d.Fields.Single();m=o.Methods.Single();
        Fixture(new[]{Id(consumer),Id(root),Id(arr)}.Distinct().Count()==3&&new[]{consumer,root,arr}.All(f=>f.MetadataToken.RID!=0));
        var ins=m.Body.Instructions;first=ins[0];c=ins[1];r=ins[2];ar=ins[3];idx=ins[4];elem=ins[5];pop=ins[6];ret=ins[7];
        var tr=new Trace(m,new(){{Id(consumer),0}},new(){{Id(arr),0}},Id(root));
        Fixture(tr.Before(c,0).Kind==2);
        Fixture(tr.Before(r,0).Kind==3&&tr.Before(r,0).Consumer==0);
        Fixture(tr.Before(ar,0).Kind==4&&tr.Before(ar,0).Consumer==0);
        Fixture(tr.Before(elem,0).Kind==7&&tr.Before(elem,0).Index==2);
        Fixture(tr.Before(elem,1).Kind==5&&tr.Before(elem,1).Root);
        Fixture(tr.Before(pop,0).Kind==6&&tr.Before(pop,0).Consumer==0&&tr.Before(pop,0).Array==0&&tr.Before(pop,0).Index==2);
        Fixture(tr.Before(first,0).Kind==0);
        Fixture(tr.Before(c,1).Kind==0);
        Fixture(DirectCall(Instruction.Create(OpCodes.Call,m),m));
        Fixture(DirectCall(Instruction.Create(OpCodes.Callvirt,m),m));
        Fixture(Fixed(StackBehaviour.PopAll,"Pop")==-1);
        var mm=new MethodDefinition("Mutate",MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Void);
        mm.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Object));owner.Methods.Add(mm);
        var il2=mm.Body.GetILProcessor();var load=Instruction.Create(OpCodes.Ldarg_0);var sink=Instruction.Create(OpCodes.Pop);
        foreach(var v in new[]{Instruction.Create(OpCodes.Ldnull),Instruction.Create(OpCodes.Starg,mm.Parameters[0]),load,sink,Instruction.Create(OpCodes.Ret)})il2.Append(v);
        var mt=new Trace(mm,new(),new(),Id(root));Fixture(mt.Before(sink,0).Kind==0);
        Fixture(ArgIndex(mm,Instruction.Create(OpCodes.Ldarga,mm.Parameters[0]))==-1);
        Console.WriteLine("GT_GRADIENT_CONSUMER_OPERAND_SELFTEST_PASS=16");
    }

    static void CfgSelftest(){
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("CfgFixture",new Version(1,0)),"CfgFixture",ModuleKind.Dll);
        var mod=a.MainModule;
        var owner=new TypeDefinition("N","Owner",TypeAttributes.Public|TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(owner);
        int count=0;
        MethodDefinition Make(bool arg=false,bool local=false){
            var m=new MethodDefinition("M"+owner.Methods.Count,MethodAttributes.Public|MethodAttributes.Static,mod.TypeSystem.Int32);owner.Methods.Add(m);
            if(arg)m.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));
            if(local){m.Body.InitLocals=true;m.Body.Variables.Add(new VariableDefinition(mod.TypeSystem.Int32));}
            return m;
        }
        void Emit(MethodDefinition m,params Instruction[] ins){var il=m.Body.GetILProcessor();foreach(var i in ins)il.Append(i);}
        Trace T(MethodDefinition m,bool cfg=true)=>new(m,new(),new(),(Guid.Empty,0),cfg);
        void Check(bool ok){Fixture(ok);count++;}
        bool Is(Origin x,int n)=>x.Kind==7&&x.Index==n;
        var m=Make();var ret=Instruction.Create(OpCodes.Ret);
        Emit(m,Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Br,ret),ret);
        Check(T(m).CfgAdmitted&&Is(T(m).Before(ret,0),1)&&T(m,false).Before(ret,0).Kind==0);
        MethodDefinition Diamond(int right,bool local,bool absent=false){
            var d=Make(true,local);
            var r=Instruction.Create(right==2?OpCodes.Ldc_I4_2:OpCodes.Ldc_I4_1);
            var end=Instruction.Create(local?OpCodes.Ldloc_0:OpCodes.Ret);
            Emit(d,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Brtrue,r),Instruction.Create(OpCodes.Ldc_I4_1));
            if(local)Emit(d,Instruction.Create(OpCodes.Stloc_0));
            Emit(d,Instruction.Create(OpCodes.Br,end),r);
            if(local)Emit(d,Instruction.Create(absent?OpCodes.Pop:OpCodes.Stloc_0));
            Emit(d,Instruction.Create(OpCodes.Br,end),end);
            if(local)Emit(d,Instruction.Create(OpCodes.Ret));
            return d;
        }
        var d=Diamond(1,false);Check(T(d).CfgAdmitted&&Is(T(d).Before(d.Body.Instructions.Last(),0),1));
        d=Diamond(2,false);Check(T(d).CfgAdmitted&&T(d).Before(d.Body.Instructions.Last(),0).Kind==0);
        m=Make(true);ret=Instruction.Create(OpCodes.Ret);var right=Instruction.Create(OpCodes.Nop);
        Emit(m,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Brtrue,right),Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Br,ret),right,Instruction.Create(OpCodes.Br,ret),ret);
        Check(!T(m).CfgAdmitted);
        m=Make();var loop=Instruction.Create(OpCodes.Dup);ret=Instruction.Create(OpCodes.Ret);
        Emit(m,Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Br,loop),loop,Instruction.Create(OpCodes.Brtrue,loop),ret);
        Check(!T(m).CfgAdmitted&&T(m).Before(loop,0).Kind==0);
        m=Make(local:true);var load=Instruction.Create(OpCodes.Ldloc_0);ret=Instruction.Create(OpCodes.Ret);
        Emit(m,Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Br,load),load,ret);
        Check(T(m).CfgAdmitted&&Is(T(m).Before(ret,0),1)&&T(m,false).Before(ret,0).Kind==0);
        d=Diamond(1,true);Check(T(d).CfgAdmitted&&Is(T(d).Before(d.Body.Instructions.Last(),0),1));
        d=Diamond(2,true);Check(T(d).CfgAdmitted&&T(d).Before(d.Body.Instructions.Last(),0).Kind==0);
        d=Diamond(1,true,true);Check(T(d).CfgAdmitted&&T(d).Before(d.Body.Instructions.Last(),0).Kind==0);
        m=Make(local:true);load=Instruction.Create(OpCodes.Ldloc_0);ret=Instruction.Create(OpCodes.Ret);
        Emit(m,Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldloca,m.Body.Variables[0]),Instruction.Create(OpCodes.Pop),Instruction.Create(OpCodes.Br,load),load,ret);
        Check(T(m).CfgAdmitted&&T(m).Before(ret,0).Kind==0);
        m=Make(true);ret=Instruction.Create(OpCodes.Ret);load=Instruction.Create(OpCodes.Ldarg_0);
        Emit(m,Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Starg,m.Parameters[0]),Instruction.Create(OpCodes.Br,load),load,ret);
        Check(T(m).CfgAdmitted&&T(m).Before(ret,0).Kind==0);
        m=Make();m.Parameters.Add(new ParameterDefinition(new ByReferenceType(mod.TypeSystem.Int32)));m.ReturnType=m.Parameters[0].ParameterType;ret=Instruction.Create(OpCodes.Ret);
        Emit(m,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Br,ret),ret);
        Check(T(m).CfgAdmitted&&T(m).Before(ret,0).Kind==0);
        m=Make();ret=Instruction.Create(OpCodes.Ret);var first=Instruction.Create(OpCodes.Ldc_I4_1);
        Emit(m,first,ret);m.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Finally){TryStart=first,TryEnd=ret,HandlerStart=ret});
        Check(!T(m).CfgAdmitted);
        m=Make();ret=Instruction.Create(OpCodes.Ret);
        Emit(m,Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Br,ret),Instruction.Create(OpCodes.Ldc_I4_2),Instruction.Create(OpCodes.Br,ret),ret);
        Check(T(m).CfgAdmitted&&Is(T(m).Before(ret,0),1));
        m=Make(true);ret=Instruction.Create(OpCodes.Ret);right=Instruction.Create(OpCodes.Ldc_I4_1);
        Emit(m,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Switch,new[]{right}),Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Br,ret),right,Instruction.Create(OpCodes.Br,ret),ret);
        Check(T(m).CfgAdmitted&&Is(T(m).Before(ret,0),1));
        m=Make();for(int i=0;i<4097;i++)Emit(m,Instruction.Create(OpCodes.Nop));Emit(m,Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Ret));
        Check(!T(m).CfgAdmitted);
        m=Make();m.Parameters.Add(new ParameterDefinition(new ArrayType(mod.TypeSystem.Object)));m.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));m.ReturnType=mod.TypeSystem.Object;ret=Instruction.Create(OpCodes.Ret);
        Emit(m,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Ldelem_Ref),Instruction.Create(OpCodes.Br,ret),ret);
        var elem=T(m).Before(ret,0);Check(T(m).CfgAdmitted&&elem.Kind==6&&elem.Arg==0&&elem.Index==-1);
        var virt=new MethodDefinition("Virtual",MethodAttributes.Public|MethodAttributes.Virtual,mod.TypeSystem.Void);owner.Methods.Add(virt);
        Check(!DirectCall(Instruction.Create(OpCodes.Callvirt,virt),virt));
        m=Make(local:true);load=Instruction.Create(OpCodes.Ldloc_0);ret=Instruction.Create(OpCodes.Ret);
        Emit(m,Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Br,load),load,Instruction.Create(OpCodes.Pop),Instruction.Create(OpCodes.Ldc_I4_2),Instruction.Create(OpCodes.Stloc_0),Instruction.Create(OpCodes.Ldloc_0),ret);
        Check(T(m).CfgAdmitted&&Is(T(m).Before(ret,0),2));
        m=Make(true);ret=Instruction.Create(OpCodes.Ret);right=Instruction.Create(OpCodes.Ldarg_0);
        Emit(m,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Brtrue,right),Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Br,ret),right,Instruction.Create(OpCodes.Br,ret),ret);
        var arg=T(m).Before(ret,0);Check(T(m).CfgAdmitted&&arg.Kind==2&&arg.Arg==0);

        // Different immutable arguments must not collapse at a join.
        m=Make();m.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));m.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));m.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));
        ret=Instruction.Create(OpCodes.Ret);right=Instruction.Create(OpCodes.Ldarg_2);
        Emit(m,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Brtrue,right),Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Br,ret),right,Instruction.Create(OpCodes.Br,ret),ret);
        Check(T(m).CfgAdmitted&&T(m).Before(ret,0).Kind==0);
        // Compare parameter-element categories only when both indices are known.
        MethodDefinition ArrayDiamond(int variant){
            var x=Make();x.Parameters.Add(new ParameterDefinition(new ArrayType(mod.TypeSystem.Object)));x.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));x.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));x.ReturnType=mod.TypeSystem.Object;
            var end=Instruction.Create(OpCodes.Ret);var branch=Instruction.Create(OpCodes.Ldarg_0);
            Emit(x,Instruction.Create(OpCodes.Ldarg_1),Instruction.Create(OpCodes.Brtrue,branch),Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(variant==2?OpCodes.Ldarg_1:OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Ldelem_Ref),Instruction.Create(OpCodes.Br,end),branch,Instruction.Create(variant==2?OpCodes.Ldarg_2:variant==1?OpCodes.Ldc_I4_2:OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Ldelem_Ref),Instruction.Create(OpCodes.Br,end),end);
            return x;
        }
        m=ArrayDiamond(0);elem=T(m).Before(m.Body.Instructions.Last(),0);Check(T(m).CfgAdmitted&&elem.Kind==6&&elem.Arg==0&&elem.Index==1);
        m=ArrayDiamond(1);Check(T(m).CfgAdmitted&&T(m).Before(m.Body.Instructions.Last(),0).Kind==0);
        m=ArrayDiamond(2);Check(T(m).CfgAdmitted&&T(m).Before(m.Body.Instructions.Last(),0).Kind==0);
        // No fallback to a same-block answer after whole-CFG rejection.
        m=Make();loop=Instruction.Create(OpCodes.Nop);ret=Instruction.Create(OpCodes.Ret);
        Emit(m,loop,Instruction.Create(OpCodes.Br,loop),Instruction.Create(OpCodes.Ldc_I4_1),ret);
        Check(!T(m).CfgAdmitted&&T(m).Before(ret,0).Kind==0&&Is(T(m,false).Before(ret,0),1));
        // Same persisted FieldDef accessed through two different receiver
        // parameters is not exact receiver identity at a multi-edge join.
        using var fa=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("FieldJoin",new Version(1,0)),"FieldJoin",ModuleKind.Dll);
        var fm=fa.MainModule;var fo=new TypeDefinition("N","FieldOwner",TypeAttributes.Public|TypeAttributes.Class,fm.TypeSystem.Object);fm.Types.Add(fo);
        var ff=new FieldDefinition("C",FieldAttributes.Public,fm.TypeSystem.Object);fo.Fields.Add(ff);
        var fmethod=new MethodDefinition("Join",MethodAttributes.Public|MethodAttributes.Static,fm.TypeSystem.Object);fo.Methods.Add(fmethod);
        fmethod.Parameters.Add(new ParameterDefinition(fo));fmethod.Parameters.Add(new ParameterDefinition(fo));fmethod.Parameters.Add(new ParameterDefinition(fm.TypeSystem.Int32));
        var fr=Instruction.Create(OpCodes.Ret);var fb=Instruction.Create(OpCodes.Ldarg_1);
        Emit(fmethod,Instruction.Create(OpCodes.Ldarg_2),Instruction.Create(OpCodes.Brtrue,fb),Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,ff),Instruction.Create(OpCodes.Br,fr),fb,Instruction.Create(OpCodes.Ldfld,ff),Instruction.Create(OpCodes.Br,fr),fr);
        using var fbytes=new MemoryStream();fa.Write(fbytes);fbytes.Position=0;
        using var fparsed=AssemblyDefinition.ReadAssembly(fbytes);
        var fp=fparsed.MainModule.Types.Single(t=>t.Name=="FieldOwner");var fd=fp.Fields.Single();var fmd=fp.Methods.Single();
        var ft=new Trace(fmd,new(){{Id(fd),0}},new(),(Guid.Empty,0),true);
        Check(fd.MetadataToken.RID!=0&&ft.CfgAdmitted&&ft.Before(fmd.Body.Instructions.Last(),0).Kind==0);
        Fixture(count==26);Console.WriteLine("GT_GRADIENT_CFG_SOURCE_FREE_SELFTEST_PASS="+count);
    }

    static void ResidualSelftest(){
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("ResidualFixture",new Version(1,0)),"ResidualFixture",ModuleKind.Dll);
        var mod=a.MainModule;
        var g=new TypeDefinition("UnityEngine","Gradient",TypeAttributes.Public|TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(g);
        var owner=new TypeDefinition("N","Owner",TypeAttributes.Public|TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(owner);
        var f=new FieldDefinition("F",FieldAttributes.Public|FieldAttributes.Static,g);owner.Fields.Add(f);
        var other=new FieldDefinition("O",FieldAttributes.Public|FieldAttributes.Static,mod.TypeSystem.Object);owner.Fields.Add(other);
        var callee=new MethodDefinition("Get",MethodAttributes.Public|MethodAttributes.Static,g);owner.Methods.Add(callee);
        var cil=callee.Body.GetILProcessor();cil.Append(Instruction.Create(OpCodes.Ldnull));cil.Append(Instruction.Create(OpCodes.Ret));
        MethodDefinition Make(string name,TypeReference ret,TypeReference? parameter=null){
            var m=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,ret);owner.Methods.Add(m);
            if(parameter!=null)m.Parameters.Add(new ParameterDefinition(parameter));return m;
        }
        void Emit(MethodDefinition m,params Instruction[] ins){var il=m.Body.GetILProcessor();foreach(var i in ins)il.Append(i);}
        var m=Make("Arg",g,g);Emit(m,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ret));
        m=Make("OtherArg",mod.TypeSystem.Object,mod.TypeSystem.Object);Emit(m,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ret));
        m=Make("Field",g);Emit(m,Instruction.Create(OpCodes.Ldsfld,f),Instruction.Create(OpCodes.Ret));
        m=Make("OtherField",mod.TypeSystem.Object);Emit(m,Instruction.Create(OpCodes.Ldsfld,other),Instruction.Create(OpCodes.Ret));
        m=Make("Call",g);Emit(m,Instruction.Create(OpCodes.Call,callee),Instruction.Create(OpCodes.Ret));
        m=Make("Local",g);m.Body.InitLocals=true;m.Body.Variables.Add(new VariableDefinition(g));Emit(m,Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Ret));
        m=Make("Boundary",g,g);var ret=Instruction.Create(OpCodes.Ret);Emit(m,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Br,ret),ret);
        m=Make("Element",g,new ArrayType(g));Emit(m,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Ldelem_Ref),Instruction.Create(OpCodes.Ret));
        m=Make("Dup",g,g);Emit(m,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Dup),Instruction.Create(OpCodes.Pop),Instruction.Create(OpCodes.Ret));
        using var bytes=new MemoryStream();a.Write(bytes);bytes.Position=0;using var parsed=AssemblyDefinition.ReadAssembly(bytes);
        var gt=parsed.MainModule.Types.Single(t=>t.Name=="Gradient");var ot=parsed.MainModule.Types.Single(t=>t.Name=="Owner");
        int Shape(string name){var md=ot.Methods.Single(x=>x.Name==name);return ShapeBefore(md,md.Body.Instructions.Last(),0,gt);}
        Fixture(Shape("Arg")==3);Fixture(Shape("OtherArg")==2);Fixture(Shape("Field")==6);Fixture(Shape("OtherField")==5);Fixture(Shape("Call")==8);Fixture(Shape("Local")==4);Fixture(Shape("Boundary")==0);Fixture(Shape("Element")==9);Fixture(Shape("Dup")==11);
        Fixture(RejectionShape(ot.Methods.Single(x=>x.Name=="Arg"),true)==0);
        var loop=Make("Loop",mod.TypeSystem.Void);var nop=Instruction.Create(OpCodes.Nop);Emit(loop,nop,Instruction.Create(OpCodes.Br,nop));Fixture(RejectionShape(loop,false)==4);
        var eh=Make("Eh",mod.TypeSystem.Void);nop=Instruction.Create(OpCodes.Nop);ret=Instruction.Create(OpCodes.Ret);Emit(eh,nop,ret);eh.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Finally){TryStart=nop,TryEnd=ret,HandlerStart=ret});Fixture(RejectionShape(eh,false)==2);
        Console.WriteLine("GT_GRADIENT_RESIDUAL_SELFTEST_PASS=12");
    }

    static void EndpointSelftest(){
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("EndpointFixture",new Version(1,0)),"EndpointFixture",ModuleKind.Dll);
        var mod=a.MainModule;var g=new TypeDefinition("UnityEngine","Gradient",TypeAttributes.Public|TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(g);
        var o=new TypeDefinition("N","Owner",TypeAttributes.Public|TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(o);
        var f=new FieldDefinition("F",FieldAttributes.Public|FieldAttributes.Static,g);o.Fields.Add(f);
        var af=new FieldDefinition("A",FieldAttributes.Public|FieldAttributes.Static,new ArrayType(g));o.Fields.Add(af);
        MethodDefinition Make(string name,TypeReference rt){var m=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,rt);o.Methods.Add(m);return m;}
        void Emit(MethodDefinition m,params Instruction[] ins){var il=m.Body.GetILProcessor();foreach(var i in ins)il.Append(i);}
        var eval=new MethodDefinition("Evaluate",MethodAttributes.Public,mod.TypeSystem.Object);g.Methods.Add(eval);eval.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Single));Emit(eval,Instruction.Create(OpCodes.Ldnull),Instruction.Create(OpCodes.Ret));
        var getter=Make("Get",g);Emit(getter,Instruction.Create(OpCodes.Ldsfld,f),Instruction.Create(OpCodes.Ret));
        var writer=Make("Write",mod.TypeSystem.Void);Emit(writer,Instruction.Create(OpCodes.Ldnull),Instruction.Create(OpCodes.Stsfld,f),Instruction.Create(OpCodes.Ret));
        var scalar=Make("Scalar",mod.TypeSystem.Object);Emit(scalar,Instruction.Create(OpCodes.Ldsfld,f),Instruction.Create(OpCodes.Ldc_R4,0f),Instruction.Create(OpCodes.Callvirt,eval),Instruction.Create(OpCodes.Ret));
        var call=Make("Call",mod.TypeSystem.Object);Emit(call,Instruction.Create(OpCodes.Call,getter),Instruction.Create(OpCodes.Ldc_R4,0f),Instruction.Create(OpCodes.Callvirt,eval),Instruction.Create(OpCodes.Ret));
        var vector=Make("Vector",mod.TypeSystem.Object);Emit(vector,Instruction.Create(OpCodes.Ldsfld,af),Instruction.Create(OpCodes.Ldc_I4_0),Instruction.Create(OpCodes.Ldelem_Ref),Instruction.Create(OpCodes.Ldc_R4,0f),Instruction.Create(OpCodes.Callvirt,eval),Instruction.Create(OpCodes.Ret));
        var param=Make("Param",mod.TypeSystem.Object);param.Parameters.Add(new ParameterDefinition(new ArrayType(g)));Emit(param,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Ldelem_Ref),Instruction.Create(OpCodes.Ldc_R4,0f),Instruction.Create(OpCodes.Callvirt,eval),Instruction.Create(OpCodes.Ret));
        var local=Make("Local",mod.TypeSystem.Object);local.Body.InitLocals=true;local.Body.Variables.Add(new VariableDefinition(new ArrayType(g)));Emit(local,Instruction.Create(OpCodes.Ldloc_0),Instruction.Create(OpCodes.Ldc_I4_2),Instruction.Create(OpCodes.Ldelem_Ref),Instruction.Create(OpCodes.Ldc_R4,0f),Instruction.Create(OpCodes.Callvirt,eval),Instruction.Create(OpCodes.Ret));
        using var bytes=new MemoryStream();a.Write(bytes);bytes.Position=0;using var parsed=AssemblyDefinition.ReadAssembly(bytes);
        var gt=parsed.MainModule.Types.Single(t=>t.Name=="Gradient");var ot=parsed.MainModule.Types.Single(t=>t.Name=="Owner");
        Fixture(ScalarGradient(gt,gt));Fixture(!ScalarGradient(new ArrayType(gt),gt));Fixture(!ScalarGradient(new ByReferenceType(gt),gt));Fixture(VectorGradient(new ArrayType(gt),gt));Fixture(!VectorGradient(new ArrayType(gt,2),gt));
        var ep=new Endpoints();
        int Check(string name){var m=ot.Methods.Single(x=>x.Name==name);var ins=m.Body.Instructions.Single(i=>i.OpCode.Code==Code.Callvirt);int c=ep.Classify(m,ins,gt);return c;}
        Fixture(Check("Scalar")==1);Fixture(Check("Call")==2);Fixture(Check("Vector")==4);Fixture(Check("Param")==5);Fixture(Check("Local")==7);
        Fixture(OriginCategory(new Origin(6,Consumer:0,Array:0,Index:2,Root:true))==6);
        Fixture(OriginCategory(new Origin(6,Consumer:0,Array:0,Root:true))==7);
        var report=JsonSerializer.SerializeToElement(ep.Report(ot.Methods.ToArray(),new(),new(),(Guid.Empty,0)));
        var rows=report.GetProperty("fields").EnumerateArray().ToArray();Fixture(rows.Length==2&&rows.Count(x=>x.GetProperty("vector").GetBoolean())==1);
        Fixture(rows.Single(x=>!x.GetProperty("vector").GetBoolean()).GetProperty("writes").GetInt32()==1);
        Fixture(report.GetProperty("direct_scalar_getters")[0].GetProperty("return_sites").GetInt32()==1);
        Fixture(report.GetProperty("runtime_identity_verified").GetBoolean()==false);
        Console.WriteLine("GT_GRADIENT_ENDPOINT_SELFTEST_PASS=16");
    }

    static void SourceCandidateSelftest(){
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("SourceFixture",new Version(1,0)),"SourceFixture",ModuleKind.Dll);
        var mod=a.MainModule;var g=new TypeDefinition("N","G",TypeAttributes.Public|TypeAttributes.Class,mod.TypeSystem.Object);mod.Types.Add(g);
        var o=new TypeDefinition("N","Owner",TypeAttributes.Public|TypeAttributes.Class|TypeAttributes.Serializable,mod.TypeSystem.Object);mod.Types.Add(o);
        var f=new FieldDefinition("Public",FieldAttributes.Public,g);o.Fields.Add(f);
        var hidden=new FieldDefinition("Hidden",FieldAttributes.Private,g);o.Fields.Add(hidden);
        var ro=new FieldDefinition("ReadOnly",FieldAttributes.Public|FieldAttributes.InitOnly,g);o.Fields.Add(ro);
        var ns=new FieldDefinition("NoSerial",FieldAttributes.Public|FieldAttributes.NotSerialized,g);o.Fields.Add(ns);
        var sf=new FieldDefinition("Static",FieldAttributes.Public|FieldAttributes.Static,g);o.Fields.Add(sf);
        var ctor=new MethodDefinition(".ctor",MethodAttributes.Public|MethodAttributes.SpecialName|MethodAttributes.RTSpecialName,mod.TypeSystem.Void);g.Methods.Add(ctor);
        var ci=ctor.Body.GetILProcessor();ci.Append(Instruction.Create(OpCodes.Ret));
        MethodDefinition Make(string name,TypeReference rt){var m=new MethodDefinition(name,MethodAttributes.Public|MethodAttributes.Static,rt);o.Methods.Add(m);return m;}
        void Emit(MethodDefinition m,params Instruction[] ins){var il=m.Body.GetILProcessor();foreach(var i in ins)il.Append(i);}
        var m=Make("New",g);Emit(m,Instruction.Create(OpCodes.Newobj,ctor),Instruction.Create(OpCodes.Ret));
        m=Make("Array",new ArrayType(g));Emit(m,Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Newarr,g),Instruction.Create(OpCodes.Ret));
        m=Make("Null",g);Emit(m,Instruction.Create(OpCodes.Ldnull),Instruction.Create(OpCodes.Ret));
        m=Make("GetField",g);Emit(m,Instruction.Create(OpCodes.Ldsfld,sf),Instruction.Create(OpCodes.Ret));
        m=Make("GetArg",g);m.Parameters.Add(new ParameterDefinition(g));Emit(m,Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ret));
        using var bytes=new MemoryStream();a.Write(bytes);bytes.Position=0;using var parsed=AssemblyDefinition.ReadAssembly(bytes);
        var gt=parsed.MainModule.Types.Single(t=>t.Name=="G");var ot=parsed.MainModule.Types.Single(t=>t.Name=="Owner");
        int D(string name)=>DeclarationShape(ot.Fields.Single(x=>x.Name==name));
        int V(string name){var x=ot.Methods.Single(t=>t.Name==name);return ValueShape(x,x.Body.Instructions.Last(),x.ReturnType);}
        Fixture(D("Public")==1);Fixture(D("Hidden")==4);Fixture(D("ReadOnly")==0);Fixture(D("NoSerial")==0);Fixture(D("Static")==0);
        Fixture(OwnerShape(ot)==3);Fixture(OwnerShape(gt)==0);
        Fixture(V("New")==2);Fixture(V("Array")==4);Fixture(V("Null")==1);Fixture(V("GetField")==6);Fixture(V("GetArg")==10);
        Fixture(!SameGradientShape(new ByReferenceType(gt),gt));Fixture(!SameGradientShape(new ArrayType(gt),gt));
        Console.WriteLine("GT_GRADIENT_SOURCE_CANDIDATE_SELFTEST_PASS=14");
    }
    static int Main(string[] args){
        try{if(args.Length==1&&args[0]=="--selftest"){Selftest();CfgSelftest();ResidualSelftest();EndpointSelftest();SourceCandidateSelftest();return 0;}
            Need((args.Length==3||args.Length==4)&&new FileInfo(args[1]).Length<=1048576);
            var result=Run(args[0],args[1],args.Length==4?args[3]:null);string json=JsonSerializer.Serialize(result);
            File.WriteAllText(args[2],json);Console.WriteLine("GT_GRADIENT_CFG_CENSUS "+json);return 0;
        }catch(Exception){Console.Error.WriteLine("GT_GRADIENT_CONSUMER_IL_INCONCLUSIVE");return 2;}
    }
}
