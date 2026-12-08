// Bounded metadata-only census. Never execute a managed method or load an asset.
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.RegularExpressions;
using Mono.Cecil;

internal static class Program
{
    static readonly HashSet<string> Lifecycle = new(StringComparer.Ordinal)
    {
        "Awake","OnEnable","OnDisable","OnDestroy","OnValidate","Reset",
        "OnApplicationQuit","OnApplicationPause","OnApplicationFocus"
    };
    static readonly HashSet<string> Serialization = new(StringComparer.Ordinal)
    {
        "OnBeforeSerialize","OnAfterDeserialize"
    };
    static readonly HashSet<string> InitAttributes = new(StringComparer.Ordinal)
    {
        "UnityEditor.InitializeOnLoadAttribute","UnityEditor.InitializeOnLoadMethodAttribute",
        "UnityEditor.Callbacks.DidReloadScripts","UnityEngine.RuntimeInitializeOnLoadMethodAttribute",
        "UnityEngine.ExecuteAlways","UnityEngine.ExecuteInEditMode",
        "System.Runtime.CompilerServices.ModuleInitializerAttribute",
        "System.Runtime.Serialization.OnDeserializedAttribute",
        "System.Runtime.Serialization.OnDeserializingAttribute",
        "System.Runtime.Serialization.OnSerializedAttribute",
        "System.Runtime.Serialization.OnSerializingAttribute"
    };
    static void Need(bool ok) { if (!ok) throw new InvalidDataException("boundary"); }
    static string Scope(TypeReference t) => t.Scope switch
    {
        AssemblyNameReference a => a.Name,
        ModuleDefinition m => m.Assembly.Name.Name,
        _ => ""
    };
    static bool UnityScope(TypeReference t) => Scope(t) is "UnityEngine" or "UnityEngine.CoreModule";
    static bool Terminal(TypeReference t) =>
        (t.FullName == "UnityEngine.ScriptableObject" && UnityScope(t)) ||
        ((t.FullName is "System.Object" or "System.ValueType") &&
         (Scope(t) is "mscorlib" or "System.Runtime" or "System.Private.CoreLib" or "netstandard"));
    static bool Primitive(TypeReference t) => t.MetadataType is
        MetadataType.Boolean or MetadataType.Char or MetadataType.SByte or MetadataType.Byte or
        MetadataType.Int16 or MetadataType.UInt16 or MetadataType.Int32 or MetadataType.UInt32 or
        MetadataType.Int64 or MetadataType.UInt64 or MetadataType.Single or MetadataType.Double or MetadataType.String;
    static bool Gradient(TypeReference t) => t is ArrayType a && a.Rank==1 && a.IsVector &&
        a.ElementType.FullName=="UnityEngine.Gradient" && UnityScope(a.ElementType);
    static IEnumerable<TypeDefinition> Flatten(IEnumerable<TypeDefinition> roots, int depth=0)
    {
        Need(depth<=32);
        foreach (var t in roots)
        {
            yield return t;
            foreach (var n in Flatten(t.NestedTypes, depth+1)) yield return n;
        }
    }
    static TypeDefinition? Local(TypeReference t, ModuleDefinition m, Dictionary<string,TypeDefinition> types)
    {
        if (t is TypeSpecification || t is GenericParameter) return null;
        if (t is TypeDefinition d && d.Module==m) return d;
        if (t.Scope is ModuleDefinition md && md==m ||
            t.Scope is AssemblyNameReference a && a.FullName==m.Assembly.Name.FullName)
            return types.GetValueOrDefault(t.FullName);
        return null;
    }
    static int Attr(IEnumerable<CustomAttribute> a) => a.Count(x=>InitAttributes.Contains(x.AttributeType.FullName));
    static string Simple(string n) => n[(n.LastIndexOf('.')+1)..];
    public sealed class Surface
    {
        public int Types {get;set;}
        public int Methods {get;set;}
        public int LifecycleMethods {get;set;}
        public int SerializationMethods {get;set;}
        public int InstanceConstructors {get;set;}
        public int StaticConstructors {get;set;}
        public int TypeInitializationAttributes {get;set;}
        public int MethodInitializationAttributes {get;set;}
        public int ExplicitSerializationOverrides {get;set;}
        public int InterfaceOccurrences {get;set;}
        public int DirectSerializationInterfaceOccurrences {get;set;}
        public int OtherInterfaceOccurrences {get;set;}
        public int TerminalBaseEdges {get;set;}
        public int UnresolvedBaseEdges {get;set;}
        public int NullBaseEdges {get;set;}
        public int OtherLocalFieldTypeEdges {get;set;}
        public int OtherExternalOrUnsupportedFieldTypeEdges {get;set;}
        public int GradientVectorFieldOccurrences {get;set;}
    }
    static Surface Chain(TypeDefinition start, ModuleDefinition m, Dictionary<string,TypeDefinition> types)
    {
        var q=new Surface();
        var seen=new HashSet<TypeDefinition>();
        TypeDefinition? t=start;
        while(t!=null)
        {
            Need(seen.Add(t) && seen.Count<=64 && t.Methods.Count<=4096 &&
                t.Fields.Count<=4096 && t.Interfaces.Count<=1024);
            q.Types++;q.Methods+=t.Methods.Count;
            q.TypeInitializationAttributes+=Attr(t.CustomAttributes);
            foreach(var x in t.Methods)
            {
                if(Lifecycle.Contains(Simple(x.Name)))q.LifecycleMethods++;
                if(Serialization.Contains(Simple(x.Name)))q.SerializationMethods++;
                if(x.IsConstructor){if(x.IsStatic)q.StaticConstructors++;else q.InstanceConstructors++;}
                q.MethodInitializationAttributes+=Attr(x.CustomAttributes);
                q.ExplicitSerializationOverrides+=x.Overrides.Count(o=>
                    o.DeclaringType.FullName=="UnityEngine.ISerializationCallbackReceiver" &&
                    UnityScope(o.DeclaringType) && Serialization.Contains(Simple(o.Name)));
            }
            foreach(var i in t.Interfaces)
            {
                q.InterfaceOccurrences++;
                if(i.InterfaceType.FullName=="UnityEngine.ISerializationCallbackReceiver" && UnityScope(i.InterfaceType))
                    q.DirectSerializationInterfaceOccurrences++;
                else q.OtherInterfaceOccurrences++;
            }
            foreach(var f in t.Fields)
            {
                if(f.IsStatic || f.IsLiteral || f.IsNotSerialized)continue;
                var ft=f.FieldType;
                if(Gradient(ft)){q.GradientVectorFieldOccurrences++;continue;}
                if(Primitive(ft))continue;
                if(ft is ArrayType arr && arr.IsVector)ft=arr.ElementType;
                if(Primitive(ft))continue;
                if(Local(ft,m,types)!=null)q.OtherLocalFieldTypeEdges++;
                else q.OtherExternalOrUnsupportedFieldTypeEdges++;
            }
            if(t.BaseType==null){q.NullBaseEdges++;break;}
            if(Terminal(t.BaseType)){q.TerminalBaseEdges++;break;}
            var b=Local(t.BaseType,m,types);
            if(b==null){q.UnresolvedBaseEdges++;break;}
            t=b;
        }
        return q;
    }
    public sealed record Report(int ExactGradientArrayFields,Surface Root,Surface Data,
        bool SameType, bool CallbackSafetyVerified, bool CompleteSerializedTypeClosureVerified);
    static Report Scan(AssemblyDefinition a,string root,string field,string[] fields)
    {
        Need(a.Modules.Count==1 && a.Name.Name=="Assembly-CSharp" && fields.Length==3 &&
            fields.Distinct(StringComparer.Ordinal).Count()==3);
        var m=a.MainModule;
        var all=Flatten(m.Types).Take(50001).ToArray();
        Need(all.Length>0 && all.Length<=50000);
        var types=all.ToDictionary(x=>x.FullName,StringComparer.Ordinal);
        Need(types.TryGetValue(root,out var rt) && rt!=null && !rt.IsInterface && !rt.HasGenericParameters);
        var rootType=rt!;
        var ff=rootType.Fields.Where(x=>x.Name==field && !x.IsStatic).ToArray();
        Need(ff.Length==1);
        var dt=Local(ff[0].FieldType,m,types);
        Need(dt!=null && !dt.HasGenericParameters);
        var dataType=dt!;
        int exact=fields.Count(n=>dataType.Fields.Count(f=>f.Name==n && !f.IsStatic && Gradient(f.FieldType))==1);
        Need(exact==3);
        return new Report(exact,Chain(rootType,m,types),Chain(dataType,m,types),rootType==dataType,false,false);
    }
    static string Hash(string path)
    {
        var f=new FileInfo(path);Need(f.Exists && f.Length>0 && f.Length<=128L*1024*1024 &&
            (f.Attributes & FileAttributes.ReparsePoint)==0);
        using var s=f.OpenRead();
        return Convert.ToHexString(SHA256.HashData(s)).ToLowerInvariant();
    }
    static string Text(string path,int max)
    {
        var f=new FileInfo(path);Need(f.Exists && f.Length>0 && f.Length<=max &&
            (f.Attributes & FileAttributes.ReparsePoint)==0);
        return File.ReadAllText(path);
    }
    static void Actual(string[] args)
    {
        Need(args.Length==4);
        using var doc=JsonDocument.Parse(Text(args[2],65536));
        var q=doc.RootElement;
        Need(q.GetProperty("assembly").GetString()=="Assembly-CSharp");
        string root=q.GetProperty("fullName").GetString()!,field=q.GetProperty("root").GetString()!;
        var fields=q.GetProperty("fields").EnumerateArray().Select(x=>x.GetString()!).ToArray();
        Need(!string.IsNullOrEmpty(root) && root.Length<=1024 && !string.IsNullOrEmpty(field) &&
            field.Length<=256 && fields.All(x=>!string.IsNullOrEmpty(x)&&x.Length<=256));
        string original=q.GetProperty("pluginSha").GetString()!,rebuilt=Text(args[3],256).Trim();
        Need(Regex.IsMatch(original,"^[0-9a-f]{64}$") && Regex.IsMatch(rebuilt,"^[0-9a-f]{64}$"));
        Need(Hash(args[0])==original && Hash(args[1])==rebuilt);
        using var oa=AssemblyDefinition.ReadAssembly(args[0],new ReaderParameters{ReadSymbols=false});
        using var ra=AssemblyDefinition.ReadAssembly(args[1],new ReaderParameters{ReadSymbols=false});
        var o=Scan(oa,root,field,fields);var r=Scan(ra,root,field,fields);
        Need(Hash(args[0])==original && Hash(args[1])==rebuilt);
        Console.WriteLine("GT_GRADIENT_CALLBACK_SURFACE_CENSUS "+JsonSerializer.Serialize(new
        {
            scope="metadata_only_root_data_and_local_base_chains",
            original=o,rebuilt=r,assembly_pins_before_after=true,
            callback_safety_verified=false,complete_serialized_type_closure_verified=false,
            original_serialized_asset_import_verified=false,runtime_reachability_verified=false,
            production=false,device=false,XAPK=false
        }));
    }
    static (AssemblyDefinition,TypeDefinition,TypeDefinition,AssemblyNameReference) Fixture()
    {
        var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Assembly-CSharp",new Version(1,0)),"Assembly-CSharp",ModuleKind.Dll);
        var m=a.MainModule;
        var u=new AssemblyNameReference("UnityEngine.CoreModule",new Version(0,0));m.AssemblyReferences.Add(u);
        var so=new TypeReference("UnityEngine","ScriptableObject",m,u);
        var g=new TypeReference("UnityEngine","Gradient",m,u);
        var root=new TypeDefinition("Fixture","Root",TypeAttributes.Public|TypeAttributes.Class,so);
        var data=new TypeDefinition("Fixture","Data",TypeAttributes.Public|TypeAttributes.Class,m.TypeSystem.Object);
        m.Types.Add(root);m.Types.Add(data);
        root.Fields.Add(new FieldDefinition("root",FieldAttributes.Public,data));
        foreach(var n in new[]{"a","b","c"})data.Fields.Add(new FieldDefinition(n,FieldAttributes.Public,new ArrayType(g)));
        return(a,root,data,u);
    }
    static Report TestScan(AssemblyDefinition a)=>Scan(a,"Fixture.Root","root",new[]{"a","b","c"});
    static void Reject(Action a){try{a();}catch(InvalidDataException){return;}throw new InvalidDataException("negative");}
    static void Selftest()
    {
        int count=0;
        void Test(Action<AssemblyDefinition,TypeDefinition,TypeDefinition,AssemblyNameReference> f)
        {var x=Fixture();using var a=x.Item1;f(a,x.Item2,x.Item3,x.Item4);count++;}
        Test((a,r,d,u)=>{var x=TestScan(a);Need(x.ExactGradientArrayFields==3&&x.Root.TerminalBaseEdges==1&&x.Data.TerminalBaseEdges==1&&!x.CallbackSafetyVerified);});
        Test((a,r,d,u)=>{r.Methods.Add(new MethodDefinition("OnEnable",MethodAttributes.Private,a.MainModule.TypeSystem.Void));d.Methods.Add(new MethodDefinition("UnityEngine.ISerializationCallbackReceiver.OnAfterDeserialize",MethodAttributes.Private,a.MainModule.TypeSystem.Void));var x=TestScan(a);Need(x.Root.LifecycleMethods==1&&x.Data.SerializationMethods==1);});
        Test((a,r,d,u)=>{d.Interfaces.Add(new InterfaceImplementation(new TypeReference("UnityEngine","ISerializationCallbackReceiver",a.MainModule,u)));Need(TestScan(a).Data.DirectSerializationInterfaceOccurrences==1);});
        Test((a,r,d,u)=>{r.Methods.Add(new MethodDefinition(".ctor",MethodAttributes.Public|MethodAttributes.SpecialName|MethodAttributes.RTSpecialName,a.MainModule.TypeSystem.Void));r.Methods.Add(new MethodDefinition(".cctor",MethodAttributes.Private|MethodAttributes.Static|MethodAttributes.SpecialName|MethodAttributes.RTSpecialName,a.MainModule.TypeSystem.Void));var x=TestScan(a);Need(x.Root.InstanceConstructors==1&&x.Root.StaticConstructors==1);});
        Test((a,r,d,u)=>{var t=new TypeReference("UnityEngine","ExecuteAlways",a.MainModule,u);var ctor=new MethodReference(".ctor",a.MainModule.TypeSystem.Void,t){HasThis=true};r.CustomAttributes.Add(new CustomAttribute(ctor));Need(TestScan(a).Root.TypeInitializationAttributes==1);});
        Test((a,r,d,u)=>{var b=new TypeDefinition("Fixture","Base",TypeAttributes.Public,r.BaseType);a.MainModule.Types.Add(b);r.BaseType=b;b.Methods.Add(new MethodDefinition("Awake",MethodAttributes.Private,a.MainModule.TypeSystem.Void));var x=TestScan(a);Need(x.Root.Types==2&&x.Root.LifecycleMethods==1);});
        Test((a,r,d,u)=>{r.BaseType=new TypeReference("Other","Base",a.MainModule,new AssemblyNameReference("Other",new Version(1,0)));Need(TestScan(a).Root.UnresolvedBaseEdges==1);});
        Test((a,r,d,u)=>{d.Fields[0].FieldType=a.MainModule.TypeSystem.Int32;Reject(()=>TestScan(a));});
        Test((a,r,d,u)=>{Reject(()=>Scan(a,"Fixture.Other","root",new[]{"a","b","c"}));});
        Test((a,r,d,u)=>{d.Fields.Add(new FieldDefinition("extra",FieldAttributes.Public,new ArrayType(r)));Need(TestScan(a).Data.OtherLocalFieldTypeEdges==1);});
        Console.WriteLine("GT_GRADIENT_CALLBACK_SURFACE_CONTROLS_PASS="+count);
    }
    static int Main(string[] args)
    {
        try
        {
            if(args.Length==1 && args[0]=="--selftest")Selftest();else Actual(args);
            return 0;
        }
        catch(Exception){Console.WriteLine("GT_GRADIENT_CALLBACK_SURFACE_INCONCLUSIVE");return 2;}
    }
}
