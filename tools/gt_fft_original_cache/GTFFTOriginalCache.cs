using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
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
        public int width,height,depth,cache_texture_count,allocator_signature_candidates;
    }
    [Serializable] sealed class Expected {
        public string run_id,type_name,base_name,selector_hash,seed_hash,two_hash,high_hash,assembly_sha,compute_sha,meta_sha;
        public string cache_field_hash,cache_retrieve_hash,allocator_name_hash;
        public bool allocator_source_call_matched;
        public Case[] cases;
    }
    [Serializable] sealed class Receipt {
        public string status="INCONCLUSIVE",run_id="",failure_step="",exception_category="",inner_category="";
        public bool vulkan,original_assembly_loaded,constructor_il_nonempty,same_export_reference_resolved,assembly_name_collision;
        public int started_cases;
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
                if(e.allocator_source_call_matched){
                    var alloc=OriginalMethod(cache.GetType(),e.allocator_name_hash,asm,typeof(RenderTexture));
                    Need(alloc.GetMethodBody()!=null&&alloc.GetMethodBody().GetILAsByteArray().Length>0);
                    v.allocator_signature_candidates=1;
                    r.failure_step="original_cache_allocator";Save(root,r);
                    selected=(RenderTexture)alloc.Invoke(cache,null);
                    v.original_allocator_called=true;
                }else if(textures.Count>0){
                    // A texture already held by the exact returned cache is
                    // evidence of original allocation without extra calls.
                    Need(textures.All(rt=>rt.width==2*v.resolution&&rt.height==2*v.resolution&&rt.graphicsFormat.ToString()==ExpectedGraphics(v.format)&&rt.IsCreated()&&rt.enableRandomWrite&&!rt.sRGB));
                    selected=textures[0];v.original_cache_owned_texture=true;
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
            r.failure_step="allocation_population";Need(r.cases.Count==20&&r.cases.All(v=>v.texture_observed&&v.texture_created));
            r.failure_step="";r.status="PASS";
        } catch(Exception ex){r.exception_category=Category(ex);r.inner_category=Category(ex.InnerException);}
        Save(root,r);EditorApplication.Exit(r.status=="PASS"?0:2);
    }
}
