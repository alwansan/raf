using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

public static class SpectrumBlitTargetValidation
{
    const int Size = 8;
    static readonly Color32[] Sentinels = {
        new Color32(12,34,56,255), new Color32(78,90,123,255), new Color32(145,167,189,255)
    };
    [Serializable] public class Row
    {
        public int pass, swap, active_object, camera_object, explicit_object;
        public string overload;
        public int before_active, after_active, camera_target_before, camera_target_after;
        public bool main_camera_before, main_camera_after;
        public string[] pre, post;
    }
    [Serializable] public class Receipt
    {
        public string run_id, unity, backend, renderer, context, mode;
        public bool authored_only, linear, completed;
        public int size, shader_pass_count;
        public string[] target_graphics_formats;
        public Row[] rows;
    }

    static string Arg(string name)
    {
        var args = Environment.GetCommandLineArgs();
        int at = Array.IndexOf(args, name);
        if (at < 0 || at+1 >= args.Length || String.IsNullOrEmpty(args[at+1]))
            throw new InvalidOperationException("missing_argument:" + name);
        return args[at+1];
    }
    static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }
    static int Identity(RenderTexture value, RenderTexture[] targets)
    {
        if (value == null) return -1;
        for (int i=0; i<targets.Length; ++i) if (value == targets[i]) return i;
        return -2;
    }
    static RenderTexture NewTarget()
    {
        var rt = new RenderTexture(Size, Size, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
        rt.useMipMap = false;
        rt.autoGenerateMips = false;
        rt.antiAliasing = 1;
        rt.filterMode = FilterMode.Point;
        rt.wrapMode = TextureWrapMode.Clamp;
        Require(rt.Create() && rt.IsCreated() && !rt.sRGB && rt.format == RenderTextureFormat.ARGB32,
            "linear_argb32_target_creation");
        return rt;
    }
    static void ClearTarget(RenderTexture target, Color32 color)
    {
        RenderTexture.active = target;
        GL.sRGBWrite = false;
        GL.Clear(false, true, color);
    }
    static string Read(RenderTexture target)
    {
        RenderTexture prior = RenderTexture.active;
        var read = new Texture2D(Size, Size, TextureFormat.RGBA32, false, true);
        try {
            RenderTexture.active = target;
            read.ReadPixels(new Rect(0,0,Size,Size),0,0,false);
            read.Apply(false,false);
            var colors = read.GetPixels32();
            Require(colors.Length == Size*Size, "readback_size");
            var bytes = new byte[colors.Length*4];
            for (int i=0; i<colors.Length; ++i) {
                bytes[i*4]=colors[i].r; bytes[i*4+1]=colors[i].g;
                bytes[i*4+2]=colors[i].b; bytes[i*4+3]=colors[i].a;
            }
            return Convert.ToBase64String(bytes);
        } finally {
            RenderTexture.active = prior;
            UnityEngine.Object.DestroyImmediate(read);
        }
    }
    static string[] Capture(RenderTexture[] targets)
    {
        var output = new string[targets.Length];
        for (int i=0; i<targets.Length; ++i) output[i]=Read(targets[i]);
        return output;
    }
    static void Persist(string path, string content)
    {
        // Distinct phase files survive a later native crash; write and flush before next API call.
        byte[] bytes = System.Text.Encoding.UTF8.GetBytes(content);
        using(var stream = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.Read)) {
            stream.Write(bytes,0,bytes.Length);
            stream.Flush(true);
        }
    }
    static void Phase(string root, string mode, int swap, int pass, string phase)
    {
        string key=mode+"-"+swap+"-"+pass+"-"+phase;
        Persist(Path.Combine(root,key+".txt"),key+"\n");
        Debug.Log("GT_SPECTRUM_BLIT_PHASE "+key);
    }
    public static void Run()
    {
        int exitCode=1;
        var targets = new RenderTexture[3];
        Material mat=null;
        Texture2D source=null;
        GameObject cameraObject=null;
        Camera camera=null;
        RenderTexture previous = RenderTexture.active;
        bool previousSRGB = GL.sRGBWrite;
        try {
            Require(Application.unityVersion == "2021.3.45f2", "unexpected_editor_version");
            Require(SystemInfo.graphicsDeviceType == GraphicsDeviceType.Vulkan, "actual_vulkan_required");
            Require(QualitySettings.activeColorSpace == ColorSpace.Linear, "linear_project_required");
            Require(SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGB32), "argb32_support");
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            cameraObject = new GameObject("Authored diagnostic main camera");
            cameraObject.tag = "MainCamera";
            camera = cameraObject.AddComponent<Camera>();
            camera.enabled=true;
            camera.clearFlags=CameraClearFlags.Nothing;
            camera.cullingMask=0;
            for (int i=0; i<targets.Length; ++i) targets[i]=NewTarget();
            Require(targets[0]!=targets[1] && targets[0]!=targets[2] && targets[1]!=targets[2], "distinct_targets");
            source = new Texture2D(Size,Size,TextureFormat.RGBA32,false,true);
            source.filterMode=FilterMode.Point;
            source.wrapMode=TextureWrapMode.Clamp;
            var src = new Color32[Size*Size];
            for (int i=0; i<src.Length; ++i) src[i]=new Color32(51,153,204,255);
            source.SetPixels32(src);
            source.Apply(false,false);
            var shader = AssetDatabase.LoadAssetAtPath<Shader>("Assets/SpectrumBlitTarget.shader");
            Require(shader != null && shader.isSupported, "authored_shader_support");
            mat = new Material(shader);
            Require(mat.passCount==7, "seven_authored_pass_indices");
            var rows = new List<Row>();
            string overload=Arg("-gtSpectrumMode");
            Require(overload=="implicit" || overload=="explicit_null" || overload=="explicit_target",
                "one_isolated_overload_required");
            string report=Arg("-gtSpectrumReport");
            string root=Path.GetDirectoryName(report);
            var receipt=new Receipt {
                run_id=Arg("-gtSpectrumRunId"),unity=Application.unityVersion,
                backend=SystemInfo.graphicsDeviceType.ToString(),renderer=SystemInfo.graphicsDeviceName,
                context="editor_execute_method_outside_camera_render_main_camera_target_assigned",
                authored_only=true,linear=true,completed=false,size=Size,shader_pass_count=mat.passCount,
                mode=overload,target_graphics_formats=Array.ConvertAll(targets,t=>t.graphicsFormat.ToString()),
                rows=new Row[0]
            };
            foreach (int swap in new[]{0,1})
            foreach (int pass in new[]{2,5}) {
                int a=swap, c=1-swap;
                camera.targetTexture=targets[c];
                for (int i=0; i<targets.Length; ++i) ClearTarget(targets[i],Sentinels[i]);
                RenderTexture.active=targets[a];
                GL.sRGBWrite=false;
                var row=new Row {
                    pass=pass,swap=swap,overload=overload,active_object=a,camera_object=c,explicit_object=2,
                    pre=Capture(targets),before_active=Identity(RenderTexture.active,targets),
                    main_camera_before=(Camera.main==camera),camera_target_before=Identity(camera.targetTexture,targets)
                };
                Require(row.before_active==a && row.main_camera_before && row.camera_target_before==c,
                    "precondition_active_vs_camera");
                Phase(root,overload,swap,pass,"pre_blit");
                // Exactly the two public overloads under test and a positive explicit-target control.
                if (overload=="implicit") Graphics.Blit(source,mat,pass);
                else if (overload=="explicit_null") Graphics.Blit(source,(RenderTexture)null,mat,pass);
                else Graphics.Blit(source,targets[2],mat,pass);
                // Observe engine state before readback temporarily changes RenderTexture.active.
                row.after_active=Identity(RenderTexture.active,targets);
                row.main_camera_after=(Camera.main==camera);
                row.camera_target_after=Identity(camera.targetTexture,targets);
                Phase(root,overload,swap,pass,"returned_before_readback");
                row.post=Capture(targets);
                rows.Add(row);
                receipt.rows=new[]{row};
                Persist(Path.Combine(root,overload+"-"+swap+"-"+pass+"-row.json"),JsonUtility.ToJson(receipt,true));
                Phase(root,overload,swap,pass,"row_saved");
            }
            receipt.rows=rows.ToArray();
            receipt.completed=true;
            Persist(report,JsonUtility.ToJson(receipt,true));
            Debug.Log("GT_SPECTRUM_BLIT_TARGET_AUTHORED_READBACK_COMPLETE rows="+rows.Count);
            exitCode=0;
        } catch (Exception ex) {
            Debug.LogError("GT_SPECTRUM_BLIT_TARGET_FAILURE "+ex);
        } finally {
            if(camera!=null) camera.targetTexture=null;
            RenderTexture.active=previous;
            GL.sRGBWrite=previousSRGB;
            if(mat!=null) UnityEngine.Object.DestroyImmediate(mat);
            if(source!=null) UnityEngine.Object.DestroyImmediate(source);
            if(cameraObject!=null) UnityEngine.Object.DestroyImmediate(cameraObject);
            foreach(var target in targets) if(target!=null) {
                target.Release(); UnityEngine.Object.DestroyImmediate(target);
            }
            EditorApplication.Exit(exitCode);
        }
    }
}
