/* Authored GLES3 depth blit and independent sampled destination. No game files. */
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
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "DCOPY_FAIL line=%d condition=%s egl=0x%x\n", __LINE__, #x, (unsigned)eglGetError()); exit(1); } } while (0)
#define GL_OK() do { GLenum e = glGetError(); if (e != GL_NO_ERROR) { fprintf(stderr, "DCOPY_GL_ERROR line=%d code=0x%x\n", __LINE__, (unsigned)e); exit(1); } } while (0)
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
        fprintf(stderr,"DCOPY_SHADER_COMPILE %s\n",log);
    }
    CHECK(ok==GL_TRUE);
    GL_OK();
    return id;
}




static GLuint link_program(GLuint vs,const char *source){
    GLuint fs=shader(GL_FRAGMENT_SHADER,source),p=glCreateProgram();CHECK(p);
    glAttachShader(p,vs);glAttachShader(p,fs);glLinkProgram(p);
    GLint linked=0;glGetProgramiv(p,GL_LINK_STATUS,&linked);
    if(!linked){char log[1024]={0};glGetProgramInfoLog(p,sizeof(log),NULL,log);fprintf(stderr,"DCOPY_LINK %s\n",log);}
    CHECK(linked==GL_TRUE);glDeleteShader(fs);GL_OK();return p;
}

