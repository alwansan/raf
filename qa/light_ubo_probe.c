/* Authored GLES3 light hierarchy and std140 UBO controls. No game files. */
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
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "LIGHT_FAIL line=%d condition=%s egl=0x%x\n", __LINE__, #x, (unsigned)eglGetError()); exit(1); } } while (0)
#define GL_OK() do { GLenum e = glGetError(); if (e != GL_NO_ERROR) { fprintf(stderr, "LIGHT_GL_ERROR line=%d code=0x%x\n", __LINE__, (unsigned)e); exit(1); } } while (0)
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
        fprintf(stderr,"LIGHT_SHADER_COMPILE %s\n",log);
    }
    CHECK(ok==GL_TRUE);
    GL_OK();
    return id;
}




static GLuint link_program(GLuint vs,const char *source){
    GLuint fs=shader(GL_FRAGMENT_SHADER,source),p=glCreateProgram();CHECK(p);
    glAttachShader(p,vs);glAttachShader(p,fs);glLinkProgram(p);
    GLint linked=0;glGetProgramiv(p,GL_LINK_STATUS,&linked);
    if(!linked){char log[1024]={0};glGetProgramInfoLog(p,sizeof(log),NULL,log);fprintf(stderr,"LIGHT_LINK %s\n",log);}
    CHECK(linked==GL_TRUE);glDeleteShader(fs);GL_OK();return p;
}



/* Independent column-major authored parent rotation + translation. */
typedef struct {
    float parent[16],local[4],direction[4],point_color[4],dir_color[4],params[4];
} Lighting;
_Static_assert(sizeof(Lighting)==144,"std140 block size");
_Static_assert(offsetof(Lighting,parent)==0 && offsetof(Lighting,local)==64 &&
               offsetof(Lighting,direction)==80 && offsetof(Lighting,point_color)==96 &&
               offsetof(Lighting,dir_color)==112 && offsetof(Lighting,params)==128,"std140 offsets");
