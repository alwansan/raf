// Metadata-only exact external call endpoint census. No inspected code is executed.
using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Text.Json;
using System.Security.Cryptography;
internal static partial class Program {
    sealed class PinnedResolver : IAssemblyResolver {
        readonly Dictionary<string,AssemblyDefinition> byIdentity=new(StringComparer.Ordinal);
        readonly List<AssemblyDefinition> owned=new();
        public int Count=>owned.Count;
        public PinnedResolver(string folder,int expected) {
            var files=Directory.GetFiles(folder,"*.dll",SearchOption.TopDirectoryOnly);
            Need(files.Length==expected);
            try {
                foreach(var p in files.OrderBy(x=>x,StringComparer.Ordinal)) {
                    var fi=new FileInfo(p);
                    Need(fi.Length is >0 and <=134217728&&(fi.Attributes&FileAttributes.ReparsePoint)==0);
                    var a=AssemblyDefinition.ReadAssembly(p,new ReaderParameters{ReadSymbols=false,AssemblyResolver=this});
                    owned.Add(a);Need(a.Modules.Count==1&&byIdentity.TryAdd(a.Name.FullName,a));
                }
            } catch {Dispose();throw;}
        }
        public AssemblyDefinition Resolve(AssemblyNameReference name)=>Resolve(name,new ReaderParameters());
        public AssemblyDefinition Resolve(AssemblyNameReference name,ReaderParameters parameters) {
            if(byIdentity.TryGetValue(name.FullName,out var a))return a;
            throw new AssemblyResolutionException(name);
        }
        public AssemblyDefinition Root(string file,string pin) {
            Need(Hash(file)==pin);
            var p=owned.Where(a=>Path.GetFullPath(a.MainModule.FileName)==Path.GetFullPath(file)).ToArray();
            Need(p.Length==1&&p[0].Name.Name=="Assembly-CSharp");return p[0];
        }
        public bool Owns(ModuleDefinition m)=>owned.Any(a=>a.MainModule==m);
        public void Dispose(){foreach(var a in owned)a.Dispose();owned.Clear();byIdentity.Clear();}
    }
    static string? CanonicalType(TypeReference t,int depth=0) {
        if(depth>12||t is GenericParameter)return null;
        if(t is ArrayType ar){
            if(!ar.IsVector||ar.Rank!=1)return null;
            var e=CanonicalType(ar.ElementType,depth+1);return e==null?null:e+"[]";
        }
        if(t is ByReferenceType br){
            var e=CanonicalType(br.ElementType,depth+1);return e==null?null:e+"&";
        }
        if(t is PointerType pt){
            var e=CanonicalType(pt.ElementType,depth+1);return e==null?null:e+"*";
        }
        if(t is TypeSpecification)return null;
        try{
            var d=t.Resolve();
            if(d==null||d.FullName!=t.FullName)return null;
            return d.Module.Assembly.Name.FullName+":"+d.FullName;
        }catch(AssemblyResolutionException){return null;}catch(ResolutionException){return null;}
    }
    static bool SameSignature(MethodReference x,MethodDefinition y) {
        if(x is GenericInstanceMethod||x.HasGenericParameters||y.HasGenericParameters||x.Name!=y.Name||
           x.HasThis!=y.HasThis||x.ExplicitThis!=y.ExplicitThis||x.CallingConvention!=y.CallingConvention||
           x.Parameters.Count!=y.Parameters.Count)return false;
        var owner=CanonicalType(x.DeclaringType);
        if(owner==null||owner!=CanonicalType(y.DeclaringType))return false;
        var r=CanonicalType(x.ReturnType);
        if(r==null||r!=CanonicalType(y.ReturnType))return false;
        for(int i=0;i<x.Parameters.Count;i++){
            var p=CanonicalType(x.Parameters[i].ParameterType);
            if(p==null||p!=CanonicalType(y.Parameters[i].ParameterType))return false;
        }
        return true;
    }
    static string Family(MethodReference t) {
        if(Unity(t.DeclaringType)){
            if(t.DeclaringType.FullName=="UnityEngine.Gradient")return "gradient";
            if(t.DeclaringType.FullName is "UnityEngine.Color" or "UnityEngine.Color32")return "color";
            if(t.DeclaringType.FullName is "UnityEngine.GradientColorKey" or "UnityEngine.GradientAlphaKey")return "gradient_key";
            if(t.DeclaringType.FullName=="UnityEngine.Mathf")return "mathf";
            return "other_unity";
        }
        if(Core(t.DeclaringType))return "core";
        return "other";
    }
    static string BodyKind(MethodDefinition d) {
        if(d.IsPInvokeImpl)return "pinvoke";
        if(d.IsInternalCall)return "internalcall";
        if(d.IsRuntime||d.IsNative)return "runtime_or_native";
        if(d.IsAbstract)return "abstract";
        return d.HasBody?"managed_il":"other_bodyless";
    }
    sealed class Counts {
        public int sites,resolved,unresolved,unique_endpoints;
        public Dictionary<string,int> families=new(StringComparer.Ordinal){
            ["gradient"]=0,["color"]=0,["gradient_key"]=0,["mathf"]=0,["other_unity"]=0,["core"]=0,["other"]=0};
        public Dictionary<string,int> endpoint_body_sites=new(StringComparer.Ordinal){
            ["managed_il"]=0,["internalcall"]=0,["runtime_or_native"]=0,["pinvoke"]=0,["abstract"]=0,["other_bodyless"]=0,["unresolved"]=0};
        public int unique_managed_bodies,managed_body_instructions,managed_body_calls,managed_body_indirect_calls,managed_body_static_writes,
            managed_body_field_writes,managed_body_branches,managed_body_exception_handlers,managed_body_dynamic_operations,managed_body_throw;
        readonly HashSet<string> keys=new(StringComparer.Ordinal);
        public void Add(MethodReference t,PinnedResolver resolver){
            sites++;families[Family(t)]++;
            MethodDefinition? d=null;
            try{
                var candidate=t.Resolve();
                if(candidate!=null&&resolver.Owns(candidate.Module)&&SameSignature(t,candidate))d=candidate;
            }catch(AssemblyResolutionException){}catch(ResolutionException){}
            if(d==null){unresolved++;endpoint_body_sites["unresolved"]++;return;}
            resolved++;
            string kind=BodyKind(d);endpoint_body_sites[kind]++;
            string key=d.Module.Assembly.Name.FullName+":"+d.MetadataToken.ToUInt32()+":"+d.FullName;
            if(!keys.Add(key))return;
            unique_endpoints++;
            if(kind!="managed_il")return;
            unique_managed_bodies++;var b=d.Body;
            Need(b.Instructions.Count<=65536&&b.ExceptionHandlers.Count<=1024);
            managed_body_instructions+=b.Instructions.Count;managed_body_exception_handlers+=b.ExceptionHandlers.Count;
            foreach(var i in b.Instructions){
                var c=i.OpCode.Code;
                if(c is Code.Call or Code.Callvirt or Code.Newobj or Code.Calli)managed_body_calls++;
                if(c==Code.Calli)managed_body_indirect_calls++;
                if(c is Code.Stfld or Code.Stsfld)managed_body_field_writes++;
                if(c==Code.Stsfld)managed_body_static_writes++;
                if(i.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch)managed_body_branches++;
                if(c is Code.Ldftn or Code.Ldvirtftn or Code.Ldtoken or Code.Jmp)managed_body_dynamic_operations++;
                if(c is Code.Throw or Code.Rethrow)managed_body_throw++;
            }
        }
        public void Validate(){
            Need(sites==resolved+unresolved&&sites==families.Values.Sum()&&sites==endpoint_body_sites.Values.Sum());
            Need(endpoint_body_sites["unresolved"]==unresolved&&unique_endpoints<=resolved&&unique_managed_bodies<=unique_endpoints);
            Need(managed_body_indirect_calls<=managed_body_calls&&managed_body_static_writes<=managed_body_field_writes);
        }
    }
    static PinnedResolver? endpointResolver;
    static Counts? endpointCtor,endpointOther;
    static void EndpointObserve(MethodReference t,bool ctor) {
        if(endpointResolver==null)return;
        (ctor?endpointCtor!:endpointOther!).Add(t,endpointResolver);
    }
    static void EndpointReport(Census c) {
        if(endpointResolver==null)return;
        var a=endpointCtor!;var b=endpointOther!;a.Validate();b.Validate();
        Need(a.sites==c.constructor_engine_core_ctor_calls&&b.sites==c.constructor_other_external_calls);
        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_ENDPOINT_CENSUS "+JsonSerializer.Serialize(new{
            scope="authenticated_original_direct_external_constructor_call_endpoint_metadata",
            providers=endpointResolver.Count,engine_core_constructor_sites=a,other_external_sites=b,
            all_direct_external_endpoints_resolved=a.unresolved+b.unresolved==0,
            original_assembly_pin_exact=true,transitive_call_closure_verified=false,
            callback_safety_verified=false,original_serialized_asset_import_verified=false,
            runtime_reachability_verified=false,production=false,device=false,XAPK=false
        },Options));
    }
    static void EndpointActual(string[] args) {
        Need(args.Length==4);
        using var resolver=new PinnedResolver(args[3],151);
        endpointResolver=resolver;endpointCtor=new();endpointOther=new();
        try{Actual(args.Take(3).ToArray());}
        finally{endpointResolver=null;endpointCtor=null;endpointOther=null;}
    }
    static void EndpointSelftest(){
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Fixture",new Version(1,0)),"Fixture",ModuleKind.Dll);
        var m=a.MainModule;
        var t=new TypeDefinition("Fixture","Type",TypeAttributes.Public|TypeAttributes.Class,m.TypeSystem.Object);m.Types.Add(t);
        var method=new MethodDefinition("Foo",MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Void);t.Methods.Add(method);
        method.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));Need(BodyKind(method)=="managed_il");
        var ic=new MethodDefinition("I",MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Void){ImplAttributes=MethodImplAttributes.InternalCall};t.Methods.Add(ic);
        Need(BodyKind(ic)=="internalcall");
        var native=new MethodDefinition("N",MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Void){ImplAttributes=MethodImplAttributes.Native};t.Methods.Add(native);
        Need(BodyKind(native)=="runtime_or_native");
        var ab=new MethodDefinition("A",MethodAttributes.Public|MethodAttributes.Abstract|MethodAttributes.Virtual,m.TypeSystem.Void);t.Methods.Add(ab);
        Need(BodyKind(ab)=="abstract");
        var u=new AssemblyNameReference("UnityEngine.CoreModule",new Version(0,0));m.AssemblyReferences.Add(u);
        foreach(var item in new[]{("Gradient","gradient"),("Color","color"),("GradientAlphaKey","gradient_key"),("Mathf","mathf"),("Texture2D","other_unity")}){
            var r=new MethodReference("X",m.TypeSystem.Void,new TypeReference("UnityEngine",item.Item1,m,u));
            Need(Family(r)==item.Item2);
        }
        var bad=new MethodReference("X",m.TypeSystem.Void,new TypeReference("UnityEngine","Gradient",m,new AssemblyNameReference("Other",new Version(0,0))));
        Need(Family(bad)=="other");
        Need(!SameSignature(bad,method));
        var q=new Counts();q.Validate();
        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_ENDPOINT_CONTROLS_PASS=12");
    }
}
