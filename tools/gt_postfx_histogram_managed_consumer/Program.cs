// Static CIL analysis. No original assembly execution, private identifiers or IL output.
using System.Security.Cryptography;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;
internal static class Program {
 const string Sha="0a6f0527856a9ce538d8d4217358b467c58fdcfad95e0ebebf9588c48f24f72e";
 const string Resource="Shaders/EyeHistogram",Gather="KEyeHistogram",Clear="KEyeHistogramClear";
 static void Need(bool x){if(!x)throw new InvalidOperationException("contract");}
 static bool U(TypeReference t,string name)=>t.FullName=="UnityEngine."+name&&t.Scope?.Name is "UnityEngine.CoreModule" or "UnityEngine" or "UnityEngine.dll";
 static bool Sig(MethodReference r,params string[] ps)=>r.Parameters.Select(p=>p.ParameterType.FullName).SequenceEqual(ps);
 static bool Call(Instruction i)=>i.OpCode.Code is Code.Call or Code.Callvirt;
 static bool GenericLoad(Instruction i)=>i.OpCode.Code==Code.Call&&i.Operand is GenericInstanceMethod g&&g.GenericArguments.Count==1&&U(g.GenericArguments[0],"ComputeShader")&&U(g.DeclaringType,"Resources")&&g.Name=="Load"&&!g.HasThis&&g.ElementMethod.GenericParameters.Count==1&&g.ElementMethod.ReturnType is GenericParameter p&&p.Type==GenericParameterType.Method&&p.Position==0&&Sig(g.ElementMethod,"System.String");
 static bool NonGenericLoad(Instruction i)=>i.OpCode.Code==Code.Call&&i.Operand is MethodReference m&&m is not GenericInstanceMethod&&U(m.DeclaringType,"Resources")&&m.Name=="Load"&&!m.HasThis&&U(m.ReturnType,"Object")&&Sig(m,"System.String","System.Type");
 static bool Token(Instruction i)=>i.OpCode.Code==Code.Ldtoken&&i.Operand is TypeReference t&&U(t,"ComputeShader");
 static bool Handle(Instruction i)=>i.OpCode.Code==Code.Call&&i.Operand is MethodReference m&&!m.HasThis&&m.DeclaringType.FullName=="System.Type"&&m.DeclaringType.Scope?.Name is "mscorlib" or "System.Runtime" or "System.Private.CoreLib"&&m.Name=="GetTypeFromHandle"&&m.ReturnType.FullName=="System.Type"&&Sig(m,"System.RuntimeTypeHandle");
 static IEnumerable<TypeDefinition> Types(TypeDefinition t){yield return t;foreach(var n in t.NestedTypes)foreach(var x in Types(n))yield return x;}
 static HashSet<Instruction> Targets(MethodDefinition m){var s=new HashSet<Instruction>();foreach(var i in m.Body.Instructions){if(i.Operand is Instruction t)s.Add(t);if(i.Operand is Instruction[] ts)foreach(var x in ts)s.Add(x);}return s;}
 static bool Chain(MethodDefinition m,HashSet<Instruction> ts,int first,int last){if(m.Body.HasExceptionHandlers||first<0||last>=m.Body.Instructions.Count||first>last)return false;for(int j=first+1;j<=last;j++)if(ts.Contains(m.Body.Instructions[j]))return false;return true;}
 static int LiteralKind(string? s)=>s==Resource?0:s is not null&&StringComparer.OrdinalIgnoreCase.Equals(s,Resource)?1:s=="EyeHistogram"?2:s==Gather?3:s==Clear?4:-1;
 static int Load(MethodDefinition m,HashSet<Instruction> ts,int j){var il=m.Body.Instructions;int first=GenericLoad(il[j])?j-1:NonGenericLoad(il[j])&&j>=3&&Token(il[j-2])&&Handle(il[j-1])?j-3:-1;return first>=0&&Chain(m,ts,first,j)&&il[first].OpCode.Code==Code.Ldstr?LiteralKind(il[first].Operand as string):-1;}
 static int Int(Instruction i)=>i.OpCode.Code switch{Code.Ldc_I4=>i.Operand is int x?x:int.MinValue,Code.Ldc_I4_S=>i.Operand is sbyte y?y:int.MinValue,Code.Ldc_I4_0=>0,Code.Ldc_I4_1=>1,Code.Ldc_I4_2=>2,Code.Ldc_I4_3=>3,Code.Ldc_I4_4=>4,Code.Ldc_I4_5=>5,Code.Ldc_I4_6=>6,Code.Ldc_I4_7=>7,Code.Ldc_I4_8=>8,_=>int.MinValue};
 static readonly string[] ApiColumns={"find_gather_literal","find_clear_literal","find_other_literal","find_unknown","dispatch","dispatch_indirect","set_buffer","set_texture","set_vector","other_compute_call","buffer_set_data","buffer_set_counter_value","buffer_get_data","buffer_release_or_dispose","buffer_constructor","new_uint_or_int_array_64"};
 static int Api(MethodDefinition m,HashSet<Instruction> ts,int j){
  var il=m.Body.Instructions;var i=il[j];
  if(i.OpCode.Code==Code.Newarr&&i.Operand is TypeReference t&&(t.MetadataType is MetadataType.Int32 or MetadataType.UInt32)&&Chain(m,ts,j-1,j)&&Int(il[j-1])==64)return 15;
  if(i.OpCode.Code==Code.Newobj&&i.Operand is MethodReference ctor&&U(ctor.DeclaringType,"ComputeBuffer")&&ctor.Name==".ctor"&&ctor.HasThis)return 14;
  if(!Call(i)||i.Operand is not MethodReference r||!r.HasThis)return -1;
  if(U(r.DeclaringType,"ComputeShader")){
   if(r.Name=="FindKernel"&&r.ReturnType.FullName=="System.Int32"&&Sig(r,"System.String")){
    string? s=Chain(m,ts,j-1,j)&&il[j-1].OpCode.Code==Code.Ldstr?il[j-1].Operand as string:null;
    return s==Gather?0:s==Clear?1:s is not null?2:3;
   }
   if(r.Name=="Dispatch"&&r.ReturnType.FullName=="System.Void"&&Sig(r,"System.Int32","System.Int32","System.Int32","System.Int32"))return 4;
   if(r.Name=="DispatchIndirect"&&r.ReturnType.FullName=="System.Void")return 5;
   if(r.ReturnType.FullName=="System.Void"&&r.Name=="SetBuffer")return 6;
   if(r.ReturnType.FullName=="System.Void"&&r.Name=="SetTexture")return 7;
   if(r.ReturnType.FullName=="System.Void"&&r.Name=="SetVector")return 8;
   return 9;
  }
  if(U(r.DeclaringType,"ComputeBuffer")&&r.ReturnType.FullName=="System.Void"){
   if(r.Name=="SetData")return 10;
   if(r.Name=="SetCounterValue"&&Sig(r,"System.UInt32"))return 11;
   if(r.Name=="GetData")return 12;
   if((r.Name=="Release"||r.Name=="Dispose")&&r.Parameters.Count==0)return 13;
  }
  return -1;
 }
 static int Store(MethodDefinition m,HashSet<Instruction> ts,int j,ModuleDefinition mod){
  var il=m.Body.Instructions;int k=j+1;
  if(k<il.Count&&il[k].OpCode.Code==Code.Castclass&&il[k].Operand is TypeReference t&&U(t,"ComputeShader"))k++;
  if(!Chain(m,ts,j,k))return 4;
  var ins=il[k];if(ins.OpCode.Code is Code.Stfld or Code.Stsfld&&ins.Operand is FieldDefinition f&&f.Module==mod&&U(f.FieldType,"ComputeShader"))return 0;
  if(ins.OpCode.Code is Code.Stloc or Code.Stloc_S or Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3)return 1;
  if(ins.OpCode.Code==Code.Ret&&U(m.ReturnType,"ComputeShader"))return 2;
  return 3;
 }
 static Dictionary<string,object> Scan(ModuleDefinition mod){
  var literals=new int[5];var global=new int[ApiColumns.Length];var local=new int[ApiColumns.Length];var typed=new int[ApiColumns.Length];var stores=new int[5];
  var owners=new HashSet<MethodDefinition>();var types=new HashSet<TypeDefinition>();var typedLoads=new HashSet<MethodDefinition>();int methods=0,insns=0,loads=0,folded=0;
  var all=mod.Types.SelectMany(Types).SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
  foreach(var m in all){Need(++methods<=200000);var il=m.Body.Instructions;var ts=Targets(m);
   for(int j=0;j<il.Count;j++){Need(++insns<=10000000);var i=il[j];
    if(i.OpCode.Code==Code.Ldstr&&i.Operand is string s){int kind=LiteralKind(s);if(kind>=0){literals[kind]++;owners.Add(m);types.Add(m.DeclaringType);}}
    int k=Load(m,ts,j);if(k==0){loads++;typedLoads.Add(m);stores[Store(m,ts,j,mod)]++;}else if(k==1)folded++;
    int api=Api(m,ts,j);if(api>=0)global[api]++;
   }
  }
  int typeBodies=0,localBodies=0,typedBodies=0;
  foreach(var m in all){bool a=types.Contains(m.DeclaringType),b=owners.Contains(m),c=typedLoads.Contains(m);if(a)typeBodies++;if(b)localBodies++;if(c)typedBodies++;
   if(!a&&!b&&!c)continue;
   var ts=Targets(m);for(int j=0;j<m.Body.Instructions.Count;j++){int k=Api(m,ts,j);if(k<0)continue;if(a)typed[k]++;if(b)local[k]++;}
  }
  Need(stores.Sum()==loads&&loads<=literals[0]&&folded<=literals[1]&&typedLoads.IsSubsetOf(owners)&&localBodies<=typeBodies&&typedBodies<=localBodies&&local.Zip(typed).All(x=>x.First<=x.Second)&&typed.Zip(global).All(x=>x.First<=x.Second));
  return new(){["status"]="OBSERVED_ORIGINAL_POSTFX_HISTOGRAM_MANAGED_CONSUMER",["method_bodies"]=methods,["instruction_count"]=insns,["literal_columns"]=new[]{"exact_resource","case_only_resource","bare_asset","gather_name","clear_name"},["literal_counts"]=literals,["exact_typed_resource_loads"]=loads,["case_only_typed_resource_loads"]=folded,["typed_load_store_columns"]=new[]{"same_module_compute_field","local_store","compute_return","other","control_boundary"},["typed_load_store_counts"]=stores,["literal_owner_methods"]=owners.Count,["literal_owner_types"]=types.Count,["literal_owner_type_method_bodies"]=typeBodies,["typed_load_owner_methods"]=typedLoads.Count,["api_columns"]=ApiColumns,["global_api_counts"]=global,["literal_owner_method_api_counts"]=local,["literal_owner_type_api_counts"]=typed,["receiver_dataflow_verified"]=false,["buffer_zero_content_verified"]=false,["clear_before_dispatch_verified"]=false,["original_assembly_executed"]=false,["runtime_verified"]=false,["production"]=false,["device"]=false,["XAPK"]=false};
 }
 static void Tests(){
  using var mod=ModuleDefinition.CreateModule("fixture",ModuleKind.Dll);
  var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(0,0));var wrong=new AssemblyNameReference("Fixture",new Version(0,0));
  var cs=new TypeReference("UnityEngine","ComputeShader",mod,scope);var cb=new TypeReference("UnityEngine","ComputeBuffer",mod,scope);var fake=new TypeReference("UnityEngine","ComputeBuffer",mod,wrong);var res=new TypeReference("UnityEngine","Resources",mod,scope);
  var owner=new TypeDefinition("Fixture","Owner",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(owner);
  var field=new FieldDefinition("field",FieldAttributes.Static,cs);owner.Fields.Add(field);
  var m=new MethodDefinition("Body",MethodAttributes.Static|MethodAttributes.Public,mod.TypeSystem.Void);owner.Methods.Add(m);
  var generic=new MethodReference("Load",mod.TypeSystem.Void,res);var gp=new GenericParameter("T",generic);generic.GenericParameters.Add(gp);generic.ReturnType=gp;generic.Parameters.Add(new ParameterDefinition(mod.TypeSystem.String));
  var load=new GenericInstanceMethod(generic);load.GenericArguments.Add(cs);
  MethodReference MR(TypeReference decl,string name,TypeReference ret,params TypeReference[] args){var r=new MethodReference(name,ret,decl){HasThis=true};foreach(var t in args)r.Parameters.Add(new ParameterDefinition(t));return r;}
  var find=MR(cs,"FindKernel",mod.TypeSystem.Int32,mod.TypeSystem.String);var set=MR(cb,"SetData",mod.TypeSystem.Void,new ArrayType(mod.TypeSystem.UInt32));var bad=MR(fake,"SetData",mod.TypeSystem.Void,new ArrayType(mod.TypeSystem.UInt32));
  var il=m.Body.GetILProcessor();il.Append(il.Create(OpCodes.Ldstr,Resource));il.Append(il.Create(OpCodes.Call,load));il.Append(il.Create(OpCodes.Stsfld,field));
  il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Ldstr,Gather));il.Append(il.Create(OpCodes.Callvirt,find));il.Append(il.Create(OpCodes.Pop));
  il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Ldstr,Clear));il.Append(il.Create(OpCodes.Callvirt,find));il.Append(il.Create(OpCodes.Pop));
  il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Ldc_I4_S,(sbyte)64));il.Append(il.Create(OpCodes.Newarr,mod.TypeSystem.UInt32));il.Append(il.Create(OpCodes.Callvirt,set));
  il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Callvirt,bad));il.Append(il.Create(OpCodes.Ret));
  int n=0;void Check(bool x){Need(x);n++;}
  Check(GenericLoad(m.Body.Instructions[1]));Check(Load(m,Targets(m),1)==0);Check(Store(m,Targets(m),1,mod)==0);Check(Load(m,new HashSet<Instruction>{m.Body.Instructions[1]},1)==-1);
  Check(Api(m,Targets(m),5)==0);Check(Api(m,Targets(m),9)==1);Check(Api(m,Targets(m),13)==15);Check(Api(m,Targets(m),14)==10);Check(Api(m,Targets(m),17)==-1);
  var q=Scan(mod);Check(((int[])q["literal_counts"]).SequenceEqual(new[]{1,0,0,1,1}));Check((int)q["exact_typed_resource_loads"]==1&&((int[])q["typed_load_store_counts"])[0]==1);
  Check(((int[])q["literal_owner_type_api_counts"])[10]==1&&((int[])q["literal_owner_type_api_counts"])[15]==1);
  Check(!(bool)q["buffer_zero_content_verified"]&&!(bool)q["receiver_dataflow_verified"]);Need(n==13);Console.WriteLine("GT_POSTFX_HISTOGRAM_MANAGED_CONTROLS_PASS="+n);
 }
 static string Fingerprint(string p){using var s=File.OpenRead(p);return Convert.ToHexString(SHA256.HashData(s)).ToLowerInvariant();}
 static int Main(string[] args){try{
  if(args.Length==1&&args[0]=="--selftest"){Tests();return 0;}
  Need(args.Length==2&&new FileInfo(args[0]).Length==3211776&&Fingerprint(args[0])==Sha);
  Dictionary<string,object> q;using(var mod=ModuleDefinition.ReadModule(args[0],new ReaderParameters{ReadSymbols=false})){q=Scan(mod);}
  Need(Fingerprint(args[0])==Sha);q["source_rehashed"]=true;q["source_bytes"]=3211776;
  string json=JsonSerializer.Serialize(q);using(var f=new FileStream(args[1],FileMode.CreateNew,FileAccess.Write))using(var w=new StreamWriter(f))w.WriteLine(json);
  Console.WriteLine("GT_POSTFX_HISTOGRAM_MANAGED "+json);return 0;
 }catch(Exception e){Console.WriteLine("GT_POSTFX_HISTOGRAM_MANAGED_INCONCLUSIVE="+e.GetType().Name);return 2;}}
}
