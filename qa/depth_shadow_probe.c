/* Authored GLES3 depth attachment and shadow sampler controls. No game files. */
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl3.h>
#include <stdint.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifndef EGL_OPENGL_ES3_BIT_KHR
#define EGL_OPENGL_ES3_BIT_KHR 0x0040
#endif
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "DEPTH_FAIL line=%d condition=%s egl=0x%x\n", __LINE__, #x, (unsigned)eglGetError()); exit(1); } } while (0)
#define GL_OK() do { GLenum e = glGetError(); if (e != GL_NO_ERROR) { fprintf(stderr, "DEPTH_GL_ERROR line=%d code=0x%x\n", __LINE__, (unsigned)e); exit(1); } } while (0)
enum {W=4,H=4};
static GLuint shader(GLenum type, const char *source) {
    GLuint id=glCreateShader(type);
    CHECK(id != 0);
    glShaderSource(id,1,&source,NULL);
    glCompileShader(id);
    GLint ok=0;
    glGetShaderiv(id,GL_COMPILE_STATUS,&ok);
    if (!ok) {
        char log[1024]={0};
        glGetShaderInfoLog(id,sizeof(log),NULL,log);
        fprintf(stderr,"DEPTH_SHADER_COMPILE %s\n",log);
    }
    CHECK(ok==GL_TRUE);
    GL_OK();
    return id;
}




static GLuint link_program(GLuint vs,const char *source){
    GLuint fs=shader(GL_FRAGMENT_SHADER,source),p=glCreateProgram();CHECK(p);
    glAttachShader(p,vs);glAttachShader(p,fs);glLinkProgram(p);
    GLint linked=0;glGetProgramiv(p,GL_LINK_STATUS,&linked);
    if(!linked){char log[1024]={0};glGetProgramInfoLog(p,sizeof(log),NULL,log);fprintf(stderr,"DEPTH_LINK %s\n",log);}
    CHECK(linked==GL_TRUE);glDeleteShader(fs);GL_OK();return p;
}
static void write_depth(GLint loc,int near){
    glUniform1f(loc,near?0.25f:0.75f);
    if(near){glEnable(GL_SCISSOR_TEST);glScissor(0,0,2,H);}
    else glDisable(GL_SCISSOR_TEST);
    glDrawArrays(GL_TRIANGLES,0,3);
    glDisable(GL_SCISSOR_TEST);GL_OK();
}
/* mode 0 baseline near then far; 1 reversed order; 2 overwrite;
 * 3 far only; 4 clear only; 5 baseline with wrong shadow comparison. */
