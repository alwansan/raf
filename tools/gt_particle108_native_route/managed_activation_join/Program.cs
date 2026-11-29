// Bounded static activation receiver census. Never execute original assemblies.
using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Security.Cryptography;
using System.Text.Json;

internal static class Program
{
    const string ExpectedSha="0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e";
    const string GO="UnityEngine.GameObject", PS="UnityEngine.ParticleSystem", TF="UnityEngine.Transform", Component="UnityEngine.Component";
    record Row(string ns,string name,string action,string origin,string? field,string target_type);
    static void Need(bool ok) { if(!ok) throw new InvalidDataException("activation_contract"); }
    static bool Scope(TypeReference t) => t.Scope is AssemblyNameReference a &&
        (a.Name=="UnityEngine" || a.Name=="UnityEngine.CoreModule" || a.Name=="UnityEngine.ParticleSystemModule");
    static bool Typed(TypeReference t,string name)=>t.FullName==name && Scope(t);
    static bool Sig(MethodReference m,string owner,string name,string result,params string[] args)=>
        Typed(m.DeclaringType,owner) && m.Name==name && m.HasThis && !m.HasGenericParameters &&
        m.ReturnType.FullName==result && m.Parameters.Select(p=>p.ParameterType.FullName).SequenceEqual(args);
    static bool Call(Instruction? i)=>i!=null && (i.OpCode.Code is Code.Call or Code.Callvirt);
    static Instruction? Prev(Instruction? i) {var p=i?.Previous;while(p!=null && p.OpCode.Code==Code.Nop)p=p.Previous;return p;}
    static int? Boolean(Instruction? i)=>i?.OpCode.Code switch {
        Code.Ldc_I4_0=>0, Code.Ldc_I4_1=>1,
        Code.Ldc_I4 when i?.Operand is int n && (n==0||n==1)=>n,
        Code.Ldc_I4_S when i?.Operand is sbyte n && (n==0||n==1)=>n,
        _=>null
    };
    static HashSet<Instruction> Entries(MethodDefinition m) {
        var set=new HashSet<Instruction>();
        foreach(var i in m.Body.Instructions) {
            if(i.Operand is Instruction t)set.Add(t);
            if(i.Operand is Instruction[] ts)foreach(var x in ts)set.Add(x);
        }
        foreach(var h in m.Body.ExceptionHandlers) {
            foreach(var x in new[]{h.TryStart,h.TryEnd,h.HandlerStart,h.HandlerEnd,h.FilterStart})
                if(x!=null)set.Add(x);
        }
        return set;
    }
    static bool Straight(Instruction start,Instruction end,HashSet<Instruction> entries) {
        for(var p=start.Next;p!=null;p=p.Next){if(entries.Contains(p))return false;if(p==end)return true;}
        return false;
    }
    static string? Target(MethodReference m) {
        if(Sig(m,GO,"SetActive","System.Void","System.Boolean"))return "setactive";
        if(Sig(m,PS,"Play","System.Void"))return "play_noarg";
        if(Sig(m,PS,"Play","System.Void","System.Boolean"))return "play_bool";
        return null;
    }
    static string Action(string target,Instruction i,HashSet<Instruction> entries) {
        if(target=="play_noarg")return target;
        var p=Prev(i);var v=p!=null&&Straight(p,i,entries)?Boolean(p):null;
        return target+(v==1?"_true":v==0?"_false":"_unknown");
    }
    static FieldDefinition? LocalField(MethodDefinition m,Instruction? i) {
        if(i?.OpCode.Code!=Code.Ldfld || i.Operand is not FieldReference fr)return null;
        try {
            var f=fr.Resolve();
            if(f==null || f.Module!=m.Module || f.DeclaringType!=m.DeclaringType ||
               f.IsStatic || f.IsInitOnly || f.IsNotSerialized ||
               !(f.IsPublic || f.CustomAttributes.Any(a=>Typed(a.AttributeType,"UnityEngine.SerializeField"))))
                return null;
            return f;
        } catch(AssemblyResolutionException) {return null;}
    }
    static bool ThisLoad(MethodDefinition m,Instruction? i)=>m.HasThis && i?.OpCode.Code==Code.Ldarg_0;
    static Row? Candidate(MethodDefinition m,Instruction i,string action,HashSet<Instruction> entries) {
        if(m.DeclaringType.IsNested || m.DeclaringType.HasGenericParameters || !m.HasThis)return null;
        if(action!="setactive_true" && !action.StartsWith("play_",StringComparison.Ordinal))return null;
        if(action=="play_bool_unknown")return null;
        var receiver=action=="play_noarg"?Prev(i):Prev(Prev(i));
        if(receiver==null)return null;
        string target=action=="setactive_true"?GO:PS;
        bool gameObjectGetter=false;
        if(target==GO && Call(receiver) && receiver.Operand is MethodReference g &&
           Sig(g,Component,"get_gameObject",GO) && Typed(g.ReturnType,GO)) {
            gameObjectGetter=true;
            receiver=Prev(receiver);
            if(receiver==null)return null;
            if(ThisLoad(m,receiver)&&Straight(receiver,i,entries))
                return new(m.DeclaringType.Namespace,m.DeclaringType.Name,action,"same_this_gameobject",null,GO);
        }
        var field=LocalField(m,receiver);var first=Prev(receiver);
        if(field==null || first==null || !ThisLoad(m,first) || !Straight(first,i,entries))return null;
        string type=field.FieldType.FullName;
        if(!Scope(field.FieldType))return null;
        if(gameObjectGetter ? (type!=TF && type!=PS) : type!=target)return null;
        return new(m.DeclaringType.Namespace,m.DeclaringType.Name,action,
            gameObjectGetter?"same_this_serialized_component_gameobject":"same_this_serialized_field",field.Name,type);
    }
    static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> roots) {
        foreach(var t in roots){yield return t;foreach(var n in Types(t.NestedTypes))yield return n;}
    }
    static void Inc(Dictionary<string,int> counts,string k)=>counts[k]=counts.GetValueOrDefault(k)+1;
    static void Selftest() {
        using var module=ModuleDefinition.CreateModule("ActivationSynthetic",ModuleKind.Dll);
        var unity=new AssemblyNameReference("UnityEngine.CoreModule",new Version(0,0));
        var go=new TypeReference("UnityEngine","GameObject",module,unity);
        var type=new TypeDefinition("Test","Owner",TypeAttributes.Public,module.TypeSystem.Object);module.Types.Add(type);
        var field=new FieldDefinition("Target",FieldAttributes.Public,go);type.Fields.Add(field);
        var set=new MethodReference("SetActive",module.TypeSystem.Void,go){HasThis=true};
        set.Parameters.Add(new ParameterDefinition(module.TypeSystem.Boolean));
        var m=new MethodDefinition("Activate",MethodAttributes.Public,module.TypeSystem.Void);type.Methods.Add(m);
        var il=m.Body.GetILProcessor();
        var start=il.Create(OpCodes.Ldarg_0);var load=il.Create(OpCodes.Ldfld,field);
        var value=il.Create(OpCodes.Ldc_I4_1);var call=il.Create(OpCodes.Callvirt,set);
        il.Append(start);il.Append(load);il.Append(value);il.Append(call);il.Append(il.Create(OpCodes.Ret));
        Need(Target(set)=="setactive");Need(Action("setactive",call,Entries(m))=="setactive_true");
        Need(Candidate(m,call,"setactive_true",Entries(m))?.field=="Target");
        Need(Candidate(m,call,"setactive_true",new HashSet<Instruction>{load})==null);
        value.OpCode=OpCodes.Ldc_I4_0;
        Need(Action("setactive",call,Entries(m))=="setactive_false");
        Need(Candidate(m,call,"setactive_false",Entries(m))==null);
        value.OpCode=OpCodes.Ldc_I4_1;field.Attributes=FieldAttributes.Private;
        Need(Candidate(m,call,"setactive_true",Entries(m))==null);
        var fake=new TypeReference("UnityEngine","GameObject",module,new AssemblyNameReference("Spoof",new Version(0,0)));
        var wrong=new MethodReference("SetActive",module.TypeSystem.Void,fake){HasThis=true};
        wrong.Parameters.Add(new ParameterDefinition(module.TypeSystem.Boolean));Need(Target(wrong)==null);
        Console.WriteLine("GT_PARTICLE108_ACTIVATION_IL_SELFTEST_PASS");
    }
    static int Main(string[] args) {
        try {
            if(args.Length==1&&args[0]=="--selftest"){Selftest();return 0;}
            Need(args.Length==2&&!File.Exists(args[1]));
            using(var f=File.OpenRead(args[0]))Need(Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant()==ExpectedSha);
            using var asm=AssemblyDefinition.ReadAssembly(args[0],new ReaderParameters{ReadSymbols=false});
            var counts=new Dictionary<string,int>();var shapes=new Dictionary<string,int>();var rows=new List<Row>();
            int methods=0,instructions=0;
            foreach(var type in Types(asm.MainModule.Types))foreach(var m in type.Methods) {
                if(!m.HasBody)continue;
                methods++;instructions+=m.Body.Instructions.Count;
                var entries=Entries(m);
                foreach(var i in m.Body.Instructions) {
                    if(!Call(i)||i.Operand is not MethodReference mr||Target(mr) is not string target)continue;
                    var action=Action(target,i,entries);Inc(counts,action);
                    var row=Candidate(m,i,action,entries);
                    Inc(shapes,row?.origin??"unproven_or_nonactivating");
                    if(row!=null)rows.Add(row);
                }
            }
            Need(methods==19118&&instructions==491490&&counts.Values.Sum()==shapes.Values.Sum());
            var report=new{status="PRIVATE_EXACT_ACTIVATION_CALLS",source_methods_with_body=methods,source_instructions=instructions,
                typed_calls=counts,receiver_shapes=shapes,rows};
            File.WriteAllText(args[1],JsonSerializer.Serialize(report));
            Console.WriteLine("GT_PARTICLE108_ACTIVATION_IL_PRIVATE_STAGE_PASS");return 0;
        } catch(Exception e){Console.WriteLine("GT_PARTICLE108_ACTIVATION_IL_FAILURE "+e.GetType().Name);return 2;}
    }
}