typedef struct {GLuint tex,fb;} Target;
static Target target(void){
    Target t={0};
    glGenTextures(1,&t.tex);glBindTexture(GL_TEXTURE_2D,t.tex);
    glTexStorage2D(GL_TEXTURE_2D,1,GL_DEPTH_COMPONENT16,W,H);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glGenFramebuffers(1,&t.fb);glBindFramebuffer(GL_FRAMEBUFFER,t.fb);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_DEPTH_ATTACHMENT,GL_TEXTURE_2D,t.tex,0);
    GLenum none=GL_NONE;glDrawBuffers(1,&none);glReadBuffer(GL_NONE);
    CHECK(t.tex&&t.fb&&glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    GL_OK();return t;
}
static void clear_depth(Target t,float value){
    glBindFramebuffer(GL_FRAMEBUFFER,t.fb);
    glDisable(GL_SCISSOR_TEST);glDepthMask(GL_TRUE);
    glClearDepthf(value);glClear(GL_DEPTH_BUFFER_BIT);GL_OK();
}
static void render_source(Target t,GLuint p,GLint loc){
    clear_depth(t,1.f);
    glViewport(0,0,W,H);glEnable(GL_DEPTH_TEST);glDepthFunc(GL_LESS);
    glUseProgram(p);glUniform1f(loc,0.75f);glDrawArrays(GL_TRIANGLES,0,3);
    glEnable(GL_SCISSOR_TEST);glScissor(0,0,2,H);
    glUniform1f(loc,0.25f);glDrawArrays(GL_TRIANGLES,0,3);
    glDisable(GL_SCISSOR_TEST);glDisable(GL_DEPTH_TEST);GL_OK();
}
static void copy_rect(Target src,Target dst,int sx,int dx,int width){
    CHECK(src.tex!=dst.tex&&src.fb!=dst.fb);
    CHECK(width>0&&sx>=0&&dx>=0&&sx+width<=W&&dx+width<=W);
    glDisable(GL_SCISSOR_TEST);
    glBindFramebuffer(GL_READ_FRAMEBUFFER,src.fb);
    glBindFramebuffer(GL_DRAW_FRAMEBUFFER,dst.fb);
    glBlitFramebuffer(sx,0,sx+width,H,dx,0,dx+width,H,GL_DEPTH_BUFFER_BIT,GL_NEAREST);
    GL_OK();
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

static void observe(const char *name,Target t,GLuint color_fb,GLuint rp,GLint rloc,
                    int left,int right,int expected_rejected){
    uint8_t data[64]={0};
    read_depth(color_fb,t.tex,rp,rloc,0,GL_LEQUAL,data);
    int bad=0,rejected=0,maxerr=0;
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        int d=x<2?left:right,normal=x<2?64:191;
        uint8_t want[4]={(uint8_t)d,d>=128?255:0,0,255};
        uint8_t base[4]={(uint8_t)normal,normal>=128?255:0,0,255};
        const uint8_t *p=data+4*(y*W+x);
        int a=0,b=0;
        for(int k=0;k<4;k++){
            int e=abs((int)p[k]-(int)want[k]);if(e>maxerr)maxerr=e;
            a|=e>1;b|=abs((int)p[k]-(int)base[k])>1;
        }
        bad+=a;rejected+=b;
    }
    printf("DCOPY_CASE name=%s pixels=16 expected_bad=%d baseline_bad=%d max_error=%d\n",
           name,bad,rejected,maxerr);
    CHECK(bad==0&&rejected==expected_rejected&&maxerr<=1);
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
    printf("DCOPY_BACKEND EGL=%d.%d GL=%s renderer=%s\n",major,minor,(const char*)version,(const char*)renderer);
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
    GLuint v=shader(GL_VERTEX_SHADER,vs);
    GLuint dp=link_program(v,fs_depth),rp=link_program(v,fs_raw);
    GLint dloc=glGetUniformLocation(dp,"depthValue"),rloc=glGetUniformLocation(rp,"depthValue");
    GLint rs=glGetUniformLocation(rp,"depthTex");CHECK(dloc>=0&&rloc>=0&&rs>=0);
    glUseProgram(rp);glUniform1i(rs,0);
    GLuint vao=0,color=0,color_fb=0;
    glGenVertexArrays(1,&vao);glBindVertexArray(vao);glActiveTexture(GL_TEXTURE0);
    Target src=target(),dst=target(),decoy=target();
    CHECK(src.tex!=dst.tex&&src.tex!=decoy.tex&&dst.tex!=decoy.tex);
    CHECK(src.fb!=dst.fb&&src.fb!=decoy.fb&&dst.fb!=decoy.fb);
    glGenTextures(1,&color);glBindTexture(GL_TEXTURE_2D,color);
    glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);
    glGenFramebuffers(1,&color_fb);glBindFramebuffer(GL_FRAMEBUFFER,color_fb);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,color,0);
    GLenum ca=GL_COLOR_ATTACHMENT0;glDrawBuffers(1,&ca);glReadBuffer(ca);
    CHECK(vao&&color&&color_fb&&glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    glDisable(GL_DITHER);glDisable(GL_BLEND);glDisable(GL_CULL_FACE);glPixelStorei(GL_PACK_ALIGNMENT,1);GL_OK();
    puts("DCOPY_TARGETS_PASS separate_depth_textures=3 format=DEPTH_COMPONENT16 size=4x4");
    render_source(src,dp,dloc);
    clear_depth(decoy,0.875f);
    observe("source_before_copy",src,color_fb,rp,rloc,64,191,0);
    clear_depth(dst,1.f);
    observe("skipped_copy",dst,color_fb,rp,rloc,255,255,16);
    copy_rect(src,dst,0,0,W);
    observe("full_copy",dst,color_fb,rp,rloc,64,191,0);
    clear_depth(src,0.125f);
    observe("changed_source",src,color_fb,rp,rloc,32,32,16);
    observe("independent_copy",dst,color_fb,rp,rloc,64,191,0);
    render_source(src,dp,dloc);
    clear_depth(dst,1.f);copy_rect(src,dst,0,0,2);
    observe("partial_copy",dst,color_fb,rp,rloc,64,255,8);
    clear_depth(dst,1.f);copy_rect(src,dst,2,0,2);
    observe("wrong_source_rect",dst,color_fb,rp,rloc,191,255,16);
    copy_rect(decoy,dst,0,0,W);
    observe("wrong_source_texture",dst,color_fb,rp,rloc,223,223,16);
    copy_rect(src,dst,0,0,W);
    observe("restored",dst,color_fb,rp,rloc,64,191,0);
    glDeleteFramebuffers(1,&color_fb);glDeleteTextures(1,&color);
    Target targets[]={src,dst,decoy};
    for(int i=0;i<3;i++){glDeleteFramebuffers(1,&targets[i].fb);glDeleteTextures(1,&targets[i].tex);}
    glDeleteVertexArrays(1,&vao);glDeleteProgram(dp);glDeleteProgram(rp);glDeleteShader(v);GL_OK();
    CHECK(eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    CHECK(eglDestroyContext(display,context));
    CHECK(eglDestroySurface(display,surface));
    CHECK(eglTerminate(display));
    puts("DCOPY_PASS cases=9 pixels=16 independent_destination=true");
    return 0;
}
