/* Authored array texture and particle-alpha controls. No game inputs. */
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl3.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifndef EGL_OPENGL_ES3_BIT_KHR
#define EGL_OPENGL_ES3_BIT_KHR 0x0040
#endif
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "ALPHA_FAIL line=%d condition=%s egl=0x%x\n", __LINE__, #x, (unsigned)eglGetError()); exit(1); } } while (0)
#define GL_OK() do { GLenum e = glGetError(); if (e != GL_NO_ERROR) { fprintf(stderr, "ALPHA_GL_ERROR line=%d code=0x%x\n", __LINE__, (unsigned)e); exit(1); } } while (0)
enum {W=2,H=2,LAYERS=2,LEVELS=2};
static const uint8_t background[4]={30,60,90,255};
/* Distinct authored layers; transparent black is intentional. */
static const uint8_t level1[2][4][4]={
    {{0,0,0,0},{240,90,30,85},{210,150,60,170},{180,60,120,255}},
    {{0,0,0,255},{60,210,150,255},{90,180,240,85},{30,240,180,0}}
};
static void texel(int layer,int level,int x,int y,uint8_t p[4]){
    if(level==1) {
        memcpy(p,level1[layer][2*y+x],4);
    } else {
        p[0]=(uint8_t)(60+30*layer+12*x+3*y);
        p[1]=(uint8_t)(120+15*layer+9*x+6*y);
        p[2]=(uint8_t)(150+12*layer+6*x+9*y);
        p[3]=255;
    }
}
static void reference(int layer,int level,int x,int y,int blend,int force,uint8_t out[4]){
    uint8_t p[4];texel(layer,level,x,y,p);
    if(force)p[3]=255;
    if(!blend){memcpy(out,p,4);return;}
    for(int j=0;j<3;j++){
        unsigned n=(unsigned)p[j]*p[3]+(unsigned)background[j]*(255u-p[3]);
        CHECK(n%255u==0);
        out[j]=(uint8_t)(n/255u);
    }
    out[3]=255;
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
        fprintf(stderr,"ALPHA_SHADER_COMPILE %s\n",log);
    }
    CHECK(ok==GL_TRUE);
    GL_OK();
    return id;
}


