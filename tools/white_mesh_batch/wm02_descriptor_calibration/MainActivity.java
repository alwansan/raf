package org.raft.qa.wm02descriptor;

import android.app.Activity;
import android.os.Bundle;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;

public final class MainActivity extends Activity {
    private static native int runNative(String path, boolean observed);
    private void copyAsset(String name) throws Exception {
        File target = new File(getFilesDir(), name);
        if (target.exists()) throw new IllegalStateException("asset_exists");
        try (InputStream in = getAssets().open(name); FileOutputStream out = new FileOutputStream(target)) {
            byte[] buf = new byte[4096]; int n, total = 0;
            while ((n = in.read(buf)) != -1) {
                total += n;
                if (total > 262144) throw new IllegalStateException("asset_extent");
                out.write(buf, 0, n);
            }
            if (total < 20 || total % 4 != 0) throw new IllegalStateException("asset_extent");
        }
    }
    private void stage(String name) {
        try (FileOutputStream f = new FileOutputStream(new File(getFilesDir(), "java-stage"))) {
            f.write((name + "\n").getBytes(StandardCharsets.US_ASCII));
        } catch (Throwable ignored) { }
    }
    private void terminal(int rc) throws Exception {
        File pending = new File(getFilesDir(), "terminal.tmp");
        File done = new File(getFilesDir(), "terminal");
        try (FileOutputStream f = new FileOutputStream(pending)) {
            f.write((rc == 0 ? "PASS\n" : "FAIL\n").getBytes(StandardCharsets.US_ASCII));
        }
        if (!pending.renameTo(done)) throw new IllegalStateException("terminal_rename");
    }
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        final boolean observed = getIntent().getBooleanExtra("observed", false);
        new Thread(() -> {
            int rc = 2;
            String current = "load_library";
            try {
                stage(current);
                System.loadLibrary("wm02_calibration");
                current = "copy_vertex"; stage(current);
                copyAsset("read.vert.spv");
                current = "copy_fragment"; stage(current);
                copyAsset("read.frag.spv");
                current = "canonical_directory"; stage(current);
                String path = getFilesDir().getCanonicalPath();
                current = "native_call"; stage(current);
                rc = runNative(path, observed);
                stage(rc == 0 ? "native_pass" : "native_return_failure");
            } catch (Throwable ex) {
                stage(current + (ex instanceof UnsatisfiedLinkError ? "_link_error" : "_exception"));
                rc = 2;
            }
            try { terminal(rc); } catch (Throwable ignored) { }
            runOnUiThread(this::finish);
        }, "wm02-authored-raster").start();
    }
}
