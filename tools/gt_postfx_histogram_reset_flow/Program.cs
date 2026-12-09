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

 // Bounded normal-flow and operand slice. No runtime/alias assumptions.
 sealed record Expr(string Kind,string Key,int Start);
 static int Local(Instruction i,bool store){
  var c=i.OpCode.Code;
  if(store)return c switch{Code.Stloc_0=>0,Code.Stloc_1=>1,Code.Stloc_2=>2,Code.Stloc_3=>3,Code.Stloc or Code.Stloc_S=>i.Operand is VariableDefinition v?v.Index:-1,_=>-1};
  return c switch{Code.Ldloc_0=>0,Code.Ldloc_1=>1,Code.Ldloc_2=>2,Code.Ldloc_3=>3,Code.Ldloc or Code.Ldloc_S=>i.Operand is VariableDefinition v?v.Index:-1,_=>-1};
 }
 static int Arg(MethodDefinition m,Instruction i)=>i.OpCode.Code switch{Code.Ldarg_0=>0,Code.Ldarg_1=>1,Code.Ldarg_2=>2,Code.Ldarg_3=>3,Code.Ldarg or Code.Ldarg_S=>i.Operand is ParameterDefinition p?p.Index+(m.HasThis?1:0):-1,_=>-1};
 static string FieldKey(FieldDefinition f)=>f.MetadataToken.ToInt32()!=0?f.MetadataToken.ToInt32().ToString():f.FullName;
 static Expr? Read(MethodDefinition m,ref int j,int depth=0){
  if(j<0||depth>32)return null;var il=m.Body.Instructions;
  while(j>=0&&il[j].OpCode.Code==Code.Nop)j--;
  if(j<0)return null;int at=j;var i=il[j--];var c=i.OpCode.Code;
  int n=Local(i,false);if(n>=0)return new("local",n.ToString(),at);
  n=Arg(m,i);if(n>=0)return new("arg",n.ToString(),at);
  n=Int(i);if(n!=int.MinValue)return new("int",n.ToString(),at);
  if(c==Code.Ldstr&&i.Operand is string s)return new("literal",s,at);
  if(c==Code.Ldnull||c is Code.Ldc_I8 or Code.Ldc_R4 or Code.Ldc_R8)return new("opaque","",at);
  if(c==Code.Ldsfld&&i.Operand is FieldDefinition fs&&fs.Module==m.Module)return new("field","static:"+FieldKey(fs),at);
  if(c==Code.Ldfld&&i.Operand is FieldDefinition f&&f.Module==m.Module){
   var r=Read(m,ref j,depth+1);return r is null?null:new("field",r.Kind=="arg"&&r.Key=="0"&&m.HasThis?"this:"+FieldKey(f):"opaque",r.Start);
  }
  if(c==Code.Newarr&&i.Operand is TypeReference t){
   var r=Read(m,ref j,depth+1);if(r is null)return null;
   return new(r.Kind=="int"&&r.Key=="64"&&t.MetadataType is MetadataType.Int32 or MetadataType.UInt32?"fresh64":"opaque","",r.Start);
  }
  if(c is Code.Castclass or Code.Isinst or Code.Conv_I4 or Code.Conv_U4 or Code.Conv_R4 or Code.Conv_R8 or Code.Conv_I or Code.Conv_U or Code.Neg or Code.Not){
   var r=Read(m,ref j,depth+1);return r is null?null:new("opaque","",r.Start);
  }
  if(c is Code.Add or Code.Sub or Code.Mul or Code.Div or Code.Div_Un or Code.Rem or Code.Shl or Code.Shr or Code.And or Code.Or or Code.Xor){
   var r=Read(m,ref j,depth+1);var s2=Read(m,ref j,depth+1);return r is null||s2 is null?null:new("opaque","",s2.Start);
  }
  if((Call(i)||c==Code.Newobj)&&i.Operand is MethodReference mr&&(c==Code.Newobj||mr.ReturnType.FullName!="System.Void")){
   int count=mr.Parameters.Count+(mr.HasThis&&c!=Code.Newobj?1:0);if(count>16)return null;
   var args=new List<Expr>();for(int z=0;z<count;z++){var r=Read(m,ref j,depth+1);if(r is null)return null;args.Add(r);}
   int start=args.Count==0?at:args[^1].Start;
   if(c==Code.Call&&!mr.HasThis&&U(mr.DeclaringType,"Shader")&&mr.Name=="PropertyToID"&&mr.ReturnType.FullName=="System.Int32"&&Sig(mr,"System.String")&&args.Count==1&&args[0].Kind=="literal")return new("property",args[0].Key,start);
   return new("opaque","",start);
  }
  return null;
 }
 static Expr[]? Operands(MethodDefinition m,HashSet<Instruction> ts,int call){
  var ins=m.Body.Instructions[call];if(!Call(ins)||ins.Operand is not MethodReference r||!r.HasThis||r.Parameters.Count>16)return null;
  var a=new Expr[r.Parameters.Count+1];int j=call-1;
  for(int z=a.Length-1;z>=0;z--){var x=Read(m,ref j);if(x is null)return null;a[z]=x;}
  return Chain(m,ts,a[0].Start,call)?a:null;
 }
 static bool Storage(Expr e)=>e.Kind=="local"||e.Kind=="field"&&e.Key!="opaque";
 static bool Same(Expr? a,Expr? b)=>a is not null&&b is not null&&Storage(a)&&Storage(b)&&a.Kind==b.Kind&&a.Key==b.Key;
 static bool Property(Expr? e,string s)=>e is not null&&(e.Kind=="literal"||e.Kind=="property")&&e.Key==s;
 static Expr? StoreSlot(MethodDefinition m,int j){
  var i=m.Body.Instructions[j];int n=Local(i,true);if(n>=0)return new("local",n.ToString(),j);
  if(i.Operand is not FieldDefinition f||f.Module!=m.Module)return null;
  if(i.OpCode.Code==Code.Stsfld)return new("field","static:"+FieldKey(f),j);
  if(i.OpCode.Code==Code.Stfld)return new("field","this:"+FieldKey(f),j); // candidate only; receiver checked separately at actual store.
  return null;
 }
 static bool NoExplicitStore(MethodDefinition m,Expr e,int a,int b){
  for(int j=Math.Min(a,b)+1;j<Math.Max(a,b);j++)if(Same(e,StoreSlot(m,j)))return false;
  return true;
 }
 static Expr? StoreAfter(MethodDefinition m,HashSet<Instruction> ts,int call){
  var il=m.Body.Instructions;int j=call+1;
  if(j<il.Count&&il[j].OpCode.Code==Code.Castclass&&il[j].Operand is TypeReference t&&U(t,"ComputeShader"))j++;
  if(j>=il.Count||!Chain(m,ts,call,j))return null;
  var s=StoreSlot(m,j);if(s is null)return null;
  if(il[j].OpCode.Code==Code.Stfld){
   // The destination object precedes the call's operands on the stack.
   if(il[call].Operand is not MethodReference mr)return null;
   int at=call-1;int n=mr.Parameters.Count+(mr.HasThis?1:0);
   for(int k=0;k<n;k++)if(Read(m,ref at) is null)return null;
   var receiver=Read(m,ref at);if(receiver is null||receiver.Kind!="arg"||receiver.Key!="0"||!m.HasThis||!Chain(m,ts,receiver.Start,j))return null;
  }
  return s;
 }
 static List<int>[] Graph(MethodDefinition m){
  var il=m.Body.Instructions;Need(!m.Body.HasExceptionHandlers&&il.Count>0&&il.Count<=4096);
  var idx=il.Select((i,n)=>(i,n)).ToDictionary(x=>x.i,x=>x.n);var edges=new List<int>[il.Count];
  for(int j=0;j<il.Count;j++){
   var i=il[j];var f=i.OpCode.FlowControl;var a=new List<int>();edges[j]=a;
   Need(i.OpCode.Code is not Code.Jmp and not Code.Endfinally and not Code.Endfilter and not Code.Leave and not Code.Leave_S);
   if(f==FlowControl.Branch){Need(i.Operand is Instruction);a.Add(idx[(Instruction)i.Operand]);}
   else if(f==FlowControl.Cond_Branch){if(i.Operand is Instruction t)a.Add(idx[t]);else if(i.Operand is Instruction[] ts)a.AddRange(ts.Select(t=>idx[t]));else Need(false);if(j+1<il.Count)a.Add(j+1);}
   else if(f is not FlowControl.Return and not FlowControl.Throw&&j+1<il.Count)a.Add(j+1);
  }
  return edges;
 }
 static bool Reach(List<int>[] edges,int start,int target,int skip=-1){
  if(start==skip)return false;var seen=new HashSet<int>();var todo=new Stack<int>();todo.Push(start);
  while(todo.Count>0){int i=todo.Pop();if(i==skip||!seen.Add(i))continue;if(i==target)return true;foreach(int x in edges[i])todo.Push(x);}
  return false;
 }
 static bool BeforeEveryNormalEntry(List<int>[] e,int reset,int dispatch)=>reset!=dispatch&&Reach(e,0,reset)&&Reach(e,0,dispatch)&&!Reach(e,0,dispatch,reset)&&!e[dispatch].Any(x=>Reach(e,x,dispatch,reset));
 static Dictionary<string,object> Flow(ModuleDefinition mod){
  var methods=mod.Types.SelectMany(Types).SelectMany(t=>t.Methods).Where(m=>m.HasBody).Where(m=>m.Body.Instructions.Any(i=>i.OpCode.Code==Code.Ldstr&&(i.Operand as string)==Resource)).ToArray();
  Need(methods.Length==1);var m=methods[0];var il=m.Body.Instructions;var ts=Targets(m);
  int One(int a){var hits=Enumerable.Range(0,il.Count).Where(j=>Api(m,ts,j)==a).ToArray();Need(hits.Length==1);return hits[0];}
  int gather=One(0),dispatch=One(4),bind=One(6),texture=One(7),vector=One(8),reset=One(10);
  int load=Enumerable.Range(0,il.Count).Single(j=>Load(m,ts,j)==0);
  var calls=new[]{gather,dispatch,bind,texture,vector,reset};var operands=calls.Select(j=>Operands(m,ts,j)).ToArray();
  var g=operands[0];var d=operands[1];var b=operands[2];var t=operands[3];var v=operands[4];var r=operands[5];
  var store=StoreAfter(m,ts,load);var kernel=StoreAfter(m,ts,gather);
  bool sb=b is {Length:4}&&r is {Length:2}&&Same(b[3],r[0])&&NoExplicitStore(m,b[3],reset,bind);
  bool shader=store is not null&&g is {Length:2}&&d is {Length:5}&&b is {Length:4}&&t is {Length:4}&&v is {Length:3}&&new[]{g[0],d[0],b[0],t[0],v[0]}.All(e=>Same(store,e))&&NoExplicitStore(m,store,load,Math.Max(Math.Max(dispatch,bind),Math.Max(texture,vector)));
  bool k=kernel is not null&&d is {Length:5}&&b is {Length:4}&&t is {Length:4}&&Same(kernel,d[1])&&Same(kernel,b[1])&&Same(kernel,t[1])&&NoExplicitStore(m,kernel,gather,Math.Max(dispatch,Math.Max(bind,texture)));
  bool fresh=r is {Length:2}&&r[1].Kind=="fresh64";
  bool cfg=!m.Body.HasExceptionHandlers&&il.Count<=4096;bool resetDominates=false,bindDominates=false;
  if(cfg){try{var e=Graph(m);resetDominates=BeforeEveryNormalEntry(e,reset,dispatch);bindDominates=BeforeEveryNormalEntry(e,bind,dispatch);}catch(InvalidOperationException){cfg=false;}}
  return new(){["status"]="OBSERVED_POSTFX_HISTOGRAM_RESET_FLOW_BOUNDARY",["target_methods"]=1,["method_instructions"]=il.Count,["operand_slices_decoded"]=operands.Count(x=>x is not null),["target_calls"]=6,["resource_store_decoded"]=store is not null,["kernel_store_decoded"]=kernel is not null,["same_buffer_storage_expression_no_explicit_store"]=sb,["same_shader_storage_expression_no_explicit_store"]=shader,["same_kernel_storage_expression_no_explicit_store"]=k,["direct_fresh_zero_int_or_uint64_array_argument"]=fresh,["exact_vendor_property_names"]=new[]{b is {Length:4}&&Property(b[2],"_Histogram"),t is {Length:4}&&Property(t[2],"_Source"),v is {Length:3}&&Property(v[1],"_ScaleOffsetRes")},["normal_cfg_admitted"]=cfg,["reset_precedes_every_normal_dispatch_entry"]=resetDominates,["bind_precedes_every_normal_dispatch_entry"]=bindDominates,["reset_before_dispatch_instruction_order"]=reset<dispatch,["runtime_receiver_identity_verified"]=false,["whole_program_alias_verified"]=false,["runtime_zero_contents_verified"]=false,["runtime_verified"]=false,["original_assembly_executed"]=false,["production"]=false,["device"]=false,["XAPK"]=false};
 }
 static void FlowTests(){
  int passed=0;void Check(bool x){Need(x);passed++;}
  Check(BeforeEveryNormalEntry(new List<int>[] {new(){1},new(){2},new()},1,2));
  Check(!BeforeEveryNormalEntry(new List<int>[] {new(){1,2},new(){2},new()},1,2));
  Check(!BeforeEveryNormalEntry(new List<int>[] {new(){1},new(){2},new(){2}},1,2));
  Check(BeforeEveryNormalEntry(new List<int>[] {new(){1},new(){2},new(){1}},1,2));
  Check(!BeforeEveryNormalEntry(new List<int>[] {new(){1},new(),new()},1,2));
  Check(Same(new("field","this:f",0),new("field","this:f",1)));
  Check(!Same(new("field","opaque",0),new("field","opaque",1)));
  Check(!Same(new("local","1",0),new("local","2",1)));
  using var mod=ModuleDefinition.CreateModule("flow-fixture",ModuleKind.Dll);var scope=new AssemblyNameReference("UnityEngine.CoreModule",new Version(0,0));
  var buf=new TypeReference("UnityEngine","ComputeBuffer",mod,scope);var owner=new TypeDefinition("Fixture","Type",TypeAttributes.Public,mod.TypeSystem.Object);mod.Types.Add(owner);
  var field=new FieldDefinition("Buffer",FieldAttributes.Public,buf);owner.Fields.Add(field);
  var m=new MethodDefinition("Reset",MethodAttributes.Public,mod.TypeSystem.Void);owner.Methods.Add(m);
  var set=new MethodReference("SetData",mod.TypeSystem.Void,buf){HasThis=true};set.Parameters.Add(new ParameterDefinition(new ArrayType(mod.TypeSystem.UInt32)));
  var il=m.Body.GetILProcessor();il.Append(il.Create(OpCodes.Ldarg_0));il.Append(il.Create(OpCodes.Ldfld,field));il.Append(il.Create(OpCodes.Ldc_I4_S,(sbyte)64));il.Append(il.Create(OpCodes.Newarr,mod.TypeSystem.UInt32));il.Append(il.Create(OpCodes.Callvirt,set));il.Append(il.Create(OpCodes.Ret));
  var x=Operands(m,Targets(m),4);Check(x is {Length:2}&&x[0].Kind=="field"&&x[1].Kind=="fresh64");
  Check(Operands(m,new HashSet<Instruction>{m.Body.Instructions[3]},4) is null);
  Check(Reach(Graph(m),0,5));Check(!Reach(Graph(m),0,5,4));
  Need(passed==12);Console.WriteLine("GT_POSTFX_HISTOGRAM_RESET_FLOW_CONTROLS_PASS="+passed);
 }

 static string Fingerprint(string p){using var s=File.OpenRead(p);return Convert.ToHexString(SHA256.HashData(s)).ToLowerInvariant();}
 static int Main(string[] args){try{
  if(args.Length==1&&args[0]=="--selftest"){Tests();FlowTests();return 0;}
  Need(args.Length==2&&new FileInfo(args[0]).Length==3211776&&Fingerprint(args[0])==Sha);
  Dictionary<string,object> q;using(var mod=ModuleDefinition.ReadModule(args[0],new ReaderParameters{ReadSymbols=false})){q=Scan(mod);q["flow"]=Flow(mod);}
  Need(Fingerprint(args[0])==Sha);q["source_rehashed"]=true;q["source_bytes"]=3211776;
  string json=JsonSerializer.Serialize(q);using(var f=new FileStream(args[1],FileMode.CreateNew,FileAccess.Write))using(var w=new StreamWriter(f))w.WriteLine(json);
  Console.WriteLine("GT_POSTFX_HISTOGRAM_MANAGED "+json);return 0;
 }catch(Exception e){Console.WriteLine("GT_POSTFX_HISTOGRAM_MANAGED_INCONCLUSIVE="+e.GetType().Name);return 2;}}
}
