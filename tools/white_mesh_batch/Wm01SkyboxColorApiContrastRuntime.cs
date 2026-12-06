// Private Android source-derived skybox diagnostic. No original game scene.
using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Experimental.Rendering;
public sealed class Wm01AndroidNativeRuntime : MonoBehaviour {
 [Serializable] public class BootInput {public string run_id,expected_backend;}
 [Serializable] class BundleInput {public string run_id,bundle_sha256;public int bundle_bytes;}
 [Serializable] class TextureInput {public string property,kind,file,sha256;public int width,height,mips,faces,fmt,bytes,color_space,filter_mode,aniso,mip_bias_bits,wrap_u,wrap_v,wrap_w;public int[] slices;}
 [Serializable] class TexturePacket {public string run_id;public TextureInput[] items;}
 [Serializable] class NumberItem {public string property,kind;public int[] bits;}
 [Serializable] class NumberPacket {public string run_id;public NumberItem[] items;}
 [Serializable] class Row {
   public string label;public int default_mode,global_mask,numeric_mask;public bool global_readback_exact,numeric_readback_exact;public bool settings_exact,environment_update_requested,environment_update_exception;
   public string[] sky_base64,probe_base64;public bool sky_repeat_exact,probe_repeat_exact;
 }
 [Serializable] class PerturbItem {public string property,kind;public int dimension,group;}
 [Serializable] class PerturbInput {public string run_id;public PerturbItem[] items;public int constructor_bits,other_literal_bits;}
 [Serializable] class PerturbRow {public string label;public int mask,color_mask;public bool global_readback_exact;public string[] samples,vector_before,vector_after,color_before,color_after;}
 [Serializable] class Receipt {
   public string status="INCONCLUSIVE",phase="start",run_id,backend,unity_version,device_family,failure_category,bundle_sha256;
   public int guest_api,source_property_count;public bool android_player,linear,graphics_multi_threaded,float_target,authored_control_exact,no_local_probes,source_bundle_exact,source_material_shader_exact;
   public List<PerturbRow> perturb_rows=new List<PerturbRow>();public string perturb_packet_sha256;public bool perturb_restore_exact;
   public List<Row> rows=new List<Row>();public int texture_uploads_exact,source_slices_exact;public bool global_restore_exact,numeric_restore_exact;public int numeric_packet_items;public string numeric_packet_sha256;
 }
 const int Width=18,Side=16;
 static void Need(bool x){if(!x)throw new InvalidOperationException("WM01 source skybox");}
 static string Hash(byte[] b){using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(b)).Replace("-","").ToLowerInvariant();}
 static Cubemap Cube(){
   var c=new Cubemap(4,TextureFormat.RGBAHalf,3);c.filterMode=FilterMode.Point;c.anisoLevel=0;c.mipMapBias=0;
   Need(c.graphicsFormat==GraphicsFormat.R16G16B16A16_SFloat&&c.mipmapCount==3);
   for(int f=0;f<6;f++)for(int m=0;m<3;m++){
     int w=Math.Max(1,4>>m),j=f*3+m;var data=new ushort[w*w*4];
     for(int k=0;k<w*w;k++){data[4*k]=(ushort)(0x3c00+16*j);data[4*k+1]=0x3800;data[4*k+2]=0x4000;data[4*k+3]=0x3c00;}
     c.SetPixelData(data,m,(CubemapFace)f,0);
   }
   c.Apply(false,false);return c;
 }
 static RenderTexture Target(int w,int h,int depth){
   var rt=new RenderTexture(w,h,depth,RenderTextureFormat.ARGBFloat,RenderTextureReadWrite.Linear);
   rt.filterMode=FilterMode.Point;Need(rt.Create()&&rt.graphicsFormat==GraphicsFormat.R32G32B32A32_SFloat);return rt;
 }
 static byte[] Read(Camera cam,RenderTexture rt,Texture2D cpu,int w,int h,bool preclear){
   var prev=RenderTexture.active;
   try{
     if(preclear){RenderTexture.active=rt;GL.Clear(true,true,cam.backgroundColor);}
     cam.Render();RenderTexture.active=rt;cpu.ReadPixels(new Rect(0,0,w,h),0,0,false);cpu.Apply(false,false);
     var raw=cpu.GetRawTextureData<byte>().ToArray();Need(raw.Length==w*h*16);return raw;
   }finally{RenderTexture.active=prev;}
 }
 static byte[] Probe(Camera cam,RenderTexture rt,Texture2D cpu,Material m,int field){m.SetInt("_Field",field);Need(m.GetInt("_Field")==field);return Read(cam,rt,cpu,Width,1,false);}
 static bool Control(byte[] raw){
   for(int i=0;i<Width;i++)if(BitConverter.ToSingle(raw,i*16)!=1f+i/64f||BitConverter.ToSingle(raw,i*16+4)!=.5f||BitConverter.ToSingle(raw,i*16+8)!=2f||BitConverter.ToSingle(raw,i*16+12)!=1f)return false;
   return true;
 }
 static readonly Vector3[] Dirs={Vector3.right,Vector3.left,Vector3.up,Vector3.down,Vector3.forward,Vector3.back};
 static readonly Color[] Clears={new Color(1,0,1,1),new Color(0,1,0,1)};
 static readonly string[] Labels={"clear","custom","authored_a","authored_b","textures_only","literal_only","textures_only_rollback","saved_colors_only","combined","textures_only_final","combined_repeat","authored_a_rollback"};
 static readonly int[] Masks={0,0,0,0,31,31,31,31,31,31,31,0};
 static readonly int[] NumericMasks={0,0,0,0,0,7,0,24,31,0,31,0};
 static float FromBits(int i){return BitConverter.ToSingle(BitConverter.GetBytes(i),0);}
 static bool Same(float a,float b){return BitConverter.ToInt32(BitConverter.GetBytes(a),0)==BitConverter.ToInt32(BitConverter.GetBytes(b),0);}
 static bool Same(Vector4 a,Vector4 b){return Same(a.x,b.x)&&Same(a.y,b.y)&&Same(a.z,b.z)&&Same(a.w,b.w);}
 static Vector4 Number(NumberItem x){return x.kind=="literal_f32"?new Vector4(FromBits(x.bits[0]),0,0,0):new Vector4(FromBits(x.bits[0]),FromBits(x.bits[1]),FromBits(x.bits[2]),FromBits(x.bits[3]));}
 static Vector4 ReadNumber(int id,NumberItem q){return q.kind=="literal_f32"?new Vector4(Shader.GetGlobalFloat(id),0,0,0):Shader.GetGlobalVector(id);}
 static bool CheckNumbers(int[] ids,NumberItem[] items,Vector4[] before,int mask){
   return Enumerable.Range(0,ids.Length).All(j=>Same(ReadNumber(ids[j],items[j]),(mask&(1<<j))!=0?Number(items[j]):before[j]));
 }
 static bool SetNumbers(int[] ids,NumberItem[] items,Vector4[] before,int mask){
   for(int j=0;j<ids.Length;j++){
     var v=(mask&(1<<j))!=0?Number(items[j]):before[j];
     if(items[j].kind=="literal_f32")Shader.SetGlobalFloat(ids[j],v.x);
     else Shader.SetGlobalVector(ids[j],v); // exact raw saved RGBA candidate, no assumed Color API conversion.
   }
   return CheckNumbers(ids,items,before,mask);
 }
 static bool Sampler(Texture t,TextureInput q){
   return (int)t.filterMode==q.filter_mode&&t.anisoLevel==q.aniso&&BitConverter.ToInt32(BitConverter.GetBytes(t.mipMapBias),0)==q.mip_bias_bits&&(int)t.wrapModeU==q.wrap_u&&(int)t.wrapModeV==q.wrap_v&&(int)t.wrapModeW==q.wrap_w;
 }
 static Texture Upload(TextureInput q,Receipt r){
   Need(q.width>0&&q.height>0&&q.width<=4096&&q.height<=4096&&q.mips>=1&&q.mips<=13&&q.color_space==0&&q.slices!=null);
   var bytes=Resources.Load<TextAsset>(q.file);Need(bytes!=null);var raw=bytes.bytes;
   Need(raw.Length==q.bytes&&raw.Length==q.slices.Sum()&&Hash(raw)==q.sha256);
   var fmt=(TextureFormat)q.fmt;Need(q.fmt==10||q.fmt==12||q.fmt==25);
   var gf=GraphicsFormatUtility.GetGraphicsFormat(fmt,false);
   Need(SystemInfo.SupportsTextureFormat(fmt)&&SystemInfo.IsFormatSupported(gf,FormatUsage.Sample));
   Texture t=null;
   try{
     if(q.kind=="Texture2D"){
       Need(q.faces==1&&q.slices.Length==q.mips);
       var tex=new Texture2D(q.width,q.height,fmt,q.mips,true);t=tex;
       tex.LoadRawTextureData(raw);tex.Apply(false,false);
       Need(tex.GetRawTextureData<byte>().ToArray().SequenceEqual(raw));
       r.source_slices_exact+=q.mips;
     }else{
       Need(q.kind=="Cubemap"&&q.width==q.height&&q.faces==6&&q.slices.Length==6*q.mips);
       var flags=q.mips>1?TextureCreationFlags.MipChain:TextureCreationFlags.None;
       var tex=new Cubemap(q.width,gf,flags,q.mips);t=tex;
       int off=0;
       for(int f=0;f<6;f++)for(int m=0;m<q.mips;m++){
         int size=q.slices[f*q.mips+m];Need(size>0&&off+size<=raw.Length);
         tex.SetPixelData(raw.Skip(off).Take(size).ToArray(),m,(CubemapFace)f,0);off+=size;
       }
       Need(off==raw.Length);tex.Apply(false,false);off=0;
       for(int f=0;f<6;f++)for(int m=0;m<q.mips;m++){
         int size=q.slices[f*q.mips+m];Need(tex.GetPixelData<byte>(m,(CubemapFace)f).ToArray().SequenceEqual(raw.Skip(off).Take(size)));
         off+=size;r.source_slices_exact++;
       }
     }
     Need(t.width==q.width&&t.height==q.height&&t.mipmapCount==q.mips&&t.graphicsFormat==gf);
     t.filterMode=(FilterMode)q.filter_mode;t.anisoLevel=q.aniso;t.mipMapBias=BitConverter.ToSingle(BitConverter.GetBytes(q.mip_bias_bits),0);
     t.wrapModeU=(TextureWrapMode)q.wrap_u;t.wrapModeV=(TextureWrapMode)q.wrap_v;t.wrapModeW=(TextureWrapMode)q.wrap_w;Need(Sampler(t,q));
     r.texture_uploads_exact++;return t;
   }catch{if(t!=null)Destroy(t);throw;}
 }
 static bool SetGlobals(int[] ids,Texture[] before,Texture[] textures,int mask){
   for(int j=0;j<ids.Length;j++)Shader.SetGlobalTexture(ids[j],(mask&(1<<j))!=0?textures[j]:before[j]);
   return Enumerable.Range(0,ids.Length).All(j=>Shader.GetGlobalTexture(ids[j])==((mask&(1<<j))!=0?textures[j]:before[j]));
 }
 static readonly string[] PerturbLabels={"baseline","constructor_only","raw_3","color_3","raw_4","color_4","raw_pair","color_pair","color_3_repeat","color_4_repeat","raw_pair_repeat","color_pair_repeat","baseline_rollback"};
 static readonly int[] PerturbMasks={0,33,97,97,161,161,225,225,97,161,225,225,0};
 static readonly int[] ColorMasks={0,0,0,64,0,128,0,192,64,128,0,192,0};
 static bool ColorWrite(int i,int colorMask){return (i==3&&(colorMask&64)!=0)||(i==4&&(colorMask&128)!=0);}
 static string PrivateVector(Vector4 v){
   var f=new[]{v.x,v.y,v.z,v.w};Need(f.All(x=>!Single.IsNaN(x)&&!Single.IsInfinity(x)));
   var b=new byte[16];Buffer.BlockCopy(f,0,b,0,16);return Convert.ToBase64String(b);
 }
 static string[] PrivateGet(int[] ids,bool color){
   return new[]{3,4}.Select(i=>color?PrivateVector((Vector4)Shader.GetGlobalColor(ids[i])):PrivateVector(Shader.GetGlobalVector(ids[i]))).ToArray();
 }
 static int Group(PerturbItem x){return x.group;}
 static Vector4 PerturbVector(int i){return new Vector4(.25f+(i%7)/32f,.375f+(i%5)/32f,.5f+(i%3)/32f,.625f+(i%4)/32f);}
 static float Scalar(PerturbInput p,int i,int mask){
   if(i==2&&(mask&32)!=0)return FromBits(p.constructor_bits);
   return PerturbVector(i).x;
 }
 static Matrix4x4 PerturbMatrix(int i){
   var m=new Matrix4x4();
   for(int r=0;r<4;r++)for(int c=0;c<4;c++)m[r,c]=r==c?1f+(1+i%4)/32f:(1+(r*4+c+i)%7)/256f;
   return m;
 }
 static bool SameMatrix(Matrix4x4 a,Matrix4x4 b){
   for(int r=0;r<4;r++)for(int c=0;c<4;c++)if(!Same(a[r,c],b[r,c]))return false;return true;
 }
 static void Perturb(Receipt r,Camera sky,RenderTexture originalRT,Material source,int[] texIds,Texture[] before,Texture[] textures){
   var input=Resources.Load<TextAsset>("Wm01SourcePerturbationInput");Need(input!=null);
   var p=JsonUtility.FromJson<PerturbInput>(input.text);
   Need(p!=null&&p.run_id==r.run_id&&p.items!=null&&p.items.Length==40
     &&p.items.Count(x=>x.kind=="matrix")==6&&p.items.Count(x=>x.kind=="uint")==1
     &&p.items.Count(x=>x.kind=="scalar_vector"&&x.dimension>=1&&x.dimension<=4)==33
     &&p.items.Count(x=>x.kind=="scalar_vector"&&x.group==1)==1
     &&p.items.Count(x=>x.kind=="scalar_vector"&&x.group==2)==15
     &&p.items.Count(x=>x.kind=="scalar_vector"&&x.group==4)==8
     &&p.items.Count(x=>x.kind=="scalar_vector"&&x.group==8)==3
     &&p.items.Count(x=>x.kind=="scalar_vector"&&x.group==16)==2
     &&p.items.Count(x=>x.kind=="scalar_vector"&&x.group==0)==4
     &&p.items.All(x=>x.kind=="scalar_vector"?new[]{0,1,2,4,8,16}.Contains(x.group):x.group==0));
   Need(p.items[2].group==1&&p.items[2].dimension==1&&p.constructor_bits!=p.other_literal_bits
     &&!float.IsNaN(FromBits(p.constructor_bits))&&!float.IsInfinity(FromBits(p.constructor_bits))
     &&!float.IsNaN(FromBits(p.other_literal_bits))&&!float.IsInfinity(FromBits(p.other_literal_bits)));
   var np=Resources.Load<TextAsset>("Wm01SkyboxNumbers");Need(np!=null);
   var numbers=JsonUtility.FromJson<NumberPacket>(np.text);
   Need(numbers!=null&&numbers.run_id==r.run_id&&numbers.items!=null&&numbers.items.Length==5);
   var exact=new Dictionary<int,NumberItem>();
   foreach(var n in numbers.items){
     int i=Array.FindIndex(p.items,x=>x.property==n.property);
     Need(i>=0&&i!=2&&!exact.ContainsKey(i)&&p.items[i].kind=="scalar_vector");
     Need((n.kind=="literal_f32"&&p.items[i].group==8&&p.items[i].dimension==1&&n.bits.Length==1)
       ||(n.kind=="saved_rgba_candidate"&&(p.items[i].group==2||p.items[i].group==4)&&p.items[i].dimension==4&&n.bits.Length==4));
     Need(n.bits.All(b=>!float.IsNaN(FromBits(b))&&!float.IsInfinity(FromBits(b))));
     exact.Add(i,n);
   }
   Need(exact.Values.Count(x=>x.kind=="literal_f32")==3&&exact.Values.Count(x=>x.kind=="saved_rgba_candidate")==2);
   Need(exact.ContainsKey(3)&&exact.ContainsKey(4)&&exact[3].kind=="saved_rgba_candidate"&&exact[4].kind=="saved_rgba_candidate"
     &&p.items[3].group==2&&p.items[4].group==4);
   var ids=p.items.Select(x=>Shader.PropertyToID(x.property)).ToArray();
   Need(ids.Concat(texIds).Distinct().Count()==ids.Length+texIds.Length);
   var oldv=new Vector4[ids.Length];var oldm=new Matrix4x4[ids.Length];var oldu=new int[ids.Length];
   for(int i=0;i<ids.Length;i++){
     var q=p.items[i];if(q.kind=="matrix")oldm[i]=Shader.GetGlobalMatrix(ids[i]);
     else if(q.kind=="uint")oldu[i]=Shader.GetGlobalInteger(ids[i]);
     else if(q.dimension==1)oldv[i]=new Vector4(Shader.GetGlobalFloat(ids[i]),0,0,0);
     else oldv[i]=Shader.GetGlobalVector(ids[i]);
   }
   Func<int,int,Vector4> desired=(i,mask)=>{
     NumberItem n;
     if(exact.TryGetValue(i,out n)&&n.kind=="saved_rgba_candidate"&&((i==3&&(mask&64)!=0)||(i==4&&(mask&128)!=0)))return Number(n);
     var q=p.items[i];return (mask&Group(q))==0?oldv[i]:q.dimension==1?new Vector4(Scalar(p,i,mask),0,0,0):PerturbVector(i);
   };
   var delivered=new Vector4[ids.Length];
   Action<int,int> write=(mask,colorMask)=>{
     Need((colorMask&~mask)==0&&(colorMask&~192)==0);
     for(int i=0;i<ids.Length;i++){
       var q=p.items[i];bool on=(mask&Group(q))!=0;
       if(q.kind=="matrix")Shader.SetGlobalMatrix(ids[i],on?PerturbMatrix(i):oldm[i]);
       else if(q.kind=="uint")Shader.SetGlobalInteger(ids[i],on?1:oldu[i]);
       else if(q.dimension==1)Shader.SetGlobalFloat(ids[i],desired(i,mask).x);
       else if(ColorWrite(i,colorMask)){
         var v=desired(i,mask);Shader.SetGlobalColor(ids[i],new Color(v.x,v.y,v.z,v.w));
         delivered[i]=Shader.GetGlobalVector(ids[i]);PrivateVector(delivered[i]);
       }else Shader.SetGlobalVector(ids[i],desired(i,mask));
     }
   };
   Func<int,int,bool> check=(mask,colorMask)=>{
     for(int i=0;i<ids.Length;i++){
       var q=p.items[i];bool on=(mask&Group(q))!=0;
       if(q.kind=="matrix"){if(!SameMatrix(Shader.GetGlobalMatrix(ids[i]),on?PerturbMatrix(i):oldm[i]))return false;}
       else if(q.kind=="uint"){if(Shader.GetGlobalInteger(ids[i])!=(on?1:oldu[i]))return false;}
       else if(q.dimension==1){if(!Same(Shader.GetGlobalFloat(ids[i]),desired(i,mask).x))return false;}
       else if(!Same(Shader.GetGlobalVector(ids[i]),ColorWrite(i,colorMask)?delivered[i]:desired(i,mask)))return false;
     }
     return true;
   };
   RenderTexture rt=null;Texture2D cpu=null;
   var previous=RenderSettings.skybox;var previousClear=sky.clearFlags;var previousColor=sky.backgroundColor;var previousRotation=sky.transform.rotation;
   try{
     r.perturb_packet_sha256=Hash(input.bytes);Need(SetGlobals(texIds,before,textures,31));
     const int S=8;rt=Target(S,S,24);cpu=new Texture2D(S,S,TextureFormat.RGBAFloat,false,true);
     sky.targetTexture=rt;RenderSettings.skybox=source;sky.clearFlags=CameraClearFlags.Skybox;
     for(int k=0;k<PerturbLabels.Length;k++){
       var row=new PerturbRow{label=PerturbLabels[k],mask=PerturbMasks[k],color_mask=ColorMasks[k],samples=new string[24]};
       write(row.mask,row.color_mask);Need(check(row.mask,row.color_mask));
       row.vector_before=PrivateGet(ids,false);row.color_before=PrivateGet(ids,true);
       for(int f=0;f<Dirs.Length;f++){
         sky.transform.rotation=Quaternion.LookRotation(Dirs[f],Math.Abs(Dirs[f].y)>.5f?Vector3.forward:Vector3.up);
         for(int j=0;j<2;j++){
           sky.backgroundColor=Clears[j];
           for(int t=0;t<2;t++)row.samples[f*4+j*2+t]=Convert.ToBase64String(Read(sky,rt,cpu,S,S,true));
         }
       }
       row.vector_after=PrivateGet(ids,false);row.color_after=PrivateGet(ids,true);
       row.global_readback_exact=check(row.mask,row.color_mask)&&row.vector_before.SequenceEqual(row.vector_after)&&row.color_before.SequenceEqual(row.color_after)
         &&Enumerable.Range(0,texIds.Length).All(i=>Shader.GetGlobalTexture(texIds[i])==textures[i])
         &&RenderSettings.skybox==source;Need(row.global_readback_exact);r.perturb_rows.Add(row);
     }
   }finally{
     write(0,0);r.perturb_restore_exact=check(0,0)&&SetGlobals(texIds,before,textures,0);
     RenderSettings.skybox=previous;sky.targetTexture=originalRT;sky.clearFlags=previousClear;sky.backgroundColor=previousColor;sky.transform.rotation=previousRotation;
     if(rt!=null){rt.Release();Destroy(rt);}if(cpu!=null)Destroy(cpu);
   }
   Need(r.perturb_restore_exact&&r.perturb_rows.Count==PerturbLabels.Length);
 }
 IEnumerator Start(){
   Application.runInBackground=true;yield return null;
   string root=null;AssetBundle bundle=null;Material source=null,authored=null,probe=null;Cubemap cube=null;Mesh mesh=null;
   GameObject obj=null,skyObj=null,probeObj=null;Camera sky=null,cam=null;RenderTexture skyRT=null,probeRT=null;Texture2D skyCpu=null,probeCpu=null;
   var r=new Receipt{backend=SystemInfo.graphicsDeviceType.ToString(),unity_version=Application.unityVersion,android_player=Application.platform==RuntimePlatform.Android,linear=QualitySettings.activeColorSpace==ColorSpace.Linear,graphics_multi_threaded=SystemInfo.graphicsMultiThreaded};
   bool setup=false;int[] ids=null,numericIds=null;Texture[] before=null,textures=null;NumberItem[] numberItems=null;Vector4[] numericBefore=null;
   try{
     using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
     using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))
     using(var dir=activity.Call<AndroidJavaObject>("getFilesDir"))root=Path.Combine(dir.Call<string>("getAbsolutePath"),"wm01-layer-capture");
     Need(!Directory.Exists(root));Directory.CreateDirectory(root);
     var boot=Resources.Load<TextAsset>("Wm01BootInput");Need(boot!=null);var b=JsonUtility.FromJson<BootInput>(boot.text);
     Need(b!=null&&!String.IsNullOrEmpty(b.run_id)&&b.expected_backend=="Vulkan");r.run_id=b.run_id;
     using(var version=new AndroidJavaClass("android.os.Build$VERSION"))r.guest_api=version.GetStatic<int>("SDK_INT");
     var dev=SystemInfo.graphicsDeviceName??"";r.device_family=dev.IndexOf("lavapipe",StringComparison.OrdinalIgnoreCase)>=0||dev.IndexOf("llvmpipe",StringComparison.OrdinalIgnoreCase)>=0?"lavapipe":"other_or_unknown";
     Need(r.android_player&&r.linear&&r.backend=="Vulkan"&&r.guest_api==30&&r.device_family=="lavapipe"&&r.unity_version=="2021.3.45f2"&&!r.graphics_multi_threaded);
     r.phase="source_bundle";
     var packet=Resources.Load<TextAsset>("Wm01SkyboxInput");var bytes=Resources.Load<TextAsset>("Wm01SourceSkyboxBundle");Need(packet!=null&&bytes!=null);
     var q=JsonUtility.FromJson<BundleInput>(packet.text);var raw=bytes.bytes;
     Need(q!=null&&q.run_id==r.run_id&&raw.Length==q.bundle_bytes&&raw.Length>0&&raw.Length<=16*1024*1024&&Hash(raw)==q.bundle_sha256);
     r.bundle_sha256=q.bundle_sha256;r.source_bundle_exact=true;
     bundle=AssetBundle.LoadFromMemory(raw);Need(bundle!=null);
     var shader=bundle.LoadAsset<Shader>("wm01_skybox_shader");source=bundle.LoadAsset<Material>("wm01_skybox_material");
     Need(shader!=null&&source!=null&&source.shader==shader&&shader.isSupported&&shader.name=="Hidden/WM01/SourceSkyboxCandidate/raw_default");
     r.source_property_count=shader.GetPropertyCount();Need(r.source_property_count==0&&source.shaderKeywords.Length==0);r.source_material_shader_exact=true;
     r.phase="texture_upload";
     var ti=Resources.Load<TextAsset>("Wm01SkyboxTextures");Need(ti!=null);
     var tp=JsonUtility.FromJson<TexturePacket>(ti.text);Need(tp!=null&&tp.run_id==r.run_id&&tp.items!=null&&tp.items.Length==5);
     ids=tp.items.Select(x=>Shader.PropertyToID(x.property)).ToArray();Need(ids.Distinct().Count()==5);
     before=ids.Select(x=>Shader.GetGlobalTexture(x)).ToArray();
     textures=new Texture[5];
     for(int j=0;j<5;j++)textures[j]=Upload(tp.items[j],r);
     Need(r.texture_uploads_exact==5&&r.source_slices_exact==24);
     r.phase="numeric_packet";
     var np=Resources.Load<TextAsset>("Wm01SkyboxNumbers");Need(np!=null);
     var nums=JsonUtility.FromJson<NumberPacket>(np.text);Need(nums!=null&&nums.run_id==r.run_id&&nums.items!=null&&nums.items.Length==5);
     numberItems=nums.items;
     Need(numberItems.Take(3).All(x=>x.kind=="literal_f32"&&x.bits!=null&&x.bits.Length==1)&&numberItems.Skip(3).All(x=>x.kind=="saved_rgba_candidate"&&x.bits!=null&&x.bits.Length==4));
     Need(numberItems.All(x=>x.bits.All(v=>!Single.IsNaN(FromBits(v))&&!Single.IsInfinity(FromBits(v)))));
     numericIds=numberItems.Select(x=>Shader.PropertyToID(x.property)).ToArray();
     Need(numericIds.Concat(ids).Distinct().Count()==10);
     numericBefore=Enumerable.Range(0,5).Select(j=>ReadNumber(numericIds[j],numberItems[j])).ToArray();
     r.numeric_packet_sha256=Hash(np.bytes);r.numeric_packet_items=5;
     r.phase="setup";Need(SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBFloat)&&SystemInfo.SupportsTextureFormat(TextureFormat.RGBAHalf));
     foreach(var c in FindObjectsOfType<Camera>())c.enabled=false;
     r.no_local_probes=FindObjectsOfType<ReflectionProbe>().Length==0;Need(r.no_local_probes);
     var a=Resources.Load<Shader>("Wm01AuthoredSkybox");var ps=Resources.Load<Shader>("Wm01EngineReflectionProbe");Need(a!=null&&ps!=null&&a.isSupported&&ps.isSupported);
     authored=new Material(a);probe=new Material(ps);cube=Cube();
     skyObj=new GameObject("WM01 sky camera");sky=skyObj.AddComponent<Camera>();sky.enabled=false;sky.cullingMask=0;
     sky.fieldOfView=90;sky.aspect=1;sky.nearClipPlane=.1f;sky.farClipPlane=100;sky.renderingPath=RenderingPath.Forward;sky.allowHDR=true;sky.allowMSAA=false;
     skyRT=Target(Side,Side,24);sky.targetTexture=skyRT;skyCpu=new Texture2D(Side,Side,TextureFormat.RGBAFloat,false,true);
     obj=new GameObject("WM01 reflection quad");obj.layer=30;var mr=obj.AddComponent<MeshRenderer>();var mf=obj.AddComponent<MeshFilter>();mesh=new Mesh();
     mesh.vertices=new[]{new Vector3(-9,-.5f,0),new Vector3(9,-.5f,0),new Vector3(9,.5f,0),new Vector3(-9,.5f,0)};
     mesh.uv=new[]{new Vector2(0,0),new Vector2(1,0),new Vector2(1,1),new Vector2(0,1)};mesh.triangles=new[]{0,1,2,0,2,3};mesh.RecalculateNormals();mesh.RecalculateBounds();
     mf.sharedMesh=mesh;mr.sharedMaterial=probe;mr.lightProbeUsage=LightProbeUsage.Off;mr.reflectionProbeUsage=ReflectionProbeUsage.BlendProbes;mr.shadowCastingMode=ShadowCastingMode.Off;mr.receiveShadows=false;
     probeObj=new GameObject("WM01 reflection camera");cam=probeObj.AddComponent<Camera>();cam.enabled=false;cam.cullingMask=1<<30;cam.transform.position=new Vector3(0,0,-2);
     cam.orthographic=true;cam.orthographicSize=.5f;cam.aspect=18;cam.nearClipPlane=.1f;cam.farClipPlane=10;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(-1,-1,-1,1);cam.renderingPath=RenderingPath.Forward;cam.allowHDR=true;cam.allowMSAA=false;
     probeRT=Target(Width,1,0);cam.targetTexture=probeRT;probeCpu=new Texture2D(Width,1,TextureFormat.RGBAFloat,false,true);r.float_target=true;
     RenderSettings.sun=null;RenderSettings.fog=false;RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=Color.black;RenderSettings.reflectionIntensity=1;r.phase="source_perturbation";Perturb(r,sky,skyRT,source,ids,before,textures);setup=true;
   }catch(Exception e){r.failure_category=e.GetType().Name;}
   if(setup){
     for(int i=0;i<Labels.Length;i++){
       var row=new Row{label=Labels[i],sky_base64=new string[24],probe_base64=new string[14]};r.phase=row.label;bool configured=false;
       Material wanted=i<2?null:(i>=4&&i<11)?source:authored;var mode=i==1?DefaultReflectionMode.Custom:DefaultReflectionMode.Skybox;
       try{
         row.global_mask=Masks[i];row.global_readback_exact=SetGlobals(ids,before,textures,row.global_mask);Need(row.global_readback_exact);
         row.numeric_mask=NumericMasks[i];row.numeric_readback_exact=SetNumbers(numericIds,numberItems,numericBefore,row.numeric_mask);Need(row.numeric_readback_exact);
         if(wanted==authored)authored.SetVector("_DiagnosticColor",i==3?new Vector4(.75f,.125f,.5f,1):new Vector4(.25f,.5f,.125f,1));
         RenderSettings.skybox=wanted;RenderSettings.defaultReflectionMode=mode;RenderSettings.customReflection=i==1?cube:null;
         sky.clearFlags=wanted==null?CameraClearFlags.SolidColor:CameraClearFlags.Skybox;row.default_mode=(int)mode;
         if(wanted!=null){row.environment_update_requested=true;try{DynamicGI.UpdateEnvironment();}catch(Exception){row.environment_update_exception=true;}}
         configured=true;
       }catch(Exception e){r.failure_category=e.GetType().Name;}
       if(!configured)break;
       for(int frame=0;frame<12;frame++)yield return null;
       try{
         row.sky_repeat_exact=true;row.probe_repeat_exact=true;
         for(int f=0;f<Dirs.Length;f++){
           sky.transform.rotation=Quaternion.LookRotation(Dirs[f],Math.Abs(Dirs[f].y)>.5f?Vector3.forward:Vector3.up);
           for(int j=0;j<2;j++){
             sky.backgroundColor=Clears[j];
             byte[] x=Read(sky,skyRT,skyCpu,Side,Side,true),y=Read(sky,skyRT,skyCpu,Side,Side,true);
             row.sky_base64[f*4+j*2]=Convert.ToBase64String(x);row.sky_base64[f*4+j*2+1]=Convert.ToBase64String(y);row.sky_repeat_exact&=x.SequenceEqual(y);
           }
         }
         int[] fields={0,1,2,3,4,5,12};
         for(int j=0;j<fields.Length;j++){
           var x=Probe(cam,probeRT,probeCpu,probe,fields[j]);var y=Probe(cam,probeRT,probeCpu,probe,fields[j]);
           row.probe_base64[j*2]=Convert.ToBase64String(x);row.probe_base64[j*2+1]=Convert.ToBase64String(y);row.probe_repeat_exact&=x.SequenceEqual(y);
           if(fields[j]==12)Need(Control(x)&&Control(y));
         }
         r.authored_control_exact=true;
         row.settings_exact=RenderSettings.skybox==wanted&&RenderSettings.defaultReflectionMode==mode&&RenderSettings.customReflection==(i==1?cube:null)&&RenderSettings.reflectionIntensity==1f&&sky.actualRenderingPath==RenderingPath.Forward&&cam.actualRenderingPath==RenderingPath.Forward&&FindObjectsOfType<ReflectionProbe>().Length==0;
         Need(row.settings_exact);row.global_readback_exact&=Enumerable.Range(0,ids.Length).All(j=>Shader.GetGlobalTexture(ids[j])==((row.global_mask&(1<<j))!=0?textures[j]:before[j]));Need(row.global_readback_exact);row.numeric_readback_exact&=CheckNumbers(numericIds,numberItems,numericBefore,row.numeric_mask);Need(row.numeric_readback_exact);r.rows.Add(row);
       }catch(Exception e){r.failure_category=e.GetType().Name;break;}
     }
     if(r.rows.Count==Labels.Length){r.status="OBSERVED";r.phase="complete";}
   }
   try{
     if(numericIds!=null&&numberItems!=null&&numericBefore!=null){r.numeric_restore_exact=SetNumbers(numericIds,numberItems,numericBefore,0);Need(r.numeric_restore_exact);}
     if(ids!=null&&before!=null&&textures!=null){r.global_restore_exact=SetGlobals(ids,before,textures,0);Need(r.global_restore_exact);foreach(var t in textures)if(t!=null)Destroy(t);}
     RenderSettings.skybox=null;RenderSettings.customReflection=null;RenderSettings.defaultReflectionMode=DefaultReflectionMode.Skybox;
     if(sky!=null)sky.targetTexture=null;if(cam!=null)cam.targetTexture=null;
     if(skyRT!=null){skyRT.Release();Destroy(skyRT);}if(probeRT!=null){probeRT.Release();Destroy(probeRT);}
     if(skyCpu!=null)Destroy(skyCpu);if(probeCpu!=null)Destroy(probeCpu);if(obj!=null)Destroy(obj);if(skyObj!=null)Destroy(skyObj);if(probeObj!=null)Destroy(probeObj);
     if(mesh!=null)Destroy(mesh);if(authored!=null)Destroy(authored);if(probe!=null)Destroy(probe);if(cube!=null)Destroy(cube);if(bundle!=null)bundle.Unload(true);
   }catch(Exception e){r.status="INCONCLUSIVE";r.phase="cleanup";r.failure_category=e.GetType().Name;}
   if(root!=null&&Directory.Exists(root)){try{File.WriteAllText(Path.Combine(root,"receipt.json.tmp"),JsonUtility.ToJson(r));File.Move(Path.Combine(root,"receipt.json.tmp"),Path.Combine(root,"receipt.json"));}catch(Exception){}}
   float end=Time.realtimeSinceStartup+90;
   while(root!=null&&!File.Exists(Path.Combine(root,"ack"))&&Time.realtimeSinceStartup<end)yield return null;
   using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
   using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity")){
     activity.Call("runOnUiThread",new AndroidJavaRunnable(()=>{
       using(var uiPlayer=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
       using(var uiActivity=uiPlayer.GetStatic<AndroidJavaObject>("currentActivity"))uiActivity.Call("finish");
     }));
   }
 }
}
