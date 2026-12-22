set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "$ANDROID_SERIAL" == emulator-5554 ]]
test "$(adb shell getprop ro.kernel.qemu | tr -d '\r')" = 1
test "$(adb shell getprop ro.build.version.sdk | tr -d '\r')" = 30
export PYTHONPATH="$PWD/qa/native-touch"
work=$(mktemp -d "$RUNNER_TEMP/editor.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
tools="$ANDROID_HOME/build-tools/35.0.0"
platform="$ANDROID_HOME/platforms/android-30/android.jar"
cat > AndroidManifest.xml <<'EOF'
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="org.raftqa.editor">
  <uses-sdk android:minSdkVersion="26" android:targetSdkVersion="30"/>
  <application android:theme="@android:style/Theme.Material.Light.NoActionBar">
    <activity android:name=".Main" android:exported="true"/>
  </application>
</manifest>
EOF
cat > Main.java <<'EOF'
package org.raftqa.editor;
import android.app.*;
import android.widget.*;
import android.view.inputmethod.*;
public class Main extends Activity {
    public void onCreate(android.os.Bundle state){
        super.onCreate(state);
        final Dialog dialog=new Dialog(this);
        EditText input=new EditText(this);
        input.setSingleLine(true);
        input.setImeOptions(EditorInfo.IME_ACTION_DONE);
        input.setMinEms(12);
        input.setOnEditorActionListener(new TextView.OnEditorActionListener(){
            @Override public boolean onEditorAction(TextView v,int action,android.view.KeyEvent event){
                if(event!=null && event.getAction()!=android.view.KeyEvent.ACTION_DOWN)return true;
                if("RaftProof".equals(v.getText().toString())){
                    android.util.Log.i("EditorTest","EDITOR_COMMITTED");
                    dialog.dismiss();
                }
                return true;
            }
        });
        dialog.setContentView(input);
        dialog.show();
        input.requestFocus();
    }
}
EOF
javac -source 8 -target 8 -bootclasspath "$platform" -d . Main.java
"$tools/d8" --min-api 26 --lib "$platform" org/raftqa/editor/*.class
"$tools/aapt" package -f -M AndroidManifest.xml -I "$platform" -F raw.apk
"$tools/aapt" add raw.apk classes.dex
"$tools/zipalign" 4 raw.apk aligned.apk
keytool -genkeypair -keystore probe.p12 -storepass temporary -alias probe -keyalg RSA -validity 1 -dname CN=Probe
"$tools/apksigner" sign --ks probe.p12 --ks-pass pass:temporary --out editor.apk aligned.apk
echo NATIVE_EDITOR_APK_READY
adb install editor.apk
adb shell wm dismiss-keyguard
adb shell am start -W -n org.raftqa.editor/.Main >/dev/null
python3 -B - <<'PY'
import drive as d
d.PACKAGE='org.raftqa.editor'
pid=d.adb('shell','pidof',d.PACKAGE)
assert pid.isdecimal()
t=d.Trial()
def sample(seq,state,count):
    return d.Sample(seq,state,640,300,1280,720,count,count,0)
for seq,state,count in [(8,'OPEN',0),(15,'NAME',1)]:
    assert t.decide([sample(seq,state,count),sample(seq+1,state,count)],(1280,720))[0]=='swipe'
row=sample(19,'NAME',2)
for expected in [('text','RaftProof'),('keyevent','KEYCODE_ENTER')]:
    action=d.probe_editor(t,row,pid)
    assert action==expected
    d.adb('shell','input',*action)
assert t.finished and t.typed and t.edges==2 and t.phase=='CREATE'
assert t.native_editor(row,'RaftProof') is None
log=d.adb('logcat','-d','--pid='+pid,'-v','raw','EditorTest:I','*:S')
assert log.splitlines().count('EDITOR_COMMITTED')==1
print('NATIVE_DIALOG_PASS exact_name=true duplicate=false game_installed=false')
PY
