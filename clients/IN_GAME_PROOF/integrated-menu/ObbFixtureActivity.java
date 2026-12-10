// Authored source-free Android fixture, not original Raft code or a release.
package com.alwansan.raft.androidtest;

import android.app.Activity;
import android.os.Bundle;
import android.util.Log;
import java.io.File;
import java.io.FileInputStream;
import java.security.MessageDigest;

public final class ObbFixtureActivity extends Activity {
    private static final String TAG = "RaftObbFixture";
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        final String run = getIntent().getStringExtra("run");
        final String arm = getIntent().getStringExtra("arm");
        final String expected = getIntent().getStringExtra("sha");
        final long size = getIntent().getLongExtra("bytes", -1L);
        if (run == null || !run.matches("[0-9]+-[0-9]+")
                || arm == null || !arm.matches("SMALL|LARGE")
                || expected == null || !expected.matches("[0-9a-f]{64}")
                || size != (arm.equals("SMALL") ? 65536L : 2328107340L)) {
            Log.e(TAG, "RAFT_OBB_FIXTURE_BAD_ARGUMENTS");
            return;
        }
        new Thread(() -> {
            String stage = "identity";
            try {
                if (!getPackageName().equals("com.alwansan.raft.androidtest")
                        || getPackageManager().getPackageInfo(getPackageName(), 0).versionCode != 77)
                    throw new IllegalStateException();
                if (android.os.Process.myUid() < 10000) throw new IllegalStateException();
                stage = "directory";
                File dir = getObbDir();
                if (dir == null || !dir.getAbsolutePath().endsWith("/Android/obb/" + getPackageName()))
                    throw new IllegalStateException();
                stage = "size";
                File f = new File(dir, "main.77." + getPackageName() + ".obb");
                if (!f.isFile() || f.length() != size) throw new IllegalStateException();
                stage = "read";
                MessageDigest md = MessageDigest.getInstance("SHA-256");
                long total = 0;
                try (FileInputStream in = new FileInputStream(f)) {
                    byte[] buf = new byte[1024 * 1024];
                    int n;
                    while ((n = in.read(buf)) != -1) {
                        total += n;
                        if (total > size) throw new IllegalStateException();
                        md.update(buf, 0, n);
                    }
                }
                stage = "digest";
                StringBuilder hex = new StringBuilder();
                for (byte b : md.digest()) hex.append(String.format(java.util.Locale.ROOT, "%02x", b & 255));
                if (total != size || !hex.toString().equals(expected)) throw new IllegalStateException();
                Log.i(TAG, "RAFT_OBB_FIXTURE_PASS run=" + run + " arm=" + arm
                        + " bytes=" + total + " exact_sha=true app_uid=true getObbDir=true");
            } catch (Exception e) {
                Log.e(TAG, "RAFT_OBB_FIXTURE_FAIL run=" + run + " arm=" + arm + " stage=" + stage);
            }
        }, "obb-fixture-reader").start();
    }
}
