package org.raft.qa.water;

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
import java.nio.FloatBuffer;

/** Authored diagnostic only: no game shader, texture, or data. */
public final class WaterProbe extends Activity implements GLSurfaceView.Renderer {
    private static final String TAG = "RaftWaterQA";
    private static final float[] XS = {.125f,.375f,.625f,.875f};
    private static final float[] YS = {.0625f,.1875f,.3125f,.4375f,.5625f,.6875f,.8125f,.9375f};
    private GLSurfaceView surface;
    private int program, pass, sampler, width, height, stage;
    private final int[] textures=new int[2];
    private String normal, sentinel;
    private final FloatBuffer quad = ByteBuffer.allocateDirect(32)
        .order(ByteOrder.nativeOrder()).asFloatBuffer();
    private final ByteBuffer pixel = ByteBuffer.allocateDirect(4).order(ByteOrder.nativeOrder());

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        normal=getIntent().getStringExtra("normal"); sentinel=getIntent().getStringExtra("sentinel");
        decode(normal); decode(sentinel);
        Log.i(TAG,"INPUTS normal="+normal+" sentinel="+sentinel);
        getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
            | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
            | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        quad.put(new float[]{-1,-1,1,-1,-1,1,1,1}).position(0);
        surface = new GLSurfaceView(this);
        surface.setEGLContextClientVersion(2);
        surface.setEGLConfigChooser(8,8,8,8,0,0);
        surface.getHolder().setFormat(PixelFormat.RGBA_8888);
        surface.setRenderer(this);
        surface.setRenderMode(GLSurfaceView.RENDERMODE_WHEN_DIRTY);
        surface.setOnTouchListener((v, event) -> {
            if (event.getAction() == MotionEvent.ACTION_UP) {
                v.performClick();
                surface.queueEvent(() -> {
                    if (stage < 2) { stage++; Log.i(TAG, "TOUCH stage=" + stage); }
                });
                surface.requestRender();
            }
            return true;
        });
        setContentView(surface);
        Log.i(TAG, "PROCESS pid=" + android.os.Process.myPid()
            + " os.arch=" + System.getProperty("os.arch")
            + " is64Bit=" + android.os.Process.is64Bit()
            + " supportedAbis=" + String.join(",", Build.SUPPORTED_ABIS)
            + " packageNativeCode=none DEX_ONLY");
    }
    @Override protected void onPause() { super.onPause(); surface.onPause(); }
    @Override protected void onResume() { super.onResume(); surface.onResume(); }

    private ByteBuffer decode(String hex) {
        if(hex==null||hex.length()!=128) throw new IllegalArgumentException("invalid 4x4 RGBA8");
        ByteBuffer b=ByteBuffer.allocateDirect(64);
        for(int i=0;i<128;i+=2){
            int hi=Character.digit(hex.charAt(i),16),lo=Character.digit(hex.charAt(i+1),16);
            if(hi<0||lo<0)throw new IllegalArgumentException("invalid hex");
            b.put((byte)((hi<<4)|lo));
        }
        b.position(0);return b;
    }
    private int shader(int type, String source) {
        int s = GLES20.glCreateShader(type);
        GLES20.glShaderSource(s, source);
        GLES20.glCompileShader(s);
        int[] ok = new int[1];
        GLES20.glGetShaderiv(s, GLES20.GL_COMPILE_STATUS, ok, 0);
        if (ok[0] == 0) throw new IllegalStateException(GLES20.glGetShaderInfoLog(s));
        return s;
    }

    @Override public void onSurfaceCreated(GL10 ignored, EGLConfig config) {
        int vs = shader(GLES20.GL_VERTEX_SHADER,
            "attribute vec2 p; varying vec2 uv; void main(){gl_Position=vec4(p,0.,1.);"
            + "uv=vec2((p.x+1.)*.5,(1.-p.y)*.5);}");
        int fs = shader(GLES20.GL_FRAGMENT_SHADER,
            "precision highp float; varying vec2 uv; uniform float pass; uniform sampler2D fftTex;"
            + "void main(){vec4 t=texture2D(fftTex,vec2(uv.x,fract(uv.y*2.)));"
            + "if(pass<.5){gl_FragColor=vec4(t.r,t.g,192./255.,1.);return;}"
            + "if(uv.y<.5)discard;"
            + "float a=t.r<.5/255.?0.:(t.r>127.5/255.?.5:.25);"
            + "gl_FragColor=vec4(240./255.,248./255.,1.,a);}");
        program=GLES20.glCreateProgram();
        GLES20.glAttachShader(program,vs);
        GLES20.glAttachShader(program,fs);
        GLES20.glBindAttribLocation(program,0,"p");
        GLES20.glLinkProgram(program);
        int[] ok=new int[1];
        GLES20.glGetProgramiv(program,GLES20.GL_LINK_STATUS,ok,0);
        if(ok[0]==0) throw new IllegalStateException(GLES20.glGetProgramInfoLog(program));
        GLES20.glDeleteShader(vs);
        GLES20.glDeleteShader(fs);
        pass=GLES20.glGetUniformLocation(program,"pass");
        sampler=GLES20.glGetUniformLocation(program,"fftTex");
        if(pass<0||sampler<0) throw new IllegalStateException("uniform missing");
        GLES20.glGenTextures(2,textures,0);
        for(int i=0;i<2;i++){
            GLES20.glBindTexture(GLES20.GL_TEXTURE_2D,textures[i]);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_MIN_FILTER,GLES20.GL_NEAREST);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_MAG_FILTER,GLES20.GL_NEAREST);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_WRAP_S,GLES20.GL_CLAMP_TO_EDGE);
            GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_WRAP_T,GLES20.GL_CLAMP_TO_EDGE);
            GLES20.glTexImage2D(GLES20.GL_TEXTURE_2D,0,GLES20.GL_RGBA,4,4,0,GLES20.GL_RGBA,
                GLES20.GL_UNSIGNED_BYTE,decode(i==0?normal:sentinel));
        }
        GLES20.glDisable(GLES20.GL_DITHER);
        Log.i(TAG,"BACKEND GLES_DRAW GL_RENDERER="+GLES20.glGetString(GLES20.GL_RENDERER)
            +" GL_VERSION="+GLES20.glGetString(GLES20.GL_VERSION)
            +" GL_VENDOR="+GLES20.glGetString(GLES20.GL_VENDOR));
    }

    @Override public void onSurfaceChanged(GL10 ignored,int w,int h) {
        width=w; height=h; GLES20.glViewport(0,0,w,h);
    }

    @Override public void onDrawFrame(GL10 ignored) {
        if(width<=0||height<=0) throw new IllegalStateException("empty viewport");
        GLES20.glUseProgram(program);
        GLES20.glEnableVertexAttribArray(0);
        quad.position(0);
        GLES20.glVertexAttribPointer(0,2,GLES20.GL_FLOAT,false,0,quad);
        GLES20.glDisable(GLES20.GL_BLEND);
        GLES20.glUniform1f(pass,0);
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D,textures[stage==1?1:0]);
        GLES20.glUniform1i(sampler,0);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP,0,4);
        GLES20.glEnable(GLES20.GL_BLEND);
        // Keep surface alpha opaque; RGB follows standard straight-alpha blending.
        GLES20.glBlendFuncSeparate(GLES20.GL_SRC_ALPHA,GLES20.GL_ONE_MINUS_SRC_ALPHA,
            GLES20.GL_ZERO,GLES20.GL_ONE);
        GLES20.glUniform1f(pass,1);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP,0,4);
        GLES20.glFinish();
        StringBuilder rgb=new StringBuilder();
        for(float y:YS) for(float x:XS) {
            pixel.clear();
            GLES20.glReadPixels((int)(x*width),height-1-(int)(y*height),1,1,
                GLES20.GL_RGBA,GLES20.GL_UNSIGNED_BYTE,pixel);
            if(rgb.length()>0) rgb.append(';');
            rgb.append(pixel.get(0)&255).append(',').append(pixel.get(1)&255)
               .append(',').append(pixel.get(2)&255).append(',').append(pixel.get(3)&255);
        }
        int err=GLES20.glGetError();
        if(err!=GLES20.GL_NO_ERROR) throw new IllegalStateException("GLES error "+err);
        Log.i(TAG,"FRAME stage="+stage+" width="+width+" height="+height+" rgba="+rgb);
    }
}