static void observe(const char *name,GLint layer_loc,GLint lod_loc,GLint force_loc,
                    int layer,int level,int blend,int force,int expected_reject,int expected_black){
    glUniform1i(layer_loc,layer);glUniform1i(lod_loc,level);glUniform1i(force_loc,force);
    if(blend)glEnable(GL_BLEND);else glDisable(GL_BLEND);
    glClearColor(background[0]/255.f,background[1]/255.f,background[2]/255.f,1.f);
    glClear(GL_COLOR_BUFFER_BIT);
    glDrawArrays(GL_TRIANGLES,0,3);
    GL_OK();
    uint8_t bytes[W*H*4]={0};
    glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,bytes);
    GL_OK();
    int expected_bad=0,baseline_bad=0,black=0;
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        uint8_t expected[4],base[4];
        reference(layer,level,x,y,blend,force,expected);
        reference(0,1,x,y,1,0,base);
        const uint8_t *p=bytes+4*(y*W+x);
        expected_bad+=memcmp(p,expected,4)!=0;
        baseline_bad+=memcmp(p,base,4)!=0;
        black+=(p[0]==0 && p[1]==0 && p[2]==0);
    }
    printf("ALPHA_CASE name=%s layer=%d mip=%d blend=%d force=%d pixels=4 expected_bad=%d baseline_bad=%d black_rgb=%d\n",
           name,layer,level,blend,force,expected_bad,baseline_bad,black);
    CHECK(expected_bad==0 && baseline_bad==expected_reject && black==expected_black);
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
    printf("ALPHA_BACKEND EGL=%d.%d GL=%s renderer=%s\n",major,minor,(const char*)version,(const char*)renderer);
    const char *vs="#version 300 es\n"
        "void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));"
        "gl_Position=vec4(p*2.0-1.0,0.0,1.0);}";
    const char *fs="#version 300 es\n"
        "precision highp float; precision highp int; uniform highp sampler2DArray tex;"
        "uniform int layer; uniform int level; uniform int forceOpaque;"
        "layout(location=0) out vec4 color;"
        "void main(){color=texelFetch(tex,ivec3(ivec2(gl_FragCoord.xy),layer),level);"
        "if(forceOpaque!=0)color.a=1.0;}";
    GLuint v=shader(GL_VERTEX_SHADER,vs),f=shader(GL_FRAGMENT_SHADER,fs);
    GLuint program=glCreateProgram();CHECK(program!=0);
    glAttachShader(program,v);glAttachShader(program,f);glLinkProgram(program);
    GLint linked=0;glGetProgramiv(program,GL_LINK_STATUS,&linked);CHECK(linked==GL_TRUE);
    glUseProgram(program);
    GLint sampler=glGetUniformLocation(program,"tex"),layer_loc=glGetUniformLocation(program,"layer"),
        lod_loc=glGetUniformLocation(program,"level"),force_loc=glGetUniformLocation(program,"forceOpaque");
    CHECK(sampler>=0 && layer_loc>=0 && lod_loc>=0 && force_loc>=0);
    glUniform1i(sampler,0);
    GLuint vao=0,array=0,out=0,fb=0;
    glGenVertexArrays(1,&vao);glBindVertexArray(vao);
    glActiveTexture(GL_TEXTURE0);
    glGenTextures(1,&array);glBindTexture(GL_TEXTURE_2D_ARRAY,array);
    glTexStorage3D(GL_TEXTURE_2D_ARRAY,LEVELS,GL_RGBA8,4,4,LAYERS);
    glTexParameteri(GL_TEXTURE_2D_ARRAY,GL_TEXTURE_MIN_FILTER,GL_NEAREST_MIPMAP_NEAREST);
    glTexParameteri(GL_TEXTURE_2D_ARRAY,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D_ARRAY,GL_TEXTURE_BASE_LEVEL,0);
    glTexParameteri(GL_TEXTURE_2D_ARRAY,GL_TEXTURE_MAX_LEVEL,LEVELS-1);
    glTexParameteri(GL_TEXTURE_2D_ARRAY,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D_ARRAY,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    for(int l=0;l<LEVELS;l++){
        int size=4>>l;
        for(int a=0;a<LAYERS;a++){
            uint8_t src[4*4*4];
            for(int y=0;y<size;y++)for(int x=0;x<size;x++)texel(a,l,x,y,src+4*(y*size+x));
            glTexSubImage3D(GL_TEXTURE_2D_ARRAY,l,0,0,a,size,size,1,GL_RGBA,GL_UNSIGNED_BYTE,src);
            GL_OK();
            printf("ALPHA_UPLOAD layer=%d mip=%d width=%d height=%d bytes=%d\n",a,l,size,size,size*size*4);
        }
    }
    glGenTextures(1,&out);glBindTexture(GL_TEXTURE_2D,out);
    glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);
    glGenFramebuffers(1,&fb);glBindFramebuffer(GL_FRAMEBUFFER,fb);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,out,0);
    CHECK(vao && array && out && fb);
    CHECK(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    glViewport(0,0,W,H);glDisable(GL_DITHER);glPixelStorei(GL_PACK_ALIGNMENT,1);
    glBlendEquationSeparate(GL_FUNC_ADD,GL_FUNC_ADD);
    glBlendFuncSeparate(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA,GL_ONE,GL_ONE_MINUS_SRC_ALPHA);
    GL_OK();
    observe("normal",layer_loc,lod_loc,force_loc,0,1,1,0,0,0);
    observe("wrong_layer",layer_loc,lod_loc,force_loc,1,1,1,0,4,1);
    observe("wrong_mip",layer_loc,lod_loc,force_loc,0,0,1,0,4,0);
    observe("blend_disabled",layer_loc,lod_loc,force_loc,0,1,0,0,3,1);
    observe("forced_opaque",layer_loc,lod_loc,force_loc,0,1,1,1,3,1);
    observe("restored",layer_loc,lod_loc,force_loc,0,1,1,0,0,0);
    glDeleteFramebuffers(1,&fb);glDeleteTextures(1,&out);glDeleteTextures(1,&array);
    glDeleteVertexArrays(1,&vao);glDeleteProgram(program);glDeleteShader(v);glDeleteShader(f);
    GL_OK();
    CHECK(eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    CHECK(eglDestroyContext(display,context));
    CHECK(eglDestroySurface(display,surface));
    CHECK(eglTerminate(display));
    puts("ALPHA_ARRAY_PASS normal=4 wrong_layer_rejected=4 wrong_mip_rejected=4 blend_disabled_rejected=3 forced_opaque_rejected=3 restored=4");
    return 0;
}
