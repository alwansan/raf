// Original managed metadata only. No assembly execution, callbacks or asset load.
using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;

internal static class Program
{
    static void Need(bool b){if(!b)throw new InvalidDataException("contract");}
    static string Scope(TypeReference t)=>t.Scope switch {
        AssemblyNameReference a=>a.Name,ModuleDefinition m=>m.Assembly.Name.Name,_=>""
    };
    static bool Unity(TypeReference t)=>Scope(t) is "UnityEngine" or "UnityEngine.CoreModule";
    static TypeDefinition? Local(TypeReference t,ModuleDefinition m){
        if(t is TypeSpecification||t is GenericParameter)return null;
        if(t is TypeDefinition d && d.Module==m)return d;
        if(t.Scope is ModuleDefinition md && md==m ||
           t.Scope is AssemblyNameReference a && a.FullName==m.Assembly.Name.FullName)
            return m.GetType(t.FullName);
        return null;
    }
    static bool Serializable(FieldDefinition f)=>!f.IsStatic&&!f.IsLiteral&&!f.IsInitOnly&&!f.IsNotSerialized &&
        (f.IsPublic||f.CustomAttributes.Any(x=>x.AttributeType.FullName=="UnityEngine.SerializeField"&&Unity(x.AttributeType)));
    static FieldDefinition? Field(TypeReference t,string name,ModuleDefinition m)
    {
        var seen=new HashSet<string>(StringComparer.Ordinal);
        var hits=new List<FieldDefinition>();
        while(true){
            var d=Local(t,m);
            if(d==null)break;
            Need(seen.Add(d.FullName)&&seen.Count<=32&&d.Fields.Count<=4096);
            hits.AddRange(d.Fields.Where(x=>x.Name==name));
            if(d.BaseType==null)break;
            t=d.BaseType;
        }
        return hits.Count==1&&Serializable(hits[0])?hits[0]:null;
    }
    static TypeReference? Element(TypeReference t)
    {
        if(t is ArrayType a&&a.IsVector&&a.Rank==1)return a.ElementType;
        if(t is GenericInstanceType g&&g.ElementType.FullName=="System.Collections.Generic.List"+((char)96)+"1"&&
           g.GenericArguments.Count==1&&Scope(g.ElementType) is "mscorlib" or "System.Collections" or "System.Private.CoreLib" or "netstandard")
            return g.GenericArguments[0];
        return null;
    }
    sealed record Result(bool CoordinateResolved,int FieldsResolved,int ArraySteps,string TerminalType,bool ExactTexture2D);
    static Result Scan(AssemblyDefinition a,string root,JsonElement path)
    {
        Need(a.Name.Name=="Assembly-CSharp"&&a.Modules.Count==1&&path.ValueKind==JsonValueKind.Array&&path.GetArrayLength() is >0 and <=32);
        var m=a.MainModule;TypeReference? t=m.GetType(root);
        Need(t!=null);
        int fields=0,arrays=0;
        foreach(var part in path.EnumerateArray()){
            if(part.ValueKind==JsonValueKind.String){
                string? n=part.GetString();Need(n!=null&&n.Length is >0 and <=512);
                var f=Field(t!,n!,m);if(f==null)return new(false,fields,arrays,"unresolved",false);
                t=f.FieldType;fields++;
            }else if(part.ValueKind==JsonValueKind.Number){
                Need(part.TryGetInt32(out int i)&&i>=0);
                t=Element(t!);if(t==null)return new(false,fields,arrays,"unresolved",false);
                arrays++;
            }else throw new InvalidDataException("coordinate");
        }
        bool tex=t!=null&&t.FullName=="UnityEngine.Texture2D"&&Unity(t);
        string k=tex?"texture2d":t!=null&&Unity(t)&&t.FullName=="UnityEngine.Texture"?"texture":
            t!=null&&Unity(t)&&t.FullName=="UnityEngine.Object"?"unity_object":"other";
        return new(true,fields,arrays,k,tex);
    }
    static string Hash(string p)
    {
        var f=new FileInfo(p);Need(f.Exists&&f.Length is >0 and <=134217728&&(f.Attributes&FileAttributes.ReparsePoint)==0);
        using var s=f.OpenRead();return Convert.ToHexString(SHA256.HashData(s)).ToLowerInvariant();
    }
    static JsonDocument Json(string p)
    {
        var f=new FileInfo(p);Need(f.Exists&&f.Length is >0 and <=65536&&(f.Attributes&FileAttributes.ReparsePoint)==0);
        return JsonDocument.Parse(File.ReadAllBytes(p));
    }
    static void Actual(string[] a)
    {
        Need(a.Length==3);
        using var q=Json(a[1]);using var c=Json(a[2]);
        string? root=q.RootElement.GetProperty("fullName").GetString(),pin=q.RootElement.GetProperty("pluginSha").GetString();
        Need(q.RootElement.GetProperty("assembly").GetString()=="Assembly-CSharp"&&root!=null&&root.Length is >0 and <=1024&&pin!=null&&Hash(a[0])==pin);
        using var asm=AssemblyDefinition.ReadAssembly(a[0],new ReaderParameters{ReadSymbols=false});
        var r=Scan(asm,root!,c.RootElement.GetProperty("path"));
        Need(Hash(a[0])==pin);
        bool generated=c.RootElement.GetProperty("generated_texture2d_type_exact").GetBoolean();
        Console.WriteLine("GT_GRADIENT_TEXTURE_FIELD_CENSUS "+JsonSerializer.Serialize(new{
            scope="original_managed_serialized_field_metadata_only",result=r,original_assembly_pin_exact=true,
            generated_texture2d_type_exact=generated,original_declared_texture2d_field_exact=generated&&r.ExactTexture2D,
            rebuilt_field_type_verified=false,field_type_compatibility_verified=false,callback_safety_verified=false,
            original_serialized_asset_import_verified=false,production=false,device=false,XAPK=false
        }));
    }
    static Result Test(string path,Action<TypeDefinition,TypeDefinition,TypeReference,ModuleDefinition>? change=null)
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Assembly-CSharp",new Version(1,0)),"Assembly-CSharp",ModuleKind.Dll);
        var m=a.MainModule;var u=new AssemblyNameReference("UnityEngine.CoreModule",new Version(0,0));m.AssemblyReferences.Add(u);
        var tex=new TypeReference("UnityEngine","Texture2D",m,u);
        var root=new TypeDefinition("Fixture","Root",TypeAttributes.Public|TypeAttributes.Class,m.TypeSystem.Object);
        var data=new TypeDefinition("Fixture","Data",TypeAttributes.Public|TypeAttributes.Class,m.TypeSystem.Object);
        m.Types.Add(root);m.Types.Add(data);
        root.Fields.Add(new FieldDefinition("data",FieldAttributes.Public,data));
        data.Fields.Add(new FieldDefinition("tex",FieldAttributes.Public,tex));
        data.Fields.Add(new FieldDefinition("arr",FieldAttributes.Public,new ArrayType(tex)));
        change?.Invoke(root,data,tex,m);
        using var doc=JsonDocument.Parse(path);return Scan(a,"Fixture.Root",doc.RootElement);
    }
    static void Selftest()
    {
        Need(Test("[\"data\",\"tex\"]").ExactTexture2D);
        Need(Test("[\"data\",\"arr\",0]").ArraySteps==1);
        Need(!Test("[\"data\",\"unknown\"]").CoordinateResolved);
        Need(!Test("[\"data\",\"tex\",0]").CoordinateResolved);
        Need(!Test("[\"data\",\"tex\"]",(r,d,t,m)=>d.Fields[0].Attributes=FieldAttributes.Private).CoordinateResolved);
        Need(!Test("[\"data\",\"tex\"]",(r,d,t,m)=>d.Fields[0].Attributes=FieldAttributes.Public|FieldAttributes.Static).CoordinateResolved);
        Need(!Test("[\"data\",\"tex\"]",(r,d,t,m)=>d.Fields[0].FieldType=m.TypeSystem.Int32).ExactTexture2D);
        Need(!Test("[\"data\",\"tex\"]",(r,d,t,m)=>d.Fields[0].FieldType=new TypeReference("UnityEngine","Texture2D",m,new AssemblyNameReference("Other",new Version(1,0)))).ExactTexture2D);
        Need(Test("[\"data\",\"tex\"]",(r,d,t,m)=>{
            d.Fields[0].Attributes=FieldAttributes.Private;
            var attr=new TypeReference("UnityEngine","SerializeField",m,t.Scope);
            d.Fields[0].CustomAttributes.Add(new CustomAttribute(new MethodReference(".ctor",m.TypeSystem.Void,attr){HasThis=true}));
        }).ExactTexture2D);
        Need(Test("[\"data\",\"tex\"]",(r,d,t,m)=>d.Fields[0].FieldType=new TypeReference("UnityEngine","Texture",m,t.Scope)).TerminalType=="texture");
        Console.WriteLine("GT_GRADIENT_TEXTURE_FIELD_CONTROLS_PASS=10");
    }
    static int Main(string[] args)
    {
        try{if(args.Length==1&&args[0]=="--selftest")Selftest();else Actual(args);return 0;}
        catch(Exception){Console.WriteLine("GT_GRADIENT_TEXTURE_FIELD_INCONCLUSIVE");return 2;}
    }
}
