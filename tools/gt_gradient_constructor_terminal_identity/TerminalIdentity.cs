// Compare only authenticated original terminal definitions and installed editor metadata.
// Never load either assembly for execution. No private signatures leave the job.
using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Text.Json;
internal static partial class Program {
    static readonly string[] NJOwners={"UnityEngine.Gradient","UnityEngine.AnimationCurve","UnityEngine.ScriptableObject"};
    static AssemblyNameReference? NJScope(TypeReference t) {
        if(t is ArrayType a)return NJScope(a.ElementType);
        if(t is TypeSpecification || t is GenericParameter)return null;
        if(t.Scope is AssemblyNameReference n)return n;
        if(t.Scope is ModuleDefinition m)return m.Assembly?.Name;
        return null;
    }
    static bool NJToken(AssemblyNameReference a,AssemblyNameReference b)=>
        (a.PublicKeyToken??Array.Empty<byte>()).SequenceEqual(b.PublicKeyToken??Array.Empty<byte>());
    static bool NJCulture(AssemblyNameReference a,AssemblyNameReference b)=>(a.Culture??"")== (b.Culture??"");
    static bool NJAssembly(AssemblyNameReference a,AssemblyNameReference b)=>
        a.Name==b.Name&&a.Version==b.Version&&NJToken(a,b)&&NJCulture(a,b);
    static bool NJTypeShape(TypeReference a,TypeReference b) {
        if(a.MetadataType!=b.MetadataType || a.FullName!=b.FullName)return false;
        if(a is ArrayType ar)return b is ArrayType br&&ar.Rank==br.Rank&&NJTypeShape(ar.ElementType,br.ElementType);
        return a is not TypeSpecification && b is not TypeSpecification && a is not GenericParameter && b is not GenericParameter;
    }
    static bool NJTypeExact(TypeReference a,TypeReference b) {
        if(!NJTypeShape(a,b))return false;
        var x=NJScope(a);var y=NJScope(b);
        return x!=null&&y!=null&&NJAssembly(x,y);
    }
    static bool NJMethodShape(MethodReference a,MethodReference b) {
        return a.DeclaringType.FullName==b.DeclaringType.FullName&&a.Name==b.Name&&a.HasThis==b.HasThis&&
            a.ExplicitThis==b.ExplicitThis&&a.CallingConvention==b.CallingConvention&&a.GenericParameters.Count==0&&
            b.GenericParameters.Count==0&&a.Parameters.Count==b.Parameters.Count&&NJTypeShape(a.ReturnType,b.ReturnType)&&
            a.Parameters.Zip(b.Parameters,(x,y)=>NJTypeShape(x.ParameterType,y.ParameterType)).All(x=>x);
    }
    static bool NJSignatureExact(MethodReference a,MethodReference b) {
        return NJMethodShape(a,b)&&NJTypeExact(a.ReturnType,b.ReturnType)&&
            a.Parameters.Zip(b.Parameters,(x,y)=>NJTypeExact(x.ParameterType,y.ParameterType)).All(x=>x);
    }
    static bool NJNative(MethodDefinition m)=>m.IsStatic&&!m.IsPublic&&!m.IsConstructor&&m.IsInternalCall&&!m.HasBody&&
        m.Parameters.All(p=>!p.ParameterType.IsByReference);
    static bool NJFamily(MethodDefinition m,int owner)=>NJNative(m)&&(owner==0?m.Name=="Init":
        owner==1?m.Name!="Init"&&m.Name!="Cleanup":
        m.Name=="CreateScriptableObject"||m.Name=="CreateScriptableObjectInstanceFromType"||m.Name=="CreateScriptableObjectInstanceFromName");
    static int NJBucket(MethodDefinition m) {
        int n=m.Parameters.Count;
        if(n>1)return 4;
        if(m.ReturnType.MetadataType==MetadataType.IntPtr)return n;
        if(m.ReturnType.MetadataType==MetadataType.Void)return 2+n;
        return 4;
    }
    static bool NJExactRef(MethodReference a,MethodDefinition b) {
        var x=NJScope(a.DeclaringType);var y=NJScope(b.DeclaringType);
        return x!=null&&y!=null&&NJAssembly(x,y)&&NJSignatureExact(a,b);
    }
    static int[] NJBuckets(IEnumerable<MethodDefinition> ms) {
        var a=new int[5];foreach(var m in ms)a[NJBucket(m)]++;return a;
    }
    static void NativeJoinSelftest() {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("A",new Version(1,0,0,0)),"A",ModuleKind.Dll);
        using var b=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("A",new Version(2,0,0,0)),"A",ModuleKind.Dll);
        MethodDefinition Make(AssemblyDefinition x,string name,bool parameter=false) {
            var t=x.MainModule.GetType("UnityEngine.Gradient");
            if(t==null){t=new TypeDefinition("UnityEngine","Gradient",TypeAttributes.Public|TypeAttributes.Class,x.MainModule.TypeSystem.Object);x.MainModule.Types.Add(t);}
            var m=new MethodDefinition(name,MethodAttributes.Private|MethodAttributes.Static,x.MainModule.TypeSystem.IntPtr);
            m.ImplAttributes=MethodImplAttributes.InternalCall;t.Methods.Add(m);
            if(parameter)m.Parameters.Add(new ParameterDefinition(x.MainModule.TypeSystem.Int32));
            return m;
        }
        var x=Make(a,"Init");var y=Make(b,"Init");
        Need(NJNative(x)&&NJFamily(x,0)&&NJBucket(x)==0);
        Need(NJMethodShape(x,y)&&!NJAssembly(a.Name,b.Name));
        Need(NJSignatureExact(x,x)&&NJExactRef(x,x));
        Need(!NJExactRef(x,y));
        Need(!NJMethodShape(x,Make(b,"Other")));
        Need(!NJMethodShape(x,Make(b,"Init",true)));
        var refType=new TypeReference("Fixture","T",a.MainModule,new AssemblyNameReference("Fixture",new Version(1,0,0,0)));
        var driftType=new TypeReference("Fixture","T",b.MainModule,new AssemblyNameReference("Fixture",new Version(2,0,0,0)));
        Need(NJTypeShape(refType,driftType)&&!NJTypeExact(refType,driftType));
        Need(NJTypeShape(new ArrayType(refType),new ArrayType(driftType))&&!NJTypeExact(new ArrayType(refType),new ArrayType(driftType)));
        Console.WriteLine("GT_CONSTRUCTOR_TERMINAL_IDENTITY_CONTROLS_PASS=8");
    }
    static void NativeJoinReport(BoundaryCounts b,PinnedResolver r) {
        string p=Environment.GetEnvironmentVariable("GT_CONSTRUCTOR_EDITOR_CORE")??"";
        Need(Path.IsPathFullyQualified(p)&&File.Exists(p)&&new FileInfo(p).Length>0&&new FileInfo(p).Length<=256L*1024*1024);
        using var editor=AssemblyDefinition.ReadAssembly(p,new ReaderParameters{ReadingMode=ReadingMode.Deferred,ReadSymbols=false});
        Need(editor.Name.Name=="UnityEngine.CoreModule"&&b.Native.JoinSites.Count==3);
        var rows=new List<object>();
        for(int owner=0;owner<NJOwners.Length;owner++){
            string typeName=NJOwners[owner];
            var sites=b.Native.JoinSites.Where(x=>x.Target.DeclaringType.FullName==typeName).ToArray();
            Need(sites.Length==1);var original=sites[0].Target;var originalCaller=sites[0].Caller;
            Need(r.Owns(original.Module)&&r.Owns(originalCaller.Module)&&NJFamily(original,owner)&&NJBucket(original)<4);
            var t=editor.MainModule.GetType(typeName);Need(t!=null);
            var all=t!.Methods.Where(NJNative).ToArray();
            var family=all.Where(m=>NJFamily(m,owner)).ToArray();
            var direct=new HashSet<MethodDefinition>();
            var matchingCaller=new HashSet<MethodDefinition>();
            int unsupported=0;
            foreach(var ctor in t.Methods.Where(m=>m.IsConstructor&&!m.IsStatic)){
                if(!ctor.HasBody){unsupported++;continue;}
                Need(ctor.Body.Instructions.Count<=65536);
                foreach(var i in ctor.Body.Instructions){
                    if(i.OpCode.Code is not (Code.Call or Code.Callvirt or Code.Newobj))continue;
                    if(i.Operand is not MethodReference mr){unsupported++;continue;}
                    if(mr.DeclaringType.FullName!=typeName)continue;
                    var candidates=family.Where(m=>NJExactRef(mr,m)).ToArray();
                    Need(candidates.Length<=1);
                    if(candidates.Length==1){
                        direct.Add(candidates[0]);
                        if(NJMethodShape(ctor,originalCaller))matchingCaller.Add(candidates[0]);
                    }
                }
            }
            var shape=family.Where(m=>NJMethodShape(original,m)).ToArray();
            var signature=shape.Where(m=>NJSignatureExact(original,m)).ToArray();
            var a=original.Module.Assembly.Name;var e=editor.Name;
            int exact=NJAssembly(a,e)?signature.Length:0;
            rows.Add(new{
                owner,original_bucket=NJBucket(original),editor_members=all.Length,editor_family=family.Length,
                editor_candidates=NJBuckets(family),editor_direct=NJBuckets(direct),unsupported_constructor_operands=unsupported,
                shape_matches=shape.Length,signature_identity_matches=signature.Length,
                provider_name_equal=a.Name==e.Name,provider_version_equal=a.Version==e.Version,
                provider_token_equal=NJToken(a,e),provider_culture_equal=NJCulture(a,e),
                exact_definition_matches=exact,shape_direct_matches=shape.Count(direct.Contains),
                exact_direct_matches=NJAssembly(a,e)?signature.Count(direct.Contains):0,
                original_caller_shape_direct_matches=shape.Count(matchingCaller.Contains)
            });
        }
        Console.WriteLine("GT_CONSTRUCTOR_TERMINAL_IDENTITY_CENSUS "+JsonSerializer.Serialize(new{
            scope="authenticated_original_terminal_vs_pinned_editor_static_metadata",providers=r.Count,rows,
            original_graph_resolution_changed=false,candidate_binding_admitted=false,original_code_executed=false,
            original_native_execution_verified=false,callback_safety_verified=false,production=false,device=false,XAPK=false
        },Options));
    }
}
