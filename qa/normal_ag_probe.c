/* Authored BC3 alpha-green normal and light fixture. No game files. */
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
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "NORMAL_FAIL line=%d condition=%s egl=0x%x\n", __LINE__, #x, (unsigned)eglGetError()); exit(1); } } while (0)
#define GL_OK() do { GLenum e = glGetError(); if (e != GL_NO_ERROR) { fprintf(stderr, "NORMAL_GL_ERROR line=%d code=0x%x\n", __LINE__, (unsigned)e); exit(1); } } while (0)
enum {W=4,H=4};
/* Bounded diagnostic decoder for authored BC1/BC3 blocks only. */
static uint16_t read16(const uint8_t *p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static void expand565(uint16_t v,uint8_t p[4]){
    unsigned r=(v>>11)&31u,g=(v>>5)&63u,b=v&31u;
    p[0]=(uint8_t)((r<<3)|(r>>2));p[1]=(uint8_t)((g<<2)|(g>>4));p[2]=(uint8_t)((b<<3)|(b>>2));p[3]=255;
}
static void decode_block(int dxt5,const uint8_t *src,uint8_t pixels[64]){
    const uint8_t *c=src+(dxt5?8:0);
    uint16_t a=read16(c),b=read16(c+2);
    uint8_t palette[4][4]={0};
    expand565(a,palette[0]);expand565(b,palette[1]);
    if(dxt5||a>b){
        for(int i=0;i<3;i++){
            palette[2][i]=(uint8_t)((2u*palette[0][i]+palette[1][i])/3u);
            palette[3][i]=(uint8_t)((palette[0][i]+2u*palette[1][i])/3u);
        }
        palette[2][3]=palette[3][3]=255;
    }else{
        for(int i=0;i<3;i++)palette[2][i]=(uint8_t)((palette[0][i]+palette[1][i])/2u);
        palette[2][3]=255;
    }
    uint32_t colors=0;
    for(int j=0;j<4;j++)colors|=(uint32_t)c[4+j]<<(8*j);
    uint8_t alpha[8]={0};
    uint64_t abits=0;
    if(dxt5){
        alpha[0]=src[0];alpha[1]=src[1];
        if(alpha[0]>alpha[1]){
            for(unsigned k=1;k<=6;k++)alpha[k+1]=(uint8_t)(((7u-k)*alpha[0]+k*alpha[1])/7u);
        }else{
            for(unsigned k=1;k<=4;k++)alpha[k+1]=(uint8_t)(((5u-k)*alpha[0]+k*alpha[1])/5u);
            alpha[6]=0;alpha[7]=255;
        }
        for(int j=0;j<6;j++)abits|=(uint64_t)src[2+j]<<(8*j);
    }
    for(unsigned p=0;p<16;p++){
        memcpy(pixels+4*p,palette[(colors>>(2*p))&3u],4);
        if(dxt5)pixels[4*p+3]=alpha[(abits>>(3*p))&7u];
    }
}
/* Validate the entire input/output length before any read or output write.
 * Bound dimensions to the authored fixture; this is not a production decoder. */
static int decode(int dxt5,int w,int h,const uint8_t *src,size_t len,uint8_t *out,size_t out_len){
    if((dxt5!=0&&dxt5!=1)||!src||!out||w<1||h<1||w>W||h>H)return 0;
    int cols=(w+3)/4,rows=(h+3)/4,bs=dxt5?16:8;
    if(len!=(size_t)(cols*rows*bs)||out_len!=(size_t)(w*h*4))return 0;
    for(int by=0;by<rows;by++)for(int bx=0;bx<cols;bx++){
        uint8_t block[64];
        decode_block(dxt5,src+bs*(by*cols+bx),block);
        for(int y=0;y<4&&by*4+y<h;y++)for(int x=0;x<4&&bx*4+x<w;x++)
            memcpy(out+4*((by*4+y)*w+bx*4+x),block+4*(4*y+x),4);
    }
    return 1;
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
        fprintf(stderr,"NORMAL_SHADER_COMPILE %s\n",log);
    }
    CHECK(ok==GL_TRUE);
    GL_OK();
    return id;
}



