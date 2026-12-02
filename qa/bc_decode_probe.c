/* Authored bounded BC1/BC3 CPU decode to actual GLES3 RGBA8. No game files. */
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
static void literal_controls(void){
    /* Literal BC1 four-color block: R, B, 2R+B, R+2B. */
    const uint8_t bc1[8]={0x00,0xf8,0x1f,0x00,0xe4,0xe4,0xe4,0xe4};
    const uint8_t rgb1[4][4]={{255,0,0,255},{0,0,255,255},{170,0,85,255},{85,0,170,255}};
    /* BC3 color endpoints deliberately reversed, with a0<=a1 alpha mode. */
    const uint8_t bc3[16]={0,255,0x88,0xc6,0xfa,0x88,0xc6,0xfa,0x1f,0x00,0x00,0xf8,0xe4,0xe4,0xe4,0xe4};
    const uint8_t rgb3[4][3]={{0,0,255},{255,0,0},{85,0,170},{170,0,85}};
    const uint8_t a3[8]={0,255,51,102,153,204,0,255};
    uint8_t out[64];
    CHECK(decode(0,4,4,bc1,sizeof(bc1),out,sizeof(out)));
    for(int p=0;p<16;p++)CHECK(memcmp(out+4*p,rgb1[p%4],4)==0);
    CHECK(decode(1,4,4,bc3,sizeof(bc3),out,sizeof(out)));
    for(int p=0;p<16;p++){
        CHECK(memcmp(out+4*p,rgb3[p%4],3)==0);
        CHECK(out[p*4+3]==a3[p%8]);
    }
    puts("DECODE_LITERAL_PASS bc1_four_color=16 bc3_low_alpha=16");
}
static GLuint make_texture(int dxt5,int mode,int swapped){
    CHECK(mode==0);
    GLuint t=0;glGenTextures(1,&t);CHECK(t);glBindTexture(GL_TEXTURE_2D,t);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST_MIPMAP_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_BASE_LEVEL,0);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAX_LEVEL,LEVELS-1);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    for(int l=0;l<LEVELS;l++){
        int w=widths[l],h=heights[l],bs=dxt5?16:8,cols=(w+3)/4,rows=(h+3)/4;
        uint8_t src[65]={0},out[W*H*4],guard[W*H*4];
        size_t size=(size_t)(bs*cols*rows),out_size=(size_t)(w*h*4);
        for(int y=0;y<rows;y++)for(int x=0;x<cols;x++)
            make_block(dxt5,l,block_index(l,x,y,swapped),src+bs*(y*cols+x));
        CHECK(size==(size_t)bs*(l==0?4u:1u));
        memset(out,0xa5,sizeof(out));memcpy(guard,out,sizeof(out));
        CHECK(!decode(dxt5,w,h,src,size-1,out,out_size));
        CHECK(!decode(dxt5,w,h,src,size+1,out,out_size));
        CHECK(!decode(dxt5,w,h,src,size,out,out_size-1));
        CHECK(memcmp(out,guard,sizeof(out))==0);
        CHECK(decode(dxt5,w,h,src,size,out,out_size));
        int bad=0;
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            uint8_t want[4];expected(dxt5,l,x,y,swapped,want);
            bad+=memcmp(out+4*(y*w+x),want,4)!=0;
        }
        CHECK(bad==0);
        CHECK(memcmp(out+out_size,guard+out_size,sizeof(out)-out_size)==0);
        glTexImage2D(GL_TEXTURE_2D,l,GL_RGBA8,w,h,0,GL_RGBA,GL_UNSIGNED_BYTE,out);
        GL_OK();
        printf("DECODE_UPLOAD format=%s swapped=%d level=%d src_bytes=%zu rgba_bytes=%zu cpu_bad=0 length_rejected=3 guard_unchanged=1\n",
               dxt5?"DXT5":"DXT1",swapped,l,size,out_size);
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
           dxt5?"DXT5":"DXT1","decoded_rgba8",name,target,source,w*h,bad,rejected);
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
           dxt5?"DXT5":"DXT1","decoded_rgba8",dxt5?35:20,dxt5?6:6);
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
    literal_controls();
    for(int d=0;d<2;d++)cases(d,0,lod);
    glDeleteFramebuffers(1,&fb);glDeleteTextures(1,&out);
    glDeleteVertexArrays(1,&vao);glDeleteProgram(program);glDeleteShader(v);glDeleteShader(f);GL_OK();
    CHECK(eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    CHECK(eglDestroyContext(display,context));
    CHECK(eglDestroySurface(display,surface));
    CHECK(eglTerminate(display));
    puts("DECODE_COMPLETE decoded_formats=2 decoded_uploads=12 length_rejected=36 direct_compressed_uploads=0");
    return 0;
}
