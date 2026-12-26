#include <stddef.h>
#include <OpenGL/OpenGL.h>
#include <OpenGL/gl.h>
#include <OpenGL/glext.h>
/* Only the rendering thread may own this context. No windows or input devices. */
static CGLContextObj current;
static GLuint target,texture,depth;
int defaultTarget(void){return (int)target;}
void closeContext(void){
    if(!current)return;
    if(depth)glDeleteRenderbuffersEXT(1,&depth);
    if(texture)glDeleteTextures(1,&texture);
    if(target)glDeleteFramebuffersEXT(1,&target);
    depth=texture=target=0;
    CGLSetCurrentContext(NULL);CGLReleaseContext(current);current=NULL;
}
int openContext(int width,int height){
    if(current||width<=0||height<=0||width>4096||height>4096)return -1;
    CGLPixelFormatAttribute attrs[]={kCGLPFAColorSize,(CGLPixelFormatAttribute)32,kCGLPFAAllowOfflineRenderers,0};
    CGLPixelFormatObj px=NULL;GLint n=0;
    CGLError rc=CGLChoosePixelFormat(attrs,&px,&n);
    if(rc||!px||!n)return rc?rc:-2;
    rc=CGLCreateContext(px,NULL,&current);CGLReleasePixelFormat(px);
    if(!rc)rc=CGLSetCurrentContext(current);
    if(rc){closeContext();return rc;}
    glGenFramebuffersEXT(1,&target);glBindFramebufferEXT(GL_FRAMEBUFFER_EXT,target);
    glGenTextures(1,&texture);glBindTexture(GL_TEXTURE_2D,texture);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,width,height,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL);
    glFramebufferTexture2DEXT(GL_FRAMEBUFFER_EXT,GL_COLOR_ATTACHMENT0_EXT,GL_TEXTURE_2D,texture,0);
    glGenRenderbuffersEXT(1,&depth);glBindRenderbufferEXT(GL_RENDERBUFFER_EXT,depth);
    glRenderbufferStorageEXT(GL_RENDERBUFFER_EXT,GL_DEPTH_COMPONENT24,width,height);
    glFramebufferRenderbufferEXT(GL_FRAMEBUFFER_EXT,GL_DEPTH_ATTACHMENT_EXT,GL_RENDERBUFFER_EXT,depth);
    GLint ok=glCheckFramebufferStatusEXT(GL_FRAMEBUFFER_EXT);
    if(ok!=GL_FRAMEBUFFER_COMPLETE_EXT||glGetError()!=GL_NO_ERROR){closeContext();return -3;}
    glViewport(0,0,width,height);
    return 0;
}
