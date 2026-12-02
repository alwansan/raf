/* Authored GLES3 material sRGB/linear binding and tint controls. No game files. */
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
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "COLOR_FAIL line=%d condition=%s egl=0x%x\n", __LINE__, #x, (unsigned)eglGetError()); exit(1); } } while (0)
#define GL_OK() do { GLenum e = glGetError(); if (e != GL_NO_ERROR) { fprintf(stderr, "COLOR_GL_ERROR line=%d code=0x%x\n", __LINE__, (unsigned)e); exit(1); } } while (0)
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
        fprintf(stderr,"COLOR_SHADER_COMPILE %s\n",log);
    }
    CHECK(ok==GL_TRUE);
    GL_OK();
    return id;
}




static GLuint link_program(GLuint vs,const char *source){
    GLuint fs=shader(GL_FRAGMENT_SHADER,source),p=glCreateProgram();CHECK(p);
    glAttachShader(p,vs);glAttachShader(p,fs);glLinkProgram(p);
    GLint linked=0;glGetProgramiv(p,GL_LINK_STATUS,&linked);
    if(!linked){char log[1024]={0};glGetProgramInfoLog(p,sizeof(log),NULL,log);fprintf(stderr,"COLOR_LINK %s\n",log);}
    CHECK(linked==GL_TRUE);glDeleteShader(fs);GL_OK();return p;
}





/* Two independent authored byte patterns. RGB is color or data as declared;
 * alpha remains linear for both internal formats. */
