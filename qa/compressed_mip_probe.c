/* Authored DXT1/DXT5 odd-size mip fixtures. No game files. */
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
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "BC_FAIL line=%d condition=%s egl=0x%x\n", __LINE__, #x, (unsigned)eglGetError()); exit(1); } } while (0)
#define GL_OK() do { GLenum e = glGetError(); if (e != GL_NO_ERROR) { fprintf(stderr, "BC_GL_ERROR line=%d code=0x%x\n", __LINE__, (unsigned)e); exit(1); } } while (0)
/* Khronos EXT_texture_compression_s3tc Appendix C.2. */
#define DXT1_RGBA 0x83F1
#define DXT5_RGBA 0x83F3
enum { W=7,H=5,LEVELS=3 };
static const int widths[LEVELS]={7,3,1},heights[LEVELS]={5,2,1};
static const uint16_t rgb565[]={0xf800,0x07e0,0x001f,0xffff};
static const uint8_t rgb[4][3]={{255,0,0},{0,255,0},{0,0,255},{255,255,255}};
static const uint8_t alphas[8]={210,0,180,150,120,90,60,30};

static int block_index(int level,int bx,int by,int swapped){
    int cols=(widths[level]+3)/4;
    int n=by*cols+bx;
    return swapped && level==0 ? 3-n : n;
}
static void expected(int dxt5,int level,int x,int y,int swapped,uint8_t out[4]){
    int block=block_index(level,x/4,y/4,swapped);
    int p=(x%4)+4*(y%4),palette=(block+level)%4;
    memset(out,0,4);
    if(dxt5){
        if((p+level)%2==0)memcpy(out,rgb[palette],3);
        out[3]=alphas[(p+block+level)%8];
    }else if((p+level)%2==0){
        memcpy(out,rgb[palette],3);out[3]=255;
    }
}
static void write16(uint8_t *p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static void make_block(int dxt5,int level,int block,uint8_t *out){
    int palette=(block+level)%4;
    uint8_t *color=out;
    if(dxt5){
        out[0]=210;out[1]=0;
        uint64_t a=0;
        for(int p=0;p<16;p++)a|=(uint64_t)((p+block+level)%8)<<(3*p);
        for(int j=0;j<6;j++)out[2+j]=(uint8_t)(a>>(8*j));
        color=out+8;
        write16(color,rgb565[palette]);write16(color+2,0);
    }else{
        write16(color,0);write16(color+2,rgb565[palette]);
    }
    uint32_t bits=0;
    for(int p=0;p<16;p++){
        unsigned sel=dxt5?((p+level)%2?1u:0u):((p+level)%2?3u:1u);
        bits|=sel<<(2*p);
    }
    for(int j=0;j<4;j++)color[4+j]=(uint8_t)(bits>>(8*j));
}
static int supported(GLenum fmt){
    GLint n=0;glGetIntegerv(GL_NUM_COMPRESSED_TEXTURE_FORMATS,&n);GL_OK();
    CHECK(n>=0 && n<=4096);
    if(!n)return 0;
    GLint *formats=calloc((size_t)n,sizeof(*formats));CHECK(formats);
    glGetIntegerv(GL_COMPRESSED_TEXTURE_FORMATS,formats);GL_OK();
    int found=0;for(int i=0;i<n;i++)if((GLenum)formats[i]==fmt)found=1;
    free(formats);return found;
}
static GLuint make_texture(int dxt5,int compressed,int swapped){
    GLuint t=0;glGenTextures(1,&t);CHECK(t);glBindTexture(GL_TEXTURE_2D,t);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST_MIPMAP_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_BASE_LEVEL,0);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAX_LEVEL,LEVELS-1);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    for(int l=0;l<LEVELS;l++){
        int w=widths[l],h=heights[l];
        if(compressed){
            uint8_t data[64]={0};
            int bs=dxt5?16:8,cols=(w+3)/4,rows=(h+3)/4;
            for(int y=0;y<rows;y++)for(int x=0;x<cols;x++)
                make_block(dxt5,l,block_index(l,x,y,swapped),data+bs*(y*cols+x));
            int size=bs*cols*rows;
            CHECK(size==(dxt5?16:8)*(l==0?4:1));
            glCompressedTexImage2D(GL_TEXTURE_2D,l,dxt5?DXT5_RGBA:DXT1_RGBA,w,h,0,size,data);
            GL_OK();
            printf("BC_UPLOAD format=%s swapped=%d level=%d width=%d height=%d bytes=%d\n",
                   dxt5?"DXT5":"DXT1",swapped,l,w,h,size);
        }else{
            uint8_t data[W*H*4]={0};
            for(int y=0;y<h;y++)for(int x=0;x<w;x++)expected(dxt5,l,x,y,swapped,data+4*(y*w+x));
            glTexImage2D(GL_TEXTURE_2D,l,GL_RGBA8,w,h,0,GL_RGBA,GL_UNSIGNED_BYTE,data);
            GL_OK();
        }
    }
    return t;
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
        fprintf(stderr,"BC_SHADER_COMPILE %s\n",log);
    }
    CHECK(ok==GL_TRUE);
    GL_OK();
    return id;
}


