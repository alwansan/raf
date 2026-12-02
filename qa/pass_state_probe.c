/* Authored GLES3 same-program pass-state stencil and color mask controls. No game files. */
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl3.h>
#include <stdint.h>
#include <stddef.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifndef EGL_OPENGL_ES3_BIT_KHR
#define EGL_OPENGL_ES3_BIT_KHR 0x0040
#endif
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "STATE_FAIL line=%d condition=%s egl=0x%x\n", __LINE__, #x, (unsigned)eglGetError()); exit(1); } } while (0)
#define GL_OK() do { GLenum e = glGetError(); if (e != GL_NO_ERROR) { fprintf(stderr, "STATE_GL_ERROR line=%d code=0x%x\n", __LINE__, (unsigned)e); exit(1); } } while (0)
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
        fprintf(stderr,"STATE_SHADER_COMPILE %s\n",log);
    }
    CHECK(ok==GL_TRUE);
    GL_OK();
    return id;
}




static GLuint link_program(GLuint vs,const char *source){
    GLuint fs=shader(GL_FRAGMENT_SHADER,source),p=glCreateProgram();CHECK(p);
    glAttachShader(p,vs);glAttachShader(p,fs);glLinkProgram(p);
    GLint linked=0;glGetProgramiv(p,GL_LINK_STATUS,&linked);
    if(!linked){char log[1024]={0};glGetProgramInfoLog(p,sizeof(log),NULL,log);fprintf(stderr,"STATE_LINK %s\n",log);}
    CHECK(linked==GL_TRUE);glDeleteShader(fs);GL_OK();return p;
}




