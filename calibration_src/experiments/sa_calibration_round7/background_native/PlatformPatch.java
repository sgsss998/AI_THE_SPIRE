import java.nio.file.*;
import javassist.*;
import javassist.expr.*;

/** Edit only the isolated launcher/platform classes. Combat, event and RNG classes stay byte-identical. */
public class PlatformPatch {
    public static void main(String[] args) throws Exception {
        ClassPool pool=new ClassPool(true);pool.insertClassPath(args[0]);pool.insertClassPath(args[1]);
        CtClass launcher=pool.get("com.megacrit.cardcrawl.desktop.DesktopLauncher");
        final int[] replaced={0};
        launcher.getDeclaredMethod("main").instrument(new ExprEditor(){
            public void edit(NewExpr expr) throws CannotCompileException {
                if(!expr.getClassName().equals("com.badlogic.gdx.backends.lwjgl.LwjglApplication"))return;
                if(!expr.getSignature().equals("(Lcom/badlogic/gdx/ApplicationListener;Lcom/badlogic/gdx/backends/lwjgl/LwjglApplicationConfiguration;)V"))
                    throw new CannotCompileException("Unexpected graphics constructor");
                expr.replace("{ new spire.background.BackgroundApplication($1,$2); $_ = null; }");replaced[0]++;
            }
        });
        if(replaced[0]!=1)throw new IllegalStateException("Expected one original desktop launch");
        launcher.writeFile(args[2]);
        CtClass display=pool.get("org.lwjgl.opengl.Display");
        display.getClassInitializer().setBody("{}");
        for(CtMethod m:display.getDeclaredMethods()){
            String name=m.getName();
            if(name.equals("isActive")||name.equals("isCreated"))m.setBody("{return false;}");
            else if(name.equals("create")||name.equals("setDisplayMode")||name.equals("setFullscreen")||name.equals("setParent"))
                m.setBody("{throw new IllegalStateException(\"Native display forbidden in offscreen calibration\");}");
        }
        display.writeFile(args[2]);
        for(String name:new String[]{"Mouse","Keyboard"}){
            CtClass input=pool.get("org.lwjgl.input."+name);
            for(CtMethod m:input.getDeclaredMethods()){
                if(m.getName().equals("create")||m.getName().equals("setGrabbed")||m.getName().equals("setNativeCursor")||m.getName().equals("setCursorPosition"))
                    m.setBody("{throw new IllegalStateException(\"Host devices forbidden in offscreen calibration\");}");
            }
            input.writeFile(args[2]);
        }
    }
}