static void texel(int kind,int x,int y,uint8_t p[4]){
    if(kind==0){p[0]=(uint8_t)(80+23*x);p[1]=(uint8_t)(110+21*y);p[2]=(uint8_t)(146+8*x+6*y);p[3]=(uint8_t)(75+17*x+11*y);}
    else if(kind==1){p[0]=(uint8_t)(100+15*x+12*y);p[1]=(uint8_t)(51+9*x);p[2]=(uint8_t)(37+11*y);p[3]=(uint8_t)(200-7*x-5*y);}
    else{memset(p,255,4);}
}
static GLuint upload(int kind,GLenum format,const char *name){
    GLuint t=0;glGenTextures(1,&t);glBindTexture(GL_TEXTURE_2D,t);
    glTexStorage2D(GL_TEXTURE_2D,1,format,W,H);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    uint8_t data[W*H*4];
    for(int y=0;y<H;y++)for(int x=0;x<W;x++)texel(kind,x,y,data+4*(y*W+x));
    glTexSubImage2D(GL_TEXTURE_2D,0,0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,data);
    CHECK(t);GL_OK();
    printf("COLOR_UPLOAD name=%s format=%s bytes=64\n",name,format==GL_SRGB8_ALPHA8?"SRGB8_ALPHA8":"RGBA8");
    return t;
}
static double decode_srgb(double x){return x<=0.04045?x/12.92:pow((x+0.055)/1.055,2.4);}
static uint8_t quant(double x){return (uint8_t)floor(255.*fmin(1.,fmax(0.,x))+.5);}
static void reference(int mode,int x,int y,uint8_t p[4]){
    uint8_t a[4],d[4];texel(mode==3?1:mode==4?2:0,x,y,a);texel(mode==3?0:1,x,y,d);
    int a_srgb=mode!=1&&mode!=3&&mode!=4,d_srgb=mode==2||mode==3;
    const double t[]={.75,.625,.5,.8};
    double mask=d[0]/255.;if(d_srgb)mask=decode_srgb(mask);
    for(int j=0;j<3;j++){
        double v=a[j]/255.;if(a_srgb)v=decode_srgb(v);
        p[j]=quant(v*mask*(mode==5?1.:t[j]));
    }
    p[3]=quant((a[3]/255.)*(mode==5?1.:t[3]));
}
static void observe(const char *name,int mode,int reject,int alpha_reject,
                    GLuint program,GLint tint,const GLuint textures[5]){
    GLuint a=textures[0],d=textures[2];
    if(mode==1)a=textures[1];
    if(mode==2)d=textures[3];
    if(mode==3){a=textures[2];d=textures[0];}
    if(mode==4)a=textures[4];
    glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,a);
    glActiveTexture(GL_TEXTURE1);glBindTexture(GL_TEXTURE_2D,d);
    glUseProgram(program);
    if(mode==5)glUniform4f(tint,1.f,1.f,1.f,1.f);
    else glUniform4f(tint,.75f,.625f,.5f,.8f);
    glClearColor(1.f,0.f,1.f,0.f);glClear(GL_COLOR_BUFFER_BIT);
    glDrawArrays(GL_TRIANGLES,0,3);GL_OK();
    uint8_t data[W*H*4]={0};glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,data);GL_OK();
    int bad=0,rejected=0,alpha_bad=0,max_error=0;
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        uint8_t want[4],base[4];reference(mode,x,y,want);reference(0,x,y,base);
        const uint8_t *p=data+4*(y*W+x);int a_bad=0,b_bad=0;
        for(int j=0;j<4;j++){
            int e=abs((int)p[j]-(int)want[j]);if(e>max_error)max_error=e;
            a_bad|=e>2;b_bad|=abs((int)p[j]-(int)base[j])>2;
        }
        bad+=a_bad;rejected+=b_bad;alpha_bad+=abs((int)p[3]-(int)base[3])>2;
    }
    printf("COLOR_CASE name=%s pixels=16 expected_bad=%d baseline_bad=%d alpha_rejected=%d max_error=%d\n",
           name,bad,rejected,alpha_bad,max_error);
    CHECK(bad==0&&rejected==reject&&alpha_bad==alpha_reject&&max_error<=2);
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
    printf("COLOR_BACKEND EGL=%d.%d GL=%s renderer=%s\n",major,minor,(const char*)version,(const char*)renderer);
    const char *vs="#version 300 es\n"
        "void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));"
        "gl_Position=vec4(p*2.0-1.0,0.0,1.0);}";
    const char *fs="#version 300 es\nprecision highp float; precision highp int;"
        "uniform highp sampler2D albedo; uniform highp sampler2D materialData; uniform vec4 tint;"
        "layout(location=0) out vec4 color;"
        "void main(){ivec2 p=ivec2(gl_FragCoord.xy);vec4 a=texelFetch(albedo,p,0);"
        "float m=texelFetch(materialData,p,0).r;color=vec4(a.rgb*tint.rgb*m,a.a*tint.a);}";
    GLuint v=shader(GL_VERTEX_SHADER,vs),program=link_program(v,fs);
    GLint a=glGetUniformLocation(program,"albedo"),d=glGetUniformLocation(program,"materialData"),tint=glGetUniformLocation(program,"tint");
    CHECK(a>=0&&d>=0&&tint>=0);glUseProgram(program);glUniform1i(a,0);glUniform1i(d,1);
    GLuint vao=0,out=0,fb=0;
    glGenVertexArrays(1,&vao);glBindVertexArray(vao);
    glActiveTexture(GL_TEXTURE0);glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    GLuint textures[5];
    textures[0]=upload(0,GL_SRGB8_ALPHA8,"albedo_srgb");
    textures[1]=upload(0,GL_RGBA8,"albedo_linear");
    textures[2]=upload(1,GL_RGBA8,"data_linear");
    textures[3]=upload(1,GL_SRGB8_ALPHA8,"data_srgb");
    textures[4]=upload(2,GL_RGBA8,"white");
    glGenTextures(1,&out);glBindTexture(GL_TEXTURE_2D,out);glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);
    glGenFramebuffers(1,&fb);glBindFramebuffer(GL_FRAMEBUFFER,fb);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,out,0);
    CHECK(vao&&out&&fb&&glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    GLint encoding=0;
    glGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_FRAMEBUFFER_ATTACHMENT_COLOR_ENCODING,&encoding);
    CHECK(encoding==GL_LINEAR);
    glViewport(0,0,W,H);glDisable(GL_BLEND);glDisable(GL_DITHER);glDisable(GL_DEPTH_TEST);
    glPixelStorei(GL_PACK_ALIGNMENT,1);GL_OK();
    puts("COLOR_TARGET_PASS format=RGBA8 encoding=LINEAR uploads=5");
    observe("normal",0,0,0,program,tint,textures);
    observe("wrong_albedo_linear",1,16,0,program,tint,textures);
    observe("wrong_data_srgb",2,16,0,program,tint,textures);
    observe("swapped_samplers",3,16,16,program,tint,textures);
    observe("white_fallback",4,16,16,program,tint,textures);
    observe("missing_tint",5,16,16,program,tint,textures);
    observe("restored",0,0,0,program,tint,textures);
    glDeleteFramebuffers(1,&fb);glDeleteTextures(1,&out);glDeleteTextures(5,textures);
    glDeleteVertexArrays(1,&vao);glDeleteProgram(program);glDeleteShader(v);GL_OK();
    CHECK(eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    CHECK(eglDestroyContext(display,context));
    CHECK(eglDestroySurface(display,surface));
    CHECK(eglTerminate(display));
    puts("COLOR_PASS cases=7 pixels=16 srgb_rgb_only=true linear_target=true");
    return 0;
}
