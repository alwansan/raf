package org.raft.qa.transport;

import android.app.Activity;
import android.os.Bundle;
import android.os.Environment;
import android.os.StatFs;
import android.util.Log;
import android.widget.TextView;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;

/** Authored app-owned storage witness, with no added storage permissions. */
public final class ObbOwnerActivity extends Activity {
    private static final String TAG = "QAObbOwner";
    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        TextView view = new TextView(this);
        view.setText("Authored QA storage fixture");
        setContentView(view);
        final String run = getIntent().getStringExtra("qa_run");
        if (run == null || !run.matches("[0-9]+-[0-9]+")) return;
        new Thread(() -> inspect(run), "qa-obb-owner").start();
    }
    private static void need(boolean ok) throws Exception {
        if (!ok) throw new Exception("gate");
    }
    private void inspect(String run) {
        String stage = "directory";
        try {
            need("org.raft.qa.transport".equals(getPackageName()));
            File dir = getObbDir();
            need(dir != null);
            File expected = new File(Environment.getExternalStorageDirectory(),
                    "Android/obb/org.raft.qa.transport").getCanonicalFile();
            need(dir.getCanonicalFile().equals(expected));
            need(Environment.MEDIA_MOUNTED.equals(Environment.getExternalStorageState(dir)));
            need(dir.isDirectory() || dir.mkdirs());
            stage = "capacity";
            long bytes = new StatFs(dir.getAbsolutePath()).getAvailableBytes();
            need(bytes >= 8192);
            stage = "fresh";
            File witness = new File(dir, "qa-owner-witness.bin");
            need(witness.createNewFile());
            stage = "write";
            byte[] data = new byte[4096];
            for (int i = 0; i < data.length; ++i) data[i] = (byte)(i * 37 + 13);
            try (FileOutputStream f = new FileOutputStream(witness)) {
                f.write(data);
                f.getFD().sync();
            }
            stage = "read";
            need(witness.length() == data.length);
            try (FileInputStream f = new FileInputStream(witness)) {
                for (byte b : data) need(f.read() == (b & 255));
                need(f.read() == -1);
            }
            Log.i(TAG, "QA_OBB_OWNER run=" + run + " status=PASS bytes=4096 available_bytes=" + bytes);
        } catch (Exception e) {
            Log.i(TAG, "QA_OBB_OWNER run=" + run + " status=FAIL stage=" + stage);
        }
    }
}
