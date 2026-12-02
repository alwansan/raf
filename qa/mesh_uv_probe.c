/* Authored indexed mesh/UV/texture fixture. No game inputs. */
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl3.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifndef EGL_OPENGL_ES3_BIT_KHR
#define EGL_OPENGL_ES3_BIT_KHR 0x0040
#endif
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "MESH_FAIL line=%d condition=%s egl=0x%x\n", __LINE__, #x, (unsigned)eglGetError()); exit(1); } } while (0)
#define GL_OK() do { GLenum e = glGetError(); if (e != GL_NO_ERROR) { fprintf(stderr, "MESH_GL_ERROR line=%d code=0x%x\n", __LINE__, (unsigned)e); exit(1); } } while (0)
enum {W=4,H=4};
typedef struct {
    float xy[2];
    uint16_t uv[2];
    uint16_t decoy[2];
} Vertex;
_Static_assert(sizeof(Vertex)==16,"vertex stride");
_Static_assert(offsetof(Vertex,uv)==8,"uv offset");
_Static_assert(offsetof(Vertex,decoy)==12,"decoy offset");
#define V(x,y,u,v) {{x,y},{u,v},{65535u-(u),65535u-(v)}}
/* Scrambled vertex storage: indices, not array order, define both quads. */
static const Vertex vertices[]={
    V(0,1,32768,65535), V(-1,-1,0,0),
    V(1,1,65535,65535), V(0,-1,32768,0),
    V(-1,1,0,65535), V(1,-1,65535,0),
    V(0,-1,32768,0), V(0,1,32768,65535)
};
static const uint16_t indices[]={1,3,0,1,0,4,6,5,2,6,2,7};
#undef V

static void pixel(int x,int y,uint8_t p[4]){
    p[0]=(uint8_t)(31+37*x+5*y);
    p[1]=(uint8_t)(17+11*x+43*y);
    p[2]=(uint8_t)(53+13*x+19*y);
    p[3]=(uint8_t)(201-7*x-17*y);
}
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
        fprintf(stderr,"MESH_SHADER_COMPILE %s\n",log);
    }
    CHECK(ok==GL_TRUE);
    GL_OK();
    return id;
}


