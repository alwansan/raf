package org.raftqa.pad;
import android.app.Activity;
import android.os.Bundle;
import android.util.Log;
import android.view.*;
import android.widget.*;

public class Probe extends Activity {
    private Button target;
    private int id=-1, edges=0, clicks=0, centerEdges=0;
    private long buttonDownTime, centerDownTime, previousTime;
    private static final int[] KEYS={KeyEvent.KEYCODE_DPAD_DOWN,KeyEvent.KEYCODE_DPAD_DOWN,
        KeyEvent.KEYCODE_BUTTON_A,KeyEvent.KEYCODE_DPAD_CENTER,KeyEvent.KEYCODE_BUTTON_A,KeyEvent.KEYCODE_DPAD_CENTER};
    private static final int[] ACTIONS={KeyEvent.ACTION_DOWN,KeyEvent.ACTION_UP,
        KeyEvent.ACTION_DOWN,KeyEvent.ACTION_DOWN,KeyEvent.ACTION_UP,KeyEvent.ACTION_UP};
    private boolean invalid;
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout box=new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        Button first=new Button(this);
        first.setText("First");
        first.setFocusableInTouchMode(true);
        target=new Button(this);
        target.setText("Second");
        box.addView(first);
        box.addView(target);
        first.setOnClickListener(v -> invalid=true);
        target.setOnClickListener(v -> {
            clicks++;
            Log.i("PADQA","CLICK count="+clicks+" focused="+target.hasFocus()+" edges="+edges+" centerEdges="+centerEdges+" invalid="+invalid);
        });
        setContentView(box);
        first.requestFocus();
        Log.i("PADQA","READY");
    }
    public boolean dispatchKeyEvent(KeyEvent e) {
        InputDevice d=e.getDevice();
        if(d==null || !"Raft QA Controller".equals(d.getName())) return super.dispatchKeyEvent(e);
        if(id<0) id=d.getId();
        // The API 30 image reports two unflagged key pairs. Check each pair
        // against its own downTime, not the other key's dispatch metadata.
        boolean fallback=(e.getFlags() & KeyEvent.FLAG_FALLBACK)!=0;
        if(edges==2) buttonDownTime=e.getDownTime();
        if(edges==3) centerDownTime=e.getDownTime();
        if(e.getKeyCode()==KeyEvent.KEYCODE_DPAD_CENTER) centerEdges++;
        invalid |= id<=0 || id!=d.getId() || !d.supportsSource(InputDevice.SOURCE_GAMEPAD)
            || !d.supportsSource(InputDevice.SOURCE_JOYSTICK) || e.getRepeatCount()!=0
            || edges>=KEYS.length || e.getKeyCode()!=KEYS[edges] || e.getAction()!=ACTIONS[edges]
            || fallback || e.getEventTime()<previousTime
            || (edges==4 && e.getDownTime()!=buttonDownTime)
            || (edges==5 && e.getDownTime()!=centerDownTime)
            || ((edges==3 || edges==5) && e.getEventTime()-previousTime>500);
        previousTime=e.getEventTime();
        edges++;
        Log.i("PADQA","EDGE "+edges+" code="+e.getKeyCode()+" action="+e.getAction()+" fallback="+fallback+" invalid="+invalid);
        return super.dispatchKeyEvent(e);
    }
}
