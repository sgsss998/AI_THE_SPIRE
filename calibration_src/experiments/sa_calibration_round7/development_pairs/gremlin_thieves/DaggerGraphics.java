import javassist.ClassPool;
import javassist.CtClass;
import javassist.CtConstructor;

/** Only suppress particle-system construction for the headless retail card check. */
public class DaggerGraphics {
    public static void main(String[] args) throws Exception{
        ClassPool pool=new ClassPool(true);
        pool.insertClassPath(args[0]);pool.insertClassPath(args[1]);
        CtClass effect=pool.get("com.megacrit.cardcrawl.vfx.combat.DaggerSprayEffect");
        for(CtConstructor init:effect.getDeclaredConstructors())init.setBody("{}");
        effect.writeFile(args[1]);
    }
}
