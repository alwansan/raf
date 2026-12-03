// Static metadata only. Never execute original code, resolve external assemblies, or emit names/IL.
using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

internal static class Program
{
    private const string DllSha = "0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e";
    private static bool U(TypeReference t, string name) =>
        t.FullName == "UnityEngine." + name &&
        t.Scope?.Name is "UnityEngine.CoreModule" or "UnityEngine" or "UnityEngine.dll";
    private static bool Call(Instruction i) => i.OpCode.Code is Code.Call or Code.Callvirt;
    private static bool Sig(MethodReference m, params string[] args) =>
        m.Parameters.Select(p => p.ParameterType.FullName).SequenceEqual(args);
    private static bool GenericLoad(Instruction i) =>
        i.OpCode.Code == Code.Call && i.Operand is GenericInstanceMethod g &&
        g.GenericArguments.Count == 1 && U(g.GenericArguments[0], "ComputeShader") &&
        U(g.DeclaringType, "Resources") && g.Name == "Load" && !g.HasThis &&
        g.ElementMethod.GenericParameters.Count == 1 &&
        g.ElementMethod.ReturnType is GenericParameter p && p.Type == GenericParameterType.Method &&
        p.Position == 0 && Sig(g.ElementMethod, "System.String");
    private static bool NonGenericLoad(Instruction i) =>
        i.OpCode.Code == Code.Call && i.Operand is MethodReference m && m is not GenericInstanceMethod &&
        U(m.DeclaringType, "Resources") && m.Name == "Load" && !m.HasThis &&
        U(m.ReturnType, "Object") && Sig(m, "System.String", "System.Type");
    private static bool TypeToken(Instruction i) =>
        i.OpCode.Code == Code.Ldtoken && i.Operand is TypeReference t && U(t, "ComputeShader");
    private static bool TypeHandle(Instruction i) =>
        i.OpCode.Code == Code.Call && i.Operand is MethodReference m && !m.HasThis &&
        m.DeclaringType.FullName == "System.Type" &&
        m.DeclaringType.Scope?.Name is "mscorlib" or "System.Runtime" or "System.Private.CoreLib" &&
        m.Name == "GetTypeFromHandle" && m.ReturnType.FullName == "System.Type" &&
        Sig(m, "System.RuntimeTypeHandle");
    private static int Api(Instruction i)
    {
        if (!Call(i) || i.Operand is not MethodReference m || !m.HasThis ||
            !U(m.DeclaringType, "ComputeShader")) return -1;
        if (m.Name == "FindKernel" && m.ReturnType.FullName == "System.Int32" && Sig(m, "System.String")) return 0;
        if (m.Name == "Dispatch" && m.ReturnType.FullName == "System.Void" &&
            Sig(m, "System.Int32", "System.Int32", "System.Int32", "System.Int32")) return 1;
        if (m.Name == "DispatchIndirect" && m.ReturnType.FullName == "System.Void") return 2;
        if (m.ReturnType.FullName == "System.Void" && m.Name is
            "SetTexture" or "SetBuffer" or "SetFloat" or "SetInt" or "SetVector" or "SetMatrix" or
            "SetFloats" or "SetInts" or "SetVectorArray" or "SetMatrixArray" or "SetBool") return 3;
        return 4;
    }
    private static int FieldKind(TypeReference t) =>
        U(t, "ComputeShader") ? 0 :
        t is ArrayType a && U(a.ElementType, "ComputeShader") ? 1 : -1;
    private static IEnumerable<TypeDefinition> Types(TypeDefinition t)
    {
        yield return t;
        foreach (var n in t.NestedTypes)
            foreach (var v in Types(n)) yield return v;
    }
    private static HashSet<Instruction> Entrances(MethodDefinition m)
    {
        var result = new HashSet<Instruction>();
        foreach (var i in m.Body.Instructions)
        {
            if (i.Operand is Instruction t) result.Add(t);
            if (i.Operand is Instruction[] ts) foreach (var x in ts) result.Add(x);
        }
        return result;
    }
    private static bool Chain(MethodDefinition m, HashSet<Instruction> entrances, int first, int last)
    {
        if (m.Body.HasExceptionHandlers || first < 0 || last >= m.Body.Instructions.Count || first > last)
            return false;
        for (int i = first + 1; i <= last; i++)
            if (entrances.Contains(m.Body.Instructions[i])) return false;
        return true;
    }
    private static string? LoadLiteral(MethodDefinition m, HashSet<Instruction> entrances, int i)
    {
        var il = m.Body.Instructions;
        int first = GenericLoad(il[i]) ? i - 1 :
            NonGenericLoad(il[i]) && i >= 3 && TypeToken(il[i - 2]) && TypeHandle(il[i - 1]) ? i - 3 : -1;
        return first >= 0 && Chain(m, entrances, first, i) && il[first].OpCode.Code == Code.Ldstr
            ? il[first].Operand as string : null;
    }
    private static bool ValidName(string? s) =>
        s is not null && s.Length is > 0 and <= 256 && s.IndexOfAny(new[] {'\0', '\r', '\n'}) < 0;
    private static readonly string[] Categories = {
        "unknown", "absent", "duplicate", "null", "unadmitted_slot", "other_pointer", "fft", "nonfft"
    };
    private static (int Category, int Target) Classify(string? literal, Dictionary<string,(int,int)> keys)
    {
        if (literal is null) return (0,-1);
        return keys.TryGetValue(literal,out var result) ? result : (1,-1);
    }
    // Diagnostic only: .NET ordinal-ignore-case is not a proof of native Unity resolution.
    // Every distinct spelling in a folded group blocks admission, even with identical pointers.
    private static Dictionary<string,(int,int)> Fold(Dictionary<string,(int,int)> keys)
    {
        var folded=new Dictionary<string,(int,int)>(StringComparer.OrdinalIgnoreCase);
        foreach(var pair in keys)
        {
            if(!folded.TryAdd(pair.Key,pair.Value)) folded[pair.Key]=(2,-1);
        }
        return folded;
    }
    private static object Scan(AssemblyDefinition asm, Dictionary<string,(int,int)> keys)
    {
        int[] ordinal = new int[8], counts = new int[8], cooccurrences = new int[5];
        var folded=Fold(keys);
        var targets = new HashSet<int>();
        int types=0, methods=0, instructions=0, generic=0, typed=0;
        foreach (var module in asm.Modules)
        foreach (var t in module.Types.SelectMany(Types))
        {
            Check(++types<=50000);
            foreach (var m in t.Methods.Where(m=>m.HasBody))
            {
                Check(++methods<=100000);
                var il=m.Body.Instructions;
                instructions+=il.Count;
                Check(instructions<=5000000);
                var entrances=Entrances(m);
                bool joined=false;
                var methodApi=new bool[5];
                for(int i=0;i<il.Count;i++)
                {
                    int api=Api(il[i]);
                    if(api>=0) methodApi[api]=true;
                    bool g=GenericLoad(il[i]);
                    bool n=NonGenericLoad(il[i]) && i>=2 && TypeToken(il[i-2]) && TypeHandle(il[i-1]);
                    if(!g && !n) continue;
                    if(g) generic++; else typed++;
                    var literal=LoadLiteral(m,entrances,i);
                    ordinal[Classify(literal,keys).Category]++;
                    var (category,target)=Classify(literal,folded);
                    counts[category]++;
                    if(category==6 || category==7)
                    {
                        targets.Add(target);
                        joined=true;
                    }
                }
                if(joined) for(int k=0;k<5;k++) if(methodApi[k]) cooccurrences[k]++;
            }
        }
        Check(generic==7 && typed==0 && types==3033 && methods==19118 && instructions==491490);
        Check(ordinal.SequenceEqual(new[]{1,6,0,0,0,0,0,0}));
        Check(counts.Sum()==7 && counts[0]==1 && counts[6]==0);
        return new {
            status="COMPLETE_BOUNDED_ORIGINAL_MANAGED_RESOURCE_CASE_DIAGNOSTIC",
            types,methods,instructions,generic_compute_resource_load_sites=generic,
            compute_type_token_resource_load_candidates=typed, ordinal_load_category_counts=ordinal,
            case_insensitive_load_category_counts=counts, folded_key_groups=folded.Count,
            distinct_ordinal_key_groups=keys.Count,
            distinct_unique_case_candidate_targets=targets.Count,
            distinct_unique_case_candidate_nonfft_targets=targets.Count(x=>x>0),
            methods_with_case_candidate_and_compute_api=cooccurrences,
            case_insensitive_static_diagnostic_only=true, resource_path_resolution_verified=false,
            receiver_dataflow_verified=false,consumer_export_pointer_verified=false,
            kernel_runtime_indices_verified=false,full_dependency_closure=false,
            migration_authorized=false,production=false,unity=false,device=false,XAPK=false
        };
    }
    private static void Check(bool yes) { if(!yes) throw new InvalidOperationException(); }
    private static void SelfTest()
    {
        var keys=new Dictionary<string,(int,int)>(StringComparer.Ordinal) {
            {"fixture",(7,1)},{"dup",(2,-1)},{"null",(3,-1)}
        };
        Check(Classify("fixture",keys)==(7,1));
        Check(Classify("Fixture",keys)==(1,-1));
        Check(Classify("dup",keys)==(2,-1));
        Check(Classify(null,keys)==(0,-1));
        Check(Classify("null",keys)==(3,-1));
        using var module=ModuleDefinition.CreateModule("fixture",ModuleKind.Dll);
        var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));
        var cs=new TypeReference("UnityEngine","ComputeShader",module,scope);
        var resources=new TypeReference("UnityEngine","Resources",module,scope);
        var load=new MethodReference("Load",module.TypeSystem.Void,resources){HasThis=false};
        var gp=new GenericParameter("T",load);load.GenericParameters.Add(gp);load.ReturnType=gp;
        load.Parameters.Add(new ParameterDefinition(module.TypeSystem.String));
        var typed=new GenericInstanceMethod(load);typed.GenericArguments.Add(cs);
        var caller=new MethodDefinition("Fixture",MethodAttributes.Static,module.TypeSystem.Void);
        var il=caller.Body.GetILProcessor();
        var literal=Instruction.Create(OpCodes.Ldstr,"fixture");
        var call=Instruction.Create(OpCodes.Call,typed);
        il.Append(literal);il.Append(call);il.Append(Instruction.Create(OpCodes.Pop));il.Append(Instruction.Create(OpCodes.Ret));
        Check(Classify(LoadLiteral(caller,Entrances(caller),1),keys)==(7,1));
        Check(Classify(LoadLiteral(caller,new HashSet<Instruction>{call},1),keys)==(0,-1));
        var folded=Fold(keys);
        Check(Classify("Fixture",folded)==(7,1));
        Check(Classify("DUP",folded)==(2,-1));
        Check(Classify("NULL",folded)==(3,-1));
        Check(Classify("fixture.compute",folded)==(1,-1) && Classify("dir/fixture",folded)==(1,-1));
        keys.Add("FIXTURE",(7,1));
        Check(Classify("fixture",Fold(keys))==(2,-1));
        Console.WriteLine("GT_COMPUTE_RESOURCE_CASE_SELFTEST_PASS checks=12");
    }
    private static int Main(string[] args)
    {
        try
        {
            if(args.Length==1 && args[0]=="--selftest"){SelfTest();return 0;}
            Check(args.Length==3 && !File.Exists(args[2]));
            using(var f=File.OpenRead(args[0]))
                Check(f.Length==3211776 && Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant()==DllSha);
            using var q=JsonDocument.Parse(File.ReadAllText(args[1]));
            var keys=new Dictionary<string,(int,int)>(StringComparer.Ordinal);
            var rows=q.RootElement.GetProperty("keys");
            Check(rows.GetArrayLength()>0 && rows.GetArrayLength()<=2157);
            foreach(var row in rows.EnumerateArray())
            {
                string key=row.GetProperty("key").GetString()??"";
                int category=Array.IndexOf(Categories,row.GetProperty("category").GetString());
                int target=row.GetProperty("target").GetInt32();
                Check(key.Length>0 && key.Length<=1024 && category>=2 &&
                    (category==6 ? target==0 : category==7 ? target>=1 && target<=8 : target==-1));
                keys.Add(key,(category,target));
            }
            Check(keys.Values.Count(x=>x.Item1==7)==6 && keys.Values.All(x=>x.Item1!=6));
            using var asm=AssemblyDefinition.ReadAssembly(args[0],new ReaderParameters { ReadingMode=ReadingMode.Deferred });
            string json=JsonSerializer.Serialize(Scan(asm,keys));
            using(var stream=new FileStream(args[2],FileMode.CreateNew))
            using(var writer=new StreamWriter(stream))writer.WriteLine(json);
            Console.WriteLine("GT_COMPUTE_RESOURCE_CASE "+json);
            return 0;
        }
        catch {Console.WriteLine("GT_COMPUTE_RESOURCE_CASE_INCONCLUSIVE");return 2;}
    }
}
