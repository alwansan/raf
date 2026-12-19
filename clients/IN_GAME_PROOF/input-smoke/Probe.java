package org.raftqa.pad;
import android.app.Activity;
import android.os.Bundle;
import android.util.Log;
import android.view.View;
import android.widget.*;

public class Probe extends Activity {
    private int mouseId=-1;
    @Override public boolean dispatchTouchEvent(android.view.MotionEvent e) {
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
