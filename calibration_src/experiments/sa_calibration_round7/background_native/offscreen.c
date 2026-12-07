/* No NSApplication, NSWindow, HID, mouse, keyboard, or game initialization. */
#include <OpenGL/OpenGL.h>
#include <OpenGL/gl.h>
#include <OpenGL/glext.h>
#include <stdio.h>

int main(void) {
    CGLPixelFormatAttribute attrs[]={kCGLPFAColorSize,(CGLPixelFormatAttribute)32,kCGLPFAAllowOfflineRenderers,0};
    CGLPixelFormatObj pixel=NULL;
    GLint count=0;
    CGLError err=CGLChoosePixelFormat(attrs,&pixel,&count);
    printf("CGLChoosePixelFormat=%d (%s) count=%d\n",err,CGLErrorString(err),(int)count);
    if(err||!pixel||count<=0)return 1;
    CGLContextObj ctx=NULL;
    err=CGLCreateContext(pixel,NULL,&ctx);
    CGLReleasePixelFormat(pixel);
    if(err||!ctx){printf("CGLCreateContext=%d (%s)\n",err,CGLErrorString(err));return 2;}
    err=CGLSetCurrentContext(ctx);
    if(err){printf("CGLSetCurrentContext=%d (%s)\n",err,CGLErrorString(err));return 3;}
    GLuint fbo,texture;
    glGenTextures(1,&texture);glBindTexture(GL_TEXTURE_2D,texture);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,8,8,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL);
    glGenFramebuffersEXT(1,&fbo);glBindFramebufferEXT(GL_FRAMEBUFFER_EXT,fbo);
    glFramebufferTexture2DEXT(GL_FRAMEBUFFER_EXT,GL_COLOR_ATTACHMENT0_EXT,GL_TEXTURE_2D,texture,0);
    GLenum complete=glCheckFramebufferStatusEXT(GL_FRAMEBUFFER_EXT);
    glClearColor(.25f,.5f,.75f,1.f);glClear(GL_COLOR_BUFFER_BIT);
    GLubyte rgba[4]={0};
    glReadPixels(0,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,rgba);
    GLenum glerror=glGetError();
    printf("Framebuffer=%d GLerror=%d rgba=%u,%u,%u,%u renderer=%s\n",complete==GL_FRAMEBUFFER_COMPLETE_EXT,glerror,rgba[0],rgba[1],rgba[2],rgba[3],glGetString(GL_RENDERER));
    glDeleteFramebuffersEXT(1,&fbo);glDeleteTextures(1,&texture);CGLSetCurrentContext(NULL);CGLReleaseContext(ctx);
    return complete==GL_FRAMEBUFFER_COMPLETE_EXT&&!glerror&&rgba[0]>=63&&rgba[0]<=65&&rgba[1]>=127&&rgba[1]<=129&&rgba[2]>=190&&rgba[2]<=192?0:4;
}
