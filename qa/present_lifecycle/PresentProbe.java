package org.raft.qa.present;
import android.app.Activity;
import android.os.Bundle;
import android.util.Log;
import android.view.MotionEvent;
import android.view.Surface;
import android.view.SurfaceHolder;
import android.view.SurfaceView;
import android.view.WindowManager;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

public final class PresentProbe extends Activity implements SurfaceHolder.Callback {
    static { System.loadLibrary("raftpresent"); }
    private static native int nativeCreate(Surface surface);
    private static native int nativeFrame(int frame);
    private static native void nativeRelease();
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private boolean active=false;
    private volatile boolean ready=false;
    private int generation=0, next=1;
    private static void log(String marker){Log.i("RaftQaPresent",marker);}
    private static void fail(String marker){Log.e("RaftQaPresent","VWL_FAIL "+marker);}
    private void draw(int gen,int frame){
        int rc=nativeFrame(frame);
        if(rc!=0){fail("draw gen="+gen+" frame="+frame+" rc="+rc);return;}
        ready=true;
        log("VWL_READY gen="+gen+" frame="+frame);
    }
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        log("VWL_ACTIVITY instance="+System.identityHashCode(this));
        SurfaceView view=new SurfaceView(this);
        view.getHolder().addCallback(this);
        view.setOnTouchListener((v,event)->{
            if(event.getActionMasked()==MotionEvent.ACTION_UP&&active&&ready&&next<=2){
                final int gen=generation,frame=next++;
                ready=false;
                log("VWL_TOUCH gen="+gen+" frame="+frame);
                worker.execute(()->draw(gen,frame));
            }
            return true;
        });
        setContentView(view);
    }
    @Override protected void onStop(){
        super.onStop();
        log("VWL_STOP gen="+generation);
    }
    @Override public void surfaceCreated(SurfaceHolder holder){}
    @Override public void surfaceChanged(SurfaceHolder holder,int format,int width,int height){
        if(active||width<64||height<64)return;
        if(generation>=2){fail("unexpected surface generation");return;}
        active=true;ready=false;next=1;
        final int gen=++generation;
        final Surface surface=holder.getSurface();
        log("VWL_CREATE gen="+gen+" width="+width+" height="+height);
        worker.execute(()->{
            int rc=nativeCreate(surface);
            if(rc!=0){fail("create gen="+gen+" rc="+rc);return;}
            draw(gen,0);
        });
    }
    @Override public void surfaceDestroyed(SurfaceHolder holder){
        if(!active)return;
        final int gen=generation;
        active=false;ready=false;
        log("VWL_DESTROY gen="+gen);
        try{
            // The Surface must not be used by a renderer after this callback returns.
            // Serialize release behind any submitted draw, then await completion.
            worker.submit(PresentProbe::nativeRelease).get(8,TimeUnit.SECONDS);
            ready=false;
            log("VWL_RELEASE_COMPLETE gen="+gen);
        }catch(Exception ex){
            fail("release gen="+gen+" type="+ex.getClass().getSimpleName());
            throw new IllegalStateException("Vulkan surface release incomplete",ex);
        }
    }
    @Override protected void onDestroy(){
        super.onDestroy();
        log("VWL_ACTIVITY_DESTROYED gen="+generation);
        worker.shutdown();
    }
}
