import java.nio.ByteBuffer;
import org.lwjgl.BufferUtils;
import org.lwjgl.input.Keyboard;
import org.lwjgl.input.Mouse;
import org.lwjgl.opengl.Display;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.Pbuffer;
import org.lwjgl.opengl.PixelFormat;

/** Only tests the original bundled LWJGL driver. No game class or window is created. */
public class OffscreenProbe {
    public static void main(String[] args) throws Exception {
        try {
            if (!"true".equals(System.getProperty("java.awt.headless"))) throw new IllegalStateException("No AWT");
            if (Display.isCreated() || Mouse.isCreated() || Keyboard.isCreated()) throw new IllegalStateException("Unexpected host display/input");
            int capabilities=Pbuffer.getCapabilities();
            System.out.println("PBUFFER_CAPABILITIES="+capabilities);
            if ((capabilities & Pbuffer.PBUFFER_SUPPORTED)==0) throw new IllegalStateException("Original LWJGL reports no Pbuffer");
            Pbuffer buffer=new Pbuffer(8,8,new PixelFormat(),null);
            try {
                buffer.makeCurrent();
                GL11.glClearColor(0.25f,0.5f,0.75f,1f);
                GL11.glClear(GL11.GL_COLOR_BUFFER_BIT);
                ByteBuffer pixel=BufferUtils.createByteBuffer(4);
                GL11.glReadPixels(0,0,1,1,GL11.GL_RGBA,GL11.GL_UNSIGNED_BYTE,pixel);
                int error=GL11.glGetError();
                int r=pixel.get(0)&255,g=pixel.get(1)&255,b=pixel.get(2)&255;
                if(error!=0||r<62||r>66||g<126||g>130||b<189||b>193)throw new IllegalStateException("Readback mismatch "+error+" "+r+","+g+","+b);
                if(Display.isCreated()||Mouse.isCreated()||Keyboard.isCreated())throw new IllegalStateException("Unexpected host display/input");
                System.out.println("READBACK_RGB="+r+","+g+","+b);
                System.out.println("RENDERER="+GL11.glGetString(GL11.GL_RENDERER));
                System.out.println("DISPLAY_MOUSE_KEYBOARD_CREATED=false,false,false");
            } finally { buffer.destroy(); }
        } catch(Throwable e) { e.printStackTrace();System.exit(1); }
    }
}
