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

 // Bounded normal-control-flow provenance. No exceptional edges, alias or
 // interprocedural field content claim. Tokens denote static producer sites.
 // Legacy mode is used ONLY for exact replay of the preceding partial result.
 static bool LegacyArity=false;
 sealed class FlowFault : Exception
 {
  public readonly int Reason;
  public FlowFault(int reason){Reason=reason;}
 }
 static void FlowNeed(bool value,int reason){if(!value)throw new FlowFault(reason);}
 static readonly string[] RejectionColumns={"solved","exception_handlers","method_or_iteration_budget","argument_mutation_or_address","unsupported_control_flow","unsupported_stack_arity","stack_shape_or_bound","other_contract","invalid_operand","unresolved_lookup"};
 static bool InspectBindings=false;
 static bool InspectSources=false;
 static bool InspectResources=false;
 static bool InspectDimensions=false;
 static bool InspectCameraReceivers=false;
 static readonly string[] DimensionTypes={"UnityEngine.Camera","UnityEngine.Screen"};
 static readonly string[] ScalarColumns={"unknown","int_literal","typed_int_parameter","owner_int_field","screen_dimension_getter","camera_dimension_getter","texture_dimension_getter","other_typed_int_return","integer_expression"};
 static readonly string[] FormatColumns={"unknown","ambiguous_or_undefined","other_public_enum","Default","DefaultHDR","ARGB32","ARGBHalf","ARGBFloat","Depth","Shadowmap","RGB565","ARGB4444","ARGB1555","RGFloat","RGHalf","RFloat","RHalf","R8","ARGBInt","RGInt","RInt","BGRA32","RGB111110Float","RG32","RGBAUShort","RG16","BGRA10101010_XR","BGR101010_XR","R16"};
 static readonly string[] ResourceTypes={"UnityEngine.Object","UnityEngine.MonoBehaviour","UnityEngine.RenderTextureFormat","UnityEngine.RenderTextureReadWrite","UnityEngine.RenderTextureDescriptor","UnityEngine.FilterMode","UnityEngine.TextureWrapMode","UnityEngine.Rendering.TextureDimension","UnityEngine.Experimental.Rendering.GraphicsFormat","UnityEngine.Rendering.RenderTargetIdentifier"};
 static readonly string[] MoreTextureTypes={"UnityEngine.Texture2D","UnityEngine.Texture3D","UnityEngine.Cubemap","UnityEngine.Texture2DArray","UnityEngine.CubemapArray","UnityEngine.CustomRenderTexture"};
 enum K {Unknown,This,Target,Shader,Material,Field,Int,LiteralString,PropertyId,IntField,TextureArg,TextureField,TextureTemporary,TextureEngineReturn,TextureGameReturn,TextureExternalReturn,TextureNew,TextureNull,ScalarArg,ScalarCall,ScalarExpression,CameraArg,CameraField,CameraReturn,CameraComponentReturn}
 readonly record struct V(K Kind,int Site=0,FieldDefinition? F=null,string? Text=null);
 sealed class Frame
 {
  public V[] Locals;
  public List<V> Stack;
  public Frame(int n){Locals=new V[n];Stack=new();}
  public Frame Copy()=>new(Locals.Length){Locals=(V[])Locals.Clone(),Stack=new(Stack)};
  public V[] Pop(int n){FlowNeed(n>=0&&Stack.Count>=n,6);var a=Stack.GetRange(Stack.Count-n,n).ToArray();Stack.RemoveRange(Stack.Count-n,n);return a;}
  public void Push(V v){FlowNeed(Stack.Count<256,6);Stack.Add(v);}
  public bool Merge(Frame b)
  {
   FlowNeed(Locals.Length==b.Locals.Length&&Stack.Count==b.Stack.Count,6);bool changed=false;
   for(int j=0;j<Locals.Length;j++)if(Locals[j]!=b.Locals[j]&&Locals[j].Kind!=K.Unknown){Locals[j]=default;changed=true;}
   for(int j=0;j<Stack.Count;j++)if(Stack[j]!=b.Stack[j]&&Stack[j].Kind!=K.Unknown){Stack[j]=default;changed=true;}
   return changed;
  }
 }
 static int Local(Instruction i,bool store)=>store?i.OpCode.Code switch
 {
  Code.Stloc_0=>0,Code.Stloc_1=>1,Code.Stloc_2=>2,Code.Stloc_3=>3,Code.Stloc or Code.Stloc_S when i.Operand is VariableDefinition v=>v.Index,_=>-1
 }:i.OpCode.Code switch
 {
  Code.Ldloc_0=>0,Code.Ldloc_1=>1,Code.Ldloc_2=>2,Code.Ldloc_3=>3,Code.Ldloc or Code.Ldloc_S when i.Operand is VariableDefinition v=>v.Index,_=>-1
 };
 static int Arg(MethodDefinition m,Instruction i)=>i.OpCode.Code switch
 {
  Code.Ldarg_0=>0,Code.Ldarg_1=>1,Code.Ldarg_2=>2,Code.Ldarg_3=>3,
  Code.Ldarg or Code.Ldarg_S when i.Operand is ParameterDefinition p=>p.Index+(m.HasThis?1:0),_=>-1
 };
 static bool Typed(V v,TypeReference t,Dictionary<string,HashSet<string>> o)=>v.Kind switch
 {
  K.Shader=>T(t,EngineTypes[0],o),K.Material or K.Field=>T(t,EngineTypes[1],o),
  K.Int or K.PropertyId or K.IntField=>I32(t),K.Target or K.LiteralString=>Str(t),
  K.ScalarArg or K.ScalarCall or K.ScalarExpression=>InspectDimensions&&I32(t),
  K.CameraArg or K.CameraField or K.CameraReturn or K.CameraComponentReturn=>InspectCameraReceivers&&T(t,"UnityEngine.Camera",o),
  K.TextureArg or K.TextureField or K.TextureTemporary or K.TextureEngineReturn or K.TextureGameReturn or K.TextureExternalReturn or K.TextureNew or K.TextureNull=>InspectSources&&TextureType(t,o),_=>false
 };
 static int Arity(string s,string prefix)
 {
  if(s==prefix+"0")return 0;
  if(LegacyArity)
  {
   FlowNeed(s.StartsWith(prefix,StringComparison.Ordinal)&&s!=prefix+"All"&&!s.StartsWith("Var",StringComparison.Ordinal),5);
   var a=s.Split('_');FlowNeed(a.Length<=3&&a.All(x=>x.StartsWith(prefix,StringComparison.Ordinal)),5);return a.Length;
  }
  // Cecil enum spelling is Popref_popi, Push1_push1 etc. Admit only
  // the documented finite stack-count tokens, not arbitrary prefixes.
  FlowNeed(prefix is "Pop" or "Push",5);
  var allowed=prefix=="Pop"?new[]{"pop1","popi","popi8","popr4","popr8","popref"}:new[]{"push1","pushi","pushi8","pushr4","pushr8","pushref"};
  var parts=s.ToLowerInvariant().Split('_');
  FlowNeed(parts.Length>=1&&parts.Length<=(prefix=="Pop"?3:2)&&parts.All(x=>allowed.Contains(x,StringComparer.Ordinal)),5);
  return parts.Length;
 }
 sealed class Events
 {
  public readonly Dictionary<string,int> Counts=new(StringComparer.Ordinal);
  public readonly HashSet<FieldDefinition> MaterialFields=new();
  public readonly HashSet<string> PropertyNames=new(StringComparer.Ordinal);
  public readonly List<(int Site,string Name,V Value)> TextureSites=new();
  public readonly List<int> Pass12Sites=new();
  public readonly List<(int Site,V Source,V Destination)> ExactBlitOperands=new();
  public readonly List<(int Site,MethodDefinition Target)> DirectOwnerCalls=new();
  public readonly List<(FieldDefinition Field,V Value)> TextureStores=new();
  public readonly List<(int Site,FieldDefinition Field,V Value)> ResourceStores=new();
  public readonly List<(int Site,Instruction Ins,MethodReference Method,V[] Args)> ResourceCalls=new();
  public readonly List<(int Site,MethodDefinition Target,V[] Args)> DimensionCalls=new();
  public readonly Dictionary<int,V[]> ScalarOperands=new();
  public readonly Dictionary<int,V> CameraGetterReceivers=new();
  public readonly Dictionary<int,V> CameraComponentReceivers=new();
  public readonly List<(int Site,FieldDefinition Field,V Value)> CameraStores=new();
  public readonly HashSet<FieldDefinition> PropertyIdFields=new();
  public void Add(string k){Counts[k]=Counts.GetValueOrDefault(k)+1;}
  public int Get(string k)=>Counts.GetValueOrDefault(k);
  public void Join(Events b){foreach(var (k,v) in b.Counts)Counts[k]=Counts.GetValueOrDefault(k)+v;MaterialFields.UnionWith(b.MaterialFields);PropertyNames.UnionWith(b.PropertyNames);PropertyIdFields.UnionWith(b.PropertyIdFields);}
 }
 static Frame Step(MethodDefinition m,int j,Frame f,HashSet<int> escaped,HashSet<FieldDefinition> candidateFields,Dictionary<string,HashSet<string>> o,Events? e)
 {
  var i=m.Body.Instructions[j];var c=i.OpCode.Code;int n=Local(i,true);
  if(n>=0)
  {
   Need(n<f.Locals.Length);var v=f.Pop(1)[0];
   f.Locals[n]=!escaped.Contains(n)&&Typed(v,m.Body.Variables[n].VariableType,o)?v:default;
   if(f.Locals[n].Kind==K.Shader)e?.Add("shader_local_stores");
   if(f.Locals[n].Kind==K.Material)e?.Add("material_local_stores");
   return f;
  }
  n=Local(i,false);
  if(n>=0)
  {
   Need(n<f.Locals.Length);var v=f.Locals[n];f.Push(v);
   if(v.Kind==K.Shader)e?.Add("shader_local_loads");
   if(v.Kind==K.Material)e?.Add("material_local_loads");
   if(v.Kind==K.Field)e?.Add("field_candidate_local_loads");
   return f;
  }
  n=Arg(m,i);
  if(n>=0)
  {
   int k=n-(m.HasThis?1:0);V v=default;
   if(n==0&&m.HasThis)v=new V(K.This);
   else if(k>=0&&k<m.Parameters.Count)
   {
    if(InspectSources&&TextureType(m.Parameters[k].ParameterType,o))v=new V(K.TextureArg,n);
    else if(InspectDimensions&&I32(m.Parameters[k].ParameterType))v=new V(K.ScalarArg,n);
    else if(InspectCameraReceivers&&T(m.Parameters[k].ParameterType,"UnityEngine.Camera",o))v=new V(K.CameraArg,n);
   }
   f.Push(v);return f;
  }
  if(InspectSources&&c==Code.Ldnull){f.Push(new V(K.TextureNull));return f;}
  if(c==Code.Ldstr)
  {
   var st=i.Operand as string;f.Push(st==Target?new V(K.Target):InspectBindings&&st is not null&&st.Length is >0 and <=1024?new V(K.LiteralString,Text:st):default);return f;
  }
  if(Constant(i) is int constant){f.Push(new V(K.Int,constant));return f;}
  if(c==Code.Dup){var v=f.Pop(1)[0];f.Push(v);f.Push(v);return f;}
  if(c is Code.Stfld or Code.Stsfld)
  {
   var a=f.Pop(c==Code.Stfld?2:1);bool receiver=c==Code.Stsfld||a[0].Kind==K.This;
   if(InspectCameraReceivers&&e!=null&&receiver&&i.Operand is FieldDefinition cf&&cf.Module==m.Module&&T(cf.FieldType,"UnityEngine.Camera",o)&&cf.IsStatic==(c==Code.Stsfld)&&cf.DeclaringType==m.DeclaringType)
    e.CameraStores.Add((j,cf,a[^1]));
   if(InspectSources&&e!=null&&receiver&&i.Operand is FieldDefinition tf&&tf.Module==m.Module&&TextureType(tf.FieldType,o)&&tf.IsStatic==(c==Code.Stsfld)&&tf.DeclaringType==m.DeclaringType)
   {e.TextureStores.Add((tf,a[^1]));if(InspectResources)e.ResourceStores.Add((j,tf,a[^1]));}
   if(receiver&&a[^1].Kind==K.Material&&Field(i,m.Module,o,EngineTypes[1],false) is FieldDefinition mf&&mf.DeclaringType==m.DeclaringType)
   {
    e?.Add("material_origin_field_stores");e?.MaterialFields.Add(mf);
   }
   if(receiver&&a[^1].Kind==K.Shader&&Field(i,m.Module,o,EngineTypes[0],false) is FieldDefinition sf&&sf.DeclaringType==m.DeclaringType)e?.Add("shader_origin_field_stores");
   return f;
  }
  if(c is Code.Ldfld or Code.Ldsfld)
  {
   bool receiver=c==Code.Ldsfld||f.Pop(1)[0].Kind==K.This;
   if(receiver&&Field(i,m.Module,o,EngineTypes[1],true) is FieldDefinition mf&&candidateFields.Contains(mf)&&mf.DeclaringType==m.DeclaringType)
   {f.Push(new V(K.Field,0,mf));e?.Add("material_candidate_field_loads");}
   else if(InspectCameraReceivers&&receiver&&i.Operand is FieldDefinition cf&&cf.Module==m.Module&&T(cf.FieldType,"UnityEngine.Camera",o)&&cf.IsStatic==(c==Code.Ldsfld)&&cf.DeclaringType==m.DeclaringType)
    f.Push(new V(K.CameraField,j,cf));
   else if(InspectBindings&&receiver&&i.Operand is FieldDefinition id&&id.Module==m.Module&&I32(id.FieldType)&&id.IsStatic==(c==Code.Ldsfld)&&id.DeclaringType==m.DeclaringType)
    f.Push(new V(K.IntField,F:id));
   else if(InspectSources&&receiver&&i.Operand is FieldDefinition tf&&tf.Module==m.Module&&TextureType(tf.FieldType,o)&&tf.IsStatic==(c==Code.Ldsfld)&&tf.DeclaringType==m.DeclaringType)
    f.Push(new V(K.TextureField,j,tf));
   else f.Push(default);
   return f;
  }
  if(c is Code.Call or Code.Callvirt or Code.Newobj)
  {
   Need(i.Operand is MethodReference);var r=(MethodReference)i.Operand;
   Need(r.CallingConvention!=MethodCallingConvention.VarArg);
   var a=f.Pop(r.Parameters.Count+(r.HasThis&&c!=Code.Newobj?1:0));
   V result=default;
   if(InspectResources&&e!=null&&(a.Any(v=>v.Kind is K.TextureField or K.TextureNew)||c==Code.Newobj&&TextureType(r.DeclaringType,o)))e.ResourceCalls.Add((j,i,r,a));
   if(InspectSources&&e!=null&&DirectOwnerCall(m,i,r,a))
   {e.DirectOwnerCalls.Add((j,(MethodDefinition)r));if(InspectDimensions)e.DimensionCalls.Add((j,(MethodDefinition)r,a));}
   if(InspectBindings&&e!=null)BindingCall(j,i,r,a,o,e);
   if(c==Code.Call&&Find(r,o)&&a.Length==1&&a[0].Kind==K.Target)
   {result=new V(K.Shader,j);e?.Add("exact_find_results");}
   else if(c==Code.Newobj&&MaterialCtor(r,o)&&a.Length==1&&a[0].Kind==K.Shader)
   {result=new V(K.Material,j);e?.Add("exact_shader_material_constructors");}
   else if(a.Any(v=>v.Kind==K.Shader))
   {
    bool exactHelper=r is MethodDefinition d&&d.Module==m.Module&&c==Code.Call&&!d.IsVirtual&&Plain(d)&&
      r.Parameters.Select((x,k)=>(x,k)).Any(x=>T(x.x.ParameterType,EngineTypes[0],o)&&a[x.k+(r.HasThis?1:0)].Kind==K.Shader);
    e?.Add(exactHelper?"shader_same_module_typed_helper_calls":"shader_other_call_consumers");
   }
   int api=PassApi(r,o);
   if(api>=0&&ValidCall(i,r)&&a.Length>=2&&a[^1]==new V(K.Int,12))
   {
    e?.Add("pass12_normal_cfg_calls");
    e?.Add(a[^2].Kind==K.Material?"pass12_origin_material_operand":a[^2].Kind==K.Field?"pass12_candidate_field_operand":"pass12_unresolved_material_operand");
    if(api==1)e?.Add("pass12_graphics_blit_calls");
   }
   if(InspectBindings&&c==Code.Call&&PropertyIdApi(r,o)&&a.Length==1&&a[0].Kind==K.LiteralString)
    result=new V(K.PropertyId,Text:a[0].Text);
   if(InspectSources&&result.Kind==K.Unknown)result=TextureReturn(m,j,i,r,o);
   if(InspectDimensions&&result.Kind==K.Unknown&&ValidCall(i,r)&&Plain(r)&&I32(r.ReturnType))
   {
    int category=ScalarGetter(r,o);
    if(InspectCameraReceivers&&e!=null&&category==5&&a.Length==1)e.CameraGetterReceivers.Add(j,a[0]);
    result=new V(K.ScalarCall,j,Text:category.ToString(System.Globalization.CultureInfo.InvariantCulture));
   }
   if(InspectCameraReceivers&&result.Kind==K.Unknown)
   {
    result=CameraReturnToken(m,j,i,r,o);
    if(result.Kind==K.CameraComponentReturn&&e!=null&&a.Length==1)e.CameraComponentReceivers.Add(j,a[0]);
   }
   if(c==Code.Newobj||r.ReturnType.MetadataType!=MetadataType.Void)f.Push(result);
   return f;
  }
  if(c==Code.Ret)
  {
   var a=f.Pop(m.ReturnType.MetadataType==MetadataType.Void?0:1);FlowNeed(f.Stack.Count==0,6);
   if(a.Length==1&&a[0].Kind==K.Shader&&T(m.ReturnType,EngineTypes[0],o))e?.Add("shader_return_sites");
   if(a.Length==1&&a[0].Kind==K.Material&&T(m.ReturnType,EngineTypes[1],o))e?.Add("material_return_sites");
   return f;
  }
  FlowNeed(c is not (Code.Calli or Code.Jmp or Code.Leave or Code.Leave_S or Code.Endfinally or Code.Endfilter or Code.Rethrow or Code.Starg or Code.Starg_S or Code.Ldarga or Code.Ldarga_S),4);
  if(InspectDimensions&&ScalarOperation(c) is int arity)
  {
   var a=f.Pop(arity);if(e!=null)e.ScalarOperands.Add(j,a);int mask=0;bool known=true;foreach(var v in a){int r=ScalarRoots(v);if(r==0)known=false;mask|=r;}
   f.Push(known?new V(K.ScalarExpression,j,Text:mask.ToString(System.Globalization.CultureInfo.InvariantCulture)):default);return f;
  }
  f.Pop(Arity(i.OpCode.StackBehaviourPop.ToString(),"Pop"));
  for(int k=0;k<Arity(i.OpCode.StackBehaviourPush.ToString(),"Push");k++)f.Push(default);
  return f;
 }
 static Events? Solve(MethodDefinition m,HashSet<FieldDefinition> fields,Dictionary<string,HashSet<string>> o)=>Solve(m,fields,o,out _);
 static Events? Solve(MethodDefinition m,HashSet<FieldDefinition> fields,Dictionary<string,HashSet<string>> o,out int reason)
 {
  reason=0;
  try
  {
   FlowNeed(m.HasBody,7);FlowNeed(!m.Body.HasExceptionHandlers,1);var il=m.Body.Instructions;FlowNeed(il.Count is >0 and <=4096&&m.Body.Variables.Count<=256,2);
   var escaped=new HashSet<int>();
   foreach(var i in il)
   {
    if(i.OpCode.Code is Code.Ldloca or Code.Ldloca_S){Need(i.Operand is VariableDefinition);escaped.Add(((VariableDefinition)i.Operand).Index);}
    FlowNeed(i.OpCode.Code is not (Code.Starg or Code.Starg_S or Code.Ldarga or Code.Ldarga_S),3);
   }
   var idx=il.Select((i,j)=>(i,j)).ToDictionary(x=>x.i,x=>x.j);
   var edges=new List<int>[il.Count];
   for(int j=0;j<il.Count;j++)
   {
    var i=il[j];var a=new List<int>();edges[j]=a;var fc=i.OpCode.FlowControl;
    FlowNeed(i.OpCode.Code is not (Code.Jmp or Code.Leave or Code.Leave_S or Code.Endfinally or Code.Endfilter),4);
    if(fc==FlowControl.Branch){Need(i.Operand is Instruction);a.Add(idx[(Instruction)i.Operand]);}
    else if(fc==FlowControl.Cond_Branch){if(i.Operand is Instruction t)a.Add(idx[t]);else if(i.Operand is Instruction[] ts)a.AddRange(ts.Select(t=>idx[t]));else Need(false);Need(j+1<il.Count);a.Add(j+1);}
    else if(fc is not FlowControl.Return and not FlowControl.Throw){Need(j+1<il.Count);a.Add(j+1);}
   }
   var states=new Frame?[il.Count];states[0]=new Frame(m.Body.Variables.Count);
   var queue=new Queue<int>();var queued=new HashSet<int>{0};queue.Enqueue(0);int budget=0;
   while(queue.Count>0)
   {
    FlowNeed(++budget<=50000,2);int j=queue.Dequeue();queued.Remove(j);
    var f=Step(m,j,states[j]!.Copy(),escaped,fields,o,null);
    foreach(int t in edges[j])
    {
     bool change;if(states[t]==null){states[t]=f.Copy();change=true;}else change=states[t]!.Merge(f);
     if(change&&queued.Add(t))queue.Enqueue(t);
    }
   }
   var e=new Events();for(int j=0;j<il.Count;j++)if(states[j]!=null)Step(m,j,states[j]!.Copy(),escaped,fields,o,e);
   return e;
  }
  catch(FlowFault e){reason=e.Reason;return null;}
  catch(InvalidOperationException){reason=7;return null;}
  catch(ArgumentException){reason=8;return null;}
  catch(KeyNotFoundException){reason=9;return null;}
 }
 static readonly string[] FlowKeys={"exact_find_results","shader_local_stores","shader_local_loads","exact_shader_material_constructors","shader_same_module_typed_helper_calls","shader_other_call_consumers","shader_origin_field_stores","shader_return_sites","material_local_stores","material_local_loads","material_origin_field_stores","material_return_sites","material_candidate_field_loads","field_candidate_local_loads","pass12_normal_cfg_calls","pass12_origin_material_operand","pass12_candidate_field_operand","pass12_unresolved_material_operand","pass12_graphics_blit_calls"};
 static object FlowCensus(ModuleDefinition mod,Dictionary<string,HashSet<string>> o)
 {
  var all=mod.GetTypes().SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
  var origins=all.Where(m=>m.Body.Instructions.Any(i=>i.OpCode.Code==Code.Ldstr&&i.Operand is string s&&s==Target)).ToArray();
  Need(origins.Length==1);
  var origin=origins[0];var owner=all.Where(m=>m.DeclaringType==origin.DeclaringType).ToArray();
  var first=Solve(origin,new(),o);var fields=first?.MaterialFields??new HashSet<FieldDefinition>();
  var sum=new Events();int solved=0,skipped=0,originSolved=0;
  foreach(var m in owner)
  {
   var e=Solve(m,fields,o);if(e==null){skipped++;continue;}solved++;
   if(m==origin)originSolved++;
   sum.Join(e);
  }
  int fieldStores=0,fieldAddresses=0;
  foreach(var m in all)foreach(var i in m.Body.Instructions)
  {
   if(i.Operand is not FieldDefinition f||!fields.Contains(f))continue;
   if(i.OpCode.Code is Code.Stfld or Code.Stsfld)fieldStores++;
   if(i.OpCode.Code is Code.Ldflda or Code.Ldsflda)fieldAddresses++;
  }
  return new {status="OBSERVED_BILATERALBLUR_NORMAL_CFG_LOCAL_PROVENANCE",origin_methods=origins.Length,owner_methods=owner.Length,solved_methods=solved,unadmitted_methods=skipped,
   origin_method_solved=originSolved==1,first_origin_solved=first!=null,material_candidate_field_definitions=fields.Count,
   all_module_candidate_field_stores=fieldStores,all_module_candidate_field_address_sites=fieldAddresses,
   count_columns=FlowKeys,counts=FlowKeys.Select(sum.Get).ToArray(),field_tokens_are_conditional_identity_only=true,
   exception_paths_admitted=false,interprocedural_dataflow_verified=false,actual_field_contents_verified=false,method_signature_resolution_verified=false,runtime_pass_selection_verified=false,scene_association_verified=false,private_names_or_IL_exported=false,production=false,game=false,device=false,XAPK=false};
 }
 static void FlowSelftest()
 {
  using var mod=ModuleDefinition.CreateModule("FlowFixture",ModuleKind.Dll);
  var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));var o=EngineTypes.ToDictionary(t=>t,t=>new HashSet<string>{scope.FullName});
  TypeReference Tr(string n){int j=n.LastIndexOf('.');return new TypeReference(n[..j],n[(j+1)..],mod,scope);}
  var sh=Tr(EngineTypes[0]);var mat=Tr(EngineTypes[1]);var gfx=Tr(EngineTypes[2]);
  MethodReference Mr(string n,TypeReference decl,TypeReference ret,bool instance,params TypeReference[] ps)
  {var r=new MethodReference(n,ret,decl){HasThis=instance};foreach(var x in ps)r.Parameters.Add(new ParameterDefinition(x));return r;}
  var find=Mr("Find",sh,sh,false,mod.TypeSystem.String);var ctor=Mr(".ctor",mat,mod.TypeSystem.Void,true,sh);
  var blit=Mr("Blit",gfx,mod.TypeSystem.Void,false,Tr(EngineTypes[4]),Tr(EngineTypes[5]),mat,mod.TypeSystem.Int32);
  var type=new TypeDefinition("Fixture","Owner",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(type);
  var mf=new FieldDefinition("M",FieldAttributes.Private,mat);type.Fields.Add(mf);
  MethodDefinition Body(string name)
  {
   var m=new MethodDefinition(name,MethodAttributes.Public,mod.TypeSystem.Void){HasThis=true};type.Methods.Add(m);
   m.Body.Variables.Add(new VariableDefinition(sh));m.Body.Variables.Add(new VariableDefinition(mat));m.Body.InitLocals=true;
   return m;
  }
  var m=Body("Init");var il=m.Body.GetILProcessor();
  il.Append(il.Create(OpCodes.Ldstr,Target));il.Append(il.Create(OpCodes.Call,find));il.Append(il.Create(OpCodes.Stloc_0));
  var join=il.Create(OpCodes.Nop);il.Append(il.Create(OpCodes.Ldc_I4_0));il.Append(il.Create(OpCodes.Brfalse,join));il.Append(il.Create(OpCodes.Nop));il.Append(join);
  il.Append(il.Create(OpCodes.Ldarg_0));il.Append(il.Create(OpCodes.Ldloc_0));il.Append(il.Create(OpCodes.Newobj,ctor));il.Append(il.Create(OpCodes.Stfld,mf));
  il.Append(il.Create(OpCodes.Ldloc_0));il.Append(il.Create(OpCodes.Newobj,ctor));il.Append(il.Create(OpCodes.Stloc_1));
  il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Ldloc_1));il.Append(il.Create(OpCodes.Ldc_I4_S,(sbyte)12));il.Append(il.Create(OpCodes.Call,blit));
  il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Ldarg_0));il.Append(il.Create(OpCodes.Ldfld,mf));il.Append(il.Create(OpCodes.Ldc_I4_S,(sbyte)12));il.Append(il.Create(OpCodes.Call,blit));il.Append(il.Create(OpCodes.Ret));
  var a=Solve(m,new(),o)!;int n=0;void Check(bool b){Need(b);n++;}
  Check(a!=null&&a.Get("exact_find_results")==1);Check(a!.Get("shader_local_stores")==1&&a.Get("shader_local_loads")==2);
  Check(a.Get("exact_shader_material_constructors")==2);Check(a.MaterialFields.SetEquals(new[]{mf}));
  Check(a.Get("material_local_stores")==1&&a.Get("material_local_loads")==1);
  Check(a.Get("pass12_origin_material_operand")==1&&a.Get("pass12_unresolved_material_operand")==1);
  var b=Solve(m,a.MaterialFields,o)!;Check(b.Get("pass12_candidate_field_operand")==1&&b.Get("pass12_origin_material_operand")==1);
  Check(b.Get("material_candidate_field_loads")==1&&b.Get("pass12_graphics_blit_calls")==2);
  var alt=Body("Alternate");var w=alt.Body.GetILProcessor();
  w.Append(w.Create(OpCodes.Ldstr,Target));w.Append(w.Create(OpCodes.Call,find));w.Append(w.Create(OpCodes.Stloc_0));
  var end=w.Create(OpCodes.Ldloc_0);w.Append(w.Create(OpCodes.Ldc_I4_0));w.Append(w.Create(OpCodes.Brtrue,end));w.Append(w.Create(OpCodes.Ldnull));w.Append(w.Create(OpCodes.Stloc_0));w.Append(end);w.Append(w.Create(OpCodes.Newobj,ctor));w.Append(w.Create(OpCodes.Pop));w.Append(w.Create(OpCodes.Ret));
  var c=Solve(alt,new(),o)!;Check(c.Get("exact_find_results")==1&&c.Get("exact_shader_material_constructors")==0);
  var esc=Body("Escaped");var z=esc.Body.GetILProcessor();
  z.Append(z.Create(OpCodes.Ldstr,Target));z.Append(z.Create(OpCodes.Call,find));z.Append(z.Create(OpCodes.Stloc_0));z.Append(z.Create(OpCodes.Ldloca,esc.Body.Variables[0]));z.Append(z.Create(OpCodes.Pop));z.Append(z.Create(OpCodes.Ldloc_0));z.Append(z.Create(OpCodes.Newobj,ctor));z.Append(z.Create(OpCodes.Pop));z.Append(z.Create(OpCodes.Ret));
  var d=Solve(esc,new(),o)!;Check(d.Get("shader_local_stores")==0&&d.Get("exact_shader_material_constructors")==0);
  var wrong=Body("WrongReceiver");var x=wrong.Body.GetILProcessor();
  x.Append(x.Create(OpCodes.Ldnull));x.Append(x.Create(OpCodes.Ldnull));x.Append(x.Create(OpCodes.Ldnull));x.Append(x.Create(OpCodes.Ldfld,mf));x.Append(x.Create(OpCodes.Ldc_I4_S,(sbyte)12));x.Append(x.Create(OpCodes.Call,blit));x.Append(x.Create(OpCodes.Ret));
  var e=Solve(wrong,a.MaterialFields,o)!;Check(e.Get("pass12_candidate_field_operand")==0&&e.Get("pass12_unresolved_material_operand")==1);
  var bad=Body("Unsupported");var y=bad.Body.GetILProcessor();y.Append(y.Create(OpCodes.Pop));y.Append(y.Create(OpCodes.Ret));Check(Solve(bad,new(),o)==null);
  Need(n==12);Console.WriteLine("GT_MANAGED_PASS_LOCAL_FLOW_CONTROLS_PASS="+n);
 }
 static object Diagnosis(ModuleDefinition mod,Dictionary<string,HashSet<string>> o)
 {
  var all=mod.GetTypes().SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
  var origin=all.Single(m=>m.Body.Instructions.Any(i=>i.OpCode.Code==Code.Ldstr&&i.Operand is string s&&s==Target));
  var owner=all.Where(m=>m.DeclaringType==origin.DeclaringType).ToArray();
  var a=Solve(origin,new(),o,out int firstReason);
  var fields=a?.MaterialFields??new HashSet<FieldDefinition>();
  var counts=new int[RejectionColumns.Length];var pass=new int[RejectionColumns.Length];
  int originReason=-1,passMethods=0;
  foreach(var m in owner)
  {
   var e=Solve(m,fields,o,out int reason);Need((reason==0)==(e!=null));counts[reason]++;
   if(m==origin)originReason=reason;
   var il=m.Body.Instructions;var ts=Targets(m);bool p12=false;
   for(int j=1;j<il.Count;j++)
    if(il[j].Operand is MethodReference r&&PassApi(r,o)>=0&&ValidCall(il[j],r)&&Adjacent(m,ts,j-1,j)&&Constant(il[j-1])==12)p12=true;
   if(p12){pass[reason]++;passMethods++;}
  }
  Need(originReason==firstReason);
  return new {reason_columns=RejectionColumns,owner_method_outcomes=counts,origin_method_outcome=originReason,explicit_pass12_methods=passMethods,explicit_pass12_method_outcomes=pass};
 }
 static void AritySelftest()
 {
  int n=0;void Check(bool b){Need(b);n++;}
  LegacyArity=false;
  Check(Arity(OpCodes.Add.StackBehaviourPop.ToString(),"Pop")==2);
  Check(Arity(OpCodes.Stelem_Ref.StackBehaviourPop.ToString(),"Pop")==3);
  Check(Arity(OpCodes.Dup.StackBehaviourPush.ToString(),"Push")==2);
  Check(Arity(OpCodes.Nop.StackBehaviourPop.ToString(),"Pop")==0);
  Check(Arity(OpCodes.Ldfld.StackBehaviourPop.ToString(),"Pop")==1);
  bool Reject(string value,string prefix){try{Arity(value,prefix);return false;}catch(FlowFault e){return e.Reason==5;}}
  Check(Reject("Varpop","Pop"));Check(Reject("PopAll","Pop"));Check(Reject("Popref_popbogus","Pop"));Check(Reject("Push1_push1_push1","Push"));
  LegacyArity=true;Check(Reject(OpCodes.Add.StackBehaviourPop.ToString(),"Pop"));LegacyArity=false;
  using var mod=ModuleDefinition.CreateModule("ArityFixture",ModuleKind.Dll);
  var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));var o=EngineTypes.ToDictionary(t=>t,t=>new HashSet<string>{scope.FullName});
  var type=new TypeDefinition("Fixture","Owner",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(type);
  MethodDefinition M(string name){var m=new MethodDefinition(name,MethodAttributes.Static,mod.TypeSystem.Void);type.Methods.Add(m);return m;}
  var m=M("MultiPop");var il=m.Body.GetILProcessor();
  il.Append(il.Create(OpCodes.Ldc_I4_0));il.Append(il.Create(OpCodes.Ldc_I4_1));il.Append(il.Create(OpCodes.Add));il.Append(il.Create(OpCodes.Pop));il.Append(il.Create(OpCodes.Ret));
  Check(Solve(m,new(),o,out int good)!=null&&good==0);
  LegacyArity=true;Check(Solve(m,new(),o,out int old)==null&&old==5);LegacyArity=false;
  var bad=M("Underflow");var b=bad.Body.GetILProcessor();b.Append(b.Create(OpCodes.Add));b.Append(b.Create(OpCodes.Pop));b.Append(b.Create(OpCodes.Ret));
  Check(Solve(bad,new(),o,out int under)==null&&under==6);
  var merge=M("BadMerge");var z=merge.Body.GetILProcessor();var join=z.Create(OpCodes.Ret);
  z.Append(z.Create(OpCodes.Ldc_I4_0));z.Append(z.Create(OpCodes.Brtrue,join));z.Append(z.Create(OpCodes.Ldc_I4_1));z.Append(z.Create(OpCodes.Br,join));z.Append(join);
  Check(Solve(merge,new(),o,out int mismatch)==null&&mismatch==6);
  Need(n==14);Console.WriteLine("GT_MANAGED_PASS_STACK_ARITY_CONTROLS_PASS="+n);
 }

 // Anonymous call census on the exact conditional material-field token.
 // Declaring assembly + narrow signature shape, not full definition resolution.
 static bool PropertyIdApi(MethodReference r,Dictionary<string,HashSet<string>> o)=>Plain(r)&&!r.HasThis&&r.Name=="PropertyToID"&&T(r.DeclaringType,EngineTypes[0],o)&&I32(r.ReturnType)&&r.Parameters.Count==1&&Str(r.Parameters[0].ParameterType);
 static readonly string[] MaterialApiColumns={"set_texture","set_float","set_int","set_vector","set_color","set_matrix","set_other_keyed","shader_set","copy_properties","keyword_change","other_receiver"};
 static int ReceiverApi(MethodReference r,Dictionary<string,HashSet<string>> o)
 {
  if(!Plain(r)||!r.HasThis||!T(r.DeclaringType,EngineTypes[1],o))return -1;
  var ps=r.Parameters;
  bool voidReturn=r.ReturnType.MetadataType==MetadataType.Void;
  if(voidReturn&&r.Name=="set_shader"&&ps.Count==1&&T(ps[0].ParameterType,EngineTypes[0],o))return 7;
  if(voidReturn&&r.Name=="CopyPropertiesFromMaterial"&&ps.Count==1&&T(ps[0].ParameterType,EngineTypes[1],o))return 8;
  if(voidReturn&&r.Name is "EnableKeyword" or "DisableKeyword"&&ps.Count==1&&Str(ps[0].ParameterType))return 9;
  if(voidReturn&&ps.Count>=2&&(Str(ps[0].ParameterType)||I32(ps[0].ParameterType))&&r.Name.StartsWith("Set",StringComparison.Ordinal))
  {
   return r.Name switch
   {
    "SetTexture" when ps.Count==2&&T(ps[1].ParameterType,EngineTypes[4],o)=>0,
    "SetFloat" when ps.Count==2&&ps[1].ParameterType.MetadataType==MetadataType.Single=>1,
    "SetInt" or "SetInteger" when ps.Count==2&&I32(ps[1].ParameterType)=>2,
    "SetVector" when ps.Count==2&&ps[1].ParameterType.FullName=="UnityEngine.Vector4"=>3,
    "SetColor" when ps.Count==2&&ps[1].ParameterType.FullName=="UnityEngine.Color"=>4,
    "SetMatrix" when ps.Count==2&&ps[1].ParameterType.FullName=="UnityEngine.Matrix4x4"=>5,
    _=>6
   };
  }
  return 10;
 }
 static readonly string[] KeyColumns={"literal_string","property_to_id_literal","integer_literal","owner_int_field","unresolved"};
 static int Key(V v,TypeReference t)
 {
  if(Str(t)&&v.Kind==K.LiteralString&&v.Text!=null)return 0;
  if(I32(t))
  {
   if(v.Kind==K.PropertyId&&v.Text!=null)return 1;
   if(v.Kind==K.Int)return 2;
   if(v.Kind==K.IntField&&v.F!=null)return 3;
  }
  return 4;
 }
 static readonly string[] PassColumns={"pass12","other_literal","unresolved"};
 static void BindingCall(int j,Instruction i,MethodReference r,V[] a,Dictionary<string,HashSet<string>> o,Events e)
 {
  if(!a.Any(v=>v.Kind==K.Field))return;
  e.Add("field_token_call_sites");
  int api=PassApi(r,o);
  if(api>=0&&ValidCall(i,r)&&a.Length>=2&&a[^2].Kind==K.Field)
  {
   e.Add("draw");e.Add("draw_"+api);
   int pass=a[^1].Kind==K.Int?(a[^1].Site==12?0:1):2;
   e.Add("draw_"+api+"_"+pass);
   if(pass==0)
   {
    e.Pass12Sites.Add(j);
    if(InspectSources&&ExactBlit(i,r,o)&&a.Length==4)e.ExactBlitOperands.Add((j,a[0],a[1]));
   }
   return;
  }
  int cat=r.HasThis&&a.Length>0&&a[0].Kind==K.Field&&ValidCall(i,r)?ReceiverApi(r,o):-1;
  if(cat>=0)
  {
   e.Add("receiver");e.Add("receiver_"+cat);
   if(cat<=6)
   {
    int k=Key(a[1],r.Parameters[0].ParameterType);e.Add("key_"+cat+"_"+k);
    if(k is 0 or 1)e.PropertyNames.Add(a[1].Text!);
    if(cat==0&&k==0)e.TextureSites.Add((j,a[1].Text!,a[2]));
    if(k==3)e.PropertyIdFields.Add(a[1].F!);
   }
   return;
  }
  e.Add("other_call");
 }

 static List<int>[] TextureGraph(MethodDefinition m)
 {
  Need(m.HasBody&&!m.Body.HasExceptionHandlers);var il=m.Body.Instructions;Need(il.Count is >0 and <=4096);
  var idx=il.Select((i,j)=>(i,j)).ToDictionary(x=>x.i,x=>x.j);var edges=new List<int>[il.Count];
  for(int j=0;j<il.Count;j++)
  {
   var i=il[j];var f=i.OpCode.FlowControl;var a=new List<int>();edges[j]=a;
   Need(i.OpCode.Code is not (Code.Jmp or Code.Leave or Code.Leave_S or Code.Endfinally or Code.Endfilter));
   if(f==FlowControl.Branch){Need(i.Operand is Instruction);a.Add(idx[(Instruction)i.Operand]);}
   else if(f==FlowControl.Cond_Branch)
   {if(i.Operand is Instruction t)a.Add(idx[t]);else if(i.Operand is Instruction[] ts)a.AddRange(ts.Select(t=>idx[t]));else Need(false);Need(j+1<il.Count);a.Add(j+1);}
   else if(f is not FlowControl.Return and not FlowControl.Throw){Need(j+1<il.Count);a.Add(j+1);}
  }
  return edges;
 }
 static bool ReachTexture(List<int>[] e,int start,int target,int skip=-1)
 {
  var seen=new HashSet<int>();var todo=new Stack<int>();todo.Push(start);
  while(todo.Count>0){int j=todo.Pop();if(j==skip||!seen.Add(j))continue;if(j==target)return true;foreach(int t in e[j])todo.Push(t);}
  return false;
 }
 static bool DominatesTexture(List<int>[] e,int setter,int draw)=>setter!=draw&&ReachTexture(e,0,setter)&&ReachTexture(e,setter,draw)&&!ReachTexture(e,0,draw,setter);
 static void TextureJoinSelftest()
 {
  var linear=new List<int>[] {new(){1},new(){2},new()};
  var bypass=new List<int>[] {new(){1,2},new(){2},new()};
  var loop=new List<int>[] {new(){1},new(){2},new(){1}};
  var unreachable=new List<int>[] {new(){2},new(){2},new()};
  int n=0;void Check(bool b){Need(b);n++;}
  Check(DominatesTexture(linear,1,2));Check(!DominatesTexture(bypass,1,2));Check(ReachTexture(bypass,1,2));
  Check(!ReachTexture(linear,2,1));Check(!DominatesTexture(loop,2,1));Check(ReachTexture(loop,2,1));
  Check(!DominatesTexture(unreachable,1,2));Check(!DominatesTexture(linear,1,1));
  Need(n==8);Console.WriteLine("GT_TEXTURE_JOIN_CFG_CONTROLS_PASS="+n);
 }

 // Static producer site tokens are not resource instances. Field identity and
 // cross-method call edges are conditional; unknowns must remain unknown.
 static bool TextureType(TypeReference t,Dictionary<string,HashSet<string>> o)
  =>(t.FullName==EngineTypes[4]||t.FullName==EngineTypes[5]||MoreTextureTypes.Contains(t.FullName,StringComparer.Ordinal))&&Bound(t,o);
 static bool ExactBlit(Instruction i,MethodReference r,Dictionary<string,HashSet<string>> o)
  =>i.OpCode.Code==Code.Call&&PassApi(r,o)==1&&r.Parameters.Count==4&&T(r.Parameters[0].ParameterType,EngineTypes[4],o)&&T(r.Parameters[1].ParameterType,EngineTypes[5],o);
 static bool DirectOwnerCall(MethodDefinition m,Instruction i,MethodReference r,V[] a)
  =>i.OpCode.Code==Code.Call&&r is MethodDefinition d&&d.Module==m.Module&&d.DeclaringType==m.DeclaringType&&!d.IsVirtual&&Plain(d)&&(!d.HasThis||a.Length>0&&a[0].Kind==K.This);
 static V TextureReturn(MethodDefinition m,int j,Instruction i,MethodReference r,Dictionary<string,HashSet<string>> o)
 {
  if(!Plain(r))return default;
  if(i.OpCode.Code==Code.Newobj&&r.Name==".ctor"&&r.HasThis&&r.ReturnType.MetadataType==MetadataType.Void&&TextureType(r.DeclaringType,o))return new V(K.TextureNew,j);
  if(!ValidCall(i,r)||!TextureType(r.ReturnType,o))return default;
  if(i.OpCode.Code==Code.Call&&!r.HasThis&&r.Name=="GetTemporary"&&T(r.DeclaringType,EngineTypes[5],o)&&T(r.ReturnType,EngineTypes[5],o))return new V(K.TextureTemporary,j);
  if(r is MethodDefinition d&&d.Module==m.Module&&i.OpCode.Code==Code.Call&&!d.IsVirtual)return new V(K.TextureGameReturn,j);
  if(Bound(r.DeclaringType,o))return new V(K.TextureEngineReturn,j);
  return new V(K.TextureExternalReturn,j);
 }
 static int SourceKind(V v)=>v.Kind switch
 {
  K.TextureNull=>1,K.TextureArg=>2,K.TextureField=>3,K.TextureTemporary=>4,K.TextureEngineReturn=>5,
  K.TextureGameReturn=>6,K.TextureExternalReturn=>7,K.TextureNew=>8,_=>0
 };
 static int SourceRelation(V a,V b,bool comparable)
 {
  if(!comparable||SourceKind(a)<=1||SourceKind(b)<=1)return 0;
  if(a==b)return 2;
  if(a.Kind==K.TextureField&&b.Kind==K.TextureField&&a.F!=null&&a.F==b.F)return 3;
  return 1;
 }
 static bool AllNormalReturnsAfter(MethodDefinition m,List<int>[] edges,int setter)
 {
  var returns=Enumerable.Range(0,m.Body.Instructions.Count).Where(j=>m.Body.Instructions[j].OpCode.Code==Code.Ret&&ReachTexture(edges,0,j)).ToArray();
  return returns.Length>0&&returns.All(j=>DominatesTexture(edges,setter,j));
 }
 static void SourceSelftest()
 {
  using var mod=ModuleDefinition.CreateModule("SourceFixture",ModuleKind.Dll);
  var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));var o=EngineTypes.Concat(MoreTextureTypes).ToDictionary(t=>t,t=>new HashSet<string>{scope.FullName});
  TypeReference Tr(string n){int j=n.LastIndexOf('.');return new TypeReference(n[..j],n[(j+1)..],mod,scope);}
  var rt=Tr(EngineTypes[5]);var tx=Tr(EngineTypes[4]);var mat=Tr(EngineTypes[1]);var gfx=Tr(EngineTypes[2]);
  MethodReference Mr(string name,TypeReference decl,TypeReference ret,bool instance,params TypeReference[] ps)
  {var r=new MethodReference(name,ret,decl){HasThis=instance};foreach(var t in ps)r.Parameters.Add(new ParameterDefinition(t));return r;}
  var tmp=Mr("GetTemporary",rt,rt,false,mod.TypeSystem.Int32,mod.TypeSystem.Int32);
  var blit=Mr("Blit",gfx,mod.TypeSystem.Void,false,tx,rt,mat,mod.TypeSystem.Int32);
  var set=Mr("SetTexture",mat,mod.TypeSystem.Void,true,mod.TypeSystem.String,tx);
  var type=new TypeDefinition("Fixture","Owner",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(type);
  var mf=new FieldDefinition("M",FieldAttributes.Private,mat);var tf=new FieldDefinition("T",FieldAttributes.Private,rt);type.Fields.Add(mf);type.Fields.Add(tf);
  var helper=new MethodDefinition("Helper",MethodAttributes.Private,mod.TypeSystem.Void){HasThis=true};type.Methods.Add(helper);helper.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));
  var m=new MethodDefinition("Draw",MethodAttributes.Public,mod.TypeSystem.Void){HasThis=true};type.Methods.Add(m);m.Parameters.Add(new ParameterDefinition(tx));m.Body.Variables.Add(new VariableDefinition(rt));
  var il=m.Body.GetILProcessor();
  il.Append(il.Create(OpCodes.Ldc_I4_1));il.Append(il.Create(OpCodes.Ldc_I4_1));il.Append(il.Create(OpCodes.Call,tmp));il.Append(il.Create(OpCodes.Stloc_0));
  il.Append(il.Create(OpCodes.Ldarg_0));il.Append(il.Create(OpCodes.Call,helper));
  void Load(){il.Append(il.Create(OpCodes.Ldarg_0));il.Append(il.Create(OpCodes.Ldfld,mf));}
  Load();il.Append(il.Create(OpCodes.Ldstr,"_AuthoredSource"));il.Append(il.Create(OpCodes.Ldloc_0));il.Append(il.Create(OpCodes.Callvirt,set));
  il.Append(il.Create(OpCodes.Ldarg_1));il.Append(il.Create(OpCodes.Ldloc_0));Load();il.Append(il.Create(OpCodes.Ldc_I4_S,(sbyte)12));il.Append(il.Create(OpCodes.Call,blit));il.Append(il.Create(OpCodes.Ret));
  InspectBindings=true;InspectSources=true;
  var e=Solve(m,new HashSet<FieldDefinition>{mf},o);Need(e!=null);
  int n=0;void Check(bool b){Need(b);n++;}
  Check(e!.TextureSites.Count==1&&e.ExactBlitOperands.Count==1);
  Check(SourceKind(e.TextureSites[0].Value)==4&&SourceKind(e.ExactBlitOperands[0].Destination)==4);
  Check(SourceKind(e.ExactBlitOperands[0].Source)==2);
  Check(SourceRelation(e.TextureSites[0].Value,e.ExactBlitOperands[0].Destination,true)==2);
  Check(SourceRelation(e.TextureSites[0].Value,e.ExactBlitOperands[0].Source,true)==1);
  Check(SourceRelation(e.TextureSites[0].Value,e.ExactBlitOperands[0].Destination,false)==0);
  Check(SourceRelation(new V(K.TextureField,3,tf),new V(K.TextureField,7,tf),true)==3);
  Check(SourceRelation(new V(K.TextureNull),new V(K.TextureNull),true)==0);
  Check(e.DirectOwnerCalls.Count==1&&e.DirectOwnerCalls[0].Target==helper);
  Check(AllNormalReturnsAfter(m,TextureGraph(m),e.TextureSites[0].Site));
  Check(!ExactBlit(Instruction.Create(OpCodes.Call,blit),Mr("Blit",gfx,mod.TypeSystem.Void,false,rt,rt,mat,mod.TypeSystem.Int32),o));
  Check(SourceKind(TextureReturn(m,0,Instruction.Create(OpCodes.Call,tmp),tmp,o))==4);
  Need(n==12);InspectSources=false;InspectBindings=false;Console.WriteLine("GT_TEXTURE_VALUE_PRODUCER_CONTROLS_PASS="+n);
 }

 // Exact definition identity, direct static writer sites, and bounded
 // owner-only call graph. No resource alias or interprocedural execution claim.
 static bool ReachesMethod(Dictionary<MethodDefinition,Events> methods,MethodDefinition root,MethodDefinition target)
 {
  var todo=new Stack<MethodDefinition>();var seen=new HashSet<MethodDefinition>();todo.Push(root);
  while(todo.Count>0)
  {
   var m=todo.Pop();if(!seen.Add(m))continue;if(m==target)return true;
   if(methods.TryGetValue(m,out var e))foreach(var c in e.DirectOwnerCalls)if(methods.ContainsKey(c.Target))todo.Push(c.Target);
  }
  return false;
 }
 static (int stores,int addresses,int ownerStores,int[] kinds) WriterProfile(FieldDefinition? f,MethodDefinition[] all,Dictionary<MethodDefinition,Events> solved)
 {
  var kinds=new int[9];if(f==null)return (0,0,0,kinds);
  int stores=0,addresses=0,ownerStores=0;
  foreach(var m in all)foreach(var i in m.Body.Instructions)
  {
   if(i.Operand is not FieldDefinition d||d!=f)continue;
   if(i.OpCode.Code is Code.Stfld or Code.Stsfld)stores++;
   if(i.OpCode.Code is Code.Ldflda or Code.Ldsflda)addresses++;
  }
  foreach(var e in solved.Values)foreach(var w in e.TextureStores)if(w.Field==f){ownerStores++;kinds[SourceKind(w.Value)]++;}
  Need(ownerStores<=stores&&kinds.Sum()==ownerStores);
  return (stores,addresses,ownerStores,kinds);
 }
 static (int setterCallers,int drawCallers,int common,int ordered,int dominant,int ancestors) CallerProfile(MethodDefinition setter,MethodDefinition draw,Dictionary<MethodDefinition,Events> solved)
 {
  if(setter==draw)return (0,0,0,0,0,0);
  int sc=0,dc=0,common=0,ordered=0,dominant=0,ancestors=0;
  foreach(var (m,e) in solved)
  {
   if(m==setter||m==draw)continue;
   var a=e.DirectOwnerCalls.Where(x=>x.Target==setter).Select(x=>x.Site).Distinct().ToArray();
   var b=e.DirectOwnerCalls.Where(x=>x.Target==draw).Select(x=>x.Site).Distinct().ToArray();
   if(a.Length>0)sc++;if(b.Length>0)dc++;
   if(ReachesMethod(solved,m,setter)&&ReachesMethod(solved,m,draw))ancestors++;
   if(a.Length==0||b.Length==0)continue;
   common++;var edges=TextureGraph(m);
   foreach(int x in a)foreach(int y in b)
   {
    if(ReachTexture(edges,x,y))ordered++;
    if(DominatesTexture(edges,x,y))dominant++;
   }
  }
  return (sc,dc,common,ordered,dominant,ancestors);
 }
 static object Lifecycle(MethodDefinition setter,MethodDefinition draw,V val,V src,MethodDefinition[] all,Dictionary<MethodDefinition,Events> solved)
 {
  var f=val.Kind==K.TextureField?val.F:null;var d=src.Kind==K.TextureField?src.F:null;
  var w=WriterProfile(f,all,solved);var z=WriterProfile(d,all,solved);var c=CallerProfile(setter,draw,solved);
  return new {setter_field_present=f!=null,draw_source_field_present=d!=null,
   conditional_field_relation=f==null||d==null?0:f==d?2:1,
   setter_field_module_store_sites=w.stores,setter_field_module_address_sites=w.addresses,setter_field_admitted_owner_stores=w.ownerStores,setter_field_store_value_counts=w.kinds,
   draw_source_field_module_store_sites=z.stores,draw_source_field_module_address_sites=z.addresses,draw_source_field_admitted_owner_stores=z.ownerStores,draw_source_field_store_value_counts=z.kinds,
   direct_setter_caller_methods=c.setterCallers,direct_draw_caller_methods=c.drawCallers,common_direct_caller_methods=c.common,
   common_caller_ordered_site_pairs=c.ordered,common_caller_dominating_site_pairs=c.dominant,common_reaching_owner_methods=c.ancestors};
 }
 static void WriterSelftest()
 {
  using var mod=ModuleDefinition.CreateModule("WriterFixture",ModuleKind.Dll);
  var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));var o=EngineTypes.Concat(MoreTextureTypes).ToDictionary(t=>t,t=>new HashSet<string>{scope.FullName});
  TypeReference Tr(string n){int j=n.LastIndexOf('.');return new TypeReference(n[..j],n[(j+1)..],mod,scope);}
  var rt=Tr(EngineTypes[5]);
  var type=new TypeDefinition("Fixture","Owner",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(type);
  var tf=new FieldDefinition("T",FieldAttributes.Private,rt);type.Fields.Add(tf);
  var tmp=new MethodReference("GetTemporary",rt,rt){HasThis=false};tmp.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));
  MethodDefinition M(string n){var m=new MethodDefinition(n,MethodAttributes.Private,mod.TypeSystem.Void){HasThis=true};type.Methods.Add(m);return m;}
  var setter=M("Set");var il=setter.Body.GetILProcessor();
  il.Append(il.Create(OpCodes.Ldarg_0));il.Append(il.Create(OpCodes.Ldc_I4_1));il.Append(il.Create(OpCodes.Call,tmp));il.Append(il.Create(OpCodes.Stfld,tf));il.Append(il.Create(OpCodes.Ret));
  var draw=M("Draw");draw.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));
  var caller=M("Caller");var c=caller.Body.GetILProcessor();
  c.Append(c.Create(OpCodes.Ldarg_0));c.Append(c.Create(OpCodes.Call,setter));c.Append(c.Create(OpCodes.Ldarg_0));c.Append(c.Create(OpCodes.Call,draw));c.Append(c.Create(OpCodes.Ret));
  var ancestor=M("Ancestor");var a=ancestor.Body.GetILProcessor();a.Append(a.Create(OpCodes.Ldarg_0));a.Append(a.Create(OpCodes.Call,caller));a.Append(a.Create(OpCodes.Ret));
  var bypass=M("Bypass");var b=bypass.Body.GetILProcessor();var load=b.Create(OpCodes.Ldarg_0);
  b.Append(b.Create(OpCodes.Ldc_I4_0));b.Append(b.Create(OpCodes.Brtrue,load));b.Append(b.Create(OpCodes.Ldarg_0));b.Append(b.Create(OpCodes.Call,setter));b.Append(load);b.Append(b.Create(OpCodes.Call,draw));b.Append(b.Create(OpCodes.Ret));
  var all=new[]{setter,draw,caller,ancestor,bypass};InspectSources=true;InspectBindings=true;
  var solved=all.ToDictionary(m=>m,m=>Solve(m,new(),o)!);Need(solved.Values.All(e=>e!=null));
  int n=0;void Check(bool x){Need(x);n++;}
  var w=WriterProfile(tf,all,solved);
  Check(w.stores==1&&w.addresses==0&&w.ownerStores==1);Check(w.kinds[4]==1&&w.kinds.Sum()==1);
  Check(WriterProfile(null,all,solved).stores==0);
  Check(ReachesMethod(solved,ancestor,setter));Check(ReachesMethod(solved,ancestor,draw));Check(!ReachesMethod(solved,draw,setter));
  var q=CallerProfile(setter,draw,solved);
  Check(q.setterCallers==2&&q.drawCallers==2&&q.common==2);
  Check(q.ordered==2&&q.dominant==1);Check(q.ancestors==3);
  Check(CallerProfile(draw,draw,solved)==(0,0,0,0,0,0));
  var extra=M("Address");var x=extra.Body.GetILProcessor();x.Append(x.Create(OpCodes.Ldarg_0));x.Append(x.Create(OpCodes.Ldflda,tf));x.Append(x.Create(OpCodes.Pop));x.Append(x.Create(OpCodes.Ret));
  Check(WriterProfile(tf,all.Append(extra).ToArray(),solved).addresses==1);
  Check(solved[setter].TextureStores.Single().Field==tf);
  Need(n==12);InspectSources=false;InspectBindings=false;Console.WriteLine("GT_TEXTURE_FIELD_WRITER_CONTROLS_PASS="+n);
 }

 // Public engine type/shape categories only, no original identifiers or values.
 // A token indicates a conditional static site, never a runtime instance.
 static readonly string[] CtorColumns={"other","render_texture_three_ints","render_texture_three_ints_format","render_texture_three_ints_format_readwrite","render_texture_descriptor","other_render_texture","other_texture_type"};
 static int ConstructorShape(MethodReference r,Dictionary<string,HashSet<string>> o)
 {
  if(!Plain(r)||r.Name!=".ctor"||!r.HasThis||r.ReturnType.MetadataType!=MetadataType.Void||!TextureType(r.DeclaringType,o))return 0;
  if(!T(r.DeclaringType,EngineTypes[5],o))return 6;
  var ps=r.Parameters.Select(x=>x.ParameterType).ToArray();
  if(ps.Length==1&&T(ps[0],"UnityEngine.RenderTextureDescriptor",o))return 4;
  if(ps.Length>=3&&ps.Take(3).All(I32))
  {
   if(ps.Length==3)return 1;
   if(T(ps[3],"UnityEngine.RenderTextureFormat",o))
   {
    if(ps.Length==4)return 2;
    if(ps.Length==5&&T(ps[4],"UnityEngine.RenderTextureReadWrite",o))return 3;
   }
  }
  return 5;
 }
 static int CtorArg(V v,TypeReference t,Dictionary<string,HashSet<string>> o)
 {
  bool scalar=I32(t)||new[]{"UnityEngine.RenderTextureFormat","UnityEngine.RenderTextureReadWrite","UnityEngine.Experimental.Rendering.GraphicsFormat"}.Any(n=>T(t,n,o));
  if(scalar&&v.Kind==K.Int)return 0;
  if(scalar&&v.Kind==K.IntField)return 1;
  if(scalar&&v.Kind==K.PropertyId)return 2;
  if(TextureType(t,o)&&SourceKind(v)>0)return 3;
  return 4;
 }
 static readonly string[] RoleColumns={"constructor","awake","start","on_enable","on_disable","on_destroy","on_pre_cull","on_pre_render","on_post_render","on_render_image","on_render_object","update","late_update","fixed_update","other"};
 static int MethodRole(MethodDefinition m,Dictionary<string,HashSet<string>> o)
 {
  if(!Plain(m)||!m.HasThis||m.ReturnType.MetadataType!=MetadataType.Void)return 14;
  if(m.IsConstructor&&m.Parameters.Count==0)return 0;
  if(m.Name=="OnRenderImage"&&m.Parameters.Count==2&&m.Parameters.All(x=>T(x.ParameterType,EngineTypes[5],o)))return 9;
  if(m.Parameters.Count!=0)return 14;
  return m.Name switch {"Awake"=>1,"Start"=>2,"OnEnable"=>3,"OnDisable"=>4,"OnDestroy"=>5,"OnPreCull"=>6,"OnPreRender"=>7,"OnPostRender"=>8,"OnRenderObject"=>10,"Update"=>11,"LateUpdate"=>12,"FixedUpdate"=>13,_=>14};
 }
 static bool ComponentBase(TypeDefinition t,Dictionary<string,HashSet<string>> o)
 {
  var seen=new HashSet<TypeDefinition>();while(seen.Add(t)&&seen.Count<=64)
  {
   var b=t.BaseType;if(b==null)return false;if(T(b,"UnityEngine.MonoBehaviour",o))return true;
   if(b is not TypeDefinition d||d.Module!=t.Module)return false;t=d;
  }
  return false;
 }
 static readonly string[] UseColumns={"graphics_blit_source","graphics_blit_destination","graphics_blit_both","material_set_texture","render_texture_create","render_texture_release","render_texture_discard","render_texture_state_query","texture_configuration_setter","object_destroy","release_temporary","other"};
 static int UseKind(Instruction i,MethodReference r,V[] a,Func<V,bool> match,Dictionary<string,HashSet<string>> o)
 {
  if(i.OpCode.Code==Code.Newobj||!Plain(r)||!ValidCall(i,r))return 11;
  var ps=r.Parameters;bool v=r.ReturnType.MetadataType==MetadataType.Void;
  if(!r.HasThis&&v&&r.Name=="Blit"&&T(r.DeclaringType,EngineTypes[2],o)&&ps.Count>=2&&a.Length==ps.Count&&T(ps[0].ParameterType,EngineTypes[4],o)&&T(ps[1].ParameterType,EngineTypes[5],o))
  {
   bool src=match(a[0]),dst=match(a[1]);if(src||dst)return src&&dst?2:src?0:1;
  }
  if(r.HasThis&&v&&r.Name=="SetTexture"&&T(r.DeclaringType,EngineTypes[1],o)&&ps.Count==2&&(Str(ps[0].ParameterType)||I32(ps[0].ParameterType))&&T(ps[1].ParameterType,EngineTypes[4],o)&&a.Length==3&&match(a[2]))return 3;
  if(r.HasThis&&a.Length==ps.Count+1&&match(a[0]))
  {
   if(T(r.DeclaringType,EngineTypes[5],o))
   {
    if(r.Name=="Create"&&ps.Count==0&&r.ReturnType.MetadataType==MetadataType.Boolean)return 4;
    if(r.Name=="Release"&&ps.Count==0&&v)return 5;
    if(r.Name=="DiscardContents"&&v&&(ps.Count==0||ps.Count==2&&ps.All(x=>x.ParameterType.MetadataType==MetadataType.Boolean)))return 6;
    if(r.Name=="IsCreated"&&ps.Count==0&&r.ReturnType.MetadataType==MetadataType.Boolean)return 7;
   }
   if(TextureType(r.DeclaringType,o)&&v&&ps.Count==1&&new[]{"set_filterMode","set_wrapMode","set_wrapModeU","set_wrapModeV","set_wrapModeW","set_anisoLevel","set_antiAliasing","set_useMipMap","set_autoGenerateMips","set_enableRandomWrite","set_width","set_height","set_depth","set_volumeDepth","set_dimension","set_format","set_graphicsFormat","set_name"}.Contains(r.Name,StringComparer.Ordinal))return 8;
  }
  if(!r.HasThis&&v&&a.Length>=1&&match(a[0]))
  {
   if(T(r.DeclaringType,"UnityEngine.Object",o)&&r.Name is "Destroy" or "DestroyImmediate"&&ps.Count>=1&&T(ps[0].ParameterType,"UnityEngine.Object",o))return 9;
   if(T(r.DeclaringType,EngineTypes[5],o)&&r.Name=="ReleaseTemporary"&&ps.Count==1&&T(ps[0].ParameterType,EngineTypes[5],o))return 10;
  }
  return 11;
 }
 static int[] MethodReferences(MethodDefinition target,MethodDefinition[] all)
 {
  var a=new int[5];
  foreach(var m in all)foreach(var i in m.Body.Instructions)
  {
   if(i.Operand is not MethodDefinition d||d!=target)continue;
   int k=i.OpCode.Code switch{Code.Call=>0,Code.Callvirt=>1,Code.Ldftn=>2,Code.Ldvirtftn=>3,_=>4};a[k]++;
  }
  return a;
 }
 static object ResourceCensus(ModuleDefinition mod,Dictionary<string,HashSet<string>> o)
 {
  var all=mod.GetTypes().SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
  var origin=all.Single(m=>m.Body.Instructions.Any(i=>i.OpCode.Code==Code.Ldstr&&i.Operand is string st&&st==Target));
  var owner=all.Where(m=>m.DeclaringType==origin.DeclaringType).ToArray();
  var first=Solve(origin,new(),o);Need(first!=null&&first.MaterialFields.Count==1);
  var solved=new Dictionary<MethodDefinition,Events>();
  foreach(var m in owner){var e=Solve(m,first!.MaterialFields,o);Need(e!=null);solved.Add(m,e!);}
  Need(solved.Count==22);
  var draw=solved.Single(x=>x.Value.ExactBlitOperands.Count==1);
  var source=draw.Value.ExactBlitOperands[0].Source;Need(source.Kind==K.TextureField&&source.F!=null);var f=source.F!;
  var writers=solved.SelectMany(x=>x.Value.ResourceStores.Where(w=>w.Field==f).Select(w=>(Method:x.Key,Store:w))).ToArray();
  Need(writers.Length==1&&writers[0].Store.Value.Kind==K.TextureNew);
  var writer=writers[0].Method;var store=writers[0].Store;
  var constructors=solved[writer].ResourceCalls.Where(x=>x.Site==store.Value.Site&&x.Ins.OpCode.Code==Code.Newobj).ToArray();Need(constructors.Length==1);
  var ctor=constructors[0];var shape=ConstructorShape(ctor.Method,o);Need(shape>0&&ctor.Args.Length==ctor.Method.Parameters.Count&&ctor.Args.Length<=16);
  var argKinds=new int[5];for(int j=0;j<ctor.Args.Length;j++)argKinds[CtorArg(ctor.Args[j],ctor.Method.Parameters[j].ParameterType,o)]++;
  int dims=shape is 1 or 2 or 3?3:0;
  int literalDims=Enumerable.Range(0,dims).Count(j=>ctor.Args[j].Kind==K.Int);
  bool whKnown=dims==3&&ctor.Args[0].Kind==K.Int&&ctor.Args[1].Kind==K.Int;
  bool depthKnown=dims==3&&ctor.Args[2].Kind==K.Int;
  var fieldUses=new int[UseColumns.Length];var newUses=new int[UseColumns.Length];int overlap=0,fieldMethods=0,newMethods=0;
  var useRoleCounts=new int[RoleColumns.Length];
  foreach(var (m,e) in solved)
  {
   bool fm=false,nm=false;
   bool FieldMatch(V v)=>v.Kind==K.TextureField&&v.F==f;
   bool NewMatch(V v)=>m==writer&&v.Kind==K.TextureNew&&v.Site==store.Value.Site;
   foreach(var call in e.ResourceCalls)
   {
    bool a=call.Args.Any(FieldMatch),b=call.Args.Any(NewMatch);
    if(a){fieldUses[UseKind(call.Ins,call.Method,call.Args,FieldMatch,o)]++;fm=true;}
    if(b){newUses[UseKind(call.Ins,call.Method,call.Args,NewMatch,o)]++;nm=true;}
    if(a&&b)overlap++;
   }
   if(fm){fieldMethods++;useRoleCounts[MethodRole(m,o)]++;}if(nm)newMethods++;
  }
  var fieldSetters=solved.Where(x=>x.Value.TextureSites.Any(t=>t.Value.Kind==K.TextureField&&t.Value.F==f)).Select(x=>x.Key).ToArray();
  var setterRoles=new int[RoleColumns.Length];var setterRefs=new int[5];foreach(var m in fieldSetters){setterRoles[MethodRole(m,o)]++;var q=MethodReferences(m,all);for(int j=0;j<5;j++)setterRefs[j]+=q[j];}
  var edges=TextureGraph(writer);
  return new {status="OBSERVED_SHARED_TEXTURE_RESOURCE_CONTRACT",owner_methods=owner.Length,solved_methods=solved.Count,owner_mono_behaviour_base_shape=ComponentBase(origin.DeclaringType,o),
   constructor_shape_columns=CtorColumns,constructor_shape=shape,constructor_parameter_count=ctor.Args.Length,
   constructor_argument_columns=new[]{"exact_int_literal","owner_int_field","property_id_literal","typed_texture_token","unresolved"},constructor_argument_counts=argKinds,
   constructor_dimension_slots=dims,constructor_literal_dimension_slots=literalDims,width_height_literals_known=whKnown,width_height_literals_equal=whKnown&&ctor.Args[0].Site==ctor.Args[1].Site,width_height_literals_positive=whKnown&&ctor.Args[0].Site>0&&ctor.Args[1].Site>0,depth_literal_known=depthKnown,
   constructor_dominates_store=DominatesTexture(edges,ctor.Site,store.Site),store_dominates_normal_returns=AllNormalReturnsAfter(writer,edges,store.Site),
   use_columns=UseColumns,conditional_field_use_counts=fieldUses,constructor_token_use_counts=newUses,overlapping_call_sites=overlap,conditional_field_use_methods=fieldMethods,constructor_token_use_methods=newMethods,
   method_role_columns=RoleColumns,writer_method_role=MethodRole(writer,o),draw_method_role=MethodRole(draw.Key,o),field_setter_method_roles=setterRoles,field_use_method_roles=useRoleCounts,
   exact_method_reference_columns=new[]{"call","callvirt","ldftn","ldvirtftn","other"},writer_method_references=MethodReferences(writer,all),draw_method_references=MethodReferences(draw.Key,all),field_setter_method_references=setterRefs,field_setter_methods=fieldSetters.Length,
   constructor_arguments_resolved_at_runtime=false,actual_texture_descriptor_verified=false,resource_contents_verified=false,resource_lifetime_verified=false,engine_callback_execution_verified=false,exact_signature_resolution_verified=false,private_names_or_values_exported=false,production=false,game=false,device=false,XAPK=false};
 }
 static void ResourceSelftest()
 {
  using var mod=ModuleDefinition.CreateModule("ResourceFixture",ModuleKind.Dll);
  var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));var o=EngineTypes.Concat(MoreTextureTypes).Concat(ResourceTypes).ToDictionary(t=>t,t=>new HashSet<string>{scope.FullName});
  TypeReference Tr(string n){int j=n.LastIndexOf('.');return new TypeReference(n[..j],n[(j+1)..],mod,scope);}
  var rt=Tr(EngineTypes[5]);var tx=Tr(EngineTypes[4]);var mat=Tr(EngineTypes[1]);var gfx=Tr(EngineTypes[2]);var fmt=Tr("UnityEngine.RenderTextureFormat");var obj=Tr("UnityEngine.Object");
  MethodReference Mr(string n,TypeReference d,TypeReference ret,bool instance,params TypeReference[] ps){var r=new MethodReference(n,ret,d){HasThis=instance};foreach(var t in ps)r.Parameters.Add(new ParameterDefinition(t));return r;}
  var ctor=Mr(".ctor",rt,mod.TypeSystem.Void,true,mod.TypeSystem.Int32,mod.TypeSystem.Int32,mod.TypeSystem.Int32,fmt);
  var blit=Mr("Blit",gfx,mod.TypeSystem.Void,false,tx,rt,mat,mod.TypeSystem.Int32);
  var set=Mr("SetTexture",mat,mod.TypeSystem.Void,true,mod.TypeSystem.String,tx);
  var create=Mr("Create",rt,mod.TypeSystem.Boolean,true);
  var release=Mr("Release",rt,mod.TypeSystem.Void,true);
  var destroy=Mr("Destroy",obj,mod.TypeSystem.Void,false,obj);
  var type=new TypeDefinition("Fixture","Owner",TypeAttributes.Public,Tr("UnityEngine.MonoBehaviour"));mod.Types.Add(type);
  var field=new FieldDefinition("T",FieldAttributes.Private,rt);type.Fields.Add(field);var v=new V(K.TextureField,4,field);bool Match(V a)=>a.Kind==K.TextureField&&a.F==field;
  int n=0;void Check(bool a){Need(a);n++;}
  Check(ConstructorShape(ctor,o)==2);Check(ConstructorShape(Mr(".ctor",rt,mod.TypeSystem.Void,true,Tr("UnityEngine.RenderTextureDescriptor")),o)==4);
  Check(ConstructorShape(Mr(".ctor",rt,mod.TypeSystem.Void,true,mod.TypeSystem.Int32,mod.TypeSystem.Int32,mod.TypeSystem.Int32,mod.TypeSystem.Int32),o)==5);
  Check(CtorArg(new V(K.Int,4),fmt,o)==0&&CtorArg(new V(K.IntField),mod.TypeSystem.Int32,o)==1&&CtorArg(default,fmt,o)==4);
  Check(UseKind(Instruction.Create(OpCodes.Call,blit),blit,new[]{v,default,default,new V(K.Int,12)},Match,o)==0);
  Check(UseKind(Instruction.Create(OpCodes.Call,blit),blit,new[]{default,v,default,new V(K.Int,12)},Match,o)==1);
  Check(UseKind(Instruction.Create(OpCodes.Call,blit),blit,new[]{v,v,default,new V(K.Int,12)},Match,o)==2);
  Check(UseKind(Instruction.Create(OpCodes.Callvirt,set),set,new[]{default,default,v},Match,o)==3);
  Check(UseKind(Instruction.Create(OpCodes.Callvirt,create),create,new[]{v},Match,o)==4);
  Check(UseKind(Instruction.Create(OpCodes.Callvirt,release),release,new[]{v},Match,o)==5);
  Check(UseKind(Instruction.Create(OpCodes.Call,destroy),destroy,new[]{v},Match,o)==9);
  Check(UseKind(Instruction.Create(OpCodes.Callvirt,release),release,new[]{default(V)},Match,o)==11);
  var draw=new MethodDefinition("OnRenderImage",MethodAttributes.Private,mod.TypeSystem.Void){HasThis=true};type.Methods.Add(draw);draw.Parameters.Add(new ParameterDefinition(rt));draw.Parameters.Add(new ParameterDefinition(rt));draw.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));
  Check(MethodRole(draw,o)==9&&ComponentBase(type,o));draw.Parameters.RemoveAt(1);Check(MethodRole(draw,o)==14);
  var writer=new MethodDefinition("Awake",MethodAttributes.Private,mod.TypeSystem.Void){HasThis=true};type.Methods.Add(writer);var il=writer.Body.GetILProcessor();
  il.Append(il.Create(OpCodes.Ldarg_0));il.Append(il.Create(OpCodes.Ldc_I4_8));il.Append(il.Create(OpCodes.Ldc_I4_8));il.Append(il.Create(OpCodes.Ldc_I4_0));il.Append(il.Create(OpCodes.Ldc_I4_1));il.Append(il.Create(OpCodes.Newobj,ctor));il.Append(il.Create(OpCodes.Stfld,field));il.Append(il.Create(OpCodes.Ret));
  InspectSources=true;InspectBindings=true;InspectResources=true;
  var e=Solve(writer,new(),o);Need(e!=null);Check(e!.ResourceStores.Count==1&&e.ResourceCalls.Count==1&&e.ResourceStores[0].Value.Site==e.ResourceCalls[0].Site);
  Check(e.ResourceCalls[0].Args.All(x=>x.Kind==K.Int)&&DominatesTexture(TextureGraph(writer),e.ResourceCalls[0].Site,e.ResourceStores[0].Site));
  Check(MethodRole(writer,o)==1&&MethodReferences(draw,new[]{writer,draw}).Sum()==0);
  Need(n==17);InspectResources=false;InspectSources=false;InspectBindings=false;Console.WriteLine("GT_TEXTURE_RESOURCE_CONTRACT_CONTROLS_PASS="+n);
 }

 // Separate dimension mode: static category/producer shape only. No evaluation
 // of integer expressions, no cross-method propagation, no private scalar values.
 static int ScalarGetter(MethodReference r,Dictionary<string,HashSet<string>> o)
 {
  if(!Plain(r)||!I32(r.ReturnType)||r.Parameters.Count!=0)return 7;
  if(!r.HasThis&&T(r.DeclaringType,"UnityEngine.Screen",o)&&r.Name is "get_width" or "get_height")return 4;
  if(r.HasThis&&T(r.DeclaringType,"UnityEngine.Camera",o)&&r.Name is "get_pixelWidth" or "get_pixelHeight" or "get_scaledPixelWidth" or "get_scaledPixelHeight")return 5;
  if(r.HasThis&&TextureType(r.DeclaringType,o)&&r.Name is "get_width" or "get_height")return 6;
  return 7;
 }
 static int? ScalarOperation(Code c)=>c switch
 {
  Code.Add or Code.Sub or Code.Mul or Code.Div or Code.Div_Un or Code.Rem or Code.Rem_Un or Code.Shl or Code.Shr or Code.Shr_Un or Code.And or Code.Or or Code.Xor=>2,
  Code.Conv_I4 or Code.Conv_U4 or Code.Neg or Code.Not=>1,_=>null
 };
 static int ScalarKind(V v)=>v.Kind switch
 {
  K.Int=>1,K.ScalarArg=>2,K.IntField=>3,K.ScalarCall when int.TryParse(v.Text,out int k)&&k is >=4 and <=7=>k,K.ScalarExpression=>8,_=>0
 };
 static int ScalarRoots(V v)
 {
  int k=ScalarKind(v);
  if(k is >=1 and <=7)return 1<<(k-1);
  return k==8&&int.TryParse(v.Text,out int n)&&n is >0 and <128?n:0;
 }
 static int FormatCategory(V v,Dictionary<int,List<string>> table,int definitionCount)
 {
  if(v.Kind!=K.Int||definitionCount!=1)return 0;
  if(!table.TryGetValue(v.Site,out var q)||q.Count!=1)return 1;
  int k=Array.IndexOf(FormatColumns,q[0]);return k>=3?k:2;
 }
 static void GatherFormat(TypeDefinition t,Dictionary<int,List<string>> table)
 {
  Need(t.IsEnum);
  foreach(var f in t.Fields)
  {
   if(!f.IsStatic||!f.IsLiteral||!f.HasConstant)continue;
   Need(f.Constant is int);
   int n=(int)f.Constant;if(!table.TryGetValue(n,out var q)){q=new();table.Add(n,q);}q.Add(f.Name);
  }
 }

 // Exact static extent witness, separate from the unchanged allocation shape.
 // Operands come from the final fixed-point replay, not a lexical guess.
 // Only signed division and arithmetic right shift of a positive camera extent
 // by a bounded power of two are admitted. No runtime camera identity claimed.
 static readonly string[] ExtentGetters={"get_pixelWidth","get_pixelHeight","get_scaledPixelWidth","get_scaledPixelHeight"};
 static readonly Dictionary<string,int> CameraGetterDefinitions=new(StringComparer.Ordinal);
 static readonly string[] ExtentReasons={"admitted","root_not_expression","unresolved_operands","unsupported_operation_or_factor","unresolved_camera_getter","wrong_axis","non_dominating_or_cyclic"};
 static readonly string[] ExtentScales={"unadmitted","identity","half","quarter","eighth","sixteenth"};
 readonly record struct ExtentWitness(int Getter,int Operation,int Scale,int Reason);
 static int ExtentFactor(Code op,int n)
 {
  if(op==Code.Div)return n switch{1=>1,2=>2,4=>3,8=>4,16=>5,_=>0};
  if(op==Code.Shr&&n>=0&&n<=4)return n+1;
  return 0;
 }
 static ExtentWitness WitnessExtent(MethodDefinition m,Events e,V value,int ctor,int axis,Dictionary<string,HashSet<string>> o)
 {
  if(value.Kind!=K.ScalarExpression||value.Site<0||value.Site>=ctor)return new(0,0,0,1);
  int at=value.Site;var il=m.Body.Instructions;
  if(!e.ScalarOperands.TryGetValue(at,out var operands)||operands.Length!=2||operands[0].Kind!=K.ScalarCall||ScalarKind(operands[0])!=5||operands[1].Kind!=K.Int)return new(0,0,0,2);
  var op=il[at].OpCode.Code;int scale=ExtentFactor(op,operands[1].Site);
  if(scale==0)return new(0,0,0,3);
  int getter=operands[0].Site;
  if(getter<0||getter>=at||il[getter].Operand is not MethodReference r||!ValidCall(il[getter],r)||ScalarGetter(r,o)!=5||r.DeclaringType.Scope is not AssemblyNameReference scope)return new(0,0,0,4);
  int g=Array.IndexOf(ExtentGetters,r.Name);
  if(g<0||CameraGetterDefinitions.GetValueOrDefault(scope.FullName+"|"+r.Name)!=1)return new(0,0,0,4);
  if(g%2!=axis)return new(g+1,0,0,5);
  var edges=TextureGraph(m);
  if(!DominatesTexture(edges,getter,at)||!DominatesTexture(edges,at,ctor)||ReachTexture(edges,at,getter)||ReachTexture(edges,ctor,at))return new(g+1,0,0,6);
  return new(g+1,op==Code.Div?1:2,scale,0);
 }
 static object ExactExtent(MethodDefinition writer,Events e,V[] args,int ctor,Dictionary<string,HashSet<string>> o)
 {
  var a=Enumerable.Range(0,2).Select(j=>WitnessExtent(writer,e,args[j],ctor,j,o)).ToArray();
  bool both=a.All(x=>x.Reason==0);
  bool matchedBasis=both&&(a[0].Getter-1)/2==(a[1].Getter-1)/2;
  bool matchedScale=both&&a[0].Scale==a[1].Scale;
  return new {status=both&&matchedBasis&&matchedScale?"STATIC_MATCHED_CAMERA_EXTENT_FORMULA":"STATIC_EXTENT_BOUNDARY_OPEN",
   axis_columns=new[]{"width","height"},getter_columns=new[]{"unadmitted","pixel_width","pixel_height","scaled_pixel_width","scaled_pixel_height"},
   operation_columns=new[]{"unadmitted","signed_division","arithmetic_right_shift"},scale_columns=ExtentScales,reason_columns=ExtentReasons,
   getter_categories=a.Select(x=>x.Getter).ToArray(),operation_categories=a.Select(x=>x.Operation).ToArray(),scale_categories=a.Select(x=>x.Scale).ToArray(),reason_categories=a.Select(x=>x.Reason).ToArray(),
   admitted_axes=a.Count(x=>x.Reason==0),matched_camera_dimension_basis=matchedBasis,matched_scale=matchedScale,
   positive_input_domain_only=true,raw_private_names_or_values_exported=false,camera_receiver_identity_verified=false,runtime_dimensions_verified=false,
   source_asset_camera_viewport_verified=false,native_spatial_layout_verified=false,runtime_binding_verified=false,production=false,game=false,device=false,XAPK=false};
 }
 static void ExtentSelftest()
 {
  int n=0;void Check(bool b){Need(b);n++;}
  Check(ExtentFactor(Code.Div,2)==2&&ExtentFactor(Code.Div,4)==3&&ExtentFactor(Code.Div,8)==4&&ExtentFactor(Code.Div,16)==5);
  Check(ExtentFactor(Code.Div,1)==1&&ExtentFactor(Code.Div,0)==0&&ExtentFactor(Code.Div,-2)==0&&ExtentFactor(Code.Div,3)==0);
  Check(ExtentFactor(Code.Shr,0)==1&&ExtentFactor(Code.Shr,4)==5&&ExtentFactor(Code.Shr,5)==0&&ExtentFactor(Code.Shr,32)==0&&ExtentFactor(Code.Shr,-1)==0);
  Check(ExtentFactor(Code.Div_Un,2)==0&&ExtentFactor(Code.Shr_Un,1)==0&&ExtentFactor(Code.Mul,2)==0);
  foreach(int v in new[]{1,2,3,7,8,15,16,17,63,64,65,127,128,129,1920,1081,int.MaxValue})
   for(int k=0;k<=4;k++)Need(v/(1<<k)==v>>k);
  Check(true);
  using var mod=ModuleDefinition.CreateModule("ExtentFixture",ModuleKind.Dll);
  var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));
  var o=EngineTypes.Concat(MoreTextureTypes).Concat(ResourceTypes).Concat(DimensionTypes).ToDictionary(t=>t,t=>new HashSet<string>{scope.FullName});
  TypeReference Tr(string name){int j=name.LastIndexOf('.');return new TypeReference(name[..j],name[(j+1)..],mod,scope);}
  var cam=Tr("UnityEngine.Camera");
  var width=new MethodReference("get_pixelWidth",mod.TypeSystem.Int32,cam){HasThis=true};
  var owner=new TypeDefinition("Fixture","Owner",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(owner);
  var m=new MethodDefinition("Extent",MethodAttributes.Static|MethodAttributes.Public,mod.TypeSystem.Int32);owner.Methods.Add(m);
  var il=m.Body.GetILProcessor();
  il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Callvirt,width));il.Append(il.Create(OpCodes.Ldc_I4_2));il.Append(il.Create(OpCodes.Div));il.Append(il.Create(OpCodes.Ret));
  string key=scope.FullName+"|"+width.Name;CameraGetterDefinitions.Add(key,1);
  InspectDimensions=true;var e=Solve(m,new(),o);InspectDimensions=false;Need(e!=null);
  V root=new(K.ScalarExpression,3,Text:"17");
  Check(WitnessExtent(m,e!,root,4,0,o)==new ExtentWitness(1,1,2,0));
  Check(WitnessExtent(m,e!,root,4,1,o).Reason==5);
  Check(WitnessExtent(m,e!,default,4,0,o).Reason==1);
  CameraGetterDefinitions[key]=2;Check(WitnessExtent(m,e!,root,4,0,o).Reason==4);
  CameraGetterDefinitions[key]=1;
  var saved=e!.ScalarOperands[3];e.ScalarOperands[3]=new[]{saved[1],saved[0]};Check(WitnessExtent(m,e,root,4,0,o).Reason==2);
  e.ScalarOperands[3]=new[]{saved[0],new V(K.Int,0)};Check(WitnessExtent(m,e,root,4,0,o).Reason==3);
  e.ScalarOperands[3]=saved;CameraGetterDefinitions.Clear();
  Need(n==11);Console.WriteLine("GT_MANAGED_EXTENT_CONTROLS_PASS="+n);
 }

 // Receiver tokens are static producer identities, not object identities.
 static V CameraReturnToken(MethodDefinition m,int j,Instruction i,MethodReference r,Dictionary<string,HashSet<string>> o)
 {
  if(!ValidCall(i,r))return default;
  if(Plain(r)&&T(r.ReturnType,"UnityEngine.Camera",o))return new V(K.CameraReturn,j);
  if(r is GenericInstanceMethod g&&g.GenericArguments.Count==1&&T(g.GenericArguments[0],"UnityEngine.Camera",o)&&g.ElementMethod.HasThis&&g.ElementMethod.Parameters.Count==0&&g.ElementMethod.Name=="GetComponent"&&g.ElementMethod.GenericParameters.Count==1&&g.ElementMethod.ReturnType is GenericParameter gp&&gp.Type==GenericParameterType.Method&&gp.Position==0&&new[]{"UnityEngine.Component","UnityEngine.GameObject"}.Contains(g.DeclaringType.FullName,StringComparer.Ordinal)&&Bound(g.DeclaringType,o))
   return new V(K.CameraComponentReturn,j);
  return default;
 }
 static readonly string[] CameraTokenColumns={"unknown","typed_argument","conditional_owner_field","typed_return_site","generic_component_return_site"};
 static int CameraToken(V v)=>v.Kind switch{K.CameraArg=>1,K.CameraField=>2,K.CameraReturn=>3,K.CameraComponentReturn=>4,_=>0};
 static int ReceiverRelation(V a,V b)
 {
  if(CameraToken(a)==0||CameraToken(b)==0)return 0;
  if(a.Kind==K.CameraField&&b.Kind==K.CameraField&&a.F!=null&&a.F==b.F)return 2;
  if(a==b)return 3;
  return 1;
 }
 static object CameraReceiverReport(MethodDefinition writer,Dictionary<MethodDefinition,Events> solved,V[] args,int ctor,Dictionary<string,HashSet<string>> o,string privateOwner,out object componentReceiver)
 {
  var e=solved[writer];var il=writer.Body.Instructions;var graph=TextureGraph(writer);
  var a=new V[2];var proven=new bool[2];
  for(int j=0;j<2;j++)
  {
   var witness=WitnessExtent(writer,e,args[j],ctor,j,o);
   if(witness.Reason!=0)continue;
   var getter=e.ScalarOperands[args[j].Site][0].Site;
   if(!e.CameraGetterReceivers.TryGetValue(getter,out var v)||CameraToken(v)==0)continue;
   if(v.Kind==K.CameraArg){int k=v.Site-(writer.HasThis?1:0);if(k<0||k>=writer.Parameters.Count||!T(writer.Parameters[k].ParameterType,"UnityEngine.Camera",o))continue;}
   else if(v.Site<0||v.Site>=getter||!DominatesTexture(graph,v.Site,getter)||ReachTexture(graph,getter,v.Site))continue;
   a[j]=v;proven[j]=true;
  }
  int relation=ReceiverRelation(a[0],a[1]);
  FieldDefinition? f=relation==2?a[0].F:null;
  var module=writer.Module.GetTypes().SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
  int stores=0,addresses=0;var kinds=new int[CameraTokenColumns.Length];int admitted=0;var roles=new int[RoleColumns.Length];
  int exactThis=0,dominantStore=0;
  if(f!=null)
  {
   foreach(var m in module)foreach(var ins in m.Body.Instructions)if(ins.Operand is FieldDefinition d&&d==f)
   {if(ins.OpCode.Code is Code.Stfld or Code.Stsfld)stores++;if(ins.OpCode.Code is Code.Ldflda or Code.Ldsflda)addresses++;}
   foreach(var pair in solved)foreach(var s in pair.Value.CameraStores.Where(x=>x.Field==f))
   {admitted++;kinds[CameraToken(s.Value)]++;roles[MethodRole(pair.Key,o)]++;
    if(s.Value.Kind==K.CameraComponentReturn&&pair.Value.CameraComponentReceivers.TryGetValue(s.Value.Site,out var receiver)&&receiver.Kind==K.This)
    {var g=TextureGraph(pair.Key);if(DominatesTexture(g,s.Value.Site,s.Site)&&!ReachTexture(g,s.Site,s.Value.Site)){exactThis++;if(AllNormalReturnsAfter(pair.Key,g,s.Site))dominantStore++;}}
   }
  }
  var t=writer.DeclaringType;Need(!t.IsNested&&writer.Module.Assembly.Name.Name=="Assembly-CSharp");
  using(var stream=new FileStream(privateOwner,FileMode.CreateNew))JsonSerializer.Serialize(stream,new {assembly=writer.Module.Assembly.Name.Name+".dll",ns=t.Namespace,name=t.Name});
  componentReceiver=new {status="OBSERVED_COMPONENT_CAMERA_RECEIVER",admitted_owner_stores=admitted,exact_this_getcomponent_stores=exactThis,stores_dominating_normal_returns=dominantStore,private_type_tuple_staged=true,runtime_component_identity_verified=false,raw_private_names_or_values_exported=false};
  return new {status="OBSERVED_STATIC_CAMERA_GETTER_RECEIVER_TOKENS",receiver_columns=CameraTokenColumns,
   relation_columns=new[]{"unavailable","distinct_static_tokens","conditional_same_field","same_static_producer"},
   receiver_categories=a.Select(CameraToken).ToArray(),receiver_witnesses=proven,relation,
   field_module_store_sites=stores,field_module_address_sites=addresses,field_admitted_owner_stores=admitted,field_store_value_categories=kinds,writer_role_columns=RoleColumns,writer_role_counts=roles,
   same_runtime_camera_verified=false,source_scene_camera_identity_verified=false,source_asset_camera_viewport_verified=false,runtime_dimensions_verified=false,raw_private_names_or_values_exported=false,production=false,game=false,device=false,XAPK=false};
 }
 static void CameraReceiverSelftest()
 {
  int n=0;void Check(bool b){Need(b);n++;}
  using var mod=ModuleDefinition.CreateModule("CameraReceiverFixture",ModuleKind.Dll);
  var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));
  var o=EngineTypes.Concat(MoreTextureTypes).Concat(ResourceTypes).Concat(DimensionTypes).Concat(new[]{"UnityEngine.Component","UnityEngine.GameObject"}).Distinct().ToDictionary(t=>t,t=>new HashSet<string>{scope.FullName});
  TypeReference Tr(string name){int j=name.LastIndexOf('.');return new TypeReference(name[..j],name[(j+1)..],mod,scope);}
  var cam=Tr("UnityEngine.Camera");var owner=new TypeDefinition("Fixture","Owner",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(owner);
  var field=new FieldDefinition("Cam",FieldAttributes.Private,cam);owner.Fields.Add(field);
  var other=new FieldDefinition("Other",FieldAttributes.Private,cam);owner.Fields.Add(other);
  var getter=new MethodReference("get_pixelWidth",mod.TypeSystem.Int32,cam){HasThis=true};
  var main=new MethodReference("get_main",cam,cam){HasThis=false};
  var method=new MethodDefinition("Measure",MethodAttributes.Public,mod.TypeSystem.Int32){HasThis=true};owner.Methods.Add(method);
  method.Body.Variables.Add(new VariableDefinition(cam));
  var il=method.Body.GetILProcessor();
  il.Append(il.Create(OpCodes.Ldarg_0));il.Append(il.Create(OpCodes.Ldfld,field));il.Append(il.Create(OpCodes.Stloc_0));il.Append(il.Create(OpCodes.Ldloc_0));il.Append(il.Create(OpCodes.Callvirt,getter));il.Append(il.Create(OpCodes.Ret));
  InspectDimensions=true;InspectCameraReceivers=true;
  var e=Solve(method,new(),o);Need(e!=null);
  Check(e!.CameraGetterReceivers[4]==new V(K.CameraField,1,field));
  Check(ReceiverRelation(new V(K.CameraField,1,field),new V(K.CameraField,2,field))==2);
  Check(ReceiverRelation(new V(K.CameraField,1,field),new V(K.CameraField,2,other))==1);
  Check(ReceiverRelation(new V(K.CameraArg,1),new V(K.CameraArg,1))==3);
  Check(ReceiverRelation(new V(K.CameraReturn,1),new V(K.CameraReturn,2))==1);
  Check(ReceiverRelation(default,new V(K.CameraArg,1))==0);
  Check(CameraReturnToken(method,0,Instruction.Create(OpCodes.Call,main),main,o)==new V(K.CameraReturn,0));
  var component=Tr("UnityEngine.Component");
  var generic=new MethodReference("GetComponent",mod.TypeSystem.Void,component){HasThis=true};
  var gp=new GenericParameter("T",generic);generic.GenericParameters.Add(gp);generic.ReturnType=gp;
  var instance=new GenericInstanceMethod(generic);instance.GenericArguments.Add(cam);
  Check(CameraReturnToken(method,0,Instruction.Create(OpCodes.Callvirt,instance),instance,o)==new V(K.CameraComponentReturn,0));
  var wrong=new GenericInstanceMethod(generic);wrong.GenericArguments.Add(mod.TypeSystem.Int32);
  Check(CameraToken(CameraReturnToken(method,0,Instruction.Create(OpCodes.Callvirt,wrong),wrong,o))==0);
  var assign=new MethodDefinition("Assign",MethodAttributes.Public,mod.TypeSystem.Void){HasThis=true};owner.Methods.Add(assign);
  var ai=assign.Body.GetILProcessor();ai.Append(ai.Create(OpCodes.Ldarg_0));ai.Append(ai.Create(OpCodes.Call,main));ai.Append(ai.Create(OpCodes.Stfld,field));ai.Append(ai.Create(OpCodes.Ret));
  var es=Solve(assign,new(),o);Need(es!=null);Check(es!.CameraStores.Count==1&&es.CameraStores[0].Field==field&&CameraToken(es.CameraStores[0].Value)==3);
  InspectCameraReceivers=false;InspectDimensions=false;Need(n==10);Console.WriteLine("GT_CAMERA_RECEIVER_CONTROLS_PASS="+n);
  var own=new MethodDefinition("Acquire",MethodAttributes.Public,cam){HasThis=true};owner.Methods.Add(own);var oi=own.Body.GetILProcessor();oi.Append(oi.Create(OpCodes.Ldarg_0));oi.Append(oi.Create(OpCodes.Call,instance));oi.Append(oi.Create(OpCodes.Ret));
  InspectCameraReceivers=true;var se=Solve(own,new(),o);InspectCameraReceivers=false;Need(se!=null&&se.CameraComponentReceivers.Count==1&&se.CameraComponentReceivers[1].Kind==K.This);Console.WriteLine("GT_COMPONENT_THIS_CONTROL_PASS=1");
 }
 static object DimensionCensus(ModuleDefinition mod,Dictionary<string,HashSet<string>> o,Dictionary<int,List<string>> format,out object exactExtent,out object cameraReceivers,string privateOwner,out object componentReceiver)
 {
  var all=mod.GetTypes().SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
  var origin=all.Single(m=>m.Body.Instructions.Any(i=>i.OpCode.Code==Code.Ldstr&&i.Operand is string st&&st==Target));
  var owner=all.Where(m=>m.DeclaringType==origin.DeclaringType).ToArray();
  var first=Solve(origin,new(),o);Need(first!=null&&first.MaterialFields.Count==1);
  var solved=new Dictionary<MethodDefinition,Events>();
  foreach(var m in owner){var e=Solve(m,first!.MaterialFields,o);Need(e!=null);solved.Add(m,e!);}
  Need(solved.Count==22);
  var draw=solved.Single(x=>x.Value.ExactBlitOperands.Count==1);
  var src=draw.Value.ExactBlitOperands[0].Source;Need(src.Kind==K.TextureField&&src.F!=null);
  var writers=solved.SelectMany(x=>x.Value.ResourceStores.Where(w=>w.Field==src.F).Select(w=>(Method:x.Key,Store:w))).ToArray();
  Need(writers.Length==1&&writers[0].Store.Value.Kind==K.TextureNew);
  var writer=writers[0].Method;var store=writers[0].Store;
  var ctor=solved[writer].ResourceCalls.Single(x=>x.Site==store.Value.Site&&x.Ins.OpCode.Code==Code.Newobj);
  Need(ConstructorShape(ctor.Method,o)==2&&ctor.Args.Length==4);
  var argKinds=ctor.Args.Select(ScalarKind).ToArray();var roots=ctor.Args.Select(ScalarRoots).ToArray();
  exactExtent=ExactExtent(writer,solved[writer],ctor.Args,ctor.Site,o);
  cameraReceivers=CameraReceiverReport(writer,solved,ctor.Args,ctor.Site,o,privateOwner,out componentReceiver);
  var callerCounts=Enumerable.Range(0,2).Select(_=>new int[ScalarColumns.Length]).ToArray();
  var callerRoles=new int[RoleColumns.Length];var directMapped=new bool[2];int callSites=0,callerMethods=0;
  for(int j=0;j<2;j++)
  {
   var v=ctor.Args[j];int k=v.Site-(writer.HasThis?1:0);
   directMapped[j]=v.Kind==K.ScalarArg&&k>=0&&k<writer.Parameters.Count&&I32(writer.Parameters[k].ParameterType);
  }
  foreach(var (m,e) in solved)
  {
   var calls=e.DimensionCalls.Where(x=>x.Target==writer).ToArray();
   if(calls.Length==0)continue;callerMethods++;
   foreach(var call in calls)
   {
    callSites++;callerRoles[MethodRole(m,o)]++;
    Need(call.Args.Length==writer.Parameters.Count+(writer.HasThis?1:0));
    for(int j=0;j<2;j++)
    {if(directMapped[j]){Need(ctor.Args[j].Site>=0&&ctor.Args[j].Site<call.Args.Length);callerCounts[j][ScalarKind(call.Args[ctor.Args[j].Site])]++;}}
   }
  }
  var depth=ctor.Args[2];int depthClass=depth.Kind!=K.Int?0:depth.Site==0?1:depth.Site==16?2:depth.Site==24?3:depth.Site==32?4:5;
  int fmtDefs=o["UnityEngine.RenderTextureFormat"].Count;
  return new {status="OBSERVED_SHARED_RENDER_TEXTURE_ALLOCATION_ARGUMENT_SHAPES",owner_methods=owner.Length,solved_methods=solved.Count,
   scalar_columns=ScalarColumns,constructor_slot_columns=new[]{"width","height","depth","format"},constructor_slot_kinds=argKinds,
   scalar_root_columns=ScalarColumns.Skip(1).Take(7).ToArray(),constructor_root_masks=roots,
   depth_class_columns=new[]{"unknown","zero","standard_16","standard_24","standard_32","other_literal"},depth_class=depthClass,
   format_category_columns=FormatColumns,format_category=FormatCategory(ctor.Args[3],format,fmtDefs),format_enum_definition_count=fmtDefs,
   direct_dimension_parameter_map=directMapped,dimension_caller_argument_counts=callerCounts,
   exact_owner_writer_call_sites=callSites,exact_owner_writer_caller_methods=callerMethods,caller_role_columns=RoleColumns,caller_role_site_counts=callerRoles,
   total_exact_module_writer_reference_counts=MethodReferences(writer,all),
   symbolic_integer_expression_only=true,public_enum_category_only=true,raw_private_names_or_values_exported=false,
   runtime_dimensions_verified=false,runtime_format_verified=false,interprocedural_dataflow_verified=false,resource_contents_verified=false,engine_callback_execution_verified=false,production=false,game=false,device=false,XAPK=false};
 }
 static void DimensionSelftest()
 {
  using var mod=ModuleDefinition.CreateModule("DimensionFixture",ModuleKind.Dll);
  var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));var o=EngineTypes.Concat(MoreTextureTypes).Concat(ResourceTypes).Concat(DimensionTypes).ToDictionary(t=>t,t=>new HashSet<string>{scope.FullName});
  TypeReference Tr(string n){int j=n.LastIndexOf('.');return new TypeReference(n[..j],n[(j+1)..],mod,scope);}
  var cam=Tr("UnityEngine.Camera");var screen=Tr("UnityEngine.Screen");var rt=Tr(EngineTypes[5]);var fmt=Tr("UnityEngine.RenderTextureFormat");
  MethodReference Mr(string n,TypeReference d,TypeReference ret,bool instance,params TypeReference[] ps)
  {var r=new MethodReference(n,ret,d){HasThis=instance};foreach(var t in ps)r.Parameters.Add(new ParameterDefinition(t));return r;}
  var width=Mr("get_width",screen,mod.TypeSystem.Int32,false);var height=Mr("get_pixelHeight",cam,mod.TypeSystem.Int32,true);
  var tex=Mr("get_width",rt,mod.TypeSystem.Int32,true);
  int n=0;void Check(bool b){Need(b);n++;}
  Check(ScalarGetter(width,o)==4&&ScalarGetter(height,o)==5&&ScalarGetter(tex,o)==6);
  Check(ScalarGetter(Mr("get_width",cam,mod.TypeSystem.Int32,true),o)==7);
  Check(ScalarGetter(Mr("get_width",screen,mod.TypeSystem.Single,false),o)==7);
  Check(ScalarRoots(new V(K.ScalarArg,1))==2&&ScalarRoots(new V(K.Int,8))==1);
  Check(ScalarRoots(new V(K.ScalarExpression,1,Text:"9"))==9&&ScalarRoots(default)==0);
  Check(ScalarOperation(Code.Div)==2&&ScalarOperation(Code.Conv_I4)==1&&ScalarOperation(Code.Conv_R4)==null);
  var type=new TypeDefinition("Fixture","Owner",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(type);
  var f=new FieldDefinition("T",FieldAttributes.Private,rt);type.Fields.Add(f);
  var ctor=Mr(".ctor",rt,mod.TypeSystem.Void,true,mod.TypeSystem.Int32,mod.TypeSystem.Int32,mod.TypeSystem.Int32,fmt);
  var m=new MethodDefinition("Init",MethodAttributes.Private,mod.TypeSystem.Void){HasThis=true};type.Methods.Add(m);m.Parameters.Add(new ParameterDefinition(mod.TypeSystem.Int32));m.Body.Variables.Add(new VariableDefinition(mod.TypeSystem.Int32));
  var il=m.Body.GetILProcessor();
  il.Append(il.Create(OpCodes.Call,width));il.Append(il.Create(OpCodes.Ldc_I4_2));il.Append(il.Create(OpCodes.Div));il.Append(il.Create(OpCodes.Stloc_0));
  il.Append(il.Create(OpCodes.Ldarg_0));il.Append(il.Create(OpCodes.Ldloc_0));il.Append(il.Create(OpCodes.Ldarg_1));il.Append(il.Create(OpCodes.Ldc_I4_0));il.Append(il.Create(OpCodes.Ldc_I4_1));il.Append(il.Create(OpCodes.Newobj,ctor));il.Append(il.Create(OpCodes.Stfld,f));il.Append(il.Create(OpCodes.Ret));
  var caller=new MethodDefinition("Caller",MethodAttributes.Private,mod.TypeSystem.Void){HasThis=true};type.Methods.Add(caller);var c=caller.Body.GetILProcessor();c.Append(c.Create(OpCodes.Ldarg_0));c.Append(c.Create(OpCodes.Call,width));c.Append(c.Create(OpCodes.Call,m));c.Append(c.Create(OpCodes.Ret));
  InspectBindings=true;InspectSources=true;InspectResources=true;InspectDimensions=true;
  var e=Solve(m,new(),o);Need(e!=null);var args=e!.ResourceCalls.Single(x=>x.Ins.OpCode.Code==Code.Newobj).Args;
  Check(args.Select(ScalarKind).SequenceEqual(new[]{8,2,1,1}));
  Check(ScalarRoots(args[0])==9&&ScalarRoots(args[1])==2);
  var calls=Solve(caller,new(),o);Need(calls!=null);Check(calls!.DimensionCalls.Count==1&&calls.DimensionCalls[0].Target==m&&ScalarKind(calls.DimensionCalls[0].Args[1])==4);
  var table=new Dictionary<int,List<string>>{{1,new(){"ARGBHalf"}},{2,new(){"ARGB32","Default"}},{3,new(){"UnknownPublicMember"}}};
  Check(FormatCategory(new V(K.Int,1),table,1)==Array.IndexOf(FormatColumns,"ARGBHalf"));
  Check(FormatCategory(new V(K.Int,2),table,1)==1&&FormatCategory(new V(K.Int,3),table,1)==2);
  Check(FormatCategory(default,table,1)==0&&FormatCategory(new V(K.Int,1),table,2)==0);
  Need(n==12);InspectDimensions=false;InspectResources=false;InspectSources=false;InspectBindings=false;Console.WriteLine("GT_TEXTURE_ALLOCATION_ARGUMENT_CONTROLS_PASS="+n);
 }
 static object BindingCensus(ModuleDefinition mod,Dictionary<string,HashSet<string>> o,string? privateOutput=null)
 {
  var all=mod.GetTypes().SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToArray();
  var origin=all.Single(m=>m.Body.Instructions.Any(i=>i.OpCode.Code==Code.Ldstr&&i.Operand is string s&&s==Target));
  var owner=all.Where(m=>m.DeclaringType==origin.DeclaringType).ToArray();
  var first=Solve(origin,new(),o);var fields=first?.MaterialFields??new HashSet<FieldDefinition>();
  var sum=new Events();int solved=0,skipped=0,originSolved=0,drawMethods=0,receiverMethods=0,pass12Methods=0;
  var privateRows=new List<object>();var solvedEvents=new Dictionary<MethodDefinition,Events>();
  foreach(var m in owner)
  {
   var e=Solve(m,fields,o);if(e==null){skipped++;continue;}solved++;if(m==origin)originSolved++;
   sum.Join(e);if(e.Get("draw")>0)drawMethods++;if(e.Get("receiver")>0)receiverMethods++;
   if(e.Get("draw_0_0")+e.Get("draw_1_0")+e.Get("draw_2_0")>0)pass12Methods++;
   if(privateOutput!=null)solvedEvents.Add(m,e);
   if(privateOutput!=null&&!InspectSources&&e.TextureSites.Count>0)
   {
    Need(e.Pass12Sites.Count<=1);var edges=TextureGraph(m);
    foreach(var t in e.TextureSites)
    {
     bool same=e.Pass12Sites.Count==1;
     privateRows.Add(new {name=t.Name,same_method=same,normal_cfg_can_reach_pass12=same&&ReachTexture(edges,t.Site,e.Pass12Sites[0]),normal_cfg_dominates_pass12=same&&DominatesTexture(edges,t.Site,e.Pass12Sites[0])});
    }
   }
  }
  if(privateOutput!=null&&InspectSources)
  {
   var draw=solvedEvents.Single(x=>x.Value.Pass12Sites.Count==1);var drawSite=draw.Value.Pass12Sites[0];
   Need(draw.Value.ExactBlitOperands.Count<=1);var exact=draw.Value.ExactBlitOperands.Count==1;
   var operands=exact?draw.Value.ExactBlitOperands[0]:default;
   var de=TextureGraph(draw.Key);
   foreach(var (m,e) in solvedEvents)
   {
    if(e.TextureSites.Count==0)continue;var edges=TextureGraph(m);bool same=m==draw.Key;
    foreach(var t in e.TextureSites)
    {
     var forward=same?Array.Empty<int>():draw.Value.DirectOwnerCalls.Where(x=>x.Target==m).Select(x=>x.Site).ToArray();
     var reverse=same?Array.Empty<int>():e.DirectOwnerCalls.Where(x=>x.Target==draw.Key).Select(x=>x.Site).ToArray();
     privateRows.Add(new {name=t.Name,same_method=same,normal_cfg_can_reach_pass12=same&&ReachTexture(edges,t.Site,drawSite),normal_cfg_dominates_pass12=same&&DominatesTexture(edges,t.Site,drawSite),
      value_kind=SourceKind(t.Value),exact_draw_operands_admitted=exact,draw_source_kind=exact?SourceKind(operands.Source):0,draw_destination_kind=exact?SourceKind(operands.Destination):0,
      source_relation=SourceRelation(t.Value,operands.Source,same&&exact),destination_relation=SourceRelation(t.Value,operands.Destination,same&&exact),
      direct_draw_to_setter_calls=forward.Length,direct_draw_to_setter_dominates_pass12=forward.Count(j=>DominatesTexture(de,j,drawSite)),
      direct_setter_to_draw_calls=reverse.Length,direct_setter_dominates_draw_call=reverse.Count(j=>DominatesTexture(edges,t.Site,j)),
      setter_dominates_normal_returns=AllNormalReturnsAfter(m,edges,t.Site),lifecycle=Lifecycle(m,draw.Key,t.Value,operands.Source,all,solvedEvents)});
    }
   }
  }
  if(privateOutput!=null)
  {
   Need(privateRows.Count==5&&sum.Get("receiver_0")==5&&sum.Get("key_0_0")==5&&pass12Methods==1&&solved==22);
   using var privateStream=new FileStream(privateOutput,FileMode.CreateNew);JsonSerializer.Serialize(privateStream,privateRows);
  }
  return new {status="OBSERVED_BILATERALBLUR_CONDITIONAL_MATERIAL_CONSUMERS",owner_methods=owner.Length,solved_methods=solved,unadmitted_methods=skipped,origin_solved=originSolved==1,
   material_field_definitions=fields.Count,field_token_reads=sum.Get("material_candidate_field_loads"),field_token_call_sites=sum.Get("field_token_call_sites"),
   draw_calls=sum.Get("draw"),material_receiver_calls=sum.Get("receiver"),other_field_argument_calls=sum.Get("other_call"),
   draw_methods=drawMethods,receiver_methods=receiverMethods,pass12_methods=pass12Methods,
   draw_api_columns=new[]{"material_set_pass","graphics_blit","command_buffer_blit"},pass_columns=PassColumns,
   draw_counts=Enumerable.Range(0,3).Select(j=>Enumerable.Range(0,3).Select(k=>sum.Get("draw_"+j+"_"+k)).ToArray()).ToArray(),
   receiver_columns=MaterialApiColumns,receiver_counts=Enumerable.Range(0,MaterialApiColumns.Length).Select(j=>sum.Get("receiver_"+j)).ToArray(),
   key_columns=KeyColumns,key_counts=Enumerable.Range(0,7).Select(j=>Enumerable.Range(0,5).Select(k=>sum.Get("key_"+j+"_"+k)).ToArray()).ToArray(),
   distinct_literal_or_direct_id_names=sum.PropertyNames.Count,distinct_owner_int_key_fields=sum.PropertyIdFields.Count,
   field_tokens_are_conditional_identity_only=true,raw_names_or_values_exported=false,material_runtime_contents_verified=false,texture_runtime_binding_verified=false,
   exact_signature_resolution_verified=false,interprocedural_dataflow_verified=false,scene_association_verified=false,production=false,game=false,device=false,XAPK=false};
 }
 static void BindingSelftest()
 {
  using var mod=ModuleDefinition.CreateModule("BindingFixture",ModuleKind.Dll);
  var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(1,0));var o=EngineTypes.ToDictionary(t=>t,t=>new HashSet<string>{scope.FullName});
  TypeReference Tr(string n){int j=n.LastIndexOf('.');return new TypeReference(n[..j],n[(j+1)..],mod,scope);}
  var sh=Tr(EngineTypes[0]);var mat=Tr(EngineTypes[1]);var tex=Tr(EngineTypes[4]);var gfx=Tr(EngineTypes[2]);
  MethodReference Mr(string n,TypeReference decl,TypeReference ret,bool instance,params TypeReference[] ps)
  {var r=new MethodReference(n,ret,decl){HasThis=instance};foreach(var x in ps)r.Parameters.Add(new ParameterDefinition(x));return r;}
  var find=Mr("Find",sh,sh,false,mod.TypeSystem.String);var ctor=Mr(".ctor",mat,mod.TypeSystem.Void,true,sh);
  var id=Mr("PropertyToID",sh,mod.TypeSystem.Int32,false,mod.TypeSystem.String);
  var set=Mr("SetTexture",mat,mod.TypeSystem.Void,true,mod.TypeSystem.Int32,tex);
  var setS=Mr("SetTexture",mat,mod.TypeSystem.Void,true,mod.TypeSystem.String,tex);
  var shaderSet=Mr("set_shader",mat,mod.TypeSystem.Void,true,sh);
  var blit=Mr("Blit",gfx,mod.TypeSystem.Void,false,tex,Tr(EngineTypes[5]),mat,mod.TypeSystem.Int32);
  var type=new TypeDefinition("Fixture","Owner",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(type);
  var mf=new FieldDefinition("M",FieldAttributes.Private,mat);var kf=new FieldDefinition("K",FieldAttributes.Static|FieldAttributes.Private,mod.TypeSystem.Int32);type.Fields.Add(mf);type.Fields.Add(kf);
  var m=new MethodDefinition("Init",MethodAttributes.Public,mod.TypeSystem.Void){HasThis=true};type.Methods.Add(m);var il=m.Body.GetILProcessor();
  void Load(){il.Append(il.Create(OpCodes.Ldarg_0));il.Append(il.Create(OpCodes.Ldfld,mf));}
  il.Append(il.Create(OpCodes.Ldarg_0));il.Append(il.Create(OpCodes.Ldstr,Target));il.Append(il.Create(OpCodes.Call,find));il.Append(il.Create(OpCodes.Newobj,ctor));il.Append(il.Create(OpCodes.Stfld,mf));
  Load();il.Append(il.Create(OpCodes.Ldstr,"_AuthoredTexA"));il.Append(il.Create(OpCodes.Call,id));il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Callvirt,set));
  Load();il.Append(il.Create(OpCodes.Ldstr,"_AuthoredTexB"));il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Callvirt,setS));
  Load();il.Append(il.Create(OpCodes.Ldsfld,kf));il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Callvirt,set));
  Load();il.Append(il.Create(OpCodes.Ldc_I4_3));il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Callvirt,set));
  Load();il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Callvirt,shaderSet));
  il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Ldnull));Load();il.Append(il.Create(OpCodes.Ldc_I4_S,(sbyte)12));il.Append(il.Create(OpCodes.Call,blit));
  il.Append(il.Create(OpCodes.Ldnull));il.Append(il.Create(OpCodes.Ldnull));Load();il.Append(il.Create(OpCodes.Ldc_I4_2));il.Append(il.Create(OpCodes.Call,blit));
  var helper=Mr("FixtureConsumer",gfx,mod.TypeSystem.Void,false,mat);Load();il.Append(il.Create(OpCodes.Call,helper));il.Append(il.Create(OpCodes.Ret));
  InspectBindings=true;
  var a=Solve(m,new HashSet<FieldDefinition>{mf},o);Need(a!=null);int n=0;void Check(bool b){Need(b);n++;}
  Check(a!.Get("field_token_call_sites")==8&&a.Get("draw")==2&&a.Get("receiver")==5&&a.Get("other_call")==1);
  Check(a.Get("receiver_0")==4&&a.Get("receiver_7")==1);
  Check(a.Get("key_0_0")==1&&a.Get("key_0_1")==1&&a.Get("key_0_2")==1&&a.Get("key_0_3")==1);
  Check(a.PropertyNames.SetEquals(new[]{"_AuthoredTexA","_AuthoredTexB"}));Check(a.PropertyIdFields.SetEquals(new[]{kf}));
  Check(a.Get("draw_1_0")==1&&a.Get("draw_1_1")==1);
  Check(PropertyIdApi(id,o));Check(!PropertyIdApi(Mr("PropertyToID",sh,mod.TypeSystem.Int64,false,mod.TypeSystem.String),o));
  Check(ReceiverApi(set,o)==0);Check(ReceiverApi(Mr("SetTexture",mat,mod.TypeSystem.Void,true,mod.TypeSystem.Int32,mod.TypeSystem.String),o)==6);
  Check(Key(new V(K.Int,3),mod.TypeSystem.String)==4);Check(Key(new V(K.LiteralString,Text:"x"),mod.TypeSystem.Int32)==4);
  Need(n==12);InspectBindings=false;Console.WriteLine("GT_MANAGED_MATERIAL_CONSUMER_CONTROLS_PASS="+n);
 }
 static int Main(string[] args)
 {
  try
  {
   if(args.Length==1&&args[0]=="--selftest"){Selftest();FlowSelftest();AritySelftest();BindingSelftest();TextureJoinSelftest();SourceSelftest();WriterSelftest();ResourceSelftest();DimensionSelftest();ExtentSelftest();CameraReceiverSelftest();return 0;}
   Need(args.Length==4);var paths=Directory.GetFiles(args[0],"*.dll");Need(paths.Length==151);
   var o=EngineTypes.Concat(MoreTextureTypes).Concat(ResourceTypes).Concat(DimensionTypes).Concat(new[]{"UnityEngine.Component","UnityEngine.GameObject"}).Distinct().ToDictionary(t=>t,t=>new HashSet<string>());
   var format=new Dictionary<int,List<string>>();
   foreach(var path in paths)
   {
    using var a=AssemblyDefinition.ReadAssembly(path,new ReaderParameters{ReadSymbols=false,InMemory=true});Need(a.Modules.Count==1);
    if(a.Name.Name!="UnityEngine"&&!a.Name.Name.StartsWith("UnityEngine.",StringComparison.Ordinal))continue;
    foreach(var t in a.MainModule.GetTypes())if(o.TryGetValue(t.FullName,out var ids))
    {Need(ids.Add(a.Name.FullName));if(t.FullName=="UnityEngine.RenderTextureFormat")GatherFormat(t,format);
     if(t.FullName=="UnityEngine.Camera")foreach(var getter in t.Methods.Where(m=>m.IsPublic&&!m.IsStatic&&Plain(m)&&m.HasThis&&I32(m.ReturnType)&&m.Parameters.Count==0&&ExtentGetters.Contains(m.Name,StringComparer.Ordinal)))
     {string key=a.Name.FullName+"|"+getter.Name;CameraGetterDefinitions[key]=CameraGetterDefinitions.GetValueOrDefault(key)+1;}}
   }
   using var game=AssemblyDefinition.ReadAssembly(Path.Combine(args[0],"Assembly-CSharp.dll"),new ReaderParameters{ReadSymbols=false,InMemory=true});
   Need(game.Name.Name=="Assembly-CSharp"&&game.Modules.Count==1);
   LegacyArity=true;var oldFlow=FlowCensus(game.MainModule,o);var oldDiagnosis=Diagnosis(game.MainModule,o);
   LegacyArity=false;var correctedFlow=FlowCensus(game.MainModule,o);var diagnosis=Diagnosis(game.MainModule,o);
   InspectBindings=true;InspectSources=true;var binding=BindingCensus(game.MainModule,o,args[2]);InspectResources=true;var resource=ResourceCensus(game.MainModule,o);InspectDimensions=true;InspectCameraReceivers=true;var dimensions=DimensionCensus(game.MainModule,o,format,out var exactExtent,out var cameraReceivers,args[3],out var componentReceiver);InspectCameraReceivers=false;InspectDimensions=false;InspectResources=false;InspectSources=false;InspectBindings=false;
   var report=new {providers_read=paths.Length,target_type_definition_counts=EngineTypes.Select(t=>o[t].Count).ToArray(),prior=Census(game.MainModule,o),prior_flow=oldFlow,prior_rejections=oldDiagnosis,observed=correctedFlow,rejections=diagnosis,material_consumers=binding,resource_contract=resource,allocation_arguments=dimensions,exact_extent=exactExtent,camera_receivers=cameraReceivers,component_receiver=componentReceiver};
   using var outp=new FileStream(args[1],FileMode.CreateNew);JsonSerializer.Serialize(outp,report);
   return 0;
  }
  catch{Console.Error.WriteLine("GT_MANAGED_PASS_CONSUMER_INCONCLUSIVE");return 2;}
 }
}