/* Alpha varies by column, green by row; red=123 is a deliberate decoy. */
static const uint8_t bc3[16]={192,64,8,130,32,8,130,32,0,122,224,125,0,85,0,85};
static void authored_rgba(int x,int y,uint8_t p[4]){
    p[0]=123;p[1]=(uint8_t)(y%2?190:65);p[2]=0;p[3]=(uint8_t)(x%2?64:192);
}
static float clamp01(float x){return fminf(1.f,fmaxf(0.f,x));}
static uint8_t quantize(float x){return (uint8_t)floorf(255.f*clamp01(x)+0.5f);}
static void reference(int mode,int x,int y,uint8_t p[4]){
    uint8_t a[4];authored_rgba(x,y,a);
    float nx=2.f*(mode==1?a[0]:a[3])/255.f-1.f;
    float ny=2.f*a[1]/255.f-1.f;
    if(mode==2)ny=-ny;
    float nz=mode==3?0.f:sqrtf(fmaxf(0.f,1.f-nx*nx-ny*ny));
    p[0]=quantize(0.5f*nx+0.5f);p[1]=quantize(0.5f*ny+0.5f);
    p[2]=quantize(nz);p[3]=quantize(0.36f*nx+0.48f*ny+0.8f*nz);
}
static int pixel_bad(const uint8_t *a,const uint8_t *b){
    for(int j=0;j<4;j++)if(abs((int)a[j]-(int)b[j])>1)return 1;
    return 0;
}
static void observe(const char *name,GLint mode_loc,int mode,int expected_rejected,int expected_shade_rejected){
    glUniform1i(mode_loc,mode);
    glClearColor(1.f,1.f,1.f,1.f);glClear(GL_COLOR_BUFFER_BIT);
    glDrawArrays(GL_TRIANGLES,0,3);GL_OK();
    uint8_t pixels[W*H*4]={0};glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,pixels);GL_OK();
    int bad=0,baseline_bad=0,shade_bad=0,max_error=0;
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        uint8_t want[4],normal[4];reference(mode,x,y,want);reference(0,x,y,normal);
        const uint8_t *p=pixels+4*(y*W+x);
        bad+=pixel_bad(p,want);baseline_bad+=pixel_bad(p,normal);
        shade_bad+=abs((int)p[3]-(int)normal[3])>1;
        for(int j=0;j<4;j++){int e=abs((int)p[j]-(int)want[j]);if(e>max_error)max_error=e;}
    }
    printf("NORMAL_CASE name=%s pixels=16 expected_bad=%d baseline_bad=%d light_bad=%d max_error=%d\n",
           name,bad,baseline_bad,shade_bad,max_error);
    CHECK(bad==0&&baseline_bad==expected_rejected&&shade_bad==expected_shade_rejected&&max_error<=1);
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
    printf("NORMAL_BACKEND EGL=%d.%d GL=%s renderer=%s\n",major,minor,(const char*)version,(const char*)renderer);
    const char *vs="#version 300 es\n"
        "void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));"
        "gl_Position=vec4(p*2.0-1.0,0.0,1.0);}";
    const char *fs="#version 300 es\n"
        "precision highp float; precision highp int; uniform highp sampler2D tex;"
        "uniform int mode; layout(location=0) out vec4 color;"
        "void main(){vec4 q=texelFetch(tex,ivec2(gl_FragCoord.xy),0);"
        "vec2 xy=vec2(mode==1?q.r:q.a,q.g)*2.0-1.0;"
        "if(mode==2)xy.y=-xy.y;"
        "float z=mode==3?0.0:sqrt(max(0.0,1.0-dot(xy,xy)));"
        "float light=clamp(dot(vec3(xy,z),vec3(0.36,0.48,0.8)),0.0,1.0);"
        "color=vec4(xy*0.5+0.5,z,light);}";
    GLuint v=shader(GL_VERTEX_SHADER,vs),f=shader(GL_FRAGMENT_SHADER,fs);
    GLuint program=glCreateProgram();CHECK(program);
    glAttachShader(program,v);glAttachShader(program,f);glLinkProgram(program);
    GLint linked=0;glGetProgramiv(program,GL_LINK_STATUS,&linked);CHECK(linked==GL_TRUE);
    glUseProgram(program);
    GLint sampler=glGetUniformLocation(program,"tex"),mode_loc=glGetUniformLocation(program,"mode");
    CHECK(sampler>=0&&mode_loc>=0);glUniform1i(sampler,0);
    uint8_t decoded[W*H*4];
    CHECK(decode(1,W,H,bc3,sizeof(bc3),decoded,sizeof(decoded)));
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){uint8_t want[4];authored_rgba(x,y,want);CHECK(memcmp(decoded+4*(y*W+x),want,4)==0);}
    puts("NORMAL_DECODE_PASS src_bytes=16 rgba_bytes=64 pixels=16");
    GLuint vao=0,input=0,out=0,fb=0;
    glGenVertexArrays(1,&vao);glBindVertexArray(vao);
    glActiveTexture(GL_TEXTURE0);
    glGenTextures(1,&input);glBindTexture(GL_TEXTURE_2D,input);
    glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexSubImage2D(GL_TEXTURE_2D,0,0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,decoded);
    glGenTextures(1,&out);glBindTexture(GL_TEXTURE_2D,out);
    glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);
    glGenFramebuffers(1,&fb);glBindFramebuffer(GL_FRAMEBUFFER,fb);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,out,0);
    CHECK(vao&&input&&out&&fb);CHECK(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    glBindTexture(GL_TEXTURE_2D,input);glViewport(0,0,W,H);
    glDisable(GL_BLEND);glDisable(GL_DITHER);glPixelStorei(GL_PACK_ALIGNMENT,1);GL_OK();
    observe("normal_ag",mode_loc,0,0,0);
    observe("wrong_red",mode_loc,1,16,16);
    observe("flipped_green",mode_loc,2,16,16);
    observe("missing_z",mode_loc,3,16,16);
    observe("restored",mode_loc,0,0,0);
    glDeleteFramebuffers(1,&fb);glDeleteTextures(1,&out);glDeleteTextures(1,&input);
    glDeleteVertexArrays(1,&vao);glDeleteProgram(program);glDeleteShader(v);glDeleteShader(f);GL_OK();
    CHECK(eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    CHECK(eglDestroyContext(display,context));
    CHECK(eglDestroySurface(display,surface));
    CHECK(eglTerminate(display));
    puts("NORMAL_AG_PASS decode=16 normal=16 wrong_red_rejected=16 flipped_green_rejected=16 missing_z_rejected=16 restored=16");
    return 0;
}
