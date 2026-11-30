package org.raft.qa.lighting;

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

public final class LightingProbe extends Activity implements GLSurfaceView.Renderer {
    private static final String TAG="RaftLightQA";
    private final FloatBuffer quad=ByteBuffer.allocateDirect(32).order(ByteOrder.nativeOrder()).asFloatBuffer();
    private final ByteBuffer pixel=ByteBuffer.allocateDirect(4).order(ByteOrder.nativeOrder());
    private final int[] textures=new int[2];
    private GLSurfaceView surface;
    private int program,offset,z,mode,lightScale,lightDir,sampler,directColor,width,height,stage;
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_FULLSCREEN|View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
            |View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY|View.SYSTEM_UI_FLAG_LAYOUT_STABLE
            |View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN|View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        quad.put(new float[]{-1,-1,1,-1,-1,1,1,1}).position(0);
        surface=new GLSurfaceView(this);
        surface.setEGLContextClientVersion(2);
        surface.setEGLConfigChooser(8,8,8,8,16,0);
        surface.getHolder().setFormat(PixelFormat.RGBA_8888);
        surface.setRenderer(this);
        surface.setRenderMode(GLSurfaceView.RENDERMODE_WHEN_DIRTY);
        surface.setOnTouchListener((v,e)->{
            if(e.getAction()==MotionEvent.ACTION_UP){
                v.performClick();
                surface.queueEvent(()->{if(stage<2){stage++;Log.i(TAG,"TOUCH stage="+stage);}});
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
    private int shader(int type,String source){
        int s=GLES20.glCreateShader(type);
        GLES20.glShaderSource(s,source);GLES20.glCompileShader(s);
        int[] ok=new int[1];GLES20.glGetShaderiv(s,GLES20.GL_COMPILE_STATUS,ok,0);
        if(ok[0]==0)throw new IllegalStateException(GLES20.glGetShaderInfoLog(s));
        return s;
    }
    private int uniform(String name){
        int u=GLES20.glGetUniformLocation(program,name);
        if(u<0)throw new IllegalStateException("missing "+name);return u;
    }
    private void upload(int slot,int size,int[] rgba){
        ByteBuffer b=ByteBuffer.allocateDirect(rgba.length);
        for(int v:rgba)b.put((byte)v);b.position(0);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D,textures[slot]);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_MIN_FILTER,GLES20.GL_NEAREST);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_MAG_FILTER,GLES20.GL_NEAREST);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_WRAP_S,GLES20.GL_CLAMP_TO_EDGE);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_WRAP_T,GLES20.GL_CLAMP_TO_EDGE);
        GLES20.glTexImage2D(GLES20.GL_TEXTURE_2D,0,GLES20.GL_RGBA,size,size,0,
            GLES20.GL_RGBA,GLES20.GL_UNSIGNED_BYTE,b);
    }
    @Override public void onSurfaceCreated(GL10 ignored,EGLConfig cfg){
        int vs=shader(GLES20.GL_VERTEX_SHADER,
            "attribute vec2 p; uniform vec2 offset; uniform float depth; varying vec2 uv;"
            +"void main(){gl_Position=vec4(p*vec2(.5,.25)+offset,depth,1.);uv=vec2((p.x+1.)*.5,(1.-p.y)*.5);}");
        int fs=shader(GLES20.GL_FRAGMENT_SHADER,
            "precision highp float; varying vec2 uv; uniform float mode; uniform float lightScale;"
            +"uniform vec3 lightDir; uniform sampler2D normalTex; uniform vec3 directColor;"
            +"float decodeS(float x){return x<=.04045?x/12.92:pow((x+.055)/1.055,2.4);}"
            +"float encodeS(float x){return x<=.0031308?12.92*x:1.055*pow(x,1./2.4)-.055;}"
            +"void main(){vec3 base=vec3(160.,112.,64.)/255.;vec3 c;"
            +"if(mode<.5){vec3 n=normalize(texture2D(normalTex,uv).rgb*2.-1.);"
            +"c=base*(.25+.75*lightScale*max(dot(n,lightDir),0.));}"
            +"else if(mode<1.5){c=base*.5;}"
            +"else if(mode<2.5){c=vec3(encodeS(.5*decodeS(base.r)),encodeS(.5*decodeS(base.g)),encodeS(.5*decodeS(base.b)));}"
            +"else{c=directColor;}gl_FragColor=vec4(c,1.);}");
        program=GLES20.glCreateProgram();GLES20.glAttachShader(program,vs);GLES20.glAttachShader(program,fs);
        GLES20.glBindAttribLocation(program,0,"p");GLES20.glLinkProgram(program);
        int[] ok=new int[1];GLES20.glGetProgramiv(program,GLES20.GL_LINK_STATUS,ok,0);
        if(ok[0]==0)throw new IllegalStateException(GLES20.glGetProgramInfoLog(program));
        GLES20.glDeleteShader(vs);GLES20.glDeleteShader(fs);
        offset=uniform("offset");z=uniform("depth");mode=uniform("mode");
        lightScale=uniform("lightScale");lightDir=uniform("lightDir");sampler=uniform("normalTex");
        directColor=uniform("directColor");
        GLES20.glGenTextures(2,textures,0);GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
        upload(0,2,new int[]{128,128,255,255,205,128,230,255,128,128,0,255,255,128,128,255});
        upload(1,1,new int[]{128,128,255,255});
        GLES20.glDisable(GLES20.GL_DITHER);GLES20.glDisable(GLES20.GL_BLEND);
        GLES20.glDisable(GLES20.GL_CULL_FACE);
        GLES20.glDepthMask(true);GLES20.glDepthFunc(GLES20.GL_LESS);
        int[] bits=new int[1];GLES20.glGetIntegerv(GLES20.GL_DEPTH_BITS,bits,0);
        if(bits[0]<16)throw new IllegalStateException("depth attachment missing");
        Log.i(TAG,"DEPTH_BITS="+bits[0]);
        Log.i(TAG,"BACKEND GLES_DRAW GL_RENDERER="+GLES20.glGetString(GLES20.GL_RENDERER)
            +" GL_VERSION="+GLES20.glGetString(GLES20.GL_VERSION)
            +" GL_VENDOR="+GLES20.glGetString(GLES20.GL_VENDOR));
        int error=GLES20.glGetError();
        if(error!=GLES20.GL_NO_ERROR)throw new IllegalStateException("GLES setup "+error);
    }
    @Override public void onSurfaceChanged(GL10 ignored,int w,int h){width=w;height=h;GLES20.glViewport(0,0,w,h);}
    private void panel(int i){GLES20.glUniform2f(offset,i%2==0?-.5f:.5f,.75f-.5f*(i/2));}
    private void draw(float depth){GLES20.glUniform1f(z,depth);GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP,0,4);}
    private void color(int r,int g,int b){GLES20.glUniform3f(directColor,r/255f,g/255f,b/255f);}
    @Override public void onDrawFrame(GL10 ignored){
        if(width<=0||height<=0)throw new IllegalStateException("invalid viewport");
        GLES20.glClearColor(1,0,1,1);GLES20.glClearDepthf(1);
        GLES20.glDepthMask(true);GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT|GLES20.GL_DEPTH_BUFFER_BIT);
        GLES20.glDisable(GLES20.GL_DEPTH_TEST);
        GLES20.glUseProgram(program);GLES20.glEnableVertexAttribArray(0);quad.position(0);
        GLES20.glVertexAttribPointer(0,2,GLES20.GL_FLOAT,false,0,quad);
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0);GLES20.glUniform1i(sampler,0);
        for(int i=0;i<6;i++){
            panel(i);GLES20.glBindTexture(GLES20.GL_TEXTURE_2D,textures[i==3?1:0]);
            GLES20.glUniform1f(mode,i<4?0:i-3);
            GLES20.glUniform1f(lightScale,i==0?(stage==1?1:0):1);
            GLES20.glUniform3f(lightDir,0,0,i==2?-1:1);
            draw(0);
        }
        GLES20.glUniform1f(mode,3);
        for(int i=6;i<8;i++){
            panel(i);
            if(i==6)GLES20.glEnable(GLES20.GL_DEPTH_TEST);else GLES20.glDisable(GLES20.GL_DEPTH_TEST);
            color(32,192,80);draw(-.5f);
            color(224,80,32);draw(.5f);
        }
        GLES20.glDisable(GLES20.GL_DEPTH_TEST);GLES20.glFinish();
        StringBuilder values=new StringBuilder();
        for(int i=0;i<8;i++)for(int y=0;y<2;y++)for(int x=0;x<2;x++){
            float nx=((i%2)+(x+.5f)/2)/2,ny=((i/2)+(y+.5f)/2)/4;
            pixel.clear();
            GLES20.glReadPixels((int)(nx*width),height-1-(int)(ny*height),1,1,
                GLES20.GL_RGBA,GLES20.GL_UNSIGNED_BYTE,pixel);
            if(values.length()>0)values.append(';');
            values.append(pixel.get(0)&255).append(',').append(pixel.get(1)&255)
                .append(',').append(pixel.get(2)&255).append(',').append(pixel.get(3)&255);
        }
        int err=GLES20.glGetError();
        if(err!=GLES20.GL_NO_ERROR)throw new IllegalStateException("GLES draw "+err);
        Log.i(TAG,"LIGHT stage="+stage+" targetIntensity="+(stage==1?1:0)+" controls=invariant");
        Log.i(TAG,"FRAME stage="+stage+" width="+width+" height="+height+" rgba="+values);
    }
}
