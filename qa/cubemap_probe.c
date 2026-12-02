/* Authored GLES3 cubemap direction, face orientation and mip controls. No game files. */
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
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "CUBE_FAIL line=%d condition=%s egl=0x%x\n", __LINE__, #x, (unsigned)eglGetError()); exit(1); } } while (0)
#define GL_OK() do { GLenum e = glGetError(); if (e != GL_NO_ERROR) { fprintf(stderr, "CUBE_GL_ERROR line=%d code=0x%x\n", __LINE__, (unsigned)e); exit(1); } } while (0)
enum {W=6,H=4,LEVELS=3};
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
        fprintf(stderr,"CUBE_SHADER_COMPILE %s\n",log);
    }
    CHECK(ok==GL_TRUE);
    GL_OK();
    return id;
}




static GLuint link_program(GLuint vs,const char *source){
    GLuint fs=shader(GL_FRAGMENT_SHADER,source),p=glCreateProgram();CHECK(p);
    glAttachShader(p,vs);glAttachShader(p,fs);glLinkProgram(p);
    GLint linked=0;glGetProgramiv(p,GL_LINK_STATUS,&linked);
    if(!linked){char log[1024]={0};glGetProgramInfoLog(p,sizeof(log),NULL,log);fprintf(stderr,"CUBE_LINK %s\n",log);}
    CHECK(linked==GL_TRUE);glDeleteShader(fs);GL_OK();return p;
}


