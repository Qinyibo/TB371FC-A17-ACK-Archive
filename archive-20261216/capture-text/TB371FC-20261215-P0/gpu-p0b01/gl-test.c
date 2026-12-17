#include <EGL/egl.h>
#include <GLES3/gl32.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000.+t.tv_nsec/1e6;}
static GLuint compile(GLenum stage,const char *src){
 GLuint s=glCreateShader(stage);glShaderSource(s,1,&src,NULL);glCompileShader(s);
 GLint ok=0;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);if(!ok){char log[1024];glGetShaderInfoLog(s,sizeof log,NULL,log);fprintf(stderr,"%s\n",log);exit(2);}return s;
}
#define CHECK(x) do{if(!(x)){fprintf(stderr,"line %d: %s EGL %x GL %x\n",__LINE__,#x,eglGetError(),glGetError());return 1;}}while(0)
int main(void){
 enum {W=1024,H=1024};
 EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);
 CHECK(d!=EGL_NO_DISPLAY && eglInitialize(d,NULL,NULL));
 const int attrs[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
 EGLConfig c;EGLint n;CHECK(eglChooseConfig(d,attrs,&c,1,&n)&&n==1);
 const int surface[]={EGL_WIDTH,W,EGL_HEIGHT,H,EGL_NONE},context[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};
 EGLSurface s=eglCreatePbufferSurface(d,c,surface);CHECK(s!=EGL_NO_SURFACE);
 EGLContext ctx=eglCreateContext(d,c,EGL_NO_CONTEXT,context);CHECK(ctx!=EGL_NO_CONTEXT);CHECK(eglMakeCurrent(d,s,s,ctx));
 printf("EGL %s %s\nGL %s %s %s\n",eglQueryString(d,EGL_VERSION),eglQueryString(d,EGL_VENDOR),glGetString(GL_RENDERER),glGetString(GL_VERSION),glGetString(GL_SHADING_LANGUAGE_VERSION));
 GLint ext,dim,samples;glGetIntegerv(GL_NUM_EXTENSIONS,&ext);glGetIntegerv(GL_MAX_TEXTURE_SIZE,&dim);glGetIntegerv(GL_MAX_SAMPLES,&samples);
 printf("extensions=%d maxTexture=%d maxSamples=%d\n",ext,dim,samples);
 for(int i=0;i<ext;i++){const char* x=(const char*)glGetStringi(GL_EXTENSIONS,i);if(strstr(x,"astc")||strstr(x,"android_extension")||strstr(x,"texture_compression_s3tc")||strstr(x,"color_buffer_float")||strstr(x,"disjoint_timer"))printf("%s\n",x);}
 GLuint vs=compile(GL_VERTEX_SHADER,"#version 320 es\nvoid main(){gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.);}");
 GLuint fs=compile(GL_FRAGMENT_SHADER,"#version 320 es\nprecision highp float;precision highp int;uniform int seed;out vec4 c;void main(){ivec2 p=ivec2(gl_FragCoord.xy);c=vec4(float((p.x+seed)&255),float((p.y+seed)&255),float((p.y^p.x)&255),255.)/255.;}");
 GLuint prog=glCreateProgram();glAttachShader(prog,vs);glAttachShader(prog,fs);glLinkProgram(prog);GLint ok;glGetProgramiv(prog,GL_LINK_STATUS,&ok);CHECK(ok);glUseProgram(prog);GLint seed=glGetUniformLocation(prog,"seed");CHECK(seed>=0);glDisable(GL_DITHER);glViewport(0,0,W,H);
 GLubyte *px=malloc(W*H*4);CHECK(px);
 for(int k=0;k<3;k++){
  double t=now();
  for(int i=0;i<64;i++){glUniform1i(seed,i+k);glDrawArrays(GL_TRIANGLES,0,3);glFinish();}
  double dt=now()-t;CHECK(glGetError()==GL_NO_ERROR);
  glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,px);CHECK(glGetError()==GL_NO_ERROR);
  int bad=0;for(int y=0;y<H;y++)for(int x=0;x<W;x++){uint8_t* q=px+4*(y*W+x);bad+=q[0]!=((x+63+k)&255)||q[1]!=((y+63+k)&255)||q[2]!=((x^y)&255)||q[3]!=255;}
  printf("batch=%d draws=64 ms=%.2f pixels=%d errors=%d\n",k,dt,W*H,bad);CHECK(!bad);
 }
 free(px);glDeleteProgram(prog);glDeleteShader(vs);glDeleteShader(fs);eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(d,ctx);eglDestroySurface(d,s);eglTerminate(d);return 0;
}