static void uniform_color(GLint loc,const uint8_t rgba[4]){
    glUniform4f(loc,rgba[0]/255.f,rgba[1]/255.f,rgba[2]/255.f,rgba[3]/255.f);
}
static void reference(int mode,int x,int stage,uint8_t p[4]){
    const uint8_t bg[]={20,40,60,255},writer[]={220,10,110,255};
    int left=x<2;
    memcpy(p,left&&mode==3?writer:bg,4);
    if(stage==0)return;
    int draw=mode==2||(mode==1&&!left)||(mode!=1&&mode!=4&&left);
    if(draw){p[0]=100;p[2]=200;if(mode==5)p[1]=150;}
}
static void compare(const char *name,int mode,int stage,int expected_rejected){
    uint8_t data[W*H*4]={0};
    glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,data);GL_OK();
    int bad=0,rejected=0;
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        uint8_t want[4],base[4];reference(mode,x,stage,want);reference(0,x,stage,base);
        const uint8_t *p=data+4*(y*W+x);
        bad+=memcmp(p,want,4)!=0;rejected+=memcmp(p,base,4)!=0;
    }
    printf("STATE_CASE name=%s stage=%s pixels=16 expected_bad=%d baseline_bad=%d\n",
           name,stage?"consumer":"writer",bad,rejected);
    CHECK(bad==0&&rejected==expected_rejected);
}
static void observe(const char *name,int mode,int wbad,int cbad,GLuint program,GLint loc){
    const uint8_t bg[]={20,40,60,255},writer[]={220,10,110,255},consumer[]={100,150,200,255};
    GLint active=0;
    glDisable(GL_SCISSOR_TEST);glDisable(GL_STENCIL_TEST);
    glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
    glStencilMask(0xff);glClearStencil(0xa0);
    glClearColor(bg[0]/255.f,bg[1]/255.f,bg[2]/255.f,1.f);
    glClear(GL_COLOR_BUFFER_BIT|GL_STENCIL_BUFFER_BIT);GL_OK();
    glUseProgram(program);
    /* Writer modifies lower bits only; high bits already hold 0xa0. */
    glEnable(GL_STENCIL_TEST);glStencilMask(mode==4?0xff:0x0f);
    glStencilFunc(GL_ALWAYS,0xb1,0xff);glStencilOp(GL_KEEP,GL_KEEP,GL_REPLACE);
    glEnable(GL_SCISSOR_TEST);glScissor(0,0,2,H);
    GLboolean leak=mode==3?GL_TRUE:GL_FALSE;
    glColorMask(leak,leak,leak,leak);uniform_color(loc,writer);
    glGetIntegerv(GL_CURRENT_PROGRAM,&active);CHECK(active==(GLint)program);
    glDrawArrays(GL_TRIANGLES,0,3);glDisable(GL_SCISSOR_TEST);GL_OK();
    compare(name,mode,0,wbad);
    /* Same linked shader program; different state. The full-byte comparison
       also verifies the upper stencil bits survived the masked writer. */
    glStencilMask(0);glStencilFunc(GL_EQUAL,mode==1?0xa0:0xa1,0xff);
    glStencilOp(GL_KEEP,GL_KEEP,GL_KEEP);
    if(mode==2)glDisable(GL_STENCIL_TEST);
    glColorMask(GL_TRUE,mode==5?GL_TRUE:GL_FALSE,GL_TRUE,GL_FALSE);
    uniform_color(loc,consumer);
    glGetIntegerv(GL_CURRENT_PROGRAM,&active);CHECK(active==(GLint)program);
    glDrawArrays(GL_TRIANGLES,0,3);GL_OK();
    compare(name,mode,1,cbad);
    glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
    glStencilMask(0xff);glDisable(GL_STENCIL_TEST);GL_OK();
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
    printf("STATE_BACKEND EGL=%d.%d GL=%s renderer=%s\n",major,minor,(const char*)version,(const char*)renderer);
    const char *vs="#version 300 es\n"
        "void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));"
        "gl_Position=vec4(p*2.0-1.0,0.0,1.0);}";
    const char *fs="#version 300 es\nprecision highp float;"
        "uniform vec4 drawColor;layout(location=0) out vec4 color;"
        "void main(){color=drawColor;}";
    GLuint v=shader(GL_VERTEX_SHADER,vs),program=link_program(v,fs);
    GLint loc=glGetUniformLocation(program,"drawColor");CHECK(loc>=0);
    GLuint vao=0,out=0,ds=0,fb=0;
    glGenVertexArrays(1,&vao);glBindVertexArray(vao);
    glGenTextures(1,&out);glBindTexture(GL_TEXTURE_2D,out);
    glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);
    glGenRenderbuffers(1,&ds);glBindRenderbuffer(GL_RENDERBUFFER,ds);
    glRenderbufferStorage(GL_RENDERBUFFER,GL_DEPTH24_STENCIL8,W,H);
    glGenFramebuffers(1,&fb);glBindFramebuffer(GL_FRAMEBUFFER,fb);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,out,0);
    glFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_DEPTH_STENCIL_ATTACHMENT,GL_RENDERBUFFER,ds);
    CHECK(vao&&out&&ds&&fb&&glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    GLint stencil_bits=0;glGetIntegerv(GL_STENCIL_BITS,&stencil_bits);CHECK(stencil_bits==8);
    glViewport(0,0,W,H);glDisable(GL_BLEND);glDisable(GL_DITHER);glDisable(GL_DEPTH_TEST);
    glDisable(GL_CULL_FACE);glPixelStorei(GL_PACK_ALIGNMENT,1);GL_OK();
    puts("STATE_TARGET_PASS color=RGBA8 depth_stencil=DEPTH24_STENCIL8 stencil_bits=8 programs=1");
    observe("normal",0,0,0,program,loc);
    observe("wrong_ref",1,0,16,program,loc);
    observe("stencil_disabled",2,0,8,program,loc);
    observe("writer_color_leak",3,8,8,program,loc);
    observe("wrong_write_mask",4,0,8,program,loc);
    observe("wrong_consumer_mask",5,0,8,program,loc);
    observe("restored",0,0,0,program,loc);
    glDeleteFramebuffers(1,&fb);glDeleteTextures(1,&out);glDeleteRenderbuffers(1,&ds);
    glDeleteVertexArrays(1,&vao);glDeleteProgram(program);glDeleteShader(v);GL_OK();
    CHECK(eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    CHECK(eglDestroyContext(display,context));
    CHECK(eglDestroySurface(display,surface));
    CHECK(eglTerminate(display));
    puts("STATE_PASS cases=7 writer_pixels=112 consumer_pixels=112 same_program=true");
    return 0;
}
