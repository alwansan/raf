package org.raft.qa.mouse;

import android.app.Activity;
import android.app.Instrumentation;
import android.app.UiAutomation;
import android.content.Intent;
import android.graphics.Rect;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.View;
import android.view.accessibility.AccessibilityNodeInfo;
import android.widget.TextView;

/** Isolated test APK, not part of the historical game or its process. */
public final class MouseProbe extends Instrumentation {
    private static final String FIXTURE="org.raft.qa.mouse";
    private static final String GAME="com.alwansan.raft.androidtest";
    private static final int HOLD_MS=2400;
    private Bundle args;
    private String stage="initialize";
    @Override public void onCreate(Bundle arguments) {
        super.onCreate(arguments);
        args=arguments;
        start();
    }
    public static final class FixtureActivity extends Activity {
        private View view;
        private int down,up,bad;
        private long downTime,elapsed;
        @Override public void onCreate(Bundle state) {
            super.onCreate(state);
            TextView v=new TextView(this);
            v.setText("Synthetic mouse event receiver");
            v.setClickable(true);
            view=v;
            setContentView(v);
        }
        @Override public boolean dispatchTouchEvent(MotionEvent e) {
            int a=e.getActionMasked();
            if (a==MotionEvent.ACTION_DOWN || a==MotionEvent.ACTION_UP) {
                boolean valid=e.isFromSource(InputDevice.SOURCE_MOUSE)
                    && e.getPointerCount()==1
                    && e.getToolType(0)==MotionEvent.TOOL_TYPE_MOUSE;
                if (a==MotionEvent.ACTION_DOWN) {
                    down++;
                    downTime=e.getDownTime();
                    valid &= e.getButtonState()==MotionEvent.BUTTON_PRIMARY;
                } else {
                    up++;
                    elapsed=e.getEventTime()-e.getDownTime();
                    valid &= e.getButtonState()==0 && e.getDownTime()==downTime;
                }
                if (!valid) bad++;
                return true;
            }
            return super.dispatchTouchEvent(e);
        }
    }

    private static boolean target(UiAutomation ui,String pkg,int x,int y) {
        AccessibilityNodeInfo root=ui.getRootInActiveWindow();
        if (root==null) return false;
        try {
            Rect bounds=new Rect();
            root.getBoundsInScreen(bounds);
            return pkg.contentEquals(root.getPackageName()) && bounds.contains(x,y);
        } finally { root.recycle(); }
    }

    private static boolean event(UiAutomation ui,int action,int buttons,
                                 long down,int x,int y) {
        MotionEvent.PointerProperties pp=new MotionEvent.PointerProperties();
        pp.id=0; pp.toolType=MotionEvent.TOOL_TYPE_MOUSE;
        MotionEvent.PointerCoords pc=new MotionEvent.PointerCoords();
        pc.x=x; pc.y=y; pc.pressure=buttons!=0 ? 1f:0f;
        MotionEvent e=MotionEvent.obtain(down,SystemClock.uptimeMillis(),action,1,
            new MotionEvent.PointerProperties[]{pp},new MotionEvent.PointerCoords[]{pc},
            0,buttons,1f,1f,0,0,InputDevice.SOURCE_MOUSE,0);
        try { return ui.injectInputEvent(e,true); }
        finally { e.recycle(); }
    }

    private void click(UiAutomation ui,String pkg,int x,int y) {
        stage="target_focus";
        if (!target(ui,pkg,x,y)) throw new IllegalStateException();
        long down=SystemClock.uptimeMillis();
        stage="mouse_down";
        if (!event(ui,MotionEvent.ACTION_DOWN,MotionEvent.BUTTON_PRIMARY,down,x,y))
            throw new IllegalStateException();
        boolean released=false;
        try {
            SystemClock.sleep(HOLD_MS);
            stage="mouse_up";
            if (!target(ui,pkg,x,y)) throw new IllegalStateException();
            released=event(ui,MotionEvent.ACTION_UP,0,down,x,y);
            if (!released) throw new IllegalStateException();
        } finally {
            // Cancel a failed gesture; never retry a click.
            if (!released) event(ui,MotionEvent.ACTION_CANCEL,0,down,x,y);
        }
    }

    @Override public void onStart() {
        Bundle result=new Bundle();
        FixtureActivity fixture=null;
        UiAutomation ui=null;
        boolean ok=false;
        try {
            ui=getUiAutomation(UiAutomation.FLAG_DONT_SUPPRESS_ACCESSIBILITY_SERVICES);
            if (ui==null) throw new IllegalStateException();
            String mode=args.getString("mode","");
            if ("fixture".equals(mode)) {
                stage="fixture_activity";
                Intent i=new Intent(getTargetContext(),FixtureActivity.class);
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                fixture=(FixtureActivity)startActivitySync(i);
                final FixtureActivity f=fixture;
                int[] point={-1,-1};
                for (int attempt=0;attempt<30;attempt++) {
                    runOnMainSync(()->{
                        if (f.hasWindowFocus() && f.view.getWidth()>0 && f.view.getHeight()>0) {
                            int[] pos=new int[2]; f.view.getLocationOnScreen(pos);
                            point[0]=pos[0]+f.view.getWidth()/2;
                            point[1]=pos[1]+f.view.getHeight()/2;
                        }
                    });
                    if (point[0]>=0 && target(ui,FIXTURE,point[0],point[1])) break;
                    SystemClock.sleep(300);
                }
                click(ui,FIXTURE,point[0],point[1]);
                waitForIdleSync();
                stage="fixture_receiver";
                final long[] counts=new long[4];
                runOnMainSync(()->{counts[0]=f.down;counts[1]=f.up;counts[2]=f.bad;counts[3]=f.elapsed;});
                result.putString("QA_MOUSE_RECEIVER","down="+counts[0]+" up="+counts[1]+" invalid="+counts[2]+" duration_ms="+counts[3]);
                if (counts[0]!=1 || counts[1]!=1 || counts[2]!=0 || counts[3]<HOLD_MS-100)
                    throw new IllegalStateException();
                result.putString("QA_MOUSE_FIXTURE","pass");
            } else if ("game".equals(mode)) {
                stage="arguments";
                int x=Integer.parseInt(args.getString("x","-1"));
                int y=Integer.parseInt(args.getString("y","-1"));
                if (x<0 || y<0 || x>=1920 || y>=1080) throw new IllegalArgumentException();
                // Only the verified foreground game, and only one requested point.
                click(ui,GAME,x,y);
                result.putString("QA_MOUSE_GAME_INJECTION","pass");
            } else throw new IllegalArgumentException();
            ok=true;
        } catch (Exception ex) {
            result.putString("QA_MOUSE_FAILURE",stage+":"+ex.getClass().getSimpleName());
        } finally {
            if (fixture!=null) {
                final FixtureActivity f=fixture;
                runOnMainSync(f::finish);
            }
            // Instrumentation.finish releases the UiAutomation connection.
            finish(ok?Activity.RESULT_OK:Activity.RESULT_CANCELED,result);
        }
    }
}
