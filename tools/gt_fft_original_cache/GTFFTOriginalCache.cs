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

public static class GTFFTOriginalCache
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
    }
    [Serializable] sealed class SourceCall { public string name_hash; public int[] args; public string[] kinds; }
    [Serializable] sealed class Expected {
        public string run_id,type_name,base_name,selector_hash,seed_hash,two_hash,high_hash,assembly_sha,compute_sha,meta_sha;
        public string cache_field_hash,cache_retrieve_hash,allocator_name_hash;
        public bool allocator_source_call_matched;
        public SourceCall[] source_candidates;
        public Case[] cases;
    }
    [Serializable] sealed class Receipt {
        public string status="INCONCLUSIVE",run_id="",failure_step="",exception_category="",inner_category="";
        public bool vulkan,original_assembly_loaded,constructor_il_nonempty,same_export_reference_resolved,assembly_name_collision;
        public int started_cases,il_methods_scanned,il_cache_field_call_count,il_texture_returning_call_count,il_original_wrapper_returning_call_count,il_verified_allocator_routes;
        public string allocator_return_type_sha256="",allocator_return_kind="";
        public int allocator_return_declared_texture_fields,allocator_return_texture_accessor_count;
        public string[] il_cache_call_shapes=new string[0];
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
                case OperandType.ShortInlineBrTarget:case OperandType.ShortInlineI:case OperandType.ShortInlineVar:
                    size=1;Need(p+size<=b.Length);arg=unchecked((sbyte)b[p]);break;
                case OperandType.InlineVar:size=2;break;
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
    static void Save(string root,Receipt r){File.WriteAllText(Path.Combine(root,"cache-receipt.json"),JsonUtility.ToJson(r));}
    public static void Run(){
        string root=Directory.GetParent(Application.dataPath).FullName;
        var r=new Receipt();
        try {
            r.failure_step="expected";r.run_id=Arg("-gtFftRunId");
            var e=JsonUtility.FromJson<Expected>(File.ReadAllText(Path.Combine(root,"original-constructor-private.json")));
            Need(Application.isBatchMode&&Application.unityVersion=="2021.3.45f2"&&e.run_id==r.run_id&&e.cases.Length==20);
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
            r.failure_step="original_il_allocator_route";
            Route route=ExactAllocator(t,cacheField,e,asm,r);Save(root,r);
            Need(route!=null);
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
                // Invoke original private cache retrieval, not a replacement cache.
                r.failure_step="original_cache_retrieve";Save(root,r);
                retrieve.Invoke(o,null);
                v.cache_retrieve_executed=true;
                object cache=cacheField.GetValue(o);
                v.cache_retrieved=cache!=null;
                v.cache_original_type=cache!=null&&cache.GetType().Assembly==asm;
                Need(v.cache_retrieved&&v.cache_original_type);
                r.failure_step="cache_texture_origin";Save(root,r);
                var textures=CacheTextures(cache,asm);v.cache_texture_count=textures.Count;
                RenderTexture selected=null;
                if(route!=null){
                    var alloc=route.target;
                    Need(alloc.DeclaringType.IsInstanceOfType(cache));
                    v.allocator_signature_candidates=1;
                    v.allocator_il_field_call_verified=true;v.allocator_source_arguments_verified=true;
                    r.failure_step="original_cache_allocator";Save(root,r);
                    object returned=alloc.Invoke(cache,ExactArguments(route.source));
                    v.original_allocator_called=true;
                    r.failure_step="original_return_texture_fields";
                    selected=TextureFromOriginalReturn(returned,alloc.ReturnType,cache,asm,v);
                }
                if(selected!=null){
                    v.texture_observed=true;v.texture_created=selected.IsCreated();v.width=selected.width;v.height=selected.height;v.depth=selected.depth;
                    v.enable_random_write=selected.enableRandomWrite;v.srgb=selected.sRGB;v.actual_format=selected.format.ToString();v.graphics_format=selected.graphicsFormat.ToString();
                }
                r.cases.Add(v);Save(root,r);
                r.failure_step="actual_render_texture";
                // Keep partial receipts if the original cache is lazy, or
                // Unity silently changes the graphics format. Never Create()
                // or allocate a substitute in this proof.
                if(v.texture_observed)Need(v.texture_created&&v.width==2*v.resolution&&v.height==2*v.resolution&&v.depth==0&&v.enable_random_write&&!v.srgb&&v.actual_format==v.format&&v.graphics_format==ExpectedGraphics(v.format));
            }
            r.failure_step="allocation_population";Need(r.il_verified_allocator_routes==1&&r.cases.Count==20&&r.cases.All(v=>v.texture_observed&&v.texture_created));
            r.failure_step="";r.status="PASS";
        } catch(Exception ex){r.exception_category=Category(ex);r.inner_category=Category(ex.InnerException);}
        Save(root,r);EditorApplication.Exit(r.status=="PASS"?0:2);
    }
}