static void fill(Lighting *v,int point,int ancestor,int directional){
    const Lighting base={
        .parent={0,1,0,0, -1,0,0,0, 0,0,1,0, .75f,-.5f,.5f,1},
        .local={.25f,.5f,.5f,1},.direction={0,0,1,0},
        .point_color={.75f,.25f,.125f,0},.dir_color={.125f,.375f,.25f,0},
        .params={2.5f,1,1,1}};
    *v=base;v->params[1]=(float)point;v->params[2]=(float)ancestor;v->params[3]=(float)directional;
}
static uint8_t quantize(float x){return (uint8_t)floorf(255.f*fminf(1.f,fmaxf(0.f,x))+.5f);}
static void reference(int mode,int point,int ancestor,int directional,int x,int y,uint8_t p[4]){
    /* Literal world position from a 90-degree Z rotation and translation,
       independent of the shader's matrix multiplication. */
    float wx=.25f,wy=mode==2?.5f:-.25f,wz=mode==2?.5f:1.f;
    float dx=wx-((float)x*.5f-.75f),dy=wy-((float)y*.5f-.75f);
    float dd=dx*dx+dy*dy+wz*wz,r=mode==3?1.f:2.5f;
    float light=0.f;
    if(point&&(ancestor||mode==1))light=mode==4?1.f:(wz/sqrtf(dd))*fmaxf(0.f,1.f-dd/(r*r));
    p[0]=quantize(.75f*light+.125f*directional);
    p[1]=quantize(.25f*light+.375f*directional);
    p[2]=quantize(.125f*light+.25f*directional);
    p[3]=255;
}
static void observe(const char *name,int mode,int point,int ancestor,int directional,int compare_state,int reject,
                    GLuint program,GLint mode_loc,GLuint ubo){
    Lighting v;fill(&v,point,ancestor,directional);
    glBindBuffer(GL_UNIFORM_BUFFER,ubo);glBufferSubData(GL_UNIFORM_BUFFER,0,sizeof(v),&v);
    glUseProgram(program);glUniform1i(mode_loc,mode);
    glClearColor(1.f,0.f,1.f,0.f);glClear(GL_COLOR_BUFFER_BIT);
    glDrawArrays(GL_TRIANGLES,0,3);GL_OK();
    uint8_t data[W*H*4]={0};glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,data);GL_OK();
    int bad=0,rejected=0,max_error=0;
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        uint8_t want[4],base[4];
        reference(mode,point,ancestor,directional,x,y,want);
        if(compare_state)reference(0,point,ancestor,directional,x,y,base);
        else reference(0,1,1,1,x,y,base);
        const uint8_t *p=data+4*(y*W+x);
        int a=0,b=0;
        for(int k=0;k<4;k++){
            int e=abs((int)p[k]-(int)want[k]);if(e>max_error)max_error=e;
            a|=e>1;b|=abs((int)p[k]-(int)base[k])>1;
        }
        bad+=a;rejected+=b;
    }
    printf("LIGHT_CASE name=%s pixels=16 expected_bad=%d reference_rejected=%d max_error=%d\n",name,bad,rejected,max_error);
    CHECK(bad==0&&rejected==reject&&max_error<=1);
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
    printf("LIGHT_BACKEND EGL=%d.%d GL=%s renderer=%s\n",major,minor,(const char*)version,(const char*)renderer);
    const char *vs="#version 300 es\n"
        "void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));"
        "gl_Position=vec4(p*2.0-1.0,0.0,1.0);}";
    const char *fs="#version 300 es\n"
        "precision highp float; precision highp int;"
        "layout(std140) uniform LightingBlock{mat4 uParent;vec4 uLocal;vec4 uDirection;"
        "vec4 uPointColor;vec4 uDirColor;vec4 uParams;};"
        "uniform int mode; layout(location=0) out vec4 color;"
        "void main(){vec3 pos=(mode==2?uLocal:uParent*uLocal).xyz;"
        "vec3 delta=pos-vec3(gl_FragCoord.xy*0.5-vec2(1.0),0.0);"
        "float d2=dot(delta,delta);float radius=mode==3?1.0:uParams.x;"
        "float pl=0.0;if(uParams.y>0.5&&(uParams.z>0.5||mode==1)){"
        "pl=mode==4?1.0:normalize(delta).z*max(0.0,1.0-d2/(radius*radius));}"
        "float dl=uParams.w>0.5?max(0.0,normalize(uDirection.xyz).z):0.0;"
        "color=vec4(clamp(uPointColor.rgb*pl+uDirColor.rgb*dl,0.0,1.0),1.0);}";
    GLuint v=shader(GL_VERTEX_SHADER,vs),program=link_program(v,fs);
    glUseProgram(program);GLint mode_loc=glGetUniformLocation(program,"mode");CHECK(mode_loc>=0);
    GLuint block=glGetUniformBlockIndex(program,"LightingBlock");CHECK(block!=GL_INVALID_INDEX);
    GLint size=0,active=0;
    glGetActiveUniformBlockiv(program,block,GL_UNIFORM_BLOCK_DATA_SIZE,&size);
    glGetActiveUniformBlockiv(program,block,GL_UNIFORM_BLOCK_ACTIVE_UNIFORMS,&active);
    const GLchar *names[]={"uParent","uLocal","uDirection","uPointColor","uDirColor","uParams"};
    GLuint indices[6];glGetUniformIndices(program,6,names,indices);
    for(int i=0;i<6;i++)CHECK(indices[i]!=GL_INVALID_INDEX);
    GLint offsets[6],stride=0,row_major=1;
    glGetActiveUniformsiv(program,6,indices,GL_UNIFORM_OFFSET,offsets);
    glGetActiveUniformsiv(program,1,indices,GL_UNIFORM_MATRIX_STRIDE,&stride);
    glGetActiveUniformsiv(program,1,indices,GL_UNIFORM_IS_ROW_MAJOR,&row_major);
    const GLint want[]={0,64,80,96,112,128};
    CHECK(size==(GLint)sizeof(Lighting)&&active==6&&stride==16&&row_major==0);
    for(int i=0;i<6;i++)CHECK(offsets[i]==want[i]);
    glUniformBlockBinding(program,block,2);
    GLuint vao=0,ubo=0,out=0,fb=0;
    glGenVertexArrays(1,&vao);glBindVertexArray(vao);
    glGenBuffers(1,&ubo);glBindBuffer(GL_UNIFORM_BUFFER,ubo);
    glBufferData(GL_UNIFORM_BUFFER,sizeof(Lighting),NULL,GL_DYNAMIC_DRAW);
    glBindBufferBase(GL_UNIFORM_BUFFER,2,ubo);
    GLint bound=0;glGetActiveUniformBlockiv(program,block,GL_UNIFORM_BLOCK_BINDING,&bound);CHECK(bound==2);
    GL_OK();
    printf("LIGHT_LAYOUT_PASS bytes=%d active=%d offsets=%d,%d,%d,%d,%d,%d stride=%d row_major=%d binding=%d\n",
           size,active,offsets[0],offsets[1],offsets[2],offsets[3],offsets[4],offsets[5],stride,row_major,bound);
    glGenTextures(1,&out);glBindTexture(GL_TEXTURE_2D,out);glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);
    glGenFramebuffers(1,&fb);glBindFramebuffer(GL_FRAMEBUFFER,fb);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,out,0);
    CHECK(vao&&ubo&&out&&fb&&glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    glViewport(0,0,W,H);glDisable(GL_BLEND);glDisable(GL_DITHER);glDisable(GL_DEPTH_TEST);
    glPixelStorei(GL_PACK_ALIGNMENT,1);GL_OK();
    observe("normal",0,1,1,1,0,0,program,mode_loc,ubo);
    observe("ancestor_off",0,1,0,1,0,16,program,mode_loc,ubo);
    observe("point_off",0,0,1,1,0,16,program,mode_loc,ubo);
    observe("directional_off",0,1,1,0,0,16,program,mode_loc,ubo);
    observe("ignored_ancestor",1,1,0,1,1,16,program,mode_loc,ubo);
    observe("wrong_local_position",2,1,1,1,0,16,program,mode_loc,ubo);
    observe("wrong_range",3,1,1,1,0,16,program,mode_loc,ubo);
    observe("wrong_type",4,1,1,1,0,16,program,mode_loc,ubo);
    observe("restored",0,1,1,1,0,0,program,mode_loc,ubo);
    glDeleteFramebuffers(1,&fb);glDeleteTextures(1,&out);glDeleteBuffers(1,&ubo);
    glDeleteVertexArrays(1,&vao);glDeleteProgram(program);glDeleteShader(v);GL_OK();
    CHECK(eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
    CHECK(eglDestroyContext(display,context));
    CHECK(eglDestroySurface(display,surface));
    CHECK(eglTerminate(display));
    puts("LIGHT_PASS cases=9 pixels=16 layout=std140 hierarchy=authored");
    return 0;
}
