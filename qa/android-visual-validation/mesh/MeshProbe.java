package org.raft.qa.mesh;

import android.app.Activity;
import android.graphics.PixelFormat;
import android.opengl.GLES20;
import android.opengl.GLSurfaceView;
import android.os.Build;
import android.os.Bundle;
import android.util.Log;
import android.view.MotionEvent;
import android.view.View;
import javax.microedition.khronos.egl.EGLConfig;
import javax.microedition.khronos.opengles.GL10;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.security.MessageDigest;

/** Independently authored fixture: no original game inputs or material. */
public final class MeshProbe extends Activity implements GLSurfaceView.Renderer {
    private static final String TAG="RaftMeshQA";
    private static final int[][] OBJECT={{192,64,32,255},{32,160,64,255},{48,96,224,255},{224,192,48,255}};
    private static final int[][] GROUND={{48,96,64,255},{112,144,80,255},{144,112,64,255},{64,80,112,255}};
    private static final int[][] WHITE={{255,255,255,255}};
    private final int[] buffers=new int[2], textures=new int[3];
    private int program,sampler,tint,w,h,stage;
    private GLSurfaceView surface;
    private final ByteBuffer pixel=ByteBuffer.allocateDirect(4).order(ByteOrder.nativeOrder());

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_FULLSCREEN|View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
            |View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY|View.SYSTEM_UI_FLAG_LAYOUT_STABLE
            |View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN|View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        surface=new GLSurfaceView(this);
        surface.setEGLContextClientVersion(2);
        surface.setEGLConfigChooser(8,8,8,8,0,0);
        surface.getHolder().setFormat(PixelFormat.RGBA_8888);
        surface.setRenderer(this);
        surface.setRenderMode(GLSurfaceView.RENDERMODE_WHEN_DIRTY);
        surface.setOnTouchListener((v,event)->{
            if(event.getAction()==MotionEvent.ACTION_UP) {
                v.performClick();
                surface.queueEvent(()->{
                    if(stage<2){stage++;Log.i(TAG,"TOUCH stage="+stage);}
                });
                surface.requestRender();
            }
            return true;
        });
        setContentView(surface);
        Log.i(TAG,"PROCESS pid="+android.os.Process.myPid()+" os.arch="+System.getProperty("os.arch")
            +" is64Bit="+android.os.Process.is64Bit()+" supportedAbis="+String.join(",",Build.SUPPORTED_ABIS)
            +" packageNativeCode=none DEX_ONLY");
    }
    @Override protected void onPause(){super.onPause();surface.onPause();}
    @Override protected void onResume(){super.onResume();surface.onResume();}

    private ByteBuffer buffer(int size){return ByteBuffer.allocateDirect(size).order(ByteOrder.LITTLE_ENDIAN);}
    private String sha(ByteBuffer b){
        try{
            MessageDigest md=MessageDigest.getInstance("SHA-256");
            ByteBuffer copy=b.duplicate();copy.position(0);
            md.update(copy);
            StringBuilder s=new StringBuilder();
            for(byte v:md.digest())s.append(String.format(java.util.Locale.ROOT,"%02x",v&255));
            return s.toString();
        }catch(Exception e){throw new IllegalStateException(e);}
    }
    private ByteBuffer textureBytes(int[][] data){
        ByteBuffer b=buffer(data.length*4);
        for(int[] p:data)for(int v:p)b.put((byte)v);
        b.flip();return b;
    }
    private void upload(int slot,int size,ByteBuffer data){
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D,textures[slot]);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_MIN_FILTER,GLES20.GL_NEAREST);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_MAG_FILTER,GLES20.GL_NEAREST);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_WRAP_S,GLES20.GL_REPEAT);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_WRAP_T,GLES20.GL_REPEAT);
        data.position(0);
        GLES20.glTexImage2D(GLES20.GL_TEXTURE_2D,0,GLES20.GL_RGBA,size,size,0,
            GLES20.GL_RGBA,GLES20.GL_UNSIGNED_BYTE,data);
    }
    private void vertex(ByteBuffer b,float x,float y,float u,float v){
        b.putFloat(x).putFloat(y).putFloat(u).putFloat(v);
    }
    private int shader(int type,String code){
        int s=GLES20.glCreateShader(type);
        GLES20.glShaderSource(s,code);GLES20.glCompileShader(s);
        int[] ok=new int[1];GLES20.glGetShaderiv(s,GLES20.GL_COMPILE_STATUS,ok,0);
        if(ok[0]==0)throw new IllegalStateException(GLES20.glGetShaderInfoLog(s));
        return s;
    }
    @Override public void onSurfaceCreated(GL10 ignored,EGLConfig config){
        int vs=shader(GLES20.GL_VERTEX_SHADER,
            "attribute vec2 position; attribute vec2 texcoord; varying vec2 uv;"
            +"void main(){gl_Position=vec4(position,0.,1.);uv=texcoord;}");
        int fs=shader(GLES20.GL_FRAGMENT_SHADER,
            "precision highp float; varying vec2 uv; uniform sampler2D materialTex; uniform vec4 materialTint;"
            +"void main(){gl_FragColor=texture2D(materialTex,uv)*materialTint;}");
        program=GLES20.glCreateProgram();
        GLES20.glAttachShader(program,vs);GLES20.glAttachShader(program,fs);
        GLES20.glBindAttribLocation(program,0,"position");
        GLES20.glBindAttribLocation(program,1,"texcoord");
        GLES20.glLinkProgram(program);
        int[] ok=new int[1];GLES20.glGetProgramiv(program,GLES20.GL_LINK_STATUS,ok,0);
        if(ok[0]==0)throw new IllegalStateException(GLES20.glGetProgramInfoLog(program));
        GLES20.glDeleteShader(vs);GLES20.glDeleteShader(fs);
        sampler=GLES20.glGetUniformLocation(program,"materialTex");
        tint=GLES20.glGetUniformLocation(program,"materialTint");
        if(sampler<0||tint<0)throw new IllegalStateException("material uniforms missing");

        // Eight independent indexed panels, exact binary-fraction positions and UVs.
        // 4 vertices per panel; float32 XY/UV interleaved; 6 uint16 indices per panel.
        ByteBuffer verts=buffer(8*4*16),indices=buffer(8*6*2);
        int[] local={0,2,1,1,2,3};
        for(int i=0;i<8;i++){
            float l=-1+(i%2),r=l+1,t=1-(i/2)*.5f,b=t-.5f;
            float u0=i==2?1:0,u1=i==2?0:i==6?2:1;
            float v0=i==3?1:0,v1=i==3?0:i==6?2:1;
            vertex(verts,l,t,u0,v0);vertex(verts,r,t,u1,v0);
            vertex(verts,l,b,u0,v1);vertex(verts,r,b,u1,v1);
            for(int n:local)indices.putShort((short)(i*4+n));
        }
        verts.flip();indices.flip();
        ByteBuffer obj=textureBytes(OBJECT),ground=textureBytes(GROUND),white=textureBytes(WHITE);
        Log.i(TAG,"ASSETS vertex="+sha(verts)+" index="+sha(indices)
            +" object="+sha(obj)+" ground="+sha(ground)+" white="+sha(white));
        GLES20.glGenBuffers(2,buffers,0);
        GLES20.glBindBuffer(GLES20.GL_ARRAY_BUFFER,buffers[0]);
        GLES20.glBufferData(GLES20.GL_ARRAY_BUFFER,verts.remaining(),verts,GLES20.GL_STATIC_DRAW);
        GLES20.glBindBuffer(GLES20.GL_ELEMENT_ARRAY_BUFFER,buffers[1]);
        GLES20.glBufferData(GLES20.GL_ELEMENT_ARRAY_BUFFER,indices.remaining(),indices,GLES20.GL_STATIC_DRAW);
        GLES20.glGenTextures(3,textures,0);
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
        GLES20.glPixelStorei(GLES20.GL_UNPACK_ALIGNMENT,1);
        upload(0,1,white);upload(1,2,obj);upload(2,2,ground);
        GLES20.glDisable(GLES20.GL_DITHER);
        GLES20.glDisable(GLES20.GL_BLEND);
        GLES20.glDisable(GLES20.GL_CULL_FACE);
        GLES20.glDisable(GLES20.GL_DEPTH_TEST);
        Log.i(TAG,"BACKEND GLES_DRAW GL_RENDERER="+GLES20.glGetString(GLES20.GL_RENDERER)
            +" GL_VERSION="+GLES20.glGetString(GLES20.GL_VERSION)
            +" GL_VENDOR="+GLES20.glGetString(GLES20.GL_VENDOR));
        Log.i(TAG,"MESH_LAYOUT vertices=32 indices=48 stride=16 pos_offset=0 uv_offset=8 type=float32x2,uint16");
        int error=GLES20.glGetError();
        if(error!=GLES20.GL_NO_ERROR)throw new IllegalStateException("GLES setup error "+error);
    }
    @Override public void onSurfaceChanged(GL10 ignored,int width,int height){
        w=width;h=height;GLES20.glViewport(0,0,w,h);
    }
    @Override public void onDrawFrame(GL10 ignored){
        if(w<=0||h<=0)throw new IllegalStateException("empty viewport");
        GLES20.glClearColor(1,0,1,1);GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT);
        GLES20.glUseProgram(program);
        GLES20.glBindBuffer(GLES20.GL_ARRAY_BUFFER,buffers[0]);
        GLES20.glBindBuffer(GLES20.GL_ELEMENT_ARRAY_BUFFER,buffers[1]);
        GLES20.glEnableVertexAttribArray(0);GLES20.glEnableVertexAttribArray(1);
        GLES20.glVertexAttribPointer(0,2,GLES20.GL_FLOAT,false,16,0);
        GLES20.glVertexAttribPointer(1,2,GLES20.GL_FLOAT,false,16,8);
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0);GLES20.glUniform1i(sampler,0);
        for(int i=0;i<8;i++){
            int tex=i==0?(stage==1?1:0):i==5?0:i>=6?2:1;
            GLES20.glBindTexture(GLES20.GL_TEXTURE_2D,textures[tex]);
            if(i==4)GLES20.glUniform4f(tint,.5f,1,.25f,1);
            else if(i==5)GLES20.glUniform4f(tint,.25f,.5f,.75f,1);
            else GLES20.glUniform4f(tint,1,1,1,1);
            GLES20.glDrawElements(GLES20.GL_TRIANGLES,6,GLES20.GL_UNSIGNED_SHORT,i*12);
        }
        GLES20.glFinish();
        StringBuilder values=new StringBuilder();
        for(int i=0;i<8;i++)for(int y=0;y<4;y++)for(int x=0;x<4;x++){
            float nx=((i%2)+(x+.5f)/4)/2,ny=((i/2)+(y+.5f)/4)/4;
            pixel.clear();
            GLES20.glReadPixels((int)(nx*w),h-1-(int)(ny*h),1,1,
                GLES20.GL_RGBA,GLES20.GL_UNSIGNED_BYTE,pixel);
            if(values.length()>0)values.append(';');
            values.append(pixel.get(0)&255).append(',').append(pixel.get(1)&255)
                .append(',').append(pixel.get(2)&255).append(',').append(pixel.get(3)&255);
        }
        int error=GLES20.glGetError();
        if(error!=GLES20.GL_NO_ERROR)throw new IllegalStateException("GLES draw/read error "+error);
        Log.i(TAG,"BIND stage="+stage+" target="+(stage==1?"object":"white")+" other_panels=invariant");
        Log.i(TAG,"FRAME stage="+stage+" width="+w+" height="+h+" rgba="+values);
    }
}
