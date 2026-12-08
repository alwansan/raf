// Exact ECMA-335 signature element comparison. No owner identity fallback.
using Mono.Cecil;
using System.Text.Json;
internal static partial class Program {
    static readonly Dictionary<MetadataType,string> Elements=new(){
        [MetadataType.Void]="System.Void",[MetadataType.Boolean]="System.Boolean",[MetadataType.Char]="System.Char",
        [MetadataType.SByte]="System.SByte",[MetadataType.Byte]="System.Byte",[MetadataType.Int16]="System.Int16",
        [MetadataType.UInt16]="System.UInt16",[MetadataType.Int32]="System.Int32",[MetadataType.UInt32]="System.UInt32",
        [MetadataType.Int64]="System.Int64",[MetadataType.UInt64]="System.UInt64",[MetadataType.Single]="System.Single",
        [MetadataType.Double]="System.Double",[MetadataType.String]="System.String",[MetadataType.Object]="System.Object",
        [MetadataType.IntPtr]="System.IntPtr",[MetadataType.UIntPtr]="System.UIntPtr",[MetadataType.TypedByReference]="System.TypedReference"
    };
    static string? ElementKey(TypeReference t) =>
        t is not TypeSpecification&&t is not GenericParameter&&Elements.TryGetValue(t.MetadataType,out var n)&&t.FullName==n
        ? "element:"+((int)t.MetadataType).ToString(System.Globalization.CultureInfo.InvariantCulture):null;
    static string? SignatureKey(TypeReference t,PinnedResolver r,int depth=0){
        if(depth>12||t is GenericParameter)return null;
        if(t is ArrayType a){
            if(!a.IsVector||a.Rank!=1)return null;
            var k=SignatureKey(a.ElementType,r,depth+1);return k==null?null:k+"[]";
        }
        if(t is ByReferenceType b){
            var k=SignatureKey(b.ElementType,r,depth+1);return k==null?null:k+"&";
        }
        if(t is PointerType p){
            var k=SignatureKey(p.ElementType,r,depth+1);return k==null?null:k+"*";
        }
        if(t is TypeSpecification)return null;
        return ElementKey(t)??StrictKey(t,r);
    }
    static readonly string[] LeafKinds={"element_code","named_type","unsupported_shape","depth_bound"};
    static readonly string[] LeafReasons={"exact","element_code","owner_identity_absent","owner_same_name_identity_drift","owner_type_absent","forwarder_invalid","forwarder_identity_absent","forwarder_cycle","unsupported_scope","unsupported_shape","depth_bound"};
    sealed class Leaves {
        public int old_unresolved,recovered,unresolved,return_leaves,parameter_leaves;
        public Dictionary<string,int> kinds=LeafKinds.ToDictionary(x=>x,x=>0,StringComparer.Ordinal);
        public Dictionary<string,int> reasons=LeafReasons.ToDictionary(x=>x,x=>0,StringComparer.Ordinal);
        public void Observe(TypeReference t,PinnedResolver r,bool ret,int depth=0){
            if(StrictKey(t,r)!=null)return;
            old_unresolved++;if(ret)return_leaves++;else parameter_leaves++;
            if(SignatureKey(t,r)!=null)recovered++;else unresolved++;
            for(int i=depth;i<13;i++){
                if(t is ArrayType a&&a.IsVector&&a.Rank==1){t=a.ElementType;continue;}
                if(t is ByReferenceType b){t=b.ElementType;continue;}
                if(t is PointerType p){t=p.ElementType;continue;}
                if(ElementKey(t)!=null){kinds["element_code"]++;reasons["element_code"]++;return;}
                if(t is TypeSpecification||t is GenericParameter){kinds["unsupported_shape"]++;reasons["unsupported_shape"]++;return;}
                kinds["named_type"]++;string reason=StrictType(t,r).Reason;
                reasons[reason=="exact_endpoint"?"exact":reason]++;return;
            }
            kinds["depth_bound"]++;reasons["depth_bound"]++;
        }
        public void Check(){
            Need(old_unresolved==recovered+unresolved&&old_unresolved==return_leaves+parameter_leaves);
            Need(kinds.Values.Sum()==old_unresolved&&reasons.Values.Sum()==old_unresolved);
        }
    }
    static bool? SignatureMatch(MethodReference x,MethodDefinition y,PinnedResolver r){
        var a=new List<string?>{SignatureKey(x.ReturnType,r)};var b=new List<string?>{SignatureKey(y.ReturnType,r)};
        a.AddRange(x.Parameters.Select(p=>SignatureKey(p.ParameterType,r)));
        b.AddRange(y.Parameters.Select(p=>SignatureKey(p.ParameterType,r)));
        if(a.Any(k=>k==null)||b.Any(k=>k==null))return null;
        return a.SequenceEqual(b,StringComparer.Ordinal);
    }
    sealed class SignatureCounts {
        public int sites,prior_strict_resolved,prior_signature_unresolved,strict_element_resolved,recovered,old_resolved_lost,old_resolved_changed,
            direct,forwarded,unique_endpoints,shape_candidates,caller_unresolved_sites,definition_unresolved_sites;
        public Leaves caller=new(),definition=new();
        public Dictionary<string,int> results=new(StringComparer.Ordinal){
            ["exact_endpoint"]=0,["owner_blocked"]=0,["method_absent"]=0,["method_shape_mismatch"]=0,
            ["signature_unresolved"]=0,["signature_mismatch"]=0,["signature_ambiguous"]=0};
        public Dictionary<string,int> recovered_body_sites=new(StringComparer.Ordinal){
            ["managed_il"]=0,["internalcall"]=0,["runtime_or_native"]=0,["pinvoke"]=0,["abstract"]=0,["other_bodyless"]=0};
        readonly HashSet<string> seen=new(StringComparer.Ordinal);
        public void Add(MethodReference t,PinnedResolver r,MethodHit prior){
            sites++;if(prior.Definition!=null)prior_strict_resolved++;
            if(prior.Reason=="signature_unresolved")prior_signature_unresolved++;
            var owner=StrictType(t.DeclaringType,r);
            string outcome;MethodDefinition? hit=null;
            if(owner.Definition==null)outcome="owner_blocked";
            else{
                var named=owner.Definition.Methods.Where(m=>m.Name==t.Name).ToArray();
                var shapes=named.Where(m=>Shape(t,m)).ToArray();
                shape_candidates+=shapes.Length;
                if(named.Length==0)outcome="method_absent";
                else if(shapes.Length==0)outcome="method_shape_mismatch";
                else{
                    if(prior.Reason=="signature_unresolved"){
                        int x=caller.old_unresolved,y=definition.old_unresolved;
                        caller.Observe(t.ReturnType,r,true);
                        foreach(var p in t.Parameters)caller.Observe(p.ParameterType,r,false);
                        foreach(var m in shapes){
                            definition.Observe(m.ReturnType,r,true);
                            foreach(var p in m.Parameters)definition.Observe(p.ParameterType,r,false);
                        }
                        if(caller.old_unresolved>x)caller_unresolved_sites++;
                        if(definition.old_unresolved>y)definition_unresolved_sites++;
                    }
                    var matches=shapes.Select(m=>SignatureMatch(t,m,r)).ToArray();
                    if(matches.Any(x=>x==null))outcome="signature_unresolved";
                    else if(matches.Count(x=>x==true)==0)outcome="signature_mismatch";
                    else if(matches.Count(x=>x==true)!=1)outcome="signature_ambiguous";
                    else{outcome="exact_endpoint";hit=shapes[Array.IndexOf(matches,true)];}
                }
            }
            results[outcome]++;
            if(hit!=null){
                strict_element_resolved++;if(owner.Forwards==0)direct++;else forwarded++;
                if(seen.Add(hit.Module.Assembly.Name.FullName+":"+hit.MetadataToken.ToUInt32()+":"+hit.FullName))unique_endpoints++;
                if(prior.Definition==null){recovered++;recovered_body_sites[BodyKind(hit)]++;}
                else if(prior.Definition.Module!=hit.Module||prior.Definition.MetadataToken!=hit.MetadataToken)old_resolved_changed++;
            }else if(prior.Definition!=null)old_resolved_lost++;
        }
        public void Check(){
            caller.Check();definition.Check();
            Need(results.Values.Sum()==sites&&results["exact_endpoint"]==strict_element_resolved);
            Need(strict_element_resolved==direct+forwarded&&strict_element_resolved==prior_strict_resolved-old_resolved_lost+recovered);
            Need(recovered_body_sites.Values.Sum()==recovered&&unique_endpoints<=strict_element_resolved);
        }
    }
    static SignatureCounts? signatureCtor,signatureOther;
    static void SignatureObserve(MethodReference t,PinnedResolver r,MethodHit prior,bool ctor){
        (ctor?signatureCtor!:signatureOther!).Add(t,r,prior);
    }
    static void SignatureReport(Census c){
        var a=signatureCtor!;var b=signatureOther!;a.Check();b.Check();
        Need(a.sites==c.constructor_engine_core_ctor_calls&&b.sites==c.constructor_other_external_calls);
        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_SIGNATURE_CENSUS "+JsonSerializer.Serialize(new{
            scope="exact_owner_identity_and_ecma335_signature_element_census",providers=endpointResolver!.Count,
            engine_core_constructor_sites=a,other_external_sites=b,
            all_direct_external_signatures_resolved=a.strict_element_resolved+b.strict_element_resolved==a.sites+b.sites,
            source_assembly_pin_exact=true,owner_identity_fallback_used=false,
            transitive_call_closure_verified=false,callback_safety_verified=false,original_serialized_asset_import_verified=false,
            production=false,device=false,XAPK=false
        },Options));
    }
    static void SignatureSelftest(){
        string dir=Path.Combine(Path.GetTempPath(),"gt-signature-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(dir);
        try{
            using(var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Empty",new Version(1,0,0,0)),"Empty",ModuleKind.Dll))a.Write(Path.Combine(dir,"Empty.dll"));
            using var r=new PinnedResolver(dir,1);
            using var a2=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Fixture",new Version(1,0,0,0)),"Fixture",ModuleKind.Dll);
            var m=a2.MainModule;
            Need(StrictKey(m.TypeSystem.Void,r)==null&&SignatureKey(m.TypeSystem.Void,r)=="element:1");
            Need(ElementKey(m.TypeSystem.Int32)!=null&&ElementKey(m.TypeSystem.Boolean)!=ElementKey(m.TypeSystem.Int32));
            Need(ElementKey(m.TypeSystem.String)!=null&&ElementKey(m.TypeSystem.Object)!=null);
            Need(SignatureKey(new ArrayType(m.TypeSystem.Single),r)==ElementKey(m.TypeSystem.Single)+"[]");
            Need(SignatureKey(new ByReferenceType(m.TypeSystem.Int32),r)==ElementKey(m.TypeSystem.Int32)+"&");
            Need(SignatureKey(new ArrayType(m.TypeSystem.Int32,2),r)==null);
            var fake=new TypeReference("System","Int32",m,new AssemblyNameReference("Unrelated",new Version(1,0,0,0)));
            Need(ElementKey(fake)==null&&SignatureKey(fake,r)==null);
            var fakeOwner=new TypeReference("UnityEngine","Gradient",m,new AssemblyNameReference("Unrelated",new Version(1,0,0,0)));
            Need(SignatureKey(fakeOwner,r)==null);
            var f=new Leaves();f.Observe(m.TypeSystem.Void,r,true);f.Observe(fakeOwner,r,false);f.Check();
            Need(f.old_unresolved==2&&f.recovered==1&&f.unresolved==1&&f.return_leaves==1&&f.parameter_leaves==1);
        }finally{Directory.Delete(dir,true);}
        Console.WriteLine("GT_GRADIENT_CONSTRUCTOR_SIGNATURE_CONTROLS_PASS=9");
    }
}
