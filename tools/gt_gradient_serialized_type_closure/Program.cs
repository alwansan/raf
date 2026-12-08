// Original managed metadata census only: never execute the inspected assembly.
using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class Program
{
    static void Need(bool b){if(!b)throw new InvalidDataException("contract");}
    static string Scope(TypeReference t)=>t.Scope switch{
        AssemblyNameReference a=>a.Name,ModuleDefinition m=>m.Assembly.Name.Name,_=>""
    };
    static bool Unity(TypeReference t)=>Scope(t) is "UnityEngine" or "UnityEngine.CoreModule";
    static bool Core(TypeReference t)=>Scope(t) is "mscorlib" or "System.Runtime" or "System.Private.CoreLib" or "netstandard";
    static TypeDefinition? Local(TypeReference t,ModuleDefinition m)
    {
        if(t is TypeSpecification||t is GenericParameter)return null;
        if(t is TypeDefinition d&&d.Module==m)return d;
        if(t.Scope is ModuleDefinition md&&md==m||t.Scope is AssemblyNameReference a&&a.FullName==m.Assembly.Name.FullName)
            return m.GetType(t.FullName);
        return null;
    }
    static bool Primitive(TypeReference t)=>t.MetadataType is MetadataType.Boolean or MetadataType.Char or MetadataType.SByte or MetadataType.Byte or MetadataType.Int16 or MetadataType.UInt16 or MetadataType.Int32 or MetadataType.UInt32 or MetadataType.Int64 or MetadataType.UInt64 or MetadataType.Single or MetadataType.Double or MetadataType.String;
    static readonly HashSet<string> UnityData=new(StringComparer.Ordinal){
        "UnityEngine.Gradient","UnityEngine.Color","UnityEngine.Color32","UnityEngine.Vector2","UnityEngine.Vector3","UnityEngine.Vector4",
        "UnityEngine.Vector2Int","UnityEngine.Vector3Int","UnityEngine.Quaternion","UnityEngine.Rect","UnityEngine.RectInt","UnityEngine.Bounds",
        "UnityEngine.BoundsInt","UnityEngine.Matrix4x4","UnityEngine.AnimationCurve","UnityEngine.LayerMask","UnityEngine.Hash128"
    };
    static readonly HashSet<string> UnityRefs=new(StringComparer.Ordinal){
        "UnityEngine.Object","UnityEngine.Texture","UnityEngine.Texture2D","UnityEngine.Texture3D","UnityEngine.Texture2DArray","UnityEngine.Cubemap",
        "UnityEngine.RenderTexture","UnityEngine.Material","UnityEngine.Shader","UnityEngine.GameObject","UnityEngine.Component",
        "UnityEngine.Transform","UnityEngine.MonoBehaviour","UnityEngine.ScriptableObject","UnityEngine.Mesh","UnityEngine.Light","UnityEngine.Camera"
    };
    static readonly HashSet<string> Lifecycle=new(StringComparer.Ordinal){
        "Awake","OnEnable","OnDisable","OnDestroy","OnValidate","Reset","OnApplicationQuit","OnApplicationPause","OnApplicationFocus"
    };
    static readonly HashSet<string> Serialization=new(StringComparer.Ordinal){"OnBeforeSerialize","OnAfterDeserialize"};
    static readonly HashSet<string> InitAttrs=new(StringComparer.Ordinal){
        "UnityEditor.InitializeOnLoadAttribute","UnityEditor.InitializeOnLoadMethodAttribute","UnityEditor.Callbacks.DidReloadScripts",
        "UnityEngine.RuntimeInitializeOnLoadMethodAttribute","UnityEngine.ExecuteAlways","UnityEngine.ExecuteInEditMode",
        "System.Runtime.CompilerServices.ModuleInitializerAttribute","System.Runtime.Serialization.OnDeserializedAttribute",
        "System.Runtime.Serialization.OnDeserializingAttribute","System.Runtime.Serialization.OnSerializedAttribute","System.Runtime.Serialization.OnSerializingAttribute"
    };
    static int Attr(IEnumerable<CustomAttribute> a)=>a.Count(x=>InitAttrs.Contains(x.AttributeType.FullName));
    static string Simple(string n)=>n[(n.LastIndexOf('.')+1)..];
    static bool ObjectBase(TypeReference? t)=>t!=null&&Unity(t)&&UnityRefs.Contains(t.FullName);
    static bool CoreBase(TypeReference? t)=>t!=null&&Core(t)&&t.FullName is "System.Object" or "System.ValueType" or "System.Enum";
    static bool Candidate(FieldDefinition f)=>!f.IsStatic&&!f.IsLiteral&&!f.IsInitOnly&&!f.IsNotSerialized&&
        (f.IsPublic||f.CustomAttributes.Any(x=>Unity(x.AttributeType)&&x.AttributeType.FullName is "UnityEngine.SerializeField" or "UnityEngine.SerializeReference"));
    static bool SerializeReference(FieldDefinition f)=>f.CustomAttributes.Any(x=>Unity(x.AttributeType)&&x.AttributeType.FullName=="UnityEngine.SerializeReference");
    static bool ListType(TypeReference t)=>t is GenericInstanceType g&&g.GenericArguments.Count==1&&g.ElementType.FullName=="System.Collections.Generic.List"+((char)96)+"1"&&Scope(g.ElementType) is "mscorlib" or "System.Collections" or "System.Private.CoreLib" or "netstandard";
    static TypeReference? Unwrap(TypeReference t)
    {
        if(t is ArrayType a)return a.IsVector&&a.Rank==1?a.ElementType:null;
        if(ListType(t))return ((GenericInstanceType)t).GenericArguments[0];
        return t is TypeSpecification||t is GenericParameter?null:t;
    }
    static bool? IsObject(TypeDefinition d,ModuleDefinition m)
    {
        var seen=new HashSet<string>(StringComparer.Ordinal);
        TypeReference? t=d;
        while(t!=null){
            if(ObjectBase(t))return true;
            if(CoreBase(t))return false;
            var a=Local(t,m);if(a==null)return null;
            Need(seen.Add(a.FullName)&&seen.Count<=64);t=a.BaseType;
        }
        return null;
    }
    sealed class Census
    {
        public int types,base_local,base_engine_or_core,base_unresolved,base_null;
        public int fields,excluded_fields,serialize_reference_fields,primitive_fields,known_unity_data_fields,unity_object_fields,
            local_enum_fields,local_inline_fields,unsupported_fields;
        public int array_or_list_fields,local_object_fields,interfaces,serialization_interfaces,unresolved_interfaces,
            lifecycle_methods,serialization_methods,explicit_serialization_overrides,initialization_attributes,instance_constructors,static_constructors;
        public int constructor_methods_scanned,constructor_body_missing,constructor_instructions,constructor_exception_handlers,
            constructor_branch_instructions,constructor_call_sites,constructor_local_ctor_calls,constructor_local_method_calls,
            constructor_engine_core_ctor_calls,constructor_other_external_calls,constructor_unresolved_calls,constructor_indirect_calls,
            constructor_virtual_calls,constructor_field_write_sites,constructor_static_field_writes,constructor_dynamic_operations;
    }
    static void Interface(TypeReference t,ModuleDefinition m,Census q,HashSet<string> seen)
    {
        string key=Scope(t)+":"+t.FullName;if(!seen.Add(key))return;
        Need(seen.Count<=128);
        if(Unity(t)&&t.FullName=="UnityEngine.ISerializationCallbackReceiver"){q.serialization_interfaces++;return;}
        var d=Local(t,m);
        if(d==null||!d.IsInterface){q.unresolved_interfaces++;return;}
        foreach(var i in d.Interfaces)Interface(i.InterfaceType,m,q,seen);
    }
    static void Constructor(MethodDefinition x,ModuleDefinition m,Census q)
    {
        q.constructor_methods_scanned++;
        if(!x.HasBody){q.constructor_body_missing++;return;}
        var b=x.Body;Need(b.Instructions.Count<=65536&&b.ExceptionHandlers.Count<=1024);
        q.constructor_instructions+=b.Instructions.Count;q.constructor_exception_handlers+=b.ExceptionHandlers.Count;
        foreach(var i in b.Instructions)
        {
            var c=i.OpCode.Code;
            if(i.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch)q.constructor_branch_instructions++;
            if(c is Code.Stfld or Code.Stsfld){q.constructor_field_write_sites++;if(c==Code.Stsfld)q.constructor_static_field_writes++;}
            if(c is Code.Ldftn or Code.Ldvirtftn or Code.Ldtoken or Code.Jmp)q.constructor_dynamic_operations++;
            if(c==Code.Calli){q.constructor_call_sites++;q.constructor_indirect_calls++;continue;}
            if(c is not (Code.Call or Code.Callvirt or Code.Newobj))continue;
            q.constructor_call_sites++;if(c==Code.Callvirt)q.constructor_virtual_calls++;
            if(i.Operand is not MethodReference target){q.constructor_unresolved_calls++;continue;}
            var d=Local(target.DeclaringType,m);
            if(d!=null){
                // Exact local signature only. Generic substitutions or ambiguous
                // overloads remain unresolved rather than guessed.
                var matches=d.Methods.Where(z=>z.FullName==target.FullName).ToArray();
                if(matches.Length!=1)q.constructor_unresolved_calls++;
                else if(matches[0].IsConstructor)q.constructor_local_ctor_calls++;
                else q.constructor_local_method_calls++;
            }else if((Unity(target.DeclaringType)||Core(target.DeclaringType))&&target.Name==".ctor")
                q.constructor_engine_core_ctor_calls++;
            else q.constructor_other_external_calls++;
        }
    }
    static Census Scan(AssemblyDefinition a,string root,string dataField,string[] gradientFields)
    {
        Need(a.Name.Name=="Assembly-CSharp"&&a.Modules.Count==1&&gradientFields.Length==3&&gradientFields.Distinct(StringComparer.Ordinal).Count()==3);
        var m=a.MainModule;var rt=m.GetType(root);Need(rt!=null);
        var field=rt!.Fields.Where(x=>x.Name==dataField&&Candidate(x)).ToArray();Need(field.Length==1);
        var data=Local(field[0].FieldType,m);Need(data!=null);
        foreach(string n in gradientFields)
            Need(data!.Fields.Count(f=>f.Name==n&&Candidate(f)&&f.FieldType is ArrayType ar&&ar.IsVector&&ar.Rank==1&&Unity(ar.ElementType)&&ar.ElementType.FullName=="UnityEngine.Gradient")==1);
        var q=new Census();var seen=new HashSet<string>(StringComparer.Ordinal);
        var pending=new Queue<TypeDefinition>();pending.Enqueue(rt);pending.Enqueue(data!);
        var interfaces=new HashSet<string>(StringComparer.Ordinal);
        while(pending.Count>0)
        {
            var d=pending.Dequeue();if(!seen.Add(d.FullName))continue;
            Need(seen.Count<=256&&d.Fields.Count<=4096&&d.Methods.Count<=4096&&d.Interfaces.Count<=1024);
            q.types++;
            q.initialization_attributes+=Attr(d.CustomAttributes);
            if(d.BaseType==null)q.base_null++;
            else if(ObjectBase(d.BaseType)||CoreBase(d.BaseType))q.base_engine_or_core++;
            else if(Local(d.BaseType,m) is TypeDefinition b){q.base_local++;pending.Enqueue(b);}
            else q.base_unresolved++;
            foreach(var i in d.Interfaces){q.interfaces++;Interface(i.InterfaceType,m,q,interfaces);}
            foreach(var method in d.Methods){
                q.initialization_attributes+=Attr(method.CustomAttributes);
                if(Lifecycle.Contains(Simple(method.Name)))q.lifecycle_methods++;
                if(Serialization.Contains(Simple(method.Name)))q.serialization_methods++;
                q.explicit_serialization_overrides+=method.Overrides.Count(o=>Unity(o.DeclaringType)&&o.DeclaringType.FullName=="UnityEngine.ISerializationCallbackReceiver"&&Serialization.Contains(Simple(o.Name)));
                if(method.IsConstructor){if(method.IsStatic)q.static_constructors++;else q.instance_constructors++;Constructor(method,m,q);}
            }
            foreach(var f in d.Fields)
            {
                if(!Candidate(f)){q.excluded_fields++;continue;}
                q.fields++;
                if(SerializeReference(f)){q.serialize_reference_fields++;q.unsupported_fields++;continue;}
                var t=Unwrap(f.FieldType);
                if(t==null){q.unsupported_fields++;continue;}
                if(t!=f.FieldType)q.array_or_list_fields++;
                if(Primitive(t)){q.primitive_fields++;continue;}
                if(Unity(t)&&UnityData.Contains(t.FullName)){q.known_unity_data_fields++;continue;}
                if(ObjectBase(t)){q.unity_object_fields++;continue;}
                var local=Local(t,m);
                if(local==null){q.unsupported_fields++;continue;}
                if(local.IsEnum){q.local_enum_fields++;continue;}
                var obj=IsObject(local,m);
                if(obj==true){q.local_object_fields++;continue;}
                if(obj==false&&local.IsSerializable&&!local.IsInterface&&!local.IsAbstract&&!local.HasGenericParameters){
                    q.local_inline_fields++;pending.Enqueue(local);continue;
                }
                q.unsupported_fields++;
            }
        }
        Need(q.fields==q.primitive_fields+q.known_unity_data_fields+q.unity_object_fields+q.local_enum_fields+q.local_inline_fields+q.local_object_fields+q.unsupported_fields);
        Need(q.types==q.base_null+q.base_engine_or_core+q.base_local+q.base_unresolved);
        Need(q.constructor_methods_scanned==q.instance_constructors+q.static_constructors);
        Need(q.constructor_call_sites==q.constructor_local_ctor_calls+q.constructor_local_method_calls+q.constructor_engine_core_ctor_calls+q.constructor_other_external_calls+q.constructor_unresolved_calls+q.constructor_indirect_calls);
        return q;
    }
    static string Hash(string p)
    {
        var f=new FileInfo(p);Need(f.Exists&&f.Length is >0 and <=134217728&&(f.Attributes&FileAttributes.ReparsePoint)==0);
        using var s=f.OpenRead();return Convert.ToHexString(SHA256.HashData(s)).ToLowerInvariant();
    }
    static JsonDocument Doc(string p,int max)
    {
        var f=new FileInfo(p);Need(f.Exists&&f.Length>0&&f.Length<=max&&(f.Attributes&FileAttributes.ReparsePoint)==0);
        return JsonDocument.Parse(File.ReadAllBytes(p));
    }
    static readonly JsonSerializerOptions Options=new(){IncludeFields=true};
    static void Actual(string[] args)
    {
        Need(args.Length==3);
        using var doc=Doc(args[1],65536);var h=doc.RootElement;
        Need(h.EnumerateObject().Count()==5&&h.GetProperty("assembly").GetString()=="Assembly-CSharp.dll");
        var ns=h.GetProperty("namespace").GetString();var name=h.GetProperty("root_class").GetString();
        var f=h.GetProperty("root_field").GetString();
        var g=h.GetProperty("gradient_fields").EnumerateArray().Select(x=>x.GetString()!).ToArray();
        Need(ns!=null&&ns.Length<=512&&name!=null&&name.Length is >0 and <=512&&f!=null&&f.Length is >0 and <=512&&g.All(x=>x!=null&&x.Length is >0 and <=512));
        var sha=Hash(args[0]);Need(sha==args[2]);
        using var a=AssemblyDefinition.ReadAssembly(args[0],new ReaderParameters{ReadSymbols=false});
        var c=Scan(a,(ns!.Length==0?"":ns+".")+name,f!,g);
        Need(Hash(args[0])==sha);
        Console.WriteLine("GT_GRADIENT_SERIALIZED_TYPE_CLOSURE_CENSUS "+JsonSerializer.Serialize(new{
            scope="original_managed_reachable_serialization_candidate_fields_and_direct_constructor_IL",
            original_assembly_pin_exact=true,census=c,
            exact_runtime_serialization_type_closure_verified=false,constructor_transitive_call_closure_verified=false,
            callback_safety_verified=false,rebuilt_field_type_verified=false,original_serialized_asset_import_verified=false,
            runtime_reachability_verified=false,production=false,device=false,XAPK=false
        },Options));
    }
    static Census Fixture(Action<ModuleDefinition,TypeDefinition,TypeDefinition,AssemblyNameReference>? extra=null)
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Assembly-CSharp",new Version(1,0)),"Assembly-CSharp",ModuleKind.Dll);
        var m=a.MainModule;var u=new AssemblyNameReference("UnityEngine.CoreModule",new Version(0,0));m.AssemblyReferences.Add(u);
        var rt=new TypeDefinition("Fixture","Root",TypeAttributes.Public|TypeAttributes.Class,new TypeReference("UnityEngine","ScriptableObject",m,u));
        var d=new TypeDefinition("Fixture","Data",TypeAttributes.Public|TypeAttributes.Class|TypeAttributes.Serializable,m.TypeSystem.Object);
        m.Types.Add(rt);m.Types.Add(d);
        rt.Fields.Add(new FieldDefinition("data",FieldAttributes.Public,d));
        var g=new TypeReference("UnityEngine","Gradient",m,u);
        foreach(string n in new[]{"a","b","c"})d.Fields.Add(new FieldDefinition(n,FieldAttributes.Public,new ArrayType(g)));
        extra?.Invoke(m,rt,d,u);
        return Scan(a,"Fixture.Root","data",new[]{"a","b","c"});
    }
    static MethodDefinition Ctor(TypeDefinition d,ModuleDefinition m)
    {
        var c=new MethodDefinition(".ctor",MethodAttributes.Public|MethodAttributes.SpecialName|MethodAttributes.RTSpecialName,m.TypeSystem.Void);
        d.Methods.Add(c);c.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));return c;
    }
    static void Selftest()
    {
        var q=Fixture();Need(q.types==2&&q.local_inline_fields==1&&q.known_unity_data_fields==3&&q.array_or_list_fields==3);
        q=Fixture((m,r,d,u)=>d.Fields.Add(new FieldDefinition("texture",FieldAttributes.Public,new TypeReference("UnityEngine","Texture2D",m,u))));Need(q.unity_object_fields==1);
        q=Fixture((m,r,d,u)=>d.Fields.Add(new FieldDefinition("private",FieldAttributes.Private,m.TypeSystem.Int32)));Need(q.excluded_fields==1);
        q=Fixture((m,r,d,u)=>d.Fields.Add(new FieldDefinition("unknown",FieldAttributes.Public,new TypeReference("Other","Data",m,new AssemblyNameReference("Other",new Version(1,0))))));Need(q.unsupported_fields==1);
        q=Fixture((m,r,d,u)=>{d.Fields.Add(new FieldDefinition("recursive",FieldAttributes.Public,d));});Need(q.types==2&&q.local_inline_fields==2);
        q=Fixture((m,r,d,u)=>{var v=new TypeDefinition("Fixture","Other",TypeAttributes.Public|TypeAttributes.Class|TypeAttributes.Serializable,m.TypeSystem.Object);m.Types.Add(v);v.Methods.Add(new MethodDefinition("OnEnable",MethodAttributes.Private,m.TypeSystem.Void));d.Fields.Add(new FieldDefinition("nested",FieldAttributes.Public,v));});Need(q.types==3&&q.lifecycle_methods==1);
        q=Fixture((m,r,d,u)=>d.Interfaces.Add(new InterfaceImplementation(new TypeReference("UnityEngine","ISerializationCallbackReceiver",m,u))));Need(q.serialization_interfaces==1);
        q=Fixture((m,r,d,u)=>{var c=Ctor(d,m);var body=c.Body.GetILProcessor();var x=new MethodReference(".ctor",m.TypeSystem.Void,m.TypeSystem.Object){HasThis=true};body.InsertBefore(c.Body.Instructions[0],Instruction.Create(OpCodes.Call,x));});Need(q.constructor_call_sites==1&&q.constructor_engine_core_ctor_calls==1);
        q=Fixture((m,r,d,u)=>{var c=Ctor(d,m);var other=new MethodDefinition("Helper",MethodAttributes.Private|MethodAttributes.Static,m.TypeSystem.Void);d.Methods.Add(other);c.Body.GetILProcessor().InsertBefore(c.Body.Instructions[0],Instruction.Create(OpCodes.Call,other));});Need(q.constructor_local_method_calls==1);
        q=Fixture((m,r,d,u)=>{var c=Ctor(d,m);var x=new MethodReference("Unknown",m.TypeSystem.Void,new TypeReference("Outside","Type",m,new AssemblyNameReference("Outside",new Version(1,0))));c.Body.GetILProcessor().InsertBefore(c.Body.Instructions[0],Instruction.Create(OpCodes.Call,x));});Need(q.constructor_other_external_calls==1);
        q=Fixture((m,r,d,u)=>{var x=new FieldDefinition("poly",FieldAttributes.Public,d);d.Fields.Add(x);var t=new TypeReference("UnityEngine","SerializeReference",m,u);x.CustomAttributes.Add(new CustomAttribute(new MethodReference(".ctor",m.TypeSystem.Void,t){HasThis=true}));});Need(q.serialize_reference_fields==1&&q.unsupported_fields==1);
        q=Fixture((m,r,d,u)=>{var t=new TypeDefinition("Fixture","Object",TypeAttributes.Public|TypeAttributes.Class,new TypeReference("UnityEngine","ScriptableObject",m,u));m.Types.Add(t);d.Fields.Add(new FieldDefinition("obj",FieldAttributes.Public,t));});Need(q.local_object_fields==1&&q.types==2);
        Console.WriteLine("GT_GRADIENT_SERIALIZED_TYPE_CLOSURE_CONTROLS_PASS=12");
    }
    static int Main(string[] args)
    {
        try{if(args.Length==1&&args[0]=="--selftest")Selftest();else Actual(args);return 0;}
        catch(Exception){Console.WriteLine("GT_GRADIENT_SERIALIZED_TYPE_CLOSURE_INCONCLUSIVE");return 2;}
    }
}
