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
    private static object Scan(AssemblyDefinition asm,string name,string[] textureNames,string[] fogNames)
    {
        var ms=asm.Modules.SelectMany(m=>m.Types.SelectMany(Recurse)).SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
        if(ms.Length>100000) throw new InvalidOperationException();
        var shaderFields=new HashSet<FieldDefinition>(); var materialFields=new HashSet<FieldDefinition>();
        var directMethods=new HashSet<MethodDefinition>(); var selectedMethods=new HashSet<MethodDefinition>();
        var entrances=ms.ToDictionary(m=>m,Entrances);
        int instructions=0,literals=0,finds=0,direct=0,directCtors=0,shaderStores=0,materialStores=0,fieldCtors=0;
        foreach(var m in ms)
        {
            var il=m.Body.Instructions;var e=entrances[m]; instructions+=il.Count;
            if(instructions>5000000) throw new InvalidOperationException();
            for(int i=0;i<il.Count;i++)
            {
                if(Literal(il[i],name)) literals++;
                if(!Find(il[i])) continue;
                finds++;
                if(!Chain(m,e,i-1,i)||!Literal(il[i-1],name)) continue;
                direct++;directMethods.Add(m);selectedMethods.Add(m);
                if(Chain(m,e,i-1,i+1)&&StoreField(il[i+1],"Shader"))
                { shaderStores++;shaderFields.Add((FieldDefinition)il[i+1].Operand); }
                if(Chain(m,e,i-1,i+1)&&Ctor(il[i+1]))
                {
                    directCtors++;
                    if(Chain(m,e,i-1,i+2)&&StoreField(il[i+2],"Material"))
                    { materialStores++;materialFields.Add((FieldDefinition)il[i+2].Operand); }
                }
            }
        }
        foreach(var m in ms)
        {
            var il=m.Body.Instructions;var e=entrances[m];
            for(int i=1;i<il.Count;i++)
            {
                if(!Ctor(il[i])||!Chain(m,e,i-1,i)||!LoadField(il[i-1],"Shader")||
                   !shaderFields.Contains((FieldDefinition)il[i-1].Operand)) continue;
                fieldCtors++;selectedMethods.Add(m);
                if(Chain(m,e,i-1,i+1)&&StoreField(il[i+1],"Material"))
                { materialStores++;materialFields.Add((FieldDefinition)il[i+1].Operand); }
            }
        }
        int blits=0,unknownPass=0,linkedBlits=0,rtCalls=0,fogSetters=0,selectedRT=0,selectedFog=0;
        var passBuckets=new int[8];var linkedBuckets=new int[8]; // -1,0..5,other
        foreach(var m in ms)
        {
            var il=m.Body.Instructions;var e=entrances[m];
            for(int i=0;i<il.Count;i++)
            {
                if(RTCall(il[i])) rtCalls++;
                if(FogSetter(il[i])) fogSetters++;
                if(!Blit(il[i])) continue;
                blits++;
                int? pass=Chain(m,e,i-1,i)?IntLiteral(il[i-1]):null;
                if(!pass.HasValue){unknownPass++;continue;}
                int bin=pass.Value>=-1&&pass.Value<=5?pass.Value+1:7;
                passBuckets[bin]++;
                if(Chain(m,e,i-2,i)&&LoadField(il[i-2],"Material")&&materialFields.Contains((FieldDefinition)il[i-2].Operand))
                {linkedBlits++;linkedBuckets[bin]++;selectedMethods.Add(m);}
            }
        }
        int[] NameStats(string[] names)
        {
            var set=names.ToHashSet(StringComparer.Ordinal);var observed=new HashSet<string>(StringComparer.Ordinal);
            int literalSites=0,propertyIds=0,setterMethods=0,linkedMethods=0;
            foreach(var m in ms)
            {
                var il=m.Body.Instructions;var e=entrances[m];bool has=false;
                for(int i=0;i<il.Count;i++)
                {
                    if(il[i].OpCode.Code!=Code.Ldstr||il[i].Operand is not string s||!set.Contains(s)) continue;
                    has=true;literalSites++;observed.Add(s);
                    if(Chain(m,e,i,i+1)&&PropertyId(il[i+1]))propertyIds++;
                }
                if(has&&il.Any(Setter))setterMethods++;
                if(has&&selectedMethods.Contains(m))linkedMethods++;
            }
            return new[]{names.Length,observed.Count,literalSites,propertyIds,setterMethods,linkedMethods};
        }
        foreach(var m in selectedMethods)
        {
            selectedRT+=m.Body.Instructions.Count(RTCall);
            selectedFog+=m.Body.Instructions.Count(FogSetter);
        }
        if(blits!=passBuckets.Sum()+unknownPass||linkedBlits!=linkedBuckets.Sum())throw new InvalidOperationException();
        return new {
            status="PASS_DEPTH_MANAGED_STATIC_CENSUS",methods=ms.Length,instructions,
            shader_name_literals=literals,typed_find_sites=finds,direct_literal_find_sites=direct,
            direct_find_methods=directMethods.Count,direct_find_material_constructor_sites=directCtors,
            direct_shader_field_store_sites=shaderStores,distinct_shader_fields=shaderFields.Count,
            shader_field_material_constructor_sites=fieldCtors,material_field_store_sites=materialStores,
            distinct_material_fields=materialFields.Count,typed_four_arg_blit_sites=blits,
            literal_pass_buckets=passBuckets,unknown_pass_sites=unknownPass,
            linked_declared_material_field_literal_blit_sites=linkedBlits,linked_pass_buckets=linkedBuckets,
            selected_methods=selectedMethods.Count,typed_rt_call_candidates=rtCalls,
            rt_candidates_in_selected_methods=selectedRT,typed_fog_setters=fogSetters,
            fog_setters_in_selected_methods=selectedFog,texture_name_stats=NameStats(textureNames),fog_name_stats=NameStats(fogNames),
            static_adjacency_only=true,actual_runtime_binding_verified=false,heap_identity_verified=false,
            subshader_selection_verified=false,all_passes_drawn=false,production_integration=false,
            unity=false,device=false,XAPK=false
        };
    }
    private static void Selftest()
    {
        using var a=AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition("Synthetic",new Version(1,0)),"Synthetic",ModuleKind.Dll);
        var m=a.MainModule;var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(0,0));m.AssemblyReferences.Add(scope);
        TypeReference T(string n)=>new TypeReference("UnityEngine",n,m,scope);
        var shader=T("Shader");var mat=T("Material");var tex=T("Texture");var rt=T("RenderTexture");
        MethodReference F(string n,TypeReference d,TypeReference ret,bool instance,params TypeReference[] args)
        { var x=new MethodReference(n,ret,d){HasThis=instance};foreach(var p in args)x.Parameters.Add(new ParameterDefinition(p));return x; }
        var find=F("Find",shader,shader,false,m.TypeSystem.String);
        var ctor=F(".ctor",mat,m.TypeSystem.Void,true,shader);
        var blit=F("Blit",T("Graphics"),m.TypeSystem.Void,false,tex,rt,mat,m.TypeSystem.Int32);
        var prop=F("PropertyToID",shader,m.TypeSystem.Int32,false,m.TypeSystem.String);
        var fake=new TypeReference("UnityEngine","Shader",m,m.TypeSystem.CoreLibrary);
        var bad=F("Find",fake,fake,false,m.TypeSystem.String);
        void Check(bool v){if(!v)throw new InvalidOperationException();}
        Check(Find(Instruction.Create(OpCodes.Call,find)));
        Check(!Find(Instruction.Create(OpCodes.Call,bad)));
        Check(Ctor(Instruction.Create(OpCodes.Newobj,ctor)));
        Check(Blit(Instruction.Create(OpCodes.Call,blit)));
        Check(PropertyId(Instruction.Create(OpCodes.Call,prop)));
        Check(IntLiteral(Instruction.Create(OpCodes.Ldc_I4_M1))==-1&&IntLiteral(Instruction.Create(OpCodes.Ldc_I4_5))==5&&IntLiteral(Instruction.Create(OpCodes.Ldnull))==null);
        var type=new TypeDefinition("Synthetic","Harness",TypeAttributes.Public|TypeAttributes.Class,m.TypeSystem.Object);m.Types.Add(type);
        var f=new FieldDefinition("Mat",FieldAttributes.Static|FieldAttributes.Public,mat);type.Fields.Add(f);
        var method=new MethodDefinition("Example",MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Void);type.Methods.Add(method);
        var il=method.Body.GetILProcessor();
        il.Emit(OpCodes.Ldstr,"SYNTH");il.Emit(OpCodes.Call,find);il.Emit(OpCodes.Newobj,ctor);il.Emit(OpCodes.Stsfld,f);
        il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Ldnull);il.Emit(OpCodes.Ldsfld,f);il.Emit(OpCodes.Ldc_I4_5);il.Emit(OpCodes.Call,blit);
        il.Emit(OpCodes.Ldstr,"_T");il.Emit(OpCodes.Call,prop);il.Emit(OpCodes.Pop);il.Emit(OpCodes.Ret);
        var q=JsonSerializer.SerializeToElement(Scan(a,"SYNTH",new[]{"_T"},new[]{"_F"}));
        Check(q.GetProperty("direct_literal_find_sites").GetInt32()==1&&q.GetProperty("distinct_material_fields").GetInt32()==1);
        Check(q.GetProperty("linked_declared_material_field_literal_blit_sites").GetInt32()==1&&q.GetProperty("linked_pass_buckets")[6].GetInt32()==1);
        Check(q.GetProperty("texture_name_stats")[3].GetInt32()==1&&q.GetProperty("fog_name_stats")[1].GetInt32()==0);
        il.InsertBefore(method.Body.Instructions[0],Instruction.Create(OpCodes.Br,method.Body.Instructions[1]));
        q=JsonSerializer.SerializeToElement(Scan(a,"SYNTH",new[]{"_T"},new[]{"_F"}));
        Check(q.GetProperty("direct_literal_find_sites").GetInt32()==0&&q.GetProperty("linked_declared_material_field_literal_blit_sites").GetInt32()==0);
        Console.WriteLine("GT_DEPTH_MANAGED_CECIL_SELFTEST_PASS=10");
    }
    private static int Main(string[] args)
    {
        try
        {
            if(args.Length==1&&args[0]=="--selftest"){Selftest();return 0;}
            if(args.Length!=3)throw new InvalidOperationException();
            var dll=new FileInfo(args[0]);var query=new FileInfo(args[1]);var result=new FileInfo(args[2]);
            if(!dll.Exists||dll.Length!=3211776||!query.Exists||query.Length<1||query.Length>16384||result.Exists)throw new InvalidOperationException();
            if(Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(dll.FullName))).ToLowerInvariant()!=DllSha)throw new InvalidOperationException();
            using var doc=JsonDocument.Parse(File.ReadAllText(query.FullName));var root=doc.RootElement;
            if(root.EnumerateObject().Count()!=3)throw new InvalidOperationException();
            string name=root.GetProperty("name").GetString()??throw new InvalidOperationException();
            if(name!="UltimateWater/Depth/Depth Copy")throw new InvalidOperationException();
            using var asm=AssemblyDefinition.ReadAssembly(dll.FullName,new ReaderParameters{InMemory=true,ReadSymbols=false});
            string json=JsonSerializer.Serialize(Scan(asm,name,ReadNames(root,"textures"),ReadNames(root,"fog")));
            if(json.Length>8192)throw new InvalidOperationException();
            File.WriteAllText(result.FullName,json+"\n");
            Console.WriteLine("GT_DEPTH_MANAGED "+json);
            return 0;
        }
        catch { Console.WriteLine("GT_DEPTH_MANAGED_INCONCLUSIVE"); return 2; }
    }
}
