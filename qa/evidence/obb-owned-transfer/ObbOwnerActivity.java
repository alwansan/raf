package org.raft.qa.transport;

import android.app.Activity;
import android.os.Bundle;
import android.os.Environment;
import android.os.StatFs;
import android.os.SystemClock;
import android.util.Log;
import android.widget.TextView;
import java.io.*;
import java.net.*;
import java.security.MessageDigest;

/** Disposable, fixed authored-data receiver. No arbitrary URLs or paths. */
public final class ObbOwnerActivity extends Activity {
    private static final long SIZE=2328136268L;
    private static final String HASH="0fcde8eade9de4ce291e7b40951f3b79724fa5fe3b9413b49c34118776f9b150";
    private static final String TAG="QAObbOwner";
    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        TextView v=new TextView(this);v.setText("Authored QA OBB transfer");setContentView(v);
        final String run=getIntent().getStringExtra("qa_run");
        if(run==null||!run.matches("[0-9]+-[0-9]+"))return;
        new Thread(()->transfer(run),"qa-obb-transfer").start();
    }
    static void need(boolean ok)throws IOException {if(!ok)throw new IOException("gate");}
    static String hex(byte[] bytes) {
        StringBuilder b=new StringBuilder();
        for(byte v:bytes){b.append(Character.forDigit((v>>>4)&15,16));b.append(Character.forDigit(v&15,16));}
        return b.toString();
    }
    static String readHash(File f,long deadline)throws Exception {
        MessageDigest d=MessageDigest.getInstance("SHA-256");
        long count=0;byte[] buf=new byte[1048576];
        try(InputStream in=new FileInputStream(f)){
            int n;while((n=in.read(buf))!=-1){need(SystemClock.elapsedRealtime()<deadline);count+=n;need(count<=SIZE);d.update(buf,0,n);}
        }
        need(count==SIZE&&f.length()==SIZE);
        return hex(d.digest());
    }
    void transfer(String run){
        String stage="directory";File part=null,finalFile=null;boolean ownedFinal=false,pass=false;
        HttpURLConnection connection=null;
        long deadline=SystemClock.elapsedRealtime()+360000;
        try {
            need("org.raft.qa.transport".equals(getPackageName()));
            File dir=getObbDir();
            need(dir!=null&&Environment.MEDIA_MOUNTED.equals(Environment.getExternalStorageState(dir)));
            File expected=new File(Environment.getExternalStorageDirectory(),"Android/obb/org.raft.qa.transport").getCanonicalFile();
            need(dir.getCanonicalFile().equals(expected)&&(dir.isDirectory()||dir.mkdirs()));
            stage="capacity";need(new StatFs(dir.getAbsolutePath()).getAvailableBytes()>=2662400000L);
            stage="fresh";part=new File(dir,"qa-payload.part");finalFile=new File(dir,"main.1.org.raft.qa.transport.obb");
            need(!finalFile.exists()&&part.createNewFile());
            stage="connect";
            connection=(HttpURLConnection)new URL("http://127.0.0.1:38301/fixture/"+run).openConnection(Proxy.NO_PROXY);
            connection.setInstanceFollowRedirects(false);connection.setConnectTimeout(10000);connection.setReadTimeout(15000);
            connection.setRequestProperty("Accept-Encoding","identity");
            need(connection.getResponseCode()==200&&connection.getContentLengthLong()==SIZE);
            stage="stream";
            long count=0;MessageDigest hash=MessageDigest.getInstance("SHA-256");byte[] buf=new byte[1048576];
            try(InputStream in=connection.getInputStream();FileOutputStream out=new FileOutputStream(part)){
                int n;while((n=in.read(buf))!=-1){need(SystemClock.elapsedRealtime()<deadline);count+=n;need(count<=SIZE);hash.update(buf,0,n);out.write(buf,0,n);}
                need(count==SIZE&&hex(hash.digest()).equals(HASH));out.getFD().sync();
            }
            stage="persist";need(part.length()==SIZE&&!finalFile.exists()&&part.renameTo(finalFile));ownedFinal=true;
            stage="readback";need(readHash(finalFile,deadline).equals(HASH));
            pass=true;
            Log.i(TAG,"QA_OBB_TRANSFER run="+run+" status=PASS bytes="+SIZE+" stream_hash=true persisted_hash=true");
        }catch(Exception e){Log.i(TAG,"QA_OBB_TRANSFER run="+run+" status=FAIL stage="+stage);}
        finally{
            if(connection!=null)connection.disconnect();
            if(part!=null&&part.exists())part.delete();
            if(ownedFinal&&finalFile!=null&&!pass)finalFile.delete();
        }
    }
}
