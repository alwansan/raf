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
        public List<Instruction> ReceiverSites=new();
        public Instruction? UnsupportedSite;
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
                if(st.Value<0||st.Value>=m.Body.Variables.Count){r.Stop="unsupported";r.UnsupportedSite=x;return r;}
                if(v.Mark&&!U(m.Body.Variables[st.Value].VariableType,"Material"))
                {r.UnsupportedEscapes++;r.Stop="unsupported";r.UnsupportedSite=x;return r;}
                locals[st.Value]=v;if(v.Mark)r.LocalStores++;continue;
            }
            if(ld.HasValue)
            {
                if(ld.Value<0||ld.Value>=m.Body.Variables.Count){r.Stop="unsupported";r.UnsupportedSite=x;return r;}
                Push(locals.GetValueOrDefault(ld.Value));continue;
            }
            if(code is Code.Stfld or Code.Stsfld)
            {
                var v=Pop();var receiver=code==Code.Stfld?Pop():default;
                if(receiver.Mark){r.UnsupportedEscapes++;r.Stop="unsupported";r.UnsupportedSite=x;return r;}
                if(v.Mark)
                {
                    if(!StoreField(x,"Material")){r.UnsupportedEscapes++;r.Stop="unsupported";r.UnsupportedSite=x;return r;}
                    r.Fields.Add((FieldDefinition)x.Operand);r.StoreSites.Add(x);r.Stores++;
                }
                continue;
            }
            if(code is Code.Ldfld or Code.Ldsfld)
            {
                if(code==Code.Ldfld&&Pop().Mark){r.UnsupportedEscapes++;r.Stop="unsupported";r.UnsupportedSite=x;return r;}
                Push(default);continue;
            }
            if(MethodCall(x)&&x.Operand is MethodReference call)
            {
                if(call.CallingConvention==MethodCallingConvention.VarArg||call.Parameters.Count>32){r.Stop="unsupported";r.UnsupportedSite=x;return r;}
                var args=new V[call.Parameters.Count];
                for(int a=args.Length-1;a>=0;a--)args[a]=Pop();
                var recv=code!=Code.Newobj&&call.HasThis?Pop():default;
                if(recv.Mark){r.ReceiverCalls++;r.ReceiverSites.Add(x);}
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
            r.Stop="unsupported";r.UnsupportedSite=x;return r;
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
    // Exact declared parameter shape and method specification clues only.
    // A substituted type is a candidate, not verified CLR resolution or aliasing.
    private static int ParameterShape(TypeReference t)
    {
        if(U(t,"Material"))return 0;
        if(U(t,"Object"))return 1;
        if(t.FullName=="System.Object" && t is not TypeSpecification && t is not GenericParameter)return 2;
        if(t is GenericParameter g)return g.Type==GenericParameterType.Method?3:4;
        if(t is TypeSpecification)return 5;
        if(t.Namespace=="UnityEngine"&&(t.Scope?.Name=="UnityEngine.CoreModule"||t.Scope?.Name=="UnityEngine"||t.Scope?.Name=="UnityEngine.dll"))return 6;
        return 7;
    }
    private static int DispatchShape(Instruction site)
    {
        if(site.OpCode.Code==Code.Newobj)return 6;
        if(site.Operand is GenericInstanceMethod)return site.OpCode.Code==Code.Call?0:1;
        if(site.Operand is MethodDefinition)return site.OpCode.Code==Code.Call?2:3;
        return site.OpCode.Code==Code.Call?4:5;
    }
    private static int GenericArgumentShape(MethodReference call,TypeReference p)
    {
        // 0 not method generic, 1 no exact method-spec positional candidate,
        // 2..9 categories corresponding to ParameterShape.
        if(p is not GenericParameter g||g.Type!=GenericParameterType.Method)return 0;
        if(call is not GenericInstanceMethod inst||g.Position<0||g.Position>=inst.GenericArguments.Count||
           inst.ElementMethod.GenericParameters.Count!=inst.GenericArguments.Count)return 1;
        return 2+ParameterShape(inst.GenericArguments[g.Position]);
    }
    // Fixed scoped API signature categories; no external resolution or lifetime inference.
    private static int ObjectCallClass(Instruction site,int[] marked,ModuleDefinition module,out MethodDefinition? target)
    {
        target=null;
        if(marked.Length!=1||site.Operand is not MethodReference call)return 10;
        int p=marked[0];
        if(p<0||p>=call.Parameters.Count||!U(call.Parameters[p].ParameterType,"Object"))return 10;
        var own=OwnTarget(site,module);
        if(own!=null&&!own.HasGenericParameters&&!own.DeclaringType.HasGenericParameters)
        {target=own;return 0;}
        if(!U(call.DeclaringType,"Object"))return 9;
        if(site.OpCode.Code!=Code.Call||call.HasThis||call.HasGenericParameters||call is GenericInstanceMethod)return 8;
        bool Pair()=>call.Parameters.Count==2&&call.Parameters.All(v=>U(v.ParameterType,"Object"));
        bool Single()=>call.Parameters.Count==1&&U(call.Parameters[0].ParameterType,"Object");
        bool Timed()=>call.Parameters.Count==2&&U(call.Parameters[0].ParameterType,"Object")&&call.Parameters[1].ParameterType.MetadataType==MetadataType.Single;
        bool AllowAssets()=>call.Parameters.Count==2&&U(call.Parameters[0].ParameterType,"Object")&&call.Parameters[1].ParameterType.MetadataType==MetadataType.Boolean;
        bool Boolean()=>call.ReturnType.MetadataType==MetadataType.Boolean;
        bool Void()=>call.ReturnType.MetadataType==MetadataType.Void;
        if(call.Name=="op_Equality"&&Pair()&&Boolean())return 1;
        if(call.Name=="op_Inequality"&&Pair()&&Boolean())return 2;
        if(call.Name=="op_Implicit"&&Single()&&Boolean())return 3;
        if(call.Name=="Destroy"&&(Single()||Timed())&&Void())return 4;
        if(call.Name=="DestroyImmediate"&&(Single()||AllowAssets())&&Void())return 5;
        if(call.Name=="DontDestroyOnLoad"&&Single()&&Void())return 6;
        if(call.Name=="Instantiate"&&Single()&&U(call.ReturnType,"Object"))return 7;
        return 8;
    }
    // Fixed signature categories only; property and method names are never emitted.
    private static int ReceiverClass(Instruction site)
    {
        if(!Call(site)||site.Operand is not MethodReference m||!m.HasThis)return 9;
        if(MaterialSetPass(m))return 0;
        bool NoArgs()=>m.Parameters.Count==0;
        bool Void()=>m.ReturnType.MetadataType==MetadataType.Void;
        if(U(m.DeclaringType,"Material"))
        {
            if(m.Name=="get_shader"&&NoArgs()&&U(m.ReturnType,"Shader"))return 1;
            if(m.Name=="set_shader"&&m.Parameters.Count==1&&U(m.Parameters[0].ParameterType,"Shader")&&Void())return 2;
            if(m.Name=="get_passCount"&&NoArgs()&&m.ReturnType.MetadataType==MetadataType.Int32)return 3;
            if(m.Name=="get_renderQueue"&&NoArgs()&&m.ReturnType.MetadataType==MetadataType.Int32)return 4;
            if(m.Name=="set_renderQueue"&&m.Parameters.Count==1&&m.Parameters[0].ParameterType.MetadataType==MetadataType.Int32&&Void())return 4;
            if(m.Name=="HasProperty"&&m.Parameters.Count==1&&
                (m.Parameters[0].ParameterType.MetadataType is MetadataType.String or MetadataType.Int32)&&
                m.ReturnType.MetadataType==MetadataType.Boolean)return 5;
            return 6;
        }
        if(U(m.DeclaringType,"Object"))return 7;
        return 8;
    }
    // Classification never extends propagation across an unsupported instruction.
    private static int UnsupportedClass(Instruction site)
    {
        var op=site.OpCode;
        if(op.FlowControl==FlowControl.Cond_Branch)return 0;
        if(op.FlowControl==FlowControl.Branch)return 1;
        if(op.Code is Code.Castclass or Code.Isinst or Code.Box or Code.Unbox or Code.Unbox_Any)return 2;
        if(op.Code is Code.Ldarga or Code.Ldarga_S or Code.Ldloca or Code.Ldloca_S or Code.Ldflda or Code.Ldsflda or Code.Ldelema)return 3;
        if(op.Code is Code.Ldfld or Code.Ldsfld or Code.Stfld or Code.Stsfld)return 4;
        if(Local(site,true).HasValue||Local(site,false).HasValue)return 5;
        if(MethodCall(site))return 6;
        if(op.OpCodeType==OpCodeType.Prefix)return 7;
        if(op.FlowControl==FlowControl.Throw)return 8;
        if(op.Code is Code.Ceq or Code.Cgt or Code.Cgt_Un or Code.Clt or Code.Clt_Un)return 9;
        return 10;
    }
    // A direct passCount result can feed a branch through an optional exact
    // int32 local, integer literal and comparison. No guesses at unknown opcodes.
    // 0 no proven edge, 1 direct truth test, 2 direct binary branch with
    // constant, 3 comparison followed by truth test. Literal buckets:
    // -1,0..8,other,absent. Orientation is not a pass-selection claim.
    private static bool TruthBranch(Code c)=>c is Code.Brtrue or Code.Brtrue_S or Code.Brfalse or Code.Brfalse_S;
    private static bool BinaryBranch(Code c)=>c is Code.Beq or Code.Beq_S or Code.Bne_Un or Code.Bne_Un_S or
        Code.Bge or Code.Bge_S or Code.Bge_Un or Code.Bge_Un_S or Code.Bgt or Code.Bgt_S or Code.Bgt_Un or Code.Bgt_Un_S or
        Code.Ble or Code.Ble_S or Code.Ble_Un or Code.Ble_Un_S or Code.Blt or Code.Blt_S or Code.Blt_Un or Code.Blt_Un_S;
    private static bool Comparison(Code c)=>c is Code.Ceq or Code.Cgt or Code.Cgt_Un or Code.Clt or Code.Clt_Un;
    private static int ConstantBucket(int? n)=>!n.HasValue?11:n.Value>=-1&&n.Value<=8?n.Value+1:10;
    private static (int Kind,Instruction? Branch,int? Constant) CountBranch(MethodDefinition m,HashSet<Instruction> e,Instruction site)
    {
        var il=m.Body.Instructions;int start=il.IndexOf(site);
        if(start<0||ReceiverClass(site)!=3||m.Body.HasExceptionHandlers)return (0,null,null);
        int i=SkipNops(m,e,start+1);
        if(!Chain(m,e,start,i))return (0,null,null);
        int? local=Local(il[i],true);
        if(local.HasValue)
        {
            if(local.Value<0||local.Value>=m.Body.Variables.Count||
                m.Body.Variables[local.Value].VariableType.MetadataType!=MetadataType.Int32)return (0,null,null);
            i=SkipNops(m,e,i+1);
            if(!Chain(m,e,start,i)||Local(il[i],false)!=local)return (0,null,null);
            i=SkipNops(m,e,i+1);
            if(!Chain(m,e,start,i))return (0,null,null);
        }
        if(TruthBranch(il[i].OpCode.Code)&&il[i].Operand is Instruction)return (1,il[i],null);
        var constant=IntLiteral(il[i]);
        if(!constant.HasValue)return (0,null,null);
        i=SkipNops(m,e,i+1);
        if(!Chain(m,e,start,i))return (0,null,null);
        if(BinaryBranch(il[i].OpCode.Code)&&il[i].Operand is Instruction)return (2,il[i],constant);
        if(!Comparison(il[i].OpCode.Code))return (0,null,null);
        i=SkipNops(m,e,i+1);
        if(!Chain(m,e,start,i)||!TruthBranch(il[i].OpCode.Code)||il[i].Operand is not Instruction)return (0,null,null);
        return (3,il[i],constant);
    }
    // Structural CFG over original instructions only. No execution, stack
    // identity, feasibility or alias inference. Reject EH and unknown terminators.
    private static HashSet<Instruction>? Reach(MethodDefinition m,Instruction? seed)
    {
        if(seed==null||m.Body.HasExceptionHandlers||m.Body.Instructions.Count>20000)return null;
        var all=new HashSet<Instruction>(m.Body.Instructions);
        var visited=new HashSet<Instruction>();var queue=new Queue<Instruction>();queue.Enqueue(seed);
        while(queue.Count>0)
        {
            var x=queue.Dequeue();
            if(!all.Contains(x))return null;
            if(!visited.Add(x))continue;
            if(visited.Count>4096)return null;
            var flow=x.OpCode.FlowControl;
            if(flow is FlowControl.Return or FlowControl.Throw)continue;
            if(x.OpCode.Code==Code.Jmp||x.OpCode.Code==Code.Endfinally||x.OpCode.Code==Code.Endfilter||x.OpCode.Code==Code.Leave||x.OpCode.Code==Code.Leave_S)return null;
            if(flow==FlowControl.Branch)
            {
                if(x.Operand is not Instruction t)return null;
                queue.Enqueue(t);continue;
            }
            if(flow==FlowControl.Cond_Branch)
            {
                if(x.Operand is Instruction t)queue.Enqueue(t);
                else if(x.Operand is Instruction[] ts){if(ts.Length>256)return null;foreach(var target in ts)queue.Enqueue(target);}
                else return null;
            }
            if(x.Next==null)return null;
            queue.Enqueue(x.Next);
        }
        return visited;
    }
    private static int DrawClass(Instruction x)
    {
        if(!MethodCall(x)||x.Operand is not MethodReference m)return -1;
        if(Blit(x)||ThreeBlit(m)||CommandBlit(m))return 0;
        if(MaterialSetPass(m))return 1;
        return -1;
    }
    private static (bool Complete,int[] Sizes,int[] Draw,int[] ReturnSeeds,int[] FieldSeeds) BranchRegions(
        MethodDefinition m,Instruction branch,HashSet<MethodDefinition> returns,HashSet<FieldDefinition> fields)
    {
        var sizes=new int[3];var draw=new int[6];var returnSeeds=new int[3];var fieldSeeds=new int[3];
        if(branch.OpCode.FlowControl!=FlowControl.Cond_Branch||branch.Operand is not Instruction taken)return (false,sizes,draw,returnSeeds,fieldSeeds);
        var a=Reach(m,taken);var b=Reach(m,branch.Next);
        if(a==null||b==null)return (false,sizes,draw,returnSeeds,fieldSeeds);
        // If the region reaches the branch again, cyclic overlap is retained.
        foreach(var x in a.Union(b))
        {
            int k=a.Contains(x)?(b.Contains(x)?2:0):1;sizes[k]++;
            int d=DrawClass(x);if(d>=0)draw[k*2+d]++;
            var target=OwnTarget(x,m.Module);if(target!=null&&returns.Contains(target))returnSeeds[k]++;
            if(LoadField(x,"Material")&&fields.Contains((FieldDefinition)x.Operand))fieldSeeds[k]++;
        }
        return (true,sizes,draw,returnSeeds,fieldSeeds);
    }
    // Conservative exact adjacent producer only. No tracing through an
    // instruction with an unknown stack effect or alternate entry into a suffix.
    private static int Previous(MethodDefinition m,int i)
    {
        int p=i-1;var il=m.Body.Instructions;
        while(p>=0&&il[p].OpCode.Code==Code.Nop&&i-p<=4)p--;
        return p;
    }
    private static int MaterialProducer(Instruction x,ModuleDefinition module,HashSet<MethodDefinition> returns,HashSet<FieldDefinition> fields)
    {
        if(LoadField(x,"Material")&&fields.Contains((FieldDefinition)x.Operand))return 1;
        var target=OwnTarget(x,module);
        if(target!=null&&returns.Contains(target))return 2;
        if(x.OpCode.Code==Code.Ldnull)return 3;
        if(Local(x,false).HasValue)return 4;
        if(x.OpCode.Code is Code.Ldfld or Code.Ldsfld && x.Operand is FieldReference f&&U(f.FieldType,"Material"))return 5;
        if(Call(x)&&x.Operand is MethodReference call&&U(call.ReturnType,"Material"))return 6;
        return 0;
    }
    private static bool AddressOfLocal(Instruction x,int local)=>
        x.OpCode.Code is Code.Ldloca or Code.Ldloca_S && x.Operand is VariableDefinition v&&v.Index==local;
    private static IEnumerable<Instruction> Successors(Instruction x)
    {
        if(x.OpCode.FlowControl is FlowControl.Return or FlowControl.Throw)yield break;
        if(x.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch)
        {
            if(x.Operand is Instruction target)yield return target;
            else if(x.Operand is Instruction[] targets)foreach(var t in targets)yield return t;
            else throw new InvalidOperationException();
            if(x.OpCode.FlowControl==FlowControl.Branch)yield break;
        }
        if(x.Next==null)throw new InvalidOperationException();
        yield return x.Next;
    }
    // Structural reaching stores for a local at a load; stop each reverse
    // path at its first store. Include entry-without-store and reject address
    // escapes, EH, unsupported graphs and bounded search overflow.
    private static (int Kind,HashSet<Instruction> Stores) ReachingStores(MethodDefinition m,Instruction load,int local)
    {
        var empty=new HashSet<Instruction>();
        if(!m.HasBody||m.Body.Instructions.Count==0||local<0||local>=m.Body.Variables.Count||
           Local(load,false)!=local||m.Body.Instructions.Any(x=>AddressOfLocal(x,local)))return (0,empty);
        var entry=m.Body.Instructions[0];var reachable=Reach(m,entry);
        if(reachable==null||!reachable.Contains(load))return (0,empty);
        var predecessors=reachable.ToDictionary(x=>x,x=>new List<Instruction>());
        foreach(var x in reachable)
        {
            foreach(var y in Successors(x))
            {if(!reachable.Contains(y))return (0,empty);predecessors[y].Add(x);}
        }
        var queue=new Queue<Instruction>();queue.Enqueue(load);
        var seen=new HashSet<Instruction>();var stores=new HashSet<Instruction>();
        bool entryPath=false;
        while(queue.Count>0)
        {
            var x=queue.Dequeue();if(!seen.Add(x))continue;
            if(seen.Count>4096)return (0,empty);
            if(x!=load&&Local(x,true)==local){stores.Add(x);continue;}
            if(x==entry)entryPath=true;
            foreach(var p in predecessors[x])queue.Enqueue(p);
        }
        return (entryPath?1:stores.Count==0?0:2,stores);
    }
    private static int BranchRelation(Instruction x)=>x.OpCode.Code switch
    {
        Code.Beq or Code.Beq_S=>0,Code.Bne_Un or Code.Bne_Un_S=>1,
        Code.Blt or Code.Blt_S=>2,Code.Ble or Code.Ble_S=>3,
        Code.Bgt or Code.Bgt_S=>4,Code.Bge or Code.Bge_S=>5,
        Code.Blt_Un or Code.Blt_Un_S or Code.Ble_Un or Code.Ble_Un_S or
        Code.Bgt_Un or Code.Bgt_Un_S or Code.Bge_Un or Code.Bge_Un_S=>6,
        Code.Brtrue or Code.Brtrue_S=>7,Code.Brfalse or Code.Brfalse_S=>8,_=>9
    };
    private static int BlitShape(Instruction x)
    {
        if(x.Operand is not MethodReference call||DrawClass(x)!=0)return 0;
        if(Blit(x))return 1;
        if(ThreeBlit(call))return 2;
        if(CommandBlit(call))return call.Parameters.Count==4?3:4;
        return 0;
    }
    private static (int PassKind,int? Literal,int MaterialKind,int LocalKind,int[] StoreKinds)
        BlitArguments(MethodDefinition m,HashSet<Instruction> entries,Instruction draw,
            HashSet<MethodDefinition> returns,HashSet<FieldDefinition> fields)
    {
        var il=m.Body.Instructions;int end=il.IndexOf(draw);int shape=BlitShape(draw);
        var stores=new int[7];
        if(shape==0||end<0)return (0,null,0,0,stores);
        int p=Previous(m,end);int pk=0;int? literal=null;
        if(!Chain(m,entries,p,end))return (0,null,0,0,stores);
        if(shape is 1 or 3)
        {
            literal=IntLiteral(il[p]);
            if(literal.HasValue)pk=1;
            else if(Local(il[p],false) is int passLocal&&passLocal>=0&&passLocal<m.Body.Variables.Count&&
                    m.Body.Variables[passLocal].VariableType.MetadataType==MetadataType.Int32)pk=2;
            else return (0,null,0,0,stores);
            p=Previous(m,p);
            if(!Chain(m,entries,p,end))return (pk,literal,0,0,stores);
        }
        else pk=3;
        int kind=MaterialProducer(il[p],m.Module,returns,fields);
        if(kind!=4)return (pk,literal,kind,0,stores);
        var local=Local(il[p],false);
        if(!local.HasValue||local.Value<0||local.Value>=m.Body.Variables.Count||
            !U(m.Body.Variables[local.Value].VariableType,"Material"))return (pk,literal,kind,1,stores);
        var defs=ReachingStores(m,il[p],local.Value);
        if(defs.Kind==0)return (pk,literal,kind,1,stores);
        foreach(var store in defs.Stores)
        {
            int index=il.IndexOf(store);int prior=Previous(m,index);
            int k=Chain(m,entries,prior,index)?MaterialProducer(il[prior],m.Module,returns,fields):0;
            stores[k]++;
        }
        if(defs.Kind==1)return (pk,literal,kind,2,stores);
        bool allCandidate=stores[1]+stores[2]==defs.Stores.Count;
        return (pk,literal,kind,allCandidate?3:4,stores);
    }
    // No external resolution: direct definition or exact unique same-module
    // nongeneric declaring type and scoped Material signature. Reject all others.
    private static (int Kind,FieldDefinition? Field) ExactMaterialField(FieldReference f,ModuleDefinition module)
    {
        if(!U(f.FieldType,"Material"))return (0,null);
        if(f is FieldDefinition d)return d.Module==module?(1,d):(0,null);
        var owner=f.DeclaringType;
        if(owner is TypeSpecification||owner.HasGenericParameters||owner.Scope!=module)return (0,null);
        var types=module.Types.SelectMany(Recurse).Where(t=>t.FullName==owner.FullName).Take(2).ToArray();
        if(types.Length!=1||types[0].HasGenericParameters)return (0,null);
        var matches=types[0].Fields.Where(x=>x.Name==f.Name&&U(x.FieldType,"Material")&&
            x.FieldType.Scope?.Name==f.FieldType.Scope?.Name).Take(2).ToArray();
        return matches.Length==1?(2,matches[0]):(0,null);
    }
    private static FieldReference? BlitField(MethodDefinition m,HashSet<Instruction> entries,Instruction draw)
    {
        var il=m.Body.Instructions;int end=il.IndexOf(draw);
        int shape=BlitShape(draw);if(shape==0||end<0)return null;
        int p=Previous(m,end);
        if(!Chain(m,entries,p,end))return null;
        if(shape is 1 or 3)
        {
            if(!IntLiteral(il[p]).HasValue&&!(Local(il[p],false) is int l&&l>=0&&l<m.Body.Variables.Count&&
                m.Body.Variables[l].VariableType.MetadataType==MetadataType.Int32))return null;
            p=Previous(m,p);
        }
        if(!Chain(m,entries,p,end)||il[p].OpCode.Code is not (Code.Ldfld or Code.Ldsfld)||
           il[p].Operand is not FieldReference field||!U(field.FieldType,"Material"))return null;
        var exact=ExactMaterialField(field,m.Module).Field;
        if(exact!=null&&exact.IsStatic!=(il[p].OpCode.Code==Code.Ldsfld))return null;
        return field;
    }
    // Fixed source categories, not a claim that a write reaches this draw.
    private static (int Kind,int ShaderKind) FieldStoreProducer(MethodDefinition m,HashSet<Instruction> entries,int i,
        HashSet<MethodDefinition> returns,HashSet<FieldDefinition> fields,HashSet<FieldDefinition> shaderFields)
    {
        var il=m.Body.Instructions;int p=Previous(m,i);
        if(!Chain(m,entries,p,i))return (0,0);
        var x=il[p];if(Ctor(x))
        {
            int q=Previous(m,p);if(!Chain(m,entries,q,i))return (1,0);
            var v=il[q];
            if(LoadField(v,"Shader")&&shaderFields.Contains((FieldDefinition)v.Operand))return (1,1);
            if(Find(v))
            {
                int k=Previous(m,q);
                if(Chain(m,entries,k,i)&&il[k].OpCode.Code==Code.Ldstr&&il[k].Operand is string name)
                    return (1,name=="UltimateWater/Depth/Depth Copy"?2:3);
                return (1,4);
            }
            if(v.Operand is FieldReference sf&&(v.OpCode.Code is Code.Ldfld or Code.Ldsfld)&&U(sf.FieldType,"Shader"))return (1,5);
            if(Call(v)&&v.Operand is MethodReference call&&U(call.ReturnType,"Shader"))return (1,6);
            if(v.OpCode.Code==Code.Ldnull)return (1,7);
            return (1,0);
        }
        int material=MaterialProducer(x,m.Module,returns,fields);
        if(material>0)return (material+1,0);
        if(ArgumentIndex(m,x).HasValue)return (8,0);
        if(x.OpCode.Code==Code.Dup)return (9,0);
        return (0,0);
    }
    // Structural reverse evaluation-stack producer census. Traverse reachable
    // predecessor edges only, stop at loops, EH, unsupported effects and budget.
    // No execution, stack verifier, heap aliasing or feasible-path claim.
    private static (int Pop,int Push)? StackEffect(MethodDefinition owner,Instruction x)
    {
        if(x.OpCode.Code is Code.Leave or Code.Leave_S or Code.Calli or Code.Jmp)return null;
        if(MethodCall(x))
        {
            if(x.Operand is not MethodReference call||call.CallingConvention==MethodCallingConvention.VarArg||call.Parameters.Count>32)return null;
            int pop=call.Parameters.Count+(call.HasThis&&x.OpCode.Code!=Code.Newobj?1:0);
            int push=x.OpCode.Code==Code.Newobj||call.ReturnType.MetadataType!=MetadataType.Void?1:0;
            return (pop,push);
        }
        if(x.OpCode.Code==Code.Ret)return (owner.ReturnType.MetadataType==MetadataType.Void?0:1,0);
        int Count(string shape,string prefix)
        {
            if(shape==prefix+"0")return 0;
            var parts=shape.Split('_');
            if(parts.Length>4||parts.Any(p=>!p.StartsWith(prefix,StringComparison.OrdinalIgnoreCase)||p.Equals(prefix+"All",StringComparison.OrdinalIgnoreCase)||p.Equals(prefix+"0",StringComparison.OrdinalIgnoreCase)))return -1;
            return parts.Length;
        }
        int pops=Count(x.OpCode.StackBehaviourPop.ToString(),"Pop");
        int pushes=Count(x.OpCode.StackBehaviourPush.ToString(),"Push");
        return pops<0||pushes<0?null:(pops,pushes);
    }
    private static (int Kind,HashSet<Instruction> Sites,int[] Stops) StackOrigins(MethodDefinition m,Instruction consumer,int depth)
    {
        var origins=new HashSet<Instruction>();var stops=new int[6];
        var reach=Reach(m,m.Body.Instructions.FirstOrDefault());
        if(reach==null||!reach.Contains(consumer)||depth<0||depth>64){stops[0]++;return (0,origins,stops);}
        var preds=reach.ToDictionary(x=>x,x=>new List<Instruction>());
        foreach(var x in reach)foreach(var y in Successors(x))
        {if(!preds.TryGetValue(y,out var p)){stops[0]++;return (0,origins,stops);}p.Add(x);}
        var index=m.Body.Instructions.Select((x,i)=>(x,i)).ToDictionary(p=>p.x,p=>p.i);
        var todo=new Queue<(Instruction Site,int Depth)>();var seen=new HashSet<(Instruction Site,int Depth)>();
        todo.Enqueue((consumer,depth));
        while(todo.Count>0)
        {
            var state=todo.Dequeue();if(!seen.Add(state))continue;
            if(seen.Count>8192){stops[1]++;break;}
            if(state.Depth>64){stops[1]++;continue;}
            if(preds[state.Site].Count==0){stops[2]++;continue;}
            foreach(var p in preds[state.Site])
            {
                if(index[p]>=index[state.Site]){stops[3]++;continue;}
                var effect=StackEffect(m,p);
                if(!effect.HasValue){stops[4]++;continue;}
                var (pop,push)=effect.Value;
                if(p.OpCode.Code==Code.Dup)
                {
                    todo.Enqueue((p,state.Depth<2?0:state.Depth-1));continue;
                }
                if(state.Depth<push)
                {
                    if(push!=1){stops[5]++;continue;}
                    origins.Add(p);continue;
                }
                todo.Enqueue((p,state.Depth-push+pop));
            }
        }
        return (stops.Sum()>0?1:origins.Count==0?0:2,origins,stops);
    }
    private static int StackProducerKind(MethodDefinition m,Instruction x,HashSet<MethodDefinition> returns,HashSet<FieldDefinition> fields)
    {
        if(Ctor(x))return 1;
        int k=MaterialProducer(x,m.Module,returns,fields);
        if(k>0)return k+1;
        if(ArgumentIndex(m,x).HasValue)return 8;
        if(x.OpCode.Code==Code.Castclass&&x.Operand is TypeReference c&&U(c,"Material"))return 9;
        if(x.OpCode.Code==Code.Isinst&&x.Operand is TypeReference a&&U(a,"Material"))return 10;
        if(MethodCall(x))return 11;
        if(x.OpCode.Code is Code.Ldfld or Code.Ldsfld)return 12;
        return 0;
    }
    // Bounded source graph. All terminals and failures are fixed categories.
    // Field and method branches enumerate declared stores/returns, not dynamic
    // reaching definitions, object identity, reflection or actual execution.
    private sealed class ShaderOriginReport
    {
        public int[] RootKinds=new int[10];
        public int[] Terminals=new int[4]; // exact name, other literal, null, unresolved
        public int[] Stops=new int[8]; // stack, local, field, call, argument, other, cycle, budget
        public int[] Edges=new int[5]; // Find string, local store, field store, return, cast
        public int Queries,FieldReferences,FieldWrites,FieldAddresses;
        public HashSet<Instruction> ExactLiteralSites=new();
    }
    private static bool SourceType(TypeReference t,bool name)=>name?t.MetadataType==MetadataType.String:U(t,"Shader");
    private static int ShaderRootKind(MethodDefinition m,Instruction x,HashSet<FieldDefinition> shaderFields)
    {
        if(Find(x))return 1;
        if((x.OpCode.Code is Code.Ldfld or Code.Ldsfld)&&x.Operand is FieldReference f&&U(f.FieldType,"Shader"))
            return f is FieldDefinition d&&shaderFields.Contains(d)?2:3;
        if(Local(x,false).HasValue)return 4;
        if(ArgumentIndex(m,x).HasValue)return 5;
        if(Call(x)&&x.Operand is MethodReference call&&U(call.ReturnType,"Shader"))return OwnTarget(x,m.Module)!=null?6:7;
        if(x.OpCode.Code==Code.Ldnull)return 8;
        if((x.OpCode.Code is Code.Castclass or Code.Isinst)&&x.Operand is TypeReference t&&U(t,"Shader"))return 9;
        return 0;
    }
    private static ShaderOriginReport ShaderConstructorSources(MethodDefinition owner,Instruction ctor,
        MethodDefinition[] methods,HashSet<FieldDefinition> knownShaderFields,string exactName)
    {
        var report=new ShaderOriginReport();
        var active=new HashSet<(MethodDefinition Method,Instruction Consumer,int Depth,bool Name)>();
        var completed=new HashSet<(MethodDefinition Method,Instruction Consumer,int Depth,bool Name)>();
        var terminals=new HashSet<(MethodDefinition Method,Instruction Site,bool Name)>();
        var fieldDefinitions=new HashSet<FieldDefinition>();
        int operations=0;
        void Stop(int category){report.Stops[category]++;report.Terminals[3]++;}
        void Query(MethodDefinition m,Instruction consumer,int stackDepth,bool name,int level,bool root=false)
        {
            if(level>12||++operations>256){Stop(7);return;}
            var key=(m,consumer,stackDepth,name);
            if(active.Contains(key)){Stop(6);return;}
            if(!completed.Add(key))return;
            active.Add(key);report.Queries++;
            try
            {
                var q=StackOrigins(m,consumer,stackDepth);
                if(q.Kind!=2){Stop(0);return;}
                foreach(var site in q.Sites)
                {
                    if(root)report.RootKinds[ShaderRootKind(m,site,knownShaderFields)]++;
                    Visit(m,site,name,level);
                }
            }
            finally{active.Remove(key);}
        }
        void Visit(MethodDefinition m,Instruction x,bool name,int level)
        {
            if(level>12||++operations>256){Stop(7);return;}
            if(name&&x.OpCode.Code==Code.Ldstr&&x.Operand is string literal)
            {
                if(terminals.Add((m,x,name)))report.Terminals[literal==exactName?0:1]++;
                if(literal==exactName)report.ExactLiteralSites.Add(x);
                return;
            }
            if(x.OpCode.Code==Code.Ldnull){if(terminals.Add((m,x,name)))report.Terminals[2]++;return;}
            if(!name&&Find(x)){report.Edges[0]++;Query(m,x,0,true,level+1);return;}
            if(Local(x,false) is int l)
            {
                if(l<0||l>=m.Body.Variables.Count||!SourceType(m.Body.Variables[l].VariableType,name)){Stop(1);return;}
                var definitions=ReachingStores(m,x,l);
                if(definitions.Kind!=2){Stop(1);return;}
                foreach(var store in definitions.Stores){report.Edges[1]++;Query(m,store,0,name,level+1);}
                return;
            }
            if(x.OpCode.Code is Code.Ldfld or Code.Ldsfld)
            {
                // Restrict to authenticated direct same-module field definitions.
                if(x.Operand is not FieldDefinition f||f.Module!=m.Module||!SourceType(f.FieldType,name)||
                   f.IsStatic!=(x.OpCode.Code==Code.Ldsfld)){Stop(2);return;}
                report.FieldReferences++;
                var writes=new List<(MethodDefinition Method,Instruction Site)>();
                int addresses=0;bool ambiguous=false;
                foreach(var method in methods)
                {
                    foreach(var ins in method.Body.Instructions)
                    {
                        if(ins.Operand is not FieldReference fr||fr.Name!=f.Name||
                           fr.DeclaringType.FullName!=f.DeclaringType.FullName||
                           fr.FieldType.FullName!=f.FieldType.FullName)continue;
                        if(ins.OpCode.Code is not (Code.Stfld or Code.Stsfld or Code.Ldflda or Code.Ldsflda))continue;
                        if(fr!=f){ambiguous=true;continue;}
                        if(ins.OpCode.Code is Code.Ldflda or Code.Ldsflda){addresses++;continue;}
                        if(f.IsStatic!=(ins.OpCode.Code==Code.Stsfld)){ambiguous=true;continue;}
                        writes.Add((method,ins));
                        if(writes.Count>64){Stop(7);return;}
                    }
                }
                if(fieldDefinitions.Add(f)){report.FieldWrites+=writes.Count;report.FieldAddresses+=addresses;}
                if(ambiguous||addresses>0||writes.Count==0){Stop(2);return;}
                foreach(var store in writes){report.Edges[2]++;Query(store.Method,store.Site,0,name,level+1);}
                return;
            }
            if(Call(x)&&x.Operand is MethodReference reference&&SourceType(reference.ReturnType,name))
            {
                var method=OwnTarget(x,m.Module);
                if(method==null||method.HasGenericParameters||method.DeclaringType.HasGenericParameters){Stop(3);return;}
                var reach=Reach(method,method.Body.Instructions.FirstOrDefault());
                if(reach==null){Stop(3);return;}
                var rets=reach.Where(i=>i.OpCode.Code==Code.Ret).ToArray();
                if(rets.Length==0||rets.Length>64){Stop(3);return;}
                foreach(var ret in rets){report.Edges[3]++;Query(method,ret,0,name,level+1);}
                return;
            }
            if(x.OpCode.Code==Code.Castclass&&x.Operand is TypeReference type&&SourceType(type,name))
            {report.Edges[4]++;Query(m,x,0,name,level+1);return;}
            if(ArgumentIndex(m,x).HasValue){Stop(4);return;}
            Stop(5);
        }
        if(!Ctor(ctor)){Stop(5);return report;}
        Query(owner,ctor,0,false,0,true);
        return report;
    }
    // Classify terminal evidence, not runtime binding or default field values.
    private static int ConstructorClass(ShaderOriginReport report)
    {
        var t=report.Terminals;
        if(t[0]>0)return t[1]+t[2]+t[3]==0?0:1;
        if(t[3]>0||t.Sum()==0)return 4;
        if(t[1]>0)return t[2]==0?2:3;
        return 3;
    }
    private static int MaterialConsumerClass(Instruction site,int parameter)
    {
        if(!Call(site)||site.Operand is not MethodReference m)return 7;
        if(parameter<0)return MaterialSetPass(m)?0:1;
        if((Blit(site)||ThreeBlit(m)||CommandBlit(m))&&parameter==2)return 2;
        bool graphics=U(m.DeclaringType,"Graphics")&&!m.HasThis;
        bool command=m.DeclaringType.FullName=="UnityEngine.Rendering.CommandBuffer"&&
            m.DeclaringType.Scope?.Name=="UnityEngine.CoreModule"&&m.HasThis;
        bool draw=m.Name is "DrawMesh" or "DrawRenderer" or "DrawProcedural" or
            "DrawProceduralIndirect" or "DrawMeshInstanced" or "DrawMeshInstancedIndirect" or
            "DrawMeshInstancedProcedural" or "DrawRendererList";
        if((graphics||command)&&draw&&U(m.Parameters[parameter].ParameterType,"Material"))return 3;
        if((graphics||command)&&U(m.Parameters[parameter].ParameterType,"Material"))return 4;
        if(U(m.Parameters[parameter].ParameterType,"Material"))return 5;
        if(U(m.Parameters[parameter].ParameterType,"Object"))return 6;
        return 7;
    }
    // Reverse through local stores and exact Material casts only; field and
    // return candidates are labelled, not resolved to a runtime heap object.
    private static int[] CandidateMaterialOrigins(MethodDefinition owner,Instruction consumer,int depth,
        HashSet<FieldDefinition> fields,HashSet<MethodDefinition> returns,HashSet<Instruction> constructors)
    {
        var kinds=new int[5]; // candidate field, candidate return, candidate ctor, other, unresolved
        var active=new HashSet<(Instruction,int)>();var done=new HashSet<(Instruction,int)>();int operations=0;
        void Walk(Instruction x,int d,int level)
        {
            if(level>8||++operations>128){kinds[4]++;return;}
            var key=(x,d);
            if(active.Contains(key)){kinds[4]++;return;}
            if(!done.Add(key))return;
            active.Add(key);
            try
            {
                var q=StackOrigins(owner,x,d);
                if(q.Kind!=2){kinds[4]++;return;}
                foreach(var origin in q.Sites)
                {
                    if(LoadField(origin,"Material")&&fields.Contains((FieldDefinition)origin.Operand)){kinds[0]++;continue;}
                    var target=OwnTarget(origin,owner.Module);
                    if(target!=null&&returns.Contains(target)){kinds[1]++;continue;}
                    if(constructors.Contains(origin)){kinds[2]++;continue;}
                    if(Local(origin,false) is int local)
                    {
                        if(local<0||local>=owner.Body.Variables.Count||
                           !(U(owner.Body.Variables[local].VariableType,"Material")||U(owner.Body.Variables[local].VariableType,"Object"))){kinds[4]++;continue;}
                        var defs=ReachingStores(owner,origin,local);
                        if(defs.Kind!=2){kinds[4]++;continue;}
                        foreach(var store in defs.Stores)Walk(store,0,level+1);
                        continue;
                    }
                    if(origin.OpCode.Code==Code.Castclass&&origin.Operand is TypeReference type&&U(type,"Material"))
                    {Walk(origin,0,level+1);continue;}
                    kinds[3]++;
                }
            }
            finally{active.Remove(key);}
        }
        Walk(consumer,depth,0);
        if(kinds.Sum()==0)kinds[4]++;
        return kinds;
    }
    private static int CandidateOriginClass(int[] origins)
    {
        int positive=origins[0]+origins[1]+origins[2];
        if(positive>0)return origins[3]+origins[4]==0?0:1;
        return origins[4]>0?3:2;
    }
    // Only admitted exact scoped CommandBuffer overloads have a pass-slot
    // interpretation. Other named draws stay unclassified.
    private static (int Shape,int Pass,int Submesh) ExactDrawShape(Instruction site,int material)
    {
        if(!Call(site)||site.Operand is not MethodReference m||
           m.DeclaringType.FullName!="UnityEngine.Rendering.CommandBuffer"||
           m.DeclaringType.Scope?.Name!="UnityEngine.CoreModule"||!m.HasThis||
           m.ReturnType.MetadataType!=MetadataType.Void)return (0,-1,-1);
        var p=m.Parameters;
        bool I(int i)=>i<p.Count&&p[i].ParameterType.MetadataType==MetadataType.Int32;
        bool T(int i,string n)=>i<p.Count&&U(p[i].ParameterType,n);
        bool Tail(int count)=>p.Count==count||(p.Count==count+1&&T(count,"MaterialPropertyBlock"));
        if(m.Name=="DrawMesh"&&material==2&&Tail(5)&&T(0,"Mesh")&&T(1,"Matrix4x4")&&T(2,"Material")&&I(3)&&I(4))
            return (1,4,3);
        if(m.Name=="DrawRenderer"&&material==1&&p.Count==4&&T(0,"Renderer")&&T(1,"Material")&&I(2)&&I(3))
            return (2,3,2);
        if(m.Name=="DrawProcedural"&&material==1&&Tail(6)&&T(0,"Matrix4x4")&&T(1,"Material")&&I(2)&&T(3,"MeshTopology")&&I(4)&&I(5))
            return (3,2,-1);
        return (0,-1,-1);
    }
    // Integer parameter origins: exact direct constants or bounded typed local
    // stores. A dynamic value or partial graph is not a known pass number.
    private static int[] DrawIntegerOrigins(MethodDefinition m,Instruction site,int depth,HashSet<Instruction>? literals=null)
    {
        var result=new int[13]; // literal -1,0..8,other,unknown,not applicable
        var active=new HashSet<(Instruction,int)>();var done=new HashSet<(Instruction,int)>();int operations=0;
        void Walk(Instruction x,int d,int level)
        {
            if(level>8||++operations>128){result[11]++;return;}
            var key=(x,d);
            if(active.Contains(key)){result[11]++;return;}
            if(!done.Add(key))return;
            active.Add(key);
            try
            {
                var q=StackOrigins(m,x,d);
                if(q.Kind!=2){result[11]++;return;}
                foreach(var origin in q.Sites)
                {
                    if(IntLiteral(origin) is int n){result[ConstantBucket(n)]++;literals?.Add(origin);continue;}
                    if(Local(origin,false) is int l&&l>=0&&l<m.Body.Variables.Count&&
                       m.Body.Variables[l].VariableType.MetadataType==MetadataType.Int32)
                    {
                        var defs=ReachingStores(m,origin,l);
                        if(defs.Kind!=2){result[11]++;continue;}
                        foreach(var store in defs.Stores)Walk(store,0,level+1);
                        continue;
                    }
                    result[11]++;
                }
            }
            finally{active.Remove(key);}
        }
        if(depth<0)result[12]++;else Walk(site,depth,0);
        if(result.Sum()==0)result[11]++;
        return result;
    }
    // Structural discriminator: taken and fallthrough regions must each
    // reach the draw and contain exactly one exclusive literal origin.
    // This is not a proof that either control-flow path is executable.
    private static (int Kind,int Taken,int Fall) DiscriminatePass(MethodDefinition m,Instruction branch,Instruction draw,HashSet<Instruction> literals)
    {
        if(literals.Count!=2||branch.Operand is not Instruction target||
           !TruthBranch(branch.OpCode.Code)&&!BinaryBranch(branch.OpCode.Code))return (0,-1,-1);
        var a=Reach(m,target);var b=Reach(m,branch.Next);
        if(a==null||b==null||!a.Contains(draw)||!b.Contains(draw)||a.Contains(branch)||b.Contains(branch))return (0,-1,-1);
        var left=literals.Where(x=>a.Contains(x)&&!b.Contains(x)).ToArray();
        var right=literals.Where(x=>b.Contains(x)&&!a.Contains(x)).ToArray();
        if(left.Length!=1||right.Length!=1)return (0,-1,-1);
        var x=IntLiteral(left[0]);var y=IntLiteral(right[0]);
        if(!x.HasValue||!y.HasValue||x==y)return (0,-1,-1);
        return (TruthBranch(branch.OpCode.Code)?1:2,x.Value,y.Value);
    }
    private static int PredicateOrigin(Instruction x)
    {
        if(ReceiverClass(x)==3)return 1;
        if(IntLiteral(x).HasValue)return 2;
        if(Local(x,false).HasValue)return 3;
        if(x.OpCode.Code is Code.Ldfld or Code.Ldsfld&&x.Operand is FieldReference f)
            return f.FieldType.MetadataType==MetadataType.Boolean?4:f.FieldType.MetadataType==MetadataType.Int32?5:6;
        if(x.OpCode.Code is Code.Ldarg or Code.Ldarg_S or Code.Ldarg_0 or Code.Ldarg_1 or Code.Ldarg_2 or Code.Ldarg_3)return 7;
        if(Comparison(x.OpCode.Code))return 8;
        if(Call(x))return 9;
        return 10;
    }
    // Exact, local non-generic metadata identity only; no external resolver.
    private static FieldDefinition? ExactPredicateField(Instruction x,ModuleDefinition module)
    {
        if(x.OpCode.Code is not (Code.Ldfld or Code.Ldsfld)||x.Operand is not FieldReference f)return null;
        FieldDefinition? result=null;
        if(f is FieldDefinition d&&d.Module==module)result=d;
        else if(f.DeclaringType is not TypeSpecification&&!f.DeclaringType.HasGenericParameters&&f.DeclaringType.Scope==module)
        {
            var owners=module.Types.SelectMany(Recurse).Where(t=>t.FullName==f.DeclaringType.FullName).Take(2).ToArray();
            if(owners.Length==1&&!owners[0].HasGenericParameters)
            {
                var candidates=owners[0].Fields.Where(q=>q.Name==f.Name&&q.FieldType.FullName==f.FieldType.FullName&&
                    q.FieldType.Scope?.Name==f.FieldType.Scope?.Name).Take(2).ToArray();
                if(candidates.Length==1)result=candidates[0];
            }
        }
        return result!=null&&result.IsStatic==(x.OpCode.Code==Code.Ldsfld)?result:null;
    }
    private static TypeDefinition? LocalEnum(FieldDefinition f)
    {
        var t=f.FieldType;
        if(t is TypeSpecification||t.HasGenericParameters)return null;
        if(t is TypeDefinition d)return d.Module==f.Module&&d.IsEnum?d:null;
        if(t.Scope!=f.Module)return null;
        var types=f.Module.Types.SelectMany(Recurse).Where(x=>x.FullName==t.FullName).Take(2).ToArray();
        return types.Length==1&&types[0].IsEnum?types[0]:null;
    }
    private static int PredicateFieldKind(FieldDefinition f)
    {
        if(f.FieldType.MetadataType==MetadataType.Boolean)return 0;
        if(f.FieldType.MetadataType==MetadataType.Int32)return 1;
        if(LocalEnum(f)!=null)return 2;
        if(f.FieldType.IsValueType)return 3;
        return 4;
    }
    private static int? IntegralConstant(object? x)=>x switch
    {
        int i=>i,sbyte i=>i,byte i=>i,short i=>i,ushort i=>i,uint i when i<=int.MaxValue=>(int)i,
        long i when i>=int.MinValue&&i<=int.MaxValue=>(int)i,_=>null
    };
    private sealed class PredicateFieldReport
    {
        public int Reads,Writes,Addresses,UnresolvedReferences,EnumMembers,EnumMatchingMembers;
        public int[] WriteOrigins=new int[13];
        public int[] WriteMethods=new int[3];
        public int[] WriteRootKinds=new int[11];
    }
    private static PredicateFieldReport PredicateFieldCensus(FieldDefinition f,MethodDefinition[] methods,int literal)
    {
        var r=new PredicateFieldReport();
        var e=LocalEnum(f);
        if(e!=null)
        {
            foreach(var member in e.Fields.Where(x=>x.IsStatic&&x.IsLiteral&&x.HasConstant))
            {
                r.EnumMembers++;
                if(IntegralConstant(member.Constant)==literal)r.EnumMatchingMembers++;
            }
        }
        foreach(var m in methods)foreach(var site in m.Body.Instructions)
        {
            if(site.OpCode.Code is not (Code.Ldfld or Code.Ldsfld or Code.Stfld or Code.Stsfld or Code.Ldflda or Code.Ldsflda)||
               site.Operand is not FieldReference reference||reference.Name!=f.Name||
               reference.DeclaringType.FullName!=f.DeclaringType.FullName||reference.FieldType.FullName!=f.FieldType.FullName)continue;
            // Only direct field definitions are counted as admitted; matching
            // reference shapes without proven identity remain separate.
            if(reference!=f){r.UnresolvedReferences++;continue;}
            if(site.OpCode.Code is Code.Ldflda or Code.Ldsflda){r.Addresses++;continue;}
            if(site.OpCode.Code is Code.Ldfld or Code.Ldsfld){r.Reads++;continue;}
            if(f.IsStatic!=(site.OpCode.Code==Code.Stsfld)){r.UnresolvedReferences++;continue;}
            if(++r.Writes>512)throw new InvalidOperationException();
            r.WriteMethods[m.IsConstructor?(m.IsStatic?0:1):2]++;
            var origins=StackOrigins(m,site,0);
            if(origins.Kind!=2)r.WriteRootKinds[0]++;
            else foreach(var root in origins.Sites)r.WriteRootKinds[PredicateOrigin(root)]++;
            var values=DrawIntegerOrigins(m,site,0);
            for(int i=0;i<13;i++)r.WriteOrigins[i]+=values[i];
        }
        return r;
    }
    // The second Find result is not a material constructor: check the exact
    // stack slot consumed by its immediately adjacent call and typed signature.
    private static (int Class,int Slots) FindCallConsumer(MethodDefinition m,HashSet<Instruction> e,int find)
    {
        var il=m.Body.Instructions;
        if(find<0||find>=il.Count||!Find(il[find]))return (0,0);
        int p=SkipNops(m,e,find+1);
        if(!Chain(m,e,find,p)||!Call(il[p])||il[p].Operand is not MethodReference call||
           call.Parameters.Count>32||call.CallingConvention==MethodCallingConvention.VarArg)return (0,0);
        var site=il[p];int slots=0,category=0;
        for(int slot=0;slot<call.Parameters.Count+(call.HasThis?1:0);slot++)
        {
            var q=StackOrigins(m,site,slot);
            if(q.Kind!=2||!q.Sites.SetEquals(new[]{il[find]}))continue;
            slots++;
            if(slot==call.Parameters.Count&&call.HasThis)
            {
                if(U(call.DeclaringType,"Shader")&&call.Name=="get_isSupported"&&call.Parameters.Count==0&&
                   call.ReturnType.MetadataType==MetadataType.Boolean)category=1;
                else if(U(call.DeclaringType,"Shader"))category=2;
                else if(U(call.DeclaringType,"Object"))category=3;
                else category=4;
            }
            else
            {
                var parameter=call.Parameters[call.Parameters.Count-1-slot].ParameterType;
                if(U(call.DeclaringType,"Object")&&!call.HasThis&&U(parameter,"Object")&&
                   call.ReturnType.MetadataType==MetadataType.Boolean)
                {
                    if(call.Name=="op_Implicit"&&call.Parameters.Count==1)category=5;
                    else if((call.Name=="op_Equality"||call.Name=="op_Inequality")&&call.Parameters.Count==2&&
                            call.Parameters.All(x=>U(x.ParameterType,"Object")))category=6;
                    else category=7;
                }
                else if(U(parameter,"Shader"))category=8;
                else if(U(parameter,"Object"))category=9;
                else category=10;
            }
        }
        return slots==1?(category,slots):(0,slots);
    }
    private static int UncoveredFindConsumer(MethodDefinition m,HashSet<Instruction> entries,int i)
    {
        var il=m.Body.Instructions;
        int p=SkipNops(m,entries,i+1);
        if(!Chain(m,entries,i,p))return 0;
        var x=il[p];
        if(Ctor(x))return 1;
        if(StoreField(x,"Shader"))return 2;
        if(Local(x,true).HasValue)return 3;
        if(x.OpCode.Code==Code.Ret)return 4;
        if(x.OpCode.Code==Code.Dup)return 5;
        if(Call(x))return 6;
        if(x.OpCode.Code==Code.Pop)return 7;
        return 8;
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
    // Additional evidence is restricted to exact authenticated assembly identity,
    // exact type name, enum metadata and structural literal roots. No Resolve(),
    // reflection invocation, guessed forwarding or raw original identifiers.
    private sealed record ProviderType(int Kind,TypeDefinition? Definition);
    private static ProviderType ExactProviderType(TypeReference t,ModuleDefinition owner,AssemblyDefinition[] providers)
    {
        if(t is TypeSpecification||t.HasGenericParameters||t is GenericParameter)return new(0,null);
        if(t.Scope==owner)
        {
            var defs=owner.Types.SelectMany(Recurse).Where(x=>x.FullName==t.FullName).Take(2).ToArray();
            return defs.Length==1&&!defs[0].HasGenericParameters?new(1,defs[0]):new(2,null);
        }
        if(t.Scope is not AssemblyNameReference reference)return new(3,null);
        var matching=providers.Where(x=>StringComparer.Ordinal.Equals(x.Name.FullName,reference.FullName)).Take(2).ToArray();
        if(matching.Length!=1)return new(matching.Length==0?4:5,null);
        if(matching[0].Modules.Count!=1)return new(6,null);
        var types=matching[0].MainModule.Types.SelectMany(Recurse).Where(x=>x.FullName==t.FullName).Take(2).ToArray();
        if(types.Length!=1||types[0].HasGenericParameters)return new(6,null);
        return new(7,types[0]);
    }
    private sealed class ProviderEvidence
    {
        public int Fields,EnumMembers,EnumMatchingMembers,DistinctLiteralValues,Writes;
        public int[] TypeResolution=new int[8],DefinitionKinds=new int[3],WriteClasses=new int[3],WriteRelations=new int[3];
    }
    private static ProviderEvidence ExactProviderEvidence(FieldDefinition f,int comparison,MethodDefinition[] methods,AssemblyDefinition[] providers)
    {
        var r=new ProviderEvidence{Fields=1};
        var resolved=ExactProviderType(f.FieldType,f.Module,providers);
        r.TypeResolution[resolved.Kind]++;
        var definition=resolved.Definition;
        r.DefinitionKinds[definition==null?0:definition.IsEnum?1:2]++;
        if(definition?.IsEnum==true)
            foreach(var member in definition.Fields.Where(x=>x.IsStatic&&x.IsLiteral&&x.HasConstant))
            {
                r.EnumMembers++;
                if(IntegralConstant(member.Constant)==comparison)r.EnumMatchingMembers++;
            }
        var distinct=new HashSet<int>();
        foreach(var m in methods)foreach(var site in m.Body.Instructions)
        {
            if(site.Operand!=f||site.OpCode.Code is not (Code.Stfld or Code.Stsfld))continue;
            if(f.IsStatic!=(site.OpCode.Code==Code.Stsfld))continue;
            if(++r.Writes>512)throw new InvalidOperationException();
            var roots=StackOrigins(m,site,0);
            if(roots.Kind!=2||roots.Sites.Count!=1){r.WriteClasses[0]++;r.WriteRelations[0]++;continue;}
            var value=IntLiteral(roots.Sites.Single());
            if(!value.HasValue){r.WriteClasses[1]++;r.WriteRelations[0]++;continue;}
            r.WriteClasses[2]++;r.WriteRelations[value.Value==comparison?1:2]++;
            distinct.Add(value.Value);
        }
        r.DistinctLiteralValues=distinct.Count;
        return r;
    }
    private static void ProviderControls()
    {
        using var owner=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("OwnerSynthetic",new Version(1,0,0,0)),"OwnerSynthetic",ModuleKind.Dll);
        using var provider=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("ProviderSynthetic",new Version(1,0,0,0)),"ProviderSynthetic",ModuleKind.Dll);
        var om=owner.MainModule;var pm=provider.MainModule;
        var en=new TypeDefinition("Synthetic","Kind",TypeAttributes.Public|TypeAttributes.Sealed,
            new TypeReference("System","Enum",pm,pm.TypeSystem.CoreLibrary));pm.Types.Add(en);
        en.Fields.Add(new FieldDefinition("value__",FieldAttributes.Public|FieldAttributes.SpecialName|FieldAttributes.RTSpecialName,pm.TypeSystem.Int32));
        en.Fields.Add(new FieldDefinition("One",FieldAttributes.Public|FieldAttributes.Static|FieldAttributes.Literal,en){Constant=1});
        var tr=new TypeReference("Synthetic","Kind",om,new AssemblyNameReference("ProviderSynthetic",new Version(1,0,0,0)),true);
        var host=new TypeDefinition("Synthetic","Holder",TypeAttributes.Public|TypeAttributes.Class,om.TypeSystem.Object);om.Types.Add(host);
        var field=new FieldDefinition("Value",FieldAttributes.Static|FieldAttributes.Public,tr);host.Fields.Add(field);
        var meth=new MethodDefinition("Write",MethodAttributes.Public|MethodAttributes.Static,om.TypeSystem.Void);host.Methods.Add(meth);
        var il=meth.Body.GetILProcessor();il.Emit(OpCodes.Ldc_I4_1);il.Emit(OpCodes.Stsfld,field);
        il.Emit(OpCodes.Ldc_I4,91);il.Emit(OpCodes.Stsfld,field);il.Emit(OpCodes.Ret);
        void CheckProvider(bool x){if(!x)throw new InvalidOperationException();}
        CheckProvider(ExactProviderType(tr,om,new[]{provider}).Kind==7);
        CheckProvider(ExactProviderType(tr,om,Array.Empty<AssemblyDefinition>()).Kind==4);
        CheckProvider(ExactProviderType(tr,om,new[]{provider,provider}).Kind==5);
        var wrong=new TypeReference("Synthetic","Kind",om,new AssemblyNameReference("ProviderSynthetic",new Version(2,0,0,0)),true);
        CheckProvider(ExactProviderType(wrong,om,new[]{provider}).Kind==4);
        CheckProvider(ExactProviderType(new TypeReference("Synthetic","Absent",om,tr.Scope,true),om,new[]{provider}).Kind==6);
        CheckProvider(ExactProviderType(new ArrayType(tr),om,new[]{provider}).Kind==0);
        var ev=ExactProviderEvidence(field,1,new[]{meth},new[]{provider});
        CheckProvider(ev.EnumMembers==1&&ev.EnumMatchingMembers==1&&ev.DefinitionKinds[1]==1);
        CheckProvider(ev.Writes==2&&ev.WriteClasses[2]==2&&ev.WriteRelations.SequenceEqual(new[]{0,1,1})&&ev.DistinctLiteralValues==2);
        Console.WriteLine("GT_DEPTH_PROVIDER_SELFTEST_PASS=8");
    }
    private static ProviderEvidence? providerEvidence;
    private static AssemblyDefinition[] providerAssemblies=Array.Empty<AssemblyDefinition>();
    private static object Scan(AssemblyDefinition asm,string name)
    {
        var ms=asm.Modules.SelectMany(m=>m.Types.SelectMany(Recurse)).SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
        if(ms.Length>100000)throw new InvalidOperationException();
        var entries=ms.ToDictionary(m=>m,Entrances);
        var shaders=new HashSet<FieldDefinition>();int exactFind=0;
        var exactFindLiteralSites=new HashSet<Instruction>();
        foreach(var m in ms)
        {
            var il=m.Body.Instructions;var e=entries[m];
            for(int i=1;i<il.Count;i++)
            {
                if(!Find(il[i])||!Chain(m,e,i-1,i)||!Literal(il[i-1],name))continue;
                exactFind++;exactFindLiteralSites.Add(il[i-1]);
                if(Chain(m,e,i-1,i+1)&&StoreField(il[i+1],"Shader"))shaders.Add((FieldDefinition)il[i+1].Operand);
            }
        }
        string[] stops={"consumed","return","boundary","budget","unsupported","exhausted"};
        var seedStops=new int[6];var readStops=new int[6];
        var fields=new HashSet<FieldDefinition>();var returnMethods=new HashSet<MethodDefinition>();
        var seedStoreSites=new HashSet<Instruction>();
        var readArgClasses=new int[8];var extraWriteClasses=new int[6];
        var readDispatchShapes=new int[7];var readParameterShapes=new int[8];var readGenericArgumentShapes=new int[10];
        int markedArgumentObservations=0;
        var objectCallClasses=new int[11];
        var countBranchKinds=new int[4];var countBranchConstants=new int[12];
        var countBranchSites=new HashSet<Instruction>();var stopBranchSites=new HashSet<Instruction>();
        var branchRegions=new Dictionary<Instruction,(MethodDefinition Method,int Seed)>();
        int sameSeedCountBranch=0;
        var receiverClasses=new int[10];var unsupportedClasses=new int[11];
        var receiverSeedClasses=new int[2];var unsupportedSeedClasses=new int[2];
        var objectTargets=new HashSet<(MethodDefinition Method,int Parameter)>();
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
        var candidateMethods=new HashSet<MethodDefinition>();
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
                candidateMethods.Add(m);
                if(field)fieldReads++;else returnCalls++;
                var r=Trace(m,e,i);readStops[Array.IndexOf(stops,r.Stop)]++;
                readBlit+=r.BlitSites;readSetPass+=r.SetPassSites;readReceiver+=r.ReceiverCalls;readArguments+=r.ArgumentCalls;readEscapes+=r.UnsupportedEscapes;
                if(r.ReceiverSites.Count!=r.ReceiverCalls)throw new InvalidOperationException();
                foreach(var site in r.ReceiverSites)
                {
                    int receiverClass=ReceiverClass(site);receiverClasses[receiverClass]++;receiverSeedClasses[field?0:1]++;
                    if(receiverClass!=3)continue;
                    var link=CountBranch(m,e,site);
                    countBranchKinds[link.Kind]++;
                    if(link.Kind==0)continue;
                    var branch=link.Branch??throw new InvalidOperationException();
                    countBranchConstants[ConstantBucket(link.Constant)]++;
                    countBranchSites.Add(branch);branchRegions.TryAdd(branch,(m,i));
                    if(branch==r.UnsupportedSite)sameSeedCountBranch++;
                }
                if(r.Stop=="unsupported")
                {
                    var site=r.UnsupportedSite??throw new InvalidOperationException();
                    unsupportedClasses[UnsupportedClass(site)]++;
                    unsupportedSeedClasses[field?0:1]++;
                    if(UnsupportedClass(site)==0)
                    {stopBranchSites.Add(site);branchRegions.TryAdd(site,(m,i));}
                }
                else if(r.UnsupportedSite!=null)throw new InvalidOperationException();
                foreach(var edge in r.ArgEdges)
                {
                    int k=ArgClass(edge.Site,edge.Marked,m.Module,out var edgeTarget);
                    readArgClasses[k]++;
                    readDispatchShapes[DispatchShape(edge.Site)]++;
                    int objectClass=ObjectCallClass(edge.Site,edge.Marked,m.Module,out var objectTarget);
                    objectCallClasses[objectClass]++;
                    if(objectTarget!=null)objectTargets.Add((objectTarget,edge.Marked[0]));
                    if(edge.Site.Operand is not MethodReference reference)throw new InvalidOperationException();
                    foreach(int parameter in edge.Marked)
                    {
                        if(parameter<0||parameter>=reference.Parameters.Count)throw new InvalidOperationException();
                        var type=reference.Parameters[parameter].ParameterType;
                        markedArgumentObservations++;
                        readParameterShapes[ParameterShape(type)]++;
                        readGenericArgumentShapes[GenericArgumentShape(reference,type)]++;
                    }
                    if(edgeTarget!=null)oneHopTargets.Add((edgeTarget,edge.Marked[0]));
                }
                for(int p=0;p<9;p++)readPasses[p]+=r.Passes[p];
            }
        }
        // Census all original scoped Material(Shader) constructors. Fail closed
        // rather than silently truncate when the admitted bound is exceeded.
        var ctorSites=new List<(MethodDefinition Method,Instruction Site)>();
        foreach(var method in ms)foreach(var site in method.Body.Instructions)
        {if(Ctor(site))ctorSites.Add((method,site));}
        if(ctorSites.Count>512)throw new InvalidOperationException();
        var ctorClasses=new int[5];var ctorTerminalKinds=new int[4];var ctorStopKinds=new int[8];
        var matchingConstructors=new HashSet<Instruction>();var coveredFindLiterals=new HashSet<Instruction>();
        foreach(var row in ctorSites)
        {
            var graph=ShaderConstructorSources(row.Method,row.Site,ms,shaders,name);
            int k=ConstructorClass(graph);ctorClasses[k]++;
            for(int i=0;i<4;i++)ctorTerminalKinds[i]+=graph.Terminals[i];
            for(int i=0;i<8;i++)ctorStopKinds[i]+=graph.Stops[i];
            coveredFindLiterals.UnionWith(graph.ExactLiteralSites);
            if(k is 0 or 1){matchingConstructors.Add(row.Site);candidateMethods.Add(row.Method);}
        }
        if(candidateMethods.Count>128)throw new InvalidOperationException();
        var typedConsumerClasses=new int[8];var typedConsumerOrigins=new int[32];
        var typedConsumerProducerKinds=new int[5];int typedConsumerSlots=0;
        var positiveDrawShapes=new int[4];var positiveDrawPassOrigins=new int[13];var positiveDrawSubmeshOrigins=new int[13];
        var positiveDrawMaterialOrigins=new int[5];var uncoveredFindConsumers=new int[9];
        int positiveDrawSlots=0,uncoveredFindSites=0;
        int passSelectorCount=0,passSelectorCountBranchOverlap=0,passSelectorStopBranchOverlap=0;
        var selectorKinds=new int[3];var selectorRelations=new int[10];var selectorTaken=new int[13];var selectorFall=new int[13];
        var selectorPredicateOrigins=new int[11];var selectorPredicateQueryKinds=new int[3];
        var selectorLiteralBuckets=new int[12];var selectorFieldKinds=new int[5];var selectorFieldStaticKinds=new int[2];
        var selectorFieldWriteOrigins=new int[13];var selectorFieldWriteMethods=new int[3];var selectorFieldWriteRootKinds=new int[11];
        var secondFindCallClasses=new int[11];
        int admittedPredicatePairs=0,predicateFieldReads=0,predicateFieldWrites=0,predicateFieldAddresses=0,
            predicateFieldUnresolved=0,predicateEnumMembers=0,predicateEnumMatchingMembers=0,secondFindCallSlots=0;
        var predicateFields=new HashSet<FieldDefinition>();
        foreach(var method in ms)
        {
            var il=method.Body.Instructions;
            for(int i=1;i<il.Count;i++)
            {
                if(!exactFindLiteralSites.Contains(il[i-1])||coveredFindLiterals.Contains(il[i-1])||!Find(il[i]))continue;
                uncoveredFindSites++;int consumer=UncoveredFindConsumer(method,entries[method],i);uncoveredFindConsumers[consumer]++;
                if(consumer==6)
                {
                    var second=FindCallConsumer(method,entries[method],i);secondFindCallClasses[second.Class]++;secondFindCallSlots+=second.Slots;
                }
            }
        }
        void Observe(MethodDefinition m,Instruction site,int parameter,int depth)
        {
            if(++typedConsumerSlots>4096)throw new InvalidOperationException();
            int category=MaterialConsumerClass(site,parameter);
            var origins=CandidateMaterialOrigins(m,site,depth,fields,returnMethods,matchingConstructors);
            typedConsumerClasses[category]++;
            typedConsumerOrigins[category*4+CandidateOriginClass(origins)]++;
            for(int i=0;i<5;i++)typedConsumerProducerKinds[i]+=origins[i];
            if(category==3&&CandidateOriginClass(origins)==0&&site.Operand is MethodReference draw)
            {
                positiveDrawSlots++;
                var shape=ExactDrawShape(site,parameter);positiveDrawShapes[shape.Shape]++;
                var passLiterals=new HashSet<Instruction>();
                var pass=DrawIntegerOrigins(m,site,shape.Pass<0?-1:draw.Parameters.Count-1-shape.Pass,passLiterals);
                if(pass[11]+pass[12]==0&&passLiterals.Count==2)
                {
                    var reached=Reach(m,m.Body.Instructions.FirstOrDefault());
                    if(reached!=null)
                    foreach(var branch in reached)
                    {
                        var selector=DiscriminatePass(m,branch,site,passLiterals);
                        if(selector.Kind==0)continue;
                        passSelectorCount++;selectorKinds[selector.Kind]++;
                        selectorRelations[BranchRelation(branch)]++;
                        selectorTaken[ConstantBucket(selector.Taken)]++;selectorFall[ConstantBucket(selector.Fall)]++;
                        if(countBranchSites.Contains(branch))passSelectorCountBranchOverlap++;
                        if(stopBranchSites.Contains(branch))passSelectorStopBranchOverlap++;
                        if(selector.Kind==2&&BranchRelation(branch)==0)
                        {
                            var lhs=StackOrigins(m,branch,1);var rhs=StackOrigins(m,branch,0);
                            if(lhs.Kind==2&&rhs.Kind==2&&lhs.Sites.Count==1&&rhs.Sites.Count==1)
                            {
                                var left=lhs.Sites.Single();var right=rhs.Sites.Single();
                                var lf=ExactPredicateField(left,m.Module);var rf=ExactPredicateField(right,m.Module);
                                var lv=IntLiteral(left);var rv=IntLiteral(right);
                                var field=lf!=null&&rv.HasValue?lf:rf!=null&&lv.HasValue?rf:null;
                                var literal=lf!=null&&rv.HasValue?rv:rf!=null&&lv.HasValue?lv:null;
                                if(field!=null&&literal.HasValue)
                                {
                                    admittedPredicatePairs++;selectorLiteralBuckets[ConstantBucket(literal)]++;
                                    selectorFieldKinds[PredicateFieldKind(field)]++;selectorFieldStaticKinds[field.IsStatic?0:1]++;
                                    if(predicateFields.Add(field))
                                    {
                                        if(providerEvidence!=null)throw new InvalidOperationException();
                                        providerEvidence=ExactProviderEvidence(field,literal.Value,ms,providerAssemblies);
                                        var report=PredicateFieldCensus(field,ms,literal.Value);
                                        predicateFieldReads+=report.Reads;predicateFieldWrites+=report.Writes;
                                        predicateFieldAddresses+=report.Addresses;predicateFieldUnresolved+=report.UnresolvedReferences;
                                        predicateEnumMembers+=report.EnumMembers;predicateEnumMatchingMembers+=report.EnumMatchingMembers;
                                        for(int i=0;i<13;i++)selectorFieldWriteOrigins[i]+=report.WriteOrigins[i];
                                        for(int i=0;i<3;i++)selectorFieldWriteMethods[i]+=report.WriteMethods[i];
                                        for(int i=0;i<11;i++)selectorFieldWriteRootKinds[i]+=report.WriteRootKinds[i];
                                    }
                                }
                            }
                        }
                        int slots=selector.Kind==1?1:2;
                        for(int slot=0;slot<slots;slot++)
                        {
                            var predicate=StackOrigins(m,branch,slot);
                            selectorPredicateQueryKinds[predicate.Kind]++;
                            if(predicate.Kind!=2){selectorPredicateOrigins[0]++;continue;}
                            foreach(var root in predicate.Sites)selectorPredicateOrigins[PredicateOrigin(root)]++;
                        }
                    }
                }
                var submesh=DrawIntegerOrigins(m,site,shape.Submesh<0?-1:draw.Parameters.Count-1-shape.Submesh);
                for(int i=0;i<13;i++){positiveDrawPassOrigins[i]+=pass[i];positiveDrawSubmeshOrigins[i]+=submesh[i];}
                for(int i=0;i<5;i++)positiveDrawMaterialOrigins[i]+=origins[i];
            }
        }
        foreach(var m in candidateMethods)
        foreach(var site in m.Body.Instructions)
        {
            if(!Call(site)||site.Operand is not MethodReference call||call.Parameters.Count>32||
               call.CallingConvention==MethodCallingConvention.VarArg)continue;
            if(call.HasThis&&U(call.DeclaringType,"Material"))Observe(m,site,-1,call.Parameters.Count);
            for(int p=0;p<call.Parameters.Count;p++)
            {
                var type=call.Parameters[p].ParameterType;
                if(U(type,"Material")||U(type,"Object"))Observe(m,site,p,call.Parameters.Count-1-p);
            }
        }
        if(selectorLiteralBuckets.Sum()!=admittedPredicatePairs||selectorFieldKinds.Sum()!=admittedPredicatePairs||
           selectorFieldStaticKinds.Sum()!=admittedPredicatePairs||selectorFieldWriteMethods.Sum()!=predicateFieldWrites||
           predicateFields.Count>admittedPredicatePairs||predicateEnumMatchingMembers>predicateEnumMembers||
           secondFindCallClasses.Sum()!=uncoveredFindConsumers[6])throw new InvalidOperationException();
        if(selectorKinds.Sum()!=passSelectorCount||selectorRelations.Sum()!=passSelectorCount||
           selectorTaken.Sum()!=passSelectorCount||selectorFall.Sum()!=passSelectorCount||
           selectorPredicateQueryKinds.Sum()!=selectorKinds[1]+2*selectorKinds[2]||
           passSelectorCountBranchOverlap>passSelectorCount||passSelectorStopBranchOverlap>passSelectorCount)
            throw new InvalidOperationException();
        if(positiveDrawShapes.Sum()!=positiveDrawSlots||positiveDrawSlots!=typedConsumerOrigins[12]||
           uncoveredFindConsumers.Sum()!=uncoveredFindSites||
           uncoveredFindSites+coveredFindLiterals.Intersect(exactFindLiteralSites).Count()!=exactFind)
            throw new InvalidOperationException();
        if(ctorClasses.Sum()!=ctorSites.Count||ctorTerminalKinds[3]!=ctorStopKinds.Sum()||
           typedConsumerClasses.Sum()!=typedConsumerSlots||typedConsumerOrigins.Sum()!=typedConsumerSlots)
            throw new InvalidOperationException();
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
        // Only direct same-module Object parameter load sites. The existing
        // conservative suffix tracer stops at casts, addresses, branches and unknown operations.
        // No call-site heap identity, mutation, complete CFG or drawing claim.
        int objectLoads=0,objectArguments=0,objectReceivers=0,objectEscapes=0;
        var objectStops=new int[6];var objectHopClasses=new int[11];
        if(objectTargets.Count>64)throw new InvalidOperationException();
        foreach(var edge in objectTargets)
        {
            var method=edge.Method;var il=method.Body.Instructions;var en=entries[method];
            for(int i=0;i<il.Count;i++)
            {
                if(ArgumentIndex(method,il[i])!=edge.Parameter)continue;
                objectLoads++;
                if(objectLoads>1024)throw new InvalidOperationException();
                var r=Trace(method,en,i);
                objectStops[Array.IndexOf(stops,r.Stop)]++;
                objectArguments+=r.ArgumentCalls;objectReceivers+=r.ReceiverCalls;objectEscapes+=r.UnsupportedEscapes;
                foreach(var call in r.ArgEdges)objectHopClasses[ObjectCallClass(call.Site,call.Marked,method.Module,out _)]++;
            }
        }
        if(objectCallClasses.Sum()!=readArguments||objectTargets.Count>objectCallClasses[0]||
           objectStops.Sum()!=objectLoads||objectHopClasses.Sum()!=objectArguments)throw new InvalidOperationException();
        if(readArgClasses.Sum()!=readArguments||extraWriteClasses.Sum()!=fieldWrites-seedStoreSites.Count||
           oneHopStops.Sum()!=oneHopLoads||oneHopPasses.Sum()!=oneHopBlit+oneHopSetPass||oneHopArgClasses.Sum()!=oneHopArguments)
            throw new InvalidOperationException();
        if(seedStops.Sum()!=seeds||readStops.Sum()!=fieldReads+returnCalls||seedPasses.Sum()!=seedBlit+seedSetPass||
           readPasses.Sum()!=readBlit+readSetPass||seedStores>fieldWrites)throw new InvalidOperationException();
        if(readDispatchShapes.Sum()!=readArguments||readParameterShapes.Sum()!=markedArgumentObservations||
           readGenericArgumentShapes.Sum()!=markedArgumentObservations||markedArgumentObservations<readArguments||
           readGenericArgumentShapes.Skip(1).Sum()!=readParameterShapes[3])throw new InvalidOperationException();
        var regionSizes=new int[3];var regionDraw=new int[6];var regionReturns=new int[3];var regionFields=new int[3];
        var relationCounts=new int[10];var drawByBranchKind=new int[18];
        var distinctBlits=new Dictionary<Instruction,MethodDefinition>();
        var blitShapes=new int[5];var blitPassKinds=new int[4];var blitPassLiterals=new int[12];
        var materialProducers=new int[7];var localKinds=new int[5];var localStoreKinds=new int[7];
        var fieldIdentityKinds=new int[4];var fieldStaticKinds=new int[2];
        var drawFields=new HashSet<FieldDefinition>();var fieldRefKinds=new int[3];
        int completeRegions=0;
        if(branchRegions.Count>64)throw new InvalidOperationException();
        foreach(var pair in branchRegions)
        {
            var region=BranchRegions(pair.Value.Method,pair.Key,returnMethods,fields);
            if(!region.Complete)continue;
            completeRegions++;
            int branchKind=countBranchSites.Contains(pair.Key)?(stopBranchSites.Contains(pair.Key)?2:0):1;
            if(branchKind!=1)relationCounts[BranchRelation(pair.Key)]++;
            for(int k=0;k<6;k++)drawByBranchKind[branchKind*6+k]+=region.Draw[k];
            var branch=pair.Key;var method=pair.Value.Method;
            var left=Reach(method,branch.Operand as Instruction);var right=Reach(method,branch.Next);
            if(left==null||right==null)throw new InvalidOperationException();
            foreach(var x in left.Union(right))if(DrawClass(x)==0)distinctBlits.TryAdd(x,method);
            for(int k=0;k<3;k++){regionSizes[k]+=region.Sizes[k];regionReturns[k]+=region.ReturnSeeds[k];regionFields[k]+=region.FieldSeeds[k];}
            for(int k=0;k<6;k++)regionDraw[k]+=region.Draw[k];
        }
        foreach(var pair in distinctBlits)
        {
            var shape=BlitShape(pair.Key);blitShapes[shape]++;
            var d=BlitArguments(pair.Value,entries[pair.Value],pair.Key,returnMethods,fields);
            blitPassKinds[d.PassKind]++;if(d.PassKind==1)blitPassLiterals[ConstantBucket(d.Literal)]++;
            materialProducers[d.MaterialKind]++;localKinds[d.LocalKind]++;
            var fieldRef=BlitField(pair.Value,entries[pair.Value],pair.Key);
            if(fieldRef==null){fieldIdentityKinds[0]++;fieldRefKinds[0]++;}
            else
            {
                var fieldIdentity=ExactMaterialField(fieldRef,pair.Value.Module);
                fieldRefKinds[fieldIdentity.Kind]++;
                if(fieldIdentity.Field==null)fieldIdentityKinds[1]++;
                else
                {
                    fieldIdentityKinds[fields.Contains(fieldIdentity.Field)?2:3]++;
                    drawFields.Add(fieldIdentity.Field);
                }
            }
            for(int k=0;k<7;k++)localStoreKinds[k]+=d.StoreKinds[k];
        }
        int fieldLoads=0,drawFieldWrites=0,fieldAddresses=0,unresolvedMaterialFieldRefs=0;
        var storeProducers=new int[10];var shaderProducers=new int[8];
        var writeMethodKinds=new int[3];var writeRefKinds=new int[3];
        var writeOriginKinds=new int[3];var writeOriginStops=new int[6];
        var writeOriginProducers=new int[13];var writeLocalKinds=new int[3];var writeLocalStoreOrigins=new int[13];
        var receiverOriginKinds=new int[4];var receiverOriginStops=new int[6];var receiverOriginProducers=new int[13];
        int distinctWriteOriginObservations=0,distinctReceiverOriginObservations=0;
        int shaderCtorQueries=0,shaderGraphQueries=0,shaderGraphFieldRefs=0,shaderGraphFieldWrites=0,shaderGraphFieldAddresses=0;
        var shaderRootKinds=new int[10];var shaderTerminalKinds=new int[4];var shaderGraphStops=new int[8];var shaderGraphEdges=new int[5];
        if(drawFields.Count>64)throw new InvalidOperationException();
        foreach(var field in drawFields)fieldStaticKinds[field.IsStatic?0:1]++;
        if(drawFields.Count>0)
        foreach(var method in ms)
        {
            var il=method.Body.Instructions;
            for(int i=0;i<il.Count;i++)
            {
                var x=il[i];
                if(x.OpCode.Code is not (Code.Ldfld or Code.Ldsfld or Code.Stfld or Code.Stsfld or Code.Ldflda or Code.Ldsflda)||
                   x.Operand is not FieldReference fr||!U(fr.FieldType,"Material"))continue;
                var identity=ExactMaterialField(fr,method.Module);
                if(identity.Field==null){unresolvedMaterialFieldRefs++;continue;}
                if(!drawFields.Contains(identity.Field))continue;
                bool staticOp=x.OpCode.Code is Code.Ldsfld or Code.Stsfld or Code.Ldsflda;
                if(staticOp!=identity.Field.IsStatic)throw new InvalidOperationException();
                if(x.OpCode.Code is Code.Ldfld or Code.Ldsfld){fieldLoads++;continue;}
                if(x.OpCode.Code is Code.Ldflda or Code.Ldsflda){fieldAddresses++;continue;}
                drawFieldWrites++;writeRefKinds[identity.Kind]++;
                writeMethodKinds[method.IsConstructor?(method.IsStatic?0:1):2]++;
                var p=FieldStoreProducer(method,entries[method],i,returnMethods,fields,shaders);
                storeProducers[p.Kind]++;
                if(p.Kind==1)shaderProducers[p.ShaderKind]++;
                var value=StackOrigins(method,x,0);writeOriginKinds[value.Kind]++;
                for(int k=0;k<6;k++)writeOriginStops[k]+=value.Stops[k];
                distinctWriteOriginObservations+=value.Sites.Count;
                foreach(var origin in value.Sites)
                {
                    writeOriginProducers[StackProducerKind(method,origin,returnMethods,fields)]++;
                    if(Ctor(origin)&&value.Kind==2)
                    {
                        var provenance=ShaderConstructorSources(method,origin,ms,shaders,name);
                        shaderCtorQueries++;shaderGraphQueries+=provenance.Queries;
                        shaderGraphFieldRefs+=provenance.FieldReferences;shaderGraphFieldWrites+=provenance.FieldWrites;
                        shaderGraphFieldAddresses+=provenance.FieldAddresses;
                        for(int k=0;k<10;k++)shaderRootKinds[k]+=provenance.RootKinds[k];
                        for(int k=0;k<4;k++)shaderTerminalKinds[k]+=provenance.Terminals[k];
                        for(int k=0;k<8;k++)shaderGraphStops[k]+=provenance.Stops[k];
                        for(int k=0;k<5;k++)shaderGraphEdges[k]+=provenance.Edges[k];
                    }
                    if(Local(origin,false) is int l)
                    {
                        var defs=ReachingStores(method,origin,l);writeLocalKinds[defs.Kind]++;
                        foreach(var store in defs.Stores)
                        {
                            var localOrigins=StackOrigins(method,store,0);
                            // Only count admitted all-reverse-path origins.
                            if(localOrigins.Kind!=2)continue;
                            foreach(var site in localOrigins.Sites)
                                writeLocalStoreOrigins[StackProducerKind(method,site,returnMethods,fields)]++;
                        }
                    }
                }
                if(identity.Field.IsStatic)receiverOriginKinds[3]++;
                else
                {
                    var recv=StackOrigins(method,x,1);receiverOriginKinds[recv.Kind]++;
                    for(int k=0;k<6;k++)receiverOriginStops[k]+=recv.Stops[k];
                    distinctReceiverOriginObservations+=recv.Sites.Count;
                    foreach(var site in recv.Sites)receiverOriginProducers[StackProducerKind(method,site,returnMethods,fields)]++;
                }
            }
        }
        if(shaderCtorQueries>writeOriginProducers[1]||shaderTerminalKinds[3]!=shaderGraphStops.Sum()||
           shaderGraphQueries>256*shaderCtorQueries)throw new InvalidOperationException();
        if(writeOriginKinds.Sum()!=drawFieldWrites||receiverOriginKinds.Sum()!=drawFieldWrites||
           writeOriginProducers.Sum()!=distinctWriteOriginObservations||receiverOriginProducers.Sum()!=distinctReceiverOriginObservations||
           writeLocalKinds.Sum()!=writeOriginProducers[5])throw new InvalidOperationException();
        if(fieldIdentityKinds.Sum()!=distinctBlits.Count||fieldRefKinds.Sum()!=distinctBlits.Count||
           fieldStaticKinds.Sum()!=drawFields.Count||storeProducers.Sum()!=drawFieldWrites||
           shaderProducers.Sum()!=storeProducers[1]||writeMethodKinds.Sum()!=drawFieldWrites||
           writeRefKinds.Sum()!=drawFieldWrites)throw new InvalidOperationException();
        if(drawByBranchKind.Sum()!=regionDraw.Sum()||blitShapes.Sum()!=distinctBlits.Count||
           blitPassKinds.Sum()!=distinctBlits.Count||materialProducers.Sum()!=distinctBlits.Count||
           localKinds.Sum()!=distinctBlits.Count||blitPassLiterals.Sum()!=blitPassKinds[1])throw new InvalidOperationException();
        if(countBranchKinds.Sum()!=receiverClasses[3]||countBranchConstants.Sum()!=countBranchKinds.Skip(1).Sum()||
           sameSeedCountBranch>countBranchKinds.Skip(1).Sum()||completeRegions>branchRegions.Count)throw new InvalidOperationException();
        if(receiverClasses.Sum()!=readReceiver||receiverSeedClasses.Sum()!=readReceiver||
           unsupportedClasses.Sum()!=readStops[4]||unsupportedSeedClasses.Sum()!=readStops[4])throw new InvalidOperationException();
        return new {status="PASS_DEPTH_TARGET_PREDICATE_AND_FIND_CONSUMER",exact_find_seed_sites=exactFind,distinct_shader_field_seeds=shaders.Count,
            admitted_predicate_field_literal_pairs=admittedPredicatePairs,predicate_literal_buckets=selectorLiteralBuckets,
            predicate_field_type_kinds=selectorFieldKinds,predicate_field_static_kinds=selectorFieldStaticKinds,
            distinct_exact_predicate_fields=predicateFields.Count,predicate_field_reads=predicateFieldReads,predicate_field_writes=predicateFieldWrites,
            predicate_field_address_sites=predicateFieldAddresses,predicate_field_unresolved_references=predicateFieldUnresolved,
            predicate_enum_members=predicateEnumMembers,predicate_enum_matching_members=predicateEnumMatchingMembers,
            predicate_field_write_origin_buckets=selectorFieldWriteOrigins,predicate_field_write_method_kinds=selectorFieldWriteMethods,
            predicate_field_write_root_kinds=selectorFieldWriteRootKinds,second_find_call_classes=secondFindCallClasses,
            second_find_exact_stack_slots=secondFindCallSlots,predicate_field_static_census_only=true,predicate_runtime_value_verified=false,
            structural_pass_selector_sites=passSelectorCount,pass_selector_kinds=selectorKinds,
            pass_selector_relation_classes=selectorRelations,pass_selector_taken_literal_buckets=selectorTaken,
            pass_selector_fallthrough_literal_buckets=selectorFall,
            pass_selector_count_branch_overlap=passSelectorCountBranchOverlap,pass_selector_stop_branch_overlap=passSelectorStopBranchOverlap,
            pass_selector_predicate_query_kinds=selectorPredicateQueryKinds,pass_selector_predicate_origin_kinds=selectorPredicateOrigins,
            pass_selector_structural_only=true,pass_selector_feasibility_verified=false,
            positive_named_draw_slots=positiveDrawSlots,positive_draw_signature_shapes=positiveDrawShapes,
            positive_draw_pass_origin_buckets=positiveDrawPassOrigins,positive_draw_submesh_origin_buckets=positiveDrawSubmeshOrigins,
            positive_draw_material_origin_kinds=positiveDrawMaterialOrigins,
            uncovered_adjacent_find_sites=uncoveredFindSites,uncovered_find_consumer_kinds=uncoveredFindConsumers,
            draw_signature_static_only=true,draw_pass_execution_verified=false,
            all_scoped_material_shader_constructors=ctorSites.Count,all_constructor_source_classes=ctorClasses,
            all_constructor_terminal_kinds=ctorTerminalKinds,all_constructor_stop_kinds=ctorStopKinds,
            distinct_target_name_literal_sites=coveredFindLiterals.Count,
            covered_original_adjacent_find_literal_sites=coveredFindLiterals.Intersect(exactFindLiteralSites).Count(),
            distinct_target_candidate_constructor_sites=matchingConstructors.Count,
            candidate_consumer_methods=candidateMethods.Count,typed_consumer_slots=typedConsumerSlots,
            typed_consumer_classes=typedConsumerClasses,typed_consumer_origin_classes=typedConsumerOrigins,
            typed_consumer_producer_kinds=typedConsumerProducerKinds,
            constructor_census_static_only=true,typed_consumer_runtime_identity_verified=false,
            draw_shader_constructor_queries=shaderCtorQueries,draw_shader_graph_queries=shaderGraphQueries,
            draw_shader_root_kinds=shaderRootKinds,draw_shader_terminal_kinds=shaderTerminalKinds,
            draw_shader_graph_stops=shaderGraphStops,draw_shader_graph_edges=shaderGraphEdges,
            draw_shader_graph_field_references=shaderGraphFieldRefs,draw_shader_graph_field_writes=shaderGraphFieldWrites,
            draw_shader_graph_field_addresses=shaderGraphFieldAddresses,
            shader_source_graph_static_only=true,shader_runtime_identity_verified=false,
            draw_write_stack_origin_kinds=writeOriginKinds,draw_write_stack_stop_kinds=writeOriginStops,
            draw_write_stack_origin_observations=distinctWriteOriginObservations,draw_write_stack_producer_kinds=writeOriginProducers,
            draw_write_local_definition_kinds=writeLocalKinds,draw_write_local_store_origin_producers=writeLocalStoreOrigins,
            draw_write_receiver_origin_kinds=receiverOriginKinds,draw_write_receiver_stop_kinds=receiverOriginStops,
            draw_write_receiver_origin_observations=distinctReceiverOriginObservations,draw_write_receiver_producer_kinds=receiverOriginProducers,
            reverse_stack_structural_only=true,reverse_stack_complete_clr_verification=false,
            blit_field_identity_kinds=fieldIdentityKinds,blit_field_reference_kinds=fieldRefKinds,
            distinct_exact_draw_fields=drawFields.Count,draw_field_static_kinds=fieldStaticKinds,
            exact_draw_field_load_sites=fieldLoads,exact_draw_field_write_sites=drawFieldWrites,
            exact_draw_field_address_sites=fieldAddresses,unresolved_material_field_reference_sites=unresolvedMaterialFieldRefs,
            draw_field_write_producer_kinds=storeProducers,draw_field_constructor_shader_kinds=shaderProducers,
            draw_field_write_method_kinds=writeMethodKinds,draw_field_write_reference_kinds=writeRefKinds,
            field_write_census_only=true,draw_field_reaching_write_verified=false,
            count_branch_relation_classes=relationCounts,branch_kind_draw_call_counts=drawByBranchKind,
            distinct_region_blit_sites=distinctBlits.Count,blit_signature_shapes=blitShapes,blit_pass_argument_kinds=blitPassKinds,
            blit_pass_literal_buckets=blitPassLiterals,blit_material_producer_kinds=materialProducers,
            blit_material_local_kinds=localKinds,blit_material_reaching_store_producer_kinds=localStoreKinds,
            structural_local_definitions_only=true,draw_argument_heap_identity_verified=false,
            count_branch_kinds=countBranchKinds,count_branch_constant_buckets=countBranchConstants,
            distinct_count_branch_sites=countBranchSites.Count,distinct_stop_branch_sites=stopBranchSites.Count,
            same_seed_count_and_stop_branch_observations=sameSeedCountBranch,
            overlapping_count_and_stop_branch_sites=countBranchSites.Intersect(stopBranchSites).Count(),
            distinct_region_branches=branchRegions.Count,complete_structural_regions=completeRegions,
            branch_region_instruction_counts=regionSizes,branch_region_draw_call_counts=regionDraw,
            branch_region_candidate_return_calls=regionReturns,branch_region_candidate_field_reads=regionFields,
            structural_reachability_only=true,branch_feasibility_verified=false,branch_material_identity_verified=false,
            read_receiver_signature_classes=receiverClasses,read_receiver_seed_classes=receiverSeedClasses,
            read_unsupported_opcode_classes=unsupportedClasses,read_unsupported_seed_classes=unsupportedSeedClasses,
            unsupported_propagation_extended=false,
            object_call_classes=objectCallClasses,object_direct_parameter_targets=objectTargets.Count,
            object_parameter_load_sites=objectLoads,object_parameter_stop_buckets=objectStops,
            object_parameter_argument_calls=objectArguments,object_parameter_receiver_calls=objectReceivers,
            object_parameter_unsupported_escapes=objectEscapes,object_parameter_call_classes=objectHopClasses,
            object_parameter_static_suffix_only=true,object_lifetime_verified=false,
            read_argument_dispatch_shapes=readDispatchShapes,read_marked_argument_observations=markedArgumentObservations,
            read_declared_parameter_shapes=readParameterShapes,read_method_generic_argument_shapes=readGenericArgumentShapes,
            generic_substitution_is_candidate_only=true,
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
        Check(ParameterShape(mat)==0&&ParameterShape(T("Object"))==1&&ParameterShape(m.TypeSystem.Object)==2);
        Check(ParameterShape(new ArrayType(mat))==5&&ParameterShape(T("Shader"))==6&&ParameterShape(m.TypeSystem.Int32)==7);
        var generic=F("Generic",t,m.TypeSystem.Void,false);
        var gp=new GenericParameter("SyntheticT",generic);generic.GenericParameters.Add(gp);generic.Parameters.Add(new ParameterDefinition(gp));
        var spec=new GenericInstanceMethod(generic);spec.GenericArguments.Add(mat);
        Check(ParameterShape(gp)==3&&GenericArgumentShape(spec,gp)==2&&GenericArgumentShape(generic,gp)==1);
        var typeGp=new GenericParameter("SyntheticU",t);t.GenericParameters.Add(typeGp);
        Check(ParameterShape(typeGp)==4&&GenericArgumentShape(spec,typeGp)==0);
        Check(DispatchShape(Instruction.Create(OpCodes.Call,spec))==0&&DispatchShape(Instruction.Create(OpCodes.Callvirt,spec))==1);
        Check(DispatchShape(Instruction.Create(OpCodes.Call,draw))==2&&DispatchShape(Instruction.Create(OpCodes.Call,blit))==4&&DispatchShape(Instruction.Create(OpCodes.Newobj,ctor))==6);
        var obj=T("Object");
        var eq=F("op_Equality",obj,m.TypeSystem.Boolean,false,obj,obj);
        var neq=F("op_Inequality",obj,m.TypeSystem.Boolean,false,obj,obj);
        var imp=F("op_Implicit",obj,m.TypeSystem.Boolean,false,obj);
        var destroy=F("Destroy",obj,m.TypeSystem.Void,false,obj);
        var destroyTime=F("Destroy",obj,m.TypeSystem.Void,false,obj,m.TypeSystem.Single);
        var immediate=F("DestroyImmediate",obj,m.TypeSystem.Void,false,obj,m.TypeSystem.Boolean);
        var persist=F("DontDestroyOnLoad",obj,m.TypeSystem.Void,false,obj);
        var instantiate=F("Instantiate",obj,obj,false,obj);
        int K(MethodReference method,params int[] marked)=>ObjectCallClass(Instruction.Create(OpCodes.Call,method),marked,m,out _);
        Check(K(eq,0)==1&&K(eq,1)==1&&K(neq,0)==2&&K(imp,0)==3);
        Check(K(destroy,0)==4&&K(destroyTime,0)==4&&K(immediate,0)==5&&K(persist,0)==6&&K(instantiate,0)==7);
        Check(K(eq,0,1)==10&&K(eq,2)==10&&K(blit,2)==10);
        Check(K(F("op_Equality",obj,m.TypeSystem.Int32,false,obj,obj),0)==8);
        Check(K(F("op_Equality",T("Shader"),m.TypeSystem.Boolean,false,obj,obj),0)==9);
        var ot=new TypeDefinition("Synthetic","ObjectConsumer",TypeAttributes.Public|TypeAttributes.Class,m.TypeSystem.Object);m.Types.Add(ot);
        var ownObject=new MethodDefinition("Consume",MethodAttributes.Static|MethodAttributes.Public,m.TypeSystem.Void);
        ownObject.Parameters.Add(new ParameterDefinition(obj));ot.Methods.Add(ownObject);
        var ol=ownObject.Body.GetILProcessor();ol.Emit(OpCodes.Ldarg_0);ol.Emit(OpCodes.Call,imp);ol.Emit(OpCodes.Pop);ol.Emit(OpCodes.Ret);
        Check(ObjectCallClass(Instruction.Create(OpCodes.Call,ownObject),new[]{0},m,out var selected)==0&&selected==ownObject);
        var traced=Trace(ownObject,Entrances(ownObject),0);
        Check(ArgumentIndex(ownObject,ownObject.Body.Instructions[0])==0&&traced.ArgumentCalls==1&&
              ObjectCallClass(traced.ArgEdges[0].Site,traced.ArgEdges[0].Marked,m,out _)==3);
        var passCount=F("get_passCount",mat,m.TypeSystem.Int32,true);
        var getShader=F("get_shader",mat,shader,true);
        var badShader=F("get_shader",mat,obj,true);
        var setShader=F("set_shader",mat,m.TypeSystem.Void,true,shader);
        var setPass=F("SetPass",mat,m.TypeSystem.Boolean,true,m.TypeSystem.Int32);
        int R(MethodReference method)=>ReceiverClass(Instruction.Create(OpCodes.Callvirt,method));
        Check(R(passCount)==3&&R(getShader)==1&&R(setShader)==2&&R(badShader)==6&&R(setPass)==0);
        Check(R(F("get_renderQueue",mat,m.TypeSystem.Int32,true))==4&&R(F("set_renderQueue",mat,m.TypeSystem.Void,true,m.TypeSystem.Int32))==4);
        Check(R(F("HasProperty",mat,m.TypeSystem.Boolean,true,m.TypeSystem.String))==5&&R(F("HasProperty",mat,m.TypeSystem.Void,true,m.TypeSystem.String))==6);
        Check(R(F("get_name",obj,m.TypeSystem.String,true))==7&&R(F("Other",t,m.TypeSystem.Void,true))==8);
        var dest=Instruction.Create(OpCodes.Nop);
        Check(UnsupportedClass(Instruction.Create(OpCodes.Brtrue,dest))==0&&UnsupportedClass(Instruction.Create(OpCodes.Br,dest))==1&&UnsupportedClass(Instruction.Create(OpCodes.Castclass,mat))==2);
        Check(UnsupportedClass(Instruction.Create(OpCodes.Ceq))==9&&UnsupportedClass(Instruction.Create(OpCodes.Ldsflda,mf))==3&&UnsupportedClass(Instruction.Create(OpCodes.Stsfld,mf))==4);
        var stopMethod=Method("Stop",m.TypeSystem.Void);var sl=stopMethod.Body.GetILProcessor();
        sl.Emit(OpCodes.Ldsfld,mf);sl.Emit(OpCodes.Castclass,mat);sl.Emit(OpCodes.Pop);sl.Emit(OpCodes.Ret);
        var stopped=Trace(stopMethod,Entrances(stopMethod),0);
        Check(stopped.Stop=="unsupported"&&stopped.UnsupportedSite==stopMethod.Body.Instructions[1]&&stopped.ReceiverSites.Count==0);
        var cb=Method("CountBranch",m.TypeSystem.Void);var cbi=cb.Body.GetILProcessor();
        var branchRet=Instruction.Create(OpCodes.Ret);
        var readCount=Instruction.Create(OpCodes.Callvirt,passCount);
        var comparisonBranch=Instruction.Create(OpCodes.Blt,branchRet);
        cbi.Emit(OpCodes.Ldsfld,mf);cbi.Append(readCount);cbi.Emit(OpCodes.Ldc_I4_2);cbi.Append(comparisonBranch);
        cbi.Emit(OpCodes.Ldnull);cbi.Emit(OpCodes.Ldnull);cbi.Emit(OpCodes.Ldsfld,mf);cbi.Emit(OpCodes.Ldc_I4_1);cbi.Emit(OpCodes.Call,blit);cbi.Append(branchRet);
        var edge=CountBranch(cb,Entrances(cb),readCount);
        Check(edge.Kind==2&&edge.Branch==comparisonBranch&&edge.Constant==2);
        var regions=BranchRegions(cb,comparisonBranch,new HashSet<MethodDefinition>(),new HashSet<FieldDefinition>{mf});
        Check(regions.Complete&&regions.Sizes.SequenceEqual(new[]{0,5,1})&&regions.Draw.SequenceEqual(new[]{0,0,1,0,0,0})&&regions.FieldSeeds.SequenceEqual(new[]{0,1,0}));
        // Reverse branch orientation must swap exclusive regions.
        var firstFall=cb.Body.Instructions[4];comparisonBranch.Operand=firstFall;
        regions=BranchRegions(cb,comparisonBranch,new HashSet<MethodDefinition>(),new HashSet<FieldDefinition>{mf});
        Check(regions.Complete&&regions.Sizes[0]==0&&regions.Sizes[1]==0&&regions.Draw[4]==1);
        comparisonBranch.Operand=branchRet;
        cbi.InsertBefore(comparisonBranch,Instruction.Create(OpCodes.Nop));
        Check(CountBranch(cb,Entrances(cb),readCount).Kind==2);
        var alt=Instruction.Create(OpCodes.Br,cb.Body.Instructions[2]);cbi.InsertBefore(cb.Body.Instructions[0],alt);
        Check(CountBranch(cb,Entrances(cb),readCount).Kind==0);
        Check(ConstantBucket(null)==11&&ConstantBucket(-1)==0&&ConstantBucket(8)==9&&ConstantBucket(9)==10);
        var bm=Method("BlitProducer",m.TypeSystem.Void);bm.Body.Variables.Add(new VariableDefinition(mat));
        var bi=bm.Body.GetILProcessor();
        bi.Emit(OpCodes.Ldsfld,mf);bi.Emit(OpCodes.Stloc_0);
        bi.Emit(OpCodes.Ldnull);bi.Emit(OpCodes.Ldnull);bi.Emit(OpCodes.Ldloc_0);bi.Emit(OpCodes.Ldc_I4_3);bi.Emit(OpCodes.Call,blit);bi.Emit(OpCodes.Ret);
        var drawSite=bm.Body.Instructions[6];var fieldSet=new HashSet<FieldDefinition>{mf};var retSet=new HashSet<MethodDefinition>();
        var bp=BlitArguments(bm,Entrances(bm),drawSite,retSet,fieldSet);
        Check(bp.PassKind==1&&bp.Literal==3&&bp.MaterialKind==4&&bp.LocalKind==3&&bp.StoreKinds[1]==1);
        var nullStore=Instruction.Create(OpCodes.Ldnull);bi.InsertBefore(bm.Body.Instructions[2],nullStore);
        bi.InsertAfter(nullStore,Instruction.Create(OpCodes.Stloc_0));
        bp=BlitArguments(bm,Entrances(bm),drawSite,retSet,fieldSet);
        Check(bp.LocalKind==4&&bp.StoreKinds[3]==1&&bp.StoreKinds[1]==0);
        var branchToNull=Instruction.Create(OpCodes.Brtrue,nullStore);
        var entryConstant=Instruction.Create(OpCodes.Ldc_I4_0);bi.InsertBefore(bm.Body.Instructions[0],entryConstant);bi.InsertAfter(entryConstant,branchToNull);
        bp=BlitArguments(bm,Entrances(bm),drawSite,retSet,fieldSet);
        Check(bp.LocalKind==4);
        var addr=Instruction.Create(OpCodes.Ldloca,bm.Body.Variables[0]);bi.InsertBefore(bm.Body.Instructions[0],addr);bi.InsertAfter(addr,Instruction.Create(OpCodes.Pop));
        bp=BlitArguments(bm,Entrances(bm),drawSite,retSet,fieldSet);Check(bp.LocalKind==1);
        var direct=Method("DirectBlit",m.TypeSystem.Void);var di=direct.Body.GetILProcessor();
        di.Emit(OpCodes.Ldnull);di.Emit(OpCodes.Ldnull);di.Emit(OpCodes.Ldsfld,mf);di.Emit(OpCodes.Ldc_I4_1);di.Emit(OpCodes.Call,blit);di.Emit(OpCodes.Ret);
        bp=BlitArguments(direct,Entrances(direct),direct.Body.Instructions[4],retSet,fieldSet);
        Check(bp.MaterialKind==1&&bp.PassKind==1&&bp.Literal==1&&bp.LocalKind==0);
        di.InsertBefore(direct.Body.Instructions[0],Instruction.Create(OpCodes.Br,direct.Body.Instructions[3]));
        bp=BlitArguments(direct,Entrances(direct),direct.Body.Instructions[5],retSet,fieldSet);
        Check(bp.MaterialKind==0&&bp.PassKind==1);
        Check(BranchRelation(Instruction.Create(OpCodes.Blt,branchRet))==2&&BranchRelation(Instruction.Create(OpCodes.Bge_Un,branchRet))==6);
        Check(BlitShape(Instruction.Create(OpCodes.Call,blit))==1);
        var directFieldIdentity=ExactMaterialField(mf,m);
        Check(directFieldIdentity.Kind==1&&directFieldIdentity.Field==mf);
        var plainOwner=new TypeDefinition("Synthetic","PlainFieldOwner",TypeAttributes.Public|TypeAttributes.Class,m.TypeSystem.Object);m.Types.Add(plainOwner);
        var plainField=new FieldDefinition("PlainMaterial",FieldAttributes.Static|FieldAttributes.Public,mat);plainOwner.Fields.Add(plainField);
        var syntheticReference=new FieldReference(plainField.Name,plainField.FieldType,plainOwner);
        Check(ExactMaterialField(syntheticReference,m).Kind==2&&ExactMaterialField(syntheticReference,m).Field==plainField);
        var missingField=new FieldReference("MissingSynthetic",plainField.FieldType,plainOwner);
        Check(ExactMaterialField(missingField,m).Kind==0);
        var externalOwner=new TypeReference(mf.DeclaringType.Namespace,mf.DeclaringType.Name,m,scope);
        Check(ExactMaterialField(new FieldReference(mf.Name,mf.FieldType,externalOwner),m).Kind==0);
        Check(BlitField(direct,Entrances(direct),direct.Body.Instructions[5])==null);
        var fldMethod=Method("FieldProducer",m.TypeSystem.Void);var fl=fldMethod.Body.GetILProcessor();
        fl.Emit(OpCodes.Ldnull);fl.Emit(OpCodes.Stsfld,mf);fl.Emit(OpCodes.Ret);
        Check(FieldStoreProducer(fldMethod,Entrances(fldMethod),1,retSet,fieldSet,new HashSet<FieldDefinition>()).Kind==4);
        var fieldDraw=Method("FieldDraw",m.TypeSystem.Void);var fdi=fieldDraw.Body.GetILProcessor();
        fdi.Emit(OpCodes.Ldnull);fdi.Emit(OpCodes.Ldnull);fdi.Emit(OpCodes.Ldsfld,mf);fdi.Emit(OpCodes.Ldc_I4_0);fdi.Emit(OpCodes.Call,blit);fdi.Emit(OpCodes.Ret);
        Check(BlitField(fieldDraw,Entrances(fieldDraw),fieldDraw.Body.Instructions[4])==mf);
        var stackMethod=Method("StackOrigin",m.TypeSystem.Void);var sti=stackMethod.Body.GetILProcessor();
        sti.Emit(OpCodes.Ldsfld,mf);sti.Emit(OpCodes.Dup);sti.Emit(OpCodes.Pop);sti.Emit(OpCodes.Stsfld,mf);sti.Emit(OpCodes.Ret);
        var stackStore=stackMethod.Body.Instructions[3];
        var so=StackOrigins(stackMethod,stackStore,0);
        Check(so.Kind==2&&so.Sites.SetEquals(new[]{stackMethod.Body.Instructions[0]}));
        Check(StackEffect(stackMethod,stackMethod.Body.Instructions[1])==(1,2));
        var joinMethod=Method("StackJoin",m.TypeSystem.Void);var ji=joinMethod.Body.GetILProcessor();
        var nullProducer=Instruction.Create(OpCodes.Ldnull);var joinStore=Instruction.Create(OpCodes.Stsfld,mf);
        ji.Emit(OpCodes.Ldc_I4_0);ji.Emit(OpCodes.Brtrue,nullProducer);ji.Emit(OpCodes.Ldsfld,mf);ji.Emit(OpCodes.Br,joinStore);
        ji.Append(nullProducer);ji.Append(joinStore);ji.Emit(OpCodes.Ret);
        so=StackOrigins(joinMethod,joinStore,0);
        Check(so.Kind==2&&so.Sites.Count==2&&so.Sites.Contains(nullProducer));
        Check(so.Sites.Select(x=>StackProducerKind(joinMethod,x,retSet,fieldSet)).OrderBy(x=>x).SequenceEqual(new[]{2,4}));
        var entryMethod=Method("StackEntry",m.TypeSystem.Void);var ei=entryMethod.Body.GetILProcessor();
        ei.Emit(OpCodes.Stsfld,mf);ei.Emit(OpCodes.Ret);
        Check(StackOrigins(entryMethod,entryMethod.Body.Instructions[0],0).Kind==1);
        Check(StackEffect(stackMethod,Instruction.Create(OpCodes.Call,blit))==(4,0));
        var receiverMethod=Method("StackReceiver",m.TypeSystem.Void);var ri=receiverMethod.Body.GetILProcessor();
        var instanceField=new FieldDefinition("SyntheticInstance",FieldAttributes.Public,mat);plainOwner.Fields.Add(instanceField);
        ri.Emit(OpCodes.Ldnull);ri.Emit(OpCodes.Ldsfld,mf);ri.Emit(OpCodes.Stfld,instanceField);ri.Emit(OpCodes.Ret);
        Check(StackOrigins(receiverMethod,receiverMethod.Body.Instructions[2],1).Sites.SetEquals(new[]{receiverMethod.Body.Instructions[0]}));
        var originMethod=Method("ShaderOriginSynthetic",m.TypeSystem.Void);var osi=originMethod.Body.GetILProcessor();
        var sourceCtor=Instruction.Create(OpCodes.Newobj,ctor);
        osi.Emit(OpCodes.Ldstr,"SYNTH");osi.Emit(OpCodes.Call,find);osi.Append(sourceCtor);osi.Emit(OpCodes.Pop);osi.Emit(OpCodes.Ret);
        var sg=ShaderConstructorSources(originMethod,sourceCtor,new[]{originMethod},new HashSet<FieldDefinition>{f},"SYNTH");
        Check(sg.RootKinds[1]==1&&sg.Terminals.SequenceEqual(new[]{1,0,0,0})&&sg.Edges[0]==1);
        originMethod.Body.Instructions[0].Operand="OTHER";
        sg=ShaderConstructorSources(originMethod,sourceCtor,new[]{originMethod},new HashSet<FieldDefinition>{f},"SYNTH");
        Check(sg.Terminals.SequenceEqual(new[]{0,1,0,0}));
        var sourceFieldMethod=Method("ShaderFieldSynthetic",m.TypeSystem.Void);var sfi=sourceFieldMethod.Body.GetILProcessor();
        var sourceFieldCtor=Instruction.Create(OpCodes.Newobj,ctor);
        sfi.Emit(OpCodes.Ldsfld,f);sfi.Append(sourceFieldCtor);sfi.Emit(OpCodes.Pop);sfi.Emit(OpCodes.Ret);
        sg=ShaderConstructorSources(sourceFieldMethod,sourceFieldCtor,new[]{init,sourceFieldMethod},new HashSet<FieldDefinition>{f},"SYNTH");
        Check(sg.RootKinds[2]==1&&sg.Terminals[0]==1&&sg.FieldWrites==1&&sg.Edges[2]==1);
        sg=ShaderConstructorSources(sourceFieldMethod,sourceFieldCtor,new[]{sourceFieldMethod},new HashSet<FieldDefinition>{f},"SYNTH");
        Check(sg.Stops[2]==1&&sg.Terminals[3]==1);
        var getSyntheticShader=new MethodDefinition("GetSyntheticShader",MethodAttributes.Static|MethodAttributes.Public,shader);plainOwner.Methods.Add(getSyntheticShader);var gsi=getSyntheticShader.Body.GetILProcessor();
        gsi.Emit(OpCodes.Ldstr,"SYNTH");gsi.Emit(OpCodes.Call,find);gsi.Emit(OpCodes.Ret);
        var sourceGetterMethod=Method("ShaderGetterSynthetic",m.TypeSystem.Void);var sgi=sourceGetterMethod.Body.GetILProcessor();
        var sourceGetterCtor=Instruction.Create(OpCodes.Newobj,ctor);
        sgi.Emit(OpCodes.Call,getSyntheticShader);sgi.Append(sourceGetterCtor);sgi.Emit(OpCodes.Pop);sgi.Emit(OpCodes.Ret);
        sg=ShaderConstructorSources(sourceGetterMethod,sourceGetterCtor,new[]{sourceGetterMethod,getSyntheticShader},new HashSet<FieldDefinition>{f},"SYNTH");
        Check(sg.RootKinds[6]==1&&sg.Terminals[0]==1&&sg.Edges[3]==1);
        originMethod.Body.Instructions[0].Operand="SYNTH";
        originMethod.Body.Variables.Add(new VariableDefinition(m.TypeSystem.String));
        var sourceFind=originMethod.Body.Instructions[1];
        osi.InsertBefore(sourceFind,Instruction.Create(OpCodes.Stloc_0));osi.InsertBefore(sourceFind,Instruction.Create(OpCodes.Ldloc_0));
        sg=ShaderConstructorSources(originMethod,sourceCtor,new[]{originMethod},new HashSet<FieldDefinition>{f},"SYNTH");
        Check(sg.Terminals[0]==1&&sg.Edges[1]==1);
        var addressMethod=Method("ShaderAddressSynthetic",m.TypeSystem.Void);var asi=addressMethod.Body.GetILProcessor();
        asi.Emit(OpCodes.Ldsflda,f);asi.Emit(OpCodes.Pop);asi.Emit(OpCodes.Ret);
        sg=ShaderConstructorSources(sourceFieldMethod,sourceFieldCtor,new[]{init,sourceFieldMethod,addressMethod},new HashSet<FieldDefinition>{f},"SYNTH");
        Check(sg.Stops[2]==1&&sg.FieldAddresses==1&&sg.Terminals[0]==0);
        var sourceArgMethod=Method("ShaderArgSynthetic",m.TypeSystem.Void);sourceArgMethod.Parameters.Add(new ParameterDefinition(shader));
        var sai=sourceArgMethod.Body.GetILProcessor();var sourceArgCtor=Instruction.Create(OpCodes.Newobj,ctor);
        sai.Emit(OpCodes.Ldarg_0);sai.Append(sourceArgCtor);sai.Emit(OpCodes.Pop);sai.Emit(OpCodes.Ret);
        sg=ShaderConstructorSources(sourceArgMethod,sourceArgCtor,new[]{sourceArgMethod},new HashSet<FieldDefinition>{f},"SYNTH");
        Check(sg.RootKinds[5]==1&&sg.Stops[4]==1&&sg.Terminals[3]==1);
        Check(ConstructorClass(new ShaderOriginReport{Terminals=new[]{1,0,0,0}})==0&&
              ConstructorClass(new ShaderOriginReport{Terminals=new[]{1,1,0,0}})==1);
        Check(ConstructorClass(new ShaderOriginReport{Terminals=new[]{0,1,0,0}})==2&&
              ConstructorClass(new ShaderOriginReport{Terminals=new[]{0,0,1,0}})==3&&
              ConstructorClass(new ShaderOriginReport{Terminals=new[]{0,0,0,1}})==4);
        Check(MaterialConsumerClass(Instruction.Create(OpCodes.Call,blit),2)==2);
        var cmd=new TypeReference("UnityEngine.Rendering","CommandBuffer",m,scope);
        var drawMeshCall=F("DrawMesh",cmd,m.TypeSystem.Void,true,T("Mesh"),mat);
        Check(MaterialConsumerClass(Instruction.Create(OpCodes.Callvirt,drawMeshCall),1)==3);
        var candidateDraw=Method("CandidateDrawSynthetic",m.TypeSystem.Void);var cdi=candidateDraw.Body.GetILProcessor();
        candidateDraw.Body.Variables.Add(new VariableDefinition(mat));
        cdi.Emit(OpCodes.Ldsfld,mf);cdi.Emit(OpCodes.Stloc_0);cdi.Emit(OpCodes.Ldnull);cdi.Emit(OpCodes.Ldnull);
        cdi.Emit(OpCodes.Ldloc_0);cdi.Emit(OpCodes.Ldc_I4_0);cdi.Emit(OpCodes.Call,blit);cdi.Emit(OpCodes.Ret);
        var candidateOrigin=CandidateMaterialOrigins(candidateDraw,candidateDraw.Body.Instructions[6],1,fieldSet,retSet,new HashSet<Instruction>());
        Check(candidateOrigin[0]==1&&CandidateOriginClass(candidateOrigin)==0);
        candidateOrigin=CandidateMaterialOrigins(candidateDraw,candidateDraw.Body.Instructions[6],1,new HashSet<FieldDefinition>(),retSet,new HashSet<Instruction>());
        Check(candidateOrigin[3]==1&&CandidateOriginClass(candidateOrigin)==2);
        Check(CandidateOriginClass(new[]{0,1,0,1,0})==1&&CandidateOriginClass(new[]{0,0,0,0,1})==3);
        var exactMesh=F("DrawMesh",cmd,m.TypeSystem.Void,true,T("Mesh"),T("Matrix4x4"),mat,m.TypeSystem.Int32,m.TypeSystem.Int32);
        Check(ExactDrawShape(Instruction.Create(OpCodes.Callvirt,exactMesh),2)==(1,4,3));
        Check(ExactDrawShape(Instruction.Create(OpCodes.Callvirt,drawMeshCall),1)==(0,-1,-1));
        var exactRenderer=F("DrawRenderer",cmd,m.TypeSystem.Void,true,T("Renderer"),mat,m.TypeSystem.Int32,m.TypeSystem.Int32);
        Check(ExactDrawShape(Instruction.Create(OpCodes.Callvirt,exactRenderer),1)==(2,3,2));
        var exactProc=F("DrawProcedural",cmd,m.TypeSystem.Void,true,T("Matrix4x4"),mat,m.TypeSystem.Int32,T("MeshTopology"),m.TypeSystem.Int32,m.TypeSystem.Int32);
        Check(ExactDrawShape(Instruction.Create(OpCodes.Callvirt,exactProc),1)==(3,2,-1));
        Check(DrawIntegerOrigins(candidateDraw,candidateDraw.Body.Instructions[6],0)[1]==1);
        Check(DrawIntegerOrigins(candidateDraw,candidateDraw.Body.Instructions[6],-1)[12]==1);
        Check(UncoveredFindConsumer(init,Entrances(init),1)==2);
        var selectorMethod=Method("PassSelectorSynthetic",m.TypeSystem.Void);var sei=selectorMethod.Body.GetILProcessor();
        var takenLiteral=Instruction.Create(OpCodes.Ldc_I4_2);var fallLiteral=Instruction.Create(OpCodes.Ldc_I4_5);
        var selectorPop=Instruction.Create(OpCodes.Pop);var selectorBranch=Instruction.Create(OpCodes.Brtrue,takenLiteral);
        sei.Emit(OpCodes.Ldc_I4_1);sei.Append(selectorBranch);sei.Append(fallLiteral);sei.Emit(OpCodes.Br,selectorPop);sei.Append(takenLiteral);sei.Append(selectorPop);sei.Emit(OpCodes.Ret);
        var selectorLiterals=new HashSet<Instruction>();
        var selectorValues=DrawIntegerOrigins(selectorMethod,selectorPop,0,selectorLiterals);
        Check(selectorValues[3]==1&&selectorValues[6]==1&&selectorLiterals.Count==2);
        Check(DiscriminatePass(selectorMethod,selectorBranch,selectorPop,selectorLiterals)==(1,2,5));
        Check(DiscriminatePass(selectorMethod,selectorBranch,selectorPop,new HashSet<Instruction>{takenLiteral}).Kind==0);
        Check(PredicateOrigin(selectorMethod.Body.Instructions[0])==2);
        selectorBranch.Operand=fallLiteral;
        Check(DiscriminatePass(selectorMethod,selectorBranch,selectorPop,selectorLiterals).Kind==0);
        var syntheticPredicate=new FieldDefinition("SyntheticPredicate",FieldAttributes.Static|FieldAttributes.Public,m.TypeSystem.Int32);plainOwner.Fields.Add(syntheticPredicate);
        var predicateMethod=Method("PredicateCensusSynthetic",m.TypeSystem.Void);var pei=predicateMethod.Body.GetILProcessor();
        pei.Emit(OpCodes.Ldc_I4_2);pei.Emit(OpCodes.Stsfld,syntheticPredicate);pei.Emit(OpCodes.Ldsfld,syntheticPredicate);pei.Emit(OpCodes.Pop);pei.Emit(OpCodes.Ret);
        Check(ExactPredicateField(predicateMethod.Body.Instructions[2],m)==syntheticPredicate);
        Check(PredicateFieldKind(syntheticPredicate)==1);
        var predicateReport=PredicateFieldCensus(syntheticPredicate,new[]{predicateMethod},2);
        Check(predicateReport.Reads==1&&predicateReport.Writes==1&&predicateReport.WriteOrigins[3]==1&&predicateReport.WriteRootKinds[2]==1);
        var enumType=new TypeDefinition("Synthetic","PredicateEnum",TypeAttributes.Public|TypeAttributes.Sealed,
            new TypeReference("System","Enum",m,m.TypeSystem.CoreLibrary));m.Types.Add(enumType);
        enumType.Fields.Add(new FieldDefinition("value__",FieldAttributes.Public|FieldAttributes.SpecialName|FieldAttributes.RTSpecialName,m.TypeSystem.Int32));
        enumType.Fields.Add(new FieldDefinition("SyntheticMember",FieldAttributes.Public|FieldAttributes.Static|FieldAttributes.Literal,enumType){Constant=2});
        var enumField=new FieldDefinition("SyntheticEnumField",FieldAttributes.Static|FieldAttributes.Public,enumType);plainOwner.Fields.Add(enumField);
        Check(PredicateFieldKind(enumField)==2&&PredicateFieldCensus(enumField,Array.Empty<MethodDefinition>(),2).EnumMatchingMembers==1);
        var support=F("get_isSupported",shader,m.TypeSystem.Boolean,true);
        var secondFindMethod=Method("SecondFindSynthetic",m.TypeSystem.Void);var s2i=secondFindMethod.Body.GetILProcessor();
        s2i.Emit(OpCodes.Ldstr,"SYNTH");s2i.Emit(OpCodes.Call,find);s2i.Emit(OpCodes.Callvirt,support);s2i.Emit(OpCodes.Pop);s2i.Emit(OpCodes.Ret);
        Check(FindCallConsumer(secondFindMethod,Entrances(secondFindMethod),1)==(1,1));
        var implicitObject=F("op_Implicit",T("Object"),m.TypeSystem.Boolean,false,T("Object"));
        secondFindMethod.Body.Instructions[2].OpCode=OpCodes.Call;secondFindMethod.Body.Instructions[2].Operand=implicitObject;
        Check(FindCallConsumer(secondFindMethod,Entrances(secondFindMethod),1)==(5,1));
        Check(FindCallConsumer(secondFindMethod,Entrances(secondFindMethod),0)==(0,0));
        Check(IntegralConstant((short)2)==2&&IntegralConstant("2")==null);
        Console.WriteLine("GT_DEPTH_TARGET_PREDICATE_SELFTEST_PASS=93");
    }
    private static int Main(string[] args)
    {
        try
        {
            if(args.Length==1&&args[0]=="--selftest"){Selftest();ProviderControls();return 0;}
            if(args.Length!=4)throw new InvalidOperationException();
            var dll=new FileInfo(args[0]);var result=new FileInfo(args[1]);
            if(!dll.Exists||dll.Length!=3211776||result.Exists)throw new InvalidOperationException();
            if(Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(dll.FullName))).ToLowerInvariant()!=DllSha)throw new InvalidOperationException();
            using var asm=AssemblyDefinition.ReadAssembly(dll.FullName,new ReaderParameters{InMemory=true,ReadSymbols=false});
            var providerRoot=new DirectoryInfo(args[2]);var evFile=new FileInfo(args[3]);
            if(!providerRoot.Exists||evFile.Exists||providerRoot.Attributes.HasFlag(FileAttributes.ReparsePoint))throw new InvalidOperationException();
            var paths=providerRoot.GetFiles("*.dll").OrderBy(x=>x.Name,StringComparer.Ordinal).ToArray();
            if(paths.Length!=151||paths.Any(x=>x.Attributes.HasFlag(FileAttributes.ReparsePoint)||x.Length<=0||x.Length>128L*1024*1024))throw new InvalidOperationException();
            var providers=new List<AssemblyDefinition>();
            try
            {
                foreach(var p in paths)providers.Add(AssemblyDefinition.ReadAssembly(p.FullName,new ReaderParameters{InMemory=true,ReadSymbols=false}));
                providerAssemblies=providers.ToArray();
                var retained=JsonSerializer.SerializeToElement(Scan(asm,"UltimateWater/Depth/Depth Copy"));
                var e=providerEvidence??throw new InvalidOperationException();
                if(e.Fields!=1||e.Writes!=retained.GetProperty("predicate_field_writes").GetInt32()||
                   e.TypeResolution.Sum()!=1||e.DefinitionKinds.Sum()!=1||e.WriteClasses.Sum()!=e.Writes||e.WriteRelations.Sum()!=e.Writes||
                   e.EnumMatchingMembers>e.EnumMembers||e.DistinctLiteralValues>e.WriteClasses[2])throw new InvalidOperationException();
                var evidence=new {status="PASS_DEPTH_EXACT_PROVIDER_AND_WRITE_CENSUS",providers_read=providers.Count,
                    fields=e.Fields,type_resolution=e.TypeResolution,definition_kinds=e.DefinitionKinds,
                    enum_members=e.EnumMembers,enum_matching_members=e.EnumMatchingMembers,writes=e.Writes,
                    write_classes=e.WriteClasses,write_relations=e.WriteRelations,distinct_literal_values=e.DistinctLiteralValues,
                    external_forwarding_resolved=false,runtime_value_verified=false,production=false,device=false,XAPK=false};
                File.WriteAllText(evFile.FullName,JsonSerializer.Serialize(evidence)+"\n");
                string retainedJson=JsonSerializer.Serialize(retained);
                if(retainedJson.Length>12288)throw new InvalidOperationException();
                File.WriteAllText(result.FullName,retainedJson+"\n");
                Console.WriteLine("GT_DEPTH_EXACT_PROVIDER_AND_WRITE_CENSUS "+JsonSerializer.Serialize(evidence));
                return 0;
            }
            finally { foreach(var a in providers)a.Dispose(); }

        }
        catch {Console.WriteLine("GT_DEPTH_TARGET_PREDICATE_INCONCLUSIVE");return 2;}
    }
}