static void render_depth(GLuint fb,GLuint p,GLint loc,int mode){
    glBindFramebuffer(GL_FRAMEBUFFER,fb);
    glViewport(0,0,W,H);glDisable(GL_SCISSOR_TEST);
    glEnable(GL_DEPTH_TEST);glDepthMask(GL_TRUE);
    glDepthFunc(mode==2?GL_ALWAYS:GL_LESS);
    glClearDepthf(1.f);glClear(GL_DEPTH_BUFFER_BIT);
    glUseProgram(p);
    if(mode==1){write_depth(loc,0);write_depth(loc,1);}
    else if(mode==3){write_depth(loc,0);}
    else if(mode!=4){write_depth(loc,1);write_depth(loc,0);}
    glDisable(GL_DEPTH_TEST);GL_OK();
}
static void read_depth(GLuint fb,GLuint depth,GLuint program,GLint depth_loc,
                       int shadow,GLenum compare,uint8_t bytes[64]){
    glBindFramebuffer(GL_FRAMEBUFFER,fb);
    glViewport(0,0,W,H);glDisable(GL_DEPTH_TEST);glDisable(GL_SCISSOR_TEST);
    glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,depth);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_COMPARE_MODE,shadow?GL_COMPARE_REF_TO_TEXTURE:GL_NONE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_COMPARE_FUNC,compare);
    glUseProgram(program);glUniform1f(depth_loc,0.5f);
    glClearColor(1.f,0.f,1.f,0.f);glClear(GL_COLOR_BUFFER_BIT);
    glDrawArrays(GL_TRIANGLES,0,3);
    glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,bytes);GL_OK();
}
static int differs(const uint8_t *a,const uint8_t *b,int tolerance){
    for(int i=0;i<4;i++)if(abs((int)a[i]-(int)b[i])>tolerance)return 1;
    return 0;
}
static void reference(int mode,int x,uint8_t raw[4],uint8_t shadow[4]){
    int d=mode==4?255:((mode==2||mode==3||x>=2)?191:64);
    int visible=d>=128?255:0;
    raw[0]=(uint8_t)d;raw[1]=(uint8_t)visible;raw[2]=0;raw[3]=255;
    if(mode==5)visible=255-visible;
    shadow[0]=shadow[1]=shadow[2]=(uint8_t)visible;shadow[3]=255;
}
static void observe(const char *name,int mode,int expected_raw_reject,int expected_shadow_reject,
        GLuint depth_fb,GLuint depth_program,GLint dloc,GLuint color_fb,GLuint depth,
        GLuint raw_program,GLint rloc,GLuint shadow_program,GLint sloc){
    render_depth(depth_fb,depth_program,dloc,mode);
    uint8_t raw[64]={0},shadow[64]={0};
    read_depth(color_fb,depth,raw_program,rloc,0,GL_LEQUAL,raw);
    read_depth(color_fb,depth,shadow_program,sloc,1,mode==5?GL_GEQUAL:GL_LEQUAL,shadow);
    int raw_bad=0,shadow_bad=0,raw_rejected=0,shadow_rejected=0,max_error=0,visible=0;
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        uint8_t r[4],s[4],br[4],bs[4];reference(mode,x,r,s);reference(0,x,br,bs);
        const uint8_t *a=raw+4*(y*W+x),*b=shadow+4*(y*W+x);
        raw_bad+=differs(a,r,1);shadow_bad+=differs(b,s,0);
        raw_rejected+=differs(a,br,1);shadow_rejected+=differs(b,bs,0);
        visible+=b[0]==255;
        for(int j=0;j<4;j++){int e=abs((int)a[j]-(int)r[j]);if(e>max_error)max_error=e;}
    }
    printf("DEPTH_CASE name=%s pixels=16 raw_bad=%d shadow_bad=%d raw_rejected=%d shadow_rejected=%d visible=%d max_raw_error=%d\n",
           name,raw_bad,shadow_bad,raw_rejected,shadow_rejected,visible,max_error);
    CHECK(raw_bad==0&&shadow_bad==0&&raw_rejected==expected_raw_reject&&shadow_rejected==expected_shadow_reject&&max_error<=1);
}
int main(void){
    setvbuf(stdout,NULL,_IOLBF,0);
    EGLDisplay display=eglGetDisplay(EGL_DEFAULT_DISPLAY);
    CHECK(display!=EGL_NO_DISPLAY);
    EGLint major=0,minor=0;
    CHECK(eglInitialize(display,&major,&minor));
    CHECK(eglBindAPI(EGL_OPENGL_ES_API));
    const EGLint config_attrs[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,
        EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT_KHR,
        EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
    EGLConfig config;
    EGLint n=0;
    CHECK(eglChooseConfig(display,config_attrs,&config,1,&n) && n==1);
    const EGLint surface_attrs[]={EGL_WIDTH,W,EGL_HEIGHT,H,EGL_NONE};
    EGLSurface surface=eglCreatePbufferSurface(display,config,surface_attrs);
    CHECK(surface!=EGL_NO_SURFACE);
    const EGLint context_attrs[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};
    EGLContext context=eglCreateContext(display,config,EGL_NO_CONTEXT,context_attrs);
    CHECK(context!=EGL_NO_CONTEXT);
    CHECK(eglMakeCurrent(display,surface,surface,context));
    GLint gl_major=0;
    glGetIntegerv(GL_MAJOR_VERSION,&gl_major);
    GL_OK();
    CHECK(gl_major>=3);
    const GLubyte *renderer=glGetString(GL_RENDERER),*version=glGetString(GL_VERSION);
    CHECK(renderer && version);
    printf("DEPTH_BACKEND EGL=%d.%d GL=%s renderer=%s\n",major,minor,(const char*)version,(const char*)renderer);
    const char *vs="#version 300 es\n"
        "uniform highp float depthValue;"
        "void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));"
        "gl_Position=vec4(p*2.0-1.0,depthValue*2.0-1.0,1.0);}";
    const char *fs_depth="#version 300 es\nprecision highp float; void main(){}";
    const char *fs_raw="#version 300 es\n"
        "precision highp float; uniform highp sampler2D depthTex;"
        "layout(location=0) out vec4 color;"
        "void main(){float d=texelFetch(depthTex,ivec2(gl_FragCoord.xy),0).r;"
        "color=vec4(d,step(0.5,d),0.0,1.0);}";
    const char *fs_shadow="#version 300 es\n"
        "precision highp float; uniform highp sampler2DShadow depthTex;"
        "layout(location=0) out vec4 color;"
        "void main(){float s=texture(depthTex,vec3(gl_FragCoord.xy/4.0,0.5));"
        "color=vec4(s,s,s,1.0);}";
    GLuint v=shader(GL_VERTEX_SHADER,vs);
    GLuint dp=link_program(v,fs_depth),rp=link_program(v,fs_raw),sp=link_program(v,fs_shadow);
    GLint dloc=glGetUniformLocation(dp,"depthValue"),rloc=glGetUniformLocation(rp,"depthValue"),sloc=glGetUniformLocation(sp,"depthValue");
    GLint rs=glGetUniformLocation(rp,"depthTex"),ss=glGetUniformLocation(sp,"depthTex");
    CHECK(dloc>=0&&rloc>=0&&sloc>=0&&rs>=0&&ss>=0);
    glUseProgram(rp);glUniform1i(rs,0);glUseProgram(sp);glUniform1i(ss,0);
    GLuint vao=0,depth=0,depth_fb=0,color=0,color_fb=0;
    glGenVertexArrays(1,&vao);glBindVertexArray(vao);
    glActiveTexture(GL_TEXTURE0);
    glGenTextures(1,&depth);glBindTexture(GL_TEXTURE_2D,depth);
    glTexStorage2D(GL_TEXTURE_2D,1,GL_DEPTH_COMPONENT16,W,H);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glGenFramebuffers(1,&depth_fb);glBindFramebuffer(GL_FRAMEBUFFER,depth_fb);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_TEXTURE_2D,depth,0);
    GLenum none=GL_NONE;glDrawBuffers(1,&none);glReadBuffer(GL_NONE);
    CHECK(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    glGenTextures(1,&color);glBindTexture(GL_TEXTURE_2D,color);
    glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);
    glGenFramebuffers(1,&color_fb);glBindFramebuffer(GL_FRAMEBUFFER,color_fb);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,color,0);
    GLenum ca=GL_COLOR_ATTACHMENT0;glDrawBuffers(1,&ca);glReadBuffer(ca);
    CHECK(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    CHECK(vao&&depth&&depth_fb&&color&&color_fb);
    glDisable(GL_DITHER);glDisable(GL_BLEND);glDisable(GL_CULL_FACE);glPixelStorei(GL_PACK_ALIGNMENT,1);GL_OK();
    puts("DEPTH_TARGETS_PASS depth=DEPTH_COMPONENT16 color=RGBA8 size=4x4");
    observe("normal",0,0,0,depth_fb,dp,dloc,color_fb,depth,rp,rloc,sp,sloc);
    observe("reversed_order",1,0,0,depth_fb,dp,dloc,color_fb,depth,rp,rloc,sp,sloc);
    observe("always_overwrite",2,8,8,depth_fb,dp,dloc,color_fb,depth,rp,rloc,sp,sloc);
    observe("missing_occluder",3,8,8,depth_fb,dp,dloc,color_fb,depth,rp,rloc,sp,sloc);
    observe("clear_only",4,16,8,depth_fb,dp,dloc,color_fb,depth,rp,rloc,sp,sloc);
    observe("wrong_compare",5,0,16,depth_fb,dp,dloc,color_fb,depth,rp,rloc,sp,sloc);
    observe("restored",0,0,0,depth_fb,dp,dloc,color_fb,depth,rp,rloc,sp,sloc);
    glDeleteFramebuffers(1,&color_fb);glDeleteFramebuffers(1,&depth_fb);
    glDeleteTextures(1,&color);glDeleteTextures(1,&depth);
    glDeleteVertexArrays(1,&vao);glDeleteProgram(dp);glDeleteProgram(rp);glDeleteProgram(sp);glDeleteShader(v);GL_OK();
    CHECK(eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    CHECK(eglDestroyContext(display,context));
    CHECK(eglDestroySurface(display,surface));
    CHECK(eglTerminate(display));
    puts("DEPTH_SHADOW_PASS cases=7 pixels=16 raw_and_compare=true");
    return 0;
}
