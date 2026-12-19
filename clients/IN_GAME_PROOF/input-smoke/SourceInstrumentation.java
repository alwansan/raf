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
    private UiAutomation dispatcher;
    private long startTime;
    private void send(int action,int count,float x,float y,float rx,float ry){
        MotionEvent.PointerProperties[] properties=new MotionEvent.PointerProperties[count];
        MotionEvent.PointerCoords[] coords=new MotionEvent.PointerCoords[count];
        for(int i=0;i<count;i++){
            properties[i]=new MotionEvent.PointerProperties();
            properties[i].id=i;properties[i].toolType=MotionEvent.TOOL_TYPE_FINGER;
            coords[i]=new MotionEvent.PointerCoords();
            coords[i].x=i==0?x:rx;coords[i].y=i==0?y:ry;
            coords[i].pressure=(action==1 || (action==262 && i==1))?0:1;
            coords[i].size=.1f;
        }
        MotionEvent e=MotionEvent.obtain(startTime,SystemClock.uptimeMillis(),action,count,properties,coords,
                0,0,1,1,0,0,InputDevice.SOURCE_TOUCHSCREEN,0);
        try { if(!dispatcher.injectInputEvent(e,true))throw new IllegalStateException(); }
        finally {e.recycle();}
        SystemClock.sleep(80);
    }

    private static final String TARGET="com.alwansan.raft.proofcanary";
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
               (!"touch".equals(trial) && !"mouse".equals(trial) && !"dual".equals(trial)))throw new IllegalStateException();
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
            if("dual".equals(trial)) {
                int rx=Integer.parseInt(args.getString("rx")),ry=Integer.parseInt(args.getString("ry"));
                int dx=Integer.parseInt(args.getString("dx")),dy=Integer.parseInt(args.getString("dy"));
                if(rx<=x || rx>8192 || ry<=0 || ry>8192 || dx<1 || dx>=rx || dy<1 || dy>=y)
                    throw new IllegalArgumentException();
                dispatcher=ui;
                startTime=SystemClock.uptimeMillis();
                send(0,1,x,y,rx,ry);
                send(261,2,x,y,rx,ry);
                for(int i=1;i<=10;i++)send(2,2,x,y-dy*i/10f,rx-dx*i/10f,ry);
                SystemClock.sleep(400);
                send(262,2,x,y-dy,rx-dx,ry);
                send(2,1,x,y-dy,rx,ry);
                // Hold the first pointer stationary across slow translated frames.
                // No extra drag may restore the Move value during this interval.
                SystemClock.sleep(2000);
                send(1,1,x,y-dy,rx,ry);
                down=up=true;
            } else {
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
            }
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
