package org.raft.qa.present;
import android.app.Activity;
import android.os.Bundle;
import android.util.Log;
import android.view.MotionEvent;
import android.view.Surface;
import android.view.SurfaceHolder;
import android.view.SurfaceView;
import android.view.View;
import android.view.WindowManager;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class PresentProbe extends Activity implements SurfaceHolder.Callback {
    static { System.loadLibrary("raftpresent"); }
    private static native int nativeCreate(Surface surface);
    private static native int nativeFrame(int frame);
    private static native void nativeRelease();
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private boolean started=false, destroyed=false;
    private volatile boolean ready=false;
    private int next=1;
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON|WindowManager.LayoutParams.FLAG_FULLSCREEN);
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY|View.SYSTEM_UI_FLAG_FULLSCREEN|
             View.SYSTEM_UI_FLAG_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN|View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_LAYOUT_STABLE);
        SurfaceView view=new SurfaceView(this);
        view.getHolder().addCallback(this);
        view.setOnTouchListener((v,event)->{
            if(event.getActionMasked()==MotionEvent.ACTION_UP&&ready&&!destroyed&&next<=2){
                final int frame=next++;
                ready=false;
                Log.i("RaftQaPresent","VWP_TOUCH frame="+frame);
                worker.execute(()->{int rc=nativeFrame(frame);if(rc==0)ready=true;else Log.e("RaftQaPresent","VWP_JNI_FAIL frame="+frame+" rc="+rc);});
            }
            return true;
        });
        setContentView(view);
    }
    @Override public void surfaceCreated(SurfaceHolder holder){}
    @Override public void surfaceChanged(SurfaceHolder holder,int format,int width,int height){
        if(started||destroyed||width<64||height<64)return;
        started=true;
        final Surface surface=holder.getSurface();
        worker.execute(()->{
            int rc=nativeCreate(surface);
            if(rc==0)rc=nativeFrame(0);
            if(rc==0)ready=true;
            else Log.e("RaftQaPresent","VWP_JNI_FAIL frame=0 rc="+rc);
        });
    }
    @Override public void surfaceDestroyed(SurfaceHolder holder){
        destroyed=true;ready=false;
        if(started)worker.execute(PresentProbe::nativeRelease);
    }
    @Override protected void onDestroy(){super.onDestroy();worker.shutdown();}
}