static void texel(int face,int mip,int x,int y,uint8_t p[4]){
    p[0]=(uint8_t)(19+face*37);
    p[1]=(uint8_t)(17+mip*71+x*13);
    p[2]=(uint8_t)(29+y*43+face*3);
    p[3]=(uint8_t)(255-mip*23);
}
static void expected(int target,int sampled,int mode,int f,int row,uint8_t p[4]){
    int n=4>>sampled;
    float a=target==0?0.125f:(target==1?0.3125f:0.5f);
    float s=(row&1)?1.f-a:a,t=(row&2)?1.f-a:a;
    if(mode==1&&f<2)f=1-f;
    if(mode==2)s=1.f-s;
    int x=(int)(s*n),y=(int)(t*n);
    CHECK(x>=0&&x<n&&y>=0&&y<n);
    texel(f,sampled,x,y,p);
}
static void observe(const char *name,int target,int sampled,int mode,int reject,
                    GLuint program,GLint target_loc,GLint lod_loc,GLint mode_loc){
    int rows=target==2?1:4;
    glUseProgram(program);
    glUniform1i(target_loc,target);glUniform1i(lod_loc,sampled);glUniform1i(mode_loc,mode);
    glViewport(0,0,W,rows);glClearColor(0,0,0,0);glClear(GL_COLOR_BUFFER_BIT);
    glDrawArrays(GL_TRIANGLES,0,3);GL_OK();
    uint8_t data[W*H*4]={0};glReadPixels(0,0,W,rows,GL_RGBA,GL_UNSIGNED_BYTE,data);GL_OK();
    int bad=0,baseline_bad=0;
    for(int y=0;y<rows;y++)for(int x=0;x<W;x++){
        uint8_t want[4],base[4];expected(target,sampled,mode,x,y,want);expected(target,target,0,x,y,base);
        const uint8_t *p=data+4*(y*W+x);
        bad+=memcmp(p,want,4)!=0;baseline_bad+=memcmp(p,base,4)!=0;
    }
    printf("CUBE_CASE name=%s target=%d sampled=%d pixels=%d expected_bad=%d baseline_bad=%d\n",
           name,target,sampled,W*rows,bad,baseline_bad);
    CHECK(bad==0&&baseline_bad==reject);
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
    printf("CUBE_BACKEND EGL=%d.%d GL=%s renderer=%s\n",major,minor,(const char*)version,(const char*)renderer);
    const char *vs="#version 300 es\n"
        "void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));"
        "gl_Position=vec4(p*2.0-1.0,0.0,1.0);}";
    const char *fs="#version 300 es\n"
        "precision highp float; precision highp int; uniform highp samplerCube cubeTex;"
        "uniform int targetLevel; uniform int sampledLevel; uniform int mode;"
        "layout(location=0) out vec4 color;"
        "vec3 dir(int f,float s,float t){"
        "if(f==0)return vec3(1.0,-t,-s); if(f==1)return vec3(-1.0,-t,s);"
        "if(f==2)return vec3(s,1.0,t); if(f==3)return vec3(s,-1.0,-t);"
        "if(f==4)return vec3(s,-t,1.0); return vec3(-s,-t,-1.0);}"
        "void main(){int f=int(gl_FragCoord.x);int row=int(gl_FragCoord.y);"
        "float a=targetLevel==0?0.125:(targetLevel==1?0.3125:0.5);"
        "float s=(row&1)!=0?1.0-a:a;float t=(row&2)!=0?1.0-a:a;"
        "if(mode==1&&f<2)f=1-f;if(mode==2)s=1.0-s;"
        "color=textureLod(cubeTex,dir(f,2.0*s-1.0,2.0*t-1.0),float(sampledLevel));}";
    GLuint v=shader(GL_VERTEX_SHADER,vs),program=link_program(v,fs);
    GLint sampler=glGetUniformLocation(program,"cubeTex"),target_loc=glGetUniformLocation(program,"targetLevel"),
        lod_loc=glGetUniformLocation(program,"sampledLevel"),mode_loc=glGetUniformLocation(program,"mode");
    CHECK(sampler>=0&&target_loc>=0&&lod_loc>=0&&mode_loc>=0);
    glUseProgram(program);glUniform1i(sampler,0);
    GLuint vao=0,cube=0,out=0,fb=0;
    glGenVertexArrays(1,&vao);glBindVertexArray(vao);
    glActiveTexture(GL_TEXTURE0);glGenTextures(1,&cube);glBindTexture(GL_TEXTURE_CUBE_MAP,cube);
    glTexStorage2D(GL_TEXTURE_CUBE_MAP,LEVELS,GL_RGBA8,4,4);
    glTexParameteri(GL_TEXTURE_CUBE_MAP,GL_TEXTURE_MIN_FILTER,GL_NEAREST_MIPMAP_NEAREST);
    glTexParameteri(GL_TEXTURE_CUBE_MAP,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_CUBE_MAP,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_CUBE_MAP,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_CUBE_MAP,GL_TEXTURE_WRAP_R,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_CUBE_MAP,GL_TEXTURE_BASE_LEVEL,0);
    glTexParameteri(GL_TEXTURE_CUBE_MAP,GL_TEXTURE_MAX_LEVEL,2);
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    for(int l=0;l<LEVELS;l++){
        int n=4>>l;
        for(int f=0;f<6;f++){
            uint8_t data[64]={0};
            for(int y=0;y<n;y++)for(int x=0;x<n;x++)texel(f,l,x,y,data+4*(y*n+x));
            glTexSubImage2D(GL_TEXTURE_CUBE_MAP_POSITIVE_X+f,l,0,0,n,n,GL_RGBA,GL_UNSIGNED_BYTE,data);
            GL_OK();
            printf("CUBE_UPLOAD face=%d level=%d size=%d bytes=%d\n",f,l,n,n*n*4);
        }
    }
    glGenTextures(1,&out);glBindTexture(GL_TEXTURE_2D,out);glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);
    glGenFramebuffers(1,&fb);glBindFramebuffer(GL_FRAMEBUFFER,fb);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,out,0);
    CHECK(vao&&cube&&out&&fb&&glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    glDisable(GL_BLEND);glDisable(GL_DITHER);glDisable(GL_DEPTH_TEST);glPixelStorei(GL_PACK_ALIGNMENT,1);GL_OK();
    observe("normal_base",0,0,0,0,program,target_loc,lod_loc,mode_loc);
    observe("normal_mip1",1,1,0,0,program,target_loc,lod_loc,mode_loc);
    observe("normal_mip2",2,2,0,0,program,target_loc,lod_loc,mode_loc);
    observe("swapped_x_faces",0,0,1,8,program,target_loc,lod_loc,mode_loc);
    observe("mirrored_s",0,0,2,24,program,target_loc,lod_loc,mode_loc);
    observe("wrong_mip",1,0,0,24,program,target_loc,lod_loc,mode_loc);
    observe("restored",0,0,0,0,program,target_loc,lod_loc,mode_loc);
    glDeleteFramebuffers(1,&fb);glDeleteTextures(1,&out);glDeleteTextures(1,&cube);
    glDeleteVertexArrays(1,&vao);glDeleteProgram(program);glDeleteShader(v);GL_OK();
    CHECK(eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    CHECK(eglDestroyContext(display,context));
    CHECK(eglDestroySurface(display,surface));
    CHECK(eglTerminate(display));
    puts("CUBE_PASS uploads=18 normal=54 swapped_rejected=8 mirror_rejected=24 mip_rejected=24 restored=24");
    return 0;
}
