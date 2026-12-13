package com.alwansan.raft.sourceinjector;

import android.app.Activity;
import android.app.Instrumentation;
import android.app.UiAutomation;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.accessibility.AccessibilityNodeInfo;

// Disposable authored native-fixture calibration only. Does not run in the
// target process, attach to Unity, invoke a receiver or mutate UI state.
// UiAutomation uses Android's real input dispatcher; injected is not physical.
public final class SourceInstrumentation extends Instrumentation {
    private Bundle args;
    private static final String TARGET="com.alwansan.raft.sourcefixture";
    @Override public void onCreate(Bundle a) {
        super.onCreate(a);
        args=a;
        start();
    }
    @Override public void onStart() {
        Bundle out=new Bundle();
        boolean down=false,up=false,scope=false;
        int scopeSamples=0,emptyRoots=0,otherRoots=0;
        String stage="ARGUMENTS",failure="NONE";
        try {
            if(args==null)throw new IllegalStateException();
            String run=args.getString("run"),trial=args.getString("trial");
            if(run==null || !run.matches("[0-9]+-[0-9]+") ||
               (!"touch".equals(trial) && !"mouse".equals(trial)))throw new IllegalStateException();
            String sx=args.getString("x"),sy=args.getString("y");
            if(sx==null || sy==null || !sx.matches("[1-9][0-9]{0,3}") || !sy.matches("[1-9][0-9]{0,3}"))throw new IllegalStateException();
            int x=Integer.parseInt(sx),y=Integer.parseInt(sy);
            stage="AUTOMATION";
            UiAutomation ui=getUiAutomation(UiAutomation.FLAG_DONT_SUPPRESS_ACCESSIBILITY_SERVICES);
            if(ui==null)throw new IllegalStateException();
            stage="SCOPE";
            // Accessibility startup can lag the first clean launch. Poll only
            // before sending anything; no fallback package and no injection retry.
            long deadline=SystemClock.uptimeMillis()+5000;
            while(scopeSamples<25 && SystemClock.uptimeMillis()<deadline) {
                scopeSamples++;
                AccessibilityNodeInfo root=ui.getRootInActiveWindow();
                try {
                    if(root==null)emptyRoots++;
                    else if(root.getPackageName()!=null && TARGET.contentEquals(root.getPackageName())) {
                        scope=true;break;
                    } else otherRoots++;
                } finally {
                    if(root!=null)root.recycle();
                }
                SystemClock.sleep(200);
            }
            if(!scope)throw new IllegalStateException();
            stage="PREPARE";
            boolean mouse="mouse".equals(trial);
            MotionEvent.PointerProperties pp=new MotionEvent.PointerProperties();
            pp.id=0;
            pp.toolType=mouse?MotionEvent.TOOL_TYPE_MOUSE:MotionEvent.TOOL_TYPE_FINGER;
            MotionEvent.PointerCoords pc=new MotionEvent.PointerCoords();
            pc.x=x;pc.y=y;pc.pressure=1f;pc.size=1f;
            MotionEvent.PointerProperties[] props={pp};
            MotionEvent.PointerCoords[] coords={pc};
            int source=mouse?InputDevice.SOURCE_MOUSE:InputDevice.SOURCE_TOUCHSCREEN;
            long t=SystemClock.uptimeMillis();
            MotionEvent d=MotionEvent.obtain(t,t,MotionEvent.ACTION_DOWN,1,props,coords,0,
                mouse?MotionEvent.BUTTON_PRIMARY:0,1f,1f,0,0,source,0);
            stage="DOWN";
            try {down=ui.injectInputEvent(d,true);} finally {d.recycle();}
            if(!down)throw new IllegalStateException();
            SystemClock.sleep(100);
            pc.pressure=0f;
            MotionEvent u=MotionEvent.obtain(t,SystemClock.uptimeMillis(),MotionEvent.ACTION_UP,1,
                props,coords,0,0,1f,1f,0,0,source,0);
            stage="UP";
            try {up=ui.injectInputEvent(u,true);} finally {u.recycle();}
            if(!up)throw new IllegalStateException();
            stage="COMPLETE";
        } catch(Exception e) {
            // Only a bounded enum; no raw exception, coordinate or device identity.
            failure=e instanceof SecurityException?"SECURITY":
                    e instanceof IllegalStateException?"STATE":
                    e instanceof IllegalArgumentException?"ARGUMENT":"OTHER";
        }
        out.putString("stage",stage);
        out.putString("failure",failure);
        out.putString("scope_samples",Integer.toString(scopeSamples));
        out.putString("empty_roots",Integer.toString(emptyRoots));
        out.putString("other_roots",Integer.toString(otherRoots));
        out.putString("scope_exact",Boolean.toString(scope));
        out.putString("down_transport",Boolean.toString(down));
        out.putString("up_transport",Boolean.toString(up));
        finish(scope&&down&&up?Activity.RESULT_OK:Activity.RESULT_CANCELED,out);
    }
}
