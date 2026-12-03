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
    private static object Scan(AssemblyDefinition asm, string[] names)
    {
        // Bucket 0 FFT; buckets 1..8 fixed original nonFFT order. No names or per-object counts published.
        if (names.Length != 9 || names.Any(s => !ValidName(s))) throw new InvalidOperationException();
        var matches = names.Select((s, i) => (s, i)).GroupBy(x => x.s, StringComparer.Ordinal)
            .ToDictionary(g => g.Key, g => g.Select(x => x.i).ToArray(), StringComparer.Ordinal);
        var literalBuckets = new int[9]; var loadBuckets = new int[9];
        int ambiguousLiterals = 0, ambiguousLoads = 0, unmatchedLoads = 0, unknownLoads = 0;
        int genericLoads = 0, typeOverloadLoads = 0, instructions = 0, methods = 0, types = 0;
        int[] fieldCounts = new int[2], api = new int[5];
        int[] methodsWithApiAndExactNonfftLiteral = new int[5];
        foreach (var module in asm.Modules)
        foreach (var t in module.Types.SelectMany(Types))
        {
            if (++types > 50000) throw new InvalidOperationException();
            foreach (var f in t.Fields)
            {
                int fk = FieldKind(f.FieldType);
                if (fk >= 0) fieldCounts[fk]++;
            }
            foreach (var m in t.Methods.Where(m => m.HasBody))
            {
                if (++methods > 100000) throw new InvalidOperationException();
                var il = m.Body.Instructions;
                instructions += il.Count;
                if (instructions > 5000000) throw new InvalidOperationException();
                var entrances = Entrances(m);
                bool nonfftLiteral = false;
                var methodApi = new bool[5];
                for (int i = 0; i < il.Count; i++)
                {
                    var ins = il[i];
                    if (ins.OpCode.Code == Code.Ldstr && ins.Operand is string s && matches.TryGetValue(s, out var ids))
                    {
                        if (ids.Length == 1) { literalBuckets[ids[0]]++; nonfftLiteral |= ids[0] != 0; }
                        else ambiguousLiterals++;
                    }
                    int k = Api(ins);
                    if (k >= 0) { api[k]++; methodApi[k] = true; }
                    bool generic = GenericLoad(ins);
                    bool typed = NonGenericLoad(ins) && i >= 2 && TypeToken(il[i - 2]) && TypeHandle(il[i - 1]);
                    if (!generic && !typed) continue;
                    if (generic) genericLoads++; else typeOverloadLoads++;
                    string? literal = LoadLiteral(m, entrances, i);
                    if (literal is null) unknownLoads++;
                    else if (!matches.TryGetValue(literal, out var target)) unmatchedLoads++;
                    else if (target.Length != 1) ambiguousLoads++;
                    else loadBuckets[target[0]]++;
                }
                if (nonfftLiteral)
                    for (int k = 0; k < 5; k++) if (methodApi[k]) methodsWithApiAndExactNonfftLiteral[k]++;
            }
        }
        return new {
            status = "COMPLETE_ORIGINAL_COMPUTE_MANAGED_STATIC_CENSUS",
            authenticated_targets = 9, nonfft_targets = 8,
            distinct_source_names = matches.Count,
            fft_exact_name_literals = literalBuckets[0], nonfft_exact_name_literals = literalBuckets.Skip(1).Sum(),
            distinct_nonfft_names_with_unique_literal = literalBuckets.Skip(1).Count(n => n > 0),
            ambiguous_source_name_literals = ambiguousLiterals,
            generic_compute_resource_load_sites = genericLoads,
            compute_type_token_resource_load_candidates = typeOverloadLoads,
            fft_exact_literal_load_candidates = loadBuckets[0], nonfft_exact_literal_load_candidates = loadBuckets.Skip(1).Sum(),
            distinct_nonfft_names_with_exact_literal_load = loadBuckets.Skip(1).Count(n => n > 0),
            ambiguous_literal_load_candidates = ambiguousLoads, unmatched_literal_load_candidates = unmatchedLoads,
            unknown_or_unsafe_literal_load_candidates = unknownLoads,
            types, methods, instructions, typed_compute_field_counts = fieldCounts, compute_api_call_counts = api,
            methods_with_api_and_exact_nonfft_literal = methodsWithApiAndExactNonfftLiteral,
            static_adjacency_only = true, resource_path_resolution_verified = false,
            consumer_export_pointer_verified = false, receiver_dataflow_verified = false,
            kernel_runtime_indices_verified = false, full_dependency_closure = false,
            migration_authorized = false, production = false, unity = false, device = false, XAPK = false
        };
    }
    private static void Check(bool yes) { if (!yes) throw new InvalidOperationException(); }
    private static void SelfTest()
    {
        using var module = ModuleDefinition.CreateModule("fixture", ModuleKind.Dll);
        var scope = new AssemblyNameReference("UnityEngine.CoreModule", new Version(1,0));
        var cs = new TypeReference("UnityEngine", "ComputeShader", module, scope);
        var fake = new TypeReference("UnityEngine", "ComputeShader", module, module);
        var resources = new TypeReference("UnityEngine", "Resources", module, scope);
        var load = new MethodReference("Load", module.TypeSystem.Void, resources) { HasThis = false };
        var gp = new GenericParameter("T", load); load.GenericParameters.Add(gp); load.ReturnType = gp;
        load.Parameters.Add(new ParameterDefinition(module.TypeSystem.String));
        var typed = new GenericInstanceMethod(load); typed.GenericArguments.Add(cs);
        var wrong = new GenericInstanceMethod(load); wrong.GenericArguments.Add(fake);
        var caller = new MethodDefinition("Fixture", MethodAttributes.Static, module.TypeSystem.Void);
        var il = caller.Body.GetILProcessor();
        var lit = Instruction.Create(OpCodes.Ldstr, "fixture");
        var call = Instruction.Create(OpCodes.Call, typed);
        il.Append(lit); il.Append(call); il.Append(Instruction.Create(OpCodes.Pop)); il.Append(Instruction.Create(OpCodes.Ret));
        Check(GenericLoad(call) && !GenericLoad(Instruction.Create(OpCodes.Call, wrong)));
        Check(LoadLiteral(caller, Entrances(caller), 1) == "fixture");
        Check(LoadLiteral(caller, new HashSet<Instruction>{call}, 1) is null);
        Check(FieldKind(cs) == 0 && FieldKind(new ArrayType(cs)) == 1 && FieldKind(fake) == -1);
        Check(!ValidName("x\n") && !ValidName(null) && ValidName("fixture"));
        var dispatch = new MethodReference("Dispatch", module.TypeSystem.Void, cs) { HasThis = true };
        for (int i = 0; i < 4; i++) dispatch.Parameters.Add(new ParameterDefinition(module.TypeSystem.Int32));
        Check(Api(Instruction.Create(OpCodes.Callvirt, dispatch)) == 1);
        dispatch.Parameters.RemoveAt(0);
        Check(Api(Instruction.Create(OpCodes.Callvirt, dispatch)) == 4);
        Console.WriteLine("GT_COMPUTE_MANAGED_SELFTEST_PASS checks=7");
    }
    private static int Main(string[] args)
    {
        try
        {
            if (args.Length == 1 && args[0] == "--selftest") { SelfTest(); return 0; }
            if (args.Length != 3 || File.Exists(args[2])) throw new InvalidOperationException();
            using (var f = File.OpenRead(args[0]))
                Check(f.Length == 3211776 && Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant() == DllSha);
            using var query = JsonDocument.Parse(File.ReadAllText(args[1]));
            var q = query.RootElement;
            var names = new[] { q.GetProperty("fft_name").GetString() ?? "" }.Concat(
                q.GetProperty("nonfft_names").EnumerateArray().Select(x => x.GetString() ?? "")).ToArray();
            using var asm = AssemblyDefinition.ReadAssembly(args[0], new ReaderParameters { ReadingMode = ReadingMode.Deferred });
            var result = Scan(asm, names);
            string json = JsonSerializer.Serialize(result);
            using (var stream = new FileStream(args[2], FileMode.CreateNew))
            using (var writer = new StreamWriter(stream)) writer.WriteLine(json);
            Console.WriteLine("GT_COMPUTE_MANAGED_CENSUS " + json);
            return 0;
        }
        catch { Console.WriteLine("GT_COMPUTE_MANAGED_INCONCLUSIVE"); return 2; }
    }
}
