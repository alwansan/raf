package org.raft.qa.armfixture;
import android.app.Activity;
import android.os.Bundle;
import android.util.Log;
import android.widget.TextView;

public final class ArmProbe extends Activity {
    private static native int transform(int value);
    private static native int runVulkan();
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        System.loadLibrary("raftarmprobe");
        if (transform(0x12345678)!=17 || transform(0x12345679)!=18)
            throw new IllegalStateException("ARM64 JNI control");
        TextView v=new TextView(this);
        v.setText("Synthetic Vulkan compute");
        setContentView(v);
        new Thread(()->{
            int rc=runVulkan();
            Log.i("RaftQaArmCompute",rc==0?"ARM64_COMPUTE_JNI_PASS":"ARM64_COMPUTE_FAIL rc="+rc);
        },"synthetic-compute").start();
    }
}
