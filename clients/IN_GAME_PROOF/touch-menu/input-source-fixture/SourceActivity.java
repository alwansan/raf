package com.alwansan.raft.sourcefixture;

import android.app.Activity;
import android.os.Bundle;
import android.os.SystemClock;
import android.util.Log;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.FrameLayout;
import android.view.Gravity;

// Authored native control only. No changes to the event, no manual click,
// no overlay/input service, and each event delegates exactly once to Activity.
public final class SourceActivity extends Activity {
    private static final String TAG="RaftSourceFixture";
    private String run,trial;
    private Button button;
    private int calls,rows;
    private boolean ready;
    private static String b(boolean v) {return v?"true":"false";}
    private void emit(String msg) {Log.i(TAG,"RAFT_SOURCE_FIXTURE "+msg+" run="+run+" trial="+trial);}
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        run=getIntent().getStringExtra("run");
        trial=getIntent().getStringExtra("trial");
        if(run==null || !run.matches("[0-9]+-[0-9]+") ||
           (!"touch".equals(trial) && !"mouse".equals(trial))) {finish();return;}
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN | WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        getWindow().getDecorView().setSystemUiVisibility(5894);
        FrameLayout root=new FrameLayout(this);
        button=new Button(this);button.setText("New World");
        FrameLayout.LayoutParams p=new FrameLayout.LayoutParams(320,180,Gravity.CENTER);
        root.addView(button,p);setContentView(root);
        button.setOnClickListener(v->{calls++;emit("CLICK count="+calls);button.setText("Opened");});
        button.post(()->{if(button.getWidth()>0 && button.getHeight()>0 && hasWindowFocus())markReady();});
    }
    @Override public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if(focus && button!=null)button.post(()->markReady());
    }
    private void markReady() {
        if(ready || button==null || !hasWindowFocus() || button.getWidth()<=0 || button.getHeight()<=0 || calls!=0)return;
        int[] xy=new int[2];button.getLocationOnScreen(xy);
        ready=true;
        // Private driver consumes only these coordinates; never published.
        emit("READY x="+(xy[0]+button.getWidth()/2)+" y="+(xy[1]+button.getHeight()/2)+" uptime="+SystemClock.uptimeMillis()+" calls=0");
    }
    private void observe(MotionEvent e,String channel) {
        if(!ready || ++rows>32)return;
        int source=e.getSource(),action=e.getActionMasked();
        String src=source==InputDevice.SOURCE_TOUCHSCREEN?"TOUCHSCREEN":
                   source==InputDevice.SOURCE_MOUSE?"MOUSE":"OTHER";
        int tool=e.getPointerCount()==1?e.getToolType(0):-1;
        String kind=tool==MotionEvent.TOOL_TYPE_FINGER?"FINGER":
                    tool==MotionEvent.TOOL_TYPE_MOUSE?"MOUSE":
                    tool==MotionEvent.TOOL_TYPE_UNKNOWN?"UNKNOWN":"OTHER";
        String a=action==MotionEvent.ACTION_DOWN?"DOWN":
                 action==MotionEvent.ACTION_UP?"UP":
                 action==MotionEvent.ACTION_CANCEL?"CANCEL":
                 action==MotionEvent.ACTION_BUTTON_PRESS?"BUTTON_PRESS":
                 action==MotionEvent.ACTION_BUTTON_RELEASE?"BUTTON_RELEASE":
                 action==MotionEvent.ACTION_MOVE?"MOVE":
                 action==MotionEvent.ACTION_HOVER_MOVE?"HOVER_MOVE":"OTHER";
        int[] xy=new int[2];button.getLocationOnScreen(xy);
        boolean hit=e.getPointerCount()==1 && e.getRawX()>=xy[0] &&
            e.getRawX()<xy[0]+button.getWidth() && e.getRawY()>=xy[1] &&
            e.getRawY()<xy[1]+button.getHeight();
        emit("MOTION channel="+channel+" source="+src+" action="+a+" tool="+kind+
             " primary="+b((e.getButtonState()&MotionEvent.BUTTON_PRIMARY)!=0)+
             " single="+b(e.getPointerCount()==1)+" hit="+b(hit));
    }
    @Override public boolean dispatchTouchEvent(MotionEvent e) {
        observe(e,"TOUCH_DISPATCH");return super.dispatchTouchEvent(e);
    }
    @Override public boolean dispatchGenericMotionEvent(MotionEvent e) {
        observe(e,"GENERIC_DISPATCH");return super.dispatchGenericMotionEvent(e);
    }
}
