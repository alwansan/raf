package org.raftqa.pad;
import android.app.Instrumentation;
import android.content.Intent;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.InputDevice;
import android.view.MotionEvent;

public class Dual extends Instrumentation {
    public void onCreate(Bundle b){super.onCreate(b);start();}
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
        try { if(!getUiAutomation().injectInputEvent(e,true))throw new IllegalStateException(); }
        finally {e.recycle();}
        SystemClock.sleep(80);
    }
    public void onStart(){
        Bundle result=new Bundle();
        try {
            Probe p=(Probe)startActivitySync(new Intent(getTargetContext(),Probe.class)
                .putExtra("dual",true).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_CLEAR_TASK));
            waitForIdleSync();
            for(int i=0;i<50&&!p.hasWindowFocus();i++)SystemClock.sleep(100);
            if(!p.hasWindowFocus())throw new IllegalStateException();
            float w=p.getWindow().getDecorView().getWidth(),h=p.getWindow().getDecorView().getHeight();
            float x=w*.24f,y=h*.65f,r=w*.75f;
            startTime=SystemClock.uptimeMillis();
            send(0,1,x,y,r,y);
            send(261,2,x,y,r,y);
            for(int i=1;i<=6;i++)send(2,2,x,y-i*8,r-i*8,y);
            send(262,2,x,y-48,r-48,y);
            send(2,1,x,y-56,r,y);
            send(1,1,x,y-56,r,y);
            waitForIdleSync();
            result.putString("result",p.phase==5?"RAFT_DUAL_PASS two_ids=true independent_release=true unity=false":"FAIL phase="+p.phase);
        } catch(Exception e){result.putString("result","FAIL "+e.getClass().getSimpleName());}
        finish(0,result);
    }
}
