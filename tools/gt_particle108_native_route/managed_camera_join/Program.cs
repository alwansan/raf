// Static original IL census, no execution, no exported private identifiers.
using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Security.Cryptography;
using System.Text.Json;

internal static class Program
{
    const string ExpectedSha = "0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e";
    const string Camera = "UnityEngine.Camera", Depth = "UnityEngine.DepthTextureMode";
    const string Quality = "UnityEngine.QualitySettings", Shader = "UnityEngine.Shader";
    static void Need(bool v) { if (!v) throw new InvalidDataException("bounded_contract"); }
    static bool UnityScope(TypeReference t) => t.Scope is AssemblyNameReference a &&
        (a.Name == "UnityEngine" || a.Name == "UnityEngine.CoreModule");
    static bool Signature(MethodReference m, string owner, string name, bool instance, string result, params string[] args)
        => m.DeclaringType.FullName == owner && UnityScope(m.DeclaringType) && m.Name == name &&
           m.HasThis == instance && !m.HasGenericParameters && m.ReturnType.FullName == result &&
           m.Parameters.Select(p => p.ParameterType.FullName).SequenceEqual(args);
    static string? Target(MethodReference m)
    {
        if (Signature(m, Camera, "set_depthTextureMode", true, "System.Void", Depth) &&
            UnityScope(m.Parameters[0].ParameterType)) return "camera_depth_set";
        if (Signature(m, Camera, "get_depthTextureMode", true, Depth) &&
            UnityScope(m.ReturnType)) return "camera_depth_get";
        if (Signature(m, Quality, "set_softParticles", false, "System.Void", "System.Boolean")) return "quality_soft_set";
        if (Signature(m, Quality, "get_softParticles", false, "System.Boolean")) return "quality_soft_get";
        if (Signature(m, Shader, "EnableKeyword", false, "System.Void", "System.String")) return "shader_keyword_enable";
        if (Signature(m, Shader, "DisableKeyword", false, "System.Void", "System.String")) return "shader_keyword_disable";
        return null;
    }
    static Instruction? Prev(Instruction? i) {
        var p = i?.Previous; while (p != null && p.OpCode.Code == Code.Nop) p = p.Previous; return p;
    }
    static int? I4(Instruction? i) => i?.OpCode.Code switch {
        Code.Ldc_I4_M1 => -1, Code.Ldc_I4_0 => 0, Code.Ldc_I4_1 => 1, Code.Ldc_I4_2 => 2,
        Code.Ldc_I4_3 => 3, Code.Ldc_I4_4 => 4, Code.Ldc_I4_5 => 5, Code.Ldc_I4_6 => 6,
        Code.Ldc_I4_7 => 7, Code.Ldc_I4_8 => 8,
        Code.Ldc_I4 when i?.Operand is int n => n, Code.Ldc_I4_S when i?.Operand is sbyte n => n,
        _ => null
    };
    static bool Call(Instruction? i) => i != null && i.OpCode.Code is Code.Call or Code.Callvirt;
    static HashSet<Instruction> Entries(MethodDefinition m) {
        var set = new HashSet<Instruction>();
        foreach (var i in m.Body.Instructions) {
            if (i.Operand is Instruction t) set.Add(t);
            if (i.Operand is Instruction[] ts) foreach (var x in ts) set.Add(x);
        }
        foreach (var h in m.Body.ExceptionHandlers) {
            if (h.TryStart != null) set.Add(h.TryStart);
            if (h.TryEnd != null) set.Add(h.TryEnd);
            if (h.HandlerStart != null) set.Add(h.HandlerStart);
            if (h.HandlerEnd != null) set.Add(h.HandlerEnd);
            if (h.FilterStart != null) set.Add(h.FilterStart);
        }
        return set;
    }
    // Reject any branch or exception entry between the producer and consumer.
    static bool Straight(Instruction first, Instruction last, HashSet<Instruction> entries) {
        for (var p = first.Next; p != null; p = p.Next) {
            if (entries.Contains(p)) return false;
            if (p == last) return true;
        }
        return false;
    }
    static string DepthCategory(Instruction call, HashSet<Instruction> entries) {
        var p = Prev(call);
        if (p != null && Straight(p, call, entries) && I4(p) is int n)
            return n < 0 || n > 7 ? "constant_other" : (n & 1) != 0 ? "constant_depth_on" : "constant_depth_off";
        // A typed getter and constant OR in one straight block is a value
        // producer candidate, not proof the setter receiver is the same camera.
        if (p != null && p.OpCode.Code == Code.Or) {
            var literal = Prev(p); var getter = Prev(literal);
            if (I4(literal) is int mask && mask >= 0 && mask <= 7 && (mask & 1) != 0 &&
                Call(getter) && getter!.Operand is MethodReference g && Target(g) == "camera_depth_get" &&
                Straight(getter!, call, entries)) return "typed_get_or_depth_bit";
        }
        return "other_or_unproven";
    }
    static string SoftCategory(Instruction call, HashSet<Instruction> entries) {
        var p = Prev(call);
        return p != null && Straight(p, call, entries) && I4(p) is int n
            ? n == 0 ? "constant_false" : n == 1 ? "constant_true" : "constant_other" : "other_or_unproven";
    }
    static bool ExactSoftKeyword(Instruction call, HashSet<Instruction> entries) {
        var p = Prev(call);
        return p != null && Straight(p, call, entries) && p.OpCode.Code == Code.Ldstr &&
            p.Operand is string s && s == "SOFTPARTICLES_ON";
    }
    static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> roots) {
        foreach (var t in roots) { yield return t; foreach (var nested in Types(t.NestedTypes)) yield return nested; }
    }
    static void Inc(Dictionary<string,int> d, string k) { d[k] = d.GetValueOrDefault(k) + 1; }
    static string ReceiverShape(Instruction call, HashSet<Instruction> entries) {
        var value=Prev(call);
        if (value == null) return "other_or_unproven";
        if (DepthCategory(call,entries)=="typed_get_or_depth_bit") {
            var getter=Prev(Prev(value));var dup=Prev(getter);
            if (dup != null && dup.OpCode.Code==Code.Dup && Straight(dup,call,entries))
                return "duplicated_getter_receiver";
            return "other_or_unproven";
        }
        if (I4(value)==null) return "other_or_unproven";
        var receiver=Prev(value);
        if(receiver==null || !Straight(receiver,call,entries))return "other_or_unproven";
        if (Call(receiver) && receiver.Operand is MethodReference mr) {
            if (Signature(mr,Camera,"get_main",false,Camera) && UnityScope(mr.ReturnType))return "camera_main_return";
            if (Signature(mr,Camera,"get_current",false,Camera) && UnityScope(mr.ReturnType))return "camera_current_return";
            if (mr is GenericInstanceMethod gm && gm.Name=="GetComponent" && gm.HasThis &&
                (gm.DeclaringType.FullName=="UnityEngine.Component" || gm.DeclaringType.FullName=="UnityEngine.GameObject") &&
                UnityScope(gm.DeclaringType) && gm.Parameters.Count==0 && gm.GenericArguments.Count==1 &&
                gm.GenericArguments[0].FullName==Camera && UnityScope(gm.GenericArguments[0]))
                return "getcomponent_camera_return";
        }
        if ((receiver.OpCode.Code==Code.Ldfld || receiver.OpCode.Code==Code.Ldsfld) &&
            receiver.Operand is FieldReference field && field.FieldType.FullName==Camera && UnityScope(field.FieldType))
            return "typed_camera_field_load";
        return "other_or_unproven";
    }
    // Only exact straight-line receiver producers are admitted. No call graph
    // or field assignment is assumed to have executed on the selected instance.
    static bool ThisLoad(MethodDefinition m, Instruction? i)
        => m.HasThis && i != null && i.OpCode.Code == Code.Ldarg_0;
    static bool GetComponentCamera(Instruction? i) =>
        Call(i) && i!.Operand is GenericInstanceMethod gm &&
        gm.Name=="GetComponent" && gm.HasThis && gm.Parameters.Count==0 &&
        gm.ElementMethod.GenericParameters.Count==1 &&
        gm.ElementMethod.ReturnType is GenericParameter gp && gp.Type==GenericParameterType.Method && gp.Position==0 &&
        (gm.DeclaringType.FullName=="UnityEngine.Component" || gm.DeclaringType.FullName=="UnityEngine.GameObject") &&
        UnityScope(gm.DeclaringType) && gm.GenericArguments.Count==1 &&
        gm.GenericArguments[0].FullName==Camera && UnityScope(gm.GenericArguments[0]);
    static FieldDefinition? ExactLocalCameraField(FieldReference fr, ModuleDefinition module) {
        if (fr.FieldType.FullName!=Camera || !UnityScope(fr.FieldType)) return null;
        try {
            var f=fr.Resolve();
            return f!=null && f.Module==module && f.FieldType.FullName==Camera && UnityScope(f.FieldType) ? f : null;
        } catch(AssemblyResolutionException) {return null;}
    }
    static string Callback(MethodDefinition m) {
        if(!m.HasThis || m.HasGenericParameters || m.Parameters.Count!=0 || m.ReturnType.FullName!="System.Void")
            return "other";
        return m.Name switch {
            "Awake"=>"awake","Start"=>"start","OnEnable"=>"on_enable","OnDisable"=>"on_disable",
            "OnDestroy"=>"on_destroy","OnPreCull"=>"on_pre_cull","OnPreRender"=>"on_pre_render",
            "OnPostRender"=>"on_post_render","Update"=>"update","LateUpdate"=>"late_update",
            "FixedUpdate"=>"fixed_update",_=>"other"
        };
    }
    static Instruction? ExactReceiver(Instruction call, HashSet<Instruction> entries) {
        var v=Prev(call);
        if(v==null)return null;
        if(I4(v)!=null && Straight(v,call,entries))return Prev(v);
        if(DepthCategory(call,entries)=="typed_get_or_depth_bit") {
            var dup=Prev(Prev(Prev(v)));
            if(dup!=null && dup.OpCode.Code==Code.Dup && Straight(dup,call,entries))return Prev(dup);
        }
        return null;
    }
    static bool SameThisGet(MethodDefinition m, Instruction? get, Instruction last, HashSet<Instruction> entries) {
        var start=Prev(get);
        return GetComponentCamera(get) && ThisLoad(m,start) && Straight(start!,last,entries);
    }
    static Dictionary<string,int> FieldWrites(FieldDefinition field, MethodDefinition[] methods) {
        var result=new Dictionary<string,int>();
        foreach(var m in methods) {
            var entries=Entries(m);
            foreach(var i in m.Body.Instructions) {
                if(i.OpCode.Code!=Code.Stfld && i.OpCode.Code!=Code.Stsfld && i.OpCode.Code!=Code.Ldflda && i.OpCode.Code!=Code.Ldsflda)continue;
                if(i.Operand is not FieldReference fr || fr.Name!=field.Name ||
                   fr.DeclaringType.FullName!=field.DeclaringType.FullName ||
                   ExactLocalCameraField(fr,field.Module)!=field)continue;
                var p=Prev(i);
                if(i.OpCode.Code==Code.Stfld && p!=null && SameThisGet(m,p,i,entries) &&
                   ThisLoad(m,Prev(Prev(p))) && Straight(Prev(Prev(p))!,i,entries))
                    Inc(result,"same_this_getcomponent_store");
                else if(i.OpCode.Code==Code.Ldflda || i.OpCode.Code==Code.Ldsflda)Inc(result,"address_taken");
                else Inc(result,"other_store");
            }
        }
        return result;
    }
    static object ReceiverDetail(MethodDefinition m,Instruction call,HashSet<Instruction> entries,MethodDefinition[] methods) {
        var p=ExactReceiver(call,entries);
        var origin="unproven";
        string? fieldName=null;
        var writes=new Dictionary<string,int>();
        bool serializable=false;
        if(p!=null && SameThisGet(m,p,call,entries))origin="same_this_getcomponent";
        else if(p!=null && p.OpCode.Code==Code.Ldfld && p.Operand is FieldReference fr &&
                ThisLoad(m,Prev(p)) && Straight(Prev(p)!,call,entries) &&
                ExactLocalCameraField(fr,m.Module) is FieldDefinition f &&
                f.DeclaringType==m.DeclaringType && !f.IsStatic) {
            origin="same_this_camera_field";
            fieldName=f.Name;
            serializable=!f.IsInitOnly && !f.IsNotSerialized &&
                (f.IsPublic || f.CustomAttributes.Any(a=>a.AttributeType.FullName=="UnityEngine.SerializeField" && UnityScope(a.AttributeType)));
            writes=FieldWrites(f,methods);
        }
        return new {origin,callback=Callback(m),field_name=fieldName,field_serializable_candidate=serializable,field_write_shapes=writes};
    }
    static object Census(ModuleDefinition module) {
        var types=Types(module.Types).ToArray();
        var nameCounts=types.GroupBy(t=>(t.Namespace,t.Name)).ToDictionary(g=>g.Key,g=>g.Count());
        var rows=new List<object>();
        var methods=types.SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
        Need(methods.Length>0 && methods.Length<=100000);
        long instructions=0;
        foreach(var m in methods) {
            instructions+=m.Body.Instructions.Count;Need(instructions<=10000000);
            var entries=Entries(m);
            foreach(var i in m.Body.Instructions) {
                if (!Call(i) || i.Operand is not MethodReference target || Target(target)!="camera_depth_set")continue;
                var t=m.DeclaringType;
                rows.Add(new { ns=t.Namespace, name=t.Name, joinable=!t.IsNested && nameCounts[(t.Namespace,t.Name)]==1,
                    category=DepthCategory(i,entries), receiver=ReceiverShape(i,entries), detail=ReceiverDetail(m,i,entries,methods) });
            }
        }
        Need(rows.Count==17);
        return new {status="PRIVATE_EXACT_CAMERA_SETTER_CALLS",source_methods_with_body=methods.Length,source_instructions=instructions,rows};
    }
    static void SelfTest() {
        using var mod = ModuleDefinition.CreateModule("AuthoredControl", ModuleKind.Dll);
        var scope = new AssemblyNameReference("UnityEngine.CoreModule", new Version(0,0));
        var camera = new TypeReference("UnityEngine","Camera",mod,scope);
        var mode = new TypeReference("UnityEngine","DepthTextureMode",mod,scope,true);
        var set = new MethodReference("set_depthTextureMode",mod.TypeSystem.Void,camera){HasThis=true};
        set.Parameters.Add(new ParameterDefinition(mode));
        var get = new MethodReference("get_depthTextureMode",mode,camera){HasThis=true};
        Need(Target(set)=="camera_depth_set" && Target(get)=="camera_depth_get");
        var fake = new TypeReference("UnityEngine","Camera",mod,new AssemblyNameReference("AuthoredSpoof",new Version(0,0)));
        var spoof = new MethodReference("set_depthTextureMode",mod.TypeSystem.Void,fake){HasThis=true};
        spoof.Parameters.Add(new ParameterDefinition(mode)); Need(Target(spoof)==null);
        var type = new TypeDefinition("Authored","Fixture",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(type);
        var method = new MethodDefinition("Control",MethodAttributes.Static,mod.TypeSystem.Void);type.Methods.Add(method);
        var il=method.Body.GetILProcessor();
        il.Append(Instruction.Create(OpCodes.Ldnull));var zero=Instruction.Create(OpCodes.Ldc_I4_0);il.Append(zero);
        var a=Instruction.Create(OpCodes.Callvirt,set);il.Append(a);
        il.Append(Instruction.Create(OpCodes.Ldnull));il.Append(Instruction.Create(OpCodes.Ldc_I4_1));
        var b=Instruction.Create(OpCodes.Callvirt,set);il.Append(b);
        il.Append(Instruction.Create(OpCodes.Ldnull));il.Append(Instruction.Create(OpCodes.Dup));
        il.Append(Instruction.Create(OpCodes.Callvirt,get));il.Append(Instruction.Create(OpCodes.Ldc_I4_1));
        il.Append(Instruction.Create(OpCodes.Or));var c=Instruction.Create(OpCodes.Callvirt,set);il.Append(c);
        il.Append(Instruction.Create(OpCodes.Ret));
        var entries = Entries(method);
        Need(DepthCategory(a,entries)=="constant_depth_off");
        Need(DepthCategory(b,entries)=="constant_depth_on");
        Need(DepthCategory(c,entries)=="typed_get_or_depth_bit");
        entries.Add(a); Need(DepthCategory(a,entries)=="other_or_unproven");
        var q = new TypeReference("UnityEngine","QualitySettings",mod,scope);
        var qs = new MethodReference("set_softParticles",mod.TypeSystem.Void,q);
        qs.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Boolean));Need(Target(qs)=="quality_soft_set");
        var qi=Instruction.Create(OpCodes.Call,qs);
        il.InsertBefore(method.Body.Instructions.Last(),Instruction.Create(OpCodes.Ldc_I4_1));
        il.InsertBefore(method.Body.Instructions.Last(),qi);
        Need(SoftCategory(qi,Entries(method))=="constant_true");
        var sh = new TypeReference("UnityEngine","Shader",mod,scope);
        var kw = new MethodReference("EnableKeyword",mod.TypeSystem.Void,sh);
        kw.Parameters.Add(new ParameterDefinition(mod.TypeSystem.String));Need(Target(kw)=="shader_keyword_enable");
        var ki = Instruction.Create(OpCodes.Call,kw);il.InsertBefore(method.Body.Instructions.Last(),Instruction.Create(OpCodes.Ldstr,"SOFTPARTICLES_ON"));
        il.InsertBefore(method.Body.Instructions.Last(),ki);Need(ExactSoftKeyword(ki,Entries(method)));
        ki.Previous.Operand="WRONG_KEYWORD";Need(!ExactSoftKeyword(ki,Entries(method)));
        Need(ReceiverShape(c,Entries(method))=="duplicated_getter_receiver");
        // Authored exact instance receiver vs static/branch-entry controls.
        var instance=new MethodDefinition("OnEnable",MethodAttributes.Public,mod.TypeSystem.Void);
        type.Methods.Add(instance);
        var comp=new TypeReference("UnityEngine","Component",mod,scope);
        var generic=new MethodReference("GetComponent",mod.TypeSystem.Void,comp){HasThis=true};
        var gp=new GenericParameter("T",generic);generic.GenericParameters.Add(gp);generic.ReturnType=gp;
        var gm=new GenericInstanceMethod(generic);gm.GenericArguments.Add(camera);
        var ii=instance.Body.GetILProcessor();
        var th=Instruction.Create(OpCodes.Ldarg_0);ii.Append(th);
        var gc=Instruction.Create(OpCodes.Call,gm);ii.Append(gc);
        ii.Append(Instruction.Create(OpCodes.Ldc_I4_1));var sc=Instruction.Create(OpCodes.Callvirt,set);ii.Append(sc);
        ii.Append(Instruction.Create(OpCodes.Ret));
        var en=Entries(instance);
        Need(Callback(instance)=="on_enable" && SameThisGet(instance,gc,sc,en));
        Need(ExactReceiver(sc,en)==gc && !SameThisGet(method,gc,sc,en));
        en.Add(sc);Need(!SameThisGet(instance,gc,sc,en));
        Console.WriteLine("GT_PARTICLE108_CAMERA_CALLER_SELFTEST_PASS");
    }
    static int Main(string[] args) {
        try {
            if (args.Length == 1 && args[0]=="--selftest") { SelfTest(); return 0; }
            Need(args.Length==2 && !File.Exists(args[1]));
            var input=new FileInfo(args[0]);Need(input.Exists && input.Length==3211776 && input.LinkTarget==null);
            using(var bytes=input.OpenRead()) Need(Convert.ToHexString(SHA256.HashData(bytes)).Equals(ExpectedSha,StringComparison.OrdinalIgnoreCase));
            using var module=ModuleDefinition.ReadModule(input.FullName,new ReaderParameters { ReadingMode=ReadingMode.Deferred, ReadSymbols=false });
            Need(module.Assembly.Name.Name=="Assembly-CSharp");
            var report=JsonSerializer.Serialize(Census(module),new JsonSerializerOptions {WriteIndented=true});
            File.WriteAllText(args[1],report+"\n");
            Console.WriteLine("GT_PARTICLE108_CAMERA_CALLER_PRIVATE_ROWS_READY");
            return 0;
        } catch(Exception e) {
            Console.WriteLine("GT_PARTICLE108_CAMERA_CALLER_FAILURE "+e.GetType().Name);
            return 2;
        }
    }
}
