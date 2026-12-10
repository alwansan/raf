// Read-only Android UI-thread display witness. No input, focus, layout or OS changes.
using System;
using UnityEngine;

namespace RaftIndependentProof
{
    public static class RaftProofAndroidDisplay
    {
        public struct Geometry
        {
            public int Width, Height, Rotation;
            public long ElapsedMs;
        }

#if UNITY_ANDROID && !UNITY_EDITOR
        static bool Origin(AndroidJavaObject view)
        {
            IntPtr array=AndroidJNI.NewIntArray(2);
            try
            {
                var method=AndroidJNI.GetMethodID(view.GetRawClass(),"getLocationOnScreen","([I)V");
                if(method==IntPtr.Zero) return false;
                AndroidJNI.CallVoidMethod(view.GetRawObject(),method,new[]{new jvalue{l=array}});
                var error=AndroidJNI.ExceptionOccurred();
                if(error!=IntPtr.Zero)
                {
                    AndroidJNI.ExceptionClear();AndroidJNI.DeleteLocalRef(error);return false;
                }
                int[] xy=AndroidJNI.FromIntArray(array);
                return xy!=null && xy.Length==2 && xy[0]==0 && xy[1]==0;
            }
            finally { if(array!=IntPtr.Zero) AndroidJNI.DeleteLocalRef(array); }
        }

        static bool FullRect(AndroidJavaObject view,int w,int h)
        {
            if(!view.Call<bool>("isShown") || view.Call<int>("getWidth")!=w ||
                view.Call<int>("getHeight")!=h || !Origin(view)) return false;
            using(var rect=new AndroidJavaObject("android.graphics.Rect"))
            {
                return view.Call<bool>("getGlobalVisibleRect",rect) &&
                    rect.Get<int>("left")==0 && rect.Get<int>("top")==0 &&
                    rect.Get<int>("right")==w && rect.Get<int>("bottom")==h;
            }
        }

        static bool Walk(AndroidJavaObject view,IntPtr surface,IntPtr group,int w,int h,
                         int depth,ref int nodes,ref int surfaces,ref bool exact)
        {
            if(++nodes>256 || depth>16) return false;
            if(!view.Call<bool>("isShown")) return true;
            if(AndroidJNI.IsInstanceOf(view.GetRawObject(),surface))
            {
                surfaces++;
                if(!FullRect(view,w,h) || !view.Call<bool>("hasWindowFocus")) exact=false;
            }
            if(AndroidJNI.IsInstanceOf(view.GetRawObject(),group))
            {
                int count=view.Call<int>("getChildCount");
                if(count<0 || count>256) return false;
                for(int i=0;i<count;i++)
                {
                    using(var child=view.Call<AndroidJavaObject>("getChildAt",i))
                        if(child==null || !Walk(child,surface,group,w,h,depth+1,ref nodes,ref surfaces,ref exact))
                            return false;
                }
            }
            return true;
        }

        // Must run on the Android UI thread. Strict full-screen-only admission;
        // letterbox, overlays/insets, ambiguous surfaces or lost focus stay blocked.
        public static bool TryRead(out Geometry g)
        {
            g=default(Geometry);
            using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
            using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))
            using(var window=activity.Call<AndroidJavaObject>("getWindow"))
            using(var decor=window.Call<AndroidJavaObject>("getDecorView"))
            using(var manager=activity.Call<AndroidJavaObject>("getWindowManager"))
            using(var display=manager.Call<AndroidJavaObject>("getDefaultDisplay"))
            using(var size=new AndroidJavaObject("android.graphics.Point"))
            using(var clock=new AndroidJavaClass("android.os.SystemClock"))
            using(var surface=new AndroidJavaClass("android.view.SurfaceView"))
            using(var group=new AndroidJavaClass("android.view.ViewGroup"))
            {
                if(!activity.Call<bool>("hasWindowFocus") || !decor.Call<bool>("hasWindowFocus") ||
                    display.Call<int>("getDisplayId")!=0) return false;
                display.Call("getRealSize",size);
                int w=size.Get<int>("x"),h=size.Get<int>("y"),rot=display.Call<int>("getRotation");
                if(w<64 || h<64 || w>8192 || h>8192 || rot<0 || rot>3 || !FullRect(decor,w,h)) return false;
                int nodes=0,surfaces=0;bool exact=true;
                if(!Walk(decor,surface.GetRawClass(),group.GetRawClass(),w,h,0,ref nodes,ref surfaces,ref exact)
                    || surfaces!=1 || !exact) return false;
                long elapsed=clock.CallStatic<long>("elapsedRealtime");
                if(elapsed<=0) return false;
                g=new Geometry{Width=w,Height=h,Rotation=rot,ElapsedMs=elapsed};
                return true;
            }
        }

        public static void OnUiThread(Action sample)
        {
            using(var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
            using(var activity=player.GetStatic<AndroidJavaObject>("currentActivity"))
                activity.Call("runOnUiThread",new AndroidJavaRunnable(()=>sample()));
        }
#else
        public static bool TryRead(out Geometry g) { g=default(Geometry);return false; }
        public static void OnUiThread(Action sample) { throw new PlatformNotSupportedException(); }
#endif
    }
}
