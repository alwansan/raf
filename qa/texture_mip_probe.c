/* Authored odd-sized RGB/RGBA mip and sampler-binding test. No game files. */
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
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "MIP_FAIL line=%d condition=%s egl=0x%x\n", __LINE__, #x, (unsigned)eglGetError()); exit(1); } } while (0)
#define GL_OK() do { GLenum e = glGetError(); if (e != GL_NO_ERROR) { fprintf(stderr, "MIP_GL_ERROR line=%d code=0x%x\n", __LINE__, (unsigned)e); exit(1); } } while (0)
enum { W = 7, H = 5, LEVELS = 3 };
static const int widths[LEVELS] = {7,3,1};
static const int heights[LEVELS] = {5,2,1};

static void source_pixel(int texture, int level, int x, int y, uint8_t p[4]) {
    if (texture == 0) {
        p[0] = (uint8_t)(17 + 11*x + 3*y + 43*level);
        p[1] = (uint8_t)(31 + 5*x + 7*y + 29*level);
        p[2] = (uint8_t)(53 + 7*x + 13*y + 19*level);
        p[3] = 255; /* RGB8 has implicit one alpha. */
    } else {
        p[0] = (uint8_t)(151 + 3*x + 5*y + 17*level);
        p[1] = (uint8_t)(121 + 7*x + 3*y + 13*level);
        p[2] = (uint8_t)(89 + 5*x + 11*y + 11*level);
        p[3] = (uint8_t)(191 - 3*x - 5*y - 17*level);
    }
}
static void reference_pixel(int swapped, int level, int x, int y, uint8_t p[4]) {
    uint8_t a[4], b[4];
    source_pixel(swapped ? 1 : 0, level, x, y, a);
    source_pixel(swapped ? 0 : 1, level, x, y, b);
    p[0]=a[0]; p[1]=b[1]; p[2]=a[2]; p[3]=b[3];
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
        fprintf(stderr,"MIP_SHADER_COMPILE %s\n",log);
    }
    CHECK(ok==GL_TRUE);
    GL_OK();
    return id;
}

static GLuint make_texture(int which) {
    GLuint id=0;
    glGenTextures(1,&id);
    CHECK(id!=0);
    glBindTexture(GL_TEXTURE_2D,id);
    glTexStorage2D(GL_TEXTURE_2D,LEVELS,which?GL_RGBA8:GL_RGB8,W,H);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST_MIPMAP_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_BASE_LEVEL,0);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAX_LEVEL,LEVELS-1);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    int channels=which?4:3;
    for(int l=0;l<LEVELS;l++) {
        uint8_t bytes[W*H*4];
        int k=0;
        for(int y=0;y<heights[l];y++) for(int x=0;x<widths[l];x++) {
            uint8_t p[4];
            source_pixel(which,l,x,y,p);
            memcpy(bytes+k,p,(size_t)channels);
            k+=channels;
        }
        CHECK(k==widths[l]*heights[l]*channels);
        glTexSubImage2D(GL_TEXTURE_2D,l,0,0,widths[l],heights[l],
                        which?GL_RGBA:GL_RGB,GL_UNSIGNED_BYTE,bytes);
        GL_OK();
        printf("MIP_UPLOAD texture=%d level=%d width=%d height=%d bytes=%d\n",
               which,l,widths[l],heights[l],k);
    }
    return id;
}

static void observe(const char *name, GLuint a, GLuint b, GLint lod_loc,
                    int target_level, int sampled_level, int swapped, int draw,
                    int expected_baseline_bad) {
    const int w=widths[target_level],h=heights[target_level];
    CHECK(w<=widths[sampled_level] && h<=heights[sampled_level]);
    glActiveTexture(GL_TEXTURE0);
    glBindTexture(GL_TEXTURE_2D,swapped?b:a);
    glActiveTexture(GL_TEXTURE1);
    glBindTexture(GL_TEXTURE_2D,swapped?a:b);
    glUniform1i(lod_loc,sampled_level);
    glViewport(0,0,w,h);
    glClearColor(1.f,1.f,1.f,1.f);
    glClear(GL_COLOR_BUFFER_BIT);
    if(draw) glDrawArrays(GL_TRIANGLES,0,3);
    GL_OK();
    uint8_t pixels[W*H*4];
    memset(pixels,0,sizeof(pixels));
    glPixelStorei(GL_PACK_ALIGNMENT,1);
    glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,pixels);
    GL_OK();
    int baseline_bad=0,actual_bad=0;
    for(int y=0;y<h;y++) for(int x=0;x<w;x++) {
        uint8_t baseline[4],expected[4]={255,255,255,255};
        reference_pixel(0,target_level,x,y,baseline);
        if(draw) reference_pixel(swapped,sampled_level,x,y,expected);
        const uint8_t *p=pixels+4*(y*w+x);
        baseline_bad+=memcmp(p,baseline,4)!=0;
        actual_bad+=memcmp(p,expected,4)!=0;
    }
    printf("MIP_CASE name=%s target=%d sampled=%d pixels=%d expected_bad=%d baseline_bad=%d\n",
           name,target_level,sampled_level,w*h,actual_bad,baseline_bad);
    CHECK(actual_bad==0 && baseline_bad==expected_baseline_bad);
}