static void observe(const char *name,int kind,GLsizei count,size_t uv_offset,
                    GLboolean normalized,int expected_baseline_bad){
    glVertexAttribPointer(1,2,GL_UNSIGNED_SHORT,normalized,sizeof(Vertex),
                          (const void *)uv_offset);
    glClearColor(1.f,1.f,1.f,1.f);
    glClear(GL_COLOR_BUFFER_BIT);
    glDrawElements(GL_TRIANGLES,count,GL_UNSIGNED_SHORT,(const void*)0);
    GL_OK();
    uint8_t bytes[W*H*4];
    memset(bytes,0,sizeof(bytes));
    glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,bytes);
    GL_OK();
    int expected_bad=0,baseline_bad=0;
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        uint8_t normal[4],expected[4]={255,255,255,255};
        pixel(x,y,normal);
        if(kind==0)pixel(x,y,expected);
        else if(kind==1)pixel(W-1-x,H-1-y,expected);
        else if(kind==2 && x<2)pixel(x,y,expected);
        else if(kind==3)pixel(W-1,H-1,expected);
        const uint8_t *p=bytes+4*(y*W+x);
        expected_bad+=memcmp(p,expected,4)!=0;
        baseline_bad+=memcmp(p,normal,4)!=0;
    }
    printf("MESH_CASE name=%s indices=%d pixels=16 expected_bad=%d baseline_bad=%d\n",
           name,(int)count,expected_bad,baseline_bad);
    CHECK(expected_bad==0 && baseline_bad==expected_baseline_bad);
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
    printf("MESH_BACKEND EGL=%d.%d GL=%s renderer=%s\n",major,minor,(const char*)version,(const char*)renderer);
    const char *vs="#version 300 es\n"
        "layout(location=0) in vec2 position; layout(location=1) in vec2 uv;"
        "out highp vec2 texuv; void main(){gl_Position=vec4(position,0.0,1.0);texuv=uv;}";
    const char *fs="#version 300 es\n"
        "precision highp float; in highp vec2 texuv; uniform highp sampler2D tex;"
        "layout(location=0) out vec4 color; void main(){color=texture(tex,texuv);}";
    GLuint v=shader(GL_VERTEX_SHADER,vs),f=shader(GL_FRAGMENT_SHADER,fs);
    GLuint program=glCreateProgram();
    CHECK(program!=0);
    glAttachShader(program,v);glAttachShader(program,f);glLinkProgram(program);
    GLint linked=0;
    glGetProgramiv(program,GL_LINK_STATUS,&linked);CHECK(linked==GL_TRUE);
    glUseProgram(program);
    GLint sampler=glGetUniformLocation(program,"tex");CHECK(sampler>=0);
    glUniform1i(sampler,0);
    GLuint vao=0,vbo=0,ebo=0;
    glGenVertexArrays(1,&vao);glBindVertexArray(vao);
    glGenBuffers(1,&vbo);glBindBuffer(GL_ARRAY_BUFFER,vbo);
    glBufferData(GL_ARRAY_BUFFER,sizeof(vertices),vertices,GL_STATIC_DRAW);
    glGenBuffers(1,&ebo);glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,ebo);
    glBufferData(GL_ELEMENT_ARRAY_BUFFER,sizeof(indices),indices,GL_STATIC_DRAW);
    CHECK(vao && vbo && ebo);
    glEnableVertexAttribArray(0);glEnableVertexAttribArray(1);
    glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,sizeof(Vertex),(const void*)offsetof(Vertex,xy));
    glVertexAttribPointer(1,2,GL_UNSIGNED_SHORT,GL_TRUE,sizeof(Vertex),(const void*)offsetof(Vertex,uv));
    uint8_t src[W*H*4];
    for(int y=0;y<H;y++)for(int x=0;x<W;x++)pixel(x,y,src+4*(y*W+x));
    GLuint input=0,out=0,fb=0;
    glActiveTexture(GL_TEXTURE0);
    glGenTextures(1,&input);glBindTexture(GL_TEXTURE_2D,input);
    glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    glTexSubImage2D(GL_TEXTURE_2D,0,0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,src);
    glGenTextures(1,&out);glBindTexture(GL_TEXTURE_2D,out);
    glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);
    glGenFramebuffers(1,&fb);glBindFramebuffer(GL_FRAMEBUFFER,fb);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,out,0);
    CHECK(input && out && fb);
    CHECK(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    glBindTexture(GL_TEXTURE_2D,input);
    glViewport(0,0,W,H);glDisable(GL_DITHER);glDisable(GL_BLEND);
    glPixelStorei(GL_PACK_ALIGNMENT,1);
    GL_OK();
    printf("MESH_LAYOUT stride=%zu position_offset=%zu uv_offset=%zu decoy_offset=%zu vertex_bytes=%zu index_bytes=%zu\n",
           sizeof(Vertex),offsetof(Vertex,xy),offsetof(Vertex,uv),offsetof(Vertex,decoy),sizeof(vertices),sizeof(indices));
    observe("normal",0,12,offsetof(Vertex,uv),GL_TRUE,0);
    observe("wrong_uv_offset",1,12,offsetof(Vertex,decoy),GL_TRUE,16);
    observe("short_index_count",2,6,offsetof(Vertex,uv),GL_TRUE,8);
    observe("unnormalized_uv",3,12,offsetof(Vertex,uv),GL_FALSE,15);
    observe("restored",0,12,offsetof(Vertex,uv),GL_TRUE,0);
    glDeleteFramebuffers(1,&fb);glDeleteTextures(1,&out);glDeleteTextures(1,&input);
    glDeleteBuffers(1,&ebo);glDeleteBuffers(1,&vbo);glDeleteVertexArrays(1,&vao);
    glDeleteProgram(program);glDeleteShader(v);glDeleteShader(f);
    GL_OK();
    CHECK(eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    CHECK(eglDestroyContext(display,context));
    CHECK(eglDestroySurface(display,surface));
    CHECK(eglTerminate(display));
    puts("MESH_UV_PASS normal=16 wrong_uv=16 short_indices=8 unnormalized=15 restored=16");
    return 0;
}