static void observe(int dxt5,int compressed,const char *name,GLuint t,GLint lod,
                    int target,int source,int swapped,int expected_reject){
    int w=widths[target],h=heights[target];
    CHECK(w<=widths[source] && h<=heights[source]);
    glBindTexture(GL_TEXTURE_2D,t);
    glUniform1i(lod,source);glViewport(0,0,w,h);
    glClearColor(0.25f,0.5f,0.75f,1.f);glClear(GL_COLOR_BUFFER_BIT);
    glDrawArrays(GL_TRIANGLES,0,3);GL_OK();
    uint8_t pixels[W*H*4]={0};
    glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,pixels);GL_OK();
    int bad=0,rejected=0;
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        uint8_t want[4],normal[4];
        expected(dxt5,source,x,y,swapped,want);
        expected(dxt5,target,x,y,0,normal);
        const uint8_t *p=pixels+4*(y*w+x);
        if(memcmp(p,want,4)!=0){
            if(bad==0)fprintf(stderr,"BC_FIRST_MISMATCH format=%s mode=%d case=%s x=%d y=%d actual=%u,%u,%u,%u expected=%u,%u,%u,%u\n",
                dxt5?"DXT5":"DXT1",compressed,name,x,y,p[0],p[1],p[2],p[3],want[0],want[1],want[2],want[3]);
            bad++;
        }
        rejected+=memcmp(p,normal,4)!=0;
    }
    printf("BC_CASE format=%s mode=%s name=%s target=%d source=%d pixels=%d expected_bad=%d baseline_bad=%d\n",
           dxt5?"DXT5":"DXT1",compressed?"compressed":"rgba8",name,target,source,w*h,bad,rejected);
    CHECK(bad==0 && rejected==expected_reject);
}
static void cases(int dxt5,int compressed,GLint lod){
    GLuint t=make_texture(dxt5,compressed,0),s=make_texture(dxt5,compressed,1);
    for(int l=0;l<LEVELS;l++)observe(dxt5,compressed,"normal",t,lod,l,l,0,0);
    observe(dxt5,compressed,"swapped_blocks",s,lod,0,0,1,dxt5?35:20);
    observe(dxt5,compressed,"wrong_mip",t,lod,1,0,0,dxt5?6:6);
    observe(dxt5,compressed,"restored",t,lod,0,0,0,0);
    glDeleteTextures(1,&s);glDeleteTextures(1,&t);GL_OK();
    printf("BC_PASS format=%s mode=%s normal=42 swapped_rejected=%d wrong_mip_rejected=%d restored=35\n",
           dxt5?"DXT5":"DXT1",compressed?"compressed":"rgba8",dxt5?35:20,dxt5?6:6);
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
    printf("BC_BACKEND EGL=%d.%d GL=%s renderer=%s\n",major,minor,(const char*)version,(const char*)renderer);
    const char *vs="#version 300 es\n"
        "void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));"
        "gl_Position=vec4(p*2.0-1.0,0.0,1.0);}";
    const char *fs="#version 300 es\n"
        "precision highp float; precision highp int; uniform highp sampler2D tex;"
        "uniform int level; layout(location=0) out vec4 color;"
        "void main(){color=texelFetch(tex,ivec2(gl_FragCoord.xy),level);}";
    GLuint v=shader(GL_VERTEX_SHADER,vs),f=shader(GL_FRAGMENT_SHADER,fs);
    GLuint program=glCreateProgram();CHECK(program);
    glAttachShader(program,v);glAttachShader(program,f);glLinkProgram(program);
    GLint linked=0;glGetProgramiv(program,GL_LINK_STATUS,&linked);CHECK(linked==GL_TRUE);
    glUseProgram(program);
    GLint sampler=glGetUniformLocation(program,"tex"),lod=glGetUniformLocation(program,"level");
    CHECK(sampler>=0 && lod>=0);glUniform1i(sampler,0);
    GLuint vao=0,out=0,fb=0;
    glGenVertexArrays(1,&vao);glBindVertexArray(vao);
    glActiveTexture(GL_TEXTURE0);
    glGenTextures(1,&out);glBindTexture(GL_TEXTURE_2D,out);
    glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);
    glGenFramebuffers(1,&fb);glBindFramebuffer(GL_FRAMEBUFFER,fb);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,out,0);
    CHECK(vao && out && fb);CHECK(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    glDisable(GL_DITHER);glDisable(GL_BLEND);glPixelStorei(GL_PACK_ALIGNMENT,1);GL_OK();
    int compressed_passed=0;
    for(int d=0;d<2;d++){
        const char *name=d?"DXT5":"DXT1";
        int available=supported(d?DXT5_RGBA:DXT1_RGBA);
        printf("BC_SUPPORT format=%s reported=%d\n",name,available);
        cases(d,0,lod);
        if(available){cases(d,1,lod);compressed_passed++;}
        else printf("BC_UNSUPPORTED format=%s no_compressed_execution=true\n",name);
    }
    glDeleteFramebuffers(1,&fb);glDeleteTextures(1,&out);
    glDeleteVertexArrays(1,&vao);glDeleteProgram(program);glDeleteShader(v);glDeleteShader(f);GL_OK();
    CHECK(eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    CHECK(eglDestroyContext(display,context));
    CHECK(eglDestroySurface(display,surface));
    CHECK(eglTerminate(display));
    printf("BC_COMPLETE rgba8_passed=2 compressed_passed=%d compressed_unsupported=%d\n",compressed_passed,2-compressed_passed);
    return 0;
}
