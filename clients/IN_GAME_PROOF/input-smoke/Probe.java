package org.raftqa.pad;
import android.app.Activity;
import android.os.Bundle;
import android.util.Log;
import android.view.View;
import android.widget.*;

public class Probe extends Activity {
    private int mouseId=-1;
    public volatile int phase;
    private float x0,y0,x1;
    private boolean both;
    private boolean dual(android.view.MotionEvent e) {
        int a=e.getActionMasked(),n=e.getPointerCount();
        if(!e.isFromSource(android.view.InputDevice.SOURCE_TOUCHSCREEN) || e.getPointerId(0)!=0)phase=-1;
        if(phase==0 && a==0 && n==1){x0=e.getX();y0=e.getY();phase=1;}
        else if(phase==1 && a==5 && n==2 && e.getActionIndex()==1 && e.getPointerId(1)==1){
            x1=e.getX(1);phase=2;
        }else if(phase==2 && n==2 && e.getPointerId(1)==1 && a==2){
            if(e.getY(0)<y0-25 && e.getX(1)<x1-25 && Math.abs(e.getX(0)-x0)<3)both=true;
        }else if(phase==2 && both && a==6 && n==2 && e.getActionIndex()==1)phase=3;
        else if((phase==3||phase==4) && a==2 && n==1 && e.getY()<y0-25)phase=4;
        else if(phase==4 && n==1 && a==1)phase=5;
        else phase=-1;
        return true;
    }
    @Override public boolean dispatchTouchEvent(android.view.MotionEvent e) {
        if(getIntent().getBooleanExtra("dual",false))return dual(e);
        if(e.isFromSource(android.view.InputDevice.SOURCE_MOUSE)) {
            android.view.InputDevice d=e.getDevice();
            if(d==null || !"Raft QA Mouse".equals(d.getName()) || d.isVirtual()) return false;
            if(e.getActionMasked()==android.view.MotionEvent.ACTION_DOWN &&
                (e.getButtonState() & android.view.MotionEvent.BUTTON_PRIMARY)!=0) {
                mouseId=e.getDeviceId();
                Log.i("SMOKE","MOUSE_DOWN "+mouseId+" "+e.getButtonState());
            }
            if(e.getActionMasked()==android.view.MotionEvent.ACTION_UP && mouseId>0 &&
                mouseId==e.getDeviceId()) Log.i("SMOKE","MOUSE_UP "+mouseId+" "+e.getButtonState());
        }
        return super.dispatchTouchEvent(e);
    }
    private void point(View v, String label) {
        v.post(() -> {
            int[] xy = new int[2];
            v.getLocationOnScreen(xy);
            Log.i("SMOKE",label+" "+(xy[0]+v.getWidth()/2)+" "+(xy[1]+v.getHeight()/2));
        });
    }
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setBackgroundColor(0xff123456);
        Button open = new Button(this);
        open.setText("Open");
        EditText name = new EditText(this);
        name.setSingleLine(true);
        name.setVisibility(View.GONE);
        name.setOnEditorActionListener((v,id,event) -> {
            if ("RaftProof".equals(v.getText().toString())) Log.i("SMOKE","ENTER_PASS");
            return true;
        });
        open.setOnClickListener(v -> {
            box.setBackgroundColor(0xffdeaa66);
            name.setVisibility(View.VISIBLE);
            point(name,"NAME");
        });
        box.addView(open);
        box.addView(name);
        setContentView(box);
        point(open,"OPEN");
    }
}