int main(void) {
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
    printf("MIP_BACKEND EGL=%d.%d GL=%s renderer=%s\n",major,minor,(const char*)version,(const char*)renderer);
    const char *vs="#version 300 es\n"
        "void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));"
        "gl_Position=vec4(p*2.0-1.0,0.0,1.0);}";
    const char *fs="#version 300 es\n"
        "precision highp float; precision highp int;"
        "uniform highp sampler2D texA; uniform highp sampler2D texB;"
        "uniform int level; layout(location=0) out vec4 color;"
        "void main(){ivec2 p=ivec2(gl_FragCoord.xy);"
        "vec4 a=texelFetch(texA,p,level),b=texelFetch(texB,p,level);"
        "color=vec4(a.r,b.g,a.b,b.a);}";
    GLuint v=shader(GL_VERTEX_SHADER,vs),f=shader(GL_FRAGMENT_SHADER,fs);
    GLuint program=glCreateProgram();
    CHECK(program!=0);
    glAttachShader(program,v); glAttachShader(program,f); glLinkProgram(program);
    GLint linked=0;
    glGetProgramiv(program,GL_LINK_STATUS,&linked);
    if(!linked){char log[1024]={0};glGetProgramInfoLog(program,sizeof(log),NULL,log);fprintf(stderr,"MIP_LINK %s\n",log);}
    CHECK(linked==GL_TRUE);
    glUseProgram(program);
    GLint a_loc=glGetUniformLocation(program,"texA"),b_loc=glGetUniformLocation(program,"texB"),lod_loc=glGetUniformLocation(program,"level");
    CHECK(a_loc>=0 && b_loc>=0 && lod_loc>=0);
    glUniform1i(a_loc,0); glUniform1i(b_loc,1);
    GLuint vao=0;
    glGenVertexArrays(1,&vao);glBindVertexArray(vao);
    CHECK(vao!=0);
    GLuint a=make_texture(0),b=make_texture(1),out=0,fb=0;
    glGenTextures(1,&out);
    glBindTexture(GL_TEXTURE_2D,out);
    glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);
    glGenFramebuffers(1,&fb);
    glBindFramebuffer(GL_FRAMEBUFFER,fb);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,out,0);
    CHECK(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    glDisable(GL_DITHER);glDisable(GL_BLEND);
    GL_OK();
    for(int l=0;l<LEVELS;l++) observe("normal",a,b,lod_loc,l,l,0,1,0);
    observe("swapped_units",a,b,lod_loc,1,1,1,1,6);
    observe("wrong_mip",a,b,lod_loc,1,0,0,1,6);
    observe("white_no_draw",a,b,lod_loc,1,1,0,0,6);
    observe("restored",a,b,lod_loc,1,1,0,1,0);
    glDeleteFramebuffers(1,&fb);
    glDeleteTextures(1,&out);glDeleteTextures(1,&a);glDeleteTextures(1,&b);
    glDeleteVertexArrays(1,&vao);
    glDeleteProgram(program);glDeleteShader(v);glDeleteShader(f);
    GL_OK();
    CHECK(eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    CHECK(eglDestroyContext(display,context));
    CHECK(eglDestroySurface(display,surface));
    CHECK(eglTerminate(display));
    puts("MIP_BINDING_PASS normal_pixels=42 swapped_rejected=6 wrong_mip_rejected=6 white_rejected=6 restored_pixels=6");
    return 0;
}
