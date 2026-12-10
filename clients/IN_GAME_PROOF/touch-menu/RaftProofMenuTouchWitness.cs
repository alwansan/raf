// Passive witness only. Never invokes a listener or sends pointer events.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;
using UnityEngine.UI;
using Debug=UnityEngine.Debug;

namespace RaftIndependentProof
{
    [DisallowMultipleComponent]
    public sealed class RaftProofMenuTouchWitness : MonoBehaviour
    {
        public RaftProofMenuRoute route;
        readonly object sync=new object();
        bool pending,available,geometryOk,stopped;
        RaftProofAndroidDisplay.Geometry geometry;
        long geometryTick;
        float nextRequest;
        int sequence;

        public static bool TryPixel(Vector2 unity,int w,int h,out int x,out int y)
        {
            x=y=0;
            if(w<64 || h<64 || w>8192 || h>8192 ||
                Single.IsNaN(unity.x) || Single.IsNaN(unity.y) ||
                Single.IsInfinity(unity.x) || Single.IsInfinity(unity.y) ||
                unity.x<2 || unity.x>=w-2 || unity.y<2 || unity.y>=h-2) return false;
            x=Mathf.FloorToInt(unity.x);
            y=h-1-Mathf.FloorToInt(unity.y);
            return x>=2 && x<w-2 && y>=2 && y<h-2;
        }

        static bool HitNeighborhood(EventSystem es,GameObject expected,int x,int y,int h)
        {
            var results=new List<RaycastResult>();
            // Test both conventional bottom-origin conversions, plus one-pixel
            // rounding tolerance. An overlapping control blocks the whole point.
            for(int dx=-1;dx<=1;dx++)
            for(int dy=-1;dy<=2;dy++)
            {
                var data=new PointerEventData(es){
                    position=new Vector2(x+dx,h-1-y+dy),
                    button=PointerEventData.InputButton.Left};
                results.Clear();es.RaycastAll(data,results);
                if(!RaftProofMenuRoute.ExactTopHit(results,expected)) return false;
            }
            return true;
        }

        public bool TryTapPoint(int w,int h,out int x,out int y)
        {
            x=y=0;
            if(!route || route.gameObject!=gameObject || !route.componentMode || !route.BindingExact() ||
                !route.expectedButton.isActiveAndEnabled || !route.expectedButton.IsInteractable() ||
                !route.expectedReceiver.gameObject.activeInHierarchy) return false;
            var es=EventSystem.current;
            var button=route.expectedButton;
            var rect=button.transform as RectTransform;
            var canvas=button.GetComponentInParent<Canvas>();
            if(!es || !es.isActiveAndEnabled || !es.currentInputModule || !es.currentInputModule.isActiveAndEnabled ||
                !rect || !canvas || !canvas.isActiveAndEnabled || !canvas.rootCanvas ||
                canvas.rootCanvas.targetDisplay!=0 || w!=Screen.width || h!=Screen.height) return false;
            var root=canvas.rootCanvas;
            Camera camera=root.renderMode==RenderMode.ScreenSpaceOverlay?null:root.worldCamera;
            if(root.renderMode!=RenderMode.ScreenSpaceOverlay && (!camera || !camera.isActiveAndEnabled)) return false;
            var point=RectTransformUtility.WorldToScreenPoint(camera,rect.TransformPoint(rect.rect.center));
            return TryPixel(point,w,h,out x,out y) && HitNeighborhood(es,gameObject,x,y,h);
        }

        void RequestGeometry()
        {
            lock(sync) { if(pending || available) return;pending=true; }
            try
            {
                RaftProofAndroidDisplay.OnUiThread(()=>{
                    RaftProofAndroidDisplay.Geometry g=default(RaftProofAndroidDisplay.Geometry);
                    bool ok=false;
                    try { ok=RaftProofAndroidDisplay.TryRead(out g); }
                    catch(Exception) { ok=false; }
                    lock(sync)
                    {
                        geometry=g;geometryOk=ok;geometryTick=Stopwatch.GetTimestamp();
                        pending=false;available=true;
                    }
                });
            }
            catch(Exception)
            {
                lock(sync)
                {
                    pending=false;geometryOk=false;available=true;
                    geometryTick=Stopwatch.GetTimestamp();
                }
            }
        }

        void Update()
        {
            if(stopped) return;
            if(!route || !Regex.IsMatch(route.runId??"","^[0-9]+-[0-9]+$") ||
                Application.platform!=RuntimePlatform.Android || sequence>=600)
            {
                stopped=true;return;
            }
            bool got=false,ok=false;
            RaftProofAndroidDisplay.Geometry g=default(RaftProofAndroidDisplay.Geometry);
            lock(sync)
            {
                if(available)
                {
                    got=true;available=false;g=geometry;
                    double age=(Stopwatch.GetTimestamp()-geometryTick)*1000.0/Stopwatch.Frequency;
                    ok=geometryOk && age>=0 && age<=1800;
                }
            }
            if(got)
            {
                int x=0,y=0;
                bool ready=false;
                try
                {
                    ready=ok && Application.isFocused && Screen.fullScreen &&
                        SystemInfo.graphicsDeviceType==GraphicsDeviceType.Vulkan &&
                        Input.touchCount==0 && TryTapPoint(g.Width,g.Height,out x,out y);
                }
                catch(Exception) { ready=false; }
                sequence++;
                string prefix="RAFT_PRIVATE_TOUCH_SAMPLE run="+route.runId+" seq="+sequence;
                // Coordinates are private, never emitted by the host aggregate parser.
                if(ready)
                    Debug.Log(prefix+" state=READY x="+x+" y="+y+" w="+g.Width+" h="+g.Height+
                        " rot="+g.Rotation+" elapsed_ms="+g.ElapsedMs+
                        " binding=true top_hit=true fullscreen=true no_input=true");
                else Debug.Log(prefix+" state=BLOCKED");
            }
            if(Time.realtimeSinceStartup>=nextRequest)
            {
                nextRequest=Time.realtimeSinceStartup+0.55f;
                RequestGeometry();
            }
        }
    }
}
