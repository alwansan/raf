// Count-only static IL. Strict adjacent producers, not full stack/receiver flow.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;
internal static class Program
{
 const string Target="Hidden/BilateralBlur";
 static readonly string[] EngineTypes={"UnityEngine.Shader","UnityEngine.Material","UnityEngine.Graphics","UnityEngine.Rendering.CommandBuffer","UnityEngine.Texture","UnityEngine.RenderTexture"};
 static void Need(bool b){if(!b)throw new InvalidOperationException("pass_consumer_contract");}
 static bool Bound(TypeReference t,Dictionary<string,HashSet<string>> owners)
 {
  return t is not TypeSpecification&&t.Scope is AssemblyNameReference a&&owners.TryGetValue(t.FullName,out var ids)&&ids.Count==1&&ids.Contains(a.FullName);
 }
 static bool T(TypeReference t,string n,Dictionary<string,HashSet<string>> o)=>t.FullName==n&&Bound(t,o);
 static bool I32(TypeReference t)=>t.FullName=="System.Int32"&&t.MetadataType==MetadataType.Int32;
 static bool Str(TypeReference t)=>t.FullName=="System.String"&&t.MetadataType==MetadataType.String;
 static bool Plain(MethodReference r)=>r is not GenericInstanceMethod&&!r.HasGenericParameters&&!r.ExplicitThis&&r.CallingConvention==MethodCallingConvention.Default;
 static bool Find(MethodReference r,Dictionary<string,HashSet<string>> o)=>Plain(r)&&!r.HasThis&&r.Name=="Find"&&T(r.DeclaringType,EngineTypes[0],o)&&T(r.ReturnType,EngineTypes[0],o)&&r.Parameters.Count==1&&Str(r.Parameters[0].ParameterType);
 static bool MaterialCtor(MethodReference r,Dictionary<string,HashSet<string>> o)=>Plain(r)&&r.HasThis&&r.Name==".ctor"&&T(r.DeclaringType,EngineTypes[1],o)&&r.ReturnType.MetadataType==MetadataType.Void&&r.Parameters.Count==1&&T(r.Parameters[0].ParameterType,EngineTypes[0],o);
 static HashSet<Instruction> Targets(MethodDefinition m)
 {
  var s=new HashSet<Instruction>();foreach(var i in m.Body.Instructions){if(i.Operand is Instruction a)s.Add(a);if(i.Operand is Instruction[] b)foreach(var x in b)s.Add(x);}return s;
 }
 static bool Adjacent(MethodDefinition m,HashSet<Instruction> t,int from,int to)
 {
  var il=m.Body.Instructions;
  if(from<0||to>=il.Count||to<=from||m.Body.HasExceptionHandlers)return false;
  for(int j=from+1;j<=to;j++)if(t.Contains(il[j]))return false;
  return true;
 }
 static int? Constant(Instruction i)=>i.OpCode.Code switch
 {
  Code.Ldc_I4_M1=>-1,Code.Ldc_I4_0=>0,Code.Ldc_I4_1=>1,Code.Ldc_I4_2=>2,Code.Ldc_I4_3=>3,Code.Ldc_I4_4=>4,
  Code.Ldc_I4_5=>5,Code.Ldc_I4_6=>6,Code.Ldc_I4_7=>7,Code.Ldc_I4_8=>8,
  Code.Ldc_I4 when i.Operand is int x=>x,Code.Ldc_I4_S when i.Operand is sbyte b=>(int)b,_=>null
 };
 static FieldDefinition? Field(Instruction i,ModuleDefinition mod,Dictionary<string,HashSet<string>> o,string type,bool load)
 {
  var code=i.OpCode.Code;
  if(load?(code is not (Code.Ldfld or Code.Ldsfld)):(code is not (Code.Stfld or Code.Stsfld)))return null;
  if(i.Operand is not FieldDefinition f||f.Module!=mod||!T(f.FieldType,type,o))return null;
  return f.IsStatic==(code is Code.Ldsfld or Code.Stsfld)?f:null;
 }
 // Categories partition the immediate result consumer. Store identity only;
 // an instance receiver or runtime value is deliberately not admitted.
 static int Consumer(MethodDefinition m,HashSet<Instruction> ts,int pos,ModuleDefinition mod,Dictionary<string,HashSet<string>> o,string type)
 {
  var il=m.Body.Instructions;if(!Adjacent(m,ts,pos,pos+1))return 6;
  var i=il[pos+1];
  if(type==EngineTypes[0]&&i.OpCode.Code==Code.Newobj&&i.Operand is MethodReference r&&MaterialCtor(r,o))return 0;
  if(Field(i,mod,o,type,false)!=null)return 1;
  if(i.OpCode.Code is Code.Stloc or Code.Stloc_S or Code.Stloc_0 or Code.Stloc_1 or Code.Stloc_2 or Code.Stloc_3)return 2;
  if(i.OpCode.Code==Code.Ret&&T(m.ReturnType,type,o))return 3;
  if(i.OpCode.Code==Code.Pop)return 4;
  return 5;
 }
 // Restricted API shape: last argument is explicit int pass, immediately
 // preceded by Material for Blit; other overloads are separately unadmitted.
 static int PassApi(MethodReference r,Dictionary<string,HashSet<string>> o)
 {
  if(!Plain(r)||r.Parameters.Count==0||!I32(r.Parameters[^1].ParameterType))return -1;
  if(r.Name=="SetPass"&&r.HasThis&&T(r.DeclaringType,EngineTypes[1],o)&&r.Parameters.Count==1&&r.ReturnType.MetadataType==MetadataType.Boolean)return 0;
  if(r.Name!="Blit"||r.ReturnType.MetadataType!=MetadataType.Void||r.Parameters.Count<3||!T(r.Parameters[^2].ParameterType,EngineTypes[1],o))return -1;
  if(!r.HasThis&&T(r.DeclaringType,EngineTypes[2],o))return 1;
  if(r.HasThis&&T(r.DeclaringType,EngineTypes[3],o))return 2;
  return -1;
 }
 static bool ValidCall(Instruction i,MethodReference r)=>i.OpCode.Code==Code.Call||(i.OpCode.Code==Code.Callvirt&&r.HasThis);
 static bool Candidate(MethodReference r)=>r.Name=="SetPass"&&r.DeclaringType.FullName==EngineTypes[1]||r.Name=="Blit"&&(r.DeclaringType.FullName==EngineTypes[2]||r.DeclaringType.FullName==EngineTypes[3]);
 static object Census(ModuleDefinition mod,Dictionary<string,HashSet<string>> o)
 {
  var methods=mod.GetTypes().SelectMany(t=>t.Methods).ToArray();
  int bodies=0,ins=0,lits=0,direct=0,ctor=0;
  var owners=new HashSet<TypeDefinition>();var originMethods=new HashSet<MethodDefinition>();
  var shaderFields=new HashSet<FieldDefinition>();var materialFields=new HashSet<FieldDefinition>();
  var consumers=new int[7];var materialConsumers=new int[7];
  foreach(var m in methods)
  {
   if(!m.HasBody)continue;bodies++;var il=m.Body.Instructions;var ts=Targets(m);
   for(int j=0;j<il.Count;j++)
   {
    Need(++ins<=10000000);
    if(il[j].OpCode.Code!=Code.Ldstr||il[j].Operand is not string v||v!=Target)continue;
    lits++;owners.Add(m.DeclaringType);originMethods.Add(m);
    if(!Adjacent(m,ts,j,j+1)||il[j+1].OpCode.Code!=Code.Call||il[j+1].Operand is not MethodReference r||!Find(r,o))continue;
    direct++;int c=Consumer(m,ts,j+1,mod,o,EngineTypes[0]);consumers[c]++;
    if(c==1)shaderFields.Add(Field(il[j+2],mod,o,EngineTypes[0],false)!);
    if(c==0)
    {
     ctor++;int k=Consumer(m,ts,j+2,mod,o,EngineTypes[1]);materialConsumers[k]++;
     if(k==1)materialFields.Add(Field(il[j+3],mod,o,EngineTypes[1],false)!);
    }
   }
  }
  // Exact definition identity only, not proof of field contents or receiver.
  int shaderLoads=0,shaderLoadCtor=0;var ctorConsumers=new int[7];
  foreach(var m in methods.Where(x=>x.HasBody))
  {
   var il=m.Body.Instructions;var ts=Targets(m);
   for(int j=0;j<il.Count;j++)
   {
    var f=Field(il[j],mod,o,EngineTypes[0],true);
    if(f==null||!shaderFields.Contains(f))continue;
    shaderLoads++;
    if(!Adjacent(m,ts,j,j+1)||il[j+1].OpCode.Code!=Code.Newobj||il[j+1].Operand is not MethodReference r||!MaterialCtor(r,o))continue;
    shaderLoadCtor++;int k=Consumer(m,ts,j+1,mod,o,EngineTypes[1]);ctorConsumers[k]++;
    if(k==1)materialFields.Add(Field(il[j+2],mod,o,EngineTypes[1],false)!);
   }
  }
  var passCalls=new int[3];var literalPass=new int[3];var pass12=new int[3];var passAll=new int[3];
  var ownerCalls=new int[3];var owner12=new int[3];var joinedFields=new int[3];var joined12=new int[3];var otherPass=new int[3];var joinedOther=new int[3];
  int unadmitted=0,materialLoads=0,materialStores=0;
  foreach(var m in methods.Where(x=>x.HasBody))
  {
   var il=m.Body.Instructions;var ts=Targets(m);
   for(int j=0;j<il.Count;j++)
   {
    var f=Field(il[j],mod,o,EngineTypes[1],true);if(f!=null&&materialFields.Contains(f))materialLoads++;
    f=Field(il[j],mod,o,EngineTypes[1],false);if(f!=null&&materialFields.Contains(f))materialStores++;
    if(il[j].Operand is not MethodReference r||!Candidate(r)||il[j].OpCode.Code is not (Code.Call or Code.Callvirt))continue;
    int cat=PassApi(r,o);if(cat<0||!ValidCall(il[j],r)){unadmitted++;continue;}
    passCalls[cat]++;bool owner=owners.Contains(m.DeclaringType);if(owner)ownerCalls[cat]++;
    if(!Adjacent(m,ts,j-1,j))continue;
    int? k=Constant(il[j-1]);if(k==null)continue;
    literalPass[cat]++;
    if(k==12){pass12[cat]++;if(owner)owner12[cat]++;}
    else if(k==-1)passAll[cat]++;
    else otherPass[cat]++;
    if(!Adjacent(m,ts,j-2,j))continue;
    var mf=Field(il[j-2],mod,o,EngineTypes[1],true);
    if(mf==null||!materialFields.Contains(mf))continue;
    joinedFields[cat]++;if(k==12)joined12[cat]++;else joinedOther[cat]++;
   }
  }
  return new {status="OBSERVED_BILATERALBLUR_MANAGED_PASS_CONSUMER",methods=methods.Length,bodies,instructions=ins,
   target_literal_sites=lits,target_owner_types=owners.Count,target_literal_methods=originMethods.Count,exact_find_literal_arguments=direct,
   consumer_columns=new[]{"material_ctor","exact_field_store","local_store","return","discard","other","control_boundary"},
   shader_result_consumers=consumers,direct_material_constructor_sites=ctor,direct_material_result_consumers=materialConsumers,
   shader_field_definitions=shaderFields.Count,shader_field_load_sites=shaderLoads,shader_field_adjacent_material_constructors=shaderLoadCtor,
   shader_field_constructor_consumers=ctorConsumers,material_field_definitions=materialFields.Count,material_field_load_sites=materialLoads,material_field_store_sites=materialStores,
   pass_api_columns=new[]{"material_set_pass","graphics_blit","command_buffer_blit"},pass_api_admitted_calls=passCalls,pass_api_unadmitted_candidate_calls=unadmitted,
   pass_literal_calls=literalPass,pass12_literal_calls=pass12,pass_all_minus1_literal_calls=passAll,other_literal_pass_calls=otherPass,
   owner_type_pass_calls=ownerCalls,owner_type_pass12_literals=owner12,exact_field_operand_literal_pass_candidates=joinedFields,exact_field_operand_pass12_candidates=joined12,exact_field_operand_other_pass_candidates=joinedOther,
   actual_field_contents_verified=false,full_stack_dataflow_verified=false,method_signature_resolution_verified=false,runtime_pass_selection_verified=false,scene_association_verified=false,private_names_or_IL_exported=false,production=false,game=false,device=false,XAPK=false};
 }
 static void Selftest()
 {
  using var mod=ModuleDefinition.CreateModule("Fixture",ModuleKind.Dll);
  var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));var other=new AssemblyNameReference("UnityEngine.CoreModule",new Version(2,0));
  var o=EngineTypes.ToDictionary(t=>t,t=>new HashSet<string>{scope.FullName});
  TypeReference Tr(string n,AssemblyNameReference? a=null){int j=n.LastIndexOf('.');return new TypeReference(n[..j],n[(j+1)..],mod,a??scope);}
  var sh=Tr(EngineTypes[0]);var mat=Tr(EngineTypes[1]);var gfx=Tr(EngineTypes[2]);
  MethodReference Mr(string n,TypeReference decl,TypeReference ret,bool instance,params TypeReference[] args)
  {var r=new MethodReference(n,ret,decl){HasThis=instance};foreach(var x in args)r.Parameters.Add(new ParameterDefinition(x));return r;}
  var find=Mr("Find",sh,sh,false,mod.TypeSystem.String);
  var ctor=Mr(".ctor",mat,mod.TypeSystem.Void,true,sh);
  var set=Mr("SetPass",mat,mod.TypeSystem.Boolean,true,mod.TypeSystem.Int32);
  var blit=Mr("Blit",gfx,mod.TypeSystem.Void,false,Tr(EngineTypes[4]),Tr(EngineTypes[5]),mat,mod.TypeSystem.Int32);
  int n=0;void Check(bool b){Need(b);n++;}
  Check(Find(find,o));Check(!Find(Mr("Find",Tr(EngineTypes[0],other),sh,false,mod.TypeSystem.String),o));
  Check(MaterialCtor(ctor,o));Check(!MaterialCtor(Mr(".ctor",mat,mod.TypeSystem.Void,true,mod.TypeSystem.String),o));
  Check(PassApi(set,o)==0);Check(PassApi(blit,o)==1);
  Check(PassApi(Mr("Blit",gfx,mod.TypeSystem.Void,false,Tr(EngineTypes[4]),Tr(EngineTypes[5]),mod.TypeSystem.Int32),o)==-1);
  Check(Constant(Instruction.Create(OpCodes.Ldc_I4_S,(sbyte)12))==12);Check(Constant(Instruction.Create(OpCodes.Ldc_I4_M1))==-1);Check(Constant(Instruction.Create(OpCodes.Ldloc_0))==null);
  var type=new TypeDefinition("Fixture","Owner",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(type);
  var sf=new FieldDefinition("S",FieldAttributes.Static,sh);var mf=new FieldDefinition("M",FieldAttributes.Static,mat);type.Fields.Add(sf);type.Fields.Add(mf);
  var m=new MethodDefinition("Init",MethodAttributes.Static|MethodAttributes.Public,mod.TypeSystem.Void);type.Methods.Add(m);var il=m.Body.GetILProcessor();
  il.Append(il.Create(OpCodes.Ldstr,Target));il.Append(il.Create(OpCodes.Call,find));il.Append(il.Create(OpCodes.Stsfld,sf));
  il.Append(il.Create(OpCodes.Ldsfld,sf));il.Append(il.Create(OpCodes.Newobj,ctor));il.Append(il.Create(OpCodes.Stsfld,mf));
  il.Append(il.Create(OpCodes.Ldsfld,mf));il.Append(il.Create(OpCodes.Ldc_I4_S,(sbyte)12));il.Append(il.Create(OpCodes.Callvirt,set));il.Append(il.Create(OpCodes.Pop));
  il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Ldsfld,mf));il.Append(il.Create(OpCodes.Ldc_I4_M1));il.Append(il.Create(OpCodes.Call,blit));il.Append(il.Create(OpCodes.Ret));
  var q=JsonSerializer.SerializeToElement(Census(mod,o));
  int V(string key)=>q.GetProperty(key).GetInt32();
  int[] A(string key)=>q.GetProperty(key).EnumerateArray().Select(x=>x.GetInt32()).ToArray();
  Check(V("target_literal_sites")==1&&V("exact_find_literal_arguments")==1);
  Check(A("shader_result_consumers")[1]==1&&V("shader_field_definitions")==1);
  Check(V("shader_field_adjacent_material_constructors")==1&&V("material_field_definitions")==1);
  Check(A("exact_field_operand_pass12_candidates").SequenceEqual(new[]{1,0,0}));
  Check(A("exact_field_operand_other_pass_candidates").SequenceEqual(new[]{0,1,0}));
  Check(A("pass_all_minus1_literal_calls").SequenceEqual(new[]{0,1,0}));
  var wrong=new MethodDefinition("Branch",MethodAttributes.Static,mod.TypeSystem.Void);type.Methods.Add(wrong);var w=wrong.Body.GetILProcessor();var call=w.Create(OpCodes.Call,find);
  w.Append(w.Create(OpCodes.Br,call));w.Append(w.Create(OpCodes.Ldstr,Target));w.Append(call);w.Append(w.Create(OpCodes.Pop));w.Append(w.Create(OpCodes.Ret));
  var t=Targets(wrong);Check(!Adjacent(wrong,t,1,2));
  Check(Field(Instruction.Create(OpCodes.Ldsfld,sf),mod,o,EngineTypes[1],true)==null);
  Need(n==18);Console.WriteLine("GT_MANAGED_PASS_CONSUMER_CONTROLS_PASS="+n);
 }
 static int Main(string[] args)
 {
  try
  {
   if(args.Length==1&&args[0]=="--selftest"){Selftest();return 0;}
   Need(args.Length==2);var paths=Directory.GetFiles(args[0],"*.dll");Need(paths.Length==151);
   var o=EngineTypes.ToDictionary(t=>t,t=>new HashSet<string>());
   foreach(var path in paths)
   {
    using var a=AssemblyDefinition.ReadAssembly(path,new ReaderParameters{ReadSymbols=false,InMemory=true});Need(a.Modules.Count==1);
    if(a.Name.Name!="UnityEngine"&&!a.Name.Name.StartsWith("UnityEngine.",StringComparison.Ordinal))continue;
    foreach(var t in a.MainModule.GetTypes())if(o.TryGetValue(t.FullName,out var ids))Need(ids.Add(a.Name.FullName));
   }
   using var game=AssemblyDefinition.ReadAssembly(Path.Combine(args[0],"Assembly-CSharp.dll"),new ReaderParameters{ReadSymbols=false,InMemory=true});
   Need(game.Name.Name=="Assembly-CSharp"&&game.Modules.Count==1);
   var report=new {providers_read=paths.Length,target_type_definition_counts=EngineTypes.Select(t=>o[t].Count).ToArray(),observed=Census(game.MainModule,o)};
   using var outp=new FileStream(args[1],FileMode.CreateNew);JsonSerializer.Serialize(outp,report);
   return 0;
  }
  catch{Console.Error.WriteLine("GT_MANAGED_PASS_CONSUMER_INCONCLUSIVE");return 2;}
 }
}
