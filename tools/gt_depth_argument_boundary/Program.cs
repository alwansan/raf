// Fixed aggregate static CIL census. Never execute original assemblies or emit names/IL.
using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class Program
{
    private const string DllSha="0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e";
    private static bool U(TypeReference t,string name) =>
        t.FullName=="UnityEngine."+name && (t.Scope?.Name=="UnityEngine.CoreModule" ||
            t.Scope?.Name=="UnityEngine" || t.Scope?.Name=="UnityEngine.dll");
    private static bool Sig(MethodReference m,params string[] names) =>
        m.Parameters.Count==names.Length && m.Parameters.Select(p=>p.ParameterType.FullName).SequenceEqual(names);
    private static bool Find(Instruction i) => i.OpCode.Code==Code.Call && i.Operand is MethodReference m &&
        U(m.DeclaringType,"Shader") && m.Name=="Find" && !m.HasThis &&
        U(m.ReturnType,"Shader") && Sig(m,"System.String");
    private static bool Ctor(Instruction i) => i.OpCode.Code==Code.Newobj && i.Operand is MethodReference m &&
        U(m.DeclaringType,"Material") && m.Name==".ctor" && m.HasThis &&
        m.ReturnType.FullName=="System.Void" && m.Parameters.Count==1 && U(m.Parameters[0].ParameterType,"Shader");
    private static bool Blit(Instruction i) => i.OpCode.Code==Code.Call && i.Operand is MethodReference m &&
        U(m.DeclaringType,"Graphics") && m.Name=="Blit" && !m.HasThis &&
        m.ReturnType.FullName=="System.Void" && m.Parameters.Count==4 &&
        U(m.Parameters[0].ParameterType,"Texture") && U(m.Parameters[1].ParameterType,"RenderTexture") &&
        U(m.Parameters[2].ParameterType,"Material") && m.Parameters[3].ParameterType.FullName=="System.Int32";
    private static bool PropertyId(Instruction i) => i.OpCode.Code==Code.Call && i.Operand is MethodReference m &&
        U(m.DeclaringType,"Shader") && m.Name=="PropertyToID" && !m.HasThis &&
        m.ReturnType.FullName=="System.Int32" && Sig(m,"System.String");
    private static bool Call(Instruction i) => i.OpCode.Code is Code.Call or Code.Callvirt;
    private static bool Setter(Instruction i) => Call(i) && i.Operand is MethodReference m &&
        m.ReturnType.FullName=="System.Void" && m.Parameters.Count>=2 &&
        (m.Parameters[0].ParameterType.FullName is "System.String" or "System.Int32") &&
        ((!m.HasThis && U(m.DeclaringType,"Shader") && m.Name is "SetGlobalFloat" or "SetGlobalInt" or "SetGlobalVector" or "SetGlobalColor" or "SetGlobalTexture") ||
        (m.HasThis && U(m.DeclaringType,"Material") && m.Name is "SetFloat" or "SetInt" or "SetVector" or "SetColor" or "SetTexture"));
    private static bool FogSetter(Instruction i) => Call(i) && i.Operand is MethodReference m &&
        U(m.DeclaringType,"RenderSettings") && !m.HasThis && m.ReturnType.FullName=="System.Void" &&
        m.Parameters.Count==1 && m.Name is "set_fog" or "set_fogColor" or "set_fogMode" or
            "set_fogDensity" or "set_fogStartDistance" or "set_fogEndDistance";
    private static bool RTCall(Instruction i) => Call(i) && i.Operand is MethodReference m &&
        ((U(m.DeclaringType,"RenderTexture") && !m.HasThis && m.Name is "GetTemporary" or "ReleaseTemporary" or "set_active") ||
         (U(m.DeclaringType,"Graphics") && !m.HasThis && m.Name=="SetRenderTarget"));
    private static bool Literal(Instruction i,string name) => i.OpCode.Code==Code.Ldstr && i.Operand is string s && s==name;
    private static bool LoadField(Instruction i,string type) => i.OpCode.Code is Code.Ldfld or Code.Ldsfld &&
        i.Operand is FieldDefinition f && U(f.FieldType,type);
    private static bool StoreField(Instruction i,string type) => i.OpCode.Code is Code.Stfld or Code.Stsfld &&
        i.Operand is FieldDefinition f && U(f.FieldType,type);
    private static int? IntLiteral(Instruction i) => i.OpCode.Code switch
    {
        Code.Ldc_I4_M1=>-1,Code.Ldc_I4_0=>0,Code.Ldc_I4_1=>1,Code.Ldc_I4_2=>2,Code.Ldc_I4_3=>3,
        Code.Ldc_I4_4=>4,Code.Ldc_I4_5=>5,Code.Ldc_I4_6=>6,Code.Ldc_I4_7=>7,Code.Ldc_I4_8=>8,
        Code.Ldc_I4_S when i.Operand is sbyte s=>s,Code.Ldc_I4 when i.Operand is int n=>n,_=>null
    };
    private static HashSet<Instruction> Entrances(MethodDefinition m)
    {
        var set=new HashSet<Instruction>();
        foreach(var i in m.Body.Instructions)
        {
            if(i.Operand is Instruction t) set.Add(t);
            if(i.Operand is Instruction[] ts) foreach(var x in ts) set.Add(x);
        }
        return set;
    }
    // Exact adjacency only, reject alternate entries or EH; no general CFG/stack inference.
    private static bool Chain(MethodDefinition m,HashSet<Instruction> targets,int start,int end)
    {
        if(m.Body.HasExceptionHandlers||start<0||end>=m.Body.Instructions.Count||end<start) return false;
        for(int j=start+1;j<=end;j++) if(targets.Contains(m.Body.Instructions[j])) return false;
        return true;
    }
    private static IEnumerable<TypeDefinition> Recurse(TypeDefinition t)
    {
        yield return t;
        foreach(var n in t.NestedTypes) foreach(var v in Recurse(n)) yield return v;
    }
    private static string[] ReadNames(JsonElement root,string key)
    {
        var a=root.GetProperty(key).EnumerateArray().Select(x=>x.GetString()??throw new InvalidOperationException()).ToArray();
        if(a.Length==0||a.Length>27||a.Distinct(StringComparer.Ordinal).Count()!=a.Length ||
           a.Any(x=>x.Length==0||x.Length>256||x.IndexOfAny(new[]{'\0','\r','\n'})>=0)) throw new InvalidOperationException();
        return a;
    }
    // Classify only immediate consumers, then follow exact local aliases inside
    // one straight-line block. No CFG merge, field heap identity, or virtual dispatch claim.
    private static int? Local(Instruction i, bool store)
    {
        if(store) return i.OpCode.Code switch {
            Code.Stloc_0=>0,Code.Stloc_1=>1,Code.Stloc_2=>2,Code.Stloc_3=>3,
            Code.Stloc or Code.Stloc_S when i.Operand is VariableDefinition v=>v.Index,_=>null};
        return i.OpCode.Code switch {
            Code.Ldloc_0=>0,Code.Ldloc_1=>1,Code.Ldloc_2=>2,Code.Ldloc_3=>3,
            Code.Ldloc or Code.Ldloc_S when i.Operand is VariableDefinition v=>v.Index,_=>null};
    }
    private static int SkipNops(MethodDefinition m,HashSet<Instruction> e,int start)
    {
        var il=m.Body.Instructions;
        int p=start;
        while(p<il.Count && il[p].OpCode.Code==Code.Nop && p-start<4 && !e.Contains(il[p]))p++;
        return p;
    }
    private static string Consumer(MethodDefinition m,HashSet<Instruction> e,int i)
    {
        int p=SkipNops(m,e,i+1);var il=m.Body.Instructions;
        if(!Chain(m,e,i,p))return "boundary";
        var x=il[p];
        if(x.OpCode.Code==Code.Dup)return "dup";
        if(x.OpCode.Code==Code.Ret)return U(m.ReturnType,"Material")?"typed_return":"other_return";
        if(Local(x,true).HasValue)return "local_store";
        if(StoreField(x,"Material"))return "material_field_store";
        if(x.OpCode.Code==Code.Pop)return "pop";
        if(Call(x))return "call";
        return "other";
    }
    private static string ReturnFromLocal(MethodDefinition m,HashSet<Instruction> e,int constructor)
    {
        var il=m.Body.Instructions;int p=SkipNops(m,e,constructor+1);
        if(!Chain(m,e,constructor,p))return "boundary";
        int? local=Local(il[p],true);
        if(!local.HasValue)return "not_local";
        if(local.Value<0||local.Value>=m.Body.Variables.Count||!U(m.Body.Variables[local.Value].VariableType,"Material"))return "other";
        int load=SkipNops(m,e,p+1),ret=SkipNops(m,e,load+1);
        if(!Chain(m,e,constructor,ret))return "boundary";
        return Local(il[load],false)==local&&il[ret].OpCode.Code==Code.Ret&&U(m.ReturnType,"Material")?"exact_return":"other";
    }
    private static MethodDefinition? OwnTarget(Instruction i,ModuleDefinition module)
    {
        // Direct method definitions only: no resolver, generic or virtual dispatch.
        if(i.OpCode.Code!=Code.Call || i.Operand is not MethodDefinition d || d.Module!=module || d.IsVirtual || !d.HasBody)return null;
        return d;
    }
    // Track a known suffix of the evaluation stack; values below the suffix are
    // unknown. Never assume aliasing through an unsupported result or a join.
    private readonly record struct V(bool Mark,int? Number=null);
    private sealed class TraceResult
    {
        public HashSet<FieldDefinition> Fields=new();
        public HashSet<Instruction> StoreSites=new();
        public List<(Instruction Site,int[] Marked)> ArgEdges=new();
        public int Stores, LocalStores, ReceiverCalls, ArgumentCalls, BlitSites, SetPassSites, Returns, Pops, UnsupportedEscapes;
        public int[] Passes=new int[9]; // -1,0..5,other,unknown
        public string Stop="exhausted";
    }
    private static bool MethodCall(Instruction i) => i.OpCode.Code is Code.Call or Code.Callvirt or Code.Newobj;
    private static bool MaterialSetPass(MethodReference m) =>
        U(m.DeclaringType,"Material")&&m.HasThis&&m.Name=="SetPass"&&m.ReturnType.FullName=="System.Boolean"&&Sig(m,"System.Int32");
    private static bool ThreeBlit(MethodReference m) =>
        U(m.DeclaringType,"Graphics")&&!m.HasThis&&m.Name=="Blit"&&m.ReturnType.FullName=="System.Void"&&m.Parameters.Count==3&&
        U(m.Parameters[0].ParameterType,"Texture")&&U(m.Parameters[1].ParameterType,"RenderTexture")&&U(m.Parameters[2].ParameterType,"Material");
    private static bool CommandBlit(MethodReference m)
    {
        if(m.DeclaringType.FullName!="UnityEngine.Rendering.CommandBuffer"||
           m.DeclaringType.Scope?.Name!="UnityEngine.CoreModule"||!m.HasThis||m.Name!="Blit"||m.ReturnType.FullName!="System.Void")return false;
        var p=m.Parameters;
        if(p.Count!=3&&p.Count!=4)return false;
        bool Image(TypeReference x)=>U(x,"Texture")||U(x,"RenderTexture")||
            (x.FullName=="UnityEngine.Rendering.RenderTargetIdentifier"&&x.Scope?.Name=="UnityEngine.CoreModule");
        return Image(p[0].ParameterType)&&Image(p[1].ParameterType)&&U(p[2].ParameterType,"Material")&&
            (p.Count==3||p[3].ParameterType.FullName=="System.Int32");
    }
    private static TraceResult Trace(MethodDefinition m,HashSet<Instruction> e,int seed)
    {
        var r=new TraceResult();var il=m.Body.Instructions;
        var stack=new List<V>{new(true)};
        var locals=new Dictionary<int,V>();
        V Pop(){if(stack.Count==0)return default;var x=stack[^1];stack.RemoveAt(stack.Count-1);return x;}
        void Push(V x)=>stack.Add(x);
        void UsePass(V x){int b=!x.Number.HasValue?8:x.Number.Value>=-1&&x.Number.Value<=5?x.Number.Value+1:7;r.Passes[b]++;}
        bool Alive()=>stack.Any(x=>x.Mark)||locals.Values.Any(x=>x.Mark);
        if(m.Body.HasExceptionHandlers){r.Stop="boundary";return r;}
        for(int i=seed+1;i<il.Count&&i<=seed+96;i++)
        {
            var x=il[i];var code=x.OpCode.Code;
            if(e.Contains(x)){r.Stop="boundary";return r;}
            if(!Alive()){r.Stop="consumed";return r;}
            if(stack.Count>64||locals.Count>64){r.Stop="budget";return r;}
            if(code==Code.Nop)continue;
            if(code==Code.Dup){var v=Pop();Push(v);Push(v);continue;}
            if(code==Code.Pop){if(Pop().Mark)r.Pops++;continue;}
            if(code==Code.Ret)
            {
                if(U(m.ReturnType,"Material")&&Pop().Mark)r.Returns++;
                r.Stop="return";return r;
            }
            var number=IntLiteral(x);
            if(number.HasValue){Push(new(false,number));continue;}
            var st=Local(x,true);var ld=Local(x,false);
            if(st.HasValue)
            {
                var v=Pop();
                if(st.Value<0||st.Value>=m.Body.Variables.Count){r.Stop="unsupported";return r;}
                if(v.Mark&&!U(m.Body.Variables[st.Value].VariableType,"Material"))
                {r.UnsupportedEscapes++;r.Stop="unsupported";return r;}
                locals[st.Value]=v;if(v.Mark)r.LocalStores++;continue;
            }
            if(ld.HasValue)
            {
                if(ld.Value<0||ld.Value>=m.Body.Variables.Count){r.Stop="unsupported";return r;}
                Push(locals.GetValueOrDefault(ld.Value));continue;
            }
            if(code is Code.Stfld or Code.Stsfld)
            {
                var v=Pop();var receiver=code==Code.Stfld?Pop():default;
                if(receiver.Mark){r.UnsupportedEscapes++;r.Stop="unsupported";return r;}
                if(v.Mark)
                {
                    if(!StoreField(x,"Material")){r.UnsupportedEscapes++;r.Stop="unsupported";return r;}
                    r.Fields.Add((FieldDefinition)x.Operand);r.StoreSites.Add(x);r.Stores++;
                }
                continue;
            }
            if(code is Code.Ldfld or Code.Ldsfld)
            {
                if(code==Code.Ldfld&&Pop().Mark){r.UnsupportedEscapes++;r.Stop="unsupported";return r;}
                Push(default);continue;
            }
            if(MethodCall(x)&&x.Operand is MethodReference call)
            {
                if(call.CallingConvention==MethodCallingConvention.VarArg||call.Parameters.Count>32){r.Stop="unsupported";return r;}
                var args=new V[call.Parameters.Count];
                for(int a=args.Length-1;a>=0;a--)args[a]=Pop();
                var recv=code!=Code.Newobj&&call.HasThis?Pop():default;
                if(recv.Mark)r.ReceiverCalls++;
                if(args.Any(v=>v.Mark))
                {
                    r.ArgumentCalls++;
                    r.ArgEdges.Add((x,Enumerable.Range(0,args.Length).Where(n=>args[n].Mark).ToArray()));
                }
                if(recv.Mark&&MaterialSetPass(call)){r.SetPassSites++;UsePass(args[0]);}
                else if((Blit(x)||ThreeBlit(call)||CommandBlit(call))&&args[2].Mark)
                {r.BlitSites++;UsePass(args.Length==4?args[3]:default);}
                // Unknown return values cannot propagate the tracked reference.
                if(code==Code.Newobj||call.ReturnType.FullName!="System.Void")Push(default);
                // Calls that take an address could invalidate a local; address
                // producers are deliberately unsupported below.
                continue;
            }
            if(code is Code.Ldarg_0 or Code.Ldarg_1 or Code.Ldarg_2 or Code.Ldarg_3 or Code.Ldarg or Code.Ldarg_S or
                Code.Ldnull or Code.Ldstr or Code.Ldc_R4 or Code.Ldc_R8 or Code.Ldc_I8)
            {Push(default);continue;}
            // Stop at branches, arbitrary operations, address loads, indirect
            // stores, prefixes and unknown opcodes rather than guessing.
            r.Stop="unsupported";return r;
        }
        r.Stop=Alive()?"budget":"consumed";return r;
    }
    // Only static categories leave scratch. Internal target means a direct
    // same-module nonvirtual method definition and exact declared Material parameter.
    private static int ArgClass(Instruction site,int[] marked,ModuleDefinition module,out MethodDefinition? target)
    {
        target=null;
        if(marked.Length!=1)return 7;
        if(site.Operand is not MethodReference call)return 6;
        int p=marked[0];
        if(p<0||p>=call.Parameters.Count)return 6;
        var own=OwnTarget(site,module);
        if(own!=null&&!own.HasGenericParameters&&p<own.Parameters.Count&&U(own.Parameters[p].ParameterType,"Material"))
        {target=own;return 0;}
        if(own!=null)return 1;
        if(U(call.DeclaringType,"Graphics")&&call.Name=="Blit")return 2;
        if(call.DeclaringType.FullName=="UnityEngine.Rendering.CommandBuffer"&&
           call.DeclaringType.Scope?.Name=="UnityEngine.CoreModule"&&call.Name=="Blit")return 3;
        if(U(call.DeclaringType,"Object")&&call.Name is "Destroy" or "DestroyImmediate" or "DontDestroyOnLoad")return 4;
        if(U(call.DeclaringType,"Material"))return 5;
        return 6;
    }
    private static int? ArgumentIndex(MethodDefinition m,Instruction i)
    {
        int? slot=i.OpCode.Code switch {
            Code.Ldarg_0=>0,Code.Ldarg_1=>1,Code.Ldarg_2=>2,Code.Ldarg_3=>3,
            Code.Ldarg or Code.Ldarg_S when i.Operand is ParameterDefinition p=>p.Index+(m.HasThis?1:0),_=>null};
        return slot.HasValue?slot.Value-(m.HasThis?1:0):null;
    }
    private static int StorePredecessor(MethodDefinition m,HashSet<Instruction> e,int i)
    {
        if(!Chain(m,e,i-1,i))return 0;
        var x=m.Body.Instructions[i-1];
        if(x.OpCode.Code==Code.Ldnull)return 1;
        if(Local(x,false).HasValue)return 2;
        if(x.OpCode.Code is Code.Ldfld or Code.Ldsfld)return 3;
        if(MethodCall(x))return 4;
        return 5;
    }

    // Retain exact prior suffix observations, then classify the previously
    // opaque argument boundaries. No external assembly execution/resolution.
    private readonly record struct Edge(Instruction Site,int[] Marked,ModuleDefinition Module);
    private static readonly string[] BoundaryColumns={
        "direct_exact_material","direct_exact_unity_object","direct_exact_system_object",
        "direct_generic_exact_material_argument","direct_other_type","direct_unadmitted",
        "unity_object_equality","unity_object_inequality","unity_object_truth",
        "unity_object_destroy","unity_object_destroy_immediate","unity_object_persist",
        "system_reference_equals","graphics_exact_blit","commandbuffer_exact_blit",
        "other_typed_unity_object_parameter","other_typed_material_parameter","unresolved","multiple_marked"
    };
    private static readonly string[] StopColumns={"consumed","return","boundary","budget","unsupported","exhausted"};
    private static bool ReferenceType(TypeReference t) =>
        !(t is TypeSpecification)&&!t.IsGenericParameter&&
        (U(t,"Material")||U(t,"Object")||t.FullName=="System.Object"&&t.MetadataType==MetadataType.Object);
    private static bool SystemObject(TypeReference t)=>t.FullName=="System.Object"&&t.MetadataType==MetadataType.Object&&!(t is TypeSpecification);
    private static bool ExactStatic(MethodReference m,string owner,string name,string ret,int n)=>
        U(m.DeclaringType,owner)&&m.Name==name&&!m.HasThis&&m.ReturnType.FullName==ret&&m.Parameters.Count==n&&
        m.CallingConvention!=MethodCallingConvention.VarArg&&!m.HasGenericParameters;
    private static int BoundaryClass(Edge edge,out MethodDefinition? target,out int parameter)
    {
        target=null;parameter=-1;
        var site=edge.Site;var marked=edge.Marked;
        if(marked.Length!=1)return 18;
        if(site.Operand is not MethodReference call)return 17;
        int p=marked[0];
        if(p<0||p>=call.Parameters.Count||call.CallingConvention==MethodCallingConvention.VarArg)return 17;
        parameter=p;
        var own=OwnTarget(site,edge.Module);
        if(own!=null){
            if(own.HasGenericParameters||own.DeclaringType.HasGenericParameters)return 5;
            var t=own.Parameters[p].ParameterType;
            if(U(t,"Material")){target=own;return 0;}
            if(U(t,"Object")){target=own;return 1;}
            if(SystemObject(t)){target=own;return 2;}
            return 4;
        }
        // MethodSpec, not a name lookup; reject generic declaring types and
        // all nested/byref generic signatures. The argument is a Material.
        if(site.OpCode.Code==Code.Call&&call is GenericInstanceMethod g&&
            g.ElementMethod is MethodDefinition d&&d.Module==edge.Module&&
            !d.IsVirtual&&d.HasBody&&!d.DeclaringType.HasGenericParameters&&
            d.CallingConvention!=MethodCallingConvention.VarArg&&
            d.GenericParameters.Count==g.GenericArguments.Count&&
            d.Parameters.Count==call.Parameters.Count&&
            d.Parameters[p].ParameterType is GenericParameter gp&&
            gp.Type==GenericParameterType.Method&&gp.Owner==d&&
            gp.Position>=0&&gp.Position<g.GenericArguments.Count&&U(g.GenericArguments[gp.Position],"Material")){
            // Exact substitution is a diagnostic class. Do not follow generic
            // bodies with the non-generic suffix tracker.
            return 3;
        }
        bool direct=site.OpCode.Code==Code.Call;
        bool objects=call.Parameters.All(x=>U(x.ParameterType,"Object"));
        if(direct&&objects&&ExactStatic(call,"Object","op_Equality","System.Boolean",2))return 6;
        if(direct&&objects&&ExactStatic(call,"Object","op_Inequality","System.Boolean",2))return 7;
        if(direct&&objects&&ExactStatic(call,"Object","op_Implicit","System.Boolean",1))return 8;
        if(direct&&p==0&&U(call.Parameters[0].ParameterType,"Object")){
            if(ExactStatic(call,"Object","Destroy","System.Void",1)||
               ExactStatic(call,"Object","Destroy","System.Void",2)&&call.Parameters[1].ParameterType.FullName=="System.Single")return 9;
            if(ExactStatic(call,"Object","DestroyImmediate","System.Void",1)||
               ExactStatic(call,"Object","DestroyImmediate","System.Void",2)&&call.Parameters[1].ParameterType.FullName=="System.Boolean")return 10;
            if(ExactStatic(call,"Object","DontDestroyOnLoad","System.Void",1))return 11;
        }
        if(direct&&SystemObject(call.DeclaringType)&&call.Name=="ReferenceEquals"&&!call.HasThis&&
           call.ReturnType.FullName=="System.Boolean"&&call.Parameters.Count==2&&
           call.Parameters.All(x=>SystemObject(x.ParameterType)))return 12;
        if(p==2&&(Blit(site)||direct&&ThreeBlit(call)))return 13;
        if(p==2&&CommandBlit(call))return 14;
        if(U(call.Parameters[p].ParameterType,"Object"))return 15;
        if(U(call.Parameters[p].ParameterType,"Material"))return 16;
        return 17;
    }
    private static object BoundaryAudit(List<Edge> edges)
    {
        if(edges.Count>64)throw new InvalidOperationException();
        var classes=new int[BoundaryColumns.Length];var targets=new HashSet<(MethodDefinition,int)>();
        var targetClass=new Dictionary<(MethodDefinition,int),int>();
        foreach(var edge in edges){
            int k=BoundaryClass(edge,out var d,out int p);classes[k]++;
            if(d!=null){
                if(p<0||p>=d.Parameters.Count||!ReferenceType(d.Parameters[p].ParameterType))throw new InvalidOperationException();
                targets.Add((d,p));targetClass[(d,p)]=k;
            }
        }
        var loads=new int[3];var casts=new int[3];var stops=new int[6];var pass=new int[9];
        var nextClasses=new int[BoundaryColumns.Length];int blit=0,setPass=0,returnSites=0,receiverCalls=0,argCalls=0,stores=0;
        var byTargetType=new int[3];
        foreach(var t in targets){
            var (m,p)=t;int k=targetClass[t];byTargetType[k]++;
            // Skip all uses of a byref/modified formal, including address-taking.
            if(m.Body.HasExceptionHandlers||m.Body.Instructions.Any(x=>
                (x.OpCode.Code is Code.Ldarga or Code.Ldarga_S or Code.Starg or Code.Starg_S)&&
                x.Operand is ParameterDefinition par&&par.Index==p))continue;
            var e=Entrances(m);var il=m.Body.Instructions;
            for(int i=0;i<il.Count;i++){
                if(ArgumentIndex(m,il[i])!=p)continue;
                if(loads.Sum()>=1024)throw new InvalidOperationException();
                loads[k]++;
                // For widened Object formals, only re-enter the exact Material
                // tracker at an immediate, non-branch-entered castclass/isinst.
                // isinst may be null; conditional reference lineage is not heap proof.
                int seed=i;
                if(k!=0){
                    int j=SkipNops(m,e,i+1);
                    if(!Chain(m,e,i,j)||il[j].OpCode.Code is not (Code.Castclass or Code.Isinst)||
                       il[j].Operand is not TypeReference ty||!U(ty,"Material"))continue;
                    casts[k]++;seed=j;
                }
                var r=Trace(m,e,seed);
                stops[Array.IndexOf(StopColumns,r.Stop)]++;
                blit+=r.BlitSites;setPass+=r.SetPassSites;returnSites+=r.Returns;
                receiverCalls+=r.ReceiverCalls;argCalls+=r.ArgumentCalls;stores+=r.Stores;
                for(int n=0;n<9;n++)pass[n]+=r.Passes[n];
                foreach(var a in r.ArgEdges)nextClasses[BoundaryClass(new Edge(a.Site,a.Marked,m.Module),out _,out _)]++;
            }
        }
        if(classes.Sum()!=edges.Count||stops.Sum()!=loads[0]+casts.Sum()||pass.Sum()!=blit+setPass||nextClasses.Sum()!=argCalls)throw new InvalidOperationException();
        return new{argument_observations=edges.Count,category_columns=BoundaryColumns,categories=classes,
            direct_target_type_counts=byTargetType,parameter_loads_by_type=loads,widened_immediate_material_casts=casts,
            parameter_sites_traced=stops.Sum(),stop_columns=StopColumns,stop_counts=stops,
            pass_buckets=pass,blit_observations=blit,setpass_observations=setPass,return_observations=returnSites,
            receiver_calls=receiverCalls,argument_calls=argCalls,field_store_observations=stores,next_argument_categories=nextClasses,
            static_conditional_material_lineage_only=true,generic_bodies_traced=false,heap_identity_verified=false,
            original_runtime_binding_verified=false,subshader_selection_verified=false,production=false,device=false,XAPK=false};
    }
    private static void BoundarySelftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("BoundaryFixture",new Version(1,0)),"BoundaryFixture",ModuleKind.Dll);
        var m=a.MainModule;var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(0,0));m.AssemblyReferences.Add(scope);
        TypeReference T(string n)=>new TypeReference("UnityEngine",n,m,scope);
        var mat=T("Material");var obj=T("Object");
        var t=new TypeDefinition("Fixture","Boundary",TypeAttributes.Public|TypeAttributes.Class,m.TypeSystem.Object);m.Types.Add(t);
        MethodDefinition D(string n,TypeReference p){var d=new MethodDefinition(n,MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Void);d.Parameters.Add(new ParameterDefinition(p));t.Methods.Add(d);return d;}
        MethodReference F(string n,TypeReference owner,TypeReference ret,params TypeReference[] p){var d=new MethodReference(n,ret,owner){HasThis=false};foreach(var x in p)d.Parameters.Add(new ParameterDefinition(x));return d;}
        Edge E(MethodReference d,int p=0,OpCode? op=null)=>new Edge(Instruction.Create(op??OpCodes.Call,d),new[]{p},m);
        void C(bool b){if(!b)throw new InvalidOperationException();}
        int K(Edge e)=>BoundaryClass(e,out _,out _);
        var direct=D("Direct",mat);direct.Body.GetILProcessor().Emit(OpCodes.Ret);
        C(K(E(direct))==0);
        var objTarget=D("Widened",obj);var il=objTarget.Body.GetILProcessor();
        var blit=F("Blit",T("Graphics"),m.TypeSystem.Void,T("Texture"),T("RenderTexture"),mat,m.TypeSystem.Int32);
        il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Ldarg_0);il.Emit(OpCodes.Castclass,mat);il.Emit(OpCodes.Ldc_I4_2);il.Emit(OpCodes.Call,blit);il.Emit(OpCodes.Ret);
        C(K(E(objTarget))==1);
        var q=JsonSerializer.SerializeToElement(BoundaryAudit(new List<Edge>{E(objTarget)}));
        C(q.GetProperty("widened_immediate_material_casts")[1].GetInt32()==1&&q.GetProperty("blit_observations").GetInt32()==1&&q.GetProperty("pass_buckets")[3].GetInt32()==1);
        var sys=D("Sys",m.TypeSystem.Object);sys.Body.GetILProcessor().Emit(OpCodes.Ret);C(K(E(sys))==2);
        var eq=F("op_Equality",obj,m.TypeSystem.Boolean,obj,obj);C(K(E(eq))==6);
        C(K(E(F("op_Inequality",obj,m.TypeSystem.Boolean,obj,obj)))==7);
        C(K(E(F("op_Implicit",obj,m.TypeSystem.Boolean,obj)))==8);
        C(K(E(F("Destroy",obj,m.TypeSystem.Void,obj,m.TypeSystem.Single)))==9);
        C(K(E(F("DestroyImmediate",obj,m.TypeSystem.Void,obj,m.TypeSystem.Boolean)))==10);
        C(K(E(F("DontDestroyOnLoad",obj,m.TypeSystem.Void,obj)))==11);
        C(K(E(F("ReferenceEquals",m.TypeSystem.Object,m.TypeSystem.Boolean,m.TypeSystem.Object,m.TypeSystem.Object)))==12);
        C(K(E(F("op_Equality",obj,m.TypeSystem.Boolean,obj,mat)))==15);
        C(K(new Edge(Instruction.Create(OpCodes.Call,eq),new[]{0,1},m))==18);
        var gen=new MethodDefinition("Gen",MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Void);t.Methods.Add(gen);
        var gp=new GenericParameter("T",gen);gen.GenericParameters.Add(gp);gen.Parameters.Add(new ParameterDefinition(gp));gen.Body.GetILProcessor().Emit(OpCodes.Ret);
        var gi=new GenericInstanceMethod(gen);gi.GenericArguments.Add(mat);C(K(E(gi))==3);
        il.InsertBefore(objTarget.Body.Instructions[0],Instruction.Create(OpCodes.Br,objTarget.Body.Instructions[3]));
        q=JsonSerializer.SerializeToElement(BoundaryAudit(new List<Edge>{E(objTarget)}));
        C(q.GetProperty("widened_immediate_material_casts")[1].GetInt32()==0&&q.GetProperty("blit_observations").GetInt32()==0);
        Console.WriteLine("GT_DEPTH_ARGUMENT_BOUNDARY_SELFTEST_PASS=15");
    }

    private static object Scan(AssemblyDefinition asm,string name,List<Edge>? boundaryEdges=null)
    {
        var ms=asm.Modules.SelectMany(m=>m.Types.SelectMany(Recurse)).SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
        if(ms.Length>100000)throw new InvalidOperationException();
        var entries=ms.ToDictionary(m=>m,Entrances);
        var shaders=new HashSet<FieldDefinition>();int exactFind=0;
        foreach(var m in ms)
        {
            var il=m.Body.Instructions;var e=entries[m];
            for(int i=1;i<il.Count;i++)
            {
                if(!Find(il[i])||!Chain(m,e,i-1,i)||!Literal(il[i-1],name))continue;
                exactFind++;
                if(Chain(m,e,i-1,i+1)&&StoreField(il[i+1],"Shader"))shaders.Add((FieldDefinition)il[i+1].Operand);
            }
        }
        string[] stops={"consumed","return","boundary","budget","unsupported","exhausted"};
        var seedStops=new int[6];var readStops=new int[6];
        var fields=new HashSet<FieldDefinition>();var returnMethods=new HashSet<MethodDefinition>();
        var seedStoreSites=new HashSet<Instruction>();
        var readArgClasses=new int[8];var extraWriteClasses=new int[6];
        var oneHopTargets=new HashSet<(MethodDefinition Method,int Parameter)>();
        int seeds=0,dup=0,seedStores=0,seedLocalStores=0,seedReceiverCalls=0,seedArgumentCalls=0,seedReturns=0,seedBlit=0,seedSetPass=0,seedEscape=0;
        var seedPasses=new int[9];
        foreach(var m in ms)
        {
            var il=m.Body.Instructions;var e=entries[m];
            for(int i=1;i<il.Count;i++)
            {
                if(!Ctor(il[i])||!Chain(m,e,i-1,i)||!LoadField(il[i-1],"Shader")||!shaders.Contains((FieldDefinition)il[i-1].Operand))continue;
                seeds++;
                if(Consumer(m,e,i)=="dup")dup++;
                var r=Trace(m,e,i);seedStops[Array.IndexOf(stops,r.Stop)]++;
                fields.UnionWith(r.Fields);seedStoreSites.UnionWith(r.StoreSites);seedStores+=r.Stores;seedLocalStores+=r.LocalStores;
                seedReceiverCalls+=r.ReceiverCalls;seedArgumentCalls+=r.ArgumentCalls;seedReturns+=r.Returns;
                if(r.Returns>0)returnMethods.Add(m);
                seedBlit+=r.BlitSites;seedSetPass+=r.SetPassSites;seedEscape+=r.UnsupportedEscapes;
                for(int p=0;p<9;p++)seedPasses[p]+=r.Passes[p];
            }
        }
        int fieldReads=0,fieldWrites=0,returnCalls=0,readBlit=0,readSetPass=0,readReceiver=0,readArguments=0,readEscapes=0;
        var readPasses=new int[9];
        foreach(var m in ms)
        {
            var il=m.Body.Instructions;var e=entries[m];
            for(int i=0;i<il.Count;i++)
            {
                var x=il[i];
                if(StoreField(x,"Material")&&fields.Contains((FieldDefinition)x.Operand))
                {
                    fieldWrites++;
                    if(!seedStoreSites.Contains(x))extraWriteClasses[StorePredecessor(m,e,i)]++;
                }
                bool field=LoadField(x,"Material")&&fields.Contains((FieldDefinition)x.Operand);
                var target=OwnTarget(x,m.Module);bool ret=target!=null&&returnMethods.Contains(target);
                if(!field&&!ret)continue;
                if(field)fieldReads++;else returnCalls++;
                var r=Trace(m,e,i);readStops[Array.IndexOf(stops,r.Stop)]++;
                readBlit+=r.BlitSites;readSetPass+=r.SetPassSites;readReceiver+=r.ReceiverCalls;readArguments+=r.ArgumentCalls;readEscapes+=r.UnsupportedEscapes;
                foreach(var edge in r.ArgEdges)
                {
                    boundaryEdges?.Add(new Edge(edge.Site,edge.Marked,m.Module));
                    int k=ArgClass(edge.Site,edge.Marked,m.Module,out var edgeTarget);
                    readArgClasses[k]++;
                    if(edgeTarget!=null)oneHopTargets.Add((edgeTarget,edge.Marked[0]));
                }
                for(int p=0;p<9;p++)readPasses[p]+=r.Passes[p];
            }
        }
        int oneHopLoads=0,oneHopBlit=0,oneHopSetPass=0,oneHopReceiver=0,oneHopArguments=0,oneHopReturns=0,oneHopStores=0;
        var oneHopPasses=new int[9];var oneHopStops=new int[6];var oneHopArgClasses=new int[8];
        if(oneHopTargets.Count>64)throw new InvalidOperationException();
        foreach(var edge in oneHopTargets)
        {
            var m=edge.Method;var il=m.Body.Instructions;var e=entries[m];
            for(int i=0;i<il.Count;i++)
            {
                if(ArgumentIndex(m,il[i])!=edge.Parameter)continue;
                oneHopLoads++;
                if(oneHopLoads>1024)throw new InvalidOperationException();
                var r=Trace(m,e,i);oneHopStops[Array.IndexOf(stops,r.Stop)]++;
                oneHopBlit+=r.BlitSites;oneHopSetPass+=r.SetPassSites;oneHopReceiver+=r.ReceiverCalls;
                oneHopArguments+=r.ArgumentCalls;oneHopReturns+=r.Returns;oneHopStores+=r.Stores;
                for(int p=0;p<9;p++)oneHopPasses[p]+=r.Passes[p];
                foreach(var call in r.ArgEdges)oneHopArgClasses[ArgClass(call.Site,call.Marked,m.Module,out _)]++;
            }
        }
        if(readArgClasses.Sum()!=readArguments||extraWriteClasses.Sum()!=fieldWrites-seedStoreSites.Count||
           oneHopStops.Sum()!=oneHopLoads||oneHopPasses.Sum()!=oneHopBlit+oneHopSetPass||oneHopArgClasses.Sum()!=oneHopArguments)
            throw new InvalidOperationException();
        if(seedStops.Sum()!=seeds||readStops.Sum()!=fieldReads+returnCalls||seedPasses.Sum()!=seedBlit+seedSetPass||
           readPasses.Sum()!=readBlit+readSetPass||seedStores>fieldWrites)throw new InvalidOperationException();
        return new {status="PASS_DEPTH_ARGUMENT_EDGE_CLASSIFICATION",exact_find_seed_sites=exactFind,distinct_shader_field_seeds=shaders.Count,
            constructor_seeds=seeds,dup_seeds=dup,seed_stop_buckets=seedStops,
            constructor_material_field_store_sites=seedStores,distinct_candidate_material_fields=fields.Count,
            constructor_local_store_sites=seedLocalStores,constructor_receiver_calls=seedReceiverCalls,constructor_argument_calls=seedArgumentCalls,
            constructor_return_sites=seedReturns,candidate_return_methods=returnMethods.Count,
            constructor_blit_observations=seedBlit,constructor_setpass_observations=seedSetPass,constructor_pass_buckets=seedPasses,
            constructor_unsupported_escapes=seedEscape,declared_material_field_load_sites=fieldReads,
            all_declared_material_field_store_sites=fieldWrites,direct_candidate_return_calls=returnCalls,
            read_stop_buckets=readStops,read_blit_observations=readBlit,read_setpass_observations=readSetPass,read_pass_buckets=readPasses,
            read_receiver_calls=readReceiver,read_argument_calls=readArguments,read_unsupported_escapes=readEscapes,
            read_argument_call_classes=readArgClasses,additional_field_write_predecessor_classes=extraWriteClasses,
            one_hop_exact_parameter_targets=oneHopTargets.Count,one_hop_parameter_load_sites=oneHopLoads,
            one_hop_stop_buckets=oneHopStops,one_hop_blit_observations=oneHopBlit,one_hop_setpass_observations=oneHopSetPass,
            one_hop_pass_buckets=oneHopPasses,one_hop_receiver_calls=oneHopReceiver,one_hop_argument_calls=oneHopArguments,
            one_hop_argument_classes=oneHopArgClasses,one_hop_return_sites=oneHopReturns,one_hop_field_store_sites=oneHopStores,
            static_block_suffix_only=true,observations_may_overlap=true,all_writes_and_return_paths_proven=false,
            heap_identity_verified=false,actual_runtime_binding_verified=false,subshader_selection_verified=false,production_integration=false,
            unity=false,device=false,XAPK=false};
    }
    private static void Selftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Synthetic",new Version(1,0)),"Synthetic",ModuleKind.Dll);
        var m=a.MainModule;var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(0,0));m.AssemblyReferences.Add(scope);
        TypeReference T(string n)=>new TypeReference("UnityEngine",n,m,scope);
        var shader=T("Shader");var mat=T("Material");
        MethodReference F(string n,TypeReference d,TypeReference ret,bool instance,params TypeReference[] args)
        {var x=new MethodReference(n,ret,d){HasThis=instance};foreach(var p in args)x.Parameters.Add(new ParameterDefinition(p));return x;}
        var find=F("Find",shader,shader,false,m.TypeSystem.String);
        var ctor=F(".ctor",mat,m.TypeSystem.Void,true,shader);
        var setter=F("SyntheticSetter",mat,m.TypeSystem.Void,true,m.TypeSystem.Int32);
        var blit=F("Blit",T("Graphics"),m.TypeSystem.Void,false,T("Texture"),T("RenderTexture"),mat,m.TypeSystem.Int32);
        var t=new TypeDefinition("Synthetic","Harness",TypeAttributes.Public|TypeAttributes.Class,m.TypeSystem.Object);m.Types.Add(t);
        var f=new FieldDefinition("Shader",FieldAttributes.Static|FieldAttributes.Public,shader);t.Fields.Add(f);
        var mf=new FieldDefinition("Mat",FieldAttributes.Static|FieldAttributes.Public,mat);t.Fields.Add(mf);
        MethodDefinition Method(string n,TypeReference ret)
        {var v=new MethodDefinition(n,MethodAttributes.Static|MethodAttributes.Public,ret);t.Methods.Add(v);return v;}
        var init=Method("Init",m.TypeSystem.Void);var il=init.Body.GetILProcessor();
        il.Emit(OpCodes.Ldstr,"SYNTH");il.Emit(OpCodes.Call,find);il.Emit(OpCodes.Stsfld,f);il.Emit(OpCodes.Ret);
        var make=Method("Make",m.TypeSystem.Void);il=make.Body.GetILProcessor();
        il.Emit(OpCodes.Ldsfld,f);il.Emit(OpCodes.Newobj,ctor);il.Emit(OpCodes.Dup);il.Emit(OpCodes.Ldc_I4_1);
        il.Emit(OpCodes.Callvirt,setter);il.Emit(OpCodes.Stsfld,mf);il.Emit(OpCodes.Ret);
        var draw=Method("Draw",m.TypeSystem.Void);il=draw.Body.GetILProcessor();draw.Body.Variables.Add(new VariableDefinition(mat));
        il.Emit(OpCodes.Ldsfld,mf);il.Emit(OpCodes.Stloc_0);il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Ldloc_0);
        il.Emit(OpCodes.Ldc_I4_2);il.Emit(OpCodes.Call,blit);il.Emit(OpCodes.Ret);
        JsonElement Q()=>JsonSerializer.SerializeToElement(Scan(a,"SYNTH"));
        void Check(bool v){if(!v)throw new InvalidOperationException();}
        var q=Q();Check(q.GetProperty("dup_seeds").GetInt32()==1&&q.GetProperty("constructor_receiver_calls").GetInt32()==1);
        Check(q.GetProperty("constructor_material_field_store_sites").GetInt32()==1&&q.GetProperty("distinct_candidate_material_fields").GetInt32()==1);
        Check(q.GetProperty("read_blit_observations").GetInt32()==1&&q.GetProperty("read_pass_buckets")[3].GetInt32()==1);
        var helper=Method("Helper",m.TypeSystem.Void);helper.Parameters.Add(new ParameterDefinition(mat));
        var hi=helper.Body.GetILProcessor();
        hi.Emit(OpCodes.Ldnull);hi.Emit(OpCodes.Ldnull);hi.Emit(OpCodes.Ldarg_0);hi.Emit(OpCodes.Ldc_I4_3);hi.Emit(OpCodes.Call,blit);hi.Emit(OpCodes.Ret);
        var invoke=Method("Invoke",m.TypeSystem.Void);var ii=invoke.Body.GetILProcessor();
        ii.Emit(OpCodes.Ldsfld,mf);ii.Emit(OpCodes.Call,helper);ii.Emit(OpCodes.Ret);
        var clear=Method("Clear",m.TypeSystem.Void);var ci=clear.Body.GetILProcessor();
        ci.Emit(OpCodes.Ldnull);ci.Emit(OpCodes.Stsfld,mf);ci.Emit(OpCodes.Ret);
        q=Q();Check(q.GetProperty("one_hop_exact_parameter_targets").GetInt32()==1&&q.GetProperty("one_hop_parameter_load_sites").GetInt32()==1);
        Check(q.GetProperty("one_hop_blit_observations").GetInt32()==1&&q.GetProperty("one_hop_pass_buckets")[4].GetInt32()==1);
        Check(q.GetProperty("additional_field_write_predecessor_classes")[1].GetInt32()==1);
        hi.InsertBefore(helper.Body.Instructions[0],Instruction.Create(OpCodes.Br,helper.Body.Instructions[3]));
        q=Q();Check(q.GetProperty("one_hop_blit_observations").GetInt32()==0&&q.GetProperty("one_hop_stop_buckets")[2].GetInt32()==1);
        t.Methods.Remove(invoke);t.Methods.Remove(helper);t.Methods.Remove(clear);
        var d=draw.Body.GetILProcessor();var constant=draw.Body.Instructions[5];d.Replace(constant,Instruction.Create(OpCodes.Ldc_I4_4));
        q=Q();Check(q.GetProperty("read_pass_buckets")[3].GetInt32()==0&&q.GetProperty("read_pass_buckets")[5].GetInt32()==1);
        d.InsertBefore(draw.Body.Instructions[0],Instruction.Create(OpCodes.Br,draw.Body.Instructions[2]));
        q=Q();Check(q.GetProperty("read_blit_observations").GetInt32()==0&&q.GetProperty("read_stop_buckets")[2].GetInt32()==1);
        var g=make.Body.GetILProcessor();g.InsertBefore(make.Body.Instructions[0],Instruction.Create(OpCodes.Br,make.Body.Instructions[3]));
        q=Q();Check(q.GetProperty("constructor_material_field_store_sites").GetInt32()==0&&q.GetProperty("seed_stop_buckets")[2].GetInt32()==1);
        Console.WriteLine("GT_DEPTH_ARG_EDGE_SELFTEST_PASS=10");
    }
    private static int Main(string[] args)
    {
        try
        {
            if(args.Length==1&&args[0]=="--selftest"){Selftest();BoundarySelftest();return 0;}
            if(args.Length!=2)throw new InvalidOperationException();
            var dll=new FileInfo(args[0]);var result=new FileInfo(args[1]);
            if(!dll.Exists||dll.Length!=3211776||result.Exists)throw new InvalidOperationException();
            if(Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(dll.FullName))).ToLowerInvariant()!=DllSha)throw new InvalidOperationException();
            using var asm=AssemblyDefinition.ReadAssembly(dll.FullName,new ReaderParameters{InMemory=true,ReadSymbols=false});
            var edges=new List<Edge>();
            var r=JsonSerializer.SerializeToElement(Scan(asm,"UltimateWater/Depth/Depth Copy",edges));
            if(r.GetProperty("exact_find_seed_sites").GetInt32()!=2||r.GetProperty("distinct_shader_field_seeds").GetInt32()!=1||
               r.GetProperty("constructor_seeds").GetInt32()!=1||r.GetProperty("dup_seeds").GetInt32()!=1)throw new InvalidOperationException();
            if(r.GetProperty("distinct_candidate_material_fields").GetInt32()!=1||
               r.GetProperty("declared_material_field_load_sites").GetInt32()!=4||
               r.GetProperty("all_declared_material_field_store_sites").GetInt32()!=2||
               r.GetProperty("direct_candidate_return_calls").GetInt32()!=2||
               r.GetProperty("read_argument_calls").GetInt32()!=3)throw new InvalidOperationException();
            string json=JsonSerializer.Serialize(new{prior=r,boundary=BoundaryAudit(edges)});if(json.Length>16384)throw new InvalidOperationException();
            File.WriteAllText(result.FullName,json+"\n");Console.WriteLine("GT_DEPTH_ARGUMENT_BOUNDARY "+json);return 0;
        }
        catch {Console.WriteLine("GT_DEPTH_ARG_EDGE_INCONCLUSIVE");return 2;}
    }
}
