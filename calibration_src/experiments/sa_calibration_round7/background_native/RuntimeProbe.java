import com.badlogic.gdx.ApplicationAdapter;
import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.backends.lwjgl.LwjglApplicationConfiguration;
import com.badlogic.gdx.graphics.Color;
import com.badlogic.gdx.graphics.GL20;
import com.badlogic.gdx.graphics.Pixmap;
import com.badlogic.gdx.graphics.Texture;
import com.badlogic.gdx.graphics.g2d.SpriteBatch;
import com.badlogic.gdx.graphics.glutils.FrameBuffer;
import communicationmod.patches.InputActionPatch;
import spire.background.BackgroundApplication;
import java.nio.ByteBuffer;
import org.lwjgl.BufferUtils;

public class RuntimeProbe extends ApplicationAdapter {
    Texture tex;SpriteBatch batch;
    public void create(){
        if(Gdx.app.getApplicationListener()!=this||!(Gdx.input instanceof BackgroundApplication.Pointer)||Gdx.app.getInput()!=Gdx.input||Gdx.app.getGraphics()!=Gdx.graphics)throw new AssertionError();
        Gdx.input.setCursorPosition(33,41);
        if(Gdx.input.getX()!=33||Gdx.input.getY()!=41||Gdx.input.isButtonPressed(0))throw new AssertionError();
        Gdx.input.setCursorPosition(21,9);if(Gdx.input.getX()!=21||Gdx.input.getY()!=9)throw new AssertionError();
        Gdx.graphics.setCursor(null);Gdx.graphics.setSystemCursor(com.badlogic.gdx.graphics.Cursor.SystemCursor.Arrow);
        InputActionPatch.key=9;InputActionPatch.doKeypress=true;
        if(!InputActionPatch.JustPressedPatch.Prefix(null,9).isPresent()||InputActionPatch.JustPressedPatch.Prefix(null,8).isPresent())throw new AssertionError();
        InputActionPatch.doKeypress=false;
        Pixmap pix=new Pixmap(2,2,Pixmap.Format.RGBA8888);pix.setColor(Color.GREEN);pix.fill();
        tex=new Texture(pix);pix.dispose();batch=new SpriteBatch();
    }
    public void render(){
        FrameBuffer f=new FrameBuffer(Pixmap.Format.RGBA8888,4,4,false);
        f.begin();Gdx.gl.glClearColor(1,0,0,1);Gdx.gl.glClear(GL20.GL_COLOR_BUFFER_BIT);f.end();
        Gdx.gl.glClearColor(0,0,1,1);Gdx.gl.glClear(GL20.GL_COLOR_BUFFER_BIT);
        batch.begin();batch.draw(tex,0,0,32,32);batch.end();
        ByteBuffer b=BufferUtils.createByteBuffer(4);Gdx.gl.glReadPixels(10,10,1,1,GL20.GL_RGBA,GL20.GL_UNSIGNED_BYTE,b);
        System.out.println("GL_RENDERER="+Gdx.gl.glGetString(GL20.GL_RENDERER)+" SPRITE_RGB="+(b.get(0)&255)+","+(b.get(1)&255)+","+(b.get(2)&255)+" VIRTUAL_CURSOR="+Gdx.input.getX()+","+Gdx.input.getY());
        if ((b.get(1)&255)!=255||b.get(0)!=0||b.get(2)!=0||Gdx.gl.glGetError()!=0)throw new AssertionError("bad sprite rendering");
        f.dispose();Gdx.app.exit();
    }
    public void dispose(){batch.dispose();tex.dispose();System.out.println("DISPOSED");}
    public static void main(String[] a){
        Thread.setDefaultUncaughtExceptionHandler((thread,error)->{error.printStackTrace();System.exit(1);});
        LwjglApplicationConfiguration cfg=new LwjglApplicationConfiguration();cfg.width=64;cfg.height=64;cfg.foregroundFPS=30;
        new BackgroundApplication(new RuntimeProbe(),cfg);
    }
}
