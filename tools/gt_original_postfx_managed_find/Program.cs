// Read-only static CIL; never execute original assembly or publish names/IL.
using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;
internal static class Program {
 const long Size=3211776;
 const string Sha="0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e";
 static void Need(bool b){if(!b)throw new InvalidOperationException("contract");}
 static bool Shader(TypeReference t)=>t.FullName=="UnityEngine.Shader"&&t.Scope is AssemblyNameReference a&&(a.Name=="UnityEngine.CoreModule"||a.Name=="UnityEngine");
 static bool Candidate(MethodReference m)=>m.DeclaringType.FullName=="UnityEngine.Shader"&&m.Name=="Find";
 static bool Exact(MethodReference m)=>Candidate(m)&&Shader(m.DeclaringType)&&Shader(m.ReturnType)&&!m.HasThis&&!m.ExplicitThis&&!m.HasGenericParameters&&m is not GenericInstanceMethod&&m.CallingConvention==MethodCallingConvention.Default&&m.Parameters.Count==1&&m.Parameters[0].ParameterType.FullName=="System.String"&&m.Parameters[0].ParameterType.MetadataType==MetadataType.String;
 static IEnumerable<TypeDefinition> Types(TypeDefinition t){yield return t;foreach(var n in t.NestedTypes)foreach(var x in Types(n))yield return x;}
 static HashSet<Instruction> Targets(MethodDefinition m){var s=new HashSet<Instruction>();foreach(var i in m.Body.Instructions){if(i.Operand is Instruction t)s.Add(t);if(i.Operand is Instruction[] ts)foreach(var x in ts)s.Add(x);}return s;}
 static string? Literal(MethodDefinition m,HashSet<Instruction> targets,int pos){var il=m.Body.Instructions;if(pos<1||m.Body.HasExceptionHandlers||targets.Contains(il[pos]))return null;return il[pos-1].OpCode.Code==Code.Ldstr?il[pos-1].Operand as string:null;}
 static Dictionary<string,object> Census(ModuleDefinition mod,HashSet<string> names){
  var counts=new int[5];var args=new int[3];var called=new HashSet<string>(StringComparer.Ordinal);var literals=new HashSet<string>(StringComparer.Ordinal);
  int bodies=0,insns=0,sites=0,ls=0;
  foreach(var m in mod.Types.SelectMany(Types).SelectMany(t=>t.Methods)){
   if(!m.HasBody)continue;Need(++bodies<=200000);var il=m.Body.Instructions;var targets=Targets(m);
   for(int j=0;j<il.Count;j++){
    Need(++insns<=10000000);var i=il[j];
    if(i.OpCode.Code==Code.Ldstr&&i.Operand is string s&&names.Contains(s)){ls++;literals.Add(s);}
    if(i.Operand is not MethodReference mr||!Candidate(mr))continue;sites++;
    if(!Exact(mr)){counts[4]++;continue;}
    if(i.OpCode.Code==Code.Call){counts[0]++;var v=Literal(m,targets,j);if(v is null)args[2]++;else if(names.Contains(v)){args[0]++;called.Add(v);}else args[1]++;}
    else if(i.OpCode.Code==Code.Ldftn)counts[1]++;
    else if(i.OpCode.Code==Code.Callvirt||i.OpCode.Code==Code.Ldvirtftn)counts[3]++;
    else counts[2]++;
   }
  }
  Need(bodies>0&&insns>0&&sites==counts.Sum()&&counts[0]==args.Sum()&&called.IsSubsetOf(literals)&&args[0]<=ls);
  return new(){["status"]="OBSERVED_ORIGINAL_POSTFX_MANAGED_FIND_BOUNDARY",["method_bodies"]=bodies,["instruction_count"]=insns,["vendor_targets"]=names.Count,["candidate_sites"]=sites,["site_columns"]=new[]{"direct_static_call","function_reference","other_reference","invalid_instance_opcode","unadmitted_api_shape"},["site_counts"]=counts,["argument_columns"]=new[]{"exact_vendor_literal","other_literal","unknown"},["argument_counts"]=args,["distinct_vendor_targets_called"]=called.Count,["target_literal_sites_any_context"]=ls,["distinct_vendor_targets_literal_any_context"]=literals.Count,["original_assembly_executed"]=false,["runtime_reachability_verified"]=false,["runtime_shader_binding_verified"]=false,["other_assemblies_or_native_excluded"]=false,["original_identifiers_exported"]=false,["production"]=false,["device"]=false,["XAPK"]=false};
 }
 static void Tests(){
  using var mod=ModuleDefinition.CreateModule("fixture",ModuleKind.Dll);
  var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(0,0));var wrong=new AssemblyNameReference("Fixture",new Version(0,0));
  var shader=new TypeReference("UnityEngine","Shader",mod,scope);var fake=new TypeReference("UnityEngine","Shader",mod,wrong);
  MethodReference Method(TypeReference decl,TypeReference ret,TypeReference param){var r=new MethodReference("Find",ret,decl);r.Parameters.Add(new ParameterDefinition(param));return r;}
  var find=Method(shader,shader,mod.TypeSystem.String);var fakeFind=Method(fake,fake,mod.TypeSystem.String);
  var instance=Method(shader,shader,mod.TypeSystem.String);instance.HasThis=true;
  int passed=0;void Check(bool c){Need(c);passed++;}
  Check(Exact(find));Check(Candidate(fakeFind)&&!Exact(fakeFind));Check(!Exact(Method(shader,mod.TypeSystem.Object,mod.TypeSystem.String)));Check(!Exact(Method(shader,shader,mod.TypeSystem.Int32)));Check(!Exact(instance));Check(!Candidate(new MethodReference("NotFind",shader,shader)));
  var type=new TypeDefinition("Fixture","Owner",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(type);
  var m=new MethodDefinition("Body",MethodAttributes.Static|MethodAttributes.Public,mod.TypeSystem.Void);type.Methods.Add(m);var il=m.Body.GetILProcessor();
  const string a="Hidden/Post FX/Fixture",b="Hidden/Post FX/Unused";
  il.Append(il.Create(OpCodes.Ldstr,a));il.Append(il.Create(OpCodes.Call,find));il.Append(il.Create(OpCodes.Pop));
  il.Append(il.Create(OpCodes.Ldstr,"hidden/post fx/fixture"));il.Append(il.Create(OpCodes.Call,find));il.Append(il.Create(OpCodes.Pop));
  il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Call,find));il.Append(il.Create(OpCodes.Pop));
  var t=il.Create(OpCodes.Call,find);il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Br,t));il.Append(il.Create(OpCodes.Ldstr,a));il.Append(t);il.Append(il.Create(OpCodes.Pop));
  il.Append(il.Create(OpCodes.Ldftn,find));il.Append(il.Create(OpCodes.Pop));
  il.Append(il.Create(OpCodes.Ldstr,a));il.Append(il.Create(OpCodes.Call,fakeFind));il.Append(il.Create(OpCodes.Pop));
  il.Append(il.Create(OpCodes.Ldstr,a));il.Append(il.Create(OpCodes.Callvirt,find));il.Append(il.Create(OpCodes.Pop));
  il.Append(il.Create(OpCodes.Ldstr,b));il.Append(il.Create(OpCodes.Pop));il.Append(il.Create(OpCodes.Ret));
  var q=Census(mod,new HashSet<string>(new[]{a,b},StringComparer.Ordinal));
  Check(((int[])q["site_counts"]).SequenceEqual(new[]{4,1,0,1,1}));Check(((int[])q["argument_counts"]).SequenceEqual(new[]{1,1,2}));Check((int)q["distinct_vendor_targets_called"]==1);Check((int)q["target_literal_sites_any_context"]==5);Check((int)q["distinct_vendor_targets_literal_any_context"]==2);Check(!(bool)q["runtime_shader_binding_verified"]&&!(bool)q["original_assembly_executed"]);Need(passed==12);
  Console.WriteLine("GT_POSTFX_MANAGED_FIND_CONTROLS_PASS="+passed);
 }
 static string Fingerprint(string p){using var s=File.OpenRead(p);return Convert.ToHexString(SHA256.HashData(s)).ToLowerInvariant();}
 static int Main(string[] args){try{
  if(args.Length==1&&args[0]=="--selftest"){Tests();return 0;}
  Need(args.Length==3&&new FileInfo(args[0]).Length==Size&&Fingerprint(args[0])==Sha);
  var names=JsonSerializer.Deserialize<string[]>(File.ReadAllText(args[1]))??throw new InvalidOperationException();
  var set=new HashSet<string>(names,StringComparer.Ordinal);Need(names.Length==14&&set.Count==14&&set.All(n=>n.StartsWith("Hidden/Post FX/",StringComparison.Ordinal)&&n.Length<=1024&&!n.Contains('\r')&&!n.Contains('\n')&&!n.Contains('\0')));
  Dictionary<string,object> q;using(var mod=ModuleDefinition.ReadModule(args[0],new ReaderParameters{ReadSymbols=false})){q=Census(mod,set);}
  Need(Fingerprint(args[0])==Sha);q["source_rehashed"]=true;q["source_bytes"]=Size;q["vendor_names_from_pinned_public_blobs"]=true;
  string json=JsonSerializer.Serialize(q);using(var f=new FileStream(args[2],FileMode.CreateNew,FileAccess.Write))using(var w=new StreamWriter(f))w.WriteLine(json);
  Console.WriteLine("GT_POSTFX_MANAGED_FIND "+json);return 0;
 }catch(Exception e){Console.WriteLine("GT_POSTFX_MANAGED_FIND_INCONCLUSIVE="+e.GetType().Name);return 2;}}
}
