// Bounded exact assembly identity and explicit TypeForwardedTo metadata diagnostic.
// No simple-name fallback, no runtime assembly loading, no invocation.
using Mono.Cecil;
using System.Text.Json;
internal static partial class Program {
    static readonly string[] IdentityReasons={
        "exact_endpoint","unsupported_scope","owner_identity_absent","owner_same_name_identity_drift",
        "owner_type_absent","forwarder_invalid","forwarder_identity_absent","forwarder_cycle",
        "method_absent","method_shape_mismatch","signature_unresolved","signature_mismatch","signature_ambiguous"
    };
    static readonly string[] PriorReasons={
        "resolved","assembly_resolution_exception","method_resolution_exception","null_candidate","foreign_candidate","signature_mismatch"
    };
    sealed record TypeHit(TypeDefinition? Definition,string Reason,int Forwards);
    static TypeHit StrictType(TypeReference t,PinnedResolver r) {
        if(t is TypeSpecification||t is GenericParameter)return new(null,"unsupported_scope",0);
        if(t is TypeDefinition td&&r.Owns(td.Module))return new(td,"exact_endpoint",0);
        AssemblyDefinition? a;
        if(t.Scope is ModuleDefinition m&&r.Owns(m))a=m.Assembly;
        else if(t.Scope is AssemblyNameReference n){
            a=r.Exact(n);
            if(a==null)return new(null,r.SameName(n).Length==0?"owner_identity_absent":"owner_same_name_identity_drift",0);
        }else return new(null,"unsupported_scope",0);
        int forwards=0;
        var seen=new HashSet<string>(StringComparer.Ordinal);
        while(a!=null){
            if(!seen.Add(a.Name.FullName)||seen.Count>16)return new(null,"forwarder_cycle",forwards);
            var d=a.MainModule.GetType(t.FullName);
            var ex=a.MainModule.ExportedTypes.Where(x=>x.FullName==t.FullName).ToArray();
            if(d!=null)return ex.Length==0?new(d,"exact_endpoint",forwards):new(null,"forwarder_invalid",forwards);
            if(ex.Length==0)return new(null,"owner_type_absent",forwards);
            if(ex.Length!=1||!ex[0].IsForwarder||ex[0].Scope is not AssemblyNameReference next)
                return new(null,"forwarder_invalid",forwards);
            forwards++;a=r.Exact(next);
            if(a==null)return new(null,"forwarder_identity_absent",forwards);
        }
        throw new InvalidDataException("type loop");
    }
    static string? StrictKey(TypeReference t,PinnedResolver r,int depth=0){
        if(depth>12||t is GenericParameter)return null;
        if(t is ArrayType ar){
            if(!ar.IsVector||ar.Rank!=1)return null;
            var k=StrictKey(ar.ElementType,r,depth+1);return k==null?null:k+"[]";
        }
        if(t is ByReferenceType br){
            var k=StrictKey(br.ElementType,r,depth+1);return k==null?null:k+"&";
        }
        if(t is PointerType pt){
            var k=StrictKey(pt.ElementType,r,depth+1);return k==null?null:k+"*";
        }
        var d=StrictType(t,r).Definition;
        return d==null?null:d.Module.Assembly.Name.FullName+":"+d.FullName;
    }
    static bool Shape(MethodReference x,MethodDefinition y)=>
        x is not GenericInstanceMethod&&!x.HasGenericParameters&&!y.HasGenericParameters&&x.Name==y.Name&&
        x.HasThis==y.HasThis&&x.ExplicitThis==y.ExplicitThis&&x.CallingConvention==y.CallingConvention&&x.Parameters.Count==y.Parameters.Count;
    static bool? Sig(MethodReference x,MethodDefinition y,PinnedResolver r){
        var xk=new List<string?>{StrictKey(x.ReturnType,r)};var yk=new List<string?>{StrictKey(y.ReturnType,r)};
        xk.AddRange(x.Parameters.Select(p=>StrictKey(p.ParameterType,r)));
        yk.AddRange(y.Parameters.Select(p=>StrictKey(p.ParameterType,r)));
        if(xk.Any(k=>k==null)||yk.Any(k=>k==null))return null;
        return xk.SequenceEqual(yk,StringComparer.Ordinal);
    }
    sealed record MethodHit(MethodDefinition? Definition,string Reason,int Forwards);
    static MethodHit StrictMethod(MethodReference t,PinnedResolver r){
        var h=StrictType(t.DeclaringType,r);
        if(h.Definition==null)return new(null,h.Reason,h.Forwards);
        var named=h.Definition.Methods.Where(x=>x.Name==t.Name).ToArray();
        if(named.Length==0)return new(null,"method_absent",h.Forwards);
        var shape=named.Where(x=>Shape(t,x)).ToArray();
        if(shape.Length==0)return new(null,"method_shape_mismatch",h.Forwards);
        var scores=shape.Select(x=>Sig(t,x,r)).ToArray();
        if(scores.Any(x=>x==null))return new(null,"signature_unresolved",h.Forwards);
        int n=scores.Count(x=>x==true);
        if(n==0)return new(null,"signature_mismatch",h.Forwards);
        if(n!=1)return new(null,"signature_ambiguous",h.Forwards);
        return new(shape[Array.IndexOf(scores,true)],"exact_endpoint",h.Forwards);
    }
    sealed class IdentityCounts {
        public int sites,prior_resolved,prior_unresolved,strict_resolved,recovered,prior_resolved_strict_unresolved,prior_resolved_different_endpoint,
            strict_direct,strict_forwarded,same_name_unique,same_name_multiple,same_name_version_diff,same_name_token_diff,same_name_culture_diff,
            owner_type_in_other_provider,strict_unique_endpoints;
        public Dictionary<string,int> prior_reasons=PriorReasons.ToDictionary(x=>x,x=>0,StringComparer.Ordinal);
        public Dictionary<string,int> strict_reasons=IdentityReasons.ToDictionary(x=>x,x=>0,StringComparer.Ordinal);
        public Dictionary<string,int> recovered_body_sites=new(StringComparer.Ordinal){
            ["managed_il"]=0,["internalcall"]=0,["runtime_or_native"]=0,["pinvoke"]=0,["abstract"]=0,["other_bodyless"]=0};
        readonly HashSet<string> endpoints=new(StringComparer.Ordinal);
        public void Add(MethodReference t,PinnedResolver r,MethodDefinition? prior,string reason){
            sites++;prior_reasons[reason]++;
            if(prior!=null)prior_resolved++;else prior_unresolved++;
            var h=StrictMethod(t,r);strict_reasons[h.Reason]++;
            if(h.Definition!=null){
                strict_resolved++;if(h.Forwards==0)strict_direct++;else strict_forwarded++;
                var d=h.Definition;
                if(endpoints.Add(d.Module.Assembly.Name.FullName+":"+d.MetadataToken.ToUInt32()+":"+d.FullName))strict_unique_endpoints++;
                if(prior==null){recovered++;recovered_body_sites[BodyKind(d)]++;}
                else if(prior.Module!=d.Module||prior.MetadataToken!=d.MetadataToken)prior_resolved_different_endpoint++;
            }else if(prior!=null)prior_resolved_strict_unresolved++;
            if(h.Reason is "owner_identity_absent" or "owner_same_name_identity_drift" or "owner_type_absent" or "forwarder_identity_absent"){
                if(t.DeclaringType.Scope is AssemblyNameReference n&&r.Exact(n)==null){
                    var c=r.SameName(n);
                    if(c.Length==1){
                        same_name_unique++;
                        var a=c[0].Name;
                        if(a.Version!=n.Version)same_name_version_diff++;
                        if(!(a.PublicKeyToken??Array.Empty<byte>()).SequenceEqual(n.PublicKeyToken??Array.Empty<byte>()))same_name_token_diff++;
                        if((a.Culture??"")!=(n.Culture??""))same_name_culture_diff++;
                    }else if(c.Length>1)same_name_multiple++;
                }
                if(r.TypeElsewhere(t.DeclaringType.FullName))owner_type_in_other_provider++;
            }
        }
        public void Check(){
            Need(prior_reasons.Values.Sum()==sites&&strict_reasons.Values.Sum()==sites);
            Need(prior_reasons["resolved"]==prior_resolved&&prior_resolved+prior_unresolved==sites);
            Need(strict_resolved==strict_direct+strict_forwarded&&strict_resolved==strict_reasons["exact_endpoint"]);
            Need(strict_resolved==prior_resolved-prior_resolved_strict_unresolved+recovered);
            Need(recovered_body_sites.Values.Sum()==recovered&&strict_unique_endpoints<=strict_resolved);
        }
    }
    static IdentityCounts? identityCtor,identityOther;
    static void IdentityObserve(MethodReference t,PinnedResolver resolver,MethodDefinition? prior,string reason,bool ctor){
        (ctor?identityCtor!:identityOther!).Add(t,resolver,prior,reason);
    }
    static void IdentityReport(Census c){
        var a=identityCtor!;var b=identityOther!;a.Check();b.Check();
        Need(a.sites==c.constructor_engine_core_ctor_calls&&b.sites==c.constructor_other_external_calls);
        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_IDENTITY_CENSUS "+JsonSerializer.Serialize(new{
            scope="exact_original_external_assembly_identity_and_explicit_forwarder_diagnostic",
            providers=endpointResolver!.Count,engine_core_constructor_sites=a,other_external_sites=b,
            all_strict_external_endpoints_resolved=a.strict_resolved+b.strict_resolved==a.sites+b.sites,
            original_assembly_pin_exact=true,simple_name_fallback_used=false,transitive_call_closure_verified=false,
            callback_safety_verified=false,original_serialized_asset_import_verified=false,production=false,device=false,XAPK=false
        },Options));
    }
    static void IdentitySelftest(){
        string dir=Path.Combine(Path.GetTempPath(),"gt-identity-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        try{
            var v=new Version(1,0,0,0);
            using(var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Target",v),"Target",ModuleKind.Dll)){
                var m=a.MainModule;
                var d=new TypeDefinition("Fixture","Value",TypeAttributes.Public|TypeAttributes.Class);m.Types.Add(d);
                var method=new MethodDefinition("Get",MethodAttributes.Public|MethodAttributes.Static,d);d.Methods.Add(method);
                a.Write(Path.Combine(dir,"Target.dll"));
            }
            using(var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Facade",v),"Facade",ModuleKind.Dll)){
                var m=a.MainModule;
                var n=new AssemblyNameReference("Target",v);m.AssemblyReferences.Add(n);
                m.ExportedTypes.Add(new ExportedType("Fixture","Value",m,n){IsForwarder=true});
                var missing=new AssemblyNameReference("Absent",v);m.AssemblyReferences.Add(missing);
                m.ExportedTypes.Add(new ExportedType("Fixture","Broken",m,missing){IsForwarder=true});
                a.Write(Path.Combine(dir,"Facade.dll"));
            }
            using var r=new PinnedResolver(dir,2);
            using var caller=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Caller",v),"Caller",ModuleKind.Dll);
            var cm=caller.MainModule;
            TypeReference T(string asm,string name="Value",Version? version=null)=>new("Fixture",name,cm,new AssemblyNameReference(asm,version??v));
            MethodReference M(TypeReference t,string name="Get",TypeReference? ret=null)=>new(name,ret??t,t);
            Need(StrictMethod(M(T("Target")),r).Reason=="exact_endpoint");
            Need(StrictMethod(M(T("Facade")),r).Forwards==1&&StrictMethod(M(T("Facade")),r).Definition!=null);
            Need(StrictMethod(M(T("Absent")),r).Reason=="owner_identity_absent");
            Need(StrictMethod(M(T("Target",version:new Version(2,0,0,0))),r).Reason=="owner_same_name_identity_drift");
            Need(StrictMethod(M(T("Target","Unknown")),r).Reason=="owner_type_absent");
            Need(StrictMethod(M(T("Facade","Broken")),r).Reason=="forwarder_identity_absent");
            Need(StrictMethod(M(T("Target"),"Missing"),r).Reason=="method_absent");
            var wrong=M(T("Target"));wrong.HasThis=true;
            Need(StrictMethod(wrong,r).Reason=="method_shape_mismatch");
            Need(StrictMethod(M(T("Target"),ret:T("Absent")),r).Reason=="signature_unresolved");
            Need(StrictMethod(M(T("Target"),ret:new ArrayType(T("Target"))),r).Reason=="signature_mismatch");
            var q=new IdentityCounts();q.Add(M(T("Facade")),r,null,"assembly_resolution_exception");q.Check();Need(q.recovered==1&&q.strict_forwarded==1);
            q.Add(M(T("Target",version:new Version(2,0,0,0))),r,null,"assembly_resolution_exception");q.Check();Need(q.same_name_unique==1&&q.same_name_version_diff==1);
        }finally{Directory.Delete(dir,true);}
        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_IDENTITY_CONTROLS_PASS=12");
    }
}
