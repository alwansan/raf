using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using System.Security.Cryptography;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

// Isolated exact DLL factory, not original scene or water rendering.
// Use only metadata-preflight fields, never initialize opaque game dependencies.
public static class GTFFTOriginalConstructor
{
    [Serializable] sealed class Case {
        public int resolution,seed,first,first_workgroup,second_workgroup;
        public bool third,fourth,two_channels,high_precision,shader_field_matched;
        public string format;
    }
    [Serializable] sealed class Expected {
        public string run_id,type_name,base_name,selector_hash,seed_hash,two_hash,high_hash,assembly_sha,compute_sha,meta_sha;
        public Case[] cases;
    }
    [Serializable] sealed class Plan {
        public int factory_token,shader_token,resolution_token,force_candidate_token;
        public string waves_type,dx_type,assembly_sha256;
    }
    [Serializable] sealed class Row {
        public int resolution,first,seed,first_workgroup,second_workgroup;
        public bool requested_two_channels,high_precision,two_channels,shader_identity,original_factory_returned,compute_type,field_inputs_unchanged,ctor_contract_match;
        public string format="",returned_type_sha256="";
    }
    [Serializable] sealed class Receipt {
        public string status="INCONCLUSIVE",run_id="",failure_step="",exception_category="",inner_category="";
        public bool vulkan,original_assembly_loaded,same_export_reference_resolved,original_factory_il_nonempty,isolated_plain_receiver,
            factory_plan_fields_resolved,original_scene_loaded=false;
        public int started_cases;
        public List<Row> rows=new List<Row>();
    }
    const BindingFlags Declared=BindingFlags.DeclaredOnly|BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
    static void Need(bool ok){if(!ok)throw new InvalidOperationException();}
    static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
    static string Sha(string s){return Hash(Encoding.UTF8.GetBytes(s));}
    static string Arg(string name){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,name);Need(i>=0&&i+1<a.Length);return a[i+1];}
    static void Save(string root,Receipt r){File.WriteAllText(Path.Combine(root,"factory-receipt.json"),JsonUtility.ToJson(r));}
    static FieldInfo Field(Type t,string hash,Type kind){
        var found=new List<FieldInfo>();for(Type p=t;p!=null&&p!=typeof(object);p=p.BaseType)
            found.AddRange(p.GetFields(Declared).Where(f=>f.FieldType==kind&&Sha(f.Name)==hash));
        Need(found.Count==1);return found[0];
    }
    static FieldInfo TokenField(Module mod,Type owner,int token,Type kind){
        var f=mod.ResolveField(token);Need(f!=null&&!f.IsStatic&&f.FieldType==kind&&f.DeclaringType.IsAssignableFrom(owner));return f;
    }
    static string Category(Exception e){
        if(e==null)return "";string n=e.GetType().Name;
        return new[]{"ArgumentException","TargetInvocationException","FileNotFoundException","FileLoadException","TypeLoadException",
            "MissingMethodException","MissingFieldException","InvalidOperationException","NullReferenceException","NotSupportedException","UnityException",
            "TargetException","TypeInitializationException","SerializationException","ReflectionTypeLoadException"}.Contains(n)?n:"Other";
    }
    public static void Run(){
        string root=Directory.GetParent(Application.dataPath).FullName;var r=new Receipt();
        try{
            r.run_id=Arg("-gtFftRunId");r.failure_step="expected";
            var e=JsonUtility.FromJson<Expected>(File.ReadAllText(Path.Combine(root,"original-constructor-private.json")));
            var plan=JsonUtility.FromJson<Plan>(File.ReadAllText(Path.Combine(root,"factory-plan-private.json")));
            Need(Application.isBatchMode&&Application.unityVersion=="2021.3.45f2"&&e.run_id==r.run_id&&e.cases.Length==20&&plan.assembly_sha256==e.assembly_sha);
            r.failure_step="graphics";r.vulkan=SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan;Need(r.vulkan&&SystemInfo.supportsComputeShaders);
            r.failure_step="import";
            const string path="Assets/Original.compute";
            Need(Hash(File.ReadAllBytes(Path.Combine(root,path)))==e.compute_sha&&Hash(File.ReadAllBytes(Path.Combine(root,path+".meta")))==e.meta_sha);
            AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            AssetDatabase.ImportAsset("Assets/ReferenceWitness.asset",ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
            var shader=AssetDatabase.LoadAssetAtPath<ComputeShader>(path);
            var witness=AssetDatabase.LoadAssetAtPath<GTFFTReferenceWitness>("Assets/ReferenceWitness.asset");
            r.same_export_reference_resolved=shader!=null&&witness!=null&&witness.selected!=null&&witness.selected.Length==1&&witness.selected[0]==shader&&witness.absent!=null&&witness.absent.Length==1&&witness.absent[0]==null;
            Need(r.same_export_reference_resolved);
            r.failure_step="assembly";
            byte[] bytes=File.ReadAllBytes(Path.Combine(root,"original-managed-private.dll"));
            Need(Hash(bytes)==e.assembly_sha&&!AppDomain.CurrentDomain.GetAssemblies().Any(a=>a.GetName().Name=="Assembly-CSharp"));
            var asm=Assembly.Load(bytes);r.original_assembly_loaded=asm.GetName().Name=="Assembly-CSharp";Need(r.original_assembly_loaded);
            var waves=asm.GetType(plan.waves_type,true,false);var dx=asm.GetType(plan.dx_type,true,false);
            Need(dx.FullName==e.type_name&&dx.BaseType.FullName==e.base_name&&waves.Assembly==asm&&dx.Assembly==asm);
            r.failure_step="factory_method";
            r.isolated_plain_receiver=!typeof(UnityEngine.Object).IsAssignableFrom(waves)&&!waves.IsAbstract&&!waves.IsValueType;Need(r.isolated_plain_receiver);
            var method=asm.ManifestModule.ResolveMethod(plan.factory_token) as MethodInfo;
            Need(method!=null&&method.DeclaringType==waves&&!method.IsStatic&&method.ReturnType==dx.BaseType&&method.GetParameters().Length==1&&method.GetParameters()[0].ParameterType==typeof(bool));
            r.original_factory_il_nonempty=method.GetMethodBody()!=null&&method.GetMethodBody().GetILAsByteArray().Length>0;Need(r.original_factory_il_nonempty);
            r.failure_step="field_tokens";
            var sf=TokenField(asm.ManifestModule,waves,plan.shader_token,typeof(ComputeShader));
            var rf=TokenField(asm.ManifestModule,waves,plan.resolution_token,typeof(int));
            var ff=plan.force_candidate_token==0?null:TokenField(asm.ManifestModule,waves,plan.force_candidate_token,typeof(bool));
            var first=Field(dx,e.selector_hash,typeof(int));var seed=Field(dx,e.seed_hash,typeof(int));var two=Field(dx,e.two_hash,typeof(bool));var high=Field(dx,e.high_hash,typeof(bool));
            var computeFields=new List<FieldInfo>();for(Type p=dx;p!=null&&p.Assembly==asm;p=p.BaseType)computeFields.AddRange(p.GetFields(Declared).Where(f=>f.FieldType==typeof(ComputeShader)));
            Need(computeFields.Count>0);r.factory_plan_fields_resolved=true;
            foreach(int n in new[]{32,64,128,256,512})foreach(bool request in new[]{false,true}){
                r.failure_step="factory_receiver";r.started_cases++;Save(root,r);
                // Fresh non-Unity managed object. Only preflight-identified input fields seeded.
                var receiver=FormatterServices.GetUninitializedObject(waves);
                sf.SetValue(receiver,shader);rf.SetValue(receiver,n);if(ff!=null)ff.SetValue(receiver,false);
                r.failure_step="invoke_original_factory";
                var result=method.Invoke(receiver,new object[]{request});
                var row=new Row{resolution=n,requested_two_channels=request,original_factory_returned=result!=null,
                    compute_type=result!=null&&result.GetType()==dx,returned_type_sha256=result==null?"":Sha(result.GetType().FullName)};
                r.rows.Add(row);Save(root,r);Need(row.compute_type);
                row.first=(int)first.GetValue(result);row.seed=(int)seed.GetValue(result);
                row.two_channels=(bool)two.GetValue(result);row.high_precision=(bool)high.GetValue(result);
                row.format=(row.two_channels?"ARGB":"RG")+(row.high_precision?"Float":"Half");
                row.shader_identity=computeFields.Count(f=>(ComputeShader)f.GetValue(result)==shader)==1;
                row.field_inputs_unchanged=(ComputeShader)sf.GetValue(receiver)==shader&&(int)rf.GetValue(receiver)==n&&(ff==null||!(bool)ff.GetValue(receiver));
                var matches=e.cases.Where(c=>c.resolution==n&&c.fourth==request&&c.third==row.high_precision&&c.first==row.first&&c.seed==row.seed&&c.two_channels==row.two_channels&&c.format==row.format).ToArray();
                row.ctor_contract_match=matches.Length==1;
                Need(row.ctor_contract_match&&row.two_channels==request&&row.shader_identity&&row.field_inputs_unchanged);
                r.failure_step="registered_pair";
                shader.GetKernelThreadGroupSizes(row.first,out uint x,out uint y,out uint z);Need(x==2u*(uint)n&&y==1&&z==1);row.first_workgroup=(int)x;
                shader.GetKernelThreadGroupSizes(row.first+1,out x,out y,out z);Need(x==2u*(uint)n&&y==1&&z==1);row.second_workgroup=(int)x;Save(root,r);
            }
            r.failure_step="";r.status="PASS";
        }catch(Exception ex){r.exception_category=Category(ex);r.inner_category=Category(ex.InnerException);}
        Save(root,r);EditorApplication.Exit(r.status=="PASS"?0:2);
    }
}
