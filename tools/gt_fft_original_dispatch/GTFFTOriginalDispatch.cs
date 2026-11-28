using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using System.Security.Cryptography;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class GTFFTOriginalDispatch
{
    [Serializable] sealed class Case {
        public int resolution,seed,first,first_workgroup,second_workgroup;
        public bool third,fourth,two_channels,high_precision,shader_field_matched;
        public string format,actual_format,graphics_format;
        public bool cache_retrieved,cache_original_type,cache_retrieve_executed,texture_observed,texture_created,enable_random_write,srgb,original_allocator_called,original_cache_owned_texture;
        public bool allocator_il_field_call_verified,allocator_source_arguments_verified,allocator_return_type_exact,return_wrapper_original_type;
        public int return_texture_unique_count,return_texture_field_depth,return_wrapper_objects_examined,return_wrapper_fields_examined;
        public string texture_origin="",return_texture_field_path_sha256="";
        public int width,height,depth,cache_texture_count,allocator_signature_candidates;
        public bool original_method_returned,original_table_utility_executed,original_table_encoder_executed,table_gpu_exact,input_gpu_exact,original_selector_verified,original_table_field_seeded;
        public int compared_pixels,original_written_pixels,reference_written_pixels,raw_bit_differences,nonfinite_components,wrong_order_pixel_differences;
        public bool original_table_field_found,original_table_existing,original_table_native_equal,original_table_reference_used,original_table_unchanged_after_dispatch,original_input_unchanged;
        public int original_table_width,original_table_height,original_table_mips,original_table_native_words,reference_table_native_words,table_native_differences,sentinel_copy_checks,sentinel_mismatch_words;
        public string original_table_graphics_format="",original_table_texture_format="",original_table_declared_kind="",original_table_runtime_kind="",original_table_filter_mode="",original_table_wrap_mode="";
        public string original_table_origin="";
        public bool original_table_il_producer_verified,original_table_factory_reused_object;
        public int original_table_factory_invocations;
        public int table_active_words,table_padding_words,table_active_word_differences,table_padding_word_differences,padding_control_pixel_differences;
        public bool padding_control_executed,output_format_exact;
        public int output_storage_lanes;
    }
    [Serializable] sealed class SourceCall { public string name_hash; public int[] args; public string[] kinds; }
    [Serializable] sealed class Parameter {public string kind,role,name_hash;}
    [Serializable] sealed class Contract {public string method_hash,method_body_sha256,table_field_hash,table_source_kind,table_factory_hash,table_property_getter_hash;public Parameter[] parameters;public int table_local_declaration_count,table_local_assignment_count,table_property_declaration_count;public bool source_target_alias,original_cache_retrieve_in_body,two_pass_resource_flow_verified;}
    [Serializable] sealed class Expected {
        public string run_id,type_name,base_name,selector_hash,seed_hash,two_hash,high_hash,assembly_sha,compute_sha,meta_sha;
        public string cache_field_hash,cache_retrieve_hash,allocator_name_hash;
        public bool allocator_source_call_matched;
        public SourceCall[] source_candidates;
        public string utility_type,diagnostic_format;
        public Contract dispatch_contract;
        public Case[] cases;
    }
    [Serializable] sealed class Receipt {
        public string status="INCONCLUSIVE",run_id="",failure_step="",exception_category="",inner_category="";
        public bool vulkan,original_assembly_loaded,constructor_il_nonempty,same_export_reference_resolved,assembly_name_collision;
        public int started_cases,il_methods_scanned,il_cache_field_call_count,il_texture_returning_call_count,il_original_wrapper_returning_call_count,il_verified_allocator_routes,original_il_dispatch_calls,original_il_set_texture_calls;
        public string allocator_return_type_sha256="",allocator_return_kind="";
        public int allocator_return_declared_texture_fields,allocator_return_texture_accessor_count;
        public string[] il_cache_call_shapes=new string[0];
        public int il_table_binding_count,il_table_local_store_count,il_table_local_load_count;
        public string il_table_producer_kind="",il_table_factory_hash="",il_table_field_name_hash="";
        public bool il_table_producer_verified,il_table_property_metadata_verified;
        public string[] il_set_texture_operand_shapes=new string[0];
        public List<Case> cases=new List<Case>();
    }
    const BindingFlags Declared=BindingFlags.DeclaredOnly|BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
    static void Need(bool b){if(!b)throw new InvalidOperationException();}
    static string Hash(byte[] bytes){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();}
    static string Sha(string s){return Hash(Encoding.UTF8.GetBytes(s));}
    static FieldInfo Field(Type t,string hash,Type kind) {
        var matches=new List<FieldInfo>();
        for(Type p=t;p!=null&&p!=typeof(object);p=p.BaseType)
            matches.AddRange(p.GetFields(Declared).Where(f=>f.FieldType==kind&&Sha(f.Name)==hash));
        Need(matches.Count==1);return matches[0];
    }
    static FieldInfo OriginalField(Type t,string hash,Assembly asm){
        var fields=new List<FieldInfo>();
        for(Type p=t;p!=null&&p.Assembly==asm;p=p.BaseType)
            fields.AddRange(p.GetFields(Declared).Where(f=>Sha(f.Name)==hash));
        Need(fields.Count==1);return fields[0];
    }
    static MethodInfo OriginalMethod(Type t,string hash,Assembly asm,Type result){
        var methods=new List<MethodInfo>();
        for(Type p=t;p!=null&&p.Assembly==asm;p=p.BaseType)
            methods.AddRange(p.GetMethods(Declared).Where(m=>Sha(m.Name)==hash&&m.ReturnType==result&&m.GetParameters().Length==0&&!m.IsGenericMethod));
        Need(methods.Count==1);return methods[0];
    }
    // Observe only fields of the exact cache and bounded direct collections;
    // no properties, game-object traversal, getters or authored allocation.
    static List<RenderTexture> CacheTextures(object cache,Assembly asm){
        var found=new List<RenderTexture>();
        var seen=new HashSet<int>();
        Action<RenderTexture> add=rt=>{if(rt!=null&&seen.Add(rt.GetInstanceID()))found.Add(rt);};
        for(Type p=cache.GetType();p!=null&&p.Assembly==asm;p=p.BaseType){
            foreach(var field in p.GetFields(Declared)){
                object value=field.GetValue(cache);
                if(value is RenderTexture rt)add(rt);
                else if(value is RenderTexture[] arr){
                    Need(arr.Length<=64);foreach(var x in arr)add(x);
                } else if(value is List<RenderTexture> list){
                    Need(list.Count<=64);foreach(var x in list)add(x);
                } else if(value is Stack<RenderTexture> stack){
                    Need(stack.Count<=64);foreach(var x in stack)add(x);
                } else if(value is Queue<RenderTexture> queue){
                    Need(queue.Count<=64);foreach(var x in queue)add(x);
                }
            }
        }
        return found;
    }
    static string ExpectedGraphics(string fmt){
        switch(fmt){
            case "RGHalf":return "R16G16_SFloat";
            case "RGFloat":return "R32G32_SFloat";
            case "ARGBHalf":return "R16G16B16A16_SFloat";
            case "ARGBFloat":return "R32G32B32A32_SFloat";
            default:throw new InvalidOperationException();
        }
    }
    sealed class Inst {
        public OpCode op;
        public int operand;
    }
    sealed class Route {
        public MethodInfo target;
        public SourceCall source;
    }
    static readonly Dictionary<short,OpCode> Codes=typeof(OpCodes).GetFields(BindingFlags.Public|BindingFlags.Static)
        .Where(f=>f.FieldType==typeof(OpCode)).Select(f=>(OpCode)f.GetValue(null)).GroupBy(o=>o.Value).ToDictionary(g=>g.Key,g=>g.First());
    static List<Inst> Decode(MethodInfo m){
        var body=m.GetMethodBody();if(body==null)return new List<Inst>();
        byte[] b=body.GetILAsByteArray();Need(b.Length<=262144);
        var result=new List<Inst>();int p=0;
        while(p<b.Length){
            short key=b[p++];
            if(key==0xfe){Need(p<b.Length);key=unchecked((short)(0xfe00|b[p++]));}
            Need(Codes.TryGetValue(key,out OpCode op));
            int size;int arg=0;
            switch(op.OperandType){
                case OperandType.InlineNone:size=0;break;
                case OperandType.ShortInlineBrTarget:case OperandType.ShortInlineI:
                    size=1;Need(p+size<=b.Length);arg=unchecked((sbyte)b[p]);break;
                case OperandType.ShortInlineVar:size=1;Need(p+size<=b.Length);arg=b[p];break;
                case OperandType.InlineVar:size=2;Need(p+size<=b.Length);arg=BitConverter.ToUInt16(b,p);break;
                case OperandType.InlineBrTarget:case OperandType.InlineField:case OperandType.InlineI:
                case OperandType.InlineMethod:case OperandType.InlineSig:case OperandType.InlineString:
                case OperandType.InlineTok:case OperandType.InlineType:case OperandType.ShortInlineR:
                    size=4;Need(p+size<=b.Length);arg=BitConverter.ToInt32(b,p);break;
                case OperandType.InlineI8:case OperandType.InlineR:size=8;break;
                case OperandType.InlineSwitch:
                    Need(p+4<=b.Length);int count=BitConverter.ToInt32(b,p);Need(count>=0&&count<65536);size=4+4*count;break;
                default:throw new InvalidOperationException();
            }
            Need(size>=0&&p+size<=b.Length);p+=size;
            if(op!=OpCodes.Nop)result.Add(new Inst{op=op,operand=arg});
        }
        return result;
    }
    static bool Constant(Inst i,out int v){
        if(i.op==OpCodes.Ldc_I4||i.op==OpCodes.Ldc_I4_S){v=i.operand;return true;}
        if(i.op==OpCodes.Ldc_I4_M1){v=-1;return true;}
        if(i.op==OpCodes.Ldc_I4_0){v=0;return true;}
        if(i.op==OpCodes.Ldc_I4_1){v=1;return true;}
        if(i.op==OpCodes.Ldc_I4_2){v=2;return true;}
        if(i.op==OpCodes.Ldc_I4_3){v=3;return true;}
        if(i.op==OpCodes.Ldc_I4_4){v=4;return true;}
        if(i.op==OpCodes.Ldc_I4_5){v=5;return true;}
        if(i.op==OpCodes.Ldc_I4_6){v=6;return true;}
        if(i.op==OpCodes.Ldc_I4_7){v=7;return true;}
        if(i.op==OpCodes.Ldc_I4_8){v=8;return true;}
        v=0;return false;
    }
    static bool SameField(FieldInfo a,FieldInfo b){return a!=null&&a.Module==b.Module&&a.MetadataToken==b.MetadataToken;}
    static Route ExactAllocator(Type fft,FieldInfo cacheField,Expected e,Assembly asm,Receipt r){
        Need(e.source_candidates!=null&&e.source_candidates.Length<=24);
        var routes=new Dictionary<string,Route>();
        var shapes=new HashSet<string>();
        for(Type t=fft;t!=null&&t.Assembly==asm;t=t.BaseType){
            foreach(var m in t.GetMethods(Declared)){
                if(m.IsGenericMethod||m.IsAbstract)continue;
                var il=Decode(m);r.il_methods_scanned++;
                Need(r.il_methods_scanned<=256);
                for(int n=1;n<il.Count;n++){
                    if(il[n].op!=OpCodes.Call&&il[n].op!=OpCodes.Callvirt)continue;
                    // First restrict by direct field-load shape. Never infer
                    // a receiver from an arbitrary method name or byte search.
                    int k=n-1;var args=new List<int>();
                    while(k>=0&&args.Count<2&&Constant(il[k],out int v)){args.Insert(0,v);k--;}
                    if(k<0||il[k].op!=OpCodes.Ldfld)continue;
                    FieldInfo field;
                    try{field=m.Module.ResolveField(il[k].operand);}catch(ArgumentException){continue;}
                    if(!SameField(field,cacheField))continue;
                    MethodInfo target;
                    try{target=m.Module.ResolveMethod(il[n].operand) as MethodInfo;}catch(ArgumentException){continue;}
                    if(target==null||target.IsStatic||target.IsGenericMethod||target.DeclaringType.Assembly!=asm||!target.DeclaringType.IsAssignableFrom(cacheField.FieldType))continue;
                    var ps=target.GetParameters();
                    if(ps.Length!=args.Count)continue;
                    r.il_cache_field_call_count++;
                    string hash=Sha(target.Name);
                    string kind=target.ReturnType==typeof(RenderTexture)?"RenderTexture":target.ReturnType==typeof(void)?"void":"other";
                    shapes.Add(hash+":"+kind+":"+ps.Length);
                    Type result=target.ReturnType;
                    bool direct=result==typeof(RenderTexture);
                    bool wrapper=OriginalWrapperType(result,asm);
                    if(direct)r.il_texture_returning_call_count++;
                    if(wrapper)r.il_original_wrapper_returning_call_count++;
                    if(!direct&&!wrapper)continue;
                    // Require exact source spelling and argument kinds, the
                    // decoded original IL field receiver and original target.
                    var matched=e.source_candidates.Where(s=>s.name_hash==hash&&s.args.SequenceEqual(args)&&s.kinds.Length==ps.Length&&
                        ps.Select(p=>p.ParameterType==typeof(int)?"int":p.ParameterType==typeof(bool)?"bool":"other").SequenceEqual(s.kinds)).ToArray();
                    if(matched.Length!=1)continue;
                    var body=target.GetMethodBody();if(body==null||body.GetILAsByteArray().Length==0)continue;
                    string id=target.MetadataToken+":"+String.Join(",",args);
                    routes[id]=new Route{target=target,source=matched[0]};
                }
            }
        }
        r.il_cache_call_shapes=shapes.OrderBy(x=>x).Take(24).ToArray();
        r.il_verified_allocator_routes=routes.Count;
        if(routes.Count!=1)return null;
        Route route=routes.Values.Single();Type rt=route.target.ReturnType;
        r.allocator_return_type_sha256=Sha(rt.FullName);
        r.allocator_return_kind=rt==typeof(RenderTexture)?"direct":"original_wrapper";
        if(OriginalWrapperType(rt,asm)){
            r.allocator_return_declared_texture_fields=rt.GetFields(Declared).Count(f=>typeof(RenderTexture).IsAssignableFrom(f.FieldType));
            r.allocator_return_texture_accessor_count=rt.GetMethods(Declared).Count(m=>m.ReturnType==typeof(RenderTexture)&&m.GetParameters().Length==0);
        }
        return route;
    }
    static bool OriginalWrapperType(Type t,Assembly asm){
        return t!=null&&t.Assembly==asm&&!t.IsEnum&&!t.IsPrimitive&&!t.IsInterface&&!t.IsAbstract&&!t.IsByRef&&!t.IsPointer&&!t.IsArray&&!t.ContainsGenericParameters&&!typeof(UnityEngine.Object).IsAssignableFrom(t);
    }
    sealed class TextureField {
        public RenderTexture texture;
        public string path;
        public int depth;
    }
    sealed class RefComparer : IEqualityComparer<object>{
        public new bool Equals(object a,object b){return object.ReferenceEquals(a,b);}
        public int GetHashCode(object a){return System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(a);}
    }
    static void InspectWrapper(object value,object cache,Assembly asm,string path,int depth,HashSet<object> seen,Dictionary<int,TextureField> found,Case v){
        if(value==null||object.ReferenceEquals(value,cache)||depth>=3)return;
        Type actual=value.GetType();
        if(!OriginalWrapperType(actual,asm)||!seen.Add(value))return;
        Need(++v.return_wrapper_objects_examined<=32);
        for(Type t=actual;t!=null&&t.Assembly==asm;t=t.BaseType){
            foreach(FieldInfo field in t.GetFields(Declared)){
                Need(++v.return_wrapper_fields_examined<=256);
                Type ft=field.FieldType;
                string next=path+"/"+Sha(t.FullName+":"+field.Name);
                if(typeof(RenderTexture).IsAssignableFrom(ft)){
                    RenderTexture texture=field.GetValue(value) as RenderTexture;
                    if(texture!=null&&!found.ContainsKey(texture.GetInstanceID()))
                        found.Add(texture.GetInstanceID(),new TextureField{texture=texture,path=Sha(next),depth=depth+1});
                }else if(OriginalWrapperType(ft,asm)&&depth+1<3){
                    // Never follow UnityEngine objects, the cache itself,
                    // external collections, or arbitrary property getters.
                    InspectWrapper(field.GetValue(value),cache,asm,next,depth+1,seen,found,v);
                }
            }
        }
    }
    static RenderTexture TextureFromOriginalReturn(object value,Type expected,object cache,Assembly asm,Case v){
        v.allocator_return_type_exact=value!=null&&value.GetType()==expected;
        if(!v.allocator_return_type_exact)return null;
        if(value is RenderTexture direct){v.texture_origin="direct_return";return direct;}
        v.return_wrapper_original_type=OriginalWrapperType(expected,asm);
        Need(v.return_wrapper_original_type);
        var found=new Dictionary<int,TextureField>();
        InspectWrapper(value,cache,asm,"",0,new HashSet<object>(new RefComparer()),found,v);
        v.return_texture_unique_count=found.Count;
        if(found.Count!=1)return null;
        var x=found.Values.Single();
        v.texture_origin="original_return_fields";v.return_texture_field_depth=x.depth;v.return_texture_field_path_sha256=x.path;
        return x.texture;
    }
    static object[] ExactArguments(SourceCall s){
        return s.args.Select((v,i)=>s.kinds[i]=="bool"?(object)(v!=0):(object)v).ToArray();
    }
    static Type ParameterType(string name){
        if(name=="Texture2D")return typeof(Texture2D);
        if(name=="RenderTexture")return typeof(RenderTexture);
        if(name=="Texture")return typeof(Texture);
        throw new InvalidOperationException();
    }
    static MethodInfo DispatchMethod(Type t,Contract c,Receipt r){
        var methods=t.GetMethods(Declared).Where(m=>Sha(m.Name)==c.method_hash&&!m.IsGenericMethod&&!m.IsStatic&&m.ReturnType==typeof(void)&&
            m.GetParameters().Select(p=>p.ParameterType).SequenceEqual(c.parameters.Select(p=>ParameterType(p.kind)))&&
            m.GetParameters().Select(p=>Sha(p.Name)).SequenceEqual(c.parameters.Select(p=>p.name_hash))).ToArray();
        Need(methods.Length==1);
        var method=methods[0];var il=Decode(method);
        foreach(var i in il){
            if(i.op!=OpCodes.Call&&i.op!=OpCodes.Callvirt)continue;
            var target=method.Module.ResolveMethod(i.operand) as MethodInfo;
            if(target==null||target.DeclaringType!=typeof(ComputeShader))continue;
            if(target.Name=="Dispatch")r.original_il_dispatch_calls++;
            if(target.Name=="SetTexture")r.original_il_set_texture_calls++;
        }
        Need(r.original_il_dispatch_calls==2&&r.original_il_set_texture_calls==6);
        return method;
    }
    sealed class TableProducer {
        public FieldInfo field;
        public MethodInfo factory;
        public string kind;
        public Texture2D Read(object instance,Case v) {
            if(field!=null)return field.GetValue(field.IsStatic?null:instance) as Texture2D;
            Need(factory!=null);
            v.original_table_factory_invocations++;
            return factory.Invoke(factory.IsStatic?null:instance,null) as Texture2D;
        }
    }
    static int LocalIndex(Inst i,bool store){
        if(store){
            if(i.op==OpCodes.Stloc_0)return 0;if(i.op==OpCodes.Stloc_1)return 1;
            if(i.op==OpCodes.Stloc_2)return 2;if(i.op==OpCodes.Stloc_3)return 3;
            if(i.op==OpCodes.Stloc||i.op==OpCodes.Stloc_S)return i.operand;
        }else{
            if(i.op==OpCodes.Ldloc_0)return 0;if(i.op==OpCodes.Ldloc_1)return 1;
            if(i.op==OpCodes.Ldloc_2)return 2;if(i.op==OpCodes.Ldloc_3)return 3;
            if(i.op==OpCodes.Ldloc||i.op==OpCodes.Ldloc_S)return i.operand;
        }
        return -1;
    }
    static bool IsCall(Inst i){return i.op==OpCodes.Call||i.op==OpCodes.Callvirt;}
    static string OperandShape(MethodInfo owner,Inst i){
        string op=i.op.Name;
        if(i.op==OpCodes.Ldstr){
            string s=owner.Module.ResolveString(i.operand);
            return op+":"+(s=="_ButterflyTex"?"butterfly":s=="_SourceTex"?"source":s=="_TargetTex"?"target":"other");
        }
        if(i.op==OpCodes.Ldfld||i.op==OpCodes.Ldsfld){
            var f=owner.Module.ResolveField(i.operand);
            return op+":"+Sha(f.Name)+":"+(f.FieldType==typeof(Texture2D)?"Texture2D":f.FieldType==typeof(RenderTexture)?"RenderTexture":"other");
        }
        if(IsCall(i)){
            var m=owner.Module.ResolveMethod(i.operand);
            var mi=m as MethodInfo;
            return op+":"+Sha(m.Name)+":"+(mi!=null&&mi.ReturnType==typeof(Texture2D)?"Texture2D":mi!=null&&mi.ReturnType==typeof(RenderTexture)?"RenderTexture":"other")+":"+m.GetParameters().Length;
        }
        return op;
    }
    static TableProducer ResolveTableProducer(Type t,Assembly asm,MethodInfo dispatch,Contract c,Receipt r){
        var il=Decode(dispatch);
        var consumers=new List<int>();var shapes=new List<string>();
        for(int n=2;n<il.Count;n++){
            if(!IsCall(il[n]))continue;
            var method=dispatch.Module.ResolveMethod(il[n].operand) as MethodInfo;
            if(method==null||method.DeclaringType!=typeof(ComputeShader)||method.Name!="SetTexture")continue;
            Need(shapes.Count<6);
            shapes.Add(String.Join("|",il.Skip(Math.Max(0,n-9)).Take(Math.Min(n,9)).Select(x=>OperandShape(dispatch,x))));
            // Require the actual three-argument string overload.
            var ps=method.GetParameters();
            if(ps.Length!=3||ps[0].ParameterType!=typeof(int)||ps[1].ParameterType!=typeof(string)||ps[2].ParameterType!=typeof(Texture))continue;
            int literal=-1;
            if(il[n-2].op==OpCodes.Ldstr)literal=n-2;
            else if(n>=3&&il[n-3].op==OpCodes.Ldstr&&il[n-2].op==OpCodes.Ldarg_0&&(il[n-1].op==OpCodes.Ldfld||IsCall(il[n-1])))literal=n-3;
            if(literal<0||dispatch.Module.ResolveString(il[literal].operand)!="_ButterflyTex")continue;
            consumers.Add(n-1);
        }
        r.il_set_texture_operand_shapes=shapes.ToArray();
        r.il_table_binding_count=consumers.Count;Need(consumers.Count==2);
        var first=il[consumers[0]];var second=il[consumers[1]];
        if(first.op==OpCodes.Ldfld||first.op==OpCodes.Ldsfld){
            Need(second.op==first.op&&first.operand==second.operand);
            var field=dispatch.Module.ResolveField(first.operand);
            Need(field!=null&&field.DeclaringType.Assembly==asm&&Sha(field.Name)==c.table_field_hash&&field.FieldType==typeof(Texture2D));
            Need(field.IsStatic==(first.op==OpCodes.Ldsfld));
            if(!field.IsStatic)Need(field.DeclaringType.IsAssignableFrom(t)&&consumers.All(i=>i>=1&&il[i-1].op==OpCodes.Ldarg_0));
            r.il_table_field_name_hash=Sha(field.Name);r.il_table_producer_kind=field.IsStatic?"static_field":"instance_field";
            r.il_table_producer_verified=true;return new TableProducer{field=field,kind=r.il_table_producer_kind};
        }
        if(IsCall(first)){
            Need(IsCall(second)&&first.operand==second.operand);
            var getter=dispatch.Module.ResolveMethod(first.operand) as MethodInfo;
            Need(getter!=null&&getter.DeclaringType.Assembly==asm&&!getter.IsGenericMethod&&getter.GetParameters().Length==0&&getter.ReturnType==typeof(Texture2D)&&getter.GetMethodBody()!=null);
            r.il_table_factory_hash=Sha(getter.Name);
            r.il_table_producer_kind="original_property_getter";
            Need(c.table_property_declaration_count==1&&r.il_table_factory_hash==c.table_property_getter_hash);
            // Verify actual PropertyInfo -> exact getter metadata, rather
            // than treating an arbitrary similarly-named method as a getter.
            var props=getter.DeclaringType.GetProperties(BindingFlags.DeclaredOnly|BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance)
                .Where(p=>Sha(p.Name)==c.table_field_hash&&p.PropertyType==typeof(Texture2D)&&p.GetIndexParameters().Length==0)
                .Where(p=>{var g=p.GetGetMethod(true);return g!=null&&g.Module==getter.Module&&g.MetadataToken==getter.MetadataToken;}).ToArray();
            Need(props.Length==1);
            Need(getter.IsStatic?consumers.All(i=>i>=1&&il[i-1].op==OpCodes.Ldstr):
                getter.DeclaringType.IsAssignableFrom(t)&&consumers.All(i=>i>=2&&il[i-1].op==OpCodes.Ldarg_0&&il[i-2].op==OpCodes.Ldstr));
            r.il_table_property_metadata_verified=true;r.il_table_producer_verified=true;
            return new TableProducer{factory=getter,kind=r.il_table_producer_kind};
        }
        int local=LocalIndex(first,false);Need(local>=0&&LocalIndex(second,false)==local);
        var body=dispatch.GetMethodBody();
        Need(local<body.LocalVariables.Count&&body.LocalVariables[local].LocalType==typeof(Texture2D));
        r.il_table_producer_kind="original_local_factory";
        r.il_table_local_load_count=il.Count(x=>LocalIndex(x,false)==local);
        var stores=Enumerable.Range(0,il.Count).Where(n=>LocalIndex(il[n],true)==local).ToArray();
        r.il_table_local_store_count=stores.Length;
        Need(stores.Length==1&&stores[0]>0&&stores[0]<consumers[0]&&stores[0]<consumers[1]&&r.il_table_local_load_count==2);
        Need(!il.Any(x=>(x.op==OpCodes.Ldloca||x.op==OpCodes.Ldloca_S)&&x.operand==local));
        int call=stores[0]-1;Need(IsCall(il[call]));
        var factory=dispatch.Module.ResolveMethod(il[call].operand) as MethodInfo;
        Need(factory!=null&&factory.DeclaringType.Assembly==asm&&!factory.IsGenericMethod&&factory.GetParameters().Length==0&&factory.ReturnType==typeof(Texture2D)&&factory.GetMethodBody()!=null);
        r.il_table_factory_hash=Sha(factory.Name);
        Need(c.table_source_kind=="local_zero_arg_factory"&&c.table_local_declaration_count==1&&c.table_local_assignment_count==1&&r.il_table_factory_hash==c.table_factory_hash);
        if(!factory.IsStatic)Need(call>0&&il[call-1].op==OpCodes.Ldarg_0&&factory.DeclaringType.IsAssignableFrom(t));
        r.il_table_producer_verified=true;
        return new TableProducer{factory=factory,kind=r.il_table_producer_kind};
    }
    const float Sentinel=8192f;
    static uint Bits(float f){return unchecked((uint)BitConverter.SingleToInt32Bits(f));}
    static uint[] Raw(Texture t){
        var req=AsyncGPUReadback.Request(t,0);req.WaitForCompletion();Need(!req.hasError);return req.GetData<uint>().ToArray();
    }
    static bool Finite(uint x){return (x&0x7f800000u)!=0x7f800000u;}
    static int Lanes(string fmt){Need(fmt=="ARGBFloat"||fmt=="RGFloat");return fmt=="RGFloat"?2:4;}
    static string Storage(string fmt){return Lanes(fmt)==2?"R32G32_SFloat":"R32G32B32A32_SFloat";}
    static RenderTexture Target(int size,string fmt){
        var t=new RenderTexture(size,size,0,fmt=="RGFloat"?RenderTextureFormat.RGFloat:RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
        t.enableRandomWrite=true;t.filterMode=FilterMode.Point;t.wrapMode=TextureWrapMode.Clamp;
        Need(t.Create()&&t.format.ToString()==fmt&&t.graphicsFormat.ToString()==Storage(fmt)&&t.enableRandomWrite&&!t.sRGB&&t.depth==0);return t;
    }
    static void DisposeTexture(UnityEngine.Object x){
        if(x is RenderTexture t)t.Release();
        if(x!=null)UnityEngine.Object.DestroyImmediate(x);
    }
    static Texture2D Input(int size){
        var t=new Texture2D(size,size,TextureFormat.RGBAFloat,false,true);
        t.filterMode=FilterMode.Point;t.wrapMode=TextureWrapMode.Clamp;
        var p=new Color[size*size];
        for(int y=0;y<size;y++)for(int x=0;x<size;x++){
            int n=(x*17+y*29+19*19+7)%1021;
            p[y*size+x]=new Color((n-510)/1024f,(n%113-56)/256f,(n%59-29)/128f,1);
        }
        t.SetPixels(p);t.Apply(false,false);var a=Raw(t);Need(a.Length==p.Length*4);
        for(int i=0;i<p.Length;i++)for(int c=0;c<4;c++)Need(a[i*4+c]==Bits(p[i][c]));
        return t;
    }
    static void Clear(RenderTexture t,Case v){
        // Deterministic authored sentinel upload, no GL.Clear color conversion.
        int lanes=Lanes(t.format.ToString());
        var fixture=new Texture2D(t.width,t.height,lanes==2?TextureFormat.RGFloat:TextureFormat.RGBAFloat,false,true);
        try{
            Need(fixture.graphicsFormat==t.graphicsFormat);
            var values=new uint[t.width*t.height*lanes];
            for(int i=0;i<values.Length;i++)values[i]=Bits(Sentinel);
            fixture.SetPixelData(values,0);fixture.Apply(false,false);
            Need(Raw(fixture).SequenceEqual(values));
            Graphics.CopyTexture(fixture,t);
            var raw=Raw(t);Need(raw.Length==values.Length);
            int bad=0;for(int i=0;i<raw.Length;i++)if(raw[i]!=values[i])bad++;
            v.sentinel_mismatch_words+=bad;Need(bad==0);v.sentinel_copy_checks++;
        }finally{DisposeTexture(fixture);}
    }
    static Color[] FloatRead(Texture t){
        var req=AsyncGPUReadback.Request(t,0,TextureFormat.RGBAFloat);req.WaitForCompletion();Need(!req.hasError);return req.GetData<Color>().ToArray();
    }
    static Texture2D ExistingTable(object o,TableProducer producer,Case v,Receipt r,string root){
        r.failure_step="original_table_producer_read";Save(root,r);
        Need(producer!=null&&r.il_table_producer_verified);
        v.original_table_il_producer_verified=true;
        v.original_table_origin=producer.kind;
        v.original_table_field_found=producer.field!=null;
        v.original_table_declared_kind="Texture2D";
        object obj=producer.Read(o,v);
        v.original_table_existing=obj!=null;
        v.original_table_runtime_kind=obj is Texture2D?"Texture2D":obj is RenderTexture?"RenderTexture":obj==null?"null":"other";
        var existing=obj as Texture2D;
        r.failure_step="original_table_existing_type";Save(root,r);
        Need(existing!=null);
        v.original_table_width=existing.width;v.original_table_height=existing.height;v.original_table_mips=existing.mipmapCount;
        v.original_table_graphics_format=existing.graphicsFormat.ToString();v.original_table_texture_format=existing.format.ToString();
        v.original_table_filter_mode=existing.filterMode.ToString();v.original_table_wrap_mode=existing.wrapMode.ToString();
        r.failure_step="original_table_dimensions_and_format";Save(root,r);
        // Original allocation is allowed to pad the stage dimension. Do not
        // infer its height from the selector seed or force it to match.
        Need(existing.width==2*v.resolution&&existing.height>=v.seed&&existing.height<=16&&existing.mipmapCount==1);
        Need((existing.format==TextureFormat.RGBAFloat&&v.original_table_graphics_format=="R32G32B32A32_SFloat")||
             (existing.format==TextureFormat.RGBAHalf&&v.original_table_graphics_format=="R16G16B16A16_SFloat"));
        return existing;
    }
    static Texture2D Table(Assembly asm,Type t,object o,Expected e,Case v,Texture2D existing){
        int n=v.resolution,stages=v.seed;
        var util=asm.GetType(e.utility_type,true,false);Need(util.Assembly==asm);
        Type ia=typeof(int[][]),va=typeof(Vector2[][]);
        var method=util.GetMethod("ComputeButterfly",BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic,null,new[]{typeof(int),typeof(int),ia.MakeByRefType(),va.MakeByRefType()},null);
        Need(method!=null&&method.DeclaringType==util&&method.ReturnType==typeof(void)&&method.GetMethodBody()!=null);
        var args=new object[]{n,stages,null,null};
        method.Invoke(null,args);v.original_table_utility_executed=true;
        var indices=(int[][])args[2];var weights=(Vector2[][])args[3];
        Need(indices!=null&&weights!=null&&indices.Length==stages&&weights.Length==stages);
        var encoder=t.GetMethod("FillButterflyTexture",Declared,null,new[]{typeof(Texture2D),ia,va},null);
        Need(encoder!=null&&encoder.DeclaringType==t&&encoder.ReturnType==typeof(void)&&encoder.GetMethodBody()!=null);
        // Independent object, but the exact original table's storage format.
        // Never overwrite or assign the original field.
        var table=new Texture2D(existing.width,existing.height,existing.format,false,true);
        try{
            table.filterMode=existing.filterMode;table.wrapMode=existing.wrapMode;
            // Initialize authored reference only; never write to original.
            table.SetPixels(new Color[table.width*table.height]);
            encoder.Invoke(o,new object[]{table,indices,weights});v.original_table_encoder_executed=true;
            if(existing.height>stages){
                var orig=FloatRead(existing);Need(orig.Length==existing.width*existing.height);
                var padding=new Color[existing.width*(existing.height-stages)];
                for(int i=0;i<padding.Length;i++)padding[i]=new Color(0,0,0,orig[existing.width*stages+i].a==0?1:0);
                table.SetPixels(0,stages,existing.width,existing.height-stages,padding);
            }
            table.Apply(false,false);
            Color[] pixels=table.GetPixels();uint[] raw=Raw(table);
            int wordsPerPixel=existing.format==TextureFormat.RGBAHalf?2:4;
            Need(table.graphicsFormat==existing.graphicsFormat&&pixels.Length==2*n*existing.height&&raw.Length==pixels.Length*wordsPerPixel);
            Need(raw.SequenceEqual(table.GetRawTextureData<uint>().ToArray()));
            var decoded=FloatRead(table);Need(decoded.Length==pixels.Length);
            for(int i=0;i<pixels.Length;i++){
                Color c=pixels[i];
                if(i<2*n*stages)Need(c.r>=0&&c.r<2*n&&c.r==Mathf.Floor(c.r)&&c.g>=0&&c.g<2*n&&c.g==Mathf.Floor(c.g)&&Mathf.Abs(c.b)<=1.001f&&Mathf.Abs(c.a)<=1.001f);
                for(int j=0;j<4;j++)Need(Finite(Bits(decoded[i][j]))&&Bits(decoded[i][j])==Bits(c[j]));
            }
            v.table_gpu_exact=true;return table;
        }catch{DisposeTexture(table);throw;}
    }
    static void Dispatch(ComputeShader shader,int k,Texture src,Texture table,RenderTexture dest){
        Need(src!=null&&dest!=null&&src!=dest&&table!=src&&table!=dest);
        shader.SetTexture(k,"_SourceTex",src);shader.SetTexture(k,"_ButterflyTex",table);shader.SetTexture(k,"_TargetTex",dest);
        shader.Dispatch(k,1,src.height,1);
    }
    static int PixelDiff(uint[] a,uint[] b,int lanes){
        Need(a.Length==b.Length&&a.Length%lanes==0);int count=0;
        for(int i=0;i<a.Length;i+=lanes){
            bool different=false;
            for(int c=0;c<lanes;c++)different|=a[i+c]!=b[i+c];
            if(different)count++;
        }
        return count;
    }
    static void ExecuteOriginalPair(Type t,Assembly asm,object o,MethodInfo method,TableProducer producer,Expected e,ComputeShader shader,Case v,Receipt r,string root){
        Texture2D input=null,table=null,existing=null;RenderTexture source=null,dest=null,a=null,b=null,wrongA=null,wrongB=null;
        try{
            int size=2*v.resolution;var c=e.dispatch_contract;
            Need(e.diagnostic_format==v.format&&!c.source_target_alias);int lanes=Lanes(v.format);v.output_storage_lanes=lanes;
            existing=ExistingTable(o,producer,v,r,root);
            r.failure_step="reference_table_generation";Save(root,r);
            table=Table(asm,t,o,e,v,existing);
            r.failure_step="original_table_native_readback";Save(root,r);
            uint[] originalTable=Raw(existing),referenceTable=Raw(table);
            v.original_table_native_words=originalTable.Length;v.reference_table_native_words=referenceTable.Length;
            int words=existing.format==TextureFormat.RGBAHalf?2:4;
            Need(originalTable.Length==referenceTable.Length&&originalTable.Length==existing.width*existing.height*words);
            v.table_active_words=existing.width*v.seed*words;v.table_padding_words=originalTable.Length-v.table_active_words;
            for(int i=0;i<originalTable.Length;i++)if(originalTable[i]!=referenceTable[i]){
                if(i<v.table_active_words)v.table_active_word_differences++;
                else v.table_padding_word_differences++;
            }
            v.table_native_differences=v.table_active_word_differences+v.table_padding_word_differences;
            // Exact active-row equality is required; padding is tested by
            // changing it in the authored reference, then executing both passes.
            v.original_table_native_equal=v.table_active_word_differences==0;
            Need(v.original_table_native_equal&&(v.table_padding_words==0?v.table_padding_word_differences==0:v.table_padding_word_differences>0));
            r.failure_step="fixture_input_upload";Save(root,r);
            input=Input(size);
            source=Target(size,"ARGBFloat");Graphics.CopyTexture(input,source);
            uint[] initial=Raw(input);Need(Raw(source).SequenceEqual(initial));v.input_gpu_exact=true;
            dest=Target(size,v.format);v.actual_format=dest.format.ToString();v.graphics_format=dest.graphicsFormat.ToString();
            v.output_format_exact=v.actual_format==v.format&&v.graphics_format==Storage(v.format);Need(v.output_format_exact);
            r.failure_step="fixture_target_sentinel_copy";Save(root,r);
            if(dest!=source)Clear(dest,v);
            var args=new object[c.parameters.Length];
            for(int i=0;i<args.Length;i++){
                var p=c.parameters[i];
                args[i]=p.role=="table"?(object)existing:p.role=="input"?(p.kind=="Texture2D"?(object)input:source):p.role=="output"||p.role=="inout"?(object)dest:null;
                Need(args[i]!=null&&ParameterType(p.kind).IsInstanceOfType(args[i]));
            }
            r.failure_step="original_dispatch_method";Save(root,r);
            method.Invoke(o,args);v.original_method_returned=true;
            r.failure_step="original_output_readback";Save(root,r);
            uint[] observed=Raw(dest);Need(observed.Length==size*size*lanes);
            r.failure_step="original_resource_identity_after_dispatch";Save(root,r);
            var same=producer.Read(o,v);
            v.original_table_factory_reused_object=producer.factory!=null&&same==existing;
            v.original_table_unchanged_after_dispatch=same!=null&&same==existing&&Raw(existing).SequenceEqual(originalTable);
            v.original_input_unchanged=!c.source_target_alias&&Raw(source).SequenceEqual(initial);
            Need(v.original_table_unchanged_after_dispatch&&v.original_input_unchanged);
            // Independently issue the two documented pass calls using the
            // same imported shader, fixture bytes, and original-derived table.
            r.failure_step="reference_dispatch";Save(root,r);
            a=Target(size,v.format);b=Target(size,v.format);wrongA=Target(size,v.format);wrongB=Target(size,v.format);
            Clear(a,v);Clear(b,v);Clear(wrongA,v);Clear(wrongB,v);
            // Use the original field's actual texture and same original input
            // object, not an authored replacement of that texture.
            Dispatch(shader,v.first,source,existing,a);Dispatch(shader,v.first+1,a,existing,b);
            v.original_table_reference_used=true;
            uint[] reference=Raw(b);
            Need(reference.Length==observed.Length&&initial.Length==size*size*4);
            for(int i=0;i<observed.Length;i+=lanes){
                bool ow=false,rw=false;
                for(int j=0;j<lanes;j++){
                    int k=i+j;
                    if(!Finite(observed[k])||!Finite(reference[k]))v.nonfinite_components++;
                    if(observed[k]!=reference[k])v.raw_bit_differences++;
                    ow|=observed[k]!=Bits(Sentinel);
                    rw|=reference[k]!=Bits(Sentinel);
                }
                if(ow)v.original_written_pixels++;
                if(rw)v.reference_written_pixels++;
                v.compared_pixels++;
            }
            // Alternate bank at identical workgroup width is a wrong-route
            // control. It must produce a measurably distinct final image.
            int alternate=v.first+(v.first<10?10:-10);
            Dispatch(shader,alternate,source,existing,wrongA);Dispatch(shader,alternate+1,wrongA,existing,wrongB);
            v.wrong_order_pixel_differences=PixelDiff(reference,Raw(wrongB),lanes);
            if(v.table_padding_words>0){
                r.failure_step="padding_only_mutation_gpu_control";Save(root,r);
                Clear(a,v);Clear(b,v);
                Dispatch(shader,v.first,source,table,a);Dispatch(shader,v.first+1,a,table,b);
                v.padding_control_pixel_differences=PixelDiff(reference,Raw(b),lanes);
                v.padding_control_executed=true;Need(v.padding_control_pixel_differences==0);
            }
        }finally{
            if(dest!=source)DisposeTexture(dest);
            foreach(var x in new UnityEngine.Object[]{source,input,table,a,b,wrongA,wrongB})DisposeTexture(x);
        }
    }
    static List<FieldInfo> ComputeFields(Type t){
        var fields=new List<FieldInfo>();
        for(Type p=t;p!=null&&p!=typeof(object);p=p.BaseType)
            fields.AddRange(p.GetFields(Declared).Where(f=>f.FieldType==typeof(ComputeShader)));
        return fields;
    }
    static string Category(Exception e) {
        if(e==null)return "";
        string n=e.GetType().Name;
        return new[]{"ArgumentException","TargetInvocationException","FileNotFoundException","FileLoadException","TypeLoadException","ReflectionTypeLoadException","MissingMethodException","MissingFieldException","InvalidOperationException","NullReferenceException","BadImageFormatException","NotSupportedException","UnityException","TargetException","TypeInitializationException"}.Contains(n)?n:"Other";
    }
    static string Arg(string name){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,name);Need(i>=0&&i+1<a.Length);return a[i+1];}
    static void Save(string root,Receipt r){File.WriteAllText(Path.Combine(root,"dispatch-receipt.json"),JsonUtility.ToJson(r));}
    public static void Run(){
        string root=Directory.GetParent(Application.dataPath).FullName;
        var r=new Receipt();
        try {
            r.failure_step="expected";r.run_id=Arg("-gtFftRunId");
            var e=JsonUtility.FromJson<Expected>(File.ReadAllText(Path.Combine(root,"original-constructor-private.json")));
            Need(Application.isBatchMode&&Application.unityVersion=="2021.3.45f2"&&e.run_id==r.run_id&&e.cases.Length==5);
            r.failure_step="graphics";r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;
            Need(r.vulkan&&SystemInfo.supportsComputeShaders);
            r.failure_step="import";
            const string path="Assets/Original.compute";
            Need(Hash(File.ReadAllBytes(Path.Combine(root,path)))==e.compute_sha&&Hash(File.ReadAllBytes(Path.Combine(root,path+".meta")))==e.meta_sha);
            AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            AssetDatabase.ImportAsset("Assets/ReferenceWitness.asset",ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var shader=AssetDatabase.LoadAssetAtPath<ComputeShader>(path);
            var witness=AssetDatabase.LoadAssetAtPath<GTFFTReferenceWitness>("Assets/ReferenceWitness.asset");
            r.same_export_reference_resolved=shader!=null&&witness!=null&&witness.selected!=null&&witness.selected.Length==1&&witness.selected[0]==shader&&witness.absent!=null&&witness.absent.Length==1&&witness.absent[0]==null;
            Need(r.same_export_reference_resolved);
            r.failure_step="original_assembly";
            var bytes=File.ReadAllBytes(Path.Combine(root,"original-managed-private.dll"));
            Need(Hash(bytes)==e.assembly_sha);
            r.assembly_name_collision=AppDomain.CurrentDomain.GetAssemblies().Any(a=>a.GetName().Name=="Assembly-CSharp");
            Need(!r.assembly_name_collision);
            Save(root,r);
            var asm=Assembly.Load(bytes);
            Need(asm.GetName().Name=="Assembly-CSharp");
            r.original_assembly_loaded=true;
            r.failure_step="original_type";
            var t=asm.GetType(e.type_name,true,false);
            Need(t.Assembly==asm&&t.BaseType!=null&&t.BaseType.Assembly==asm&&t.BaseType.FullName==e.base_name&&!typeof(UnityEngine.Object).IsAssignableFrom(t));
            r.failure_step="constructor_signature";
            var ctor=t.GetConstructor(Declared,null,new[]{typeof(ComputeShader),typeof(int),typeof(bool),typeof(bool)},null);
            Need(ctor!=null&&ctor.DeclaringType==t);
            var il=ctor.GetMethodBody();r.constructor_il_nonempty=il!=null&&il.GetILAsByteArray().Length>0;
            Need(r.constructor_il_nonempty);
            r.failure_step="field_identity";
            var first=Field(t,e.selector_hash,typeof(int));var seed=Field(t,e.seed_hash,typeof(int));
            var two=Field(t,e.two_hash,typeof(bool));var high=Field(t,e.high_hash,typeof(bool));
            var shaders=ComputeFields(t);Need(shaders.Count>0);
            var cacheField=OriginalField(t,e.cache_field_hash,asm);
            var retrieve=OriginalMethod(t,e.cache_retrieve_hash,asm,typeof(void));
            Need(retrieve.DeclaringType==t.BaseType&&retrieve.GetMethodBody()!=null&&retrieve.GetMethodBody().GetILAsByteArray().Length>0);
            r.failure_step="original_il_dispatch_route";
            var dispatch=DispatchMethod(t,e.dispatch_contract,r);Save(root,r);
            r.failure_step="original_table_il_producer";Save(root,r);
            var tableProducer=ResolveTableProducer(t,asm,dispatch,e.dispatch_contract,r);Save(root,r);
            Need(SystemInfo.supportsAsyncGPUReadback);
            foreach(var c in e.cases){
                r.failure_step="original_constructor";r.started_cases++;Save(root,r);
                // Only the exact original constructor, with bounded synthetic inputs.
                object o=ctor.Invoke(new object[]{shader,c.resolution,c.third,c.fourth});
                Need(o!=null&&o.GetType()==t);
                r.failure_step="original_fields";
                var v=new Case{resolution=c.resolution,third=c.third,fourth=c.fourth,
                    first=(int)first.GetValue(o),seed=(int)seed.GetValue(o),
                    two_channels=(bool)two.GetValue(o),high_precision=(bool)high.GetValue(o),
                    shader_field_matched=shaders.Count(f=>(ComputeShader)f.GetValue(o)==shader)==1};
                v.format=(v.two_channels?"ARGB":"RG")+(v.high_precision?"Float":"Half");
                Need(v.first==c.first&&v.seed==c.seed&&v.two_channels==c.two_channels&&v.high_precision==c.high_precision&&v.format==c.format&&v.shader_field_matched);
                r.failure_step="registered_original_index";
                Need(v.first>=0&&v.first+1<20);
                shader.GetKernelThreadGroupSizes(v.first,out uint x,out uint y,out uint z);
                Need(x==2u*(uint)v.resolution&&y==1&&z==1);v.first_workgroup=(int)x;
                shader.GetKernelThreadGroupSizes(v.first+1,out x,out y,out z);
                Need(x==2u*(uint)v.resolution&&y==1&&z==1);v.second_workgroup=(int)x;
                v.original_selector_verified=true;
                if(!e.dispatch_contract.original_cache_retrieve_in_body){
                    r.failure_step="original_cache_retrieve";Save(root,r);
                    retrieve.Invoke(o,null);
                    object cache=cacheField.GetValue(o);Need(cache!=null&&cache.GetType().Assembly==asm);
                }
                r.failure_step="execute_original_pair";
                try{ExecuteOriginalPair(t,asm,o,dispatch,tableProducer,e,shader,v,r,root);}
                finally{r.cases.Add(v);Save(root,r);}
                r.failure_step="final_numeric_parity";
                Need(v.output_format_exact&&v.original_method_returned&&v.table_gpu_exact&&v.input_gpu_exact&&v.original_written_pixels==v.compared_pixels&&v.reference_written_pixels==v.compared_pixels&&v.compared_pixels==4*v.resolution*v.resolution&&v.raw_bit_differences==0&&v.nonfinite_components==0&&v.wrong_order_pixel_differences>0&&v.original_table_il_producer_verified&&v.original_table_native_equal&&v.original_table_reference_used&&v.original_table_unchanged_after_dispatch&&v.original_input_unchanged&&v.sentinel_mismatch_words==0&&v.sentinel_copy_checks==(v.table_padding_words>0?7:5)&&(v.table_padding_words==0||v.padding_control_executed&&v.padding_control_pixel_differences==0));
            }
            Need(r.cases.Count==5);
            r.failure_step="";r.status="PASS";
        } catch(Exception ex){r.exception_category=Category(ex);r.inner_category=Category(ex.InnerException);}
        Save(root,r);EditorApplication.Exit(r.status=="PASS"?0:2);
    }
}
