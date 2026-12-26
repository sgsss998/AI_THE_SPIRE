package spire.background;

import com.badlogic.gdx.Application.ApplicationType;
import com.badlogic.gdx.ApplicationListener;
import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.Graphics;
import com.badlogic.gdx.Input;
import com.badlogic.gdx.backends.headless.HeadlessApplication;
import com.badlogic.gdx.backends.headless.HeadlessApplicationConfiguration;
import com.badlogic.gdx.backends.headless.mock.graphics.MockGraphics;
import com.badlogic.gdx.backends.headless.mock.input.MockInput;
import com.badlogic.gdx.backends.lwjgl.LwjglApplicationConfiguration;
import com.badlogic.gdx.graphics.GL20;
import com.badlogic.gdx.graphics.glutils.GLVersion;
import com.sun.jna.Library;
import com.sun.jna.Native;
import java.lang.reflect.Constructor;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Proxy;
import org.lwjgl.opengl.GLContext;

/** The game renders using its GL20 implementation. All cursor coordinates are process-local. */
public final class BackgroundApplication extends HeadlessApplication {
    public interface Surface extends Library { int openContext(int w,int h); int defaultTarget(); void closeContext(); }
    public static final class Pointer extends MockInput {
        private int x,y;
        public int getX(){return x;} public int getY(){return y;}
        public int getX(int p){return p==0?x:0;} public int getY(int p){return p==0?y:0;}
        public void setCursorPosition(int newX,int newY){x=newX;y=newY;}
    }
    private static class Screen extends MockGraphics {
        private static class Mode extends DisplayMode {Mode(int w,int h){super(w,h,60,32);}}
        private static class PrivateMonitor extends Monitor {PrivateMonitor(){super(0,0,"offscreen");}}
        final Monitor monitor=new PrivateMonitor();
        public DisplayMode getDisplayMode(){return new Mode(w,h);}
        public DisplayMode getDisplayMode(Monitor m){return getDisplayMode();}
        public Monitor getPrimaryMonitor(){return monitor;}
        public Monitor getMonitor(){return monitor;}
        public Monitor[] getMonitors(){return new Monitor[]{monitor};}
        public DisplayMode[] getDisplayModes(){return new DisplayMode[]{getDisplayMode()};}
        public DisplayMode[] getDisplayModes(Monitor m){return getDisplayModes();}
        public BufferFormat getBufferFormat(){return new BufferFormat(8,8,8,8,24,0,0,false);}
        final int w,h;
        final GL20 gl;
        final Graphics clock;
        final GLVersion version;
        Screen(int w,int h,GL20 gl,Graphics clock){
            this.w=w;this.h=h;this.gl=gl;this.clock=clock;
            this.version=new GLVersion(ApplicationType.Desktop,gl.glGetString(GL20.GL_VERSION),gl.glGetString(GL20.GL_VENDOR),gl.glGetString(GL20.GL_RENDERER));
        }
        public GL20 getGL20(){return gl;}
        public int getWidth(){return w;} public int getBackBufferWidth(){return w;}
        public int getHeight(){return h;} public int getBackBufferHeight(){return h;}
        public GLVersion getGLVersion(){return version;}
        public GraphicsType getType(){return GraphicsType.LWJGL;}
        public long getFrameId(){return clock.getFrameId();}
        public float getDeltaTime(){
            int hz=Integer.getInteger("spire.offscreen.fixedClockHz",0);
            return hz>0?1f/hz:clock.getDeltaTime();
        }
        public float getRawDeltaTime(){return Integer.getInteger("spire.offscreen.fixedClockHz",0)>0?getDeltaTime():clock.getRawDeltaTime();}
        public int getFramesPerSecond(){return clock.getFramesPerSecond();}
        public boolean supportsExtension(String name){
            String list=gl.glGetString(GL20.GL_EXTENSIONS);
            return list!=null && java.util.Arrays.asList(list.split(" ")).contains(name);
        }
    }
    private static class OffscreenListener implements ApplicationListener {
        final ApplicationListener game;final int width,height;Surface surface;
        OffscreenListener(ApplicationListener g,int w,int h){game=g;width=w;height=h;}
        public void create(){
            try{
                surface=(Surface)Native.loadLibrary(System.getProperty("spire.offscreen.library"),Surface.class);
                final int scale=Integer.getInteger("spire.offscreen.pixelDivisor",1);
                if(scale<1||scale>8||width%scale!=0||height%scale!=0)throw new IllegalArgumentException("Unsupported device resolution");
                int rc=surface.openContext(width/scale,height/scale);if(rc!=0)throw new IllegalStateException("CGL status "+rc);
                GLContext.useContext(surface);
                Constructor<?> constructor=Class.forName("com.badlogic.gdx.backends.lwjgl.LwjglGL20").getDeclaredConstructor();
                constructor.setAccessible(true);final GL20 backend=(GL20)constructor.newInstance();
                final int target=surface.defaultTarget();final boolean[] isDefault={true};
                GL20 gl=(GL20)Proxy.newProxyInstance(GL20.class.getClassLoader(),new Class<?>[]{GL20.class},(obj,method,args)->{
                    String call=method.getName();
                    // An alternate diagnostic mode keeps every retail update/render callback and all texture/FBO work,
                    // but discards raster submissions on frames for which no image is requested.
                    if(samples%rasterEvery!=0 && (call.equals("glDrawElements")||call.equals("glDrawArrays")))return null;
                    if(call.equals("glBindFramebuffer")){
                        int objId=(Integer)args[1];isDefault[0]=objId==0||objId==target;
                        if(objId==0)args[1]=target;
                    }
                    // Keep the screen and hitboxes at their real logical size. Only the private target has fewer pixels.
                    if(isDefault[0]&&scale>1&&(call.equals("glViewport")||call.equals("glScissor")||call.equals("glReadPixels"))){
                        args[0]=Math.floorDiv((Integer)args[0],scale);args[1]=Math.floorDiv((Integer)args[1],scale);
                        if(!call.equals("glReadPixels")){args[2]=Math.max(0,((Integer)args[2]+scale-1)/scale);args[3]=Math.max(0,((Integer)args[3]+scale-1)/scale);}
                        else if((Integer)args[2]!=1||(Integer)args[3]!=1)throw new IllegalStateException("Full-size image capture requires pixelDivisor=1");
                    }
                    try{return method.invoke(backend,args);}catch(InvocationTargetException ex){throw ex.getCause();}
                });
                Gdx.input=new Pointer();Gdx.graphics=new Screen(width,height,gl,Gdx.graphics);Gdx.gl=gl;Gdx.gl20=gl;
                game.create();game.resize(width,height);
            }catch(Exception ex){throw new IllegalStateException("Offscreen initialization failed",ex);}
        }
        public void resize(int w,int h){game.resize(width,height);}
        final int rasterEvery=Math.max(1,Integer.getInteger("spire.offscreen.rasterEvery",1));
        long samples=0,started;
        public void render(){
            if(samples==0)started=System.nanoTime();
            game.render();
            if(++samples%100==0){
                long now=System.nanoTime();
                System.out.println("OFFSCREEN frames="+samples+" frames_per_second="+(100e9/(now-started))+" source_delta="+Gdx.graphics.getDeltaTime());
                started=now;
            }
        }
        public void pause(){game.pause();}
        public void resume(){game.resume();}
        public void dispose(){try{game.dispose();}finally{try{GLContext.useContext(null);}catch(Exception e){throw new IllegalStateException(e);}finally{surface.closeContext();}}}
    }
    public BackgroundApplication(ApplicationListener game,LwjglApplicationConfiguration config){
        super(new OffscreenListener(game,config.width,config.height),clock(config.foregroundFPS));
    }
    private static HeadlessApplicationConfiguration clock(int fps){
        if(!"true".equals(System.getProperty("java.awt.headless"))||System.getProperty("spire.offscreen.library")==null)
            throw new IllegalStateException("Windowless backend requires its explicit private device");
        HeadlessApplicationConfiguration cfg=new HeadlessApplicationConfiguration();
        cfg.renderInterval=1f/(fps>0?fps:60);return cfg;
    }
    public ApplicationType getType(){return ApplicationType.Desktop;}
    public ApplicationListener getApplicationListener(){return ((OffscreenListener)super.getApplicationListener()).game;}
    public Input getInput(){return Gdx.input;}
    public Graphics getGraphics(){return Gdx.graphics;}
}
